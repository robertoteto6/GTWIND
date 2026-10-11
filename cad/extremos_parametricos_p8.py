"""P8: 46 analytic parts, adding the fifteen air inlet and outlet parts to P7.

World coordinates in mm; all historical sources remain immutable. No mesh is
wrapped in STEP. The remaining 51 printed parts are explicitly mesh references.
"""
import copy
import itertools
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
import distribuidor_parametrico_p5 as p5
import soportes_parametricos_p6 as p6
import mastiles_parametricos_p7 as p7
from recorridos_c3 import intersections

CONFIG = 'data/extremos-parametricos-p8.json'
REFERENCE = 'data/extremos-m12-referencia.json'
OUTPUT = 'outputs/extremos-parametricos-p8-20261011'
ZIP = 'extremos-parametricos-c3-p8.zip'
APPROVALS = (ZIP,) + p6.APPROVALS[1:]
EDITABLE = ('cad/extremos_parametricos_p8.py', 'tests/extremos_p8_test.py',
            'tests/extremos_p8_visor_test.cjs', 'docs/49-extremos-parametricos-c3-p8.md')
SOURCE_PATHS = p7.SOURCE_PATHS | {p7.CONFIG, 'cad/mastiles_parametricos_p7.py', REFERENCE,
    'cad/generar_compacta.py'}
GAUGE = .1  # radial margin of every air gauge and wall witness, mm
GLB_ROUNDING = 1.5e-5  # mm, float32 half-ulp for coordinates between 0.25 and 0.5 m
export_mesh = p6.export_mesh
part_check = p6.part_check
module_checks = p6.module_checks
support_checks = p6.support_checks
mast_checks = p7.mast_checks


def resolve_inputs(path=None):
    active, c7, base = p7.resolve_inputs()
    c = read(path or ROOT / CONFIG)
    for key, value in dict(revision='C3-P8', referencia='C3-M12', electronica='C3-E1',
            unidades='mm', salida=OUTPUT, sustituye_montaje=False,
            fabricacion_liberada=False, niebla_habilitada=False).items():
        if c.get(key) != value or (value is False and c.get(key) is not False):
            raise ValueError('P8: referencia, salida, unidades o permisos incompatibles: ' + key)
    if {e['ruta'] for e in c['fuentes']} != SOURCE_PATHS:
        raise ValueError('Cierre de fuentes P8 incompleto')
    check_sources(c['fuentes'])
    # Same digital criteria as P6/P7: thresholds cannot be relaxed by editing JSON.
    if c['parametros'] != c7['parametros']:
        raise ValueError('P8 conserva criterios digitales declarados')
    nominal = read(ROOT / REFERENCE)
    if nominal['revision'] != 'C3-M12' or c['geometria'] != nominal['geometria']:
        raise ValueError('Geometría de migración diferente de la referencia registrada')
    out = ROOT / OUTPUT
    if out.exists() and (not (out / 'parametros-resueltos.json').exists()
            or read(out / 'parametros-resueltos.json').get('revision') != 'C3-P8'):
        raise ValueError('Salida P8 ocupada por otro estudio')
    return active, c, base


def joints(g):
    """Every declared fixation with the pocket type of its group."""
    return [dict(row, **{k: v for k, v in group.items() if k != 'fijaciones'})
            for group in g['uniones'] for row in group['fijaciones']]


