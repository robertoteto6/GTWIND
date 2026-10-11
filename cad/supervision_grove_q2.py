"""C3-Q2: executable logical contract, without GPIO, firmware or hardware I/O."""
import argparse
import copy
from dataclasses import dataclass, asdict
import hashlib
import itertools
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

from proyecto import read, dump, sha, check_sources, checked_path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = 'data/supervision-grove-q2.json'
OUTPUT = 'outputs/supervision-grove-q2-20261008'
ZIP = 'supervision-grove-q2.zip'
INPUTS = {'data/c3-electronica.json', 'data/control-niebla-q1.json',
          'data/humedo-p3.json', 'data/ficha-supervision-q2.json',
          'firmware/gtwind_c3_e1/control.h', 'firmware/gtwind_c3_e1/alimentacion.h',
          'firmware/gtwind_c3_e1/gtwind_c3_e1.ino'}
PARAMS = {'estabilidad_ms', 'en_bajo_rearme_ms', 'confirmacion_fault_alto_ms',
          'espera_rearme_max_ms', 'observacion_arranque_ms', 'ciclo_seco_max_ms'}
ACTIVE = {'ARRANQUE_SECO', 'LISTO_SECO'}


def resolve():
    c = read(ROOT / CONFIG)
    active = read(ROOT / 'data/proyecto-activo.json')
    if (c['revision'] != 'C3-Q2' or c['mecanica'] != active['mecanica']['revision']
            or c['electronica'] != active['electronica']['revision']
            or active['fabricacion_liberada'] is not False):
        raise ValueError('Q2 requiere M12/E1 sin fabricación liberada')
    if {s['ruta'] for s in c['fuentes']} != INPUTS or len(c['fuentes']) != len(INPUTS):
        raise ValueError('Fuentes Q2 incompletas o duplicadas')
    check_sources(c['fuentes'])
    out = checked_path(c['salida'])
    if out != (ROOT / OUTPUT).resolve():
        raise ValueError('Q2 requiere su carpeta propia')
    if out.exists() and (not (out / 'parametros-resueltos.json').is_file()
            or read(out / 'parametros-resueltos.json').get('revision') != 'C3-Q2'):
        raise ValueError('Carpeta Q2 ocupada por otra entrega')
    validate_params(c['supuestos_temporales_ms'])
    if c['gpio'] is not None or c['componentes_nuevos'] is not None:
        raise ValueError('Q2 no asigna GPIO ni componentes')
    e = read(ROOT / 'data/c3-electronica.json')
    if (e['revision'] != 'C3-E1' or e['niebla_habilitada'] is not False
            or e['placa']['fabricacion_liberada'] is not False
            or 'UMIST:4' not in e['terminales_nc']
            or e['protecciones']['proteccion_mist']['referencia'] != 'TPS2553DBVR-1'):
        raise ValueError('Contrato E1 incompatible')
    return c, out


def validate_params(p):
    if set(p) != PARAMS or any(type(v) is not int or v <= 0 for v in p.values()):
        raise ValueError('Tiempos Q2 deben ser enteros positivos en ms')
    if (p['espera_rearme_max_ms'] <= max(p['en_bajo_rearme_ms'], p['confirmacion_fault_alto_ms'] + 1)
            or p['ciclo_seco_max_ms'] <= p['observacion_arranque_ms']):
        raise ValueError('Ventanas temporales Q2 incompatibles')


@dataclass(frozen=True)
class Inputs:
    logica: bool | None = True
    buck: bool | None = True
    pg: bool | None = True
    fault_n: bool | None = True
    banco_seco: bool = True
    boton: bool = False  # Already debounced; a level, not a repeated event.
    fallo_capturado: bool = False  # Abstract latch for an event between samples.
    reset: bool = False


