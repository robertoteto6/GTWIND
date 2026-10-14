"""P11: housing figures recomputed apart from the flow, exported geometry, and fault injection in temporary copies."""
import hashlib
import json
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
OUTPUT = Path('outputs/alojamiento-modular-p11-20261014')
ZIP = 'alojamiento-modular-c3-p11.zip'
CONFIG = 'data/alojamiento-modular-p11.json'
M12 = 'outputs/c3-entrada-boquillas-20261007/3d/'
# Stated here, apart from the configuration: where each module goes and the size the shopping list gives it.
HUECOS = {'KREL': ('inferior', [80, 57, 21]), 'F12': ('inferior', [70, 16, 16]), 'U5': ('inferior', [50, 29, 16]),
          'ADP': ('superior', [74, 54, 26]), 'VSEN': ('superior', [32, 16, 16])}
# Panel parts: axis (x, z) in box coordinates, hole of M12, largest body, largest depth from the outer face, panel clamped.
MANDOS = {'BUTTON': ((51, 47), 16.2, 22, 38, 6.2), 'POT': ((99, 52), 8.3, 16.5, 30, 3.0), 'JDC': ((99, 32), 8.3, 13, 30, 3.0)}
PASOS = {'POT': 19, 'JDC': 16}
EMPALMES = {'empalmes_inferior': ['N12A', 'NENT', 'N5'], 'empalmes_superior': ['NGA', 'NGB', 'NGL', 'NLED', 'N12B', 'NVIN']}
# The four bosses that hang 8 mm under the hatch of the lid, as squares around these centres.
RESALTES, MEDIO_RESALTE = ((41, 73.8), (99, 73.8), (41, 97.8), (99, 97.8)), 5.2
PLACAS = ('inferior', 'superior')


def read(p):
    return json.loads((ROOT / p).read_text())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def along_y(mesh, x, z):
    """Sorted y where the line through (x, z) crosses a closed mesh: an independent look at the walls."""
    t = mesh.triangles
    a, e0, e1 = t[:, 0], t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    den = e0[:, 0] * e1[:, 2] - e1[:, 0] * e0[:, 2]
    ok = np.abs(den) > 1e-12
    dn = np.where(ok, den, 1)
    dx, dz = x + 1.7e-4 - a[:, 0], z + 2.3e-4 - a[:, 2]
    u, w = (dx * e1[:, 2] - e1[:, 0] * dz) / dn, (e0[:, 0] * dz - dx * e0[:, 2]) / dn
    hit = ok & (u >= 0) & (w >= 0) & (u + w <= 1)
    return np.sort(a[hit, 1] + u[hit] * e0[hit, 1] + w[hit] * e1[hit, 1])


