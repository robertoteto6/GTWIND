"""P4: simultaneous analytic P1/P2 replacements in the unchanged M12 assembly.

Native STEP contains only six reconstructed parts. The remaining 91 printed
parts and all commercial envelopes remain explicit, pinned mesh references.
"""
import argparse
import base64
import copy
import json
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

from proyecto import ROOT, read, dump, sha, check_sources, resolve, resolve_campana
import boquillas_parametricas as p1
import campana_parametrica as p2
from recorridos_c3 import intersections, fillet_path, envelope

CONFIG = 'data/conjunto-parametrico-p4.json'
OUTPUT = 'outputs/conjunto-parametrico-p4-20261009'
ZIP = 'conjunto-parametrico-c3-p4.zip'
APPROVALS = (ZIP, 'manifest.json', 'verificacion-conjunto.json', 'verificacion-flujo.json',
             'verificacion-visor.json', 'verificacion-reproduccion.json')
EDITABLE = ('cad/conjunto_parametrico_p4.py', 'tests/conjunto_p4_test.py',
            'tests/conjunto_p4_visor_test.cjs', 'docs/39-conjunto-parametrico-c3-p4.md')


def resolve_inputs(config_path=None):
    active, nozzle = resolve()
    _, hood = resolve_campana()
    c = read(config_path or ROOT / CONFIG)
    if (c['revision'] != 'C3-P4' or c['referencia'] != active['mecanica']['revision']
            or c['electronica'] != active['electronica']['revision'] or c['unidades'] != 'mm'
            or c['salida'] != OUTPUT or c['sustituye_montaje'] is not False
            or c['fabricacion_liberada'] is not False or c['niebla_habilitada'] is not False):
        raise ValueError('P4 requiere salida propia, M12/E1, mm y permisos OFF')
    if c['parametros'] != dict(margen_radial_servicios_mm=.2, paso_mantenimiento_mm=.25):
        raise ValueError('P4 conserva las galgas y el paso de mantenimiento M12')
    required = {'data/cad-parametrico.json', 'data/cad-campana-p2.json',
        'data/c3-integracion.json', 'data/c3-electromontaje.json',
        'cad/boquillas_parametricas.py', 'cad/campana_parametrica.py', 'cad/recorridos_c3.py',
        'cad/analizar_niebla_n3.py', 'cad/analizar_reparto_c3.py', 'cad/visor_vitrina.html',
        active['mecanica']['salida'] + '/3d/vitrina-ensamblada.glb'}
    if {e['ruta'] for e in c['fuentes']} != required:
        raise ValueError('Cierre de fuentes P4 incompleto')
    check_sources(c['fuentes'])
    out = ROOT / OUTPUT
    if out.exists() and (not (out / 'parametros-resueltos.json').exists()
                        or read(out / 'parametros-resueltos.json')['revision'] != 'C3-P4'):
        raise ValueError('Salida ocupada por otro estudio')
    c = copy.deepcopy(c)
    c.update(boquillas=nozzle, campana=hood)
    return active, c


def physical_refs(refs):
    return {n: m for n, m in refs.items() if not n.startswith(
        ('ref_recorrido_', 'ref_organizacion_', 'ref_paso_', 'ref_entrada_aire_'))}


def reject_hits(rows, label):
    hits = [dict(id=r['id'], **h) for r in rows for h in r['interferencias']]
    if hits:
        raise ValueError(label + ': ' + json.dumps(hits[:20], ensure_ascii=False))


def service_checks(world, physical):
    rows = []
    for r in read(ROOT / 'data/c3-electromontaje.json')['rutas_electricas']:
        pieces = []
        for s in r['tramos']:
            points, tangents, _ = fillet_path(s['puntos_mm'], s['radio_mm'])
            pieces.append(envelope(points, tangents, r['diametro_mm'] + .4))
        gauge = trimesh.boolean.union(pieces, engine='manifold')
        targets = {**world, **{n: m for n, m in physical.items()
                             if n not in r.get('componentes_terminales', [])}}
        rows.append(dict(id=r['id'], margen_radial_mm=.2,
                         interferencias=intersections(gauge, targets)))
    for r in read(ROOT / 'data/c3-integracion.json')['rutas']:
        if r['tipo'] == 'tubo':
            points, tangents, _ = fillet_path(r['puntos_mm'], r['radio_objetivo_mm'])
            gauge = envelope(points, tangents, r['diametro_mm'] + .4)
            rows.append(dict(id=r['id'], margen_radial_mm=.2,
                             interferencias=intersections(gauge, {**world, **physical})))
    if len(rows) != 18:
        raise ValueError('Faltan servicios M12')
    reject_hits(rows, 'Servicios bloqueados en el conjunto')
    return rows