class Supervisor:
    """Sampled specification. Timing is logical; it does not simulate a TPS2553."""
    def __init__(self, params):
        validate_params(params)
        self.p = copy.deepcopy(params)
        self.state = 'SIN_ALIMENTACION'
        self.reason = None
        self.last_ms = None
        self.stable_since = None
        self.entered_ms = 0
        self.started_ms = None
        self.high_since = None
        self.button_released = False

    def transition(self, state, t):
        self.state = state
        self.entered_ms = t
        self.high_since = None
        if state not in ACTIVE:
            self.started_ms = None

    def fault(self, reason, t):
        self.reason = self.reason or reason
        self.transition('FALLO', t)

    def step(self, t, i):
        if type(t) is not int or t < 0 or (self.last_ms is not None and t <= self.last_ms):
            raise ValueError('Cronología Q2 requiere ms enteros estrictamente crecientes')
        for k, v in asdict(i).items():
            if k in ('logica', 'buck', 'pg', 'fault_n'):
                if v is not None and type(v) is not bool:
                    raise ValueError('Entrada ternaria inválida: ' + k)
            elif type(v) is not bool:
                raise ValueError('Entrada booleana inválida: ' + k)
        self.last_ms = t
        press = i.boton and self.button_released
        self.button_released = not i.boton
        power = all(v is True for v in (i.logica, i.buck, i.pg))
        was_running = self.state in ACTIVE or self.state == 'REARME'
        was_fault = self.state == 'FALLO'
        # Reset never starts a cycle, and consumes a button held at reset.
        if i.reset:
            self.transition('SIN_ALIMENTACION', t)
            self.stable_since = None
            self.button_released = False
            # Retain faults in this live model; retention through real MCU reset is not claimed.
        if not power:
            if i.fallo_capturado:
                self.reason = self.reason or 'EVENTO_CAPTURADO'
            if was_running:
                self.reason = self.reason or 'ALIMENTACION'
            self.stable_since = None
            self.button_released = False
            self.transition('SIN_ALIMENTACION', t)
        else:
            if self.stable_since is None:
                self.stable_since = t
            stable = t - self.stable_since >= self.p['estabilidad_ms']
            if i.fallo_capturado:
                self.fault('EVENTO_CAPTURADO', t)
            elif i.fault_n is None:
                self.fault('FAULT_DESCONOCIDO', t)
            elif was_running and not i.banco_seco:
                self.fault('BANCO_NO_CONFIRMADO', t)
            elif self.state == 'REARME':
                elapsed = t - self.entered_ms
                if i.fault_n is True:
                    if self.high_since is None:
                        self.high_since = t
                else:
                    self.high_since = None
                if elapsed >= self.p['espera_rearme_max_ms']:
                    self.reason = 'REARME_AGOTADO'
                    self.fault('REARME_AGOTADO', t)
                elif (stable and elapsed >= self.p['en_bajo_rearme_ms']
                      and self.high_since is not None
                      and t - self.high_since >= self.p['confirmacion_fault_alto_ms']):
                    self.reason = None
                    self.transition('ESPERA', t)
                    self.button_released = not i.boton
            elif self.reason or self.state == 'FALLO' or i.fault_n is False:
                if self.reason is None:
                    self.reason = 'FAULT_ACTIVO'
                self.transition('FALLO', t)
                # Ack is permitted with /FAULT low: EN low must first reset the latch.
                if was_fault and press and stable and i.banco_seco and not i.reset and not i.fallo_capturado:
                    self.transition('REARME', t)
            elif not stable:
                self.transition('ESTABILIZANDO', t)
                self.button_released = False
            elif self.state in {'SIN_ALIMENTACION', 'ESTABILIZANDO'}:
                self.transition('ESPERA', t)
                self.button_released = not i.boton
            elif self.state == 'ESPERA':
                if press and i.banco_seco and not i.reset:
                    self.transition('ARRANQUE_SECO', t)
                    self.started_ms = t
            elif self.state in ACTIVE:
                elapsed = t - self.started_ms
                if press or elapsed >= self.p['ciclo_seco_max_ms']:
                    self.transition('ESPERA', t)
                elif elapsed >= self.p['observacion_arranque_ms']:
                    # Observed logical inputs only; no assertion of voltage/current at the driver.
                    self.state = 'LISTO_SECO'
        enabled = (self.state in ACTIVE and power and i.fault_n is True
                   and not i.fallo_capturado and i.banco_seco and not i.reset)
        return dict(ms=t, entradas=asdict(i), estado=self.state, causa=self.reason,
                    en_modelado=enabled, senal_grove=False, atomizacion=False)


