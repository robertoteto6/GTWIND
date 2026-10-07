"""Dry-air resistance network from M9 verified route lengths; no aerosol solver."""
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def resistencia(longitud_mm, interior_mm, mu):
    if not all(math.isfinite(x) for x in (longitud_mm, interior_mm, mu)):
        raise ValueError('Parámetros no finitos')
    if longitud_mm < 0 or interior_mm <= 0 or mu <= 0:
        raise ValueError('Longitud no negativa, diámetro y viscosidad positivos')
    return 128 * mu * (longitud_mm / 1000) / (math.pi * (interior_mm / 1000) ** 4)


def red(rc, resistencias, presion_fuente, presiones_salidas=None):
    """Pressures share one datum; signed flows preserve possible backflow."""
    ps = presiones_salidas if presiones_salidas is not None else [0.0] * len(resistencias)
    values = [rc, presion_fuente, *resistencias, *ps]
    if not all(math.isfinite(x) for x in values):
        raise ValueError('Parámetros no finitos')
    if rc <= 0 or not resistencias or min(resistencias) <= 0 or len(ps) != len(resistencias):
        raise ValueError('Red requiere resistencias positivas y una presión por salida')
    pc = (presion_fuente / rc + sum(p / r for p, r in zip(ps, resistencias))) / (
        1 / rc + sum(1 / r for r in resistencias))
    qs = [(pc - p) / r for p, r in zip(ps, resistencias)]
    return {'presion_distribuidor_pa': pc, 'caudales_m3_s': qs,
            'caudal_comun_m3_s': (presion_fuente - pc) / rc,
            'residuo_continuidad_m3_s': (presion_fuente - pc) / rc - sum(qs)}


def cargar_rutas(config):
    paths = [config['configuracion_mecanica'], config['informe_recorridos'], config['referencia_salidas']]
    c, v, a = [json.loads((ROOT / p).read_text()) for p in paths]
    if any(x['revision'] != config['geometria'] for x in (c, v, a)):
        raise ValueError('Revisiones mecánicas incompatibles')
    # Reject a stale aerodynamic reference, even when its revision label matches.
    for source in a['fuentes']:
        if hashlib.sha256((ROOT / source['ruta']).read_bytes()).hexdigest() != source['sha256']:
            raise ValueError('Referencia M9 desactualizada: ' + source['ruta'])
    if not v['pruebas_superadas']:
        raise ValueError('Informe M9 sin comprobaciones superadas')
    lookup = {r['id']: r for r in v['rutas']}
    tips = {r['id']: r for r in a['salidas']}
    rows = []
    for r in c['rutas']:
        if r['tipo'] != 'tubo':
            continue
        route = lookup[r['id']]
        if route['radio_objetivo_mm'] != r['radio_objetivo_mm']:
            raise ValueError('Radio de referencia desactualizado')
        matches = [s for s in route['escenarios'] if s['radio_mm'] == r['radio_objetivo_mm']]
        if len(matches) != 1 or not matches[0].get('galga_libre'):
            raise ValueError('Recorrido de referencia no comprobado')
        s = matches[0]
        if r['id'] != 'COMUN':
            tip = tips[r['id']]
            if tip['cad_mm'] != r['puntos_mm'][-1] or tip['interior_mm'] != r['interior_mm']:
                raise ValueError('Punta M9 incompatible')
        rows.append({'id': r['id'], 'nombre': r['nombre'], 'longitud_mm': s['longitud_mm'],
                     'interior_mm': r['interior_mm'], 'exterior_mm': r['diametro_mm'],
                     'radio_mm': r['radio_objetivo_mm']})
    if {r['id'] for r in rows} != {'COMUN', 'T1', 'T2', 'T3', 'T4', 'T5'}:
        raise ValueError('Se requieren cinco ramales y un común')
    return rows, [{'ruta': p, 'sha256': hashlib.sha256((ROOT / p).read_bytes()).hexdigest()} for p in paths]


