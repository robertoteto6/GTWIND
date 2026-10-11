"""P5: ten analytic manifold parts coexisting with the six P1/P2 candidates.

World coordinates in mm; all historical sources remain immutable. No mesh is
wrapped in STEP. The remaining 81 printed parts are explicitly mesh references.
"""
import copy
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

import cadquery as cq
import numpy as np
import trimesh

from proyecto import ROOT, read, dump, sha, check_sources
from boquillas_parametricas import cylinder
import boquillas_parametricas as p1
import campana_parametrica as p2
import conjunto_parametrico_p4 as p4
from recorridos_c3 import intersections

CONFIG = 'data/distribuidor-parametrico-p5.json'
OUTPUT = 'outputs/distribuidor-parametrico-p5-20261009'
ZIP = 'distribuidor-parametrico-c3-p5.zip'
APPROVALS = (ZIP, 'manifest.json', 'verificacion-conjunto.json',
             'verificacion-flujo.json', 'verificacion-visor.json', 'verificacion-reproduccion.json')
EDITABLE = ('cad/distribuidor_parametrico_p5.py', 'tests/distribuidor_p5_test.py',
            'tests/distribuidor_p5_visor_test.cjs', 'docs/40-distribuidor-parametrico-c3-p5.md')
SOURCE_PATHS = {'data/c3-conexiones.json', 'data/c3-integracion.json',
    'data/conjunto-parametrico-p4.json', 'cad/conjunto_parametrico_p4.py',
    'cad/boquillas_parametricas.py', 'cad/campana_parametrica.py', 'cad/recorridos_c3.py',
    'cad/generar_conexiones_c3.py', 'cad/generar_integracion_c3.py',
    'cad/generar_extremos_c3.py', 'cad/generar_montaje_c3.py', 'cad/visor_vitrina.html'}


def resolve_inputs(path=None):
    active, base = p4.resolve_inputs()
    c = read(path or ROOT / CONFIG)
    for key, value in dict(revision='C3-P5', referencia='C3-M12', electronica='C3-E1',
            unidades='mm', salida=OUTPUT, sustituye_montaje=False,
            fabricacion_liberada=False, niebla_habilitada=False).items():
        if c.get(key) != value or (value is False and c.get(key) is not False):
            raise ValueError('P5: referencia, salida, unidades o permisos incompatibles: ' + key)
    if {e['ruta'] for e in c['fuentes']} != SOURCE_PATHS:
        raise ValueError('Cierre de fuentes P5 incompleto')
    check_sources(c['fuentes'])
    # This migration preserves the registered external geometry. Variants require
    # another candidate; comparison thresholds cannot be relaxed by editing JSON.
    if c['parametros'] != dict(tolerancia_exportacion_mm=.01, tolerancia_angular_rad=.05,
            margen_sonda_radial_mm=.08, paso_mantenimiento_mm=.25,
            limite_diferencia_simetrica_porcentaje=2.5):
        raise ValueError('P5 conserva criterios digitales declarados')
    nominal = read(ROOT / CONFIG)
    if c['geometria'] != nominal['geometria']:
        raise ValueError('Geometría de migración diferente de la referencia registrada')
    out = ROOT / OUTPUT
    if out.exists() and (not (out / 'parametros-resueltos.json').exists()
            or read(out / 'parametros-resueltos.json').get('revision') != 'C3-P5'):
        raise ValueError('Salida P5 ocupada por otro estudio')
    return active, c, base


def box(spec):
    return p2.box(spec['dimensiones_mm'], spec['origen_mm'])


def hexagon(af, length, start, direction):
    # Match the original hex orientation, using an exact planar wire.
    rotation = trimesh.geometry.align_vectors([0, 0, 1], direction)[:3, :3]
    vertices = [cq.Vector(*(np.asarray(start) + rotation @ np.array([
        af / math.sqrt(3) * math.cos(a), af / math.sqrt(3) * math.sin(a), 0])))
        for a in np.linspace(math.pi / 6, 2 * math.pi + math.pi / 6, 7)]
    return cq.Solid.extrudeLinear(cq.Wire.makePolygon(vertices), [],
                                 cq.Vector(*(length * np.asarray(direction))))


