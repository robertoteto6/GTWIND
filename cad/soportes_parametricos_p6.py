"""P6: 28 analytic parts: manifold, cradle, frame and five split guides.

World coordinates in mm; all historical sources remain immutable. No mesh is
wrapped in STEP. The remaining 69 printed parts are explicitly mesh references.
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
from recorridos_c3 import intersections

CONFIG = 'data/soportes-parametricos-p6.json'
OUTPUT = 'outputs/soportes-parametricos-p6-20261009'
ZIP = 'soportes-parametricos-c3-p6.zip'
APPROVALS = (ZIP, 'manifest.json', 'verificacion-conjunto.json',
             'verificacion-flujo.json', 'verificacion-visor.json', 'verificacion-reproduccion.json')
EDITABLE = ('cad/soportes_parametricos_p6.py', 'tests/soportes_p6_test.py',
            'tests/soportes_p6_visor_test.cjs', 'docs/41-soportes-parametricos-c3-p6.md')
SOURCE_PATHS = {'data/c3-conexiones.json', 'data/c3-integracion.json',
    'data/conjunto-parametrico-p4.json', 'cad/conjunto_parametrico_p4.py',
    'cad/boquillas_parametricas.py', 'cad/campana_parametrica.py', 'cad/recorridos_c3.py',
    'cad/generar_conexiones_c3.py', 'cad/generar_integracion_c3.py',
    'cad/generar_extremos_c3.py', 'cad/generar_montaje_c3.py', 'cad/visor_vitrina.html', 'cad/distribuidor_parametrico_p5.py', 'data/distribuidor-parametrico-p5.json', 'data/soportes-m12-referencia.json'}


def resolve_inputs(path=None):
    active, base = p4.resolve_inputs()
    c = read(path or ROOT / CONFIG)
    for key, value in dict(revision='C3-P6', referencia='C3-M12', electronica='C3-E1',
            unidades='mm', salida=OUTPUT, sustituye_montaje=False,
            fabricacion_liberada=False, niebla_habilitada=False).items():
        if c.get(key) != value or (value is False and c.get(key) is not False):
            raise ValueError('P6: referencia, salida, unidades o permisos incompatibles: ' + key)
    if {e['ruta'] for e in c['fuentes']} != SOURCE_PATHS:
        raise ValueError('Cierre de fuentes P6 incompleto')
    check_sources(c['fuentes'])
    # This migration preserves the registered external geometry. Variants require
    # another candidate; comparison thresholds cannot be relaxed by editing JSON.
    if c['parametros'] != dict(tolerancia_exportacion_mm=.01, tolerancia_angular_rad=.05,
            margen_sonda_radial_mm=.08, paso_mantenimiento_mm=.25,
            limite_diferencia_simetrica_porcentaje=2.5):
        raise ValueError('P6 conserva criterios digitales declarados')
    nominal = read(ROOT / 'data/soportes-m12-referencia.json')
    if c['geometria'] != nominal['geometria']:
        raise ValueError('Geometría de migración diferente de la referencia registrada')
    out = ROOT / OUTPUT
    if out.exists() and (not (out / 'parametros-resueltos.json').exists()
            or read(out / 'parametros-resueltos.json').get('revision') != 'C3-P6'):
        raise ValueError('Salida P6 ocupada por otro estudio')
    return active, c, base


def support_solids(c, cat):
    g = c['geometria']
    by_fix = {f['id']: f for f in cat['fijaciones']}
    cradle = p2.box(*g['cuna_cajas'][0])
    for dimensions, origin in g['cuna_cajas'][1:]:
        cradle = cradle.fuse(p2.box(dimensions, origin))
    cradle = cradle.cut(p2.box(*g['cuna_rebaje']))
    frame = p2.box(*g['marco_exterior']).cut(p2.box(*g['marco_interior']))
    for joint in g['fijaciones_cuna']:
        pilot, pocket = p5.joint_void(by_fix[joint['id']], joint['eje_ranura'], joint['borde_mm'])
        cradle = cradle.cut(pilot, pocket)
        if joint['id'].startswith('m10_marco_'):
            frame = frame.cut(pilot)
    solids = {'cuna_distribuidor': cradle, 'marco_distribuidor': frame}
    for row in g['guias']:
        suffix, y, z, anchor = row['sufijo'], row['y_mm'], row['z_mm'], row['anclaje_y_mm']
        body = p2.box((8,8,5),(44,y-4,z-5)).fuse(
            p2.box((8,5,9),(44,y+1,z-9)),
            p2.box((14,9.5,8),(34,anchor-6,z-8)),
            p2.box((4,abs(y-anchor)+7,8),(44,anchor-6,z-8)))
        cap = p2.box((8,8,5),(44,y-4,z)).fuse(p2.box((8,2,5),(44,y+4,z)))
        # Mast-side nut is in the preserved mast, not in the guide.
        pilot, _ = p5.joint_void(by_fix['guia_'+suffix], 1, row['borde_mastil_y_mm'])
        body = body.cut(pilot, cylinder(6.8,6.2,(42,anchor,z-4),(1,0,0)))
        pilot, pocket = p5.joint_void(by_fix['tapa_guia_'+suffix], 1, y+6)
        body, cap = body.cut(pilot,pocket), cap.cut(pilot)
        body = body.fuse(p2.box((4,3,5),(46,y-6,z-5))).cut(
            p2.box((2.4,2.4,2.2),(46.8,y-5.7,z-2.1)))
        cap = cap.fuse(p2.box((2,2,2),(47,y-5.5,z-2)))
        for diameter, length, origin in [(4.6,10,(43,y,z)), (6.4,2.4,(46.8,y,z))]:
            bore = cylinder(diameter,length,origin,(1,0,0))
            body, cap = body.cut(bore), cap.cut(bore)
        solids['guia_tubo_'+suffix], solids['tapa_guia_'+suffix] = body, cap
    solids = {name: solid.clean() for name, solid in solids.items()}
    if len(solids) != 12 or any(not s.isValid() or len(s.Solids()) != 1 for s in solids.values()):
        raise ValueError('Soportes P6 incompletos o sólidos no válidos')
    return solids


def module_solids(c, cat):
    solids, pockets = p5.module_solids(read(ROOT / p5.CONFIG), cat)
    solids.update(support_solids(c, cat))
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
    return p5.module_checks(world, physical, read(ROOT / p5.CONFIG), pockets, out)


def sweep(name, moving, targets, delta, state):
    steps = max(2, math.ceil(np.linalg.norm(delta)/.25)+1)
    hits = []
    for fraction in np.linspace(0,1,steps):
        translated = {n:m.copy().apply_translation(np.asarray(delta)*fraction) for n,m in moving.items()}
        for n, mesh in translated.items():
            hits.extend(dict(posicion_mm=round(float(np.linalg.norm(delta)*fraction),4), movil=n, **h)
                        for h in intersections(mesh,targets))
    row = dict(id=name,posiciones=steps,paso_mm=.25,desplazamiento_mm=delta,
        interferencias=hits,estado=state,barrido_continuo=False)
    p4.reject_hits([row], 'Mantenimiento P6 bloqueado')
    return row


def support_checks(cat, world, physical, c, out):
    checks, operations = [], []
    # Probe the full split guide without the occupied nozzle lumen.
    for row in c['geometria']['guias']:
        suffix,y,z,anchor = row['sufijo'],row['y_mm'],row['z_mm'],row['anclaje_y_mm']
        guide,cap,nozzle = 'guia_tubo_'+suffix,'tapa_guia_'+suffix,'boquilla_'+suffix
        targets = {guide:world[guide],cap:world[cap]}
        probe = export_mesh(cylinder(4.4,10,(43,y,z),(1,0,0)),out/'sonda-guia.stl')
        hits = intersections(probe,targets)
        if hits: raise ValueError('Paso de guía bloqueado: '+suffix)
        witness = export_mesh(cylinder(4.8,1,(44,y,z),(1,0,0)),out/'testigo-guia.stl')
        if not intersections(witness,targets): raise ValueError('Pared de guía no detectada: '+suffix)
        # Mast fixation access to its countersink and shaft.
        access = export_mesh(cylinder(6.6,5.8,(42.1,anchor,z-4),(1,0,0)),out/'sonda-acceso.stl')
        if intersections(access,{guide:world[guide]}): raise ValueError('Acceso de fijación bloqueado: '+suffix)
        # The key is captured laterally until the cap is lifted.
        key_hits = intersections(world[cap].copy().apply_translation([.3,0,0]),{guide:world[guide]})
        if not key_hits: raise ValueError('Llave de tapa sin captura lateral: '+suffix)
        checks.append(dict(id=guide,diametro_sonda_mm=4.4,margen_radial_mm=.1,
            interferencias=[],pared_detectada=True,acceso_tornillo_libre=True,
            testigo_captura_llave=key_hits))
    local = {n:m for n,m in world.items() if n.startswith('n2_') or n in ('cuna_distribuidor','marco_distribuidor')}
    operations.append(sweep('retirada_marco',{'marco_distribuidor':local['marco_distribuidor']},
        {n:m for n,m in local.items() if n!='marco_distribuidor'},[0,0,20],
        'Conjunto cuna/distribuidor en banco; suelo, tubos, juntas y fijaciones retirados.'))
    moving = {n:m for n,m in local.items() if n.startswith('n2_')}
    operations.append(sweep('retirada_distribuidor_de_cuna',moving,
        {'cuna_distribuidor':local['cuna_distribuidor']},[0,0,30],
        'Cuna en banco; marco, suelo, tubos, juntas y fijaciones retirados; distribuidor cerrado.'))
    # Four nut pockets in the actual new cradle, using registered physical nuts.
    nut_checks = []
    for joint in c['geometria']['fijaciones_cuna']:
        f = next(f for f in cat['fijaciones'] if f['id']==joint['id'])
        nut = physical[f['tuerca']]
        axis = joint['eje_ranura']; center = nut.bounds.mean(axis=0)[axis]
        delta = [0.,0.,0.]; edge=joint['borde_mm']
        delta[axis]=edge-center+(-5 if edge<center else 5)
        nut_checks.append(sweep(f['id'],{f['tuerca']:nut},{'cuna_distribuidor':world['cuna_distribuidor']},delta,
            'Cuna en banco; todos los demás componentes y tornillos retirados. Trayectoria nominal de tuerca M3.'))
    # Every screw/nut of the reconstructed supports must retain a free installed seat.
    ids = {j['id'] for j in c['geometria']['fijaciones_cuna']}
    ids.update(prefix+r['sufijo'] for r in c['geometria']['guias'] for prefix in ('guia_','tapa_guia_'))
    seats=[]
    targets={n:world[n] for n in support_solids(c,cat)}
    for f in cat['fijaciones']:
        if f['id'] in ids:
            hits=[]
            for key in ('tornillo','tuerca'): hits.extend(intersections(physical[f[key]],targets))
            seats.append(dict(id=f['id'],interferencias=hits))
    p4.reject_hits(seats,'Asiento M3 bloqueado')
    if len(seats)!=14: raise ValueError('Fijaciones P6 incompletas')
    return dict(guias=checks,fijaciones=seats,mantenimiento=operations,inserciones_tuercas=nut_checks,
        retirada_inicial_de_vitrina_validada=False,flexion_tubos_validada=False)


def generate(active, c, base):
    out = ROOT / OUTPUT
    out.mkdir(parents=True, exist_ok=True)
    dump(out / 'parametros-resueltos.json', c)
    ncfg, hcfg = copy.deepcopy(base['boquillas']), copy.deepcopy(base['campana'])
    ncfg['salida'], hcfg['salida'] = OUTPUT + '/boquillas', OUTPUT + '/campana'
    print('Reconstruyendo 28 piezas analíticas: boquillas, campana, distribuidor y soportes…', flush=True)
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
    native = cq.Assembly(name='GTWIND_C3_P6_subconjunto_28_solidos')
    for name, (solid, _) in analytic.items():
        native.add(solid, name=name)
    native.export(str(out / 'subconjunto-28-piezas.step'))
    loaded = cq.importers.importStep(str(out / 'subconjunto-28-piezas.step')).val()
    positions = p4.check_native_placement(loaded, {n: m for n, (_, m) in analytic.items()},
                                        {n: s.Volume() for n, (s, _) in analytic.items()})
    if len(loaded.Solids()) != 28 or not loaded.isValid():
        raise ValueError('STEP integrado P6 incompleto')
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
        raise ValueError('Catálogo P6 incompleto')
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
    supports = support_checks(cat,world,physical,c,out)
    scene = trimesh.load(ROOT / active['mecanica']['salida'] / '3d/vitrina-ensamblada.glb', force='scene')
    for name, (_, mesh) in analytic.items():
        _, geometry = scene.graph[name]
        scene.delete_geometry(geometry)
        new = mesh.copy().apply_scale(.001)
        new.visual.vertex_colors = [34, 147, 169, 255]
        scene.add_geometry(new, node_name=name, geom_name=name)
    scene.metadata.update(revision='C3-P6', units='m', fabricacion_liberada=False)
    scene.export(out / 'conjunto-p6.glb')
    exported = trimesh.load(out / 'conjunto-p6.glb', force='scene')
    if set(exported.graph.nodes_geometry) != set(world) | set(refs) or not np.allclose(
            exported.bounds, [[0, 0, 0], [.4, .24, .21]], atol=1e-6):
        raise ValueError('GLB incompleto o dimensiones exteriores distintas')
    for name, mesh in {**world, **refs}.items():
        transform, geometry = exported.graph[name]
        restored = exported.geometry[geometry].copy().apply_transform(transform).apply_scale(1000)
        if not np.allclose(mesh.bounds, restored.bounds, atol=.0004) or abs(mesh.volume - restored.volume) > .15:
            raise ValueError('Paridad GLB divergente: ' + name)
    air = p1.hydraulic(active, ncfg)
    air.update(revision='C3-P6', geometria='C3-P6', cinco_boquillas_simultaneas=True)
    if air['colas_mm'] != [r['cola_mm'] for r in nozzle_lumens]:
        raise ValueError('Lista T1–T5 divergente entre cálculo y CAD')
    dump(out / 'comparacion-aire.json', air)
    dump(out / 'catalogo.json', dict(revision='C3-P6', piezas=entries, piezas_parametricas=28,
        piezas_malla_referencia=69, fijaciones=cat['fijaciones'], cubierta_transparente=cat['cubierta_transparente'],
        step_subconjunto='subconjunto-28-piezas.step', glb='conjunto-p6.glb',
        unidades_step='mm', unidades_stl='mm', unidades_glb='m', sustituye_montaje=False))
    report = dict(revision='C3-P6', comprobaciones_superadas=True, piezas=97, piezas_parametricas=28,
        referencias_impresas_preservadas=69, solidos_step_recargados=28, posiciones_step=positions,
        fijaciones=len(cat['fijaciones']), colisiones=installed, servicios=services,
        sondas_boquillas=nozzle_lumens, captura_boquillas=capture, mantenimiento=maintenance,
        modulo=module, soportes=supports, piezas_reconstruidas=checks, boquillas=nr, campana={**hr, **hood_checks},
        paridad_glb_nodos=sorted(exported.graph.nodes_geometry), encaje_fisico_validado=False,
        tolerancias_fabricacion_validadas=False, desconexion_inicial_validada=False,
        sustituye_montaje=False, fabricacion_liberada=False, niebla='OFF', ensayos_fisicos=0)
    dump(out / 'verificacion-conjunto.json', report)
    # Reuse the established offline renderer, adjusting all labels and links.
    p4.prepare_viewer(out, world, refs, analytic, report)
    html = (out / 'visor-conjunto.html').read_text().replace('C3-P4', 'C3-P6')
    html = html.replace('Cinco boquillas y campana candidatas en M12', 'Boquillas, campana, distribuidor y soportes editables en M12')
    html = html.replace('Seis piezas nuevas', 'Veintiocho piezas editables')
    html = html.replace('cinco boquillas y campana paramétricas. Negro: 91 piezas',
                        '28 piezas paramétricas. Negro: 69 piezas')
    html = html.replace('Seis sólidos STEP recargados', '28 sólidos STEP recargados')
    html = html.replace('seis operaciones de mantenimiento', '17 operaciones de mantenimiento')
    html = html.replace('subconjunto-seis-piezas.step', 'subconjunto-28-piezas.step')
    html = html.replace('STEP de seis piezas', 'STEP de 28 piezas').replace('conjunto-p4.glb', 'conjunto-p6.glb')
    html = html.replace('<option value="candidate">', '<option value="candidate" selected>')
    html = html.replace('</select>', '<option value="supports">Doce soportes nuevos</option>'
        '<option value="module">Distribuidor y cuna</option></select>')
    html = html.replace("if(mode==='candidate')", "if(mode==='supports')return /^(cuna_distribuidor|marco_distribuidor|guia_tubo_|tapa_guia_)/.test(o.name);"
        "if(mode==='module')return /^(n2_|cuna_distribuidor|marco_distribuidor)/.test(o.name);if(mode==='candidate')")
    html = html.replace('center=[200,120,105]', "center=document.getElementById('mode').value==='module'?[78,115,64]:"
        "['supports','candidate','services'].includes(document.getElementById('mode').value)?[78,120,115]:[200,120,105]")
    html = html.replace('s=zoom/250*', "s=zoom*(document.getElementById('mode').value==='module'?3.5:"
        "['supports','candidate','services'].includes(document.getElementById('mode').value)?1.5:1)/250*")
    html = html.replace('comprobadas en los estados declarados.',
        'comprobadas en los estados declarados; cuatro trayectorias nominales de tuerca libres en banco.')
    (out / 'visor-conjunto.html').write_text(html)
    (out / 'LEEME.md').write_text((ROOT / EDITABLE[-1]).read_text())
    return report


def input_names(active, c):
    return p4.input_names(active, c) | SOURCE_PATHS


def package(active, c):
    out = ROOT / OUTPUT
    names = input_names(active, c) | set(EDITABLE) | set(p4.EDITABLE) | set(p5.EDITABLE) | {
        CONFIG, 'AGENTS.md', 'gtwind.py', 'cad/proyecto.py', 'data/proyecto-activo.json',
        'cad/requirements-piloto.lock.txt', 'cad/requirements-piloto.txt'}
    names.update(str(p.relative_to(ROOT)) for p in out.rglob('*') if p.is_file()
                 and p.name not in (ZIP, 'manifest.json'))
    entries = [dict(ruta=n, sha256=sha(ROOT / n)) for n in sorted(names)]
    dump(out / 'manifest.json', dict(revision='C3-P6', archivos=entries,
        entorno='cad/requirements-piloto.lock.txt', fuentes_editables=True, fabricacion_liberada=False))
    with zipfile.ZipFile(out / ZIP, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in sorted(names | {OUTPUT + '/manifest.json'}):
            z.write(ROOT / n, n)
    import hashlib
    with zipfile.ZipFile(out / ZIP) as z:
        if z.testzip() is not None or any(hashlib.sha256(z.read(e['ruta'])).hexdigest() != e['sha256'] for e in entries):
            raise ValueError('Paquete P6 inconsistente')


def reproduce():
    out = ROOT / OUTPUT
    expected = read(out / 'verificacion-conjunto.json')
    air = read(out / 'comparacion-aire.json')
    with tempfile.TemporaryDirectory(prefix='gtwind-p6-repro-') as directory:
        work = Path(directory)
        with zipfile.ZipFile(out / ZIP) as z:
            z.extractall(work)
        shutil.rmtree(work / OUTPUT)
        fixture = work / 'outputs/registro-fixture.json'
        fixture.write_text('{"presion_pa":null,"caudal_l_min":0}\n')
        prior = fixture.read_bytes()
        command = [sys.executable, 'gtwind.py', 'soportes-parametricos']
        result = subprocess.run(command, cwd=work, capture_output=True, text=True)
        if result.returncode:
            raise RuntimeError(result.stdout + result.stderr)
        if expected != read(work / OUTPUT / 'verificacion-conjunto.json') or air != read(work / OUTPUT / 'comparacion-aire.json'):
            raise ValueError('Geometría, interfaces o cálculo P6 no reproducibles')
        saved = sha(work / OUTPUT / ZIP)
        with (work / 'cad/soportes_parametricos_p6.py').open('a') as f:
            f.write('\ndef module_checks(*args):\n    raise ValueError("FALLO_INYECTADO_P6")\n')
        failed = subprocess.run(command, cwd=work, capture_output=True, text=True)
        if failed.returncode == 0 or 'FALLO_INYECTADO_P6' not in failed.stderr:
            raise ValueError('Fallo de comprobación no rechazado')
        if read(work / OUTPUT / 'verificacion-flujo.json')['resultado'] != 'fallido' or any(
                (work / OUTPUT / n).exists() for n in APPROVALS if n != 'verificacion-flujo.json'):
            raise ValueError('Fallo conserva aprobaciones antiguas')
        if fixture.read_bytes() != prior or not any(sha(p) == saved for p in (work / 'outputs/historico').glob('*.zip')):
            raise ValueError('Registro o entrega anterior no preservados')
    dump(out / 'verificacion-reproduccion.json', dict(revision='C3-P6', reconstruccion_desde_zip=True,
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
        subprocess.run([sys.executable, 'tests/soportes_p6_test.py'], cwd=ROOT, check=True)
        if browser:
            subprocess.run([os.environ.get('GTWIND_NODE', 'node'), 'tests/soportes_p6_visor_test.cjs'], cwd=ROOT, check=True)
        result = dict(revision='C3-P6', resultado='superado', piezas=97, piezas_parametricas=28,
            piezas_m12_preservadas=69, servicios=18, puertos=6, operaciones_mantenimiento=17, inserciones_tuercas=4,
            fuentes_preservadas=True, registros_preservados=len(preserved),
            navegador_verificado=browser, reconstruccion_desde_zip=False,
            fabricacion_liberada=False, niebla='OFF', ensayos_fisicos=0)
        if records() != preserved or any(sha(ROOT / n) != h for n, h in before.items()):
            raise ValueError('Referencias o registros alterados durante P6')
        dump(out / 'verificacion-flujo.json', result)
        package(active, c)
        if reconstruction:
            reproduce()
            result['reconstruccion_desde_zip'] = True
        if records() != preserved or any(sha(ROOT / n) != h for n, h in before.items()):
            raise ValueError('Referencias o registros alterados durante el empaquetado P6')
        result['segundos'] = round(time.monotonic() - started, 2)
        dump(out / 'verificacion-flujo.json', result)
        package(active, c)
        print(json.dumps({**result, 'paquete': OUTPUT + '/' + ZIP}, ensure_ascii=False, indent=2))
    except Exception as error:
        for n in APPROVALS:
            (out / n).unlink(missing_ok=True)
        for sub in ('boquillas', 'campana'):
            (out / sub / 'verificacion-cad.json').unlink(missing_ok=True)
        dump(out / 'verificacion-flujo.json', dict(revision='C3-P6', resultado='fallido',
            error=str(error), fabricacion_liberada=False, niebla='OFF'))
        raise