def describir_flujo(solution, branches, mu, rho):
    rows = []
    for b, q in zip(branches, solution['caudales_m3_s']):
        d = b['interior_mm'] / 1000
        speed = q / (math.pi * d ** 2 / 4)
        rows.append({'id': b['id'], 'caudal_l_min': q * 60000, 'velocidad_salida_m_s': speed,
                     'reynolds_salida': rho * abs(speed) * d / mu,
                     'flujo_inverso': q < 0})
    return {**solution, 'ramales': rows, 'caudal_total_l_min': solution['caudal_comun_m3_s'] * 60000}


def analizar(config):
    branches_all, sources = cargar_rutas(config)
    common = next(b for b in branches_all if b['id'] == 'COMUN')
    branches = [b for b in branches_all if b['id'] != 'COMUN']
    mu = config['aire_supuesto']['viscosidad_pa_s']
    rho = config['aire_supuesto']['densidad_kg_m3']
    rc = resistencia(common['longitud_mm'], common['interior_mm'], mu)
    base = [resistencia(b['longitud_mm'], b['interior_mm'], mu) for b in branches]
    variants = [{'id': 'M9', 'nombre': 'M9: interior 2 mm completo', 'resistencias': base,
                 'geometria_comprobada': True, 'interior_transporte_mm': 2},
                {'id': 'equilibrado', 'nombre': 'Igualar resistencias a T5',
                 'resistencias': [max(base)] * 5, 'geometria_comprobada': False,
                 'interior_transporte_mm': 2}]
    tip = config['alternativas_sin_cad']['longitud_punta_mm']
    for d in config['alternativas_sin_cad']['interiores_transporte_mm']:
        if tip <= 0 or tip >= min(b['longitud_mm'] for b in branches) or d <= 2:
            raise ValueError('Alternativa de transporte/punta incompatible')
        variants.append({'id': f'transporte-{d}', 'nombre': f'Transporte {d} mm + punta 2 mm × {tip} mm',
                         'resistencias': [resistencia(b['longitud_mm'] - tip, d, mu)
                                          + resistencia(tip, 2, mu) for b in branches],
                         'geometria_comprobada': False, 'interior_transporte_mm': d})
    results = []
    for var in variants:
        rs = var['resistencias']
        unit = red(rc, rs, 1)
        targets = []
        area = math.pi * (branches[0]['interior_mm'] / 1000) ** 2 / 4
        for speed in config['velocidades_comparacion_m_s']:
            q_target = speed * area
            # Scale to the slowest branch, rather than assuming equal flows.
            pressure = q_target / min(unit['caudales_m3_s'])
            targets.append({'velocidad_minima_salida_m_s': speed, 'presion_fuente_pa': pressure,
                            **describir_flujo(red(rc, rs, pressure), branches, mu, rho)})
        results.append({**var, 'ratio_max_min_caudal': max(rs) / min(rs), 'objetivos': targets})
    nominal = next(t for t in results[0]['objetivos']
                   if t['velocidad_minima_salida_m_s'] == config['velocidad_referencia_m_s'])
    isolated = []
    for b, rb in zip(branches, base):
        isolated.append({'id': b['id'], 'presion_fuente_pa': nominal['presion_fuente_pa'],
                         'caudal_l_min': nominal['presion_fuente_pa'] / (rc + rb) * 60000})
    perturbation = config['presion_perturbacion_supuesta_pa']
    probes = [describir_flujo(red(rc, base, p), branches, mu, rho)
              | {'presion_fuente_pa': p} for p in config['presiones_exploratorias_pa']]
    # Synthetic outlet-pressure differences: never inferred from the chamber velocity.
    uneven = [describir_flujo(red(rc, base, p, [0, 0, 0, 0, perturbation]), branches, mu, rho)
              | {'presion_fuente_pa': p, 'presiones_salidas_pa': [0, 0, 0, 0, perturbation]}
              for p in (0.1, 1, nominal['presion_fuente_pa'])]
    sensitivity = []
    for diameter in (1.8, 2.0, 2.2):
        # Uniform illustrative diameter change; these are not tube tolerances.
        rs = [resistencia(b['longitud_mm'], diameter, mu) for b in branches]
        s = red(rc, rs, nominal['presion_fuente_pa'])
        area_changed = math.pi * (diameter / 1000) ** 2 / 4
        sensitivity.append({'interior_uniforme_supuesto_mm': diameter,
                            'caudal_total_l_min': s['caudal_comun_m3_s'] * 60000,
                            'velocidad_minima_m_s': min(s['caudales_m3_s']) / area_changed})
    return {'revision': config['revision'], 'geometria': config['geometria'],
            'fecha': config['fecha'], 'fuentes_locales': sources, 'fuentes_externas': config['fuentes'],
            'rutas': branches_all, 'resistencia_comun_pa_s_m3': rc,
            'aire_supuesto': config['aire_supuesto'], 'alternativas': results,
            'escenarios_presion': probes, 'boquillas_aisladas': isolated,
            'sensibilidad_presiones_salidas': uneven, 'sensibilidad_diametro': sensitivity,
            'resistencias_adicionales_equilibrado_pa_s_m3': dict(zip(
                [b['id'] for b in branches], [max(base) - r for r in base])),
            'maximo_estatico_fan_pa_solo_referencia': config['maximo_estatico_fan_mm_h2o'] * 9.80665,
            'preferencias_usuario': config['preferencias_usuario'],
            'presion_disponible_medida_pa': None, 'ensayos_fisicos': 0,
            'aerosol_simulado': False, 'cfd_realizado': False,
            'a8_adaptado': False, 'fabricacion_liberada': False,
            'modelo': 'Poiseuille en tubos equivalentes rectos, nodo ideal y presión común de salida',
            'excluye': ['Entrada de aire al depósito', 'Pasos internos del distribuidor', 'Racores y codos',
                        'Desarrollo del perfil', 'Gotas, condensación y densidad óptica',
                        'Curva de ventilador y presión local de cámara', 'Fugas y obstrucciones']}