def installed_checks(world, physical):
    rows = []
    names = sorted(world)
    for i, name in enumerate(names):
        rows.append(dict(id=name, interferencias=intersections(world[name],
                    {n: world[n] for n in names[i + 1:]})))
    for name, mesh in physical.items():
        rows.append(dict(id=name, interferencias=intersections(mesh, world)))
    reject_hits(rows, 'Colisión en el conjunto P4')
    return rows


def guide_checks(catalog, world):
    capture, maintenance = [], []
    for g in catalog['guias_partidas']:
        n = g['boquilla']
        for dx in (-.5, .5):
            moving = world[n].copy().apply_translation([dx, 0, 0])
            hits = intersections(moving, {k: world[k] for k in (g['guia'], g['tapa'])})
            if not hits:
                raise ValueError('Brida sin captura axial nominal: ' + n)
            capture.append(dict(boquilla=n, desplazamiento_x_mm=dx, testigo_interferencia=hits))
        hits = []
        for dz in np.linspace(0, 15, 61):
            moving = world[g['tapa']].copy().apply_translation([0, 0, dz])
            hits += [dict(desplazamiento_z_mm=float(dz), **h)
                     for h in intersections(moving, {k: world[k] for k in (g['guia'], n)})]
        maintenance.append(dict(id=g['tapa'], posiciones=61, paso_mm=.25,
            desplazamiento_mm=[0, 0, 15], interferencias=hits, barrido_continuo=False,
            estado='Guía y boquilla en banco; tornillo de tapa retirado. Desconexión inicial pendiente.'))
    if len(maintenance) != 5 or len(capture) != 10:
        raise ValueError('Guías de las cinco boquillas incompletas')
    reject_hits(maintenance, 'Mantenimiento local bloqueado')
    return capture, maintenance


def check_native_placement(loaded, replacements, expected_volumes):
    remaining = list(loaded.Solids())
    checks = []
    for name, mesh in replacements.items():
        found = next((s for s in remaining if np.allclose(p2.bounds(s), mesh.bounds, atol=.01)), None)
        if found is None or abs(found.Volume() - expected_volumes[name]) > 1e-5:
            raise ValueError('Posición o volumen STEP divergente: ' + name)
        remaining.remove(found)
        checks.append(dict(id=name, limites_mundo_mm=p2.bounds(found).tolist(), volumen_mm3=found.Volume()))
    if remaining:
        raise ValueError('STEP del subconjunto contiene sólidos extra')
    return checks