def joint_void(f, slot_axis, edge):
    origin, axis = np.array(f['origen_mm']), np.array(f['direccion'])
    depth = float((np.array(f['tuerca_inicio_mm']) - origin) @ axis)
    pilot = cylinder(6.5, .15, origin - .15 * axis, axis).fuse(
        cq.Solid.makeCone(3.25, 1.8, 1.7, cq.Vector(*origin), cq.Vector(*axis)),
        cylinder(3.6, f['longitud_mm'] + .3, origin + 1.7 * axis, axis))
    cavity = hexagon(5.9, 2.6, origin + (depth - .1) * axis, axis)
    lo, hi = p2.bounds(cavity)
    center = (lo[slot_axis] + hi[slot_axis]) / 2
    lo[slot_axis], hi[slot_axis] = min(center, edge) - .1, max(center, edge) + .1
    return pilot, cavity.fuse(p2.box(hi - lo, lo))


def cartridge(x, g):
    s = cylinder(g['exterior_inserto_mm'], g['longitud_inserto_mm'], (x, 83, 64), (0, 1, 0)).fuse(
        cylinder(g['exterior_brida_mm'], g['longitud_brida_mm'], (x, 87, 64), (0, 1, 0)),
        cylinder(g['exterior_espiga_mm'], g['longitud_espiga_mm'], (x, 75, 64), (0, 1, 0)))
    for y in (77, 80):
        s = s.fuse(cq.Solid.makeCone(2.2, 2.4, .8, cq.Vector(x, y, 64), cq.Vector(0, 1, 0)),
            cq.Solid.makeCone(2.4, 2.2, .4, cq.Vector(x, y + .8, 64), cq.Vector(0, 1, 0)))
    return s.cut(cylinder(g['interior_espiga_mm'], 8.2, (x, 74.9, 64), (0, 1, 0)),
                 cylinder(g['interior_inserto_mm'], 13.2, (x, 83, 64), (0, 1, 0))).clean()


def module_solids(c, cat):
    g = c['geometria']
    nominal = read(ROOT / 'data/c3-conexiones.json')
    xs, inlet = nominal['centros_puertos_frontales_x_mm'], nominal['centro_entrada_x_mm']
    body, lid = box(g['cuerpo']).cut(box(g['camara'])), box(g['tapa'])
    front, back = box(g['reten_frontal']), box(g['reten_entrada'])
    for x in xs:
        body = body.cut(cylinder(nominal['socket_mm'], 7, (x, 89, 64), (0, 1, 0)),
                        cylinder(nominal['paso_cuerpo_mm'], 10, (x, 96, 64), (0, 1, 0)))
        front = front.cut(cylinder(nominal['retenedor_abertura_mm'], 3.2, (x, 83.9, 64), (0, 1, 0)))
    body = body.cut(cylinder(nominal['socket_mm'], 7, (inlet, 133, 64), (0, -1, 0)),
                    cylinder(nominal['paso_cuerpo_mm'], 8, (inlet, 126, 64), (0, -1, 0)))
    back = back.cut(cylinder(nominal['retenedor_abertura_mm'], 3.2, (inlet, 134.9, 64), (0, 1, 0)))
    others = {'n2_tapa': lid, 'n2_reten_frontal': front, 'n2_reten_entrada': back}
    edges = {'n2_reten_frontal_1': ('n2_reten_frontal', 0, 44),
             'n2_reten_frontal_2': ('n2_reten_frontal', 0, 114),
             'n2_reten_entrada': ('n2_reten_entrada', 0, 114),
             'n2_tapa_1': ('n2_tapa', 1, 132), 'n2_tapa_2': ('n2_tapa', 1, 132)}
    pockets = []
    for f in cat['fijaciones']:
        if f['id'] not in edges:
            continue
        other, slot_axis, edge = edges[f['id']]
        pilot, pocket = joint_void(f, slot_axis, edge)
        body = body.cut(pilot, pocket)
        others[other] = others[other].cut(pilot)
        pockets.append((f['id'], pocket))
    gasket = box(g['junta_exterior']).cut(box(g['junta_interior']))
    body, others['n2_tapa'] = body.cut(gasket), others['n2_tapa'].cut(gasket)
    for p in g['pilotos_marco']:
        pilot = cylinder(p['diametro_mm'], p['longitud_mm'], p['origen_mm'])
        body, others['n2_tapa'] = body.cut(pilot), others['n2_tapa'].cut(pilot)
    solids = {'n2_distribuidor': body, **others}
    for i, x in enumerate(xs, 1):
        solids['n2_cartucho_T' + str(i)] = cartridge(x, g['cartucho'])
    solids['n2_cartucho_COMUN'] = cartridge(100, g['cartucho']).rotate(
        (0, 0, 0), (0, 0, 1), 180).translate((100 + inlet, 222, 0))
    solids = {n: s.clean() for n, s in solids.items()}
    if len(pockets) != 5 or len(solids) != 10 or any(
            not s.isValid() or len(s.Solids()) != 1 for s in solids.values()):
        raise ValueError('Módulo P5 incompleto o sólidos no válidos')
    return solids, pockets


