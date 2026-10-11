"""C3-Q1: electrical and dry-air study; standard-library entrypoint, no hardware I/O."""
import argparse
import copy
import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

from proyecto import read, dump, sha, check_sources, checked_path, positive
from analizar_niebla_n3 import red_actual, objetivo, resolver, describir

ROOT = Path(__file__).resolve().parents[1]
CONFIG = 'data/control-niebla-q1.json'
IDS = [f'T{i}' for i in range(1, 6)]
INPUTS = {
    'data/c3-electronica.json', 'data/c3-electromontaje.json',
    'data/c3-niebla-cad.json', 'data/c3-niebla-n3.json', 'data/humedo-p3.json',
    'data/atomizador-seeed-p3.json', 'data/fichas-control-niebla-q1.json',
    'outputs/c3-electromontaje-20261006/verificacion-montaje.json',
    'outputs/c3-electromontaje-20261006/recorridos.csv',
    'outputs/c3-niebla-20261007/analisis-niebla.json',
    'outputs/c3-entrada-boquillas-20261007/comparacion-aire.json',
    'outputs/c3-entrada-boquillas-20261007/catalogo.json',
    'firmware/gtwind_c3_e1/control.h', 'firmware/gtwind_c3_e1/alimentacion.h',
    'firmware/gtwind_c3_e1/gtwind_c3_e1.ino'
}


def resolve():
    c = read(ROOT / CONFIG)
    active = read(ROOT / 'data/proyecto-activo.json')
    if (c['revision'] != 'C3-Q1' or c['mecanica'] != active['mecanica']['revision']
            or c['electronica'] != active['electronica']['revision']):
        raise ValueError('Q1 requiere las referencias vigentes M12/E1')
    if {s['ruta'] for s in c['fuentes']} != INPUTS or len(c['fuentes']) != len(INPUTS):
        raise ValueError('Fuentes Q1 incompletas o duplicadas')
    check_sources(c['fuentes'])
    out = checked_path(c['salida'])
    expected = ROOT / 'outputs/control-niebla-q1-20261007'
    if out != expected.resolve():
        raise ValueError('Q1 requiere su carpeta propia de entrega')
    if out.exists() and (not (out / 'parametros-resueltos.json').is_file()
            or read(out / 'parametros-resueltos.json')['revision'] != 'C3-Q1'):
        raise ValueError('Carpeta Q1 ocupada por otra entrega')
    a = c['supuestos']
    if set(a) != {'seccion_cobre_mm2', 'resistividad_20c_ohm_mm2_m', 'coeficiente_cobre_k',
                 'reserva_servicio_mm', 'reserva_buffer_a', 'temperaturas_c', 'presiones_exploratorias_pa'}:
        raise ValueError('Parámetros Q1 no reconocidos')
    for k in ('seccion_cobre_mm2', 'resistividad_20c_ohm_mm2_m', 'coeficiente_cobre_k'):
        positive(a[k], k)
    for k in ('reserva_servicio_mm', 'reserva_buffer_a'):
        if isinstance(a[k], bool) or not isinstance(a[k], (int, float)) or not math.isfinite(a[k]) or a[k] < 0:
            raise ValueError('Supuesto no negativo requerido: ' + k)
    for k in ('temperaturas_c', 'presiones_exploratorias_pa'):
        values = a[k]
        if not isinstance(values, list) or not values or len(set(values)) != len(values):
            raise ValueError('Lista de escenarios inválida: ' + k)
        for v in values:
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
                raise ValueError('Escenario no finito: ' + k)
            if (k == 'presiones_exploratorias_pa' and v < 0) or (k == 'temperaturas_c' and not 20 <= v <= 60):
                raise ValueError('Escenario fuera del dominio Q1: ' + k)
    return c, out


def constant_power(v_source, resistance, power, auxiliary):
    """High-voltage root of V = Vs - R(P/V + Iaux), before current limiting."""
    for value in (v_source, resistance, power, auxiliary):
        if not math.isfinite(value) or value < 0:
            raise ValueError('Modelo eléctrico fuera de dominio')
    if v_source <= 0:
        raise ValueError('Fuente positiva requerida')
    available = v_source - resistance * auxiliary
    disc = available * available - 4 * resistance * power
    if disc < 0 or available <= 0:
        return None
    v = (available + math.sqrt(disc)) / 2
    return dict(tension_v=v, corriente_a=power / v + auxiliary)


