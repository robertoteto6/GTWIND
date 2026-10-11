"""Q4: executable REQUIREMENTS for external cutoff; no circuit or hardware control.

Inputs are timestamped logical changes, not voltages. Watchdog_ready means that
its supply/startup conditions have already been established externally. Sparse
steps still record a watchdog pulse occurring between observations.
"""
import argparse
import csv
from dataclasses import asdict, dataclass
import hashlib
import itertools
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
CONFIG = 'data/corte-independiente-q4.json'
OUTPUT = 'outputs/corte-independiente-q4-20261008'
ZIP = 'corte-independiente-c3-q4.zip'
GENERATED = ('parametros-resueltos.json', 'analisis-corte.json', 'matriz-permiso.csv',
             'plantilla-banco-seco.json', 'visor-corte.html', 'LEEME.md')
APPROVALS = (ZIP, 'manifest.json', 'verificacion-modelo.json', 'verificacion-flujo.json',
             'verificacion-visor.json', 'verificacion-reproduccion.json', 'verificacion-fallos.json')


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read(p):
    return json.loads(Path(p).read_text())


def dump(p, obj):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + '\n')


def gate(armed, *levels):
    return armed is True and all(v is True for v in levels)


def resolve():
    c = read(ROOT / CONFIG)
    if (c['revision'] != 'C3-Q4' or c['salida'] != OUTPUT or c['mecanica'] != 'C3-M12'
            or c['electronica_referencia'] != 'C3-E1' or c['sustituye_referencia'] is not False
            or c['niebla_habilitada'] is not False or c['habilitar_banco_seco'] is not False):
        raise ValueError('Q4 debe conservar M12/E1, salida propia y permisos OFF')
    for source in c['fuentes']:
        path = (ROOT / source['ruta']).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file() or sha(path) != source['sha256']:
            raise ValueError('Fuente cambiada o ausente: ' + source['ruta'])
    f = read(ROOT / 'data/fichas-corte-q4.json')
    if c['watchdog'] != f['watchdog']:
        raise ValueError('Tiempos del vigilante divergentes de la ficha fijada')
    p = c['supuestos_ms']
    if set(p) != {'estabilidad', 'peticion_baja_rearme', 'fallo_alto_rearme', 'periodo_latido_max'}:
        raise ValueError('Parámetros Q4 no reconocidos')
    for name, value in p.items():
        if type(value) is not int or value <= 0:
            raise ValueError('Supuesto debe ser entero positivo: ' + name)
    if p['periodo_latido_max'] >= c['watchdog']['timeout_ms']['min']:
        raise ValueError('Latido debe llegar antes del timeout mínimo')
    if any(v is not None for v in c['medidas_instaladas'].values()):
        raise ValueError('El contrato Q4 no incorpora lecturas; usar expediente de ensayo separado')
    return c


@dataclass(frozen=True)
class Inputs:
    logica_valida: object = True
    buck_valido: object = True
    pg_hardware: object = True
    reset_n: object = True
    vigilante_listo: object = True
    fault_n: object = True
    peticion: object = False
    wdi: object = False
    rearme_fisico: object = False


class Watchdog:
    """Simplified active domain; tINIT/analog ramps excluded explicitly."""
    def __init__(self, timeout, reset):
        self.timeout, self.reset = timeout, reset
        self.deadline = None
        self.high = None
        self.previous_wdi = None

    def step(self, t, ready, wdi):
        trip, falling = False, False
        if ready is not True:
            self.deadline, self.high, self.previous_wdi = None, None, None
            return self.high, trip, falling
        if self.deadline is None:
            self.high, self.deadline = True, t + self.timeout
            self.previous_wdi = wdi
            return self.high, trip, falling
        # Expiry wins if a falling edge arrives at the timeout itself.
        while t >= self.deadline:
            if self.high:
                trip = True
                self.high = False
                self.deadline += self.reset
            else:
                self.high = True
                self.deadline += self.timeout
        if self.high and self.previous_wdi is True and wdi is False:
            falling = True
            self.deadline = t + self.timeout
        self.previous_wdi = wdi
        return self.high, trip, falling


