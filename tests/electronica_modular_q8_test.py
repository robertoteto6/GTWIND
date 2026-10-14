"""Q8: declared wiring against an independent statement of the circuit, the generated documents and the firmware contract."""
import csv
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'cad'))
from cableado_modular_q8 import resolve, analyze, terminals, FICHAS, E1, CATALOGO, OUTPUT


def read(p):
    return json.loads((ROOT / p).read_text())


# What each net must join, stated apart from the configuration.
CIRCUITO = {
    '+12V_ENTRADA': {'JDC:+', 'F12:A'}, '+12V_BUS': {'F12:B', 'U5:IN+', 'KREL:COM1', 'KREL:COM2', 'VSEN:VCC', 'DCTRL:A'},
    'VIN_CTRL': {'DCTRL:K', 'ADP:VIN'}, '+5V': {'U5:OUT+', 'KREL:DC+', 'KREL:COM3'},
    '+12V_FAN': {'KREL:NO1', 'FAN:2_12V'}, '+12V_LED': {'KREL:NO2', 'LED:1+', 'LED:2+', 'LED:3+', 'LED:4+'},
    '+5V_MIST_FUS': {'KREL:NO3', 'FMIST:A'}, '+5V_MIST': {'FMIST:B', 'MIST:VCC', 'MIST:SIG'}, '+3V3': {'ADP:3V3', 'POT:VCC'},
    'PERMISO_FAN': {'ADP:D5', 'KREL:IN1'}, 'LUZ_MANDO': {'ADP:D4', 'KREL:IN2'}, 'NIEBLA_MANDO': {'ADP:D3', 'KREL:IN3'},
    'PWM_FAN': {'ADP:D9', 'FAN:4_PWM'}, 'TACH': {'ADP:D7', 'FAN:3_TACH'}, 'PULSADOR': {'ADP:D2', 'BUTTON:1'},
    'AJUSTE': {'ADP:A0', 'POT:OUT'}, 'BUS_SENSE': {'ADP:A1', 'VSEN:S'},
    'GND': {'JDC:-', 'U5:IN-', 'U5:OUT-', 'ADP:GND1', 'ADP:GND2', 'ADP:GND3', 'ADP:GND4', 'KREL:DC-', 'VSEN:GND', 'FAN:1_GND',
            'LED:1-', 'LED:2-', 'LED:3-', 'LED:4-', 'POT:GND', 'BUTTON:2', 'MIST:GND'}}
GPIO = {'D2': ('BUTTON', 5), 'D3': ('MIST', 6), 'D4': ('LIGHT', 7), 'D5': ('FAN_ENABLE', 8), 'D7': ('TACH', 10), 'D9': ('FAN', 18),
        'A0': ('SPEED', 1), 'A1': ('BUS_SENSE', 2)}
NIEBLA = ['C43', 'C44', 'C45', 'C46', 'C47', 'C48']
# Hole in the front wall of the base, largest body, largest depth behind the outer face and panel clamped, in mm.
PANEL = {'JDC': (8.3, 13, 30, 3.0), 'POT': (8.3, 16.5, 30, 3.0), 'BUTTON': (16.2, 22, 38, 6.2)}
# Terminals that carry 5 V or 12 V: none may share a net with a Nano signal terminal.
POTENCIA = re.compile(r'^(JDC:\+|F12:|DCTRL:A|U5:(IN|OUT)\+|KREL:(COM|NO|DC\+)|VSEN:VCC|FAN:2_12V|LED:\d\+|FMIST:|MIST:(VCC|SIG))')