def joint_voids(j, f):
    """Voids for the part holding the nut and, where a second part is clamped, its plain pilot."""
    origin, axis = np.array(f['origen_mm']), np.array(f['direccion'])
    depth = float((np.array(f['tuerca_inicio_mm']) - origin) @ axis)
    if j['tipo'] == 'ranura':  # M4: countersunk pilot, hexagon and side entry up to the outer edge
        pilot, pocket = p5.joint_void(f, j['eje_ranura'], j['borde_mm'])
        return [pilot, pocket], [pilot]
    if j['tipo'] == 'receptor':  # M1: the screw arrives from the far side of the captive nut
        start = origin + (depth + 2.5) * axis
        cavity = p5.hexagon(5.9, 2.6, start, -axis)
        lo, hi = p2.bounds(cavity)
        a, centre = j['eje_ranura'], start[j['eje_ranura']]
        lo[a], hi[a] = min(centre, j['borde_mm']) - .1, max(centre, j['borde_mm']) + .1
        return [cavity, p2.box(hi - lo, lo), cylinder(3.6, 16, start + 4 * axis, -axis)], []
    if j['tipo'] == 'axial':  # M1: hexagon open along the screw axis, loaded before assembly
        return [p5.hexagon(5.9, j['fondo_tuerca_mm'], origin + (depth - .1) * axis, axis),
                cylinder(3.6, j['taladro_longitud_mm'], origin + j['taladro_inicio_mm'] * axis, axis)], []
    return [], []  # 'cabeza': fan screws; their clearances are plain cylinders of the part


def pattern(spec):
    """Origins of a rectangular array of equal boxes."""
    counts = [range(n) for n in spec['cuenta']]
    return [np.array(spec['origen']) + np.array(spec['paso']) * np.array(index) for index in itertools.product(*counts)]


def end_solids(c, cat):
    """Rebuild the D1 bodies with their M1 and M4 joints: add, cut, add bosses, cut joints, cut seats."""
    g, fix = c['geometria'], {f['id']: f for f in cat['fijaciones']}
    box = lambda spec: p2.box(*spec)
    cyl = lambda spec: cylinder(*spec)
    solids = {}
    for part in g['piezas']:
        body = box(part['suma'][0])
        if part['suma'][1:]:
            body = body.fuse(*map(box, part['suma'][1:]))
        voids = [box(s) for s in part.get('resta', [])] + [cyl(s) for s in part.get('resta_cilindros', [])]
        if 'patron_resta' in part:
            voids += [p2.box(part['patron_resta']['hueco'], origin) for origin in pattern(part['patron_resta'])]
        if voids:
            body = body.cut(*voids)
        if part.get('suma_tardia'):
            body = body.fuse(*map(box, part['suma_tardia']))
        voids = []
        for j in joints(g):
            if part['id'] in (j['pieza'], j.get('otra')):
                voids += joint_voids(j, fix[j['id']])[j['pieza'] != part['id']]
        voids += [box(s) for s in part.get('resta_final', [])] + [cyl(s) for s in part.get('resta_final_cilindros', [])]
        if voids:
            body = body.cut(*voids)
        solids[part['id']] = body.clean()
    if len(solids) != 15 or any(not s.isValid() or len(s.Solids()) != 1 for s in solids.values()):
        raise ValueError('Extremos P8 incompletos o sólidos no válidos')
    return solids


def module_solids(c, cat):
    solids, pockets = p7.module_solids(read(ROOT / p7.CONFIG), cat)
    solids.update(end_solids(c, cat))
    return solids, pockets


def sweep(name, moving, targets, delta, state, reject=True):
    steps = max(2, math.ceil(np.linalg.norm(delta) / .25) + 1)
    hits = []
    for fraction in np.linspace(0, 1, steps):
        for n, mesh in moving.items():
            translated = mesh.copy().apply_translation(np.asarray(delta) * fraction)
            hits.extend(dict(posicion_mm=round(float(np.linalg.norm(delta) * fraction), 4), movil=n, **h)
                        for h in intersections(translated, targets))
    row = dict(id=name, posiciones=steps, paso_mm=.25, desplazamiento_mm=[float(v) for v in delta],
        interferencias=hits, estado=state, barrido_continuo=False)
    if reject:
        p4.reject_hits([row], 'Mantenimiento P8 bloqueado')
    return row