class Cutoff:
    """External latch + qualifier specification; SET never overrides CLEAR.

    The pulse counter, temporal qualifier, debouncer and rail supervisor are
    requirements awaiting an electrical implementation, not features of a 1G74.
    """
    def __init__(self, config, timeout=None, reset=None):
        self.p = config['supuestos_ms']
        self.wd = Watchdog(timeout or config['watchdog']['timeout_ms']['typ'],
                           reset or config['watchdog']['pulso_fallo_ms']['typ'])
        self.armed = False
        self.cause = 'ARRANQUE_SIN_PERMISO'
        self.time = None
        self.stable_since = self.low_since = self.fault_high_since = None
        self.released = False
        self.falls = 0
        self.last_fall = None

    def step(self, t, i=Inputs()):
        if type(t) is not int or t < 0 or (self.time is not None and t < self.time):
            raise ValueError('Reloj de eventos Q4 debe ser entero monótono en ms')
        for value in asdict(i).values():
            if value is not None and type(value) is not bool:
                raise ValueError('Niveles Q4 sólo admiten true/false/null')
        self.time = t
        ready = i.logica_valida is True and i.vigilante_listo is True
        wdo, trip, falling = self.wd.step(t, ready, i.wdi)
        rails = gate(True, i.logica_valida, i.buck_valido, i.vigilante_listo)
        valid = gate(True, rails, i.pg_hardware, i.reset_n, i.fault_n, wdo)
        request_known = type(i.peticion) is bool
        clear = not valid or trip or not request_known
        if trip or not ready:
            self.falls, self.last_fall = 0, None
        if falling:
            self.falls += 1
            self.last_fall = t
        if i.peticion is False:
            if self.low_since is None:
                self.low_since = t
        else:
            self.low_since = None
        if i.fault_n is True:
            if self.fault_high_since is None:
                self.fault_high_since = t
        else:
            self.fault_high_since = None
        manual = i.rearme_fisico is True and self.released
        if i.rearme_fisico is not False:
            self.released = False
        if clear:
            self.armed, self.released, self.stable_since = False, False, None
            self.cause = ('WATCHDOG' if trip or wdo is False else 'FAULT' if i.fault_n is not True
                          else 'PETICION_DESCONOCIDA' if not request_known else 'ALIMENTACION_O_RESET')
        else:
            if self.stable_since is None:
                self.stable_since = t
            if i.rearme_fisico is False:
                self.released = True
            qualifies = (self.low_since is not None and t - self.low_since >= self.p['peticion_baja_rearme']
                         and self.fault_high_since is not None
                         and t - self.fault_high_since >= self.p['fallo_alto_rearme']
                         and t - self.stable_since >= self.p['estabilidad']
                         and self.falls >= 2 and self.last_fall is not None
                         and t - self.last_fall <= self.p['periodo_latido_max'])
            if manual and qualifies:
                self.armed, self.cause = True, None
        en = gate(self.armed, rails, i.pg_hardware, i.reset_n, i.fault_n, wdo, i.peticion)
        return dict(t_ms=t, entradas=asdict(i), wdo_n=wdo, evento_watchdog=trip,
                    flanco_wdi_aceptado=falling, flancos_desde_watchdog=self.falls,
                    enclavado=not self.armed, rearme_aceptado=bool(manual and not clear and qualifies),
                    en_modelado=en, causa=self.cause, senal_grove=False, atomizacion=False,
                    puerta_q3_estatica=gate(True, i.logica_valida, i.pg_hardware, i.peticion))


def trace(config, events, timeout=None, reset=None):
    model, levels, rows = Cutoff(config, timeout, reset), asdict(Inputs()), []
    for t, changes in events:
        levels.update(changes)
        rows.append(model.step(t, Inputs(**levels)))
    return rows