def generate(active, c):
    out = ROOT / OUTPUT
    out.mkdir(parents=True, exist_ok=True)
    dump(out / 'parametros-resueltos.json', c)
    ncfg, hcfg = copy.deepcopy(c['boquillas']), copy.deepcopy(c['campana'])
    ncfg['salida'], hcfg['salida'] = OUTPUT + '/boquillas', OUTPUT + '/campana'
    print('Reconstruyendo seis piezas analíticas…', flush=True)
    p1.generate(active, ncfg)
    nr = p1.verify(active, ncfg)
    p2.generate(active, hcfg)
    hr = p2.verify(active, hcfg)
    cat, world, refs = p2.reference_assembly(active)
    nc = read(out / 'boquillas/catalogo.json')
    replacements, entries = {}, []
    native = cq.Assembly(name='GTWIND_C3_P4_subconjunto_seis_piezas')
    for spec, part in zip(ncfg['boquillas'], nc['piezas']):
        solid = cq.importers.importStep(str(out / 'boquillas' / part['step'])).val()
        location = np.asarray(spec['centro_entrada_mm'])
        mesh = trimesh.load_mesh(out / 'boquillas' / part['stl'])
        mesh.apply_translation(location)
        replacements[spec['id']] = mesh
        native.add(solid, name=spec['id'], loc=cq.Location(cq.Vector(*location)))
        # Verify continuous probe against the ENTIRE assembled candidate later.
        entries.append(dict(id=spec['id'], tipo='solido_parametrico',
            stl='boquillas/' + part['stl'], step='boquillas/' + part['step'],
            local_a_mundo_mm=trimesh.transformations.translation_matrix(location).tolist()))
    hs = cq.importers.importStep(str(out / 'campana/campana_deposito.step')).val()
    replacements['campana_deposito'] = trimesh.load_mesh(out / 'campana/campana_deposito.stl')
    native.add(hs, name='campana_deposito')
    entries.append(dict(id='campana_deposito', tipo='solido_parametrico',
        stl='campana/campana_deposito.stl', step='campana/campana_deposito.step',
        local_a_mundo_mm=np.eye(4).tolist()))
    native.export(str(out / 'subconjunto-seis-piezas.step'))
    loaded = cq.importers.importStep(str(out / 'subconjunto-seis-piezas.step')).val()
    if len(loaded.Solids()) != 6 or not loaded.isValid():
        raise ValueError('STEP del subconjunto no conserva seis sólidos válidos')
    expected_volume = sum(p['volumen_mm3'] for p in nc['piezas']) + hs.Volume()
    if abs(loaded.Volume() - expected_volume) > 1e-5:
        raise ValueError('Volumen STEP del subconjunto divergente')
    native_positions = check_native_placement(loaded, replacements,
        {**{p['id']: p['volumen_mm3'] for p in nc['piezas']}, 'campana_deposito': hs.Volume()})
    world.update(replacements)
    retained = []
    for inst in cat['instancias']:
        if inst['id'] in replacements:
            continue
        src = ROOT / active['mecanica']['salida'] / '3d' / (inst['pieza'] + '.stl')
        dst = out / 'referencias-m12' / src.name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        if sha(src) != sha(dst):
            raise ValueError('Referencia retenida divergente')
        retained.append(dict(id=inst['id'], tipo='malla_referencia_m12',
            stl='referencias-m12/' + src.name, sha256=sha(src),
            local_a_mundo_mm=inst['stl_a_mundo_mm']))
    if len(retained) != 91 or len(world) != 97:
        raise ValueError('P4 debe reunir seis candidatos y 91 piezas M12')
    print('Comprobando montaje simultáneo, 18 servicios y cinco guías…', flush=True)
    physical = physical_refs(refs)
    installed = installed_checks(world, physical)
    services = service_checks(world, physical)
    capture, maintenance = guide_checks(cat, world)
    lumen = []
    for n, d in zip(ncfg['boquillas'], ncfg['parametros']['colas_mm']):
        probe = p1.lumen_probe(ncfg['parametros'], d)
        # Tessellate an actual analytic lumen probe in its installed location.
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'probe.stl'
            probe.exportStl(str(path), tolerance=.01, angularTolerance=.05, relative=False)
            mesh = trimesh.load_mesh(path).apply_translation(n['centro_entrada_mm'])
        lumen.append(dict(id=n['ramal'], cola_mm=d,
            interferencias=intersections(mesh, {**world, **physical})))
    reject_hits(lumen, 'Sonda interior bloqueada en el montaje')
    # Recompute hood interfaces using the simultaneous candidate assembly.
    # This checks the retained installed service state against actual P4 meshes.
    hood_reference = p2.reference_assembly(active)[1]['campana_deposito']
    hood_context = {**world, 'campana_deposito': hood_reference}
    hood_interfaces = p2.digital_checks(active, hcfg, hs, replacements['campana_deposito'],
                                        assembly=(cat, hood_context, refs))
    maintenance.append(dict(id='campana_deposito', **hood_interfaces['mantenimiento']))
    scene = trimesh.load(ROOT / active['mecanica']['salida'] / '3d/vitrina-ensamblada.glb', force='scene')
    for name, mesh in replacements.items():
        _, geometry = scene.graph[name]
        scene.delete_geometry(geometry)
        new = mesh.copy().apply_scale(.001)
        new.visual.vertex_colors = [34, 147, 169, 255]
        scene.add_geometry(new, node_name=name, geom_name=name)
    scene.metadata.update(revision='C3-P4', units='m', reference='C3-M12', fabricacion_liberada=False)
    scene.export(out / 'conjunto-p4.glb')
    exported = trimesh.load(out / 'conjunto-p4.glb', force='scene')
    nodes = set(exported.graph.nodes_geometry)
    if nodes != set(world) | set(refs) or not np.allclose(exported.bounds, [[0, 0, 0], [.4, .24, .21]], atol=1e-6):
        raise ValueError('GLB de conjunto incompleto o fuera de envolvente')
    parity = []
    for name, mesh in {**world, **refs}.items():
        transform, geometry = exported.graph[name]
        restored = exported.geometry[geometry].copy().apply_transform(transform).apply_scale(1000)
        if not np.allclose(mesh.bounds, restored.bounds, atol=.0004) or abs(mesh.volume - restored.volume) > .15:
            raise ValueError('Paridad GLB divergente: ' + name)
        parity.append(name)
    air = p1.hydraulic(active, ncfg)
    air.update(revision='C3-P4', geometria='C3-P4', cinco_boquillas_simultaneas=True)
    if air['colas_mm'] != [e['cola_mm'] for e in lumen]:
        raise ValueError('CAD y cálculo usan diámetros distintos')
    dump(out / 'comparacion-aire.json', air)
    catalog = dict(revision='C3-P4', referencia='C3-M12', piezas=entries + retained,
        fijaciones=cat['fijaciones'], cubierta_transparente=cat['cubierta_transparente'],
        step_subconjunto='subconjunto-seis-piezas.step', glb='conjunto-p4.glb',
        unidades_step='mm', unidades_stl='mm', unidades_glb='m',
        piezas_parametricas=6, piezas_malla_referencia=91, sustituye_montaje=False,
        nota='STEP contiene seis sólidos; las otras 91 piezas siguen como mallas M12 con fuentes históricas.')
    dump(out / 'catalogo.json', catalog)
    report = dict(revision='C3-P4', comprobaciones_superadas=True, piezas=97,
        piezas_parametricas=6, referencias_impresas_preservadas=91,
        referencias_fisicas=len(physical), fijaciones=len(cat['fijaciones']),
        solidos_step_recargados=6, posiciones_step_recargado=native_positions, paridad_glb_nodos=parity,
        colisiones=installed, servicios=services, sondas_instaladas=lumen,
        captura_axial=capture, mantenimiento=maintenance,
        boquillas=nr['boquillas'], campana={**hr, **hood_interfaces, 'contexto_montaje': 'C3-P4 simultáneo'},
        encaje_nominal_comprobado=True, encaje_fisico_validado=False,
        tolerancias_fabricacion_validadas=False, barridos_continuos=False,
        retirada_inicial_enlaces_validada=False, sustituye_montaje=False,
        fabricacion_liberada=False, niebla='OFF', ensayos_fisicos=0)
    dump(out / 'verificacion-conjunto.json', report)
    prepare_viewer(out, world, refs, replacements, report)
    return report