def scenarios(p):
    s = p['estabilidad_ms']
    o = p['observacion_arranque_ms']
    r = max(p['en_bajo_rearme_ms'] - 1, p['confirmacion_fault_alto_ms'])
    w = p['espera_rearme_max_ms']
    base = [(0, {}), (s, {}), (s+1, {'boton': True}), (s+2, {})]
    def row(name, explanation, events):
        model = Supervisor(p)
        trace = [model.step(t, Inputs(**values)) for t, values in events]
        return dict(id=name, descripcion=explanation, tipo='SIMULACION_LOGICA', traza=trace)
    cycle = base + ([(s+1+o, {})] if s+1+o > base[-1][0] else [])
    cycle.append((s+1+p['ciclo_seco_max_ms'], {}))
    result = [row('ciclo_seco', 'Alimentar una carga de banco abstracta y acabar por tiempo.', cycle),
              row('boton_mantenido', 'El nivel alto inicial no cuenta como una nueva pulsación.',
                  [(0, {'boton': True}), (s, {'boton': True}), (s+1, {'boton': True}),
                   (s+2, {}), (s+3, {'boton': True})]),
              row('sin_banco', 'Sin confirmar carga seca, EN permanece bajo.',
                  [(0, {'banco_seco': False}), (s, {'banco_seco': False}),
                   (s+1, {'banco_seco': False, 'boton': True})])]
    for name, values in [('fault_activo', {'fault_n': False}), ('pg_bajo', {'pg': False}),
                         ('solo_usb', {'buck': False}), ('solo_buck', {'logica': False}),
                         ('fault_desconocido', {'fault_n': None}),
                         ('evento_entre_muestras', {'fallo_capturado': True}),
                         ('banco_retirado', {'banco_seco': False}), ('reset', {'reset': True})]:
        result.append(row(name, 'Interrumpir el permiso y mantener el retorno sin arranque automático.',
                          base + [(s+3, values), (s+4, {}), (2*s+4, {})]))
    rearm = base + [(s+3, {'fault_n': False}), (s+4, {'fault_n': False, 'boton': True}),
                    (s+5, {}), (s+5+r, {}), (s+6+r, {'boton': True})]
    result.append(row('rearme_manual', 'Reconocer con EN bajo, confirmar /FAULT y pulsar otra vez.', rearm))
    result.append(row('rearme_boton_mantenido', 'Mantener reconocimiento no inicia otro ciclo.',
        base + [(s+3, {'fault_n': False}), (s+4, {'boton': True, 'fault_n': False}),
                (s+5, {'boton': True}), (s+5+r, {'boton': True}),
                (s+6+r, {'boton': True})]))
    result.append(row('rearme_fallo_persistente', 'El rearme agota su ventana, sin bucle de reintento.',
        base + [(s+3, {'fault_n': False}), (s+4, {'fault_n': False, 'boton': True}),
                (s+4+w, {'fault_n': False}), (s+5+w, {'fault_n': False})]))
    result.append(row('fallo_recurrente', 'Una causa que reaparece al reactivar vuelve a enclavar.',
        rearm + [(s+7+r, {'fault_n': False}), (s+8+r, {})]))
    return result


