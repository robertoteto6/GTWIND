"""C2-E2 logical harness and serial dry-air calculations. No hardware actions."""
import hashlib
import json
from pathlib import Path
import re
import zipfile

from analizar_transporte_c2 import escenario

ROOT = Path(__file__).resolve().parents[1]
C = json.loads((ROOT / 'data/c2-aprovisionamiento.json').read_text())
OUT = ROOT / C['salida']


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def main():
    ids = [p['id'] for p in C['componentes']]
    assert len(ids) == len(set(ids)) == 28
    assert sum(p['precio_unitario_eur'] is not None for p in C['componentes']) == 4
    assert C['precios']['total_vitrina_eur'] is None
    assert not C['conectores']['retencion_adaptaciones_p1j_resuelta']
    conns = C['conectores']['conectores']
    assert [p['vias'] for p in conns] == [2, 3, 4]
    assert sum(sum(not v.startswith('NC') for v in p['asignacion'].values()) for p in conns) == 6

    # Every terminal belongs to one net. GND entries are explicit ground aliases.
    terminals = {}
    for net in C['redes']:
        for term in net['terminales']:
            if term == 'GND':
                continue
            assert term not in terminals, term
            terminals[term] = net['nombre']
    assert terminals['UNO:5V'] == '+5V_LOGICA'
    assert terminals['GROVE:VCC'] == '+5V_MIST'
    assert terminals['FAN:2'] == '+12V_FAN'
    assert terminals['QPWM:C'] == terminals['FAN:4']
    assert terminals['LED:-'] == terminals['QLED:D']
    assert 'GROVE:NC' not in terminals
    assert not any(term.startswith('TRANSDUCTOR:') for term in terminals)
    sketch = (ROOT / 'firmware/gtwind_c2/gtwind_c2.ino').read_text()
    for symbol, pin in [('BUTTON', '2'), ('MIST', '3'), ('LIGHT', '4'), ('TACH', '7'), ('FAN', '9'), ('SPEED', 'A0')]:
        assert re.search(r'\b' + symbol + r'\s*=\s*' + pin + r'\b', sketch)
    assert 'HABILITAR_NIEBLA = false' in (ROOT / 'firmware/gtwind_c2/control.h').read_text()

    rows = []
    for diameter in [4, 6]:
        for tip in [20, 40]:
            for q in [0.05, 0.1, 0.3]:
                for count in [1, 5]:
                    feed = escenario(diameter, 300, q)
                    end = escenario(2, tip, q)
                    inlet = escenario(3.2, 10, q * count)
                    pressure = sum(p['perdida_tubo_recto_pa'] for p in [feed, end, inlet])
                    rows.append({'salidas_supuesto': count, 'caudal_por_salida_l_min': q,
                                 'caudal_entrada_l_min': q * count, 'alimentacion_interior_mm': diameter,
                                 'alimentacion_largo_mm': 300, 'punta_interior_mm': 2, 'punta_largo_mm': tip,
                                 'entrada_interior_mm': 3.2, 'entrada_largo_supuesto_mm': 10,
                                 'perdida_alimentacion_pa': feed['perdida_tubo_recto_pa'],
                                 'perdida_punta_pa': end['perdida_tubo_recto_pa'],
                                 'perdida_entrada_pa': inlet['perdida_tubo_recto_pa'],
                                 'perdida_rectos_recorrido_pa': pressure,
                                 'velocidad_punta_m_s': end['velocidad_media_m_s'],
                                 'max_reynolds': max(p['reynolds'] for p in [feed, end, inlet]),
                                 'reparto_igual_validado': False})
    assert len(rows) == 24
    assert max(p['max_reynolds'] for p in rows) < 2000
    example = next(p for p in rows if p['alimentacion_interior_mm'] == 4 and p['punta_largo_mm'] == 40 and p['caudal_por_salida_l_min'] == 0.1 and p['salidas_supuesto'] == 1)
    assert 4.6 < example['perdida_rectos_recorrido_pa'] < 4.7
    for p in C['calculo_cable']['escenarios']:
        assert abs(p['caida_v'] - p['corriente_a'] * 0.0175 * 2 * p['longitud_ida_m'] / p['seccion_mm2']) < 1e-10
    dump(OUT / 'analisis-rutas.json', {'revision': C['revision'], 'modelo': 'Sumas de tramos rectos de aire seco laminar; reparto entre salidas supuesto, no CFD ni aerosol', 'presion_disponible_medida_pa': None, 'incluye_perdidas_locales': False, 'escenarios': rows})
    lines = ['# C2-E2 · Tubo ancho y punta corta', '',
             'Hipótesis de comparación: alimentación de 300 mm, punta Ø2 mm y entrada común Ø3,2 mm con longitud supuesta de 10 mm. Los caudales y el reparto igual son supuestos. No se modelan aerosol, codos, cambios de sección, racores, cámara, mecha o formación de gotas.', '',
             'Se usa Δp = 128 μ L Q / (π d⁴), μ = 1,81 × 10⁻⁵ Pa·s y ρ = 1,2 kg/m³, como en C2-E1. La suma representa un recorrido por rama, con el caudal total en la entrada común. Un Re bajo no garantiza flujo plenamente desarrollado en una punta tan corta: estas cifras solo comparan resistencia viscosa ideal.', '',
             '| Salidas | Q por salida (L/min) | Interior alimentación (mm) | Punta larga (mm) | Alimentación (Pa) | Punta (Pa) | Entrada común (Pa) | Suma rectos (Pa) |',
             '| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for p in rows:
        lines.append(f"| {p['salidas_supuesto']} | {p['caudal_por_salida_l_min']:.2f} | {p['alimentacion_interior_mm']} | {p['punta_largo_mm']} | {p['perdida_alimentacion_pa']:.2f} | {p['perdida_punta_pa']:.2f} | {p['perdida_entrada_pa']:.2f} | {p['perdida_rectos_recorrido_pa']:.2f} |")
    lines += ['', f"Ejemplo para una salida a 0,10 L/min: 300 mm de alimentación Ø4 mm + 40 mm de punta Ø2 mm + entrada dan {example['perdida_rectos_recorrido_pa']:.2f} Pa ideales. El antiguo tubo uniforme Ø2 mm de 300 mm daba {escenario(2, 300, 0.1)['perdida_tubo_recto_pa']:.2f} Pa sin entrada. Las velocidades de punta no bajan por ensanchar solo la alimentación: siguen siendo 0,53 m/s en ese ejemplo.", '',
              'Se mantiene como candidato Ø4 mm interior de alimentación y punta corta Ø2 mm. Ø6 mm interior aporta una mejora pequeña en estos rectos y exige más espacio. No se escoge longitud final ni racor hasta cerrar la capota y medir presión disponible. Cinco ramales no están validados por esta tabla.', '',
              'La entrada de la capota y la boquilla pueden estar a presiones parecidas: la ficha máxima estática del ventilador no es la diferencia de presión disponible entre esos puntos. No se promete que ninguna fila funcione. No se cambia ningún STL.', '']
    (OUT / 'analisis-rutas.md').write_text('\n'.join(lines))

    lines = ['# C2-E2 · Lista lógica de conexiones', '',
             'Plan de diseño, sin montaje realizado. Leer junto con la guía C2-E2. D7 queda condicionado a confirmar o acondicionar el tacómetro a 0–5 V. Las letras G/D/S y B/C/E son funciones, no posiciones físicas de patillas.', '',
             '| Red | Terminales a unir en una futura realización |', '| --- | --- |']
    for net in C['redes']:
        lines.append(f"| {net['nombre']} | {', '.join(net['terminales'])} |")
    lines += ['', '## Resistencias y conectores', '',
              'RG = 330 Ω; RB = 1 kΩ; RSIG, RGATE, RBASE y RTACH = 10 kΩ. RBASE se conecta a 5 V lógica para mantener el NPN activado durante reset; el mando PWM se invierte en el firmware. No añadir pull-up externo en FAN:4 sin revisar la interfaz publicada.', '',
              '| ID | Pareja de carcasas | Asignación por número estampado |', '| --- | --- | --- |']
    for p in conns:
        lines.append(f"| {p['id']} | {p['pin_housing']} + {p['socket_housing']} | " + '; '.join(k + ': ' + v for k, v in p['asignacion'].items()) + ' |')
    lines += ['', 'Una unidad de cada carcasa: seis carcasas en total; seis contactos SYM-001T-P0.6 y seis SHF-001T-0.8BS. Las cavidades NC quedan vacías. El lado alimentado usa sockets. Los números deben comprobarse en la pieza; no se publica una vista de izquierda/derecha inventada. [Ficha JST SM](https://www.jst-mfg.com/product/pdf/eng/eSM.pdf).', '',
              'JLED:1 es retorno LED conmutado, no masa. No puentearlo a GND. Las tres parejas SM tienen distinto número de vías; no reutilizar SM de dos vías para otra tensión o función. El ventilador conserva su conector de cuatro vías de PC; el puerto PST adicional queda sin usar.', '',
              'Las clavijas P1J de ambos adaptadores siguen pudiendo intercambiarse antes de estas parejas. El plan requiere una adaptación retenida por fuente; su retención aún no se ha diseñado. Este arnés no puede declararse listo para construir. No conectar la salida del driver al Arduino ni cambiar el cable del transductor.', '']
    (OUT / 'conexiones.md').write_text('\n'.join(lines))

    geom = ROOT / 'outputs/c2-vitrina-completa-20261003'
    catalog = json.loads((geom / 'catalogo.json').read_text())
    assert len(catalog['piezas']) == 72
    for p in catalog['piezas']:
        assert hashlib.sha256((geom / '3d' / p['archivo']).read_bytes()).hexdigest() == p['sha256']
    previous = json.loads((ROOT / 'outputs/c2-desarrollo-digital-20261003/verificacion-desarrollo.json').read_text())
    for filename, digest in previous['sha256_fuentes'].items():
        assert hashlib.sha256((ROOT / filename).read_bytes()).hexdigest() == digest, filename
    spreadsheet = json.loads((OUT / 'verificacion-presupuesto.json').read_text())
    assert spreadsheet['errores_formula'] == 0 and spreadsheet['partidas_pendientes'] == 24
    assert spreadsheet['total_eur'] is None
    docs = [ROOT / 'README.md', ROOT / 'docs/08-aprovisionamiento-y-cableado-c2.md', OUT / 'LEEME.md', OUT / 'conexiones.md', OUT / 'analisis-rutas.md']
    for doc in docs:
        for target in re.findall(r'\]\(([^)]+)\)', doc.read_text()):
            if '://' in target or target.startswith('#'):
                continue
            dest = (doc.parent / target.split('#')[0]).resolve()
            assert dest.exists() or (dest.parent == OUT and dest.name in {'kit-aprovisionamiento-c2-e2.zip', 'verificacion-aprovisionamiento.json'}), (doc, target)
    report = {'revision': C['revision'], 'bom_partidas': 28, 'conectores_candidatos': 3,
              'redes_logicas': len(C['redes']), 'pins_coherentes_con_firmware': True,
              'fuentes_e1_sin_cambios': True, 'stl_originales_sin_cambios': 72,
              'escenarios_tramos_serie': 24, 'max_reynolds': max(p['max_reynolds'] for p in rows),
              'niebla_habilitada': False, 'total_cerrado': False, 'ensayos_fisicos': 0,
              'compras': 0, 'impresiones': 0, 'limites': C['controles_abiertos']}
    dump(OUT / 'verificacion-aprovisionamiento.json', report)

    files = [ROOT / 'data/c2-aprovisionamiento.json', ROOT / 'data/README.md', ROOT / 'cad/README.md', ROOT / 'docs/08-aprovisionamiento-y-cableado-c2.md', Path(__file__), ROOT / 'cad/generar_aprovisionamiento_c2.mjs', ROOT / 'README.md', OUT / 'presupuesto-c2-e2.xlsx', OUT / 'LEEME.md', OUT / 'analisis-rutas.json', OUT / 'analisis-rutas.md', OUT / 'conexiones.md', OUT / 'verificacion-aprovisionamiento.json', OUT / 'verificacion-presupuesto.json']
    manifest = {'revision': C['revision'], 'base': 'Extraer sobre GTWIND con C2-D1 y C2-E1 ya existentes', 'archivos': [{'ruta': str(p.relative_to(ROOT)), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]}
    dump(OUT / 'manifest.json', manifest)
    with zipfile.ZipFile(OUT / 'kit-aprovisionamiento-c2-e2.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
        for p in files + [OUT / 'manifest.json']:
            archive.write(p, str(p.relative_to(ROOT)))
    with zipfile.ZipFile(OUT / 'kit-aprovisionamiento-c2-e2.zip') as archive:
        assert archive.testzip() is None
        for p in manifest['archivos']:
            assert hashlib.sha256(archive.read(p['ruta'])).hexdigest() == p['sha256']
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