def gauge_mesh(spec, margin):
    """Bodies filling each declared opening, grown or shrunk across the flow axis."""
    axis = spec['eje']
    if 'diametro_mm' in spec:
        direction = np.eye(3)[axis]
        body = trimesh.creation.cylinder(radius=spec['diametro_mm'] / 2 + margin, height=spec['longitud_mm'], sections=180)
        body.apply_transform(trimesh.geometry.align_vectors((0, 0, 1), direction))
        return [body.apply_translation(np.array(spec['origen_mm']) + direction * spec['longitud_mm'] / 2)]
    size, origin = np.array(spec['abertura'][0], float), np.array(spec['abertura'][1], float)
    grow = np.where(np.arange(3) == axis, 0, margin)
    origins = pattern(dict(spec['patron'], origen=origin)) if 'patron' in spec else [origin]
    return [trimesh.creation.box(extents=size + 2 * grow).apply_translation(o + size / 2) for o in origins]


def air_checks(g, world, out, only=None):
    """Each air opening admits a gauge 0.1 mm smaller per side; a witness 0.1 mm larger must find a wall."""
    rows = []
    for spec in g['pasos_aire']:
        if only and spec['id'] not in only:
            continue
        targets = {n: world[n] for n in spec['piezas']}
        gauges = gauge_mesh(spec, -GAUGE)
        probe = trimesh.util.concatenate(gauges)
        probe.export(out / 'sonda-aire.stl')
        if intersections(probe, targets):
            raise ValueError('Paso de aire bloqueado: ' + spec['id'])
        missing = sum(not intersections(witness, targets, threshold=.002) for witness in gauge_mesh(spec, GAUGE))
        if missing:
            raise ValueError('Pared de paso de aire no detectada: ' + spec['id'])
        if 'diametro_mm' in spec:
            section = math.pi * spec['diametro_mm'] ** 2 / 4
        else:
            section = float(np.prod(np.delete(spec['abertura'][0], spec['eje']))) * len(gauges)
        rows.append(dict(id=spec['id'], piezas=spec['piezas'], eje='XYZ'[spec['eje']], aberturas=len(gauges),
            seccion_nominal_mm2=round(section, 3), margen_sonda_mm=GAUGE, interferencias=[], pared_detectada=True))
    return rows


def fastener_checks(g, fix, world, physical, groups=None):
    """Installed seats of the 38 end fixations, and bench insertion of their 34 captive nuts.

    A group may declare a registered M12 defect: its nuts must then still be blocked,
    so the declaration cannot outlive a correction or hide a different result.
    """
    seats, nuts = [], []
    selected = [j for j in joints(g) if not groups or j['grupo'] in groups]
    for j in selected:
        f = fix[j['id']]
        owners = {n: world[n] for n in (j['pieza'], j.get('otra')) if n}
        seats.append(dict(id=j['id'], grupo=j['grupo'], interferencias=sum(
            (intersections(physical[f[k]], owners) for k in ('tornillo', 'tuerca')), [])))
    p4.reject_hits(seats, 'Asiento de extremo bloqueado')
    for j in selected:
        if j['tipo'] == 'cabeza':
            continue
        f, delta = fix[j['id']], np.zeros(3)
        nut = physical[f['tuerca']]
        if j['tipo'] == 'axial':
            delta = np.array(f['direccion']) * (j['fondo_tuerca_mm'] + 5)
        else:
            a = j['eje_ranura']
            centre = nut.bounds.mean(axis=0)[a]
            delta[a] = j['borde_mm'] - centre + (-5 if j['borde_mm'] < centre else 5)
        declared = j.get('incidencia_m12')
        row = sweep(j['id'], {f['tuerca']: nut}, {j['pieza']: world[j['pieza']]}, delta,
            'Pieza aislada en banco; tornillos y todos los demás componentes retirados. Trayectoria nominal de tuerca M3.',
            reject=not declared)
        if declared:
            hits = row.pop('interferencias')
            if not hits:
                raise ValueError('Incidencia M12 declarada que ya no se reproduce: ' + j['id'])
            row.update(interferencias=[], incidencia_m12=declared, bloqueo_desde_mm=hits[0]['posicion_mm'],
                interferencia_maxima_mm3=max(h['volumen_interseccion_mm3'] for h in hits))
        nuts.append(dict(grupo=j['grupo'], pieza=j['pieza'], resultado='bloqueada' if declared else 'libre', **row))
    return seats, nuts


