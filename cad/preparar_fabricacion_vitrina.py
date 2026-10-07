"""Generate cut plans, print list and transparent engineering estimates for C2."""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
C = json.loads((ROOT / 'data/c2-vitrina-digital.json').read_text())
OUT = ROOT / C['salida']
CAT = json.loads((OUT / 'catalogo.json').read_text())
PLANS = OUT / 'planos'
PLANS.mkdir(exist_ok=True)


def dxf_rectangle(width, height):
    # DXF R2000: $INSUNITS=4 and $MEASUREMENT=1, actual millimetres.
    pairs = [(0, 'SECTION'), (2, 'HEADER'), (9, '$ACADVER'), (1, 'AC1015'),
             (9, '$INSUNITS'), (70, 4), (9, '$MEASUREMENT'), (70, 1),
             (0, 'ENDSEC'), (0, 'SECTION'), (2, 'ENTITIES'),
             (0, 'LWPOLYLINE'), (100, 'AcDbEntity'), (8, 'CORTE'),
             (100, 'AcDbPolyline'), (90, 4), (70, 1)]
    for x, y in [(0, 0), (width, 0), (width, height), (0, height)]:
        pairs.extend([(10, x), (20, y)])
    pairs.extend([(0, 'ENDSEC'), (0, 'EOF')])
    return ''.join(f'{code}\n{value}\n' for code, value in pairs)