def analyze(c):
    e = read(ROOT / 'data/c3-electronica.json')
    m11 = read(ROOT / 'data/c3-electromontaje.json')
    verification = read(ROOT / 'outputs/c3-electromontaje-20261006/verificacion-montaje.json')
    m12 = read(ROOT / 'data/c3-niebla-cad.json')
    cat = read(ROOT / 'outputs/c3-entrada-boquillas-20261007/catalogo.json')
    n3 = read(ROOT / 'outputs/c3-niebla-20261007/analisis-niebla.json')
    reference = read(ROOT / 'outputs/c3-entrada-boquillas-20261007/comparacion-aire.json')
    wet = read(ROOT / 'data/humedo-p3.json')
    specs = read(ROOT / 'data/fichas-control-niebla-q1.json')
    if (e['revision'] != 'C3-E1' or m12['revision'] != 'C3-M12'
            or m11['revision'] != 'C3-M11' or not verification['pruebas_digitales_superadas']
            or e['niebla_habilitada'] or e['placa']['fabricacion_liberada']
            or 'UMIST:4' not in e['terminales_nc']):
        raise ValueError('Contrato E1/M12 incompatible con el estudio')
    routes = [r for r in n3['rutas'] if r['id'] in IDS]
    if [r['id'] for r in routes] != IDS or [n['ramal'] for n in cat['boquillas_desmontables']] != IDS:
        raise ValueError('La lista de ramas debe conservar T1–T5')
    # The low-voltage Grove harness is distinct from the untouched excitation cable.
    driver = next(r for r in m11['rutas'] if r['id'] == 'GROVE_DRIVER')
    vr = next(r for r in verification['rutas'] if r['id'] == driver['id'])
    length = next(s['longitud_mm'] for s in vr['escenarios'] if s['radio_mm'] == driver['radio_objetivo_mm'])
    if not math.isclose(length, driver['longitud_centrolinea_mm'], abs_tol=1e-8):
        raise ValueError('Longitud Grove inconsistente')
    a, switch = c['supuestos'], e['protecciones']['proteccion_mist']
    with (ROOT/'outputs/c3-electromontaje-20261006/recorridos.csv').open(newline='') as f:
        service = next(row for row in csv.DictReader(f) if row['ruta'] == 'GROVE_DRIVER')
    if a['reserva_servicio_mm'] != float(service['reserva_mantenimiento_propuesta_mm']):
        raise ValueError('Reserva Grove debe conservar la propuesta de recorrido M11')
    r = switch['RILIM_ohm'] / 1000
    tol = switch['tolerancia_resistor_pct'] / 100
    ti = specs['interruptor']
    low = ti['ecuacion_minimo'][0] / (r * (1 + tol)) ** ti['ecuacion_minimo'][1] / 1000
    high = ti['ecuacion_maximo'][0] / (r * (1 - tol)) ** ti['ecuacion_maximo'][1] / 1000
    nominal = ti['ecuacion_nominal'][0] / r ** ti['ecuacion_nominal'][1] / 1000
    buck = specs['buck']
    vb = buck['tension_nominal_v']
    error = sum(buck[k] for k in ('ajuste_maximo_fraccion', 'regulacion_linea_maxima_fraccion',
                                 'regulacion_carga_maxima_fraccion'))
    scenarios = []
    for voltage in (vb, vb * (1 - error)):
        for temp in a['temperaturas_c']:
            for reserve in (0, a['reserva_servicio_mm']):
                # mm -> m at the cable calculation boundary; both power conductors included.
                wire = a['resistividad_20c_ohm_mm2_m'] * (1 + a['coeficiente_cobre_k'] * (temp - 20)) * 2 * (length + reserve) / 1000 / a['seccion_cobre_mm2']
                for name, ron in [('tipico_25c', switch['r_on_tipica_25c_ohm']),
                                  ('max_ficha', switch['r_on_max_menos40_a125c_ohm'])]:
                    # Typical R_on at other temperatures is an explicit sensitivity, not a guarantee.
                    result = constant_power(voltage, wire + ron, specs['grove']['potencia_maxima_w'], a['reserva_buffer_a'])
                    valid = result is not None and result['corriente_a'] < low
                    scenarios.append(dict(buck_v=voltage, temperatura_c=temp,
                        reserva_servicio_mm=reserve, R_on_tipo=name, R_on_ohm=ron,
                        resistencia_cable_ida_vuelta_ohm=wire,
                        modelo_antes_limite=result, margen_limite_minimo_a=None if result is None else low - result['corriente_a'],
                        valido_antes_limite=valid, tension_grove_admisible='desconocida'))
    hc = copy.deepcopy(read(ROOT / 'data/c3-niebla-n3.json'))
    hc['entrada_aire_candidata']['longitud_mm'] = m12['entrada']['longitud_recta_mm']
    targets, sweep = [], []
    for ks in hc['sensibilidades_locales']:
        net = red_actual(n3['rutas'], hc, ks, m12['colas_mm'], m12['entrada']['interior_mm'])
        target = objetivo(net, n3['rutas'], hc)
        old = next(s['objetivo'] for s in reference['escenarios'] if s['perdidas'] == ks['id'])
        if (reference['colas_mm'] != m12['colas_mm'] or reference['longitud_entrada_mm'] != hc['entrada_aire_candidata']['longitud_mm']
                or not math.isclose(target['presion_fuente_pa'], old['presion_fuente_pa'], rel_tol=1e-10)
                or any(not math.isclose(q, oq, rel_tol=1e-10) for q, oq in zip(target['caudales_m3_s'], old['caudales_m3_s']))):
            raise ValueError('El recálculo no reproduce la referencia de aire M12')
        targets.append(dict(perdidas=ks['id'], **target))
        for pressure in a['presiones_exploratorias_pa']:
            s = describir(resolver(net['rc'], net['bc'], net['rs'], net['bs'], pressure), net, n3['rutas'], hc)
            sweep.append(dict(perdidas=ks['id'], **s))
    return dict(revision=c['revision'], mecanica='C3-M12', electronica='C3-E1',
        datos_fabricante=specs, supuestos=a,
        electrica=dict(ruta_alimentacion='GROVE_DRIVER', longitud_eje_mm=length,
            longitud_con_reserva_mm=length+a['reserva_servicio_mm'], cable_excitación_sin_modificar=True,
            limite_por_ecuaciones_a=dict(minimo=low, nominal=nominal, maximo=high),
            tabla_fabricante_a=ti['tabla_49_9k_menos40_a125c_a'], escenarios=scenarios,
            rango_grove_admisible_v=None, corriente_arranque_medida_a=None,
            resistencia_contactos_medida_ohm=None, rizado_medido_vpp=None,
            nota='2 W constantes y reserva de buffer son modelos. Caída de cobre ideal; contactos, PCB, temperatura del buck y transitorios sin acotar.'),
        aire=dict(geometria='C3-M12', unidades_calculo='SI', ramas=IDS, colas_mm=m12['colas_mm'],
            objetivos=targets, barrido=sweep, presion_disponible_medida_pa=None,
            velocidad_objetivo_supuesta_m_s=hc['velocidad_comparacion_m_s'],
            K_calibrados=False, aerosol_simulado=False, visibilidad_validada=False),
        cobertura_fallos=[
            dict(fallo='Pérdida buck o 3,3 V', deteccion='PG y captura E1', estado='Digital; ensayo pendiente'),
            dict(fallo='Falta de giro / pausa de control', deteccion='Tacómetro / tiempo E1', estado='Digital; ensayo pendiente'),
            dict(fallo='Protección Grove bloqueada', deteccion='Sin diagnóstico MCU: UMIST:4 NC', estado='No cubierto; medir OUT y /FAULT en banco'),
            dict(fallo='Agua o mecha insuficiente', deteccion='Sin sensor de nivel / humedad', estado='No cubierto'),
            dict(fallo='Tubo obstruido, fuga o condensado', deteccion='Giro no mide caudal ni aerosol', estado='No cubierto')],
        medidas_humedas=wet['medidas'], fabricacion_liberada=False, niebla='OFF',
        resultado_fisico='pendiente', habilitacion_automatica=False)


