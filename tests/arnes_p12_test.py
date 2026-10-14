"""P12: route figures recomputed apart from the flow, the cut list and the Q8 shopping list, and fault injection in temporary copies."""
import csv
import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = Path('outputs/arnes-modular-p12-20261014')
ZIP = 'arnes-modular-c3-p12.zip'
CONFIG = 'data/arnes-modular-p12.json'
M12 = 'outputs/c3-entrada-boquillas-20261007/3d/'
# Stated here, apart from the configuration: what each part must bring, rounded up to 5 cm.
LATIGUILLOS = {'JDC': 350, 'F12': 250, 'U5': 300, 'POT': 150, 'BUTTON': 150, 'FAN': 500, 'LED': 900}
# Requirements of the Q8 list before this study, for the parts that had one.
ANTES = {'JDC': 150, 'POT': 150, 'BUTTON': 150, 'FAN': 300}
# Room in front of the tightest exits, by hand: face of the part (slot edge less half its spare) to the next body.
SITIO = {'F12:B': (7 + 2.5) - 3, 'U5:IN+': 76 - (72 - 2), 'U5:OUT-': (22 + 2) - 18, 'VSEN:VCC': 40 - (37 - 2.5), '@N5': 119 - 109}
NECESARIO = {'F12:B': 6.0, 'U5:IN+': 4.8, 'U5:OUT-': 4.8, 'VSEN:VCC': 4.8, '@N5': 4.8}
ORIGEN = np.array([112, 3.2, 3])


def read(p):
    return json.loads((ROOT / p).read_text())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def length(points):
    return sum(math.dist(points[k], points[k + 1]) for k in range(len(points) - 1))


def along_x(mesh, y, z):
    """Sorted x where the line through (y, z) crosses a closed mesh."""
    t = mesh.triangles
    a, e0, e1 = t[:, 0], t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    den = e0[:, 1] * e1[:, 2] - e1[:, 1] * e0[:, 2]
    ok = np.abs(den) > 1e-12
    dn = np.where(ok, den, 1)
    dy, dz = y + 1.7e-4 - a[:, 1], z + 2.3e-4 - a[:, 2]
    u, w = (dy * e1[:, 2] - e1[:, 1] * dz) / dn, (e0[:, 1] * dz - dy * e0[:, 2]) / dn
    hit = ok & (u >= 0) & (w >= 0) & (u + w <= 1)
    return np.sort(a[hit, 0] + u[hit] * e0[hit, 0] + w[hit] * e1[hit, 0])