def analyze(c):
    matrix = []
    for logic, buck, pg, fault_n, request in itertools.product((False, True, None), repeat=5):
        # Required behavior of a future gate. This is not evidence of a circuit.
        matrix.append(dict(logica=logic, buck=buck, pg=pg, fault_n=fault_n, peticion=request,
                           en_requerido=all(v is True for v in (logic, buck, pg, fault_n, request))))
    return dict(revision='C3-Q2', mecanica='C3-M12', electronica='C3-E1',
        naturaleza='Contrato lógico candidato; sin implementación eléctrica',
        datos_fabricante=read(ROOT / 'data/ficha-supervision-q2.json'),
        niebla='OFF', fabricacion_liberada=False, gpio=None, componentes_nuevos=None,
        tiempos=dict(tipo='SUPUESTOS_PARA_PRUEBAS_LOGICAS', valores=c['supuestos_temporales_ms']),
        medidas=dict(retardo_corte_instalado_ms=None, pulso_en_bajo_validado_ms=None,
                     corriente_arranque_a=None, tension_grove_v=None, retroalimentacion_ma=None),
        escenarios=scenarios(c['supuestos_temporales_ms']), matriz_alimentacion=matrix,
        pendientes=[
            dict(id='H1', requisito='EN bajo en reset, GPIO flotante y alimentación parcial; permiso hardware independiente de ejecución.', estado='PENDIENTE_ESQUEMA_Y_BANCO'),
            dict(id='H2', requisito='/FAULT a dominio de 3,3 V con captura de eventos; límites y aislamiento sin retroalimentar MCU apagado.', estado='PENDIENTE_ESQUEMA_Y_BANCO'),
            dict(id='H3', requisito='Separar permiso de alimentación y señal Grove; impedir señal cuando driver no está alimentado.', estado='PENDIENTE_ESQUEMA_Y_BANCO'),
            dict(id='H4', requisito='Rearme manual con EN bajo; confirmar recuperación sin inferir eliminación de la causa.', estado='MODELO_COMPROBABLE_IMPLEMENTACION_PENDIENTE'),
            dict(id='H5', requisito='GPIO contrastados en Nano y N16R8; dos esquemas ERC y placa DRC; compilación de ambos perfiles con niebla OFF.', estado='PENDIENTE_INTEGRACION_ELECTRICA'),
            dict(id='H6', requisito='Caracterizar corto, sobretemperatura, tensión inversa, arranque y descarga con carga seca e instrumentos.', estado='PENDIENTE_BANCO'),
            dict(id='H7', requisito='Medidas de vaso, transductor, mecha, presión y condensado; sin sensores propios en este contrato.', estado='PENDIENTE_DATOS_FISICOS')])


def prepare(out, c, report):
    dump(out / 'parametros-resueltos.json', c)
    dump(out / 'analisis-supervision.json', report)
    template = (ROOT / 'cad/visor_supervision_q2.html').read_text()
    payload = json.dumps(report, ensure_ascii=False, allow_nan=False).replace('<', '\\u003c')
    (out / 'visor-supervision.html').write_text(template.replace('/*__REPORT__*/', payload))
    (out / 'LEEME.md').write_text((ROOT / 'docs/35-supervision-grove-c3-q2.md').read_text())


def records():
    return {str(p.relative_to(ROOT)): sha(p) for p in (ROOT / 'outputs').rglob('*')
            if p.is_file() and 'registro' in p.name.lower() and p.suffix in ('.json', '.csv')}


def package(out, c):
    names = INPUTS | {CONFIG, 'data/proyecto-activo.json', 'cad/proyecto.py',
        'cad/supervision_grove_q2.py', 'cad/visor_supervision_q2.html',
        'docs/35-supervision-grove-c3-q2.md', 'tests/supervision_grove_q2_test.py',
        'tests/supervision_grove_q2_visor_test.cjs'}
    names.update(str(p.relative_to(ROOT)) for p in out.iterdir()
                 if p.is_file() and p.suffix != '.zip' and p.name != 'manifest.json')
    entries = [dict(ruta=n, sha256=sha(ROOT / n)) for n in sorted(names)]
    dump(out / 'manifest.json', dict(revision='C3-Q2', archivos=entries, fabricacion_liberada=False))
    destination = out / ZIP
    with zipfile.ZipFile(destination, 'w', zipfile.ZIP_DEFLATED) as z:
        for name in sorted(names | {str((out / 'manifest.json').relative_to(ROOT))}):
            z.write(ROOT / name, name)
    with zipfile.ZipFile(destination) as z:
        if z.testzip() is not None or any(hashlib.sha256(z.read(e['ruta'])).hexdigest() != e['sha256'] for e in entries):
            raise RuntimeError('Paquete Q2 inconsistente')
    return destination