def export_mesh(solid, path):
    solid.exportStl(str(path), tolerance=.01, angularTolerance=.05, relative=False, ascii=False)
    mesh = trimesh.load_mesh(path)
    if not mesh.is_volume or len(mesh.split()) != 1:
        raise ValueError('STL no cerrado: ' + path.name)
    return mesh


def part_check(name, solid, loaded, mesh, reference):
    if not loaded.isValid() or len(loaded.Solids()) != 1 or abs(loaded.Volume() - solid.Volume()) > 1e-5:
        raise ValueError('STEP divergente: ' + name)
    if not np.allclose(p2.bounds(loaded), p2.bounds(solid), atol=1e-6):
        raise ValueError('STEP desplazado: ' + name)
    if not np.allclose(mesh.bounds, p2.bounds(solid), atol=.025):
        raise ValueError('Dimensiones STL divergentes: ' + name)
    if not np.allclose(reference.bounds, p2.bounds(solid), atol=.025):
        raise ValueError('Exterior M12 diferente: ' + name)
    parity = abs(mesh.volume - solid.Volume()) / solid.Volume() * 100
    diff = sum(abs(trimesh.boolean.difference([a, b], engine='manifold').volume)
               for a, b in ((mesh, reference), (reference, mesh))) / reference.volume * 100
    if parity > .5 or diff > 2.5:
        raise ValueError('Paridad o diferencia M12 fuera de criterio: ' + name)
    return dict(id=name, solido_valido=True, step_recargado=True, volumen_mm3=solid.Volume(),
        limites_mundo_mm=p2.bounds(solid).tolist(), paridad_stl_porcentaje=parity,
        diferencia_simetrica_m12_porcentaje=diff)