def documento(r):
    reference = 0.3
    nominal = next(t for t in r['alternativas'][0]['objetivos']
                   if t['velocidad_minima_salida_m_s'] == reference)
    lines = ['# C3-N1 · Reparto de aire hacia las cinco boquillas M9', '',
             '6 de octubre de 2026. Continuación digital para un único efecto con cinco salidas. '
             '**Resultado exploratorio: el reparto actual puede ser desigual; el aire calculado no predice la cantidad de niebla visible.**', '',
             'N1 identifica este estudio de niebla; M9 sigue siendo la mecánica vigente. '
             'Los cálculos usan las longitudes de eje de las rutas M9 comprobadas, no longitudes de corte.', '',
             '## Qué muestra el cálculo', '',
             f"Con salidas a la misma presión y tubos interiores de 2 mm, T2 conduce **{r['alternativas'][0]['ratio_max_min_caudal']:.2f} veces** "
             'el aire de T5. Esta relación incluye la alimentación común como resistencia en serie, '
             'pero omite los pasos internos y las pérdidas locales. La diferencia de niebla puede ser distinta por deposición y concentración.', '',
             f"Para que T5 alcance una velocidad media de salida ilustrativa de 0,30 m/s, la red de tubos necesita **{nominal['presion_fuente_pa']:.2f} Pa** "
             'entre la salida de la campana y las puntas. Las otras salidas quedan más rápidas. '
             '0,30 m/s es un escenario de comparación, no una velocidad validada para el efecto.', '',
             '| Salida | Largo de eje · mm | Aire · L/min | Velocidad de salida · m/s | Re |',
             '| --- | ---: | ---: | ---: | ---: |']
    lengths = {b['id']: b['longitud_mm'] for b in r['rutas']}
    for b in nominal['ramales']:
        lines.append(f"| {b['id']} | {lengths[b['id']]:.1f} | {b['caudal_l_min']:.4f} | {b['velocidad_salida_m_s']:.3f} | {b['reynolds_salida']:.0f} |")
    lines += ['', f"Total de aire portador: {nominal['caudal_total_l_min']:.3f} L/min. "
               'Es distinto del caudal principal de la cámara y del caudal de agua atomizada.', '',
              '## Comparación de opciones', '',
              'Todas mantienen punta interior de 2 mm y las mismas longitudes de eje, con común interior de 4 mm. '
              'La presión se calcula para que la salida más lenta alcance 0,30 m/s. '
              'Las alternativas no tienen conexiones, diámetro exterior ni CAD comprobados.', '',
              '| Opción | Presión de tubos · Pa | Mayor/menor caudal | Aire total · L/min |',
              '| --- | ---: | ---: | ---: |']
    for var in r['alternativas']:
        t = next(t for t in var['objetivos'] if t['velocidad_minima_salida_m_s'] == reference)
        lines.append(f"| {var['nombre']} | {t['presion_fuente_pa']:.2f} | {var['ratio_max_min_caudal']:.2f} | {t['caudal_total_l_min']:.3f} |")
    lines += ['', 'Igualar resistencias significa añadir resistencia a los ramales cortos: no aumenta la alimentación del largo. '
              'El total cae y la pérdida común también, de modo que la presión para la misma velocidad mínima puede bajar. '
              'Añadir metros de tubo ocuparía espacio y favorecería retención de gotas; no se adopta como solución.', '',
              'La comparación favorece **estudiar transporte de mayor sección con puntas cortas desmontables**, '
              'antes de fijar restricciones o una bomba. Con tubos más anchos las pérdidas omitidas pesan más; '
              'los valores bajos de la tabla no demuestran que la aspiración pasiva sea suficiente. '
              'Pasos internos, adaptadores, guiado y estanqueidad deberán revisarse juntos.', '',
              '## Qué presión tenemos realmente', '',
              'La presión disponible no se ha medido ni calculado para la cámara. '
              'En aspiración pasiva depende de la diferencia entre la campana y cada punta y de la entrada de aire al depósito. '
              'Esa entrada debe tener un camino definido y regulable; los huecos de servicio de M9 no constituyen una ventilación caracterizada.', '',
              f"ARCTIC declara 6,9 mmH₂O, equivalentes a {r['maximo_estatico_fan_pa_solo_referencia']:.2f} Pa, como máximo estático. "
              'No es presión disponible en las boquillas ni el punto de funcionamiento montado. '
              '[Ficha del fabricante](https://www.arctic.de/media/2c/de/c6/1750758983/Spec_Sheet_P12_Pro_PST_EN.pdf).', '',
              '| Diferencia fuente–puntas supuesta · Pa | Velocidad T2 · m/s | Velocidad T5 · m/s | Aire total · L/min |',
              '| ---: | ---: | ---: | ---: |']
    for s in r['escenarios_presion']:
        rows = {b['id']: b for b in s['ramales']}
        lines.append(f"| {s['presion_fuente_pa']:g} | {rows['T2']['velocidad_salida_m_s']:.4f} | {rows['T5']['velocidad_salida_m_s']:.4f} | {s['caudal_total_l_min']:.4f} |")
    lines += ['', 'El JSON añade diferencias de presión de salida sintéticas de 0,5 Pa y variaciones uniformes de interior '
              '1,8/2,0/2,2 mm. Son sensibilidades elegidas, no presiones reales ni tolerancias de proveedor. '
              'El solver conserva caudales negativos cuando una punta devuelve aire al distribuidor; no los recorta a cero.', '',
              '## Próximo cambio de diseño', '',
              'Preparar una alimentación con entrada de aire definida en la campana, puertos desmontables, '
              'ramales de transporte mayores y puntas cortas intercambiables. '
              'Los cinco permanecerán abiertos para el primer efecto, sin selector de zonas. '
              'Empezar por conexiones, sección interna del distribuidor y ruta T5; comprobar después todas las rutas '
              'y el espacio de mantenimiento. Estas piezas requieren una revisión mecánica nueva; no ampliar tubos dentro de M9 sin revisarla.', '',
              '## Ensayo preparado para cuando exista equipo', '',
              '1. Con aire seco, revisar fugas y medir presión diferencial en campana/distribuidor/puntas, '
              'U media en cámara y caudal de cada ramal. Mantener el mismo ajuste del extractor y documentar instrumentos y conexiones.',
              '2. Comparar cada boquilla aislada con las cinco abiertas. Obturadores y conexiones de ensayo quedan por diseñar. '
              'Al obturar ramas cambia la red y puede cambiar la presión del túnel: una prueba aislada no demuestra el reparto conjunto.',
              '3. Introducir niebla, primero sin coche y después con la miniatura medida. Registrar cada salida, '
              'llegada al coche, continuidad visible, goteo, condensación y despejado con vídeo.',
              '4. Medir al menos 15 s útiles de trazas en un ciclo de 15–30 s y repetir. '
              'El tiempo de activación del atomizador y el tránsito de aire no sustituyen esa medida.', '',
              'La plantilla JSON de ensayo está separada del cálculo; todos sus resultados empiezan vacíos y no se sobrescribe al regenerar.', '',
              '## Método y límites', '',
              'R = 128 μ L / (π d⁴); Qᵢ = (p_distribuidor − p_salida,i) / Rᵢ; '
              'Q_común = suma de Qᵢ. El nodo se resuelve por continuidad. '
              'μ=1,81×10⁻⁵ Pa·s (aire a 20 °C), ρ=1,20 kg/m³ supuesta. '
              '[Fundamento y viscosidad: OpenStax](https://openstax.org/books/college-physics/pages/12-4-viscosity-and-laminar-flow-poiseuilles-law).', '',
              'Las curvas se representan solo por su longitud de eje como tubo recto equivalente; '
              'se excluyen entrada al depósito, racores, codos, pasos internos del distribuidor y desarrollo del perfil. '
              'No se simulan gotas, evaporación, condensación, densidad óptica, turbulencia de la cámara ni la curva instalada del ventilador. '
              'Es una comparación de resistencias, sin predicción de visibilidad o de tiempo de despejado.', '',
              '## Archivos y reproducción', '',
              '[Resultados completos](analisis-reparto.json) · [Configuración](../../data/c3-reparto-niebla.json) · '
              '[Plantilla de ensayo](registro-reparto.json).', '',
              '```sh', 'python3 cad/analizar_reparto_c3.py', 'python3 tests/reparto_c3_test.py', '```', '',
              'Se verifican revisiones, puntas y huellas M9; se conservan las huellas de las entradas en los resultados. '
              'Las pruebas de cálculo comprueban conservación, simetría, inversión de flujo, límites y reparto. '
              'No se ejecutan ensayos físicos ni se adapta automáticamente A8.', '']
    return '\n'.join(lines)