def reproduce(out):
    with tempfile.TemporaryDirectory(prefix='gtwind-q2-') as tmp:
        work = Path(tmp)
        with zipfile.ZipFile(out / ZIP) as z:
            manifest = json.loads(z.read(str((out / 'manifest.json').relative_to(ROOT))))
            for entry in manifest['archivos']:
                if hashlib.sha256(z.read(entry['ruta'])).hexdigest() != entry['sha256']:
                    raise RuntimeError('Huella ZIP Q2 incorrecta')
            z.extractall(work)
        shutil.rmtree(work / out.relative_to(ROOT))
        subprocess.run([sys.executable, 'cad/supervision_grove_q2.py'], cwd=work, check=True, capture_output=True)
        for name in ('parametros-resueltos.json', 'analisis-supervision.json', 'visor-supervision.html', 'LEEME.md'):
            if (work / out.relative_to(ROOT) / name).read_bytes() != (out / name).read_bytes():
                raise RuntimeError('Reconstrucción Q2 divergente: ' + name)
    dump(out / 'verificacion-reproduccion.json', dict(revision='C3-Q2', resultado='superado',
        generados_eliminados_antes=True, artefactos_comparados=4))


def run(browser=False, rebuild=False):
    c, out = resolve()
    sources = {s['ruta']: s['sha256'] for s in c['fuentes']}
    sources.update({n: sha(ROOT / n) for n in (CONFIG, 'data/proyecto-activo.json')})
    preserved = records()
    if (out / ZIP).exists():
        old = out / ZIP
        with zipfile.ZipFile(old) as z:
            if z.testzip() is not None:
                raise RuntimeError('Entrega Q2 anterior dañada')
        history = ROOT / 'outputs/historico'
        history.mkdir(parents=True, exist_ok=True)
        target = history / (out.name + '-' + sha(old) + '.zip')
        if not target.exists():
            shutil.copyfile(old, target)
        if sha(target) != sha(old):
            raise RuntimeError('Archivo histórico Q2 divergente')
        dump(target.with_suffix('.json'), dict(origen=str(old.relative_to(ROOT)), sha256=sha(target)))
    out.mkdir(parents=True, exist_ok=True)
    approvals = (ZIP, 'manifest.json', 'verificacion-flujo.json', 'verificacion-modelo.json',
                 'verificacion-reproduccion.json', 'verificacion-visor.json', 'vista-supervision.png')
    for name in approvals:
        (out / name).unlink(missing_ok=True)
    try:
        report = analyze(c)
        prepare(out, c, report)
        subprocess.run([sys.executable, 'tests/supervision_grove_q2_test.py'], cwd=ROOT, check=True)
        if browser:
            import os
            subprocess.run([os.environ.get('GTWIND_NODE', 'node'), 'tests/supervision_grove_q2_visor_test.cjs'], cwd=ROOT, check=True)
        def unchanged():
            if records() != preserved or any(sha(ROOT / n) != digest for n, digest in sources.items()):
                raise RuntimeError('Fuentes o registros cambiados durante Q2')
        unchanged()
        result = dict(revision='C3-Q2', resultado='superado', escenarios=len(report['escenarios']),
            combinaciones_alimentacion=len(report['matriz_alimentacion']), fuentes_preservadas=True,
            registros_preservados=len(preserved), navegador_verificado=browser,
            reconstruccion_desde_zip=False, implementacion_electrica='pendiente',
            resultado_fisico='pendiente', niebla='OFF', fabricacion_liberada=False)
        dump(out / 'verificacion-flujo.json', result)
        destination = package(out, c)
        if rebuild:
            reproduce(out)
            result['reconstruccion_desde_zip'] = True
            dump(out / 'verificacion-flujo.json', result)
            destination = package(out, c)
        unchanged()
        print(json.dumps({**result, 'paquete': str(destination.relative_to(ROOT))}, ensure_ascii=False, indent=2))
    except Exception as error:
        for name in approvals:
            (out / name).unlink(missing_ok=True)
        (out / 'analisis-supervision.json').unlink(missing_ok=True)
        dump(out / 'verificacion-flujo.json', dict(revision='C3-Q2', resultado='fallido',
            error=str(error), niebla='OFF', fabricacion_liberada=False))
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Q2: contrato lógico, sin control de hardware')
    parser.add_argument('--navegador', action='store_true')
    parser.add_argument('--reproducir', action='store_true')
    args = parser.parse_args()
    try:
        run(args.navegador, args.reproducir)
    except (ValueError, RuntimeError, OSError, subprocess.CalledProcessError) as error:
        print('GTWIND Q2: ' + str(error), file=sys.stderr)
        sys.exit(1)