def base_events(c):
    h = c['supuestos_ms']['periodo_latido_max']
    stable = c['supuestos_ms']['estabilidad']
    events = [(0, {})]
    last = max(2, (stable + h - 1) // h + 1) * h
    for t in range(h, last + 1, h):
        events += [(t - 1, {'wdi': True}), (t, {'wdi': False})]
    arm = last + 1
    events += [(arm, {'rearme_fisico': True}), (arm + 1, {'rearme_fisico': False}),
               (arm + 2, {'peticion': True})]
    return events


def scenarios(c):
    base = base_events(c)
    start = base[-1][0]
    last = max(t for t, changes in base if changes.get('wdi') is False)
    wd = c['watchdog']['timeout_ms']['typ']
    rst = c['watchdog']['pulso_fallo_ms']['typ']
    deadline = last + wd
    cases = []
    def add(name, label, events, timeout=None, reset=None):
        cases.append(dict(id=name, descripcion=label, traza=trace(c, events, timeout, reset)))
    for level in (True, False, None):
        name = {True: 'alto', False: 'bajo', None: 'desconocido'}[level]
        add('wdi_' + str(level).lower(), 'Controlador detenido: petición alta y vigilancia en estado ' + name,
            base + [(start + 1, {'wdi': level}), (deadline - 1, {}), (deadline, {}),
                    (deadline + rst, {}), (deadline + rst + 1, {'rearme_fisico': True})])
    for key in ('fault_n', 'pg_hardware', 'reset_n', 'logica_valida', 'buck_valido', 'vigilante_listo'):
        label = {'fault_n': 'fallo Grove', 'pg_hardware': 'pérdida de alimentación supervisada',
                 'reset_n': 'reinicio', 'logica_valida': 'pérdida de alimentación lógica',
                 'buck_valido': 'pérdida de alimentación de carga', 'vigilante_listo': 'vigilante no disponible'}[key]
        add(key + '_bajo', 'Corte por ' + label + '; recuperación sin nuevo permiso',
            base + [(start + 1, {key: False}), (start + 2, {key: True}), (deadline, {})])
    add('peticion_desconocida', 'Una petición flotante invalida el permiso; null se conserva',
        base + [(start + 1, {'peticion': None}), (start + 2, {'peticion': True})])
    add('pulso_entre_observaciones', 'El pulso watchdog ya terminó al observar; la memoria sigue cortada',
        base + [(deadline + rst + 1, {})])
    add('fallo_y_rearme', 'El fallo simultáneo domina la pulsación de rearme',
        base + [(start + 1, {'peticion': False, 'fault_n': False, 'rearme_fisico': True}),
                (start + 2, {'fault_n': True}), (deadline, {})])
    recovery = base + [(start + 1, {'fault_n': False, 'peticion': False}),
                       (start + 2, {'fault_n': True, 'rearme_fisico': True})]
    h = c['supuestos_ms']['periodo_latido_max']
    for t in range(last + h, start + 2 + c['supuestos_ms']['estabilidad'] + 2*h, h):
        recovery += [(t - 1, {'wdi': True}), (t, {'wdi': False})]
    end = recovery[-1][0]
    add('rearme_mantenido', 'Mantener el botón durante la recuperación no rearma', recovery + [(end + 1, {})])
    recovery += [(end + 1, {'rearme_fisico': False}), (end + 2, {'rearme_fisico': True}),
                 (end + 3, {'rearme_fisico': False}), (end + 4, {'peticion': True}),
                 (end + 5, {'fault_n': False}), (end + 6, {'fault_n': True})]
    add('rearme_y_reincidencia', 'Rearme con petición baja; un fallo recurrente vuelve a cortar', recovery)
    for limit in ('min', 'max'):
        timeout = c['watchdog']['timeout_ms'][limit]
        add('limite_' + limit, 'Detección al límite de ficha ' + str(timeout) + ' ms',
            base + [(last + timeout - 1, {}), (last + timeout, {})], timeout)
    add('fallo_latido_autonomo', 'Límite de cobertura: WDI sigue pulsando aunque el trabajo se detuvo',
        base + [(last + h - 1, {'wdi': True}), (last + h, {'wdi': False}),
                (last + 2*h - 1, {'wdi': True}), (last + 2*h, {'wdi': False})])
    return cases


def analyze(c):
    wd, h = c['watchdog']['timeout_ms'], c['supuestos_ms']['periodo_latido_max']
    return dict(revision='C3-Q4', naturaleza='Contrato de bloques externos; implementación eléctrica pendiente',
        mecanica='C3-M12', electronica='C3-E1', niebla='OFF', fabricacion_liberada=False,
        ensayos_fisicos=0, circuito_implementado=False, medidas=c['medidas_instaladas'],
        tiempos=dict(datos_fabricante=c['watchdog'], supuestos=c['supuestos_ms'],
            margen_latido_al_timeout_min_ms=wd['min'] - h,
            deteccion_sin_flanco_max_ms=wd['max'], corte_EN_instalado_max_ms=None,
            desaparicion_tension_carga_max_ms=None, criterio_tiempo_total_permitido_ms=None),
        ecuacion='EN = permiso_memorizado AND rails_validos AND PG_HW AND RESET_n AND FAULT_n AND WDO_n AND petición',
        escenarios=scenarios(c), combinaciones_puerta=2 * 3**6,
        pendientes=[
            'Implementar supervisor de rails y reset; WDO no se considera válido durante rampas.',
            'Implementar cualificador externo: dos flancos recientes, tiempos de recuperación y antirrebote.',
            'Resolver CLK sin glitches, CLEAR prioritario y tiempos setup/hold/recovery del latch.',
            'Seleccionar GPIO WDI y arnés/terminal de rearme; Q3 no se modifica.',
            'Generar circuito, ERC/DRC y firmware que emita WDI sólo tras completar trabajo supervisado.',
            'Medir corte EN, descarga y tolerancia real con carga seca; fijar límite aceptable total.',
            'Cerrar módulo húmedo, medidas comerciales, caudal y condensado antes de estudiar niebla.'],
        limites=[
            'El modelo exige bloques externos todavía no diseñados; no acredita un corte físico.',
            'PWM, temporizador o ISR que siga emitiendo WDI puede ocultar bloqueo del trabajo.',
            'No cubre transistor de potencia en cortocircuito, fallo del vigilante ni energía almacenada.',
            'Un pulso lógico capturado no demuestra ancho mínimo capturable instalado.',
            'Tiempo de detección del vigilante no equivale a tiempo de desaparición de tensión.'])


def prepare(c, out, report):
    dump(out / 'parametros-resueltos.json', c)
    dump(out / 'analisis-corte.json', report)
    with (out / 'matriz-permiso.csv').open('w', newline='') as f:
        fields = ['permiso_memorizado', 'rails_validos', 'pg_hardware', 'reset_n', 'fault_n', 'wdo_n', 'peticion', 'EN']
        writer = csv.writer(f)
        writer.writerow(fields)
        label = lambda v: '?' if v is None else '1' if v else '0'
        for armed, levels in itertools.product((False, True), itertools.product((False, True, None), repeat=6)):
            writer.writerow([label(v) for v in (armed, *levels, gate(armed, *levels))])
    cases = [('B1', 'WDI fijo alto/bajo y abierto con petición alta'),
             ('B2', 'Latido periódico procedente del trabajo supervisado'),
             ('B3', '/FAULT y rearme simultáneos; fallo que reaparece'),
             ('B4', 'Pérdida y recuperación de rails, PG y reset; botón mantenido'),
             ('B5', 'Pulso watchdog termina sin que el MCU lo lea; comprobar enclavamiento'),
             ('B6', 'Petición alta bloquea rearme; recuperar latido no vuelve a alimentar'),
             ('B7', 'Medir EN y tensión de carga durante corte y descarga')]
    dump(out / 'plantilla-banco-seco.json', dict(revision='C3-Q4', estado='SIN_EJECUTAR',
        niebla='OFF', autorizacion_ejecucion=False, circuito_disponible=False,
        instrumentos={'modelo': None, 'calibracion': None, 'incertidumbre_ms': None},
        requisito='Carga seca e instrumentos; no usar atomizador como carga',
        criterio_total_permitido_ms=None,
        ensayos=[dict(id=id_, objetivo=goal, estado='PENDIENTE', captura=None,
                     tiempos_ms={'ultimo_flanco_a_WDO': None, 'WDO_a_EN_bajo': None,
                                 'EN_bajo_a_descarga': None}, resultado=None) for id_, goal in cases]))
    payload = json.dumps(report, ensure_ascii=False, allow_nan=False).replace('<', '\\u003c')
    (out / 'visor-corte.html').write_text((ROOT / 'cad/visor_corte_q4.html').read_text().replace('/*__REPORT__*/', payload))
    (out / 'LEEME.md').write_text((ROOT / 'docs/37-corte-independiente-c3-q4.md').read_text())


def protected():
    names = {str(p.relative_to(ROOT)) for p in (ROOT / 'outputs').rglob('*')
             if p.is_file() and 'registro' in p.name.lower() and p.suffix in ('.csv', '.json')}
    for folder in ('electronica/c3-e1', 'electronica/c3-q3', 'firmware/gtwind_c3_e1', 'firmware/gtwind_c3_q3'):
        names.update(str(p.relative_to(ROOT)) for p in (ROOT / folder).rglob('*') if p.is_file())
    return {n: sha(ROOT / n) for n in names}


def package(c, out):
    names = {CONFIG, 'cad/corte_independiente_q4.py', 'cad/visor_corte_q4.html',
             'docs/37-corte-independiente-c3-q4.md', 'tests/corte_q4_test.py',
             'tests/corte_q4_visor_test.cjs', 'tests/corte_q4_fallos_test.py'}
    names.update(s['ruta'] for s in c['fuentes'])
    names.update(str(p.relative_to(ROOT)) for p in out.iterdir()
                 if p.is_file() and p.name != 'manifest.json' and p.suffix != '.zip')
    manifest = dict(revision='C3-Q4', archivos=[dict(ruta=n, sha256=sha(ROOT / n)) for n in sorted(names)],
                    fabricacion_liberada=False, niebla='OFF')
    dump(out / 'manifest.json', manifest)
    with zipfile.ZipFile(out / ZIP, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in sorted(names | {str((out / 'manifest.json').relative_to(ROOT))}):
            z.write(ROOT / n, n)
    with zipfile.ZipFile(out / ZIP) as z:
        if z.testzip() is not None or any(hashlib.sha256(z.read(e['ruta'])).hexdigest() != e['sha256'] for e in manifest['archivos']):
            raise RuntimeError('Paquete Q4 inconsistente')


def reproduce(out):
    with tempfile.TemporaryDirectory(prefix='gtwind-q4-reconstruccion-') as tmp:
        work = Path(tmp)
        with zipfile.ZipFile(out / ZIP) as z:
            z.extractall(work)
        relative = out.relative_to(ROOT)
        shutil.rmtree(work / relative)
        subprocess.run([sys.executable, 'cad/corte_independiente_q4.py'], cwd=work, check=True, capture_output=True)
        for name in GENERATED:
            if (work / relative / name).read_bytes() != (out / name).read_bytes():
                raise RuntimeError('Reconstrucción Q4 divergente: ' + name)
    dump(out / 'verificacion-reproduccion.json', dict(revision='C3-Q4', resultado='superado',
        generados_borrados=True, artefactos_comparados=len(GENERATED)))


def run(browser=False, rebuild=False):
    # Fixed output lets a broken JSON/source invalidate its own stale approvals.
    out = ROOT / OUTPUT
    if out.exists() and any(out.iterdir()) and not (out / 'identidad-q4.json').exists():
        raise ValueError('Salida ocupada sin identidad Q4; no modificar')
    out.mkdir(parents=True, exist_ok=True)
    if (out / 'identidad-q4.json').exists() and read(out / 'identidad-q4.json') != {'revision': 'C3-Q4'}:
        raise ValueError('Identidad de salida Q4 incompatible')
    dump(out / 'identidad-q4.json', {'revision': 'C3-Q4'})
    if (out / ZIP).exists():
        previous = out / ZIP
        with zipfile.ZipFile(previous) as z:
            if z.testzip() is not None:
                raise RuntimeError('Entrega anterior Q4 dañada; conservar')
        history = ROOT / 'outputs/historico'
        history.mkdir(parents=True, exist_ok=True)
        dest = history / ('q4-' + sha(previous) + '.zip')
        if not dest.exists():
            shutil.copyfile(previous, dest)
        if sha(dest) != sha(previous):
            raise RuntimeError('Historia Q4 divergente')
        dump(dest.with_suffix('.json'), dict(origen=str(previous.relative_to(ROOT)), sha256=sha(dest)))
    for name in APPROVALS:
        (out / name).unlink(missing_ok=True)
    before = protected()
    try:
        c = resolve()
        sources = {s['ruta']: s['sha256'] for s in c['fuentes']}
        sources[CONFIG] = sha(ROOT / CONFIG)
        prepare(c, out, analyze(c))
        subprocess.run([sys.executable, 'tests/corte_q4_test.py'], cwd=ROOT, check=True)
        if browser:
            import os
            subprocess.run([os.environ.get('GTWIND_NODE', 'node'), 'tests/corte_q4_visor_test.cjs'], cwd=ROOT, check=True)
        def unchanged():
            if protected() != before or any(sha(ROOT / n) != s for n, s in sources.items()):
                raise RuntimeError('Fuentes o registros modificados durante Q4')
        unchanged()
        result = dict(revision='C3-Q4', resultado='superado', fuentes_preservadas=True,
            registros_preservados=sum('registro' in n for n in before),
            escenarios=len(scenarios(c)), navegador_verificado=browser, reconstruccion_desde_zip=False,
            implementacion_electrica='PENDIENTE', resultado_fisico='PENDIENTE',
            niebla='OFF', banco_seco_habilitado=False, fabricacion_liberada=False)
        dump(out / 'verificacion-flujo.json', result)
        package(c, out)
        subprocess.run([sys.executable, 'tests/corte_q4_fallos_test.py'], cwd=ROOT, check=True)
        if rebuild:
            reproduce(out)
            result['reconstruccion_desde_zip'] = True
        unchanged()
        dump(out / 'verificacion-flujo.json', result)
        package(c, out)
        print(json.dumps({**result, 'paquete': str((out / ZIP).relative_to(ROOT))}, ensure_ascii=False, indent=2))
    except Exception as error:
        for name in APPROVALS + GENERATED:
            (out / name).unlink(missing_ok=True)
        dump(out / 'verificacion-flujo.json', dict(revision='C3-Q4', resultado='fallido',
             error=str(error), fabricacion_liberada=False, niebla='OFF'))
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Contrato externo candidato; sin circuito ni control de hardware')
    parser.add_argument('--navegador', action='store_true')
    parser.add_argument('--reproducir', action='store_true')
    args = parser.parse_args()
    try:
        run(args.navegador, args.reproducir)
    except (ValueError, RuntimeError, OSError, subprocess.CalledProcessError) as error:
        print('GTWIND Q4: ' + str(error), file=sys.stderr)
        sys.exit(1)