def prepare_viewer(out, world, refs, replacements, report):
    objects = []
    # Hardware is present in GLB; omit small fasteners from the web view only.
    for name, mesh in {**world, **refs}.items():
        if name.startswith(('ref_fijacion_', 'ref_paso_', 'ref_organizacion_')):
            continue
        color = ([.12, .57, .66, 1] if name in replacements else
                 [.7, .79, .87, .18] if name.startswith('ref_panel') else
                 [.85, .53, .13, .25] if name == 'ref_coche_reserva' else
                 [.16, .56, .43, 1] if name.startswith('ref_recorrido') else
                 [.17, .19, .22, 1])
        data = np.column_stack((mesh.triangles.reshape(-1, 3), np.repeat(mesh.face_normals, 3, axis=0)))
        objects.append(dict(name=name, candidate=name in replacements, color=color,
            count=len(data), buf=base64.b64encode(data.astype('<f4').tobytes()).decode()))
    source = (ROOT / 'cad/visor_vitrina.html').read_text()
    source = source.replace('__GEOMETRY__', json.dumps(objects, separators=(',', ':')))
    source = source.replace('C2-D1', 'C3-P4').replace('Vitrina completa', 'Conjunto paramétrico')
    source = source.replace('660 × 432 × 260 mm · Diseño digital para el Huracán Performante 1:18',
        '400 × 240 × 210 mm · Cinco boquillas y campana candidatas en M12')
    source = source.replace('center=[330,216,125]', 'center=[200,120,105]')
    source = source.replace('s=zoom/450,aspect=canvas.width/canvas.height;',
        'aspect=canvas.width/canvas.height,s=zoom/250*Math.min(1,aspect*.92);')
    source = source.replace('<option value="structure">Piezas impresas</option>',
        '<option value="structure">Piezas impresas</option><option value="candidate">Seis piezas nuevas</option>'
        '<option value="services">Conductos y piezas nuevas</option>')
    source = source.replace("if(mode==='structure')", "if(mode==='candidate')return o.candidate;"
        "if(mode==='services')return o.candidate||o.name.startsWith('ref_recorrido_');if(mode==='structure')")
    start, end = source.index('<p class="small">'), source.index('</main>')
    source = source[:start] + ('<p>Azul: cinco boquillas y campana paramétricas. Negro: 91 piezas M12 conservadas. '
        'Verde: recorridos nominales. El bloque ámbar es la reserva del coche; no su geometría medida.</p>'
        '<p>Seis sólidos STEP recargados, 18 servicios con margen radial de 0,2 mm y seis operaciones de mantenimiento '
        'comprobadas en los estados declarados. Sin validación física. Niebla OFF; fabricación no liberada.</p>'
        '<p><a href="subconjunto-seis-piezas.step">STEP de seis piezas</a> · '
        '<a href="conjunto-p4.glb">Montaje completo GLB</a> · <a href="verificacion-conjunto.json">Comprobaciones</a> · '
        '<a href="comparacion-aire.json">Aire seco</a> · <a href="LEEME.md">Guía</a></p>') + source[end:]
    (out / 'visor-conjunto.html').write_text(source)
    (out / 'LEEME.md').write_text((ROOT / EDITABLE[-1]).read_text())


