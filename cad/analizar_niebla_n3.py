"""N3: source-checked M11 dry-air network, candidate balancing and inlet budget.

Local K values are synthetic sensitivities, not low-Re correlations or bounds.
No aerosol, fan operating point or proposed mechanical geometry is simulated.
"""
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path

from analizar_reparto_c3 import resistencia

ROOT = Path(__file__).resolve().parents[1]
IDS = [f'T{i}' for i in range(1, 6)]


def area(d):
    return math.pi * (d / 1000) ** 2 / 4


def coeficiente(k, d, rho):
    if not all(math.isfinite(v) for v in (k, d, rho)) or k < 0 or d <= 0 or rho <= 0:
        raise ValueError('K no negativo; diámetro y densidad positivos')
    return k * rho / (2 * area(d) ** 2)


def perdida(q, r, b):
    return r * q + b * q * abs(q)


def flujo(dp, r, b):
    if not all(math.isfinite(v) for v in (dp, r, b)) or r <= 0 or b < 0:
        raise ValueError('Red inválida')
    # Stable quadratic inverse; no cancellation at small pressures.
    return 2 * dp / (r + math.sqrt(r * r + 4 * b * abs(dp)))


def resolver(rc, bc, rs, bs, dp, puntas=None):
    ps = [0.] * len(rs) if puntas is None else puntas
    if len(rs) != len(bs) or len(rs) != len(ps) or not rs:
        raise ValueError('Una resistencia, K y presión por ramal')
    # Also validates all edge parameters and finite boundary pressures.
    flujo(dp, rc, bc)
    for r, b, p in zip(rs, bs, ps):
        flujo(p, r, b)
    lo, hi = min([dp, *ps]), max([dp, *ps])
    for _ in range(110):
        pc = (lo + hi) / 2
        residual = flujo(dp - pc, rc, bc) - sum(flujo(pc - p, r, b) for p, r, b in zip(ps, rs, bs))
        if residual > 0:
            lo = pc
        else:
            hi = pc
    pc = (lo + hi) / 2
    qs = [flujo(pc - p, r, b) for p, r, b in zip(ps, rs, bs)]
    qc = flujo(dp - pc, rc, bc)
    return {'presion_fuente_pa': dp, 'presion_distribuidor_pa': pc,
            'caudales_m3_s': qs, 'caudal_comun_m3_s': qc,
            'residuo_m3_s': qc - sum(qs), 'presiones_puntas_pa': ps}


def cargar(c):
    loaded = {}
    for source in c['fuentes']:
        path = ROOT / source['ruta']
        if hashlib.sha256(path.read_bytes()).hexdigest() != source['sha256']:
            raise ValueError('Entrada modificada: ' + source['ruta'])
        loaded[source['ruta']] = json.loads(path.read_text())
    m11 = loaded['data/c3-electromontaje.json']
    m10 = loaded['data/c3-integracion.json']
    cat11 = loaded['outputs/c3-electromontaje-20261006/catalogo.json']
    cat10 = loaded['outputs/c3-integracion-20261006/catalogo.json']
    v11 = loaded['outputs/c3-electromontaje-20261006/verificacion-montaje.json']
    v10 = loaded['outputs/c3-integracion-20261006/verificacion-montaje.json']
    if any(d['revision'] != 'C3-M11' for d in (m11, cat11, v11)):
        raise ValueError('Se requiere M11')
    if any(d['revision'] != 'C3-M10' for d in (m10, cat10, v10)):
        raise ValueError('Se requiere antecedente M10')
    if not v11['pruebas_digitales_superadas'] or not v10['pruebas_superadas']:
        raise ValueError('Geometría sin comprobaciones')
    if set(v11['tubos_m10_conservados']) != set(IDS + ['COMUN']):
        raise ValueError('Tubos no conservados')
    if any(t['interferencias_m11'] for t in v11['comprobacion_tubos']):
        raise ValueError('Interferencia de tubo en M11')
    if cat11['boquillas_desmontables'] != cat10['boquillas_desmontables']:
        raise ValueError('Boquillas cambiadas')
    old_hashes = {p['archivo']: p['sha256'] for p in cat10['piezas']}
    for n in cat11['boquillas_desmontables']:
        filename = n['id'] + '.stl'
        row = next(p for p in cat11['piezas'] if p['archivo'] == filename)
        path = ROOT / m11['salida'] / '3d' / filename
        if old_hashes[filename] != row['sha256'] or hashlib.sha256(path.read_bytes()).hexdigest() != row['sha256']:
            raise ValueError('STL de boquilla incompatible')
    routes = {r['id']: r for r in v10['rutas']}
    rows = []
    for route in m10['rutas']:
        if route['tipo'] != 'tubo':
            continue
        r = routes[route['id']]
        e = next(e for e in r['escenarios'] if e['radio_mm'] == route['radio_objetivo_mm'])
        if not e['galga_libre']:
            raise ValueError('Recorrido sin espacio comprobado')
        n = next((n for n in cat11['boquillas_desmontables'] if n['ramal'] == route['id']), None)
        rows.append({'id': route['id'], 'longitud_mm': e['longitud_mm'],
                     'interior_mm': route['interior_mm'], 'curvas': len(e['arcos']),
                     'boquilla': n, 'puntos_ruta_mm': route['puntos_mm']})
    if {r['id'] for r in rows} != set(IDS + ['COMUN']):
        raise ValueError('Se requieren seis rutas')
    return rows, loaded['outputs/c3-integracion-20261006/comparacion-reparto.json']