for name, key, qty in [('panel-lateral', 'laterales_mm', 2), ('panel-techo', 'techo_mm', 1)]:
    width, height = C['paneles_transparentes'][key]
    (PLANS / f'{name}.dxf').write_text(dxf_rectangle(width, height))
    # Annotated sheet, explicitly not a physical-size cutting template.
    scale = min(680 / width, 440 / height)
    sw, sh = width * scale, height * scale
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="690" viewBox="0 0 900 690">
<rect width="900" height="690" fill="#f5f7fa"/><g font-family="Arial, sans-serif" fill="#24384b">
<text x="60" y="55" font-size="26">GTWIND C2-D1 · {name} · cantidad {qty}</text>
<text x="60" y="87" font-size="18">Metacrilato transparente de 3 mm · DXF en milímetros</text>
<rect x="110" y="145" width="{sw}" height="{sh}" fill="#d4eef4" stroke="#24546b" stroke-width="2"/>
<path d="M110 115 H{110+sw} M110 108 V122 M{110+sw} 108 V122" fill="none" stroke="#24546b"/>
<text x="{110+sw/2}" y="110" text-anchor="middle" font-size="20">{width:g} mm</text>
<text x="{120+sw}" y="{145+sh/2}" font-size="20">{height:g} mm</text>
<text x="60" y="620" font-size="18">Contorno terminado, sin taladros. Compensar el ancho de corte en fabricación.</text>
<text x="60" y="651" font-size="18">Lámina de cotas: no usar esta vista SVG como plantilla a escala.</text>
</g></svg>'''
    (PLANS / f'{name}-cotas.svg').write_text(svg)

lines = ['# Piezas de impresión C2-D1', '',
         f"{len(CAT['piezas'])} archivos distintos; {sum(p['cantidad'] for p in CAT['piezas'])} piezas en total.", '',
         'STL en mm, ya orientados con Z vertical para imprimir. Mantener escala 100 %. '
         'Las medidas son envolventes de pieza; reservar espacio adicional para brim y sujeción.', '',
         '| Archivo | Cantidad | X × Y × Z de impresión (mm) | Montaje / observación |',
         '| --- | ---: | --- | --- |']
for p in CAT['piezas']:
    dims = ' × '.join(f'{v:g}' for v in p['envolvente_impresion_mm'])
    lines.append(f"| [{p['archivo']}](3d/{p['archivo']}) | {p['cantidad']} | {dims} | {p['nota'] or p['grupo']} |")
volume = sum(p['cantidad'] * p['volumen_solido_mm3'] for p in CAT['piezas']) / 1e6
lines += ['', f'Volumen geométrico de sólidos: {volume:.3f} litros. '
          'No equivale a filamento consumido: huecos, relleno, soportes y desperdicio dependen del laminado.', '',
          'No se ha generado G-code: faltan impresora, boquilla, cama y perfil de material. '
          'El catálogo no implica una sola tirada ni una sola pieza.']
(OUT / 'piezas-impresion.md').write_text('\n'.join(lines) + '\n')

area = C['camara_nominal_mm'][1] * C['camara_nominal_mm'][2] / 1e6
grille = 12 * (18.5 / 1000)**2
throat = math.pi * (.112 / 2)**2
rows = []
for v in C['velocidades_objetivo_m_s']:
    q = area * v
    rows.append({'velocidad_objetivo_camara_m_s': v, 'caudal_requerido_m3_h': q*3600,
                 'velocidad_media_garganta_m_s': q/throat,
                 'velocidad_media_rejilla_m_s': q/grille,
                 'presion_dinamica_rejilla_pa': .5*1.2*(q/grille)**2})
led_i = C['iluminacion']['cantidad_tramos'] * C['iluminacion']['longitud_tramo_mm'] / 1000 * .95
analysis = {'revision': C['revision'], 'metodo': 'Balance de sección y caudal; no CFD ni punto de trabajo del ventilador',
            'densidad_aire_supuesta_kg_m3': 1.2, 'seccion_camara_m2': area,
            'seccion_libre_rejilla_m2': grille, 'seccion_garganta_m2': throat,
            'escenarios': rows, 'consumo_12v_estimado_a': led_i + .33,
            'potencia_12v_estimada_w': 12 * (led_i+.33),
            'corriente_atomizador_5v_max_a': 2/5,
            'alcance': 'Las velocidades son objetivos. No incluyen pérdidas del giro, celdas, coche, tubos o humedad. '
                      'No predicen visibilidad ni caudal real. Corriente LED proporcional a longitud, no medida.'}
(OUT / 'analisis-aire-potencia.json').write_text(json.dumps(analysis, indent=2, ensure_ascii=False)+'\n')
md = ['# Comprobación de magnitudes C2-D1', '',
      'Cálculo propio a partir de las secciones CAD. Ningún valor de velocidad es una medición ni un resultado CFD.', '',
      '| Objetivo en cámara (m/s) | Caudal necesario (m³/h) | Velocidad en garganta (m/s) | Velocidad en rejilla (m/s) | Presión dinámica en rejilla (Pa) |',
      '| ---: | ---: | ---: | ---: | ---: |']
for r in rows:
    md.append('| '+ ' | '.join(f'{v:.2f}' for v in r.values())+' |')
md += ['', 'Q = sección × velocidad; p dinámica = ½ρv², con ρ supuesto de 1,20 kg/m³. '
       'Sección nominal de cámara: 0,060 m²; garganta Ø112: 0,009852 m²; 12 huecos de rejilla de 18,5 × 18,5 mm: 0,004107 m².', '',
       'La rejilla concentra la salida. Puede retirarse del exterior sin imprimir otra pieza. '
       'La curva del fabricante contiene 131 m³/h de caudal libre y 6,9 mmH₂O de presión máxima; '
       'esos máximos corresponden a condiciones distintas. La suma de pérdidas y el caudal de trabajo siguen sin determinar. '
       'Fuente: [ARCTIC P12 Pro PST](https://www.arctic.de/media/2c/de/c6/1750758983/Spec_Sheet_P12_Pro_PST_EN.pdf).', '',
       f'Los seis tramos LED suman 525 mm. Estimación proporcional: {led_i:.3f} A a 12 V; '
       f'con el ventilador, {led_i+.33:.3f} A / {12*(led_i+.33):.2f} W. '
       'Fuentes externas reguladas candidatas: 12 V / 2 A para ventilador y luz, 5 V / 2 A para atomizador; '
       'Uno por USB regulado separado. Son capacidades de diseño con margen, no una lista de fuentes ya certificadas para este montaje. '
       'El Grove declara máximo 2 W a 5 V (0,4 A). Ver [LED Adafruit 5864](https://www.adafruit.com/product/5864) '
       'y [Seeed Grove](https://wiki.seeedstudio.com/Grove-Water_Atomization/).', '',
       'El paso de niebla por un tubo de 2 mm interior, la división entre cinco salidas y la condensación no se deducen de estos cálculos. '
       'El primer arranque utilizará una salida y permitirá reajustar el conjunto ya construido.']
(OUT / 'analisis-aire-potencia.md').write_text('\n'.join(md)+'\n')
print(json.dumps({'planos_dxf': 2, 'piezas': sum(p['cantidad'] for p in CAT['piezas']), 'volumen_cad_l': volume}))