def trial_template():
    """Unexecuted worksheet, not a registry and never interpreted as readings."""
    return dict(revision='C3-Q1', estado='no_ejecutado', fecha=None, operador=None,
        instrumentos=None, evidencia=None, contexto='Banco seco previsto; no autoriza energizar ni atomizar',
        medidas=dict(tension_buck_v=None, tension_grove_v=None, rizado_grove_vpp=None,
            corriente_grove_estable_a=None, corriente_grove_arranque_a=None,
            presion_exterior_puntas_pa=None, velocidad_salida_m_s={i:None for i in IDS}),
        niebla='OFF', fabricacion_liberada=False)


def prepare(out, c, report):
    dump(out / 'parametros-resueltos.json', c)
    dump(out / 'analisis-control-niebla.json', report)
    dump(out / 'plantilla-ensayo-seco.json', trial_template())
    with (out / 'escenarios-electricos.csv').open('w', newline='') as f:
        fields = ['buck_v','temperatura_c','reserva_servicio_mm','R_on_tipo','resistencia_cable_ida_vuelta_ohm',
                  'tension_grove_v','corriente_a','margen_limite_minimo_a','valido_antes_limite']
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader()
        for row in report['electrica']['escenarios']:
            model = row['modelo_antes_limite'] or {}
            w.writerow({k: row.get(k, model.get('tension_v' if k=='tension_grove_v' else k)) for k in fields})
    content = (ROOT / 'cad/visor_control_niebla_q1.html').read_text()
    payload = json.dumps(report, ensure_ascii=False, allow_nan=False).replace('<', '\\u003c')
    (out / 'visor-control-niebla.html').write_text(content.replace('/*__REPORT__*/', payload))
    (out / 'LEEME.md').write_text((ROOT / 'docs/34-control-electronica-y-niebla-c3-q1.md').read_text())