def red_actual(rows, c, ks, colas=None, entrada_mm=4):
    mu, rho = c['aire']['viscosidad_pa_s'], c['aire']['densidad_kg_m3']
    cart = resistencia(8, 3.2, mu) + resistencia(13, 4, mu)
    common = next(r for r in rows if r['id'] == 'COMUN')
    rc_salida = resistencia(common['longitud_mm'], 4, mu) + cart
    rc_entrada = resistencia(c['entrada_aire_candidata']['longitud_mm'], entrada_mm, mu)
    bc_salida = coeficiente(ks['k_comun'], 4, rho)
    bc_entrada = coeficiente(ks['k_entrada'], entrada_mm, rho)
    rs, bs = [], []
    for row, d in zip([r for r in rows if r['id'] in IDS], colas or [3.2] * 5):
        n = row['boquilla']
        rs.append(resistencia(row['longitud_mm'], 4, mu) + cart + resistencia(8, 4.4, mu)
                  + resistencia(n['longitud_espiga_mm'] + n['longitud_cuerpo_mm'], d, mu)
                  + resistencia(n['longitud_mm'], n['interior_codo_mm'], mu))
        bs.append(coeficiente(ks['k_punta'], 2, rho)
                  + coeficiente(row['curvas'] * ks['k_por_curva_tubo'], 4, rho))
    return {'rc': rc_salida + rc_entrada, 'bc': bc_salida + bc_entrada, 'rs': rs, 'bs': bs,
            'r_entrada': rc_entrada, 'b_entrada': bc_entrada,
            'r_comun': rc_salida, 'b_comun': bc_salida}


def describir(s, network, rows, c):
    qc = s['caudal_comun_m3_s']
    qs = s['caudales_m3_s']
    mu, rho = c['aire']['viscosidad_pa_s'], c['aire']['densidad_kg_m3']
    rr = []
    for r, q in zip([r for r in rows if r['id'] in IDS], qs):
        v = q / area(2)
        rr.append({'id': r['id'], 'caudal_l_min': q * 60000, 'velocidad_m_s': v,
                   'reynolds_salida': rho * abs(v) * .002 / mu, 'flujo_inverso': q < 0})
    return {**s, 'ramales': rr, 'caudal_total_l_min': qc * 60000,
            'ratio_max_min': max(qs) / min(qs) if min(qs) > 0 else None,
            'perdida_entrada_pa': perdida(qc, network['r_entrada'], network['b_entrada']),
            'perdida_comun_pa': perdida(qc, network['r_comun'], network['b_comun'])}


def objetivo(network, rows, c, speed=None):
    q = (speed if speed is not None else c['velocidad_comparacion_m_s']) * area(2)
    pc = max(perdida(q, r, b) for r, b in zip(network['rs'], network['bs']))
    qc = sum(flujo(pc, r, b) for r, b in zip(network['rs'], network['bs']))
    dp = pc + perdida(qc, network['rc'], network['bc'])
    return describir(resolver(network['rc'], network['bc'], network['rs'], network['bs'], dp), network, rows, c)


