"""Resolve one candidate's dimensions and pinned reference inputs. Standard library only."""
import copy
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def dump(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n')


def checked_path(relative):
    path = (ROOT / relative).resolve()
    if not path.is_relative_to(ROOT):
        raise ValueError('Ruta fuera del proyecto: ' + str(relative))
    return path


def check_sources(entries):
    for entry in entries:
        path = checked_path(entry['ruta'])
        if not path.is_file() or sha(path) != entry['sha256']:
            raise ValueError('Fuente cambiada o ausente: ' + entry['ruta'])


def positive(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
        raise ValueError(name + ': debe ser un número finito positivo')
    return value


def resolve(config_path=None):
    active = read(ROOT / 'data/proyecto-activo.json')
    check_sources(active['fuentes'])
    candidate_path = Path(config_path) if config_path else ROOT / active['piloto']['configuracion']
    config = read(candidate_path)
    m12 = read(ROOT / active['mecanica']['configuracion'])
    check_sources(m12['fuentes'])
    catalog = read(ROOT / active['mecanica']['catalogo'])
    if m12['revision'] != active['mecanica']['revision'] or catalog['revision'] != m12['revision']:
        raise ValueError('Revisiones mecánicas incompatibles')
    if config['referencia'] != m12['revision'] or config['unidades'] != 'mm':
        raise ValueError('Referencia o unidades del piloto incompatibles')
    result = copy.deepcopy(config)
    params = result['parametros']
    allowed = {'colas_mm', 'tolerancia_exportacion_mm', 'tolerancia_angular_rad'}
    if set(params) != allowed:
        raise ValueError('P1 sólo admite diámetros y tolerancias de exportación como parámetros libres')
    blueprint = read(ROOT / active['piloto']['geometria_referencia'])
    params.update({key: value for key, value in blueprint.items() if key != 'procedencia'})
    params['colas_mm'] = copy.deepcopy(m12['colas_mm'] if params['colas_mm'] is None else params['colas_mm'])
    params['longitud_cola_mm'] = m12['longitud_cola_mm']
    if len(params['colas_mm']) != 5:
        raise ValueError('Se requieren cinco diámetros, orden T1–T5')
    for value in params['colas_mm']:
        positive(value, 'Diámetro de cola')
        if value > 3.2:
            raise ValueError('El piloto admite interiores hasta 3,2 mm; revisar pared y conexiones para ampliar')
    for name, value in params.items():
        if name != 'colas_mm':
            positive(value, name)
    if params['tolerancia_exportacion_mm'] > .01 or params['tolerancia_angular_rad'] > .05:
        raise ValueError('Exportación demasiado gruesa para comparar P1: máximo 0,01 mm / 0,05 rad')
    inlet = copy.deepcopy(m12['entrada'])
    positive(inlet['interior_mm'], 'Interior de entrada')
    positive(inlet['longitud_recta_mm'], 'Longitud de entrada')
    nozzles = sorted(catalog['boquillas_desmontables'], key=lambda n: n['ramal'])
    if [n['ramal'] for n in nozzles] != [f'T{i}' for i in range(1, 6)]:
        raise ValueError('Identificadores de boquilla incompatibles')
    for n, d in zip(nozzles, m12['colas_mm']):
        if n['paso_cuerpo_mm'] != d or n['longitud_cola_total_mm'] != params['longitud_cola_mm']:
            raise ValueError('Catálogo y configuración M12 divergentes')
        part = next(p for p in catalog['piezas'] if p['archivo'] == n['id'] + '.stl')
        check_sources([{'ruta': active['mecanica']['salida'] + '/3d/' + part['archivo'], 'sha256': part['sha256']}])
    output = checked_path(result['salida'])
    if not output.is_relative_to(ROOT / 'outputs') or output == ROOT / 'outputs':
        raise ValueError('Salida del piloto debe estar dentro de outputs')
    if output == ROOT / active['mecanica']['salida'] or output.exists() and not (output / 'parametros-resueltos.json').exists():
        raise ValueError('La salida no es una carpeta del piloto')
    if output.exists() and read(output / 'parametros-resueltos.json').get('revision') != result['revision']:
        raise ValueError('Salida ocupada por otro candidato')
    result.update(entrada=inlet, boquillas=nozzles, fuentes=active['fuentes'],
                  fuente_configuracion={'ruta': str(candidate_path), 'sha256': sha(candidate_path)},
                  colas_referencia_mm=m12['colas_mm'], revision_mecanica=m12['revision'],
                  fabricacion_liberada=False, ensayos_fisicos=0)
    return active, result


def status():
    active, config = resolve()
    result = dict(mecanica=active['mecanica']['revision'], electronica=active['electronica']['revision'],
                piloto=config['revision'], fuentes_verificadas=True,
                diametros_piloto_mm=config['parametros']['colas_mm'],
                simulador_exploratorio=active['simulador_exploratorio'],
                fabricacion_liberada=False)
    if 'piloto_campana' in active:
        _, hood = resolve_campana()
        result['piloto_campana'] = dict(revision=hood['revision'], sustituye_montaje=False,
                                       fuentes_verificadas=True)
    if 'estudio_humedo' in active:
        _, wet = resolve_humedo()
        result['estudio_humedo'] = dict(revision=wet['revision'], sustituye_montaje=False,
            fuentes_verificadas=True, datos_fisicos='pendientes', niebla='OFF')
    if 'electronica_grove_candidata' in active:
        candidate = read(ROOT / active['electronica_grove_candidata']['configuracion'])
        check_sources(candidate['fuentes'])
        if (candidate['mecanica'] != active['mecanica']['revision'] or
                candidate['electronica_referencia'] != active['electronica']['revision'] or
                candidate['niebla_habilitada'] is not False or candidate['habilitar_banco_seco'] is not False):
            raise ValueError('Q3 debe conservar M12/E1 con niebla y banco OFF')
        result['electronica_grove_candidata'] = dict(revision=candidate['revision'],
            sustituye_referencia=False, fuentes_verificadas=True, niebla='OFF', banco_seco_habilitado=False)
    if 'corte_independiente_candidato' in active:
        # Resolve the pinned contract without depending on its generated approvals.
        candidate = read(ROOT / active['corte_independiente_candidato']['configuracion'])
        check_sources(candidate['fuentes'])
        if (candidate['revision'] != 'C3-Q4' or candidate['mecanica'] != active['mecanica']['revision']
                or candidate['electronica_referencia'] != active['electronica']['revision']
                or candidate['sustituye_referencia'] is not False
                or candidate['niebla_habilitada'] is not False or candidate['habilitar_banco_seco'] is not False):
            raise ValueError('Q4 debe conservar M12/E1 con niebla y banco OFF')
        result['corte_independiente_candidato'] = dict(revision='C3-Q4', fuentes_verificadas=True,
            sustituye_referencia=False, implementacion_electrica='pendiente', niebla='OFF', banco_seco_habilitado=False)
    if 'simulador_m12' in active:
        candidate = read(ROOT / active['simulador_m12']['configuracion'])
        check_sources(candidate['fuentes'])
        if (candidate['revision'] != 'A9-C3' or candidate['mecanica'] != active['mecanica']['revision']
                or candidate['electronica_referencia'] != active['electronica']['revision']
                or candidate['sustituye_montaje'] is not False
                or candidate['niebla_habilitada'] is not False or candidate['fabricacion_liberada'] is not False):
            raise ValueError('A9 debe conservar M12/E1 con niebla OFF y fabricación no liberada')
        result['simulador_m12'] = dict(revision='A9-C3', geometria='C3-M12',
            fuentes_verificadas=True, cinco_boquillas_simultaneas=True,
            alcance='Caja registrada y coche supuesto; caudales N4 impuestos',
            validacion_fisica=False, niebla='OFF')
    if 'conjunto_parametrico_candidato' in active:
        candidate = read(ROOT / active['conjunto_parametrico_candidato']['configuracion'])
        check_sources(candidate['fuentes'])
        if (candidate['revision'] != 'C3-P4' or candidate['referencia'] != active['mecanica']['revision']
                or candidate['electronica'] != active['electronica']['revision']
                or candidate['sustituye_montaje'] is not False or candidate['fabricacion_liberada'] is not False
                or candidate['niebla_habilitada'] is not False):
            raise ValueError('P4 debe conservar M12/E1 y permisos OFF')
        result['conjunto_parametrico_candidato'] = dict(revision='C3-P4', fuentes_verificadas=True,
            piezas_parametricas=6, piezas_referencia_m12=91, sustituye_montaje=False, niebla='OFF')
    if 'distribuidor_parametrico_candidato' in active:
        candidate = read(ROOT / active['distribuidor_parametrico_candidato']['configuracion'])
        check_sources(candidate['fuentes'])
        if (candidate['revision'] != 'C3-P5' or candidate['referencia'] != active['mecanica']['revision']
                or candidate['electronica'] != active['electronica']['revision']
                or candidate['sustituye_montaje'] is not False or candidate['fabricacion_liberada'] is not False
                or candidate['niebla_habilitada'] is not False):
            raise ValueError('P5 debe conservar M12/E1 y permisos OFF')
        result['distribuidor_parametrico_candidato'] = dict(revision='C3-P5', fuentes_verificadas=True,
            piezas_parametricas=16, piezas_referencia_m12=81, sustituye_montaje=False, niebla='OFF')
    if 'soportes_parametricos_candidato' in active:
        candidate = read(ROOT / active['soportes_parametricos_candidato']['configuracion'])
        check_sources(candidate['fuentes'])
        if (candidate['revision'] != 'C3-P6' or candidate['referencia'] != active['mecanica']['revision']
                or candidate['electronica'] != active['electronica']['revision']
                or candidate['sustituye_montaje'] is not False or candidate['fabricacion_liberada'] is not False
                or candidate['niebla_habilitada'] is not False):
            raise ValueError('P6 debe conservar M12/E1 y permisos OFF')
        result['soportes_parametricos_candidato'] = dict(revision='C3-P6', fuentes_verificadas=True,
            piezas_parametricas=28, piezas_referencia_m12=69, sustituye_montaje=False, niebla='OFF')
    if 'estudio_mejora_trazas' in active:
        candidate = read(ROOT / active['estudio_mejora_trazas']['configuracion'])
        check_sources(candidate['fuentes'])
        if (candidate['revision'] != 'A10-C3' or candidate['mecanica_referencia'] != active['mecanica']['revision']
                or candidate['electronica_referencia'] != active['electronica']['revision']
                or candidate['sustituye_montaje'] is not False or candidate['fabricacion_liberada'] is not False
                or candidate['niebla_habilitada'] is not False):
            raise ValueError('A10 debe conservar M12/E1 con fabricación no liberada y niebla OFF')
        result['estudio_mejora_trazas'] = dict(revision=candidate['revision'],
            geometria_referencia='C3-M12', fuentes_verificadas=True,
            posiciones_alternativas='propuestas; CAD pendiente', diseno_seleccionado=None,
            prioridad='aire y trazas alrededor del coche', parametrizacion_adicional_aplazada=True,
            sustituye_montaje=False, validacion_fisica=False, niebla='OFF')
    return result


def resolve_campana(config_path=None):
    active, _ = resolve()
    candidate_path = Path(config_path) if config_path else ROOT / active['piloto_campana']['configuracion']
    config = read(candidate_path)
    if config['revision'] != 'C3-P2' or config['referencia'] != active['mecanica']['revision'] or config['unidades'] != 'mm':
        raise ValueError('Referencia, revisión o unidades de P2 incompatibles')
    check_sources(config['fuentes'])
    if config['geometria_referencia'] != active['piloto_campana']['geometria_referencia'] or not any(
            e['ruta'] == config['geometria_referencia'] for e in config['fuentes']):
        raise ValueError('Geometría de campana sin referencia fijada')
    params = config['parametros']
    if set(params) != {'tolerancia_exportacion_mm', 'tolerancia_angular_rad'}:
        raise ValueError('P2 conserva las cotas de M12; sólo admite precisión de exportación')
    for name, value in params.items():
        positive(value, name)
    if params['tolerancia_exportacion_mm'] > .01 or params['tolerancia_angular_rad'] > .05:
        raise ValueError('Exportación demasiado gruesa para comparar P2')
    catalog = read(ROOT / active['mecanica']['catalogo'])
    for part in catalog['piezas']:
        check_sources([dict(ruta=active['mecanica']['salida'] + '/3d/' + part['archivo'], sha256=part['sha256'])])
    output = checked_path(config['salida'])
    reserved = {ROOT / active['mecanica']['salida'], ROOT / read(ROOT / active['piloto']['configuracion'])['salida']}
    if (not output.is_relative_to(ROOT / 'outputs') or output == ROOT / 'outputs' or output in reserved
            or output.exists() and not (output / 'parametros-resueltos.json').exists()):
        raise ValueError('Salida de campana debe ser una carpeta propia del candidato P2')
    if output.exists() and read(output / 'parametros-resueltos.json').get('revision') != config['revision']:
        raise ValueError('Salida ocupada por otro candidato')
    result = copy.deepcopy(config)
    result.update(geometria=read(ROOT / config['geometria_referencia']),
                  entrada=read(ROOT / active['mecanica']['configuracion'])['entrada'],
                  fijaciones=[f for f in catalog['fijaciones'] if f['grupo'] == 'campana_a_deposito'],
                  fuente_configuracion=dict(ruta=str(candidate_path), sha256=sha(candidate_path)),
                  fabricacion_liberada=False, ensayos_fisicos=0, sustituye_montaje=False)
    if len(result['fijaciones']) != 4:
        raise ValueError('Se requieren las cuatro fijaciones M12 de la campana')
    return active, result


def resolve_humedo(config_path=None):
    """P3 resolves nominal inputs; missing physical measurements stay unknown."""
    active, hood = resolve_campana()
    candidate_path = Path(config_path) if config_path else ROOT / active['estudio_humedo']['configuracion']
    config = read(candidate_path)
    if config['revision'] != 'C3-P3' or config['referencia'] != active['mecanica']['revision'] or config['unidades'] != 'mm':
        raise ValueError('Referencia, revisión o unidades de P3 incompatibles')
    required = {'data/atomizador-seeed-p3.json', 'data/campana-m12-referencia.json',
        active['piloto_campana']['configuracion'], 'data/c3-integracion.json',
        'data/c3-electromontaje.json', 'cad/recorridos_c3.py', 'cad/visor_vitrina.html',
        active['mecanica']['salida'] + '/3d/vitrina-ensamblada.glb',
        active['mecanica']['salida'] + '/inspeccion-condensado.json'}
    if {e['ruta'] for e in config['fuentes']} != required:
        raise ValueError('Fuentes P3 incompletas o incompatibles')
    check_sources(config['fuentes'])
    params = config['parametros']
    if set(params) != {'plano_estudio_z_mm'}:
        raise ValueError('P3 sólo admite la cota del plano de estudio')
    def finite(value, name):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(name + ': debe ser un número finito')
    finite(params['plano_estudio_z_mm'], 'Plano de estudio')
    measures = config['medidas']
    vectors = {'vaso_pico_envolvente_mm', 'transductor_posicion_mm'}
    coordinates = {'vaso_fondo_interior_z_mm', 'vaso_borde_z_mm',
                   'nivel_agua_minimo_z_mm', 'nivel_agua_maximo_z_mm'}
    dimensions = {'vaso_diametro_interior_mm', 'transductor_diametro_mm', 'transductor_espesor_mm',
                  'mecha_diametro_mm', 'mecha_longitud_mm', 'cable_original_longitud_mm', 'cable_radio_minimo_mm'}
    if set(measures) != vectors | coordinates | dimensions | {'comba_maxima_tubo_mm', 'condensado_acumulado_ml'}:
        raise ValueError('Campos de medidas P3 incompatibles')
    for name, value in measures.items():
        if value is None:
            continue
        if name in vectors:
            if not isinstance(value, list) or len(value) != 3:
                raise ValueError(name + ': se requieren tres componentes')
            for v in value:
                finite(v, name)
                if name == 'vaso_pico_envolvente_mm':
                    positive(v, name)
        else:
            finite(value, name)
            if name in dimensions:
                positive(value, name)
            elif name not in coordinates and value < 0:
                raise ValueError(name + ': no puede ser negativo')
    for lower, upper in [('nivel_agua_minimo_z_mm', 'nivel_agua_maximo_z_mm'),
                         ('vaso_fondo_interior_z_mm', 'vaso_borde_z_mm')]:
        if measures[lower] is not None and measures[upper] is not None and measures[lower] > measures[upper]:
            raise ValueError('Cotas medidas P3 invertidas')
    output = checked_path(config['salida'])
    reserved = {ROOT / active['mecanica']['salida'],
                ROOT / read(ROOT / active['piloto']['configuracion'])['salida'], ROOT / hood['salida']}
    # Reject ancestors/descendants too: a candidate must have its own delivery tree.
    if (not output.is_relative_to(ROOT / 'outputs') or output == ROOT / 'outputs'
            or any(output.is_relative_to(p) or p.is_relative_to(output) for p in reserved)
            or output.is_relative_to(ROOT / 'outputs/historico')
            or output.exists() and not (output / 'parametros-resueltos.json').is_file()):
        raise ValueError('Salida P3 debe ser una carpeta propia del estudio')
    if output.exists() and read(output / 'parametros-resueltos.json').get('revision') != config['revision']:
        raise ValueError('Salida ocupada por otro candidato')
    result = copy.deepcopy(config)
    result.update(geometria=hood['geometria'], entrada=hood['entrada'],
        fuente_configuracion=dict(ruta=str(candidate_path), sha256=sha(candidate_path)),
        sustituye_montaje=False, fabricacion_liberada=False, ensayos_fisicos=0, niebla='OFF')
    return active, result