def checks():
    c, a, out = read(CONFIG), read(OUTPUT / 'analisis-arnes.json'), ROOT / OUTPUT
    q8, p11, catalog = read('data/electronica-modular-q8.json'), read('data/alojamiento-modular-p11.json'), read('outputs/c3-entrada-boquillas-20261007/catalogo.json')
    assert a['resultado'] == 'superado' and not a['criterios_no_cumplidos']
    assert c['sustituye_montaje'] is False and c['fabricacion_liberada'] is False and c['niebla_habilitada'] is False
    assert all(v is None for v in c['medidas'].values())

    # Outside the box: the M12 routes measured here from the catalogue, from the inner face of the wall.
    routes = {r['id']: r for r in catalog['rutas_electricas']}
    fan = [[228, 84, 18.5]] + routes['FAN']['puntos_mm'][5:]
    assert abs(length(fan) - 170.5) < 1e-6 and abs(a['exteriores']['FAN']['longitud_mm'] - 170.5) < .06
    for k, rid in (('LED:1', 'LED-1-1'), ('LED:2', 'LED-1-2'), ('LED:3', 'LED-2-1'), ('LED:4', 'LED-2-2')):
        pts = routes[rid]['tramos'][1]['puntos_mm']
        assert pts[0][0] == 234 and abs(a['exteriores'][k]['longitud_mm'] - (6 + length(pts))) < .06, k
        local = np.subtract(pts[0], ORIGEN)
        assert 47 < local[1] < 111 and 23 < local[2] < 45, k
    assert routes['FAN']['puntos_mm'][5][1:] == [84, 18.5] and routes['FAN']['diametro_mm'] == 4
    # Wall of the M12 box: the fan hole of 5.2 mm and the service window, open where the routes leave.
    box = trimesh.load(ROOT / M12 / 'caja_control_seca.stl')
    wall = lambda s: any(s[k] < 119 and s[k + 1] > 116 for k in range(0, len(s) - 1, 2))
    assert not wall(along_x(box, 80.8, 15.5)) and not wall(along_x(box, 80.8 + 2.3, 15.5)) and wall(along_x(box, 80.8 + 3.3, 15.5))
    assert not any(wall(along_x(box, y, z)) for y in (50, 80, 108) for z in (25, 35, 43))

    # Every dry conductor of Q8 has a route, or is a leg of the diode; the fog branch has none.
    dry = {w['id']: w for w in q8['conductores'] if w.get('fase', 'seca') == 'seca'}
    legs = {k for k, w in dry.items() if 'DCTRL:' in w['de'] + w['a']}
    assert legs == {'C08', 'C09'} and set(a['conductores']) == set(dry) - legs
    assert a['sin_trazar']['niebla'] == sorted(w['id'] for w in q8['conductores'] if w.get('fase') == 'niebla')
    kinds = {m['id'] + ':' + t: v[0] for m in q8['modulos'] for t, v in m['terminales'].items()}
    strip = c['reglas']['pelado_mm']

    # Obstacles of each level from the P11 configuration, apart from the flow: bodies the wire may not cross.
    n11 = p11['niveles']
    upper = p11['placas']['inferior_z_mm'] + p11['placas']['espesor_mm'] + p11['placas']['columnas']['longitud_mm']
    level = {h['id']: h['nivel'] for h in p11['huecos']}
    solid = {'inferior': [], 'superior': []}
    for h in p11['huecos']:
        if h['id'] not in ('F12', 'U5'):
            solid[h['nivel']].append(h['cuerpo_mm'])
    for z in p11['zonas_de_empalmes'] + p11['zonas_libres']:
        solid[z['nivel']].append(z['zona_mm'])
    for x, y in p11['placas']['columnas']['posiciones_mm']:
        solid['inferior'].append([x - 3, y - 3, x + 3, y + 3])
    plate = p11['placas']
    holes = plate['muescas_mm'] + plate['superior']['muescas_mm']
    covered = lambda x, y: (plate['contorno_mm']['x'][0] < x < plate['contorno_mm']['x'][1] and plate['contorno_mm']['y'][0] < y < plate['contorno_mm']['y'][1]
                            and not any(q[0] < x < q[2] and q[1] < y < q[3] for q in holes))
    for k, w in a['conductores'].items():
        pts = w['puntos']
        # Square, from one end to the other, changing level only where the upper plate is open.
        for p, q in zip(pts, pts[1:]):
            assert p[0] == q[0] or p[1] == q[1], (k, p, q)
            if p[2] != q[2]:
                assert p[:2] == q[:2] and not covered(p[0], p[1]), (k, p)
        plan = sum(abs(q[0] - p[0]) + abs(q[1] - p[1]) for p, q in zip(pts, pts[1:]))
        ends = [w['de'], w['a']]
        assert plan <= w['dentro_mm'] + .1 and w['dentro_mm'] <= plan + 150, k
        # Away from the short way out of each end, no route point lies inside a body of its level.
        names = list(solid)
        for p in pts[2:-2]:
            for q in solid[names[p[2]]]:
                assert not (q[0] + .4 < p[0] < q[2] - .4 and q[1] + .4 < p[1] < q[3] - .4), (k, p, q)
        # Length asked for: route × 1.15, two uncertainties, the reserve and the stripping of both ends.
        terms = [strip['palanca'] if t.startswith('@') else strip[kinds[t]] for t in ends]
        assert w['pelado_mm'] == sum(terms), k
        assert abs(w['necesario_mm'] - (w['recorrido_mm'] * 1.15 + 2 * 10 + 30 + sum(terms))) < .2, k
        assert abs(w['recorrido_mm'] - w['dentro_mm'] - w['fuera_mm']) < .11, k
        if w['tipo'] == 'AWG22':
            assert w['corte_mm'] % 5 == 0 and w['necesario_mm'] <= w['corte_mm'] < w['necesario_mm'] + 5, k
    assert a['conductores']['C42']['necesario_mm'] - a['conductores']['C42']['pelado_mm'] <= q8['cables']['dupont']['longitud_mm'] == 400
    # The lower splices take their wires from behind, away from the column in front of them.
    assert all(c['empalmes'][s]['hacia'] == '+y' for s in ('N12A', 'NENT', 'N5'))

    # Leads: the longest wire of each part, rounded up to 5 cm, is what the Q8 list asks for.
    modules = {m['id']: m for m in q8['modulos']}
    for part, value in LATIGUILLOS.items():
        mine = [w for w in a['conductores'].values() if w['pieza'] == part]
        assert mine and math.ceil(max(w['necesario_mm'] for w in mine) / 50) * 50 == value == modules[part]['longitud_cables_min_mm'], part
        assert a['latiguillos'][part]['pedir_min_mm'] == value
    assert {k: v['requisito_anterior_mm'] for k, v in a['latiguillos'].items() if v['requisito_anterior_mm']} == ANTES
    assert sorted(k for k, v in a['latiguillos'].items() if v['requisito_anterior_suficiente'] is False) == ['FAN', 'JDC']
    assert modules['FAN']['paso_de_cable_max_mm'] == 4 and modules['LED']['paso_de_cable_max_mm'] == 2.4
    # AWG22 bought by colour: the cuts summed, with half as much again.
    colours = {}
    for w in a['conductores'].values():
        if w['tipo'] == 'AWG22':
            colours[w['color']] = colours.get(w['color'], 0) + w['corte_mm']
    assert {k: v['total_mm'] for k, v in a['cable_awg22'].items()} == colours
    assert all(a['cable_awg22'][k]['comprar_m'] == math.ceil(v * 1.5 / 500) / 2 for k, v in colours.items())

    # Diode: its two legs reach between the entries of N12B and NVIN with 11 mm in each splice.
    p, q = c['empalmes']['N12B']['entrada_mm'], c['empalmes']['NVIN']['entrada_mm']
    span = sum(abs(u - v) for u, v in zip(p, q))
    assert span + 2 * 11 + 2 * 3 <= 2 * 25.4 and abs(a['diodo']['separacion_mm'] - span) < .06
    # Splices: inside their P11 zone and apart, with the Q8 envelope of their model.
    zones = {z['id']: z['zona_mm'] for z in p11['zonas_de_empalmes']}
    envelope = q8['alojamiento']['envolvente_empalmes_mm']
    models = {e['id']: e['modelo'] for e in q8['empalmes']}
    for k, v in a['empalmes'].items():
        q, zone = v['caja_mm'], zones[v['zona']]
        width, depth, _ = envelope[models[k]]
        assert zone[0] - .06 <= q[0] and q[2] <= zone[2] + .06 and zone[1] - .06 <= q[1] and q[3] <= zone[3] + .06, k
        # The analysis keeps the box to 0.1 mm.
        assert np.allclose(sorted([q[2] - q[0], q[3] - q[1]]), sorted([width, depth]), atol=.15), k
    # Room to bend at the tightest exits, worked out by hand above.
    for t, room in SITIO.items():
        got = a['sitio_para_doblar'][t]
        assert abs(got['libre_mm'] - room) < .06 and abs(got['necesario_mm'] - NECESARIO[t]) < .06 and room >= NECESARIO[t], t
    assert all(v['libre_mm'] >= v['necesario_mm'] for v in a['sitio_para_doblar'].values())
    # Fill of the busiest passage of each level and of the level changes, below the declared limit.
    assert all(v['ocupacion'] <= .4 for v in a['ocupacion']['bandeja'].values()) and all(v['ocupacion'] <= .4 for v in a['ocupacion']['pasos_entre_niveles'])

    # Documents: the drawing names every part, the cut list every lead and cut, the CSV every conductor.
    drawing = ET.fromstring((out / 'plano-recorridos.svg').read_text())
    texts = ' '.join(t.text or '' for t in drawing.iter('{http://www.w3.org/2000/svg}text'))
    assert all(k in texts for k in ('KREL', 'ADP', 'U5', 'F12', 'VSEN', 'BUTTON', 'JDC', 'FAN', 'LED:4'))
    listing = (out / 'lista-cortes.md').read_text()
    assert all('**%d cm o más**' % (v // 10) in listing for v in LATIGUILLOS.values())
    assert all('| %s |' % k in listing for k, w in a['conductores'].items() if w['tipo'] != 'propio')
    rows = list(csv.DictReader((out / 'lista-cortes.csv').read_text().splitlines()))
    assert [r['cable'] for r in rows] == sorted(a['conductores'])
    shopping = ROOT / 'outputs/electronica-modular-q8-20261013/lista-compra.md'
    assert not shopping.exists() or all('Cables de %d cm o más' % (v // 10) in shopping.read_text() for v in LATIGUILLOS.values())
    report = dict(revision='C3-P12', resultado='superado', conductores_contrastados=len(a['conductores']), latiguillos_contrastados=len(LATIGUILLOS),
                  salidas_contrastadas=len(SITIO), longitudes_exteriores_contrastadas=5, latiguillos_anteriores_insuficientes=['FAN', 'JDC'],
                  tipo_evidencia='recorridos y longitudes recalculados sobre la configuración, las rutas y la malla de M12; bornas supuestas', ensayos_fisicos=0)
    (out / 'verificacion-p12.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False))


def edit(work, change):
    path = work / CONFIG
    q = json.loads(path.read_text())
    change(q)
    path.write_text(json.dumps(q, ensure_ascii=False, indent=2) + '\n')


# case -> (change, start of the expected error, broken criterion or None)
CASOS = {
    'fuente_alterada': (lambda w: (w / 'data/alojamiento-modular-p11.json').write_text((w / 'data/alojamiento-modular-p11.json').read_text() + '\n'), 'Fuente cambiada', None),
    'fabricacion_liberada': (lambda w: edit(w, lambda q: q.update(fabricacion_liberada=True)), 'P12 referencias o permisos', None),
    'lectura_en_la_configuracion': (lambda w: edit(w, lambda q: q['medidas'].update(longitud_real_de_los_latiguillos_mm=300)), 'P12: lecturas', None),
    'empalme_fuera_de_su_zona': (lambda w: edit(w, lambda q: q['empalmes']['NGA'].update(entrada_mm=[40, 55.5, 38.0])), 'analisis fallido', 'empalme.NGA.dentro_de_la_zona'),
    'empalmes_solapados': (lambda w: edit(w, lambda q: q['empalmes']['NGB'].update(entrada_mm=[31, 70, 38.0])), 'analisis fallido', 'empalme.NGA.separado_de.NGB'),
    'empalme_contra_la_columna': (lambda w: edit(w, lambda q: q['empalmes']['N5'].update(entrada_mm=[100.5, 88, 19.0], hacia='-y')), 'analisis fallido', 'salida.@N5.sitio_para_doblar'),
    'borna_fuera_de_su_hueco': (lambda w: edit(w, lambda q: q['bornas']['KREL'].update(COM1=[70, 74.1, 17.4])), 'analisis fallido', 'borna.KREL:COM1.en_el_borde_de_su_hueco'),
    'adaptador_fuera_de_orden': (lambda w: edit(w, lambda q: q['bornas']['ADP'].update(D2=[43, 82.0, 42.8])), 'analisis fallido', 'borna.ADP:D2.orden_de_la_ficha'),
    'diodo_que_no_alcanza': (lambda w: edit(w, lambda q: q['empalmes']['NVIN'].update(entrada_mm=[31, 95.0, 54.8])), 'analisis fallido', 'diodo.alcanza_entre_sus_empalmes'),
    'puente_vertical_contra_la_tapa': (lambda w: edit(w, lambda q: q['conexion_vertical']['VSEN:S'].update(altura_sobre_el_modulo_mm=14)), 'analisis fallido', 'conexion_vertical.VSEN:S.bajo_la_tapa'),
    'sin_paso_entre_niveles': (lambda w: edit(w, lambda q: q['trazado'].update(paso_entre_niveles_min_mm=31)), 'analisis fallido', 'conductor.C06.tiene_recorrido'),
    'taladro_que_m12_no_tiene': (lambda w: edit(w, lambda q: q['salidas']['taladro_ventilador'].update(eje_mm=[116, 60, 15.5])), 'analisis fallido', 'salida.taladro_del_ventilador_en_m12'),
    'luz_por_el_taladro': (lambda w: edit(w, lambda q: q['exteriores']['LED:1'].update(salida='taladro_ventilador')), 'analisis fallido', 'exterior.LED:1.sale_por_el_taladro'),
    'latiguillo_distinto_de_la_lista': (lambda w: edit(w, lambda q: q['reglas'].update(reserva_para_conectar_mm=60)), 'analisis fallido', 'latiguillo.JDC.igual_a_la_lista_de_compra'),
    'puente_corto': (lambda w: edit(w, lambda q: q['reglas'].update(incertidumbre_por_extremo_mm=50)), 'analisis fallido', 'conductor.C42.puente_alcanza'),
    'ocupacion_excesiva': (lambda w: edit(w, lambda q: q['reglas'].update(ocupacion_maxima=0.1)), 'analisis fallido', 'ocupacion.superior.pasos_de_la_bandeja'),
}


def faults():
    results = []
    # The untouched copy must pass first: otherwise a rejection would prove nothing about the injected fault.
    for case in ('control', *CASOS):
        with tempfile.TemporaryDirectory(prefix='gtwind-p12-fallo-') as tmp:
            work = Path(tmp)
            with zipfile.ZipFile(ROOT / OUTPUT / ZIP) as z:
                z.extractall(work)
            out = work / OUTPUT
            record = out / 'registro-temporal.json'
            record.write_text('{"lectura":null,"prueba_temporal":true}\n')
            original = sha(record)
            if case != 'control':
                CASOS[case][0](work)
            r = subprocess.run([sys.executable, 'cad/arnes_modular_p12.py'], cwd=work, env=dict(os.environ, GTWIND_P12_ANIDADO='1'), capture_output=True, text=True)
            flow = json.loads((out / 'verificacion-flujo.json').read_text())
            assert sha(record) == original
            if case == 'control':
                assert r.returncode == 0 and flow['resultado'] == 'superado', r.stderr[-1500:]
                results.append(dict(caso=case, superado=True, registro_preservado=True))
                continue
            _, stage, criterion = CASOS[case]
            assert r.returncode != 0 and flow['resultado'] == 'fallido' and flow['error'].startswith(stage), (case, flow['error'][:300])
            for name in (ZIP, 'manifest.json', 'verificacion-p12.json', 'plano-recorridos.svg', 'lista-cortes.md', 'lista-cortes.csv'):
                assert not (out / name).exists(), (case, name)
            if criterion:
                got = json.loads((out / 'analisis-arnes.json').read_text())['criterios_no_cumplidos']
                assert criterion in got, (case, got)
            results.append(dict(caso=case, rechazado=True, etapa=stage, criterio=criterion, aprobaciones_eliminadas=True, registro_preservado=True))
    (ROOT / OUTPUT / 'verificacion-fallos.json').write_text(json.dumps(
        dict(revision='C3-P12', resultado='superado', pruebas_temporales=results), ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    faults() if '--fallos' in sys.argv else checks()