def module_checks(world, physical, c, pockets, out):
    nominal = read(ROOT / 'data/c3-conexiones.json')
    xs, inlet = nominal['centros_puertos_frontales_x_mm'], nominal['centro_entrada_x_mm']
    lumen = p2.box((53.84, 21.84, 8.84), (50.08, 104.08, 60.08))
    probe_parts = []
    for i, x in enumerate(xs, 1):
        probe_parts.append(('T' + str(i), cylinder(3.04, 38, (x, 75, 64), (0, 1, 0))))
    probe_parts.append(('COMUN', cylinder(3.04, 29, (inlet, 147, 64), (0, -1, 0))))
    lumen = lumen.fuse(*(s for _, s in probe_parts)).clean()
    if len(lumen.Solids()) != 1:
        raise ValueError('Las seis sondas no llegan a una cámara compartida continua')
    probe = export_mesh(lumen, out / 'sonda-camara-seis-puertos.stl')
    hits = intersections(probe, {**world, **physical})
    if hits:
        raise ValueError('Paso de seis puertos bloqueado: ' + str(hits))
    capture, operations, pocket_rows, wall_rows = [], [], [], []
    module = {n: m for n, m in world.items() if n.startswith('n2_')}
    for label, _ in probe_parts:
        name = 'n2_cartucho_' + label
        retainer = 'n2_reten_entrada' if label == 'COMUN' else 'n2_reten_frontal'
        axis = np.array([0, 1 if label == 'COMUN' else -1, 0])
        witness = module[name].copy().apply_translation(axis * .5)
        blockers = intersections(witness, {retainer: module[retainer]})
        if not blockers:
            raise ValueError('Brida sin captura exterior: ' + label)
        capture.append(dict(puerto=label, desplazamiento_mm=(axis * .5).tolist(),
                            testigo_interferencia=blockers, resistencia_validada=False))
        targets = {n: m for n, m in module.items() if n not in (name, retainer)}
        checks = []
        for distance in np.linspace(0, 24, 97):
            checks.extend(intersections(module[name].copy().apply_translation(axis * distance), targets))
        operations.append(dict(id=name, posiciones=97, paso_mm=.25,
            desplazamiento_mm=(axis * 24).tolist(), interferencias=checks,
            estado='Módulo en banco; retenedor propio, juntas de puerto y tubos retirados.',
            barrido_continuo=False))
        x = inlet if label == 'COMUN' else xs[int(label[1:]) - 1]
        y = 143 if label == 'COMUN' else 79
        # Positive wall witness at the narrow barb; a widened/missing bore fails.
        wide = export_mesh(cylinder(3.6, 1, (x, y, 64), (0, 1, 0)), out / 'sonda-pared.stl')
        contact = intersections(wide, {name: module[name]}, threshold=.001)
        if not contact:
            raise ValueError('Pared de espiga no detectada: ' + label)
        wall_rows.append(dict(puerto=label, diametro_testigo_mm=3.6, pared_detectada=contact))
    for name, delta in [('n2_reten_frontal', [0, -8, 0]),
                        ('n2_reten_entrada', [0, 8, 0]), ('n2_tapa', [0, 0, 20])]:
        steps = int(np.linalg.norm(delta) / .25) + 1
        hits = []
        for f in np.linspace(0, 1, steps):
            hits.extend(intersections(module[name].copy().apply_translation(np.array(delta) * f),
                                      {n: m for n, m in module.items() if n != name}))
        operations.append(dict(id=name, posiciones=steps, paso_mm=.25, desplazamiento_mm=delta,
            interferencias=hits, estado='Módulo en banco; marco, tornillos, juntas y tubos retirados.',
            barrido_continuo=False))
    wet = p2.box((54, 22, 9), (50, 104, 60))
    for x in xs:
        wet = wet.fuse(cylinder(6.8, 6, (x, 90, 64), (0, 1, 0)),
                       cylinder(4.4, 10, (x, 96, 64), (0, 1, 0)))
    wet = wet.fuse(cylinder(6.8, 6, (inlet, 132, 64), (0, -1, 0)),
                   cylinder(4.4, 8, (inlet, 126, 64), (0, -1, 0)))
    for name, pocket in pockets:
        volume = pocket.intersect(wet).Volume()
        pocket_rows.append(dict(id=name, volumen_interseccion_mm3=volume,
            interferencias=[] if volume < 1e-6 else [dict(pieza='camara_y_puertos', volumen_mm3=volume)]))
    p4.reject_hits(operations, 'Mantenimiento local del distribuidor bloqueado')
    p4.reject_hits(pocket_rows, 'Cavidad de tuerca comunicada con sonda húmeda')
    return dict(puertos=[n for n, _ in probe_parts], sonda_compartida_continua=True,
        diametro_sonda_mm=3.04, margen_radial_mm=.08, interferencias_sonda=[],
        captura_cartuchos=capture, testigos_pared=wall_rows, mantenimiento=operations,
        cavidades_tuerca=pocket_rows, sellado_validado=False, retencion_tubo_flexible_validada=False)