def service_check(spec, fix, world, physical):
    """One declared removal in the installed assembly: only its screws and the listed references are absent."""
    removed = {fix[i]['tornillo'] for i in spec['tornillos_retirados']} | set(spec['referencias_excluidas'])
    objects = {**world, **physical}
    targets = {n: m for n, m in objects.items() if n != spec['pieza'] and n not in removed}
    operation = sweep(spec['id'], {spec['pieza']: world[spec['pieza']]}, targets, spec['desplazamiento_mm'], spec['estado'])
    operation.update(componentes_retirados=sorted(removed), obstaculos_comprobados=len(targets))
    return operation


def end_checks(cat, world, physical, c, out):
    g, fix = c['geometria'], {f['id']: f for f in cat['fijaciones']}
    air = air_checks(g, world, out)
    seats, nuts = fastener_checks(g, fix, world, physical)
    operations = [service_check(spec, fix, world, physical) for spec in g['servicio']]
    if (len(air), len(seats), len(nuts), len(operations)) != (9, 38, 34, 5):
        raise ValueError('Comprobaciones de extremos incompletas')
    blocked = [n['id'] for n in nuts if n['resultado'] == 'bloqueada']
    return dict(pasos_aire=air, fijaciones=seats, inserciones_tuercas=nuts, mantenimiento=operations,
        tuercas_sin_trayectoria_m12=blocked, sellado_validado=False, acceso_herramienta_validado=False, caudal_y_perdidas_validados=False)


