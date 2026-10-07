"""Build offline study view and optionally the inline conversation fragment."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def generar_visual(out, inline=None):
    r = json.loads((out / 'analisis-niebla.json').read_text())
    for source in r['fuentes']:
        if hashlib.sha256((ROOT / source['ruta']).read_bytes()).hexdigest() != source['sha256']:
            raise ValueError('Cálculo desactualizado: ' + source['ruta'])
    data = {'scenarios': r['escenarios'], 'variants': r['variantes'],
            'tips': [row['boquilla']['punta_mm'] for row in r['rutas'] if row['boquilla']]}
    # Keep the UI dataset focused: no full source reports or geometry.
    for scenario in data['scenarios']:
        for solution in [scenario['objetivo'], *scenario['barrido']]:
            for key in ['caudales_m3_s', 'caudal_comun_m3_s', 'residuo_m3_s', 'presiones_puntas_pa']:
                solution.pop(key, None)
    template = (ROOT / 'cad/niebla_n3.html').read_text()
    fragment = template.replace('__N3_DATA__', json.dumps(data, ensure_ascii=False, separators=(',', ':'), allow_nan=False))
    style = '''<style>
    :root{color-scheme:light dark;--foreground:light-dark(#17282a,#ebf0f1);--background:light-dark(#fafaf7,#131c20);--muted:light-dark(#e6ebe7,#26353a);--muted-foreground:light-dark(#455d61,#bbcccc);--border:light-dark(#becdca,#43585e);--viz-series-1:light-dark(#187369,#6ddbc7)}
    body{margin:0;background:var(--background);color:var(--foreground);font:16px/1.5 system-ui,sans-serif}main{max-width:1060px;margin:auto;padding:24px}h1,h2{font-weight:500}a{color:var(--foreground)}
    .viz-controls{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:16px;margin-block:24px}.form-label{display:block}.form-select{display:block;width:100%;padding:10px;margin-top:6px;background:var(--muted);color:var(--foreground);border:1px solid var(--border);border-radius:6px;font:inherit}
    .viz-row{display:flex;gap:12px;flex-wrap:wrap}.tabular-nums,.text-end{font-variant-numeric:tabular-nums}.table-responsive{overflow-x:auto}.table{border-collapse:collapse;width:100%;margin-block:16px}.table th,.table td{padding:10px;border-bottom:1px solid var(--border);text-align:left}.table .text-end{text-align:right}.text-small{font-size:13px}.n3-front text{font-size:14px}.note{max-width:80ch;color:var(--muted-foreground)}@media(max-width:420px){main{padding:16px}.table th,.table td{padding:6px}}
    </style>'''
    page = ('<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>GTWIND · Niebla y reparto C3-N3</title>' + style + '</head><body><main>'
            '<h1>GTWIND · Niebla y distribución</h1><p class="note">Estudio digital C3-N3 sobre el montaje M11. '
            'Las entradas de aire y las colas equilibradas son candidatos de cálculo, pendientes de CAD y ensayo. '
            'La presión del selector es una hipótesis, no la presión entregada por el extractor. Los círculos señalan posiciones y caudal, sin representar trazas reales.</p>'
            + fragment + '<p><a href="LEEME.md">Diseño y pruebas pendientes</a> · <a href="comparacion.csv">Comparación completa</a> · '
            '<a href="analisis-niebla.json">Cálculo</a> · <a href="registro-ensayos.json">Registro de pruebas</a></p>'
            '<p class="note">Modelo de aire seco. Los K son sensibilidades sintéticas, sin calibrar a este bajo Reynolds. '
            'Los nuevos estrechamientos pueden introducir pérdidas y depósitos adicionales. Caudal uniforme de aire no garantiza niebla visible uniforme.</p>'
            '</main></body></html>')
    (out / 'visor-niebla.html').write_text(page)
    ref = r['referencia']['objetivo']
    guide = ('# C3-N3 · Niebla y distribución sobre M11\n\n'
             '7 de octubre de 2026. Cinco salidas simultáneas; estudio digital con propuestas sin integrar en CAD.\n\n'
             '[Abrir visor](visor-niebla.html) · [Guía completa](../../docs/29-niebla-y-equilibrado-c3.md) · '
             '[Resultados](analisis-niebla.json) · [Comparación](comparacion.csv) · [Registro de ensayos](registro-ensayos.json).\n\n'
             f'Colas candidatas de 13 mm: {", ".join(f"{d:.2f}" for d in r["variantes"][2]["colas_mm"])} mm de interior para T1–T5, '
             'con salida y codo Ø2 conservados. No son STL ni cotas liberadas.\n\n'
             f'En el caso sintético K2 y entrada propuesta Ø4 × 20 mm: mayor/menor caudal {ref["ratio_max_min"]:.3f}×, '
             f'{ref["presion_fuente_pa"]:.3f} Pa necesarios para una salida mínima supuesta de 0,30 m/s, '
             f'{ref["caudal_total_l_min"]:.3f} L/min de aire portador. La presión disponible no está medida.\n\n'
             'Los tiempos volumen/caudal describen sustitución de aire a régimen, no llegada de niebla. '
             'El registro contiene nueve pruebas con cinco salidas abiertas y se conserva al regenerar. '
             'No se predicen visibilidad ni condensación, y no se habilita el firmware.\n\n'
             '```sh\npython3 cad/analizar_niebla_n3.py\npython3 tests/niebla_n3_test.py\n'
             'python3 cad/preparar_niebla_n3.py\npython3 cad/empaquetar_niebla_n3.py\n'
             'python3 tests/niebla_n3_reproduccion_test.py\n```\n')
    (out / 'LEEME.md').write_text(guide)
    if inline:
        inline.parent.mkdir(parents=True, exist_ok=True)
        inline.write_text(fragment)
    return out / 'visor-niebla.html'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--inline', type=Path)
    args = parser.parse_args()
    c = json.loads((ROOT / 'data/c3-niebla-n3.json').read_text())
    print(generar_visual(ROOT / c['salida'], args.inline))