def generate(active, c, base):
    out = ROOT / OUTPUT
    out.mkdir(parents=True, exist_ok=True)
    dump(out / 'parametros-resueltos.json', c)
    ncfg, hcfg = copy.deepcopy(base['boquillas']), copy.deepcopy(base['campana'])
    ncfg['salida'], hcfg['salida'] = OUTPUT + '/boquillas', OUTPUT + '/campana'
    print('Reconstruyendo boquillas, campana y diez piezas del distribuidor…', flush=True)
    p1.generate(active, ncfg)
    nr = p1.verify(active, ncfg)
    p2.generate(active, hcfg)
    hr = p2.verify(active, hcfg)
    cat, world, refs = p2.reference_assembly(active)
    solids, pockets = module_solids(c, cat)
    analytic, checks = {}, []
    entries = []
    (out / 'distribuidor').mkdir(exist_ok=True)
    for name, solid in solids.items():
        step, stl = 'distribuidor/' + name + '.step', 'distribuidor/' + name + '.stl'
        cq.exporters.export(solid, str(out / step))
        mesh = export_mesh(solid, out / stl)
        loaded = cq.importers.importStep(str(out / step)).val()
        checks.append(part_check(name, solid, loaded, mesh, world[name]))
        analytic[name] = (solid, mesh)
        entries.append(dict(id=name, tipo='solido_parametrico', step=step, stl=stl,
            local_a_mundo_mm=np.eye(4).tolist()))
    for spec in ncfg['boquillas']:
        name = spec['id']
        solid = cq.importers.importStep(str(out / 'boquillas' / (name + '.step'))).val()
        mesh = trimesh.load_mesh(out / 'boquillas' / (name + '.stl')).apply_translation(spec['centro_entrada_mm'])
        solid = solid.translate(tuple(spec['centro_entrada_mm']))
        analytic[name] = (solid, mesh)
        entries.append(dict(id=name, tipo='solido_parametrico', step='boquillas/' + name + '.step',
            stl='boquillas/' + name + '.stl', local_a_mundo_mm=trimesh.transformations.translation_matrix(
                spec['centro_entrada_mm']).tolist()))
    solid = cq.importers.importStep(str(out / 'campana/campana_deposito.step')).val()
    mesh = trimesh.load_mesh(out / 'campana/campana_deposito.stl')
    analytic['campana_deposito'] = (solid, mesh)
    entries.append(dict(id='campana_deposito', tipo='solido_parametrico', step='campana/campana_deposito.step',
        stl='campana/campana_deposito.stl', local_a_mundo_mm=np.eye(4).tolist()))
    native = cq.Assembly(name='GTWIND_C3_P5_subconjunto_16_solidos')
    for name, (solid, _) in analytic.items():
        native.add(solid, name=name)
    native.export(str(out / 'subconjunto-16-piezas.step'))
    loaded = cq.importers.importStep(str(out / 'subconjunto-16-piezas.step')).val()
    positions = p4.check_native_placement(loaded, {n: m for n, (_, m) in analytic.items()},
                                        {n: s.Volume() for n, (s, _) in analytic.items()})
    if len(loaded.Solids()) != 16 or not loaded.isValid():
        raise ValueError('STEP integrado P5 incompleto')
    world.update({n: m for n, (_, m) in analytic.items()})
    for inst in cat['instancias']:
        if inst['id'] in analytic:
            continue
        src = ROOT / active['mecanica']['salida'] / '3d' / (inst['pieza'] + '.stl')
        dst = out / 'referencias-m12' / src.name
        dst.parent.mkdir(exist_ok=True)
        shutil.copyfile(src, dst)
        if sha(src) != sha(dst):
            raise ValueError('Malla histórica alterada')
        entries.append(dict(id=inst['id'], tipo='malla_referencia_m12', stl='referencias-m12/' + src.name,
            sha256=sha(src), local_a_mundo_mm=inst['stl_a_mundo_mm']))
    if len(entries) != 97:
        raise ValueError('Catálogo P5 incompleto')
    print('Comprobando montaje de 97 piezas, 18 servicios y seis conexiones…', flush=True)
    physical = p4.physical_refs(refs)
    installed = p4.installed_checks(world, physical)
    services = p4.service_checks(world, physical)
    capture, maintenance = p4.guide_checks(cat, world)
    hood_reference = p2.reference_assembly(active)[1]['campana_deposito']
    hood_checks = p2.digital_checks(active, hcfg, analytic['campana_deposito'][0],
        world['campana_deposito'], assembly=(cat, {**world, 'campana_deposito': hood_reference}, refs))
    maintenance.append(dict(id='campana_deposito', **hood_checks['mantenimiento']))
    nozzle_lumens = []
    for spec, d in zip(ncfg['boquillas'], ncfg['parametros']['colas_mm']):
        probe = export_mesh(p1.lumen_probe(ncfg['parametros'], d), out / 'sonda-boquilla.stl')
        probe.apply_translation(spec['centro_entrada_mm'])
        nozzle_lumens.append(dict(id=spec['ramal'], cola_mm=d,
            interferencias=intersections(probe, {**world, **physical})))
    p4.reject_hits(nozzle_lumens, 'Boquilla instalada bloqueada')
    module = module_checks(world, physical, c, pockets, out)
    scene = trimesh.load(ROOT / active['mecanica']['salida'] / '3d/vitrina-ensamblada.glb', force='scene')
    for name, (_, mesh) in analytic.items():
        _, geometry = scene.graph[name]
        scene.delete_geometry(geometry)
        new = mesh.copy().apply_scale(.001)
        new.visual.vertex_colors = [34, 147, 169, 255]
        scene.add_geometry(new, node_name=name, geom_name=name)
    scene.metadata.update(revision='C3-P5', units='m', fabricacion_liberada=False)
    scene.export(out / 'conjunto-p5.glb')
    exported = trimesh.load(out / 'conjunto-p5.glb', force='scene')
    if set(exported.graph.nodes_geometry) != set(world) | set(refs) or not np.allclose(
            exported.bounds, [[0, 0, 0], [.4, .24, .21]], atol=1e-6):
        raise ValueError('GLB incompleto o dimensiones exteriores distintas')
    for name, mesh in {**world, **refs}.items():
        transform, geometry = exported.graph[name]
        restored = exported.geometry[geometry].copy().apply_transform(transform).apply_scale(1000)
        if not np.allclose(mesh.bounds, restored.bounds, atol=.0004) or abs(mesh.volume - restored.volume) > .15:
            raise ValueError('Paridad GLB divergente: ' + name)
    air = p1.hydraulic(active, ncfg)
    air.update(revision='C3-P5', geometria='C3-P5', cinco_boquillas_simultaneas=True)
    if air['colas_mm'] != [r['cola_mm'] for r in nozzle_lumens]:
        raise ValueError('Lista T1–T5 divergente entre cálculo y CAD')
    dump(out / 'comparacion-aire.json', air)
    dump(out / 'catalogo.json', dict(revision='C3-P5', piezas=entries, piezas_parametricas=16,
        piezas_malla_referencia=81, fijaciones=cat['fijaciones'], cubierta_transparente=cat['cubierta_transparente'],
        step_subconjunto='subconjunto-16-piezas.step', glb='conjunto-p5.glb',
        unidades_step='mm', unidades_stl='mm', unidades_glb='m', sustituye_montaje=False))
    report = dict(revision='C3-P5', comprobaciones_superadas=True, piezas=97, piezas_parametricas=16,
        referencias_impresas_preservadas=81, solidos_step_recargados=16, posiciones_step=positions,
        fijaciones=len(cat['fijaciones']), colisiones=installed, servicios=services,
        sondas_boquillas=nozzle_lumens, captura_boquillas=capture, mantenimiento=maintenance,
        modulo=module, piezas_distribuidor=checks, boquillas=nr, campana={**hr, **hood_checks},
        paridad_glb_nodos=sorted(exported.graph.nodes_geometry), encaje_fisico_validado=False,
        tolerancias_fabricacion_validadas=False, desconexion_inicial_validada=False,
        sustituye_montaje=False, fabricacion_liberada=False, niebla='OFF', ensayos_fisicos=0)
    dump(out / 'verificacion-conjunto.json', report)
    # Reuse the established offline renderer, adjusting all labels and links.
    p4.prepare_viewer(out, world, refs, analytic, report)
    html = (out / 'visor-conjunto.html').read_text().replace('C3-P4', 'C3-P5')
    html = html.replace('Cinco boquillas y campana candidatas en M12', 'Boquillas, campana y distribuidor editables en M12')
    html = html.replace('Seis piezas nuevas', 'Dieciséis piezas editables')
    html = html.replace('cinco boquillas y campana paramétricas. Negro: 91 piezas',
                        '16 piezas paramétricas. Negro: 81 piezas')
    html = html.replace('Seis sólidos STEP recargados', '16 sólidos STEP recargados')
    html = html.replace('seis operaciones de mantenimiento', '15 operaciones de mantenimiento')
    html = html.replace('subconjunto-seis-piezas.step', 'subconjunto-16-piezas.step')
    html = html.replace('STEP de seis piezas', 'STEP de 16 piezas').replace('conjunto-p4.glb', 'conjunto-p5.glb')
    (out / 'visor-conjunto.html').write_text(html)
    (out / 'LEEME.md').write_text((ROOT / EDITABLE[-1]).read_text())
    return report


