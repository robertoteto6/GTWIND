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
    result.update(entrada=inlet, boquillas=nozzles, fuentes=active['fuentes'],
                  fuente_configuracion={'ruta': str(candidate_path), 'sha256': sha(candidate_path)},
                  colas_referencia_mm=m12['colas_mm'], revision_mecanica=m12['revision'],
                  fabricacion_liberada=False, ensayos_fisicos=0)
    return active, result


def status():
    active, config = resolve()
    return dict(mecanica=active['mecanica']['revision'], electronica=active['electronica']['revision'],
                piloto=config['revision'], fuentes_verificadas=True,
                diametros_piloto_mm=config['parametros']['colas_mm'],
                simulador_exploratorio=active['simulador_exploratorio'],
                fabricacion_liberada=False)