def generar():
    config = json.loads((ROOT / 'data/c3-reparto-niebla.json').read_text())
    r = analizar(config)
    out = ROOT / config['salida']
    out.mkdir(parents=True, exist_ok=True)
    r['fuentes_locales'].append({'ruta': 'data/c3-reparto-niebla.json',
                               'sha256': hashlib.sha256((ROOT / 'data/c3-reparto-niebla.json').read_bytes()).hexdigest()})
    (out / 'analisis-reparto.json').write_text(json.dumps(r, ensure_ascii=False, indent=2, allow_nan=False) + '\n')
    (out / 'LEEME.md').write_text(documento(r))
    record = out / 'registro-reparto.json'
    if not record.exists():
        keys = ['fecha', 'montaje', 'metodo_instrumento', 'ajuste_extractor', 'presion_campana_pa',
                'presion_distribuidor_pa', 'presion_punta_pa', 'caudal_ramal_l_min', 'u_media_camara_m_s',
                'tiempo_llegada_s', 'tiempo_util_s', 'tiempo_despejado_s', 'video', 'condensacion', 'observaciones']
        trials = [{'id': 'N1-' + b['id'], 'salidas_abiertas': [b['id']], 'resultados': dict.fromkeys(keys)}
                  for b in r['rutas'] if b['id'] != 'COMUN']
        trials.append({'id': 'N1-CINCO', 'salidas_abiertas': ['T1', 'T2', 'T3', 'T4', 'T5'],
                       'resultados': dict.fromkeys(keys),
                       'medidas_por_ramal': {f'T{i}': {'caudal_l_min': None, 'presion_punta_pa': None}
                                            for i in range(1, 6)}})
        record.write_text(json.dumps({'revision_estudio': config['revision'], 'geometria': config['geometria'],
                                     'fuentes_plan': r['fuentes_locales'], 'ensayos': trials,
                                     'nota': 'Plantilla vacía. Duplicar condiciones para repeticiones y registrar aire seco/niebla y coche/vacío.'},
                                    ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'revision': r['revision'], 'alternativas': len(r['alternativas']),
                      'ratio_m9': r['alternativas'][0]['ratio_max_min_caudal'], 'salida': str(out)}))


if __name__ == '__main__':
    generar()