def input_names(active, c):
    return p4.input_names(active, c) | SOURCE_PATHS


def package(active, c):
    out = ROOT / OUTPUT
    names = input_names(active, c) | set(EDITABLE) | set(p4.EDITABLE) | {
        CONFIG, 'AGENTS.md', 'gtwind.py', 'cad/proyecto.py', 'data/proyecto-activo.json',
        'cad/requirements-piloto.lock.txt', 'cad/requirements-piloto.txt'}
    names.update(str(p.relative_to(ROOT)) for p in out.rglob('*') if p.is_file()
                 and p.name not in (ZIP, 'manifest.json'))
    entries = [dict(ruta=n, sha256=sha(ROOT / n)) for n in sorted(names)]
    dump(out / 'manifest.json', dict(revision='C3-P5', archivos=entries,
        entorno='cad/requirements-piloto.lock.txt', fuentes_editables=True, fabricacion_liberada=False))
    with zipfile.ZipFile(out / ZIP, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in sorted(names | {OUTPUT + '/manifest.json'}):
            z.write(ROOT / n, n)
    import hashlib
    with zipfile.ZipFile(out / ZIP) as z:
        if z.testzip() is not None or any(hashlib.sha256(z.read(e['ruta'])).hexdigest() != e['sha256'] for e in entries):
            raise ValueError('Paquete P5 inconsistente')


def reproduce():
    out = ROOT / OUTPUT
    expected = read(out / 'verificacion-conjunto.json')
    air = read(out / 'comparacion-aire.json')
    with tempfile.TemporaryDirectory(prefix='gtwind-p5-repro-') as directory:
        work = Path(directory)
        with zipfile.ZipFile(out / ZIP) as z:
            z.extractall(work)
        shutil.rmtree(work / OUTPUT)
        fixture = work / 'outputs/registro-fixture.json'
        fixture.write_text('{"presion_pa":null,"caudal_l_min":0}\n')
        prior = fixture.read_bytes()
        command = [sys.executable, 'gtwind.py', 'distribuidor-parametrico']
        result = subprocess.run(command, cwd=work, capture_output=True, text=True)
        if result.returncode:
            raise RuntimeError(result.stdout + result.stderr)
        if expected != read(work / OUTPUT / 'verificacion-conjunto.json') or air != read(work / OUTPUT / 'comparacion-aire.json'):
            raise ValueError('Geometría, interfaces o cálculo P5 no reproducibles')
        saved = sha(work / OUTPUT / ZIP)
        with (work / 'cad/distribuidor_parametrico_p5.py').open('a') as f:
            f.write('\ndef module_checks(*args):\n    raise ValueError("FALLO_INYECTADO_P5")\n')
        failed = subprocess.run(command, cwd=work, capture_output=True, text=True)
        if failed.returncode == 0 or 'FALLO_INYECTADO_P5' not in failed.stderr:
            raise ValueError('Fallo de comprobación no rechazado')
        if read(work / OUTPUT / 'verificacion-flujo.json')['resultado'] != 'fallido' or any(
                (work / OUTPUT / n).exists() for n in APPROVALS if n != 'verificacion-flujo.json'):
            raise ValueError('Fallo conserva aprobaciones antiguas')
        if fixture.read_bytes() != prior or not any(sha(p) == saved for p in (work / 'outputs/historico').glob('*.zip')):
            raise ValueError('Registro o entrega anterior no preservados')
    dump(out / 'verificacion-reproduccion.json', dict(revision='C3-P5', reconstruccion_desde_zip=True,
        geometria_e_interfaces_recalculadas=True, calculo_identico=True,
        registro_cero_y_null_preservado=True, fallo_inyectado_sin_aprobaciones=True,
        entrega_anterior_archivada=True, fabricacion_liberada=False))


def run(browser=False, reconstruction=False):
    from gtwind import records, archive_delivery
    active, c, base = resolve_inputs()
    out = ROOT / OUTPUT
    inputs = input_names(active, c) | set(EDITABLE) | {CONFIG, 'data/proyecto-activo.json', 'gtwind.py', 'cad/proyecto.py'}
    before = {n: sha(ROOT / n) for n in inputs}
    preserved = records()
    started = time.monotonic()
    archive_delivery(out, ZIP)
    out.mkdir(parents=True, exist_ok=True)
    for n in APPROVALS:
        (out / n).unlink(missing_ok=True)
    try:
        report = generate(active, c, base)
        subprocess.run([sys.executable, 'tests/distribuidor_p5_test.py'], cwd=ROOT, check=True)
        if browser:
            subprocess.run([os.environ.get('GTWIND_NODE', 'node'), 'tests/distribuidor_p5_visor_test.cjs'], cwd=ROOT, check=True)
        result = dict(revision='C3-P5', resultado='superado', piezas=97, piezas_parametricas=16,
            piezas_m12_preservadas=81, servicios=18, puertos=6, operaciones_mantenimiento=15,
            fuentes_preservadas=True, registros_preservados=len(preserved),
            navegador_verificado=browser, reconstruccion_desde_zip=False,
            fabricacion_liberada=False, niebla='OFF', ensayos_fisicos=0)
        if records() != preserved or any(sha(ROOT / n) != h for n, h in before.items()):
            raise ValueError('Referencias o registros alterados durante P5')
        dump(out / 'verificacion-flujo.json', result)
        package(active, c)
        if reconstruction:
            reproduce()
            result['reconstruccion_desde_zip'] = True
        if records() != preserved or any(sha(ROOT / n) != h for n, h in before.items()):
            raise ValueError('Referencias o registros alterados durante el empaquetado P5')
        result['segundos'] = round(time.monotonic() - started, 2)
        dump(out / 'verificacion-flujo.json', result)
        package(active, c)
        print(json.dumps({**result, 'paquete': OUTPUT + '/' + ZIP}, ensure_ascii=False, indent=2))
    except Exception as error:
        for n in APPROVALS:
            (out / n).unlink(missing_ok=True)
        for sub in ('boquillas', 'campana'):
            (out / sub / 'verificacion-cad.json').unlink(missing_ok=True)
        dump(out / 'verificacion-flujo.json', dict(revision='C3-P5', resultado='fallido',
            error=str(error), fabricacion_liberada=False, niebla='OFF'))
        raise
