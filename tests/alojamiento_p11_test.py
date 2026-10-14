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
          'ADP': ('superior', [74, 54, 26]), 'FMIST': ('superior', [70, 16, 16]), 'VSEN': ('superior', [32, 16, 16])}


def read(p):
    return json.loads((ROOT / p).read_text())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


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
    # Every vertex the cut created or moved lies on the cut box; the rest of the mesh is the original one.
    old = {tuple(np.round(v, 3)) for v in case.vertices}
    new = np.array([v for v in clean.vertices if tuple(np.round(v, 3)) not in old])
    assert len(new) and all(cut[k][0] - 1e-3 <= new[:, i].min() and new[:, i].max() <= cut[k][1] + 1e-3 for i, k in enumerate('xyz'))
    assert cut['z'][1] < 52 and c['caja']['cavidad_mm']['z'] == [4, 64] and a['cavidad_mm']['planta'] == [107, 116]
    catalog = read('outputs/c3-entrada-boquillas-20261007/catalogo.json')
    pinned = {p['archivo']: p['sha256'] for p in catalog['piezas']}
    assert all(sha(ROOT / M12 / (n + '.stl')) == pinned[n + '.stl'] for n in ('caja_control_seca', 'tapa_control', 'registro_caja'))

    # Plate: one solid for both levels, volume from its own drawing, hole count from the grid rule.
    p = c['placas']
    plate = trimesh.load(out / 'placa_bandeja.stl')
    (x0, x1), (y0, y1), t = p['contorno_mm']['x'], p['contorno_mm']['y'], p['espesor_mm']
    bores = a['placa']['taladros_de_rejilla'] + a['placa']['taladros_de_columna']
    volume = ((x1 - x0) * (y1 - y0) - sum((d - e0) * (e - b) for e0, b, d, e in p['muescas_mm']) - bores * np.pi * 1.7 ** 2) * t
    assert plate.is_watertight and abs(plate.volume - volume) < .002 * volume and bores == 159
    assert np.allclose(plate.bounds, [[x0, y0, 0], [x1, y1, t]]) and (out / 'placa_bandeja.step').stat().st_size > 10000
    assert x0 - 9 >= p['holgura_paredes_mm'] and y0 - 3 >= p['holgura_paredes_mm'] and 119 - y1 >= p['holgura_paredes_mm']

    # Heights by hand: floor, plate, spacer, module, clearance, next plate or lid.
    upper = 4 + 2.4 + 25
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
    # The tall slot of the upper level keeps clear of the four bosses that hang 8 mm under the hatch.
    adp = next(h for h in c['huecos'] if h['id'] == 'ADP')['cuerpo_mm']
    for x, y in ((41, 73.8), (99, 73.8), (41, 97.8), (99, 97.8)):
        assert not (adp[0] < x + 5.2 and x - 5.2 < adp[2] and adp[1] < y + 5.2 and y - 5.2 < adp[3])
    assert a['cavidad_mm']['resaltes_bajo_la_tapa_hasta_z'] == 56.0
    # Bodies of one level never overlap, and every Q8 module is either in a slot or declared outside.
    for h in c['huecos']:
        for o in c['huecos']:
            if h['id'] < o['id'] and h['nivel'] == o['nivel']:
                a0, b0, d0, e0 = h['cuerpo_mm']
                a1, b1, d1, e1 = o['cuerpo_mm']
                assert not (a0 < d1 and a1 < d0 and b0 < e1 and b1 < e0), (h['id'], o['id'])
    assert set(HUECOS) | set(c['sin_hueco']) == {m['id'] for m in q8['modulos']} and not set(HUECOS) & set(c['sin_hueco'])
    # Without the cut both plates and five slots run into the C3-E1 internals of the box.
    clashes = a['hallazgo_caja_sin_vaciar']
    assert {f.get('placa') for f in clashes} >= {'inferior', 'superior'} and sum('hueco' in f for f in clashes) >= 3
    assert set(c['caja']['piezas_m12_que_no_se_montan']) == {'bandeja_fusibles', 'soporte_nano_desmontable'}

    drawing = ET.fromstring((out / 'plano-alojamiento.svg').read_text())
    texts = [t.text for t in drawing.iter('{http://www.w3.org/2000/svg}text')]
    assert all(k in texts for k in HUECOS) and all('máx. %g × %g × %g' % tuple(v[1]) in texts for v in HUECOS.values())
    # The Q8 delivery is not part of this package: its shopping list is contrasted where it exists.
    listing = ROOT / 'outputs/electronica-modular-q8-20261013/lista-compra.md'
    assert not listing.exists() or all('No mayor de %d × %d × %d mm' % tuple(v[1]) in listing.read_text() for v in HUECOS.values())
    report = dict(revision='C3-P11', resultado='superado', huecos_contrastados=len(HUECOS), volumen_retirado_cm3=round(removed / 1000, 2),
                  taladros_por_placa=bores, margen_minimo_de_altura_mm=0.0, hallazgos_caja_sin_vaciar=len(clashes),
                  tipo_evidencia='geometría exportada y cuentas independientes; medidas de módulos supuestas', ensayos_fisicos=0)
    (out / 'verificacion-p11.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False))


def edit(work, change):
    path = work / CONFIG
    q = json.loads(path.read_text())
    change(q)
    path.write_text(json.dumps(q, ensure_ascii=False, indent=2) + '\n')


def slot(q, name):
    return next(h for h in q['huecos'] if h['id'] == name)


# case -> (change, start of the expected error, broken criterion or None)
CASOS = {
    'fuente_alterada': (lambda w: (w / 'data/electronica-modular-q8.json').write_text((w / 'data/electronica-modular-q8.json').read_text() + '\n'), 'Fuente cambiada', None),
    'fabricacion_liberada': (lambda w: edit(w, lambda q: q.update(fabricacion_liberada=True)), 'P11 referencias o permisos', None),
    'lectura_en_la_configuracion': (lambda w: edit(w, lambda q: q['medidas'].update(altura_modulo_reles_mm=19.5)), 'P11: lecturas', None),
    'columnas_cortas': (lambda w: edit(w, lambda q: q['placas']['columnas'].update(longitud_mm=20)), 'analisis fallido', 'hueco.KREL.altura'),
    'caja_sin_vaciar_del_todo': (lambda w: edit(w, lambda q: q['caja']['vaciado_mm'].update(z=[12, 47])), 'analisis fallido', 'placa.inferior.sin_interferencia'),
    'placa_contra_los_resaltes': (lambda w: edit(w, lambda q: q['placas'].update(muescas_mm=q['placas']['muescas_mm'][1:])), 'analisis fallido', 'placa.inferior.baja_desde_arriba_con_holgura'),
    'adaptador_bajo_el_registro': (lambda w: edit(w, lambda q: slot(q, 'ADP').update(cuerpo_mm=[32, 15, 106, 69])), 'analisis fallido', 'hueco.ADP.bajo_la_tapa'),
    'huecos_solapados': (lambda w: edit(w, lambda q: slot(q, 'U5').update(cuerpo_mm=[22, 80, 72, 109])), 'analisis fallido', 'hueco.U5.separado_de.KREL'),
    'hueco_distinto_de_la_lista_de_compra': (lambda w: edit(w, lambda q: slot(q, 'VSEN').update(cuerpo_mm=[90, 84, 106, 110])), 'analisis fallido', 'hueco.VSEN.planta_igual_a_la_medida_maxima'),
    'columna_dentro_de_un_modulo': (lambda w: edit(w, lambda q: q['placas']['columnas'].update(posiciones_mm=[[15, 76], [15, 104], [84, 10], [60, 40]])), 'analisis fallido', 'hueco.KREL.libre_de_columnas'),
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
            for name in (ZIP, 'manifest.json', 'verificacion-p11.json', 'caja_control_modular.stl', 'placa_bandeja.step', 'plano-alojamiento.svg'):
                assert not (out / name).exists(), (case, name)
            if criterion:
                assert criterion in json.loads((out / 'analisis-alojamiento.json').read_text())['criterios_no_cumplidos'], case
            results.append(dict(caso=case, rechazado=True, etapa=stage, criterio=criterion, aprobaciones_eliminadas=True, registro_preservado=True))
    (ROOT / OUTPUT / 'verificacion-fallos.json').write_text(json.dumps(
        dict(revision='C3-P11', resultado='superado', pruebas_temporales=results), ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    faults() if '--fallos' in sys.argv else checks()
