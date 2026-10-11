"""P7: 31 analytic parts, adding the three nozzle masts to P6.

World coordinates in mm; all historical sources remain immutable. No mesh is
wrapped in STEP. The remaining 66 printed parts are explicitly mesh references.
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
import distribuidor_parametrico_p5 as p5
import soportes_parametricos_p6 as p6
from recorridos_c3 import intersections

CONFIG = 'data/mastiles-parametricos-p7.json'
REFERENCE = 'data/mastiles-m12-referencia.json'
OUTPUT = 'outputs/mastiles-parametricos-p7-20261011'
ZIP = 'mastiles-parametricos-c3-p7.zip'
APPROVALS = (ZIP,) + p6.APPROVALS[1:]
EDITABLE = ('cad/mastiles_parametricos_p7.py', 'tests/mastiles_p7_test.py',
            'tests/mastiles_p7_visor_test.cjs', 'docs/48-mastiles-parametricos-c3-p7.md')
SOURCE_PATHS = p6.SOURCE_PATHS | {p6.CONFIG, 'cad/soportes_parametricos_p6.py', REFERENCE,
    'cad/generar_servicios_c3.py'}
export_mesh = p6.export_mesh
part_check = p6.part_check
module_checks = p6.module_checks
support_checks = p6.support_checks


def resolve_inputs(path=None):
    active, c6, base = p6.resolve_inputs()
    c = read(path or ROOT / CONFIG)
    for key, value in dict(revision='C3-P7', referencia='C3-M12', electronica='C3-E1',
            unidades='mm', salida=OUTPUT, sustituye_montaje=False,
            fabricacion_liberada=False, niebla_habilitada=False).items():
        if c.get(key) != value or (value is False and c.get(key) is not False):
            raise ValueError('P7: referencia, salida, unidades o permisos incompatibles: ' + key)
    if {e['ruta'] for e in c['fuentes']} != SOURCE_PATHS:
        raise ValueError('Cierre de fuentes P7 incompleto')
    check_sources(c['fuentes'])
    # Same digital criteria as P6: thresholds cannot be relaxed by editing JSON.
    if c['parametros'] != c6['parametros']:
        raise ValueError('P7 conserva criterios digitales declarados')
    nominal = read(ROOT / REFERENCE)
    if nominal['revision'] != 'C3-M12' or c['geometria'] != nominal['geometria']:
        raise ValueError('Geometría de migración diferente de la referencia registrada')
    out = ROOT / OUTPUT
    if out.exists() and (not (out / 'parametros-resueltos.json').exists()
            or read(out / 'parametros-resueltos.json').get('revision') != 'C3-P7'):
        raise ValueError('Salida P7 ocupada por otro estudio')
    return active, c, base


def mast_joints(row):
    """Fixation id and outer edge of its side-entry nut slot, along Y."""
    i, y = row['indice'], row['y_mm']
    joints = [(f'mastil_{i}_{k}', edge) for k, edge in ((1, y - 10), (2, y + 10))]
    return joints + [('guia_' + g['sufijo'], min(y - 19, g['anclaje_y_mm'] - 3)) for g in row['guias']]


def mast_solids(c, cat):
    """Rebuild the M5 feet and M10 posts with analytic cuts, in world millimetres."""
    g = c['geometria']
    fix = {f['id']: f for f in cat['fijaciones']}
    solids = {}
    for row in g['mastiles']:
        y = row['y_mm']
        post = p2.box(g['pie_dimensiones_mm'], (g['pie_x_mm'], y - 10, g['pie_z_mm'])).fuse(
            p2.box(g['poste_dimensiones_mm'], (g['poste_x_mm'], y - 19, g['poste_z_mm'])))
        for guide in row['guias']:
            post = post.cut(cylinder(g['paso_diametro_mm'], g['paso_longitud_mm'],
                (g['paso_x_mm'], guide['y_mm'], g['paso_z_mm']), (0, 0, 1)))
            post = post.fuse(p2.box(g['orejeta_dimensiones_mm'],
                (g['orejeta_x_mm'], guide['anclaje_y_mm'] - 3, guide['z_mm'] - 9)))
        for identity, edge in mast_joints(row):
            post = post.cut(*p5.joint_void(fix[identity], 1, edge))
        solids[row['id']] = post.clean()
    if len(solids) != 3 or any(not s.isValid() or len(s.Solids()) != 1 for s in solids.values()):
        raise ValueError('Mástiles P7 incompletos o sólidos no válidos')
    return solids


def module_solids(c, cat):
    solids, pockets = p6.module_solids(read(ROOT / p6.CONFIG), cat)
    solids.update(mast_solids(c, cat))
    return solids, pockets


def sweep(name, moving, targets, delta, state):
    steps = max(2, math.ceil(np.linalg.norm(delta) / .25) + 1)
    hits = []
    for fraction in np.linspace(0, 1, steps):
        for n, mesh in moving.items():
            translated = mesh.copy().apply_translation(np.asarray(delta) * fraction)
            hits.extend(dict(posicion_mm=round(float(np.linalg.norm(delta) * fraction), 4), movil=n, **h)
                        for h in intersections(translated, targets))
    row = dict(id=name, posiciones=steps, paso_mm=.25, desplazamiento_mm=delta,
        interferencias=hits, estado=state, barrido_continuo=False)
    p4.reject_hits([row], 'Mantenimiento P7 bloqueado')
    return row


def passage_checks(row, g, world, out):
    """Tube passages through the foot: a gauge must pass and a witness must find the wall."""
    target, rows = {row['id']: world[row['id']]}, []
    probe_d, witness_d = g['paso_diametro_mm'] - .2, g['paso_diametro_mm'] + .2
    for guide in row['guias']:
        centre = (g['paso_x_mm'], guide['y_mm'])
        probe = export_mesh(cylinder(probe_d, g['paso_longitud_mm'], (*centre, g['paso_z_mm']), (0, 0, 1)),
                            out / 'sonda-pie.stl')
        if intersections(probe, target):
            raise ValueError('Paso de mástil bloqueado: ' + guide['sufijo'])
        witness = export_mesh(cylinder(witness_d, 1, (*centre, g['pie_z_mm'] + 2), (0, 0, 1)),
                              out / 'testigo-pie.stl')
        hits = intersections(witness, target, threshold=.002)
        if not hits:
            raise ValueError('Pared de paso no detectada: ' + guide['sufijo'])
        rows.append(dict(id=guide['sufijo'], diametro_sonda_mm=probe_d, margen_radial_mm=.1,
            interferencias=[], pared_detectada=True, testigo_pared=hits))
    return rows


def fastener_checks(row, fix, world, physical):
    """Installed screw/nut seats, and bench insertion of every captive nut of one mast."""
    target, nuts = {row['id']: world[row['id']]}, []
    seats = [dict(id=identity, interferencias=sum((intersections(physical[fix[identity][k]], target)
        for k in ('tornillo', 'tuerca')), [])) for identity, _ in mast_joints(row)]
    p4.reject_hits(seats, 'Asiento de mástil bloqueado')
    for identity, edge in mast_joints(row):
        f = fix[identity]
        centre = physical[f['tuerca']].bounds.mean(axis=0)[1]
        delta = [0, float(edge - centre + (-5 if edge < centre else 5)), 0]
        nuts.append(sweep(identity, {f['tuerca']: physical[f['tuerca']]}, target, delta,
            'Mástil aislado en banco; tornillos, guías, suelo y todos los demás componentes retirados. '
            'Trayectoria nominal de tuerca M3.'))
    return seats, nuts


def liftoff_check(row, fix, world, physical):
    """The mast leaves the floor carrying guides, caps, nozzles, their fasteners and its foot nuts."""
    name, i = row['id'], row['indice']
    moving, removed = {name}, set()
    for guide in row['guias']:
        moving.update(prefix + guide['sufijo'] for prefix in ('guia_tubo_', 'tapa_guia_', 'boquilla_'))
        for prefix in ('guia_', 'tapa_guia_'):
            moving.update(fix[prefix + guide['sufijo']][k] for k in ('tornillo', 'tuerca'))
    for k in (1, 2):
        removed.add(fix[f'mastil_{i}_{k}']['tornillo'])
        moving.add(fix[f'mastil_{i}_{k}']['tuerca'])
    objects = {**world, **physical}
    targets = {n: m for n, m in objects.items() if n not in moving | removed}
    operation = sweep('despegue_' + name, {n: objects[n] for n in sorted(moving)}, targets, [0, 0, 10],
        'Montaje nominal con vidrio y reserva del coche presentes; dos tornillos de pie retirados, '
        'tubos y cables desconectados. El mástil sube 10 mm con sus guías, tapas, boquillas y fijaciones. '
        'El acceso previo a los tornillos y la extracción completa de la vitrina no están validados.')
    operation.update(componentes_moviles=sorted(moving), componentes_retirados=sorted(removed),
        obstaculos_comprobados=len(targets))
    return operation


def mast_checks(cat, world, physical, c, out):
    g, fix = c['geometria'], {f['id']: f for f in cat['fijaciones']}
    passages, seats, nuts, operations = [], [], [], []
    for row in g['mastiles']:
        passages += passage_checks(row, g, world, out)
        s, n = fastener_checks(row, fix, world, physical)
        seats, nuts = seats + s, nuts + n
        operations.append(liftoff_check(row, fix, world, physical))
    if (len(passages), len(seats), len(nuts), len(operations)) != (5, 11, 11, 3):
        raise ValueError('Comprobaciones de mástiles incompletas')
    return dict(pasos=passages, fijaciones=seats, inserciones_tuercas=nuts,
        mantenimiento=operations, acceso_previo_validado=False,
        extraccion_completa_validada=False, flexion_tubos_validada=False)


def generate(active, c, base):
    out = ROOT / OUTPUT
    out.mkdir(parents=True, exist_ok=True)
    dump(out / 'parametros-resueltos.json', c)
    ncfg, hcfg = copy.deepcopy(base['boquillas']), copy.deepcopy(base['campana'])
    ncfg['salida'], hcfg['salida'] = OUTPUT + '/boquillas', OUTPUT + '/campana'
    print('Reconstruyendo 31 piezas analíticas: boquillas, campana, distribuidor, soportes y mástiles…', flush=True)
    p1.generate(active, ncfg)
    nr = p1.verify(active, ncfg)
    p2.generate(active, hcfg)
    hr = p2.verify(active, hcfg)
    cat, world, refs = p2.reference_assembly(active)
    solids, pockets = module_solids(c, cat)
    masts = set(mast_solids(c, cat))
    analytic, checks = {}, []
    entries = []
    for folder in ('distribuidor', 'mastiles'):
        (out / folder).mkdir(exist_ok=True)
    for name, solid in solids.items():
        folder = 'mastiles/' if name in masts else 'distribuidor/'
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
    native = cq.Assembly(name='GTWIND_C3_P7_subconjunto_31_solidos')
    for name, (solid, _) in analytic.items():
        native.add(solid, name=name)
    native.export(str(out / 'subconjunto-31-piezas.step'))
    loaded = cq.importers.importStep(str(out / 'subconjunto-31-piezas.step')).val()
    positions = p4.check_native_placement(loaded, {n: m for n, (_, m) in analytic.items()},
                                        {n: s.Volume() for n, (s, _) in analytic.items()})
    if len(loaded.Solids()) != 31 or not loaded.isValid():
        raise ValueError('STEP integrado P7 incompleto')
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
        raise ValueError('Catálogo P7 incompleto')
    print('Comprobando montaje de 97 piezas, 18 servicios, seis conexiones y tres mástiles…', flush=True)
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
    mast_report = mast_checks(cat, world, physical, c, out)
    scene = trimesh.load(ROOT / active['mecanica']['salida'] / '3d/vitrina-ensamblada.glb', force='scene')
    for name, (_, mesh) in analytic.items():
        _, geometry = scene.graph[name]
        scene.delete_geometry(geometry)
        new = mesh.copy().apply_scale(.001)
        new.visual.vertex_colors = [34, 147, 169, 255]
        scene.add_geometry(new, node_name=name, geom_name=name)
    scene.metadata.update(revision='C3-P7', units='m', fabricacion_liberada=False)
    scene.export(out / 'conjunto-p7.glb')
    exported = trimesh.load(out / 'conjunto-p7.glb', force='scene')
    if set(exported.graph.nodes_geometry) != set(world) | set(refs) or not np.allclose(
            exported.bounds, [[0, 0, 0], [.4, .24, .21]], atol=1e-6):
        raise ValueError('GLB incompleto o dimensiones exteriores distintas')
    for name, mesh in {**world, **refs}.items():
        transform, geometry = exported.graph[name]
        restored = exported.geometry[geometry].copy().apply_transform(transform).apply_scale(1000)
        if not np.allclose(mesh.bounds, restored.bounds, atol=.0004) or abs(mesh.volume - restored.volume) > .15:
            raise ValueError('Paridad GLB divergente: ' + name)
    air = p1.hydraulic(active, ncfg)
    air.update(revision='C3-P7', geometria='C3-P7', cinco_boquillas_simultaneas=True)
    if air['colas_mm'] != [r['cola_mm'] for r in nozzle_lumens]:
        raise ValueError('Lista T1–T5 divergente entre cálculo y CAD')
    dump(out / 'comparacion-aire.json', air)
    dump(out / 'catalogo.json', dict(revision='C3-P7', piezas=entries, piezas_parametricas=31,
        piezas_malla_referencia=66, fijaciones=cat['fijaciones'], cubierta_transparente=cat['cubierta_transparente'],
        step_subconjunto='subconjunto-31-piezas.step', glb='conjunto-p7.glb',
        unidades_step='mm', unidades_stl='mm', unidades_glb='m', sustituye_montaje=False))
    report = dict(revision='C3-P7', comprobaciones_superadas=True, piezas=97, piezas_parametricas=31,
        referencias_impresas_preservadas=66, solidos_step_recargados=31, posiciones_step=positions,
        fijaciones=len(cat['fijaciones']), colisiones=installed, servicios=services,
        sondas_boquillas=nozzle_lumens, captura_boquillas=capture, mantenimiento=maintenance,
        modulo=module, soportes=supports, mastiles=mast_report, piezas_reconstruidas=checks, boquillas=nr,
        campana={**hr, **hood_checks},
        paridad_glb_nodos=sorted(exported.graph.nodes_geometry), encaje_fisico_validado=False,
        tolerancias_fabricacion_validadas=False, desconexion_inicial_validada=False,
        sustituye_montaje=False, fabricacion_liberada=False, niebla='OFF', ensayos_fisicos=0)
    dump(out / 'verificacion-conjunto.json', report)
    # Reuse the established offline renderer, adjusting all labels and links.
    p4.prepare_viewer(out, world, refs, analytic, report)
    html = (out / 'visor-conjunto.html').read_text().replace('C3-P4', 'C3-P7')
    html = html.replace('Cinco boquillas y campana candidatas en M12',
                        'Boquillas, campana, distribuidor, soportes y mástiles editables en M12')
    html = html.replace('Seis piezas nuevas', '31 piezas editables')
    html = html.replace('cinco boquillas y campana paramétricas. Negro: 91 piezas',
                        '31 piezas paramétricas. Negro: 66 piezas')
    html = html.replace('Seis sólidos STEP recargados', '31 sólidos STEP recargados')
    html = html.replace('seis operaciones de mantenimiento', '20 operaciones de mantenimiento')
    html = html.replace('subconjunto-seis-piezas.step', 'subconjunto-31-piezas.step')
    html = html.replace('STEP de seis piezas', 'STEP de 31 piezas').replace('conjunto-p4.glb', 'conjunto-p7.glb')
    html = html.replace('<option value="candidate">', '<option value="candidate" selected>')
    html = html.replace('</select>', '<option value="masts">Mástiles y sus salidas</option>'
        '<option value="supports">Doce soportes</option>'
        '<option value="module">Distribuidor y cuna</option></select>')
    html = html.replace("if(mode==='candidate')", "if(mode==='masts')return /^(mastil_boquillas_|guia_tubo_|tapa_guia_|boquilla_)/.test(o.name);"
        "if(mode==='supports')return /^(cuna_distribuidor|marco_distribuidor|guia_tubo_|tapa_guia_)/.test(o.name);"
        "if(mode==='module')return /^(n2_|cuna_distribuidor|marco_distribuidor)/.test(o.name);if(mode==='candidate')")
    html = html.replace('center=[200,120,105]', "center=document.getElementById('mode').value==='module'?[78,115,64]:"
        "document.getElementById('mode').value==='masts'?[41,120,139]:"
        "['supports','candidate','services'].includes(document.getElementById('mode').value)?[78,120,115]:[200,120,105]")
    html = html.replace('s=zoom/250*', "s=zoom*(document.getElementById('mode').value==='module'?3.5:"
        "document.getElementById('mode').value==='masts'?2.8:"
        "['supports','candidate','services'].includes(document.getElementById('mode').value)?1.5:1)/250*")
    html = html.replace('comprobadas en los estados declarados.',
        'comprobadas en los estados declarados; 15 trayectorias nominales de tuerca libres en banco y tres '
        'despegues verticales de mástil de 10 mm con vidrio y reserva del coche presentes.')
    (out / 'visor-conjunto.html').write_text(html)
    (out / 'LEEME.md').write_text((ROOT / EDITABLE[-1]).read_text())
    return report


def input_names(active, c):
    return p4.input_names(active, c) | SOURCE_PATHS


def package(active, c):
    out = ROOT / OUTPUT
    names = input_names(active, c) | set(EDITABLE) | set(p4.EDITABLE) | set(p5.EDITABLE) | set(p6.EDITABLE) | {
        CONFIG, 'AGENTS.md', 'gtwind.py', 'cad/proyecto.py', 'data/proyecto-activo.json',
        'cad/requirements-piloto.lock.txt', 'cad/requirements-piloto.txt'}
    names.update(str(p.relative_to(ROOT)) for p in out.rglob('*') if p.is_file()
                 and p.name not in (ZIP, 'manifest.json'))
    entries = [dict(ruta=n, sha256=sha(ROOT / n)) for n in sorted(names)]
    dump(out / 'manifest.json', dict(revision='C3-P7', archivos=entries,
        entorno='cad/requirements-piloto.lock.txt', fuentes_editables=True, fabricacion_liberada=False))
    with zipfile.ZipFile(out / ZIP, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in sorted(names | {OUTPUT + '/manifest.json'}):
            z.write(ROOT / n, n)
    import hashlib
    with zipfile.ZipFile(out / ZIP) as z:
        if z.testzip() is not None or any(hashlib.sha256(z.read(e['ruta'])).hexdigest() != e['sha256'] for e in entries):
            raise ValueError('Paquete P7 inconsistente')


def reproduce():
    out = ROOT / OUTPUT
    expected = read(out / 'verificacion-conjunto.json')
    air = read(out / 'comparacion-aire.json')
    with tempfile.TemporaryDirectory(prefix='gtwind-p7-repro-') as directory:
        work = Path(directory)
        with zipfile.ZipFile(out / ZIP) as z:
            z.extractall(work)
        shutil.rmtree(work / OUTPUT)
        fixture = work / 'outputs/registro-fixture.json'
        fixture.write_text('{"presion_pa":null,"caudal_l_min":0}\n')
        prior = fixture.read_bytes()
        command = [sys.executable, 'gtwind.py', 'mastiles-parametricos']
        result = subprocess.run(command, cwd=work, capture_output=True, text=True)
        if result.returncode:
            raise RuntimeError(result.stdout + result.stderr)
        if expected != read(work / OUTPUT / 'verificacion-conjunto.json') or air != read(work / OUTPUT / 'comparacion-aire.json'):
            raise ValueError('Geometría, interfaces o cálculo P7 no reproducibles')
        saved = sha(work / OUTPUT / ZIP)
        with (work / 'cad/mastiles_parametricos_p7.py').open('a') as f:
            f.write('\ndef mast_checks(*args):\n    raise ValueError("FALLO_INYECTADO_P7")\n')
        failed = subprocess.run(command, cwd=work, capture_output=True, text=True)
        if failed.returncode == 0 or 'FALLO_INYECTADO_P7' not in failed.stderr:
            raise ValueError('Fallo de comprobación no rechazado')
        if read(work / OUTPUT / 'verificacion-flujo.json')['resultado'] != 'fallido' or any(
                (work / OUTPUT / n).exists() for n in APPROVALS if n != 'verificacion-flujo.json'):
            raise ValueError('Fallo conserva aprobaciones antiguas')
        if fixture.read_bytes() != prior or not any(sha(p) == saved for p in (work / 'outputs/historico').glob('*.zip')):
            raise ValueError('Registro o entrega anterior no preservados')
    dump(out / 'verificacion-reproduccion.json', dict(revision='C3-P7', reconstruccion_desde_zip=True,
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
        generate(active, c, base)
        subprocess.run([sys.executable, 'tests/mastiles_p7_test.py'], cwd=ROOT, check=True)
        if browser:
            subprocess.run([os.environ.get('GTWIND_NODE', 'node'), 'tests/mastiles_p7_visor_test.cjs'], cwd=ROOT, check=True)
        result = dict(revision='C3-P7', resultado='superado', piezas=97, piezas_parametricas=31,
            piezas_m12_preservadas=66, servicios=18, puertos=6, operaciones_mantenimiento=20, inserciones_tuercas=15,
            fuentes_preservadas=True, registros_preservados=len(preserved),
            navegador_verificado=browser, reconstruccion_desde_zip=False,
            fabricacion_liberada=False, niebla='OFF', ensayos_fisicos=0)
        if records() != preserved or any(sha(ROOT / n) != h for n, h in before.items()):
            raise ValueError('Referencias o registros alterados durante P7')
        dump(out / 'verificacion-flujo.json', result)
        package(active, c)
        if reconstruction:
            reproduce()
            result['reconstruccion_desde_zip'] = True
        if records() != preserved or any(sha(ROOT / n) != h for n, h in before.items()):
            raise ValueError('Referencias o registros alterados durante el empaquetado P7')
        result['segundos'] = round(time.monotonic() - started, 2)
        dump(out / 'verificacion-flujo.json', result)
        package(active, c)
        print(json.dumps({**result, 'paquete': OUTPUT + '/' + ZIP}, ensure_ascii=False, indent=2))
    except Exception as error:
        for n in APPROVALS:
            (out / n).unlink(missing_ok=True)
        for sub in ('boquillas', 'campana'):
            (out / sub / 'verificacion-cad.json').unlink(missing_ok=True)
        dump(out / 'verificacion-flujo.json', dict(revision='C3-P7', resultado='fallido',
            error=str(error), fabricacion_liberada=False, niebla='OFF'))
        raise