def generate(active, c, base):
    out = ROOT / OUTPUT
    out.mkdir(parents=True, exist_ok=True)
    dump(out / 'parametros-resueltos.json', c)
    ncfg, hcfg = copy.deepcopy(base['boquillas']), copy.deepcopy(base['campana'])
    ncfg['salida'], hcfg['salida'] = OUTPUT + '/boquillas', OUTPUT + '/campana'
    print('Reconstruyendo 46 piezas analíticas: boquillas, campana, distribuidor, soportes, mástiles y extremos de aire…', flush=True)
    p1.generate(active, ncfg)
    nr = p1.verify(active, ncfg)
    p2.generate(active, hcfg)
    hr = p2.verify(active, hcfg)
    cat, world, refs = p2.reference_assembly(active)
    solids, pockets = module_solids(c, cat)
    c7 = read(ROOT / p7.CONFIG)
    folders = {**{row['id']: 'mastiles/' for row in c7['geometria']['mastiles']},
               **{part['id']: 'extremos/' for part in c['geometria']['piezas']}}
    analytic, checks = {}, []
    entries = []
    for folder in ('distribuidor', 'mastiles', 'extremos'):
        (out / folder).mkdir(exist_ok=True)
    for name, solid in solids.items():
        folder = folders.get(name, 'distribuidor/')
        step, stl = folder + name + '.step', folder + name + '.stl'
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
    native = cq.Assembly(name='GTWIND_C3_P8_subconjunto_46_solidos')
    for name, (solid, _) in analytic.items():
        native.add(solid, name=name)
    native.export(str(out / 'subconjunto-46-piezas.step'))
    loaded = cq.importers.importStep(str(out / 'subconjunto-46-piezas.step')).val()
    positions = p4.check_native_placement(loaded, {n: m for n, (_, m) in analytic.items()},
                                        {n: s.Volume() for n, (s, _) in analytic.items()})
    if len(loaded.Solids()) != 46 or not loaded.isValid():
        raise ValueError('STEP integrado P8 incompleto')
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
        raise ValueError('Catálogo P8 incompleto')
    print('Comprobando montaje de 97 piezas, 18 servicios, seis conexiones, mástiles y pasos de aire…', flush=True)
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
    supports = support_checks(cat, world, physical, read(ROOT / p6.CONFIG), out)
    masts = mast_checks(cat, world, physical, c7, out)
    ends = end_checks(cat, world, physical, c, out)
    scene = trimesh.load(ROOT / active['mecanica']['salida'] / '3d/vitrina-ensamblada.glb', force='scene')
    for name, (_, mesh) in analytic.items():
        _, geometry = scene.graph[name]
        scene.delete_geometry(geometry)
        new = mesh.copy().apply_scale(.001)
        new.visual.vertex_colors = [34, 147, 169, 255]
        scene.add_geometry(new, node_name=name, geom_name=name)
    scene.metadata.update(revision='C3-P8', units='m', fabricacion_liberada=False)
    scene.export(out / 'conjunto-p8.glb')
    exported = trimesh.load(out / 'conjunto-p8.glb', force='scene')
    if set(exported.graph.nodes_geometry) != set(world) | set(refs) or not np.allclose(
            exported.bounds, [[0, 0, 0], [.4, .24, .21]], atol=1e-6):
        raise ValueError('GLB incompleto o dimensiones exteriores distintas')
    for name, mesh in {**world, **refs}.items():
        transform, geometry = exported.graph[name]
        restored = exported.geometry[geometry].copy().apply_transform(transform).apply_scale(1000)
        # GLB stores float32 metres: at 0.4 m every face may move half a unit in the last place,
        # 1.5e-5 mm. On the large end parts that exceeds the 0.15 mm3 used for the small ones.
        if (not np.allclose(mesh.bounds, restored.bounds, atol=.0004)
                or abs(mesh.volume - restored.volume) > max(.15, GLB_ROUNDING * mesh.area)):
            raise ValueError('Paridad GLB divergente: ' + name)
    air = p1.hydraulic(active, ncfg)
    air.update(revision='C3-P8', geometria='C3-P8', cinco_boquillas_simultaneas=True)
    if air['colas_mm'] != [r['cola_mm'] for r in nozzle_lumens]:
        raise ValueError('Lista T1–T5 divergente entre cálculo y CAD')
    dump(out / 'comparacion-aire.json', air)
    dump(out / 'catalogo.json', dict(revision='C3-P8', piezas=entries, piezas_parametricas=46,
        piezas_malla_referencia=51, fijaciones=cat['fijaciones'], cubierta_transparente=cat['cubierta_transparente'],
        step_subconjunto='subconjunto-46-piezas.step', glb='conjunto-p8.glb',
        unidades_step='mm', unidades_stl='mm', unidades_glb='m', sustituye_montaje=False))
    report = dict(revision='C3-P8', comprobaciones_superadas=True, piezas=97, piezas_parametricas=46,
        referencias_impresas_preservadas=51, solidos_step_recargados=46, posiciones_step=positions,
        fijaciones=len(cat['fijaciones']), colisiones=installed, servicios=services,
        sondas_boquillas=nozzle_lumens, captura_boquillas=capture, mantenimiento=maintenance,
        modulo=module, soportes=supports, mastiles=masts, extremos=ends, piezas_reconstruidas=checks, boquillas=nr,
        campana={**hr, **hood_checks},
        paridad_glb_nodos=sorted(exported.graph.nodes_geometry), encaje_fisico_validado=False,
        tolerancias_fabricacion_validadas=False, desconexion_inicial_validada=False,
        sustituye_montaje=False, fabricacion_liberada=False, niebla='OFF', ensayos_fisicos=0)
    dump(out / 'verificacion-conjunto.json', report)
    # Reuse the established offline renderer, adjusting all labels and links.
    p4.prepare_viewer(out, world, refs, analytic, report)
    html = (out / 'visor-conjunto.html').read_text().replace('C3-P4', 'C3-P8')
    html = html.replace('Cinco boquillas y campana candidatas en M12',
                        '46 piezas editables en M12, con la entrada y la salida de aire')
    html = html.replace('Seis piezas nuevas', '46 piezas editables')
    html = html.replace('cinco boquillas y campana paramétricas. Negro: 91 piezas',
                        '46 piezas paramétricas. Negro: 51 piezas')
    html = html.replace('Seis sólidos STEP recargados', '46 sólidos STEP recargados')
    html = html.replace('seis operaciones de mantenimiento', '25 operaciones de mantenimiento')
    html = html.replace('subconjunto-seis-piezas.step', 'subconjunto-46-piezas.step')
    html = html.replace('STEP de seis piezas', 'STEP de 46 piezas').replace('conjunto-p4.glb', 'conjunto-p8.glb')
    html = html.replace('<option value="candidate">', '<option value="candidate" selected>')
    ends_pattern = '|'.join(sorted(p['id'] for p in c['geometria']['piezas']))
    html = html.replace('</select>', '<option value="air">Entrada y salida de aire</option>'
        '<option value="masts">Mástiles y sus salidas</option>'
        '<option value="supports">Doce soportes</option>'
        '<option value="module">Distribuidor y cuna</option></select>')
    html = html.replace("if(mode==='candidate')", "if(mode==='air')return /^(" + ends_pattern + ")$/.test(o.name);"
        "if(mode==='masts')return /^(mastil_boquillas_|guia_tubo_|tapa_guia_|boquilla_)/.test(o.name);"
        "if(mode==='supports')return /^(cuna_distribuidor|marco_distribuidor|guia_tubo_|tapa_guia_)/.test(o.name);"
        "if(mode==='module')return /^(n2_|cuna_distribuidor|marco_distribuidor)/.test(o.name);if(mode==='candidate')")
    # Seen from the inlet, the two ends hide the other 31 parts: both overall views start from the side.
    html = html.replace('const ca=Math.cos(angle),sa=Math.sin(angle),',
        "const turn=['candidate','services'].includes(document.getElementById('mode').value)?1.25:0,"
        "ca=Math.cos(angle+turn),sa=Math.sin(angle+turn),")
    html = html.replace('center=[200,120,105]', "center=document.getElementById('mode').value==='module'?[78,115,64]:"
        "document.getElementById('mode').value==='masts'?[41,120,139]:"
        "document.getElementById('mode').value==='supports'?[78,120,115]:[200,120,105]")
    html = html.replace('s=zoom/250*', "s=zoom*(document.getElementById('mode').value==='module'?3.5:"
        "document.getElementById('mode').value==='masts'?2.8:"
        "document.getElementById('mode').value==='supports'?1.5:1)/250*")
    html = html.replace('comprobadas en los estados declarados.',
        'comprobadas en los estados declarados; 43 trayectorias nominales de tuerca libres en banco y nueve '
        'pasos de aire con sonda y testigo de pared. Seis tuercas de la descarga del ventilador no tienen '
        'trayectoria de carga en M12.')
    (out / 'visor-conjunto.html').write_text(html)
    (out / 'LEEME.md').write_text((ROOT / EDITABLE[-1]).read_text())
    return report


