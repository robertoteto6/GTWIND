"""Reload N2 exports; distinguish the local interface proof from integration."""
import hashlib
import json
from pathlib import Path
import sys
import warnings

import manifold3d
import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / 'cad'))
from recorridos_c3 import intersections
from generar_montaje_c3 import cylinder, box, hexagon
warnings.filterwarnings('ignore', category=RuntimeWarning, module='trimesh.triangles')


def load_scene(path):
    scene = trimesh.load(path, force='scene'); result = {}
    for n in scene.graph.nodes_geometry:
        t, g = scene.graph[n]; v = scene.geometry[g].copy(); v.apply_transform(t); v.apply_scale(1000)
        result[n] = v
    return result


def sweep(v, delta):
    p = manifold3d.Manifold.hull_points(np.vstack((v.vertices, v.vertices + delta))).to_mesh()
    return trimesh.Trimesh(vertices=p.vert_properties[:, :3], faces=p.tri_verts)


def main():
    c = json.loads((ROOT / 'data/c3-conexiones.json').read_text()); out = ROOT / c['salida']
    cat = json.loads((out / 'catalogo.json').read_text()); world = {}
    for source in c['fuentes']:
        assert hashlib.sha256((ROOT / source['ruta']).read_bytes()).hexdigest() == source['sha256']
    for item in cat['instancias']:
        p = next(p for p in cat['piezas'] if p['archivo'] == item['pieza'] + '.stl')
        path = out / '3d' / p['archivo']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == p['sha256']
        v = trimesh.load_mesh(path); assert v.is_volume and len(v.split()) == 1
        assert max(v.extents) < 180
        v.apply_transform(item['stl_a_mundo_mm']); world[item['id']] = v
    exported = load_scene(out / '3d/modulo-conexiones.glb')
    refs = {n: v for n, v in exported.items() if n.startswith('ref_')}
    for n, v in world.items():
        assert np.allclose(v.bounds, exported[n].bounds, atol=.0001), n
        assert abs(v.volume - exported[n].volume) < .02, n
    assert len(world) == 10 and len(cat['fijaciones']) == 5
    parts = [dict(primera=n, **h) for n, v in world.items()
             for h in intersections(v, {k: u for k, u in world.items() if k > n})]
    physical = [dict(referencia=n, **h) for n, v in refs.items() for h in intersections(v, world)]
    threads = {frozenset((f['tornillo'], f['tuerca'])) for f in cat['fijaciones']}
    ref_pairs = [dict(primera=n, **h) for n, v in refs.items()
                 for h in intersections(v, {k: u for k, u in refs.items()
                                             if k > n and frozenset((n, k)) not in threads})]
    source = load_scene(ROOT / c['fuente_geometria'] / '3d/vitrina-ensamblada.glb')
    removed = ('distribuidor_humo', 'tapa_distribuidor', 'ref_junta_distribuidor',
               'ref_fijacion_distribuidor_', 'ref_fijacion_tapa_distribuidor_',
               'ref_recorrido_T', 'ref_recorrido_COMUN', 'ref_paso_', 'ref_organizacion_')
    context = {n: v for n, v in source.items() if not n.startswith(removed)}
    context_hits = [dict(candidato=n, **h) for n, v in {**world, **refs}.items()
                    for h in intersections(v, context)]
    # Short straight hose-entry gauges, never a substitute for wide routes.
    windows = []
    for label, interface in cat['interfaces'].items():
        axis = -np.asarray(interface['direccion_hacia_cuerpo'])
        probe = cylinder(6.4, 8, interface['entrada_tubo_mm'], axis)
        hits = intersections(probe, {**world, **refs, **context})
        windows.append(dict(puerto=label, diametro_exterior_galga_mm=6.4,
                            longitud_local_mm=8, interferencias=hits))
    # Positive axial capture of each rigid shoulder with the retaining plate.
    capture = []
    operations = []
    body = world['n2_distribuidor']
    for label in cat['interfaces']:
        key = 'n2_cartucho_' + label
        delta = np.array([0, .5 if label == 'COMUN' else -.5, 0])
        retainer = 'n2_reten_entrada' if label == 'COMUN' else 'n2_reten_frontal'
        blockers = intersections(sweep(world[key], delta), {retainer: world[retainer]})
        assert blockers, 'Hombro no capturado: ' + label
        capture.append(dict(puerto=label, captura_axial_geometrica=True, interferencias_intencionadas=blockers,
                            resistencia_carga_ensayada=False))
        # Other cartridges remain installed; plate and hoses removed in bench state.
        targets = {n: v for n, v in world.items() if n not in (key, retainer)}
        # A whole-cartridge hull invents a taper between its wide flange and
        # narrow insertion stem. Partition at both shoulder faces first.
        cartridge = world[key]; lo, hi = cartridge.bounds
        stations = [126, 133, 135, 139, 147] if label == 'COMUN' else [75, 83, 87, 89, 96]
        pieces = []
        diameters = [6.4, 10, 6.4, 4.8] if label == 'COMUN' else [4.8, 6.4, 10, 6.4]
        for ya, yb, diameter in zip(stations, stations[1:], diameters):
            p = trimesh.boolean.intersection([cartridge, box((hi[0]-lo[0]+.02, yb-ya, hi[2]-lo[2]+.02),
                                                             (lo[0]-.01, ya, lo[2]-.01)),
                                              cylinder(diameter + .00001, yb-ya+.02,
                                                       (cat['interfaces'][label]['cara_mm'][0], ya-.01, 64),
                                                       (0, 1, 0))], engine='manifold')
            if len(p.faces) and p.volume > 1e-6: pieces.append(p)
        assert abs(sum(p.volume for p in pieces) - cartridge.volume) < .02
        operations.append(dict(pieza=key, desplazamiento_mm=(delta * 48).tolist(),
                               interferencias=[h for p in pieces for h in intersections(sweep(p, delta * 48), targets)],
                               metodo='Envolventes continuas particionadas en las caras del hombro',
                               estado='Módulo en banco; retenedor correspondiente, tubos y junta de puerto retirados'))
    for key, delta in [('n2_reten_frontal', np.array([0, -8, 0])),
                       ('n2_reten_entrada', np.array([0, 8, 0]))]:
        # Split the plate into upper/lower lips and between holes. A convex
        # hull of the whole plate would fill bores and invent collisions.
        plate = world[key]; pieces = []
        xs = c['centros_puertos_frontales_x_mm'] if key.endswith('frontal') else [c['centro_entrada_x_mm']]
        lo, hi = plate.bounds
        cuts = sorted({lo[0], hi[0], *[x - 3.4 for x in xs], *[x + 3.4 for x in xs]})
        for xa, xb in zip(cuts, cuts[1:]):
            if xa < lo[0] or xb > hi[0] or xb - xa < 1e-5: continue
            for za, zb in [(lo[2], 60.6), (60.6, 67.4), (67.4, hi[2])]:
                p = trimesh.boolean.intersection([plate, box((xb-xa, hi[1]-lo[1], zb-za), (xa, lo[1], za))], engine='manifold')
                if len(p.faces) and p.volume > 1e-6: pieces.append(p)
        assert abs(sum(p.volume for p in pieces) - plate.volume) < .02
        # Rotation-free extrusion along the bores. Convex hull within each
        # curved hole cell can still fill a circular crescent; use sampled
        # translations for the actual plate and declare that limitation.
        hits = []
        for f in np.linspace(0, 1, 33):
            p = plate.copy(); p.apply_translation(delta * f)
            hits.extend(intersections(p, {n: v for n, v in world.items() if n != key}))
        operations.append(dict(pieza=key, desplazamiento_mm=delta.tolist(), interferencias=hits,
                               metodo='33 posiciones muestreadas, paso 0,25 mm; no barrido continuo certificado',
                               estado='Módulo en banco, tornillos de retenedor y tubos retirados'))
    probes = []
    for label, interface in cat['interfaces'].items():
        p = np.array(interface['entrada_tubo_mm']); axis = np.array(interface['direccion_hacia_cuerpo'])
        end = p + axis * (38 if label != 'COMUN' else 29)
        probe = cylinder(3.2, np.linalg.norm(end-p), p, axis)
        hits = intersections(probe, world)
        probes.append(dict(puerto=label, diametro_sonda_mm=3.2, interferencias=hits))
    nuts = []; tools = []
    for e in cat['inserciones_tuercas']:
        f = next(f for f in cat['fijaciones'] if f['id'] == e['fijacion'])
        hits = intersections(sweep(refs[f['tuerca']], np.array(e['desplazamiento_mm'])),
                             {'n2_distribuidor': body})
        nuts.append(dict(fijacion=f['id'], interferencias=hits,
                         estado='Solo el cuerpo receptor en banco, contrapartes y cartuchos retirados'))
        p = np.array(f['origen_mm']); d = np.array(f['direccion'])
        probe = cylinder(6, 25, p - d * .2, -d)
        tools.append(dict(fijacion=f['id'], diametro_herramienta_mm=6,
                          interferencias=intersections(probe, world),
                          estado='Módulo en banco; tubos retirados'))
    # Check the complete empty nut pockets and their side openings against
    # the cavity and port volumes; installed metal alone would miss a leak.
    wet_boxes = [box((54, 22, 9), (50, 104, 60))]
    for x in c['centros_puertos_frontales_x_mm']:
        wet_boxes += [cylinder(6.8, 6, (x, 90, 64), (0, 1, 0)),
                      cylinder(4.4, 10, (x, 96, 64), (0, 1, 0))]
    wet_boxes += [cylinder(6.8, 6, (c['centro_entrada_x_mm'], 132, 64), (0, -1, 0)),
                  cylinder(4.4, 8, (c['centro_entrada_x_mm'], 126, 64), (0, -1, 0))]
    wet = trimesh.boolean.union(wet_boxes, engine='manifold')
    wet_hits = []
    pocket_hits = []
    edges = {'n2_reten_frontal_1': (0, 44), 'n2_reten_frontal_2': (0, 114),
             'n2_reten_entrada': (0, 114), 'n2_tapa_1': (1, 132), 'n2_tapa_2': (1, 132)}
    for f in cat['fijaciones']:
        wet_hits += intersections(refs[f['tuerca']], {'camara_humeda': wet})
        wet_hits += intersections(refs[f['tornillo']], {'camara_humeda': wet})
        d = np.array(f['direccion']); p = np.array(f['tuerca_inicio_mm']) - .1*d
        cavity = hexagon(5.9, 2.6, p, d); lo, hi = cavity.bounds.copy()
        axis, edge = edges[f['id']]; centre = (lo[axis] + hi[axis])/2
        lo[axis] = min(centre, edge)-.1; hi[axis] = max(centre, edge)+.1
        void = trimesh.boolean.union([cavity, box(hi-lo, lo)], engine='manifold')
        pocket_hits.extend(dict(fijacion=f['id'], **h) for h in intersections(void, {'camara_y_puertos': wet}))
    report = dict(revision=c['revision'], pruebas_superadas=False, piezas=10, fijaciones=5,
                  colisiones_piezas=parts, colisiones_referencias=physical,
                  colisiones_entre_referencias=ref_pairs, colisiones_contexto=context_hits,
                  contexto_excluido=list(removed), captura_cartuchos=capture,
                  ventanas_tubo_locales=windows, sondas_puertos=probes,
                  mantenimiento_local=operations, inserciones_tuercas=nuts, accesos_herramienta=tools,
                  herrajes_en_camara_humeda=wet_hits, cavidades_tuerca_abiertas_a_humedad=pocket_hits,
                  anclajes_vitrina_modelados=False,
                  rutas_anchas_integradas=False, desconexion_inicial_validada=False,
                  ventilacion_deposito_modelada=False, sellado_validado=False,
                  resistencia_captura_validada=False, fabricacion_liberada=False, ensayos_fisicos=0)
    file = out / 'verificacion-conexiones.json'
    file.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    assert not (parts or physical or ref_pairs or context_hits or wet_hits or pocket_hits), report
    assert all(not r['interferencias'] for r in windows + operations + probes + nuts + tools), report
    report['pruebas_superadas'] = True
    file.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'revision':c['revision'], 'piezas':10, 'puertos':6, 'pares_m3':5,
                      'capturas_axiales_geometricas':6, 'operaciones_locales':8,
                      'contexto_m9_libre_sin_rutas_anteriores':True, 'ensayos_fisicos':0}, ensure_ascii=False))


if __name__ == '__main__':
    main()