def records():
    return {str(p.relative_to(ROOT)):sha(p) for p in (ROOT / 'outputs').rglob('*')
            if p.is_file() and 'registro' in p.name.lower() and p.suffix in ('.json','.csv')}


def package(out, c):
    names = INPUTS | {CONFIG, 'data/proyecto-activo.json', 'cad/proyecto.py',
        'cad/control_niebla_q1.py', 'cad/analizar_niebla_n3.py', 'cad/analizar_reparto_c3.py',
        'cad/visor_control_niebla_q1.html', 'docs/34-control-electronica-y-niebla-c3-q1.md',
        'tests/control_niebla_q1_test.py', 'tests/control_niebla_q1_visor_test.cjs'}
    names.update(str(p.relative_to(ROOT)) for p in out.iterdir() if p.is_file()
                 and p.suffix != '.zip' and p.name != 'manifest.json')
    entries = [dict(ruta=n, sha256=sha(ROOT/n)) for n in sorted(names)]
    dump(out/'manifest.json', dict(revision='C3-Q1', archivos=entries, fabricacion_liberada=False))
    destination = out/'control-niebla-q1.zip'
    with zipfile.ZipFile(destination,'w',zipfile.ZIP_DEFLATED) as z:
        for name in sorted(names | {str((out/'manifest.json').relative_to(ROOT))}):
            z.write(ROOT/name,name)
    with zipfile.ZipFile(destination) as z:
        if z.testzip() is not None or any(sha(ROOT/e['ruta']) != e['sha256'] for e in entries):
            raise RuntimeError('Paquete Q1 inconsistente')
    return destination


def reproduce(out):
    with tempfile.TemporaryDirectory(prefix='gtwind-q1-') as tmp:
        work = Path(tmp)
        with zipfile.ZipFile(out/'control-niebla-q1.zip') as z:
            manifest = json.loads(z.read(str((out/'manifest.json').relative_to(ROOT))))
            for e in manifest['archivos']:
                if sha_bytes(z.read(e['ruta'])) != e['sha256']:
                    raise RuntimeError('Huella ZIP Q1 incorrecta')
            z.extractall(work)
        import shutil
        shutil.rmtree(work / out.relative_to(ROOT))
        subprocess.run([sys.executable,'cad/control_niebla_q1.py'],cwd=work,check=True,capture_output=True)
        rebuilt = work / out.relative_to(ROOT)
        for name in ('analisis-control-niebla.json','escenarios-electricos.csv','plantilla-ensayo-seco.json','visor-control-niebla.html'):
            if (rebuilt/name).read_bytes() != (out/name).read_bytes():
                raise RuntimeError('Reconstrucción Q1 divergente: ' + name)
    dump(out/'verificacion-reproduccion.json', dict(revision='C3-Q1',resultado='superado',
        generados_eliminados_antes=True, artefactos_comparados=4))