def main():
    c = resolve()
    out = ROOT / OUTPUT
    a = analyze(c, read(FICHAS), read(E1), read(CATALOGO))
    assert a['resultado'] == 'superado' and not a['criterios_no_cumplidos'], a['criterios_no_cumplidos']
    assert a == read(OUTPUT + '/analisis-modular.json')
    wires = c['conductores']

    # Connectivity derived again here, by flooding from each terminal, against the stated circuit.
    links = {}
    for w in wires:
        links.setdefault(w['de'], set()).add(w['a'])
        links.setdefault(w['a'], set()).add(w['de'])
    for group in c['puentes_internos']:
        for t in group:
            links.setdefault(t, set()).update(x for x in group if x != t)
    assert c['puentes_internos'] == [['ADP:GND1', 'ADP:GND2', 'ADP:GND3', 'ADP:GND4']]
    term = terminals(c)
    assert set(term) == set().union(*CIRCUITO.values()) and {k: set(v['terminales']) for k, v in c['redes'].items()} == CIRCUITO
    for name, expected in CIRCUITO.items():
        start = sorted(expected)[0]
        reached, queue = {start}, [start]
        while queue:
            for other in links.get(queue.pop(), ()):
                if other not in reached:
                    reached.add(other)
                    queue.append(other)
        assert {t for t in reached if not t.startswith('@')} == expected, name
    # No 5 V or 12 V terminal on a net that reaches a Nano pin; the only way into the Nano above 3.3 V is VIN.
    for name, members in CIRCUITO.items():
        signal = [t for t in members if t.startswith('ADP:') and t not in ('ADP:VIN',) and not t.startswith('ADP:GND')]
        assert not (signal and any(POTENCIA.match(t) for t in members)), name
        assert not ({t for t in members if POTENCIA.match(t)} and name == 'GND')
    assert not any(n['v'] > 3.3 for k, n in c['redes'].items() if any(t.startswith('ADP:') and t != 'ADP:VIN' for t in n['terminales']))
    # 12 V reaches fan and light only through a relay contact, and the atomiser only through relay and fuse.
    assert ['KREL:COM1', 'KREL:NO1'] in c['pasos'] and ['KREL:COM2', 'KREL:NO2'] in c['pasos'] and ['KREL:COM3', 'KREL:NO3'] in c['pasos']
    assert c['criterios']['disparo_reles'] == 'nivel alto' and any('nivel alto' in r for m in c['modulos'] if m['id'] == 'KREL' for r in m['requisitos'])

    # Firmware: each Nano terminal drives the GPIO its label has on the board, outputs start low, fog stays off.
    folder = ROOT / c['firmware']
    profile, sketch = (folder / 'perfil.h').read_text(), (folder / 'gtwind_c3_q8.ino').read_text()
    e1 = read(E1)
    labels = {p['etiqueta_nano']: p['gpio'] for p in e1['pines'].values()}
    for label, (constant, gpio) in GPIO.items():
        assert re.search(r'\b%s=%d\b' % (constant, gpio), profile), label
        assert labels.get(label, gpio) == gpio, label
        assert any('ADP:' + label in n['terminales'] for n in c['redes'].values())
    for constant in ('MIST', 'LIGHT', 'FAN_ENABLE', 'FAN'):
        assert 'gpio_set_level(gpio_num_t(%s),0);' % constant in sketch.split('void loop()')[0], constant
    assert 'GPIO_PULLUP_ENABLE' in sketch and 'analogReadMilliVolts(BUS_SENSE)' in sketch and 'POWER_GOOD' not in sketch + profile
    assert c['niebla_habilitada'] is False and re.search(r'HABILITAR_NIEBLA = false', (folder / 'control.h').read_text())

    # Currents and bus thresholds recomputed from the declared loads.
    load = {l['terminal']: l['a'] for l in c['cargas']}
    s = c['alimentacion']
    five = load['MIST:VCC'] + load['KREL:DC+']
    total = (load['FAN:2_12V'] + sum(load['LED:%d+' % i] for i in range(1, 5)) + load['ADP:VIN'] + load['VSEN:VCC'] +
             five * s['rail_5v_v'] / (s['rail_estudiado_v']['min'] * s['eficiencia_convertidor_supuesta']))
    assert abs(total - a['corrientes_a']['entrada_12v_con_niebla_a']) < 1e-4 and total < 0.75 * s['fusible_entrada_a'] < s['corriente_fuente_a']
    assert abs(five - a['corrientes_a']['rail_5v_con_niebla_a']) < 1e-9 and five <= 1.0
    assert all(a['corriente_por_conductor_a'][w['id']] <= 3.0 for w in wires if w['tipo'] == 'AWG22')
    assert all(a['corriente_por_conductor_a'][w['id']] == 0 for w in wires if w['tipo'] == 'dupont')
    b = c['bus']
    spread = (1 + b['tolerancia_divisor_supuesta']) / (1 - b['tolerancia_adc_supuesta'])
    assert abs(b['ventana_v']['max'] * spread - a['bus']['umbral_alto_real_v'][1]) < 1e-3 and a['bus']['umbral_alto_real_v'][1] < 16.5
    assert a['bus']['umbral_bajo_real_v'][1] < 11.0 and a['bus']['umbral_alto_real_v'][0] > 12.36

    # Documents: the fog branch is listed apart and never inside a build stage; no reading and no price is written.
    connections = (out / 'conexiones.md').read_text()
    stages, fog = connections.split('## Rama de niebla · NO INSTALAR')
    fog = fog.split('## Empalmes')[0]
    assert a['conductores_fase_niebla'] == NIEBLA
    for w in wires:
        row = '| %s |' % w['id']
        assert (row in fog) == (w['id'] in NIEBLA) and (row in stages) == (w['id'] not in NIEBLA), w['id']
    rows = list(csv.DictReader((out / 'cables.csv').read_text().splitlines()))
    assert [r['cable'] for r in rows] == [w['id'] for w in wires] and sum(r['fase'] == 'niebla' for r in rows) == 6
    shopping = list(csv.DictReader((out / 'lista-compra.csv').read_text().splitlines()))
    assert [r['id'] for r in shopping if r['id']] == [m['id'] for m in c['modulos']] and all(r['precio_unitario_eur'] == '' for r in shopping)
    listing = (out / 'lista-compra.md').read_text()
    limits = {m['id']: m['medidas_maximas_mm'] for m in c['modulos'] if m.get('medidas_maximas_mm')}
    assert set(limits) == {'KREL', 'ADP', 'U5', 'VSEN', 'F12'} and listing.count('No mayor de') == len(limits)
    assert all('No mayor de %d × %d × %d mm' % tuple(v) in listing for v in limits.values())
    # Panel parts: hole and body stated here, apart from the configuration, and printed for each one.
    panel = {m['id']: m for m in c['modulos'] if 'montaje_en_panel' in m}
    assert {k: (v['montaje_en_panel']['taladro_mm'], v['montaje_en_panel']['cuerpo_diametro_max_mm'], v['montaje_en_panel']['fondo_max_mm'],
                v['montaje_en_panel']['panel_mm']) for k, v in panel.items()} == PANEL
    assert listing.count('para el taladro de') == 3 and listing.count('de fondo como máximo') == 3 and a['mandos_de_panel'].keys() == PANEL.keys()
    for m in panel.values():
        assert all(t[0] == 'latiguillo' for t in m['terminales'].values()) and m['longitud_cables_min_mm'] >= 150, m['id']
        assert all(w['tipo'] == 'propio' for w in wires if m['id'] + ':' in w['de'] + w['a']), m['id']
    assert read(FICHAS)['adaptador']['contorno_mm'] == [70.0, 50.5] and 'Bornas de 15 mm de alto como máximo' in listing
    # Least lead lengths from the routes of C3-P12, printed for every part that brings its own wires.
    leads = {m['id']: m['longitud_cables_min_mm'] for m in c['modulos'] if 'longitud_cables_min_mm' in m}
    assert set(leads) == {'JDC', 'F12', 'U5', 'POT', 'BUTTON', 'FAN', 'LED'} and listing.count('medidos desde el cuerpo de la pieza') == len(leads)
    assert all('Cables de %d cm o más' % (v // 10) in listing for v in leads.values()) and listing.count('es el paso que M12 dibujó') == 2
    assert c['cables']['dupont']['longitud_mm'] == 400 and 'de 40 cm' in c['cables']['dupont']['descripcion']
    commissioning = (out / 'puesta-en-marcha.md').read_text()
    assert 'Hoja sin ejecutar' in commissioning and 'no lo carga' in commissioning and ', '.join(NIEBLA) in commissioning
    assert all('`%s`' % k in commissioning for k in c['medidas'])
    template = read(OUTPUT + '/plantilla-comprobaciones.json')
    assert template['estado'] == 'NO EJECUTADA' and set(template['lecturas']) == set(c['medidas'])
    assert all(v['lectura'] is None for v in template['lecturas'].values()) and template['fecha'] is None
    used = {k: v for k, v in a['empalmes_por_modelo'].items()}
    assert used == {'221-415': 5, '221-413': 3, '221-412': 2} and all(e['usadas'] <= e['posiciones'] for e in a['empalmes'].values())
    assert all('%s × %d' % (k, v) in c['consumibles'][0]['cantidad'] for k, v in used.items())
    drawing = ET.fromstring((out / 'esquema-cableado.svg').read_text())
    ns = '{http://www.w3.org/2000/svg}'
    texts = [t.text for t in drawing.iter(ns + 'text')]
    assert len(list(drawing.iter(ns + 'path'))) == len(wires) and all(w['id'] in texts for w in wires)
    assert all(m['id'] in texts for m in c['modulos'] if m['terminales']) and sum(1 for p in drawing.iter(ns + 'path') if p.get('stroke-dasharray')) == 6

    report = dict(revision='C3-Q8', resultado='superado', redes_contrastadas=len(CIRCUITO), conductores=len(wires),
                  terminales=len(term), gpio_contrastados=len(GPIO), conductores_de_niebla_fuera_del_montaje=len(NIEBLA),
                  corriente_entrada_a=round(total, 4), documentos_contrastados=6, lecturas_en_documentos=0,
                  tipo_evidencia='comprobación de configuración, documentos generados y fuentes; sin hardware', ensayos_fisicos=0)
    (out / 'verificacion-q8.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