def checks():
    c, a, out = read(CONFIG), read(OUTPUT / 'analisis-alojamiento.json'), ROOT / OUTPUT
    q8 = read('data/electronica-modular-q8.json')
    assert a['resultado'] == 'superado' and not a['criterios_no_cumplidos']
    assert c['sustituye_montaje'] is False and c['fabricacion_liberada'] is False and c['niebla_habilitada'] is False

    # Derived box: same envelope and outside, less material inside, closed; M12 meshes untouched.
    case, clean = trimesh.load(ROOT / M12 / 'caja_control_seca.stl'), trimesh.load(out / 'caja_control_modular.stl')
    assert clean.is_watertight and np.allclose(case.bounds, clean.bounds) and np.allclose(case.bounds[1], [130, 122, 64])
    removed = case.volume - clean.volume
    assert 15000 < removed < 30000 and abs(removed / 1000 - a['caja']['volumen_retirado_cm3']) < .01
    cut = c['caja']['vaciado_mm']
    # Every vertex the cuts created or moved lies on the cut box or on one of the two bores of the front
    # wall; the rest of the mesh is the original one.
    old = {tuple(np.round(v, 3)) for v in case.vertices}
    new = np.array([v for v in clean.vertices if tuple(np.round(v, 3)) not in old])
    in_void = np.all([(cut[k][0] - 1e-3 <= new[:, i]) & (new[:, i] <= cut[k][1] + 1e-3) for i, k in enumerate('xyz')], 0)
    on_bore = np.any([(np.hypot(new[:, 0] - MANDOS[k][0][0], new[:, 2] - MANDOS[k][0][1]) <= d / 2 + 1e-3) & (new[:, 1] <= 3.6) for k, d in PASOS.items()], 0)
    assert len(new) and (in_void | on_bore).all() and on_bore.any()
    assert a['caja']['pasos_en_la_pared_frontal'] == PASOS
    assert cut['z'][1] < 52 and c['caja']['cavidad_mm']['z'] == [4, 64] and a['cavidad_mm']['planta'] == [107, 116]
    catalog = read('outputs/c3-entrada-boquillas-20261007/catalogo.json')
    pinned = {p['archivo']: p['sha256'] for p in catalog['piezas']}
    assert all(sha(ROOT / M12 / (n + '.stl')) == pinned[n + '.stl'] for n in ('caja_control_seca', 'tapa_control', 'registro_caja', 'base_2_1'))

    # Front wall of the base and of the box, read here on the M12 meshes: 3 + 0.2 + 3 mm, with the three holes
    # of M12 through both, and the two bores of the derived box around the jack and the potentiometer.
    wall = trimesh.load(ROOT / M12 / 'base_2_1.stl')
    place = {i['id']: np.array(i['stl_a_mundo_mm'])[:3, 3] for i in catalog['instancias']}
    wall.apply_translation(place['base_2_1'] - place['caja_control_seca'])
    assert np.allclose(along_y(wall, 70, 20)[:2], [-3.2, -0.2], atol=.01) and np.allclose(along_y(case, 70, 20)[:2], [0, 3], atol=.01)
    front = a['frente_de_mandos']
    assert front['dos_paredes_mm'] == 6.2 and set(front['mandos']) == set(MANDOS)
    panel = {m['id']: m['montaje_en_panel'] for m in q8['modulos'] if 'montaje_en_panel' in m}
    assert set(panel) == set(MANDOS)
    for name, ((x, z), hole, body, depth, clamp) in MANDOS.items():
        got = front['mandos'][name]
        assert (got['eje_mm'], got['taladro_mm'], got['cuerpo_diametro_max_mm'], got['fondo_max_mm'], got['panel_mm']) == ([x, z], hole, body, depth, clamp), name
        assert (panel[name]['taladro_mm'], panel[name]['cuerpo_diametro_max_mm'], panel[name]['fondo_max_mm'], panel[name]['panel_mm']) == (hole, body, depth, clamp), name
        for mesh, lo, hi in ((wall, -3.2, -0.2), (case, 0, 3)):
            inside = [along_y(mesh, x + (hole / 2 - .4) * np.cos(v), z + (hole / 2 - .4) * np.sin(v)) for v in np.linspace(0, 6.2, 16)]
            outside = [along_y(mesh, x + (hole / 2 + .6) * np.cos(v), z + (hole / 2 + .6) * np.sin(v)) for v in np.linspace(0, 6.2, 16)]
            assert not any(len(s) and s[0] < hi - .1 for s in inside) and all(len(s) and abs(s[0] - lo) < .01 for s in outside), name
        assert clamp == (3.0 if name in PASOS else 6.2) and got['paso_en_caja_mm'] == PASOS.get(name)
        if name in PASOS:
            bore = PASOS[name]
            assert bore >= body + 2
            gone = [along_y(clean, x + (bore / 2 - .4) * np.cos(v), z + (bore / 2 - .4) * np.sin(v)) for v in np.linspace(0, 6.2, 16)]
            kept = [along_y(clean, x + (bore / 2 + .7) * np.cos(v), z + (bore / 2 + .7) * np.sin(v)) for v in np.linspace(0, 6.2, 16)]
            assert not any(len(s) and s[0] < 2.9 for s in gone) and all(len(s) and abs(s[0]) < .01 for s in kept), name
        # Body reserved behind the inner face, as deep as the purchase limit leaves from the outer face.
        assert got['reserva_y_mm'] == [3.0, round(depth - 3.2, 2)] and got['reserva_z_mm'] == [z - body / 2, z + body / 2]
    assert 52 - 32 - (19 + 16) / 2 >= 2 and 64 - (52 + 19 / 2) >= 2
    # No module, cable margin or splice zone within the body of a panel part plus 1.5 mm, by hand.
    upper = 4 + 2.4 + 25
    for name, ((x, z), _, body, depth, _) in MANDOS.items():
        for h in c['huecos']:
            level, size = HUECOS[h['id']]
            base = (6.4 if level == 'inferior' else upper + 2.4) + (3 if h['sobre_separadores'] else 0)
            for q in [h['cuerpo_mm']] + h['cables_mm']:
                apart = np.hypot(x - min(max(x, q[0]), q[2]), z - min(max(z, base), base + size[2]))
                assert q[1] >= depth - 3.2 + 1.5 or apart >= body / 2 + 1.5, (name, h['id'])
        for zone in c['zonas_de_empalmes']:
            q, low = zone['zona_mm'], 6.4 if zone['nivel'] == 'inferior' else upper + 2.4
            assert q[1] >= depth - 3.2 + 1.5 or np.hypot(x - min(max(x, q[0]), q[2]), z - min(max(z, low), low + 24)) >= body / 2 + 1.5, (name, zone['id'])
    # The lower plate lies under where the three bodies will be: the tray goes in before them.
    assert a['montaje'] == {'orden': ['bandeja', 'mandos'], 'la_bandeja_pasa_con_los_mandos_montados': False}

    # Plates: one outline, grid and columns for both; the upper one adds the jack notch and the adapter holes.
    p = c['placas']
    (x0, x1), (y0, y1), t = p['contorno_mm']['x'], p['contorno_mm']['y'], p['espesor_mm']
    extra = {'inferior': 0, 'superior': (110 - 89) * (30 - 4) - (110 - 106.5) * (15.5 - 4)}
    counted = {}
    for level in PLACAS:
        plate, got = trimesh.load(out / ('placa_%s.stl' % level)), a['placas'][level]
        bores = got['taladros_de_rejilla'] + got['taladros_de_columna'] + len(got['taladros_de_modulo'])
        volume = ((x1 - x0) * (y1 - y0) - sum((d - e0) * (e - b) for e0, b, d, e in p['muescas_mm']) - extra[level] - bores * np.pi * 1.7 ** 2) * t
        assert plate.is_watertight and abs(plate.volume - volume) < .002 * volume, level
        assert np.allclose(plate.bounds, [[x0, y0, 0], [x1, y1, t]]) and (out / ('placa_%s.step' % level)).stat().st_size > 10000
        counted[level] = bores
    assert counted == {'inferior': 161, 'superior': 150} and a['placas']['inferior']['taladros_de_modulo'] == []
    assert x0 - 9 >= p['holgura_paredes_mm'] and y0 - 3 >= p['holgura_paredes_mm'] and 119 - y1 >= p['holgura_paredes_mm']
    # Adapter holes from its data sheet: a 70 x 50.5 board centred in its slot, long side along y, USB end first.
    adp = next(h for h in c['huecos'] if h['id'] == 'ADP')['cuerpo_mm']
    assert adp[3] - adp[1] == 74 and adp[2] - adp[0] == 54
    xa, ya = adp[0] + (54 - 50.5) / 2, adp[1] + (74 - 70) / 2
    expected = sorted([round(xa + v, 3), round(ya + u, 3)] for u, v in ((3.6, 4.7), (3.6, 45.8), (66.3, 4.7), (66.3, 45.8)))
    assert sorted(a['placas']['superior']['taladros_de_modulo']) == expected
    assert read('data/fichas-modular-q8.json')['adaptador']['contorno_mm'] == [70.0, 50.5]

    # Heights by hand: floor, plate, spacer, module, clearance, next plate or lid.
    assert a['niveles_z_mm'] == {'inferior': [4.0, 6.4], 'superior': [upper, upper + 2.4]}
    limits = {m['id']: m['medidas_maximas_mm'] for m in q8['modulos'] if m.get('medidas_maximas_mm')}
    assert limits == {k: v[1] for k, v in HUECOS.items()} and set(a['huecos']) == set(HUECOS)
    for name, (level, size) in HUECOS.items():
        slot = a['huecos'][name]
        spacer = 3 if name in ('KREL', 'ADP') else 0
        base = (6.4 if level == 'inferior' else upper + 2.4) + spacer
        room = (upper - 1.0 if level == 'inferior' else 64 - 1.2) - base
        assert slot['nivel'] == level and slot['planta_mm'] == size[:2] and abs(slot['base_z_mm'] - base) < 1e-9, name
        assert abs(slot['altura_disponible_mm'] - room) < 1e-9 and size[2] <= room + 1e-9, name
        assert base + size[2] < (56 if level == 'superior' and name != 'ADP' else 64), name
    assert min(s['margen_de_altura_mm'] for s in a['huecos'].values()) == 0.0
    # Only the Nano reaches above the bosses under the hatch: its band passes between the two pairs, and the
    # terminal blocks at both sides stay below them.
    band, low = a['huecos']['ADP']['perfil']['banda_alta_x_mm'], a['huecos']['ADP']['perfil']['altura_lateral_max_mm']
    assert adp[0] < band[0] < band[1] < adp[2] and band[1] - band[0] >= 18 + 4
    for x, y in RESALTES:
        assert not (band[0] - 1.5 < x + MEDIO_RESALTE and x - MEDIO_RESALTE < band[1] + 1.5), (x, y)
    assert a['huecos']['ADP']['base_z_mm'] + low + 1 <= 56 and a['cavidad_mm']['resaltes_bajo_la_tapa_hasta_z'] == 56.0
    assert next(m for m in q8['modulos'] if m['id'] == 'ADP')['altura_lateral_max_mm'] == low == 15
    # Bodies of one level never overlap, and every Q8 module is either in a slot or declared outside.
    for h in c['huecos']:
        for o in c['huecos']:
            if h['id'] < o['id'] and h['nivel'] == o['nivel']:
                a0, b0, d0, e0 = h['cuerpo_mm']
                a1, b1, d1, e1 = o['cuerpo_mm']
                assert not (a0 < d1 and a1 < d0 and b0 < e1 and b1 < e0), (h['id'], o['id'])
    assert set(HUECOS) | set(c['sin_hueco']) == {m['id'] for m in q8['modulos']} and not set(HUECOS) & set(c['sin_hueco'])
    # Without the cut both plates and the two slots at the front of the lower level run into the C3-E1 internals of the box.
    clashes = a['hallazgo_caja_sin_vaciar']
    assert {f.get('placa') for f in clashes} >= {'inferior', 'superior'} and {f.get('hueco') for f in clashes} >= {'KREL', 'F12'}
    assert set(c['caja']['piezas_m12_que_no_se_montan']) == {'bandeja_fusibles', 'soporte_nano_desmontable'}

    # Splices: every dry one of Q8 in a zone, and each zone long enough for them stacked flat, counted by hand.
    wago = {'221-412': 13.1, '221-413': 18.8, '221-415': 29.9}
    model = {e['id']: e['modelo'] for e in q8['empalmes']}
    dry = {e['id'] for e in q8['empalmes'] if e.get('fase', 'seca') == 'seca'}
    assert {z['id']: z['empalmes'] for z in c['zonas_de_empalmes']} == EMPALMES and {s for v in EMPALMES.values() for s in v} == dry
    assert set(c['empalmes_fuera']) == set(model) - dry == {'NMIST'}
    for zone in c['zonas_de_empalmes']:
        q, got = zone['zona_mm'], a['zonas'][zone['id']]
        length, across = (q[2] - q[0], q[3] - q[1]) if zone['eje_largo'] == 'x' else (q[3] - q[1], q[2] - q[0])
        layers = int((24 if zone['nivel'] == 'inferior' else 29) // 8.5)
        assert across >= 18.6 and got['capas'] == layers and got['pilas_usadas'] <= got['pilas_disponibles'] == layers * int(across // 19)
        assert sum(wago[model[s]] + 1 for s in zone['empalmes']) <= length * got['pilas_disponibles'] and max(wago[model[s]] for s in zone['empalmes']) < length

    drawing = ET.fromstring((out / 'plano-alojamiento.svg').read_text())
    texts = [t.text for t in drawing.iter('{http://www.w3.org/2000/svg}text')]
    assert all(k in texts for k in list(HUECOS) + list(MANDOS)) and all('máx. %g × %g × %g' % tuple(v[1]) in texts for v in HUECOS.values())
    # The Q8 delivery is not part of this package: its shopping list is contrasted where it exists.
    listing = ROOT / 'outputs/electronica-modular-q8-20261013/lista-compra.md'
    assert not listing.exists() or all('No mayor de %d × %d × %d mm' % tuple(v[1]) in listing.read_text() for v in HUECOS.values())
    assert not listing.exists() or listing.read_text().count('de fondo como máximo') == len(MANDOS)
    report = dict(revision='C3-P11', resultado='superado', huecos_contrastados=len(HUECOS), mandos_contrastados=len(MANDOS),
                  empalmes_contrastados=len(dry), volumen_retirado_cm3=round(removed / 1000, 2), taladros_por_placa=counted,
                  margen_minimo_de_altura_mm=0.0, hallazgos_caja_sin_vaciar=len(clashes),
                  tipo_evidencia='geometría exportada, mallas M12 y cuentas independientes; medidas de módulos y de mandos supuestas', ensayos_fisicos=0)
    (out / 'verificacion-p11.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False))


def edit(work, change):
    path = work / CONFIG
    q = json.loads(path.read_text())
    change(q)
    path.write_text(json.dumps(q, ensure_ascii=False, indent=2) + '\n')


def slot(q, name):
    return next(h for h in q['huecos'] if h['id'] == name)


def part(q, name):
    return next(m for m in q['frente_de_mandos']['mandos'] if m['id'] == name)


# case -> (change, start of the expected error, broken criterion or None)
CASOS = {
    'fuente_alterada': (lambda w: (w / 'data/electronica-modular-q8.json').write_text((w / 'data/electronica-modular-q8.json').read_text() + '\n'), 'Fuente cambiada', None),
    'fabricacion_liberada': (lambda w: edit(w, lambda q: q.update(fabricacion_liberada=True)), 'P11 referencias o permisos', None),
    'lectura_en_la_configuracion': (lambda w: edit(w, lambda q: q['medidas'].update(altura_modulo_reles_mm=19.5)), 'P11: lecturas', None),
    'columnas_cortas': (lambda w: edit(w, lambda q: q['placas']['columnas'].update(longitud_mm=20)), 'analisis fallido', 'hueco.KREL.altura'),
    'caja_sin_vaciar_del_todo': (lambda w: edit(w, lambda q: q['caja']['vaciado_mm'].update(z=[12, 47])), 'analisis fallido', 'placa.inferior.sin_interferencia'),
    'placa_contra_los_postes': (lambda w: edit(w, lambda q: q['placas'].update(muescas_mm=q['placas']['muescas_mm'][1:])), 'analisis fallido', 'placa.inferior.baja_desde_arriba_con_holgura'),
    'nano_bajo_un_resalte': (lambda w: edit(w, lambda q: slot(q, 'ADP')['perfil'].update(banda_alta_x_mm=[58, 95])), 'analisis fallido', 'hueco.ADP.bajo_la_tapa'),
    'bornas_altas_bajo_los_resaltes': (lambda w: edit(w, lambda q: slot(q, 'ADP')['perfil'].update(altura_lateral_max_mm=20)), 'analisis fallido', 'hueco.ADP.bajo_la_tapa'),
    'huecos_solapados': (lambda w: edit(w, lambda q: slot(q, 'U5').update(cuerpo_mm=[22, 80, 72, 109])), 'analisis fallido', 'hueco.U5.separado_de.KREL'),
    'hueco_distinto_de_la_lista_de_compra': (lambda w: edit(w, lambda q: slot(q, 'VSEN').update(cuerpo_mm=[20, 5, 36, 31])), 'analisis fallido', 'hueco.VSEN.planta_igual_a_la_medida_maxima'),
    'columna_dentro_de_un_modulo': (lambda w: edit(w, lambda q: q['placas']['columnas'].update(posiciones_mm=[[15, 20], [15, 105], [84, 10], [60, 40]])), 'analisis fallido', 'hueco.KREL.libre_de_columnas'),
    'adaptador_contra_el_pulsador': (lambda w: edit(w, lambda q: slot(q, 'ADP').update(cuerpo_mm=[43, 30, 97, 104], cables_mm=[[32, 30, 43, 104], [97, 30, 108, 104]])), 'analisis fallido', 'mando.BUTTON.libre_de_huecos.ADP'),
    'placa_superior_sin_muesca_del_jack': (lambda w: edit(w, lambda q: q['placas']['superior'].update(muescas_mm=[])), 'analisis fallido', 'mando.JDC.libre_de_placas'),
    'paso_del_potenciometro_estrecho': (lambda w: edit(w, lambda q: part(q, 'POT').update(paso_en_caja_mm=17)), 'analisis fallido', 'mando.POT.paso_mayor_que_el_cuerpo'),
    'potenciometro_grande_junto_al_poste': (lambda w: edit(w, lambda q: part(q, 'POT').update(cuerpo_diametro_max_mm=18.5, paso_en_caja_mm=21)), 'analisis fallido', 'mando.POT.cuerpo_libre_de_caja_y_tapa'),
    'mando_distinto_de_la_lista_de_compra': (lambda w: edit(w, lambda q: part(q, 'JDC').update(fondo_max_mm=24)), 'analisis fallido', 'mando.JDC.igual_a_la_lista_de_compra'),
    'taladro_que_m12_no_tiene': (lambda w: edit(w, lambda q: part(q, 'JDC').update(eje_mm=[80, 32])), 'analisis fallido', 'mando.JDC.taladro_de_m12_en_la_base'),
    'empalme_sin_zona': (lambda w: edit(w, lambda q: q['zonas_de_empalmes'][0]['empalmes'].remove('N5')), 'analisis fallido', 'zonas.cada_empalme_seco_en_una_zona'),
    'empalmes_que_no_caben': (lambda w: edit(w, lambda q: (q['zonas_de_empalmes'][0]['empalmes'].remove('N5'), q['zonas_de_empalmes'][1]['empalmes'].extend(['N5']),
                                                           q['zonas_de_empalmes'][1].update(zona_mm=[11, 39, 31, 90]))), 'analisis fallido', 'zona.empalmes_superior.empalmes_caben_apilados'),
}


def faults():
    results = []
    # The untouched copy must pass first: otherwise a rejection would prove nothing about the injected fault.
    for case in ('control', *CASOS):
        with tempfile.TemporaryDirectory(prefix='gtwind-p11-fallo-') as tmp:
            work = Path(tmp)
            with zipfile.ZipFile(ROOT / OUTPUT / ZIP) as z:
                z.extractall(work)
            out = work / OUTPUT
            record = out / 'registro-temporal.json'
            record.write_text('{"lectura":null,"prueba_temporal":true}\n')
            original = sha(record)
            if case != 'control':
                CASOS[case][0](work)
            r = subprocess.run([sys.executable, 'cad/alojamiento_modular_p11.py'], cwd=work, env=dict(os.environ, GTWIND_P11_ANIDADO='1'), capture_output=True, text=True)
            flow = json.loads((out / 'verificacion-flujo.json').read_text())
            assert sha(record) == original
            if case == 'control':
                assert r.returncode == 0 and flow['resultado'] == 'superado', r.stderr[-1500:]
                results.append(dict(caso=case, superado=True, registro_preservado=True))
                continue
            _, stage, criterion = CASOS[case]
            assert r.returncode != 0 and flow['resultado'] == 'fallido' and flow['error'].startswith(stage), (case, flow['error'][:300])
            for name in (ZIP, 'manifest.json', 'verificacion-p11.json', 'caja_control_modular.stl', 'placa_inferior.step', 'placa_superior.step', 'plano-alojamiento.svg'):
                assert not (out / name).exists(), (case, name)
            if criterion:
                assert criterion in json.loads((out / 'analisis-alojamiento.json').read_text())['criterios_no_cumplidos'], (case, json.loads((out / 'analisis-alojamiento.json').read_text())['criterios_no_cumplidos'])
            results.append(dict(caso=case, rechazado=True, etapa=stage, criterio=criterion, aprobaciones_eliminadas=True, registro_preservado=True))
    (ROOT / OUTPUT / 'verificacion-fallos.json').write_text(json.dumps(
        dict(revision='C3-P11', resultado='superado', pruebas_temporales=results), ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    faults() if '--fallos' in sys.argv else checks()