def sha_bytes(data):
    import hashlib
    return hashlib.sha256(data).hexdigest()


def run(browser=False, rebuild=False):
    c, out = resolve()  # Reject bad inputs without touching previous deliveries.
    from_context = {s['ruta']:s['sha256'] for s in c['fuentes']}
    from_context.update({n:sha(ROOT/n) for n in (CONFIG,'data/proyecto-activo.json')})
    saved_records = records()
    if (out/'control-niebla-q1.zip').exists():
        # Archive the complete previous delivery with a fingerprint.
        old = out/'control-niebla-q1.zip'
        with zipfile.ZipFile(old) as z:
            if z.testzip() is not None:
                raise RuntimeError('Entrega anterior dañada; conservar antes de regenerar')
        history = ROOT/'outputs/historico'; history.mkdir(parents=True,exist_ok=True)
        target = history/(out.name+'-'+sha(old)+'.zip')
        if not target.exists():
            target.write_bytes(old.read_bytes())
        if sha(target) != sha(old):
            raise RuntimeError('Archivo histórico Q1 divergente')
        dump(target.with_suffix('.json'),dict(origen=str(old.relative_to(ROOT)),sha256=sha(target)))
    out.mkdir(parents=True,exist_ok=True)
    for name in ('control-niebla-q1.zip','manifest.json','verificacion-flujo.json',
                 'verificacion-reproduccion.json','verificacion-visor.json','vista-control-niebla.png'):
        (out/name).unlink(missing_ok=True)
    try:
        report = analyze(c)
        prepare(out,c,report)
        subprocess.run([sys.executable,'tests/control_niebla_q1_test.py'],cwd=ROOT,check=True)
        if browser:
            import os
            subprocess.run([os.environ.get('GTWIND_NODE','node'),'tests/control_niebla_q1_visor_test.cjs'],cwd=ROOT,check=True)
        def unchanged():
            if records()!=saved_records or any(sha(ROOT/n)!=digest for n,digest in from_context.items()):
                raise RuntimeError('Referencias o registros cambiados durante Q1')
        unchanged()
        result = dict(revision='C3-Q1', resultado='superado', escenarios_electricos=len(report['electrica']['escenarios']),
            escenarios_aire=len(report['aire']['barrido']), referencias_preservadas=True,
            registros_preservados=len(saved_records), navegador_verificado=browser,
            reconstruccion_desde_zip=False, resultado_fisico='pendiente', niebla='OFF', fabricacion_liberada=False)
        dump(out/'verificacion-flujo.json',result)
        destination=package(out,c)
        if rebuild:
            reproduce(out)
            result['reconstruccion_desde_zip']=True
            dump(out/'verificacion-flujo.json',result)
            destination=package(out,c)
        unchanged()
        print(json.dumps({**result,'paquete':str(destination.relative_to(ROOT))},ensure_ascii=False,indent=2))
    except Exception as error:
        for name in ('control-niebla-q1.zip','manifest.json','verificacion-visor.json','verificacion-reproduccion.json',
                     'analisis-control-niebla.json','vista-control-niebla.png'):
            (out/name).unlink(missing_ok=True)
        dump(out/'verificacion-flujo.json',dict(revision='C3-Q1',resultado='fallido',error=str(error),niebla='OFF',fabricacion_liberada=False))
        raise


if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Estudio conjunto E1/M12; no controla hardware')
    parser.add_argument('--navegador',action='store_true')
    parser.add_argument('--reproducir',action='store_true')
    args=parser.parse_args()
    try:
        run(args.navegador,args.reproducir)
    except (ValueError,RuntimeError,OSError,subprocess.CalledProcessError) as error:
        print('GTWIND Q1: '+str(error),file=sys.stderr);sys.exit(1)