def equilibrar(rows, c, ks):
    net = red_actual(rows, c, ks)
    q = c['velocidad_comparacion_m_s'] * area(2)
    target = max(perdida(q, r, b) for r, b in zip(net['rs'], net['bs']))
    mu = c['aire']['viscosidad_pa_s']
    result = []
    for row, r, b in zip([r for r in rows if r['id'] in IDS], net['rs'], net['bs']):
        n = row['boquilla']
        length = n['longitud_espiga_mm'] + n['longitud_cuerpo_mm']
        current = resistencia(length, 3.2, mu)
        desired = current + max(0, target / q - r - b * q)
        result.append(3.2 * (current / desired) ** .25)
    return result


def analizar(c):
    rows, legacy = cargar(c)
    ks0, ks2, ks8 = c['sensibilidades_locales']
    d_exact = equilibrar(rows, c, ks2)
    step = c['redondeo_cola_mm']
    d_round = [round(d / step) * step for d in d_exact]
    variants = [{'id': 'actual', 'nombre': 'Montaje actual', 'colas_mm': [3.2] * 5},
                {'id': 'equilibrado', 'nombre': 'Colas equilibradas · cálculo', 'colas_mm': d_exact},
                {'id': 'redondeado', 'nombre': 'Colas redondeadas · candidato', 'colas_mm': d_round}]
    scenarios = []
    for var, ks, din in itertools.product(variants, c['sensibilidades_locales'], c['entrada_aire_candidata']['interiores_mm']):
        net = red_actual(rows, c, ks, var['colas_mm'], din)
        scenarios.append({'variante': var['id'], 'perdidas': ks['id'], 'entrada_mm': din,
                          'objetivo': objetivo(net, rows, c),
                          'barrido': [describir(resolver(net['rc'], net['bc'], net['rs'], net['bs'], p), net, rows, c)
                                      for p in c['presiones_exploratorias_pa']]})
    reference = next(s for s in scenarios if (s['variante'], s['perdidas'], s['entrada_mm']) == ('redondeado', 'K2', 4))
    dp = reference['objetivo']['presion_fuente_pa']
    # Volume / steady air flow is a characteristic replacement time, not aerosol arrival.
    times = []
    common_row = next(r for r in rows if r['id'] == 'COMUN')
    common_volume = area(4) * common_row['longitud_mm'] / 1000
    common_time = common_volume / reference['objetivo']['caudal_comun_m3_s']
    for row, q in zip([r for r in rows if r['id'] in IDS], reference['objetivo']['caudales_m3_s']):
        tube_volume = area(4) * row['longitud_mm'] / 1000
        times.append({'id': row['id'], 'volumen_tubo_ml': tube_volume * 1e6,
                      'volumen_sobre_caudal_ramal_s': tube_volume / q,
                      'comun_mas_tubo_s': common_time + tube_volume / q})
    deviations = []
    # Independent errors; uniform errors hide imbalance. This is not a tolerance certification.
    for errors in itertools.product(c['perturbaciones_interior_cola_mm'], repeat=5):
        colas = [d + error for d, error in zip(d_round, errors)]
        net = red_actual(rows, c, ks2, colas)
        solved = describir(resolver(net['rc'], net['bc'], net['rs'], net['bs'], dp), net, rows, c)
        deviations.append({'errores_mm': errors, 'ratio': solved['ratio_max_min'],
                           'velocidad_minima_m_s': min(r['velocidad_m_s'] for r in solved['ramales'])})
    net = red_actual(rows, c, ks2, d_round)
    perturbations = [describir(resolver(net['rc'], net['bc'], net['rs'], net['bs'], p,
                                      c['presiones_puntas_sinteticas_pa']), net, rows, c)
                     for p in [.5, 1, dp]]
    # Recover the old network exactly with no hypothetical inlet or local losses.
    no_inlet = red_actual(rows, c, ks0)
    no_inlet['rc'] -= no_inlet['r_entrada']; no_inlet['r_entrada'] = 0
    reproduced = objetivo(no_inlet, rows, c)
    if not math.isclose(reproduced['presion_fuente_pa'], legacy['presion_tubos_y_conexiones_pa'], rel_tol=1e-10):
        raise ValueError('Comparación M10 no reproducida')
    result = {'revision': c['revision'], 'geometria': c['geometria'], 'fecha': c['fecha'],
              'fuentes': c['fuentes'], 'fuentes_externas': c['fuentes_externas'],
              'aire': c['aire'], 'rutas': rows, 'variantes': variants,
              'escenarios': scenarios, 'referencia': reference,
              'reproduccion_m10_sin_entrada': reproduced,
              'tiempos_caracteristicos_aire': {'comun_s': common_time, 'ramales': times,
                                              'predice_llegada_niebla': False,
                                              'excluye': ['Entrada, depósito, colector, cartuchos, boquillas',
                                                          'Mezcla, deposición, arranque y concentración']},
              'sensibilidad_colas': {'casos': len(deviations), 'error_independiente_mm': [-.1, .1],
                                    'peor_reparto': max(deviations, key=lambda s: s['ratio']),
                                    'menor_velocidad': min(deviations, key=lambda s: s['velocidad_minima_m_s'])},
              'sensibilidad_presion_puntas': perturbations,
              'modelo': 'Red de aire seco: Δp = R·Q + B·Q·|Q|; K supuestos, nodo ideal',
              'k_calibrados': False, 'alternativas_cad_integradas': False,
              'entrada_cad_integrada': False, 'aerosol_simulado': False,
              'presion_disponible_medida_pa': None, 'ensayos_fisicos': 0, 'fabricacion_liberada': False,
              'excluye': ['Perfil en desarrollo y K dependiente de Reynolds', 'Pérdidas de nuevos estrechamientos',
                          'Cámara húmeda y distribución dentro del colector', 'Fugas y agua acumulada',
                          'Gotas, condensación, visibilidad, llegada y despejado', 'Punto del ventilador instalado']}
    return result