def input_names(active, c):
    # Include all registered input closures so the standalone estado/P1 also work.
    from gtwind import candidate_inputs
    names = candidate_inputs(active) | {e['ruta'] for e in active['fuentes']}
    names.update(e['ruta'] for e in read(ROOT / active['mecanica']['configuracion'])['fuentes'])
    names.update(e['ruta'] for e in c['fuentes'])
    return names


def package(active, c):
    out = ROOT / OUTPUT
    names = input_names(active, c) | set(EDITABLE) | {
        CONFIG, 'AGENTS.md', 'gtwind.py', 'cad/proyecto.py', 'data/proyecto-activo.json',
        'cad/requirements-piloto.lock.txt', 'cad/requirements-piloto.txt'}
    names.update(str(p.relative_to(ROOT)) for p in out.rglob('*') if p.is_file()
                 and p.name not in (ZIP, 'manifest.json'))
    entries = [dict(ruta=n, sha256=sha(ROOT / n)) for n in sorted(names)]
    dump(out / 'manifest.json', dict(revision='C3-P4', archivos=entries,
        entorno='cad/requirements-piloto.lock.txt', fuentes_editables=True, fabricacion_liberada=False))
    with zipfile.ZipFile(out / ZIP, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in sorted(names | {OUTPUT + '/manifest.json'}):
            z.write(ROOT / n, n)
    with zipfile.ZipFile(out / ZIP) as z:
        if z.testzip() is not None:
            raise ValueError('ZIP P4 dañado')
        for e in entries:
            import hashlib
            if hashlib.sha256(z.read(e['ruta'])).hexdigest() != e['sha256']:
                raise ValueError('ZIP P4 divergente')


def reproduce():
    out = ROOT / OUTPUT
    expected = read(out / 'verificacion-conjunto.json')
    air = read(out / 'comparacion-aire.json')
    with tempfile.TemporaryDirectory(prefix='gtwind-p4-repro-') as directory:
        work = Path(directory)
        with zipfile.ZipFile(out / ZIP) as z:
            manifest = json.loads(z.read(OUTPUT + '/manifest.json'))
            import hashlib
            for e in manifest['archivos']:
                if hashlib.sha256(z.read(e['ruta'])).hexdigest() != e['sha256']:
                    raise ValueError('Fuente ZIP alterada')
            z.extractall(work)
        shutil.rmtree(work / OUTPUT)
        record = work / 'outputs/registro-fixture.json'
        record.write_text('{"presion_pa":null,"caudal_l_min":0}\n')
        original = record.read_bytes()
        result = subprocess.run([sys.executable, 'gtwind.py', 'conjunto-parametrico'], cwd=work,
                                capture_output=True, text=True)
        if result.returncode:
            raise RuntimeError(result.stdout + result.stderr)
        actual = read(work / OUTPUT / 'verificacion-conjunto.json')
        if expected != actual or air != read(work / OUTPUT / 'comparacion-aire.json'):
            raise ValueError('P4 no reproduce geometría, interfaces o cálculo')
        if record.read_bytes() != original:
            raise ValueError('Registro temporal modificado')
        # Corrupt only the isolated new generator; prove stale approvals are removed.
        generator = work / 'cad/conjunto_parametrico_p4.py'
        prior = sha(work / OUTPUT / ZIP)
        with generator.open('a') as f:
            f.write('\ndef installed_checks(world, physical):\n    raise ValueError("FALLO_INYECTADO_P4")\n')
        failed = subprocess.run([sys.executable, 'gtwind.py', 'conjunto-parametrico'], cwd=work,
                                capture_output=True, text=True)
        if failed.returncode == 0 or 'FALLO_INYECTADO_P4' not in failed.stderr:
            raise ValueError('Fallo inyectado no rechazado')
        flow = read(work / OUTPUT / 'verificacion-flujo.json')
        if flow['resultado'] != 'fallido' or any((work / OUTPUT / n).exists()
            for n in APPROVALS if n != 'verificacion-flujo.json'):
            raise ValueError('Fallo conserva aprobaciones antiguas')
        if not any(sha(p) == prior for p in (work / 'outputs/historico').glob('*.zip')):
            raise ValueError('Entrega anterior no archivada')
        if record.read_bytes() != original:
            raise ValueError('Fallo altera registros')
    dump(out / 'verificacion-reproduccion.json', dict(revision='C3-P4',
        reconstruccion_desde_zip=True, geometria_e_interfaces_recalculadas=True,
        calculo_aire_identico=True, registro_cero_y_null_preservado=True,
        fallo_inyectado_sin_aprobaciones=True, entrega_anterior_archivada=True,
        fabricacion_liberada=False))


def run(browser=False, reconstruction=False):
    from gtwind import records, archive_delivery
    active, c = resolve_inputs()
    out = ROOT / OUTPUT
    inputs = input_names(active, c) | set(EDITABLE) | {CONFIG, 'data/proyecto-activo.json',
        'gtwind.py', 'cad/proyecto.py', 'cad/requirements-piloto.lock.txt'}
    before = {n: sha(ROOT / n) for n in inputs}
    preserved = records()
    started = time.monotonic()
    archive_delivery(out, ZIP)
    out.mkdir(parents=True, exist_ok=True)
    for name in APPROVALS:
        (out / name).unlink(missing_ok=True)
    try:
        report = generate(active, c)
        subprocess.run([sys.executable, 'tests/conjunto_p4_test.py'], cwd=ROOT, check=True)
        if browser:
            subprocess.run([os.environ.get('GTWIND_NODE', 'node'), 'tests/conjunto_p4_visor_test.cjs'],
                           cwd=ROOT, check=True)
        result = dict(revision='C3-P4', resultado='superado', piezas=97, piezas_parametricas=6,
            piezas_m12_preservadas=91, servicios=18, operaciones_mantenimiento=6,
            fuentes_preservadas=True, registros_preservados=len(preserved),
            navegador_verificado=browser, reconstruccion_desde_zip=False,
            fabricacion_liberada=False, niebla='OFF', ensayos_fisicos=0)
        if records() != preserved or any(sha(ROOT / n) != h for n, h in before.items()):
            raise ValueError('Registros o referencias alterados durante la generación P4')
        dump(out / 'verificacion-flujo.json', result)
        package(active, c)
        if records() != preserved or any(sha(ROOT / n) != h for n, h in before.items()):
            raise ValueError('Registros o referencias alterados durante el empaquetado P4')
        if reconstruction:
            reproduce()
            result['reconstruccion_desde_zip'] = True
        if records() != preserved or any(sha(ROOT / n) != h for n, h in before.items()):
            raise ValueError('Registros o referencias alterados durante P4')
        result['segundos'] = round(time.monotonic() - started, 2)
        dump(out / 'verificacion-flujo.json', result)
        package(active, c)
        print(json.dumps({**result, 'paquete': OUTPUT + '/' + ZIP}, ensure_ascii=False, indent=2))
    except Exception as error:
        for name in APPROVALS:
            (out / name).unlink(missing_ok=True)
        for sub in ('boquillas', 'campana'):
            (out / sub / 'verificacion-cad.json').unlink(missing_ok=True)
        dump(out / 'verificacion-flujo.json', dict(revision='C3-P4', resultado='fallido',
            error=str(error), fabricacion_liberada=False, niebla='OFF'))
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--navegador', action='store_true')
    parser.add_argument('--reproducir', action='store_true')
    args = parser.parse_args()
    run(args.navegador, args.reproducir)