def input_names(active, c):
    return p4.input_names(active, c) | SOURCE_PATHS


def package(active, c):
    out = ROOT / OUTPUT
    names = input_names(active, c) | set(EDITABLE) | set(p4.EDITABLE) | set(p5.EDITABLE) | set(p6.EDITABLE) | set(p7.EDITABLE) | {
        CONFIG, 'AGENTS.md', 'gtwind.py', 'cad/proyecto.py', 'data/proyecto-activo.json',
        'cad/requirements-piloto.lock.txt', 'cad/requirements-piloto.txt'}
    names.update(str(p.relative_to(ROOT)) for p in out.rglob('*') if p.is_file()
                 and p.name not in (ZIP, 'manifest.json'))
    entries = [dict(ruta=n, sha256=sha(ROOT / n)) for n in sorted(names)]
    dump(out / 'manifest.json', dict(revision='C3-P8', archivos=entries,
        entorno='cad/requirements-piloto.lock.txt', fuentes_editables=True, fabricacion_liberada=False))
    with zipfile.ZipFile(out / ZIP, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in sorted(names | {OUTPUT + '/manifest.json'}):
            z.write(ROOT / n, n)
    import hashlib
    with zipfile.ZipFile(out / ZIP) as z:
        if z.testzip() is not None or any(hashlib.sha256(z.read(e['ruta'])).hexdigest() != e['sha256'] for e in entries):
            raise ValueError('Paquete P8 inconsistente')


def reproduce():
    out = ROOT / OUTPUT
    expected = read(out / 'verificacion-conjunto.json')
    air = read(out / 'comparacion-aire.json')
    with tempfile.TemporaryDirectory(prefix='gtwind-p8-repro-') as directory:
        work = Path(directory)
        with zipfile.ZipFile(out / ZIP) as z:
            z.extractall(work)
        shutil.rmtree(work / OUTPUT)
        fixture = work / 'outputs/registro-fixture.json'
        fixture.write_text('{"presion_pa":null,"caudal_l_min":0}\n')
        prior = fixture.read_bytes()
        command = [sys.executable, 'gtwind.py', 'extremos-parametricos']
        result = subprocess.run(command, cwd=work, capture_output=True, text=True)
        if result.returncode:
            raise RuntimeError(result.stdout + result.stderr)
        if expected != read(work / OUTPUT / 'verificacion-conjunto.json') or air != read(work / OUTPUT / 'comparacion-aire.json'):
            raise ValueError('Geometría, interfaces o cálculo P8 no reproducibles')
        saved = sha(work / OUTPUT / ZIP)
        with (work / 'cad/extremos_parametricos_p8.py').open('a') as f:
            f.write('\ndef end_checks(*args):\n    raise ValueError("FALLO_INYECTADO_P8")\n')
        failed = subprocess.run(command, cwd=work, capture_output=True, text=True)
        if failed.returncode == 0 or 'FALLO_INYECTADO_P8' not in failed.stderr:
            raise ValueError('Fallo de comprobación no rechazado')
        if read(work / OUTPUT / 'verificacion-flujo.json')['resultado'] != 'fallido' or any(
                (work / OUTPUT / n).exists() for n in APPROVALS if n != 'verificacion-flujo.json'):
            raise ValueError('Fallo conserva aprobaciones antiguas')
        if fixture.read_bytes() != prior or not any(sha(p) == saved for p in (work / 'outputs/historico').glob('*.zip')):
            raise ValueError('Registro o entrega anterior no preservados')
    dump(out / 'verificacion-reproduccion.json', dict(revision='C3-P8', reconstruccion_desde_zip=True,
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
        blocked = report['extremos']['tuercas_sin_trayectoria_m12']
        subprocess.run([sys.executable, 'tests/extremos_p8_test.py'], cwd=ROOT, check=True)
        if browser:
            subprocess.run([os.environ.get('GTWIND_NODE', 'node'), 'tests/extremos_p8_visor_test.cjs'], cwd=ROOT, check=True)
        result = dict(revision='C3-P8', resultado='superado', piezas=97, piezas_parametricas=46,
            piezas_m12_preservadas=51, servicios=18, puertos=6, pasos_aire=9, operaciones_mantenimiento=25,
            inserciones_tuercas=49 - len(blocked), tuercas_sin_trayectoria_m12=blocked, fuentes_preservadas=True, registros_preservados=len(preserved),
            navegador_verificado=browser, reconstruccion_desde_zip=False,
            fabricacion_liberada=False, niebla='OFF', ensayos_fisicos=0)
        if records() != preserved or any(sha(ROOT / n) != h for n, h in before.items()):
            raise ValueError('Referencias o registros alterados durante P8')
        dump(out / 'verificacion-flujo.json', result)
        package(active, c)
        if reconstruction:
            reproduce()
            result['reconstruccion_desde_zip'] = True
        if records() != preserved or any(sha(ROOT / n) != h for n, h in before.items()):
            raise ValueError('Referencias o registros alterados durante el empaquetado P8')
        result['segundos'] = round(time.monotonic() - started, 2)
        dump(out / 'verificacion-flujo.json', result)
        package(active, c)
        print(json.dumps({**result, 'paquete': OUTPUT + '/' + ZIP}, ensure_ascii=False, indent=2))
    except Exception as error:
        for n in APPROVALS:
            (out / n).unlink(missing_ok=True)
        for sub in ('boquillas', 'campana'):
            (out / sub / 'verificacion-cad.json').unlink(missing_ok=True)
        dump(out / 'verificacion-flujo.json', dict(revision='C3-P8', resultado='fallido',
            error=str(error), fabricacion_liberada=False, niebla='OFF'))
        raise