def generar(c=None):
    config_path = ROOT / 'data/c3-niebla-n3.json'
    c = c or json.loads(config_path.read_text())
    r = analizar(c)
    r['fuentes'] = [*r['fuentes'], {'ruta': str(config_path.relative_to(ROOT)),
                                   'sha256': hashlib.sha256(config_path.read_bytes()).hexdigest()}]
    out = ROOT / c['salida']; out.mkdir(parents=True, exist_ok=True)
    (out / 'analisis-niebla.json').write_text(json.dumps(r, ensure_ascii=False, indent=2, allow_nan=False) + '\n')
    with (out / 'comparacion.csv').open('w', newline='') as f:
        w = csv.writer(f); w.writerow(['variante', 'K_sintetico', 'entrada_mm', 'presion_necesaria_pa',
                                      'ratio_max_min', 'aire_total_l_min', 'perdida_entrada_pa'])
        for s in r['escenarios']:
            t = s['objetivo']; w.writerow([s['variante'], s['perdidas'], s['entrada_mm'],
                                            t['presion_fuente_pa'], t['ratio_max_min'],
                                            t['caudal_total_l_min'], t['perdida_entrada_pa']])
    plan = out / 'registro-ensayos.json'
    if not plan.exists():
        trials = []
        for phase in ['aire_seco', 'niebla_camara_vacia', 'niebla_con_miniatura']:
            for repeat in range(1, 4):
                trials.append({'id': f'N3-{phase}-{repeat}', 'fase': phase,
                               'salidas_abiertas': IDS, 'medidas': dict.fromkeys([
                                   'fecha', 'montaje', 'miniatura_y_posicion', 'metodo_instrumento', 'video',
                                   'ajuste_extractor', 'presion_exterior_pa', 'presion_campana_pa',
                                   'presion_distribuidor_pa', 'u_media_camara_m_s', 'duracion_ciclo_s',
                                   'tiempo_util_s', 'tiempo_despejado_s', 'observaciones']),
                               'ramales': {i: dict.fromkeys(['caudal_l_min', 'presion_punta_pa',
                                                            'tiempo_llegada_s', 'visibilidad', 'goteo']) for i in IDS}})
        plan.write_text(json.dumps({'revision': c['revision'], 'geometria': c['geometria'],
                                   'fuentes_plan': r['fuentes'], 'ensayos': trials,
                                   'nota': 'Plan nominal M11; registrar cualquier cambio real. Vacío significa desconocido.'},
                                  ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'revision': c['revision'], 'escenarios': len(r['escenarios']),
                      'colas_candidatas_mm': r['variantes'][2]['colas_mm'],
                      'ratio_referencia': r['referencia']['objetivo']['ratio_max_min'],
                      'presion_referencia_pa': r['referencia']['objetivo']['presion_fuente_pa']}))
    return r


if __name__ == '__main__':
    generar()
