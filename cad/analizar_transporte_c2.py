"""Reproducible dry-air scenarios; no aerosol transport claim or CFD."""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
C = json.loads((ROOT / 'data/c2-desarrollo-digital.json').read_text())
T = C['transporte']
OUT = ROOT / C['salida']


def escenario(d_mm, l_mm, q_l_min):
    d, length, q = d_mm / 1000, l_mm / 1000, q_l_min / 60000
    area = math.pi * d * d / 4
    speed = q / area
    reynolds = T['densidad_aire_supuesta_kg_m3'] * speed * d / T['viscosidad_aire_supuesta_pa_s']
    pressure = 128 * T['viscosidad_aire_supuesta_pa_s'] * length * q / (math.pi * d ** 4)
    return {'diametro_interior_mm': d_mm, 'longitud_mm': l_mm, 'caudal_l_min': q_l_min,
            'velocidad_media_m_s': speed, 'reynolds': reynolds,
            'perdida_tubo_recto_pa': pressure, 'transito_aire_s': length / speed,
            'supera_max_estatico_ventilador': pressure > T['presion_estatica_maxima_ventilador_mm_h2o'] * 9.80665}


def generar():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [escenario(d, length, q) for d in T['diametros_interiores_mm']
            for length in T['longitudes_mm'] for q in T['caudales_por_tubo_l_min']]
    assert all(r['reynolds'] < 2000 for r in rows)
    matching = [escenario(2, 300, speed * math.pi * (0.002 ** 2) / 4 * 60000)
                for speed in T['velocidades_salida_comparacion_m_s']]
    report = {'revision': C['revision'], 'modelo': T['modelo'],
              'formula': 'deltaP = 128 mu L Q / (pi d^4); v=4Q/(pi d^2); Re=rho*v*d/mu',
              'presion_max_estatica_ventilador_pa': T['presion_estatica_maxima_ventilador_mm_h2o'] * 9.80665,
              'escenarios': rows, 'salida_2mm_a_velocidad_camara': matching,
              'incluye_boquilla_codos_repartidor_entrada': False,
              'presion_disponible_medida': None, 'aerosol_simulado': False, 'cfd_realizado': False}
    (OUT / 'analisis-transporte.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    lines = ['# C2-E1 · Escenarios de transporte por tubo', '',
             'Cálculo propio de aire seco laminar en un tubo recto. Los caudales son escenarios elegidos, no mediciones ni requisitos demostrados del Grove.', '',
             'Δp = 128 μ L Q / (π d⁴). μ supuesto = 1,81 × 10⁻⁵ Pa·s; ρ = 1,20 kg/m³. No se incluyen codos, boquillas, entradas, colector ni condensación. El tiempo de tránsito corresponde al aire a velocidad media; las gotas pueden depositarse.', '',
             '| Interior (mm) | Largo (mm) | Caudal (L/min) | Velocidad (m/s) | Re | Δp recto (Pa) | Tránsito aire (s) |',
             '| ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for r in rows:
        lines.append(f"| {r['diametro_interior_mm']} | {r['longitud_mm']} | {r['caudal_l_min']:.2f} | {r['velocidad_media_m_s']:.3f} | {r['reynolds']:.0f} | {r['perdida_tubo_recto_pa']:.2f} | {r['transito_aire_s']:.2f} |")
    lines += ['', '## Implicación para el diseño', '',
              'A Ø2 mm y 300 mm de longitud, 0,10 L/min requiere aproximadamente 23 Pa y sale a 0,53 m/s; 0,30 L/min requiere 69 Pa. El P12 declara 6,9 mmH₂O (67,66 Pa) como máximo estático a caudal nulo. El segundo escenario supera ese máximo incluso antes de sumar las demás pérdidas. No describe el punto de trabajo de la vitrina. [Ficha ARCTIC](https://www.arctic.de/media/2c/de/c6/1750758983/Spec_Sheet_P12_Pro_PST_EN.pdf).', '',
              'La presión disponible entre la entrada de aire de la capota y la punta depende de dónde estén ambas. Un máximo estático del ventilador no equivale a succión disponible en la boquilla.', '',
              'Para salida Ø2 mm a velocidades medias de 0,2 / 0,3 / 0,4 m/s, los caudales calculados son 0,038 / 0,057 / 0,075 L/min y las pérdidas del tubo de 300 mm son 8,69 / 13,03 / 17,38 Pa. No se ha establecido si esos caudales arrastran suficiente niebla para verse.', '',
              'Decisión de desarrollo: reservar alimentación de mayor diámetro (4–6 mm interior) y punta corta Ø2 mm, sin cambiar aún los STL de las guías Ø4 exterior. Calcular ambos tramos en serie y ensayar una salida antes de elegir repartidor. Un tubo de 6 mm exterior no atraviesa automáticamente el paso de 6,3 mm con junta; hace falta especificar racor, pared y retención.', '',
              'El balance no justifica añadir una bomba todavía. Si la succión disponible es insuficiente, comparar mayor diámetro, menor longitud o transporte asistido, registrando el efecto del chorro. Cinco salidas iguales tampoco garantizan caudales iguales.', '']
    (OUT / 'analisis-transporte.md').write_text('\n'.join(lines))
    print(json.dumps({'escenarios': len(rows), 'max_reynolds': max(r['reynolds'] for r in rows),
                      'salida': str(OUT)}, ensure_ascii=False))


if __name__ == '__main__':
    generar()
