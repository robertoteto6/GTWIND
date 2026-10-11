"""A9-C3: fresh M12 registration and five simultaneous exploratory sources.

Standard-library preparation; no mutation of historical simulations or hardware.
Geometry is a registered rectangular chamber and assumed car, not complete CAD CFD.
"""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
CONFIG = 'data/simulacion-m12-a9.json'
OUTPUT = 'outputs/simulacion-m12-a9-20261009'
ZIP = 'simulacion-m12-a9.zip'
GENERATED = ('parametros-resueltos.json', 'enlace-geometria.json', 'campana-calculos.json',
             'resultados-numericos.json', 'visor-m12.html', 'LEEME.md')
APPROVALS = ('manifest.json', ZIP, 'verificacion-flujo.json', 'verificacion-visor.json',
             'verificacion-reproduccion.json', 'verificacion-pruebas.json')
SOURCE_PATHS = (
    'data/c3-niebla-cad.json', 'data/c3-electromontaje.json', 'data/simulacion-humo-a6.json',
    'outputs/c3-entrada-boquillas-20261007/catalogo.json',
    'outputs/c3-entrada-boquillas-20261007/comparacion-aire.json', 'cad/flujo3d.js')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def dump(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')


def source_names():
    catalog = read(ROOT / SOURCE_PATHS[3])
    return list(SOURCE_PATHS) + [OUTPUT_M12 + '/3d/' + n['id'] + '.stl'
        for n in catalog['boquillas_desmontables']]


OUTPUT_M12 = 'outputs/c3-entrada-boquillas-20261007'


def resolve():
    c = read(ROOT / CONFIG)
    if (c['revision'] != 'A9-C3' or c['mecanica'] != 'C3-M12' or c['salida'] != OUTPUT
            or c['electronica_referencia'] != 'C3-E1' or c['sustituye_montaje'] is not False
            or c['niebla_habilitada'] is not False or c['fabricacion_liberada'] is not False):
        raise ValueError('A9 debe conservar referencias M12/E1 y permisos OFF')
    if set(e['ruta'] for e in c['fuentes']) != set(source_names()):
        raise ValueError('Cierre de fuentes A9 incompleto')
    for e in c['fuentes']:
        path = (ROOT / e['ruta']).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file() or sha(path) != e['sha256']:
            raise ValueError('Fuente cambiada o ausente: ' + e['ruta'])
    if c['medidas'] != dict(velocidad_camara_m_s=None, presion_disponible_pa=None,
                           dimensiones_miniatura_mm=None, distribucion_gotas_um=None):
        raise ValueError('Medidas pertenecen a un expediente físico; null debe conservarse')
    if c['supuestos'] != dict(velocidades_camara_m_s=[.2, .3, .4], rho_kg_m3=1.2,
                             mu_pa_s=1.81e-5, direccion_salidas=[1, 0, 0]):
        raise ValueError('Supuestos A9 no reconocidos; revisar contrato antes de cambiar')
    return c


def stl_dimensions(path):
    data = path.read_bytes()
    if len(data) < 84:
        raise ValueError('STL incompleto')
    n = struct.unpack_from('<I', data, 80)[0]
    if len(data) != 84 + 50*n or not n:
        raise ValueError('Se esperaba STL binario completo de M12')
    low, high = [math.inf]*3, [-math.inf]*3
    for t in range(n):
        v = struct.unpack_from('<9f', data, 84 + 50*t + 12)
        for i, x in enumerate(v):
            if not math.isfinite(x):
                raise ValueError('Vértice no finito')
            low[i % 3] = min(low[i % 3], x)
            high[i % 3] = max(high[i % 3], x)
    return [b-a for a, b in zip(low, high)]


def derive(c):
    m12, dims, base, cat, network = [read(ROOT / p) for p in SOURCE_PATHS[:5]]
    if m12['revision'] != c['mecanica'] or cat['revision'] != c['mecanica'] or network['revision'] != c['mecanica']:
        raise ValueError('Revisiones de geometría y red incompatibles')
    if cat['unidades_stl'] != 'mm' or cat['unidades_glb'] != 'm':
        raise ValueError('Unidades de geometría incompatibles')
    if network['fuente_catalogo']['sha256'] != sha(ROOT / SOURCE_PATHS[3]):
        raise ValueError('La red no corresponde al catálogo M12')
    refs = {r['id']: r['limites_mm'] for r in cat['referencias_no_imprimir']}
    left, right, roof = [refs[k] for k in ('ref_panel_lateral_1', 'ref_panel_lateral_2', 'ref_panel_techo')]
    origin = [max(left[0][0], right[0][0], roof[0][0]), left[1][1], dims['origen_camara_mm'][2]]
    high = [min(left[1][0], right[1][0], roof[1][0]), right[0][1], roof[0][2]]
    chamber = [b-a for a, b in zip(origin, high)]
    if chamber != dims['camara_libre_entre_cristales_mm'] or origin != dims['origen_camara_mm']:
        raise ValueError('Caras del vidrio y cámara declarada divergentes')
    reserve = refs['ref_coche_reserva']
    s = copy.deepcopy(base['settings'])
    s.update(chamber=chamber, car=dims['dimensiones_coche_estimadas_mm'],
             front=reserve[0][0]-origin[0], base=reserve[0][2]-origin[2],
             offset=(reserve[0][1]+reserve[1][1])/2-origin[1]-chamber[1]/2,
             nx=32, warmup=.15, duration=1.5, sourceRadiusMM=12, droplet=10,
             jetyaw=0, jetpitch=0, diameter=2)
    nozzles = cat['boquillas_desmontables']
    if [n['ramal'] for n in nozzles] != ['T1', 'T2', 'T3', 'T4', 'T5']:
        raise ValueError('Lista de boquillas fuera del orden T1–T5')
    pieces = {p['archivo']: p for p in cat['piezas']}
    geometry = []
    for n in nozzles:
        file = n['id'] + '.stl'
        path = ROOT / OUTPUT_M12 / '3d' / file
        if sha(path) != pieces[file]['sha256']:
            raise ValueError('STL no corresponde al catálogo')
        measured = stl_dimensions(path)
        if any(abs(a-b) > .01 for a, b in zip(measured, pieces[file]['envolvente_impresion_mm'])):
            raise ValueError('STL con dimensiones divergentes')
        tip = n['punta_mm']
        arc_end = n['arcos'][-1]['fin_mm']
        direction = [tip[i]-arc_end[i] for i in range(3)]
        if direction[0] <= 0 or direction[1:] != [0, 0] or n['interior_codo_mm'] != 2:
            raise ValueError('Dirección o diámetro de punta M12 no reconocidos')
        local = [v-o for v, o in zip(tip, origin)]
        if any(v <= 0 or v >= chamber[i] for i, v in enumerate(local)):
            raise ValueError('Punta fuera de cámara')
        geometry.append(dict(id=n['ramal'], pieza=n['id'], punta_cad_mm=tip,
            punta_local_mm=local, direccion=[1, 0, 0], interior_punta_mm=2,
            interior_cola_mm=n['paso_espiga_mm'], dimensiones_stl_mm=measured))
    if [g['interior_cola_mm'] for g in geometry] != m12['colas_mm'] or m12['colas_mm'] != network['colas_mm']:
        raise ValueError('Diámetros de cola divergentes de N4')
    envelope = [[origin[0]+s['front'], origin[1]+chamber[1]/2-s['car'][1]/2,
                 origin[2]+s['base']],
                [origin[0]+s['front']+s['car'][0], origin[1]+chamber[1]/2+s['car'][1]/2,
                 origin[2]+s['base']+s['car'][2]]]
    if any(envelope[0][a] < reserve[0][a] or envelope[1][a] > reserve[1][a] for a in range(3)):
        raise ValueError('Coche supuesto fuera de reserva')
    s['nozzle'] = geometry[0]['punta_local_mm']
    losses = {e['perdidas']: e['objetivo'] for e in network['escenarios']}
    cases = []
    for loss in ('sin_locales', 'K2', 'K8'):
        goal = losses[loss]
        if [r['id'] for r in goal['ramales']] != [g['id'] for g in geometry]:
            raise ValueError('Red y geometría desordenadas')
        for with_car in (False, True):
            for u in c['supuestos']['velocidades_camara_m_s']:
                settings = copy.deepcopy(s)
                settings.update(u=u, withCar=with_car, jets=[])
                for g, q, r in zip(geometry, goal['caudales_m3_s'], goal['ramales']):
                    v = q/(math.pi*(g['interior_punta_mm']/1000)**2/4)
                    if abs(v-r['velocidad_m_s']) > 1e-12:
                        raise ValueError('Caudal SI y velocidad de punta divergentes')
                    settings['jets'].append(dict(id=g['id'], point=g['punta_local_mm'],
                        direction=g['direccion'], diameter=g['interior_punta_mm'], v=v))
                settings['v'] = max(j['v'] for j in settings['jets'])
                cases.append(dict(id=f'A9-M12-{loss}-U{round(u*100):03d}-'+('COCHE' if with_car else 'VACIA'),
                    settings=settings, perdidas=loss, presion_fuente_supuesta_pa=goal['presion_fuente_pa'],
                    caudal_boquillas_m3_s=goal['caudal_comun_m3_s'], medidas=None))
    return dict(revision=c['revision'], mecanica='C3-M12', origen_cad_mm=origin,
        camara_mm=chamber, reserva_coche_cad_mm=reserve, envolvente_coche_supuesta_cad_mm=envelope,
        nozzles=geometry, fuentes=c['fuentes'], casos=cases, datos_nominales='Geometría CAD M12',
        supuestos=c['supuestos'], medidas=c['medidas'], niebla='OFF', validacion_fisica=False,
        alcance='Caja entre cristales y coche supuesto; sin obstáculos del montaje ni plenums. '
                'Cinco fuentes regularizadas. Caudales N4 impuestos con puntas a presión igual; '
                'no hay acoplamiento de retorno a la red ni predicción de visibilidad.')


def prepare(c, out, numerical=None):
    resolved = derive(c)
    dump(out / GENERATED[0], resolved)
    dump(out / GENERATED[1], {k: v for k, v in resolved.items() if k != 'casos'})
    dump(out / GENERATED[2], resolved['casos'])
    html = (ROOT / 'cad/visor_m12_a9.html').read_text()
    for marker, value in (
        ('__CONFIG__', json.dumps(resolved, ensure_ascii=False).replace('</', '<\\/')),
        ('__RESULTS__', json.dumps(numerical, ensure_ascii=False).replace('</', '<\\/')),
        ('__FLOW__', (ROOT / 'cad/flujo3d.js').read_text()),
        ('__MULTI__', (ROOT / 'cad/flujo3d_a9.js').read_text())):
        html = html.replace(marker, value)
    (out / 'visor-m12.html').write_text(html)
    (out / 'LEEME.md').write_text((ROOT / 'docs/38-flujo-m12-cinco-boquillas-a9.md').read_text())
    # Template only, never overwrite evidence.
    template = out / 'registro-ensayos.json'
    if not template.exists():
        dump(template, dict(revision='A9-C3', mecanica='C3-M12', ensayos=[],
            instrucciones='Añadir únicamente medidas reales con condición, fecha y método; no hay ensayos precargados.'))
    return resolved


def protected():
    folders = ['outputs/simulacion-humo-a8-20261005', 'electronica/c3-e1', 'electronica/c3-q3',
               'firmware/gtwind_c3_e1', 'firmware/gtwind_c3_q3']
    files = {p for folder in folders for p in (ROOT / folder).rglob('*') if p.is_file()}
    files.update(p for p in (ROOT / 'outputs').rglob('*') if p.is_file() and
                 'registro' in p.name.lower() and p.suffix in ('.json', '.csv'))
    return {str(p.relative_to(ROOT)): sha(p) for p in files}


def package(c, out):
    names = set(e['ruta'] for e in c['fuentes']) | {
        CONFIG, 'AGENTS.md', 'cad/simulacion_m12_a9.py', 'cad/flujo3d_a9.js',
        'cad/visor_m12_a9.html', 'cad/calcular_m12_a9.cjs',
        'docs/38-flujo-m12-cinco-boquillas-a9.md',
        'tests/simulacion_m12_a9_test.py', 'tests/flujo_m12_a9_test.cjs',
        'tests/flujo_m12_a9_visor_test.cjs'}
    # A physical record is not needed for reproduction and is preserved separately.
    names.update(str(p.relative_to(ROOT)) for p in out.iterdir() if p.is_file()
                 and p.name not in (ZIP, 'manifest.json', 'registro-ensayos.json'))
    entries = [dict(ruta=n, sha256=sha(ROOT / n)) for n in sorted(names)]
    dump(out / 'manifest.json', dict(revision='A9-C3', archivos=entries,
        unidades={'entrada': 'mm', 'solver': 'SI'}, validacion_fisica=False, fabricacion_liberada=False))
    with zipfile.ZipFile(out / ZIP, 'w', zipfile.ZIP_DEFLATED) as archive:
        for n in sorted(names | {str((out / 'manifest.json').relative_to(ROOT))}):
            archive.write(ROOT / n, n)
    with zipfile.ZipFile(out / ZIP) as archive:
        if archive.testzip() is not None:
            raise RuntimeError('Paquete A9 dañado')
    return out / ZIP


def reproduction(destination):
    with tempfile.TemporaryDirectory(prefix='gtwind-a9-repro-') as temp:
        folder = Path(temp)
        with zipfile.ZipFile(destination) as archive:
            archive.extractall(folder)
        manifest = read(folder / OUTPUT / 'manifest.json')
        for e in manifest['archivos']:
            if sha(folder / e['ruta']) != e['sha256']:
                raise RuntimeError('Huella extraída divergente')
        expected = {n: sha(folder / OUTPUT / n) for n in GENERATED}
        shutil.rmtree(folder / OUTPUT)
        subprocess.run([sys.executable, 'cad/simulacion_m12_a9.py'], cwd=folder, check=True)
        if any(sha(folder / OUTPUT / n) != v for n, v in expected.items()):
            raise RuntimeError('Reconstrucción A9 divergente')
        return dict(revision='A9-C3', resultado='superado', artefactos_identicos=len(expected),
                    reconstruccion_sin_resultados_previos=True)


def run(browser=False, reproduce=False):
    # Fixed safe output means even a malformed config invalidates current approval.
    out = ROOT / OUTPUT
    out.mkdir(parents=True, exist_ok=True)
    if (out / ZIP).exists():
        with zipfile.ZipFile(out / ZIP) as previous:
            if previous.testzip() is not None:
                raise RuntimeError('Entrega A9 anterior dañada; conservar antes de regenerar')
        digest = sha(out / ZIP)
        target = ROOT / 'outputs/historico' / (out.name + '-' + digest + '.zip')
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and sha(target) != digest:
            raise RuntimeError('Historia A9 divergente')
        if not target.exists():
            shutil.copyfile(out / ZIP, target)
        dump(target.with_suffix('.json'), dict(origen=str((out / ZIP).relative_to(ROOT)), sha256=digest))
    for name in APPROVALS:
        (out / name).unlink(missing_ok=True)
    for name in GENERATED:
        (out / name).unlink(missing_ok=True)
    if not (out / 'registro-ensayos.json').exists():
        dump(out / 'registro-ensayos.json', dict(revision='A9-C3', mecanica='C3-M12', ensayos=[],
            instrucciones='Añadir únicamente medidas reales con condición, fecha y método; no hay ensayos precargados.'))
    before = protected()
    node = __import__('os').environ.get('GTWIND_NODE', 'node')
    try:
        c = resolve()
        inputs = {e['ruta']: sha(ROOT / e['ruta']) for e in c['fuentes']}
        report = prepare(c, out)
        subprocess.run([sys.executable, 'tests/simulacion_m12_a9_test.py'], cwd=ROOT, check=True)
        subprocess.run([node, 'tests/flujo_m12_a9_test.cjs'], cwd=ROOT, check=True)
        subprocess.run([node, 'cad/calcular_m12_a9.cjs'], cwd=ROOT, check=True)
        prepare(c, out, read(out / 'resultados-numericos.json'))
        if browser:
            subprocess.run([node, 'tests/flujo_m12_a9_visor_test.cjs'], cwd=ROOT, check=True)
        if protected() != before or any(sha(ROOT / n) != v for n, v in inputs.items()):
            raise RuntimeError('Referencias o registros cambiaron durante A9')
        result = dict(revision='A9-C3', resultado='superado', geometria='C3-M12',
            cinco_boquillas_simultaneas=True, condiciones_preparadas=len(report['casos']),
            fuentes_y_registros_preservados=True, navegador_verificado=browser,
            reconstruccion_desde_zip=False, convergencia_malla_demostrada=False,
            validacion_fisica=False, fabricacion_liberada=False, niebla='OFF', ensayos_fisicos=0)
        dump(out / 'verificacion-flujo.json', result)
        destination = package(c, out)
        if reproduce:
            dump(out / 'verificacion-reproduccion.json', reproduction(destination))
            result['reconstruccion_desde_zip'] = True
            dump(out / 'verificacion-flujo.json', result)
            destination = package(c, out)
        if protected() != before:
            raise RuntimeError('Registros alterados durante reproducción')
        print(json.dumps({**result, 'paquete': str(destination.relative_to(ROOT))}, ensure_ascii=False))
    except Exception as error:
        for name in APPROVALS:
            (out / name).unlink(missing_ok=True)
        for name in GENERATED:
            (out / name).unlink(missing_ok=True)
        dump(out / 'verificacion-flujo.json', dict(revision='A9-C3', resultado='fallido',
             error=str(error), niebla='OFF', fabricacion_liberada=False))
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--navegador', action='store_true')
    parser.add_argument('--reproducir', action='store_true')
    args = parser.parse_args()
    run(args.navegador, args.reproducir)
