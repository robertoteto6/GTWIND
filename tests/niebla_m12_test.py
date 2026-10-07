"""Reload exported M12 solids; test clear bores and installed rigid service."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'cad'))
from generar_niebla_m12 import inputs, cylinder, union, dump, box
from recorridos_c3 import intersections, fillet_path, envelope


def main():
    c = json.loads((ROOT / 'data/c3-niebla-cad.json').read_text())
    old, oldworld, oldrefs = inputs(c)
    out = ROOT / c['salida']
    cat = json.loads((out / 'catalogo.json').read_text())
    world = {}
    for p in cat['piezas']:
        path = out / '3d' / p['archivo']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == p['sha256']
        v = trimesh.load_mesh(path)
        assert v.is_volume and len(v.split()) == 1 and max(v.extents) <= 180.0001, path.name
        assert np.allclose(v.extents, p['envolvente_impresion_mm'], atol=.0002)
        i = next(i for i in cat['instancias'] if i['pieza'] + '.stl' == p['archivo'])
        v.apply_transform(i['stl_a_mundo_mm'])
        assert np.all(v.bounds[0] >= -.0002) and np.all(v.bounds[1] <= np.array(c['exterior_mm']) + .0002)
        world[i['id']] = v
    assert len(world) == 97 and len(cat['fijaciones']) == 155
    assert cat['fijaciones'] == old['fijaciones']
    assert cat['rutas_electricas'] == old['rutas_electricas']
    assert cat['cubierta_transparente'] == old['cubierta_transparente']
    assert len(cat['piezas_m11_identicas']) == 91
    source = ROOT / c['fuente_geometria']
    for n in cat['piezas_m11_identicas']:
        assert (out / '3d' / n).read_bytes() == (source / '3d' / n).read_bytes(), n
    scene = trimesh.load(out / '3d/vitrina-ensamblada.glb', force='scene')
    assert np.allclose(scene.bounds, [[0, 0, 0], [.4, .24, .21]], atol=.000001)
    refs = {}
    for n in scene.graph.nodes_geometry:
        t, g = scene.graph[n]
        v = scene.geometry[g].copy()
        v.apply_transform(t)
        v.apply_scale(1000)
        if n in world:
            assert np.allclose(v.bounds, world[n].bounds, atol=.0003), n
            assert abs(v.volume - world[n].volume) < .1, n
        else:
            refs[n] = v
    assert set(refs) == set(oldrefs) | {'ref_entrada_aire_N4'}
    for n in oldrefs:
        assert np.allclose(refs[n].bounds, oldrefs[n].bounds, atol=.0003), n
        assert abs(refs[n].volume - oldrefs[n].volume) < .1, n
    physical = {n: v for n, v in refs.items() if not n.startswith(
        ('ref_recorrido_', 'ref_organizacion_', 'ref_paso_', 'ref_entrada_aire_'))}
    printed, components = [], []
    for n, v in world.items():
        printed.extend(dict(primera=n, **h) for h in intersections(v, {k: u for k, u in world.items() if k > n}))
    for n, v in physical.items():
        components.extend(dict(referencia=n, **h) for h in intersections(v, world))
    # Recalculate the 0.2 mm radial envelopes of all 18 inherited services.
    parent_cfg = json.loads((ROOT / 'data/c3-electromontaje.json').read_text())
    galgas, route_checks = {}, []
    for r in parent_cfg['rutas_electricas']:
        parts = []
        for s in r['tramos']:
            p, t, _ = fillet_path(s['puntos_mm'], s['radio_mm'])
            parts.append(envelope(p, t, r['diametro_mm'] + .4))
        galgas[r['id']] = union(*parts)
        targets = {**world, **{n: v for n, v in physical.items() if n not in r.get('componentes_terminales', [])}}
        route_checks.append(dict(id=r['id'], interferencias=intersections(galgas[r['id']], targets)))
    m10 = json.loads((ROOT / 'data/c3-integracion.json').read_text())
    for r in m10['rutas']:
        if r['tipo'] != 'tubo':
            continue
        p, t, _ = fillet_path(r['puntos_mm'], r['radio_objetivo_mm'])
        galgas[r['id']] = envelope(p, t, r['diametro_mm'] + .4)
        route_checks.append(dict(id=r['id'], interferencias=intersections(galgas[r['id']], {**world, **physical})))
    bore_checks, capture, maintenance = [], [], []
    for e, before, d in zip(cat['boquillas_desmontables'], old['boquillas_desmontables'], c['colas_mm']):
        assert e['punta_mm'] == before['punta_mm'] and e['centro_entrada_mm'] == before['centro_entrada_mm']
        assert e['paso_espiga_mm'] == e['paso_cuerpo_mm'] == d
        y, z = e['punta_mm'][1:]
        assert np.allclose(world[e['id']].bounds, oldworld[e['id']].bounds, atol=.0002)
        p, t, _ = fillet_path([[38, y, z - 22], [38, y, z], [53, y, z]], 8)
        tail = cylinder(d - .2, 12.98, (38, y, z - 34.99))
        path = union(envelope(p, t, 1.6), cylinder(1.6, 13.02, (38, y, z - 35)))
        assert len(path.split()) == 1, e['id']
        hits = intersections(union(path, tail), world)
        # An oversized witness must hit the actual mesh: catches a mistakenly
        # preserved Ø3.2 bore or misreported candidate diameter.
        witness = intersections(cylinder(d + .2, 12.8, (38, y, z - 34.9)), {e['id']: world[e['id']]})
        assert witness, (e['id'], 'diameter witness')
        bore_checks.append(dict(boquilla=e['id'], cola_mm=d, interior_codo_mm=2,
                                sonda_cola_mm=d - .2, interferencias=hits, testigo_sobredimensionado=witness))
        g = next(g for g in cat['guias_partidas'] if g['boquilla'] == e['id'])
        for dx in (-.5, .5):
            v = world[e['id']].copy()
            v.apply_translation((dx, 0, 0))
            h = intersections(v, {n: world[n] for n in (g['guia'], g['tapa'])})
            assert h
            capture.append(dict(boquilla=e['id'], desplazamiento_x_mm=dx, captura=True))
        hits = []
        for dz in np.linspace(0, 15, 61):
            v = world[g['tapa']].copy()
            v.apply_translation((0, 0, dz))
            hits += intersections(v, {n: world[n] for n in (g['guia'], e['id'])})
        maintenance.append(dict(pieza=g['tapa'], desplazamiento_mm=[0, 0, 15], interferencias=hits,
                                estado='Guía y boquilla en banco; tornillo de tapa retirado', metodo='61 posiciones a 0,25 mm'))
    e = c['entrada']
    axis = np.array([0., 1., 0.])
    probe = cylinder(3.6, 33.5, np.asarray(e['camara_mm']) - 3 * axis, axis)
    inlet_hits = intersections(probe, {**world, **physical, **galgas})
    # Verify the wall stays hollow and the roof/catch floor were not opened.
    assert intersections(cylinder(4.2, 25, [90, 214, 77], axis), {'campana': world['campana_deposito']})
    floor = box((74, 74, 2.8), (33, 136, 3.1))
    missing = trimesh.boolean.difference([floor, world['bandeja_deposito']], engine='manifold')
    assert len(missing.faces) == 0 or abs(missing.volume) < .02
    # Installed lower-module service state. Remove the upper floor assembly,
    # every attached link and only the hood's own four fastener pairs. Keep
    # the actual base wall, vessel, tray and dry electronics as obstacles.
    targets = {n: v for n, v in {**world, **physical}.items() if v.bounds[1, 2] <= 90.0001
               and not n.startswith(('suelo_camara_', 'puente_suelo_', 'zocalo_oculto_', 'ref_paso_', 'ref_organizacion_'))}
    targets.pop('campana_deposito')
    removed_hardware = [f[k] for f in cat['fijaciones'] if f['grupo'] == 'campana_a_deposito' for k in ('tornillo', 'tuerca')]
    for n in removed_hardware:
        targets.pop(n, None)
    for f in cat['fijaciones']:
        if f['grupo'] in {'zocalos_a_suelo', 'puentes_a_suelo'}:
            for k in ('tornillo', 'tuerca'):
                targets.pop(f[k], None)
    hood_hits = []
    for dz in np.linspace(0, 20, 81):
        v = world['campana_deposito'].copy()
        v.apply_translation((0, 0, dz))
        hood_hits += intersections(v, targets)
    maintenance.append(dict(pieza='campana_deposito', desplazamiento_mm=[0, 0, 20], interferencias=hood_hits,
                            obstaculos=sorted(targets), tornilleria_retirada=removed_hardware,
                            estado='Sin tensión; suelo completo con puentes, zócalos y elementos montados retirado; enlaces de niebla/transductor desconectados y retirados; cuatro tornillos y tuercas propios fuera. Vaso nominal, bandeja, base y electrónica permanecen.',
                            metodo='81 posiciones a 0,25 mm; flexión y secuencia inicial de enlaces sin validar'))
    report = dict(revision=c['revision'], estudio=c['estudio'], piezas=97, fijaciones=155,
                  piezas_m11_identicas=91, colisiones_impresas=printed, colisiones_componentes=components,
                  rutas_galga_radial_02mm=route_checks, sondas_boquillas=bore_checks, captura_axial=capture,
                  entrada_aire=dict(longitud_recta_mm=30, interior_mm=4, sonda_mm=3.6,
                                    interferencias=inlet_hits, ambiente_mm=e['ambiente_mm'], camara_mm=e['camara_mm']),
                  mantenimiento=maintenance, fondo_bandeja_sin_taladros=True,
                  ensayo_fisico=False, fabricacion_liberada=False, sellado_validado=False,
                  nivel_agua_confirmado=False, proteccion_salpicaduras_validada=False,
                  retirada_inicial_enlaces_validada=False, drenaje_tubos_integrado=False,
                  pruebas_digitales_superadas=False)
    dump(out / 'verificacion-montaje.json', report)
    failures = printed + components + inlet_hits
    failures += [h for row in route_checks + bore_checks + maintenance for h in row['interferencias']]
    assert not failures, json.dumps(failures[:30], ensure_ascii=False)
    assert len(route_checks) == 18 and len(maintenance) == 6
    report['pruebas_digitales_superadas'] = True
    dump(out / 'verificacion-montaje.json', report)
    print(json.dumps(dict(revision=c['revision'], piezas=97, conservadas=91, rutas=18, boquillas=5, mantenimiento=6, colisiones=0)))


if __name__ == '__main__':
    main()
