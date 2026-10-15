"""Independent checks on P15 exports and fail-closed delivery faults in temporary copies."""
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

import cadquery as cq
import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
CONFIG = 'data/entrada-celdas-p15.json'
OUTPUT = 'outputs/entrada-celdas-p15-20261015'
ZIP = 'entrada-celdas-c3-p15.zip'


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def step(name):
    s = cq.importers.importStep(str(ROOT / OUTPUT / (name + '.step'))).val()
    assert s.isValid() and len(s.Solids()) == 1, name
    return s


def material(solid, size, start):
    probe = cq.Solid.makeBox(*size, cq.Vector(*start))
    return solid.intersect(probe).Volume() / probe.Volume()


def checks():
    out = ROOT / OUTPUT
    r = read(out / 'verificacion-entrada.json')
    c = read(ROOT / CONFIG)
    assert r['resultado'] == 'superado' and r['niebla'] == 'OFF' and r['ensayos_fisicos'] == 0
    assert all(c[k] is False for k in ('fabricacion_liberada', 'niebla_habilitada', 'sustituye_montaje'))
    assert all(v is None for v in c['medidas'].values())
    # Exports reload as single solids inside the inlet end; only the needles enter the chamber.
    expected = dict(entrada_frontal_1=[[0, 0, 90], [25, 120, 200]], entrada_frontal_2=[[0, 120, 90], [25, 240, 200]],
                    tapa_frontal_1=[[0, 0, 191], [25, 120, 210]], tapa_frontal_2=[[0, 120, 191], [25, 240, 210]])
    for name, bb in expected.items():
        mesh = trimesh.load(out / (name + '.stl'))
        s = step(name)
        assert mesh.is_volume and len(mesh.split()) == 1 and abs(mesh.volume / s.Volume() - 1) < .002, name
        assert np.allclose(mesh.bounds, bb, atol=.01), (name, mesh.bounds)
    pitch, centre = c['panal']['paso_y_mm'], c['panal']['centro_y_mm']
    for cart in c['cartuchos']:
        cy = centre + pitch * cart['columna']
        mesh = trimesh.load(out / (cart['id'] + '.stl'))
        assert mesh.is_volume and len(mesh.split()) == 1
        assert np.allclose(mesh.bounds, [[1, cy - 4.35, 85], [25, cy + 4.35, 199.8]], atol=.01), (cart['id'], mesh.bounds)
    # Needle tips against A14 CELDA, read from the needle exports themselves.
    celda = next(v for v in read(ROOT / 'data/peine-trazas-a14.json')['variantes'] if v['id'] == 'CELDA')
    for s in celda['salidas']:
        mesh = trimesh.load(out / ('aguja_' + s['ramal'] + '.stl'))
        (x0, y0, z0), (x1, y1, z1) = mesh.bounds
        assert abs(x1 - celda['punta_x_mm']) < .01 and abs(y1 - y0 - 2.5) < .02
        assert math.hypot((y0 + y1) / 2 - s['y_mm'], (z0 + z1) / 2 - s['z_mm']) <= 2.0, s['ramal']
    # Honeycomb: an ordinary cell is open over the whole depth; the slot is empty; its side walls are solid.
    halves = {1: step('entrada_frontal_1'), 2: step('entrada_frontal_2')}
    for k, j in ((-5, 5), (4, 0), (10, 10), (-10, 3)):
        cy, z = centre + pitch * k, 93 + 9.45 * j
        assert material(halves[1 if cy < 120 else 2], (24, 8.5, 8.1), (1, cy - 4.25, z + .1)) < 1e-9, (k, j)
    for half in halves.values():
        assert material(half, (24, 8.8, 100), (1, 115.6, 95)) < 1e-9
    for cy in (centre - 7 * pitch, centre + 7 * pitch):
        h = halves[1 if cy < 120 else 2]
        for side in (-1, 1):
            y = cy + side * 4.5 + (0 if side > 0 else -.8)
            assert material(h, (22, .8, 7.9), (2, y, 132.4)) > .999, cy
    # Lid blocks: the four top cells that carry a screw are solid.
    for k in c['tapa']['columnas_bloque']:
        cy = centre + pitch * k
        assert material(halves[1 if cy < 120 else 2], (4, 3, 2), (14, cy - 1.5, 189)) > .999, k
    # Each bore admits a 0.6 mm wire from the foot to the needle row, and its blade keeps material around it.
    report = read(out / 'reparto-caudal.json')
    for n in r['agujas']:
        cart = step(n['cartucho'])
        wire = cq.Solid.makeCylinder(.3, n['z_mm'] - 96, cq.Vector(n['x_mm'], n['y_lamina_mm'], 96))
        assert cart.intersect(wire).Volume() < 1e-9, n['ramal']
        d = report['taladros_mm'][n['ramal']]
        assert 1.0 <= d <= 2.4 and (4 - d) / 2 >= .8 - 1e-9
        assert material(cart, (.6, .4, 20), (n['x_mm'] - .3, n['y_lamina_mm'] + d / 2 + .1, 100)) > .999, n['ramal']
    # Front floor tiles: opening widened to 22 mm, mast tube passes closed.
    floor = step('suelo_camara_1_1')
    assert material(floor, (21.6, 90, 3.6), (2.2, 20, 86.2)) < 1e-9
    assert material(floor, (1.6, 90, 3.6), (.2, 20, 86.2)) > .999 and material(floor, (1, 90, 3.6), (24.2, 20, 86.2)) > .999
    for y in (50, 129.5):
        assert material(floor if y < 120 else step('suelo_camara_1_2'), (2, 2, 3.6), (37, y - 1, 86.2)) > .999, y
    # Dry network: balanced within 5 % at K2 and robust to ±0.1 mm bores.
    k2 = next(e for e in report['escenarios'] if e['perdidas'] == 'K2')
    assert k2['ratio_max_min'] < 1.05 and report['sensibilidad_taladros']['peor_reparto']['ratio'] <= 1.25
    assert report['presion_disponible_medida_pa'] is None and report['k_calibrados'] is False
    assert r['encaje']['interferencias'] == [] and r['encaje']['pares_comprobados'] > 3000
    assert len(r['mantenimiento']) == 5 and max(m['interferencia_max_mm3'] for m in r['mantenimiento']) <= .02
    assert len(r['tuercas']) == 8 and min(t['material_alrededor'] for t in r['tuercas']) >= .9
    assert r['piezas_en_camara'] == [f'aguja_T{i}' for i in range(1, 6)]
    assert all(sha(ROOT / f['ruta']) == f['sha256'] for f in c['fuentes'])
    print(json.dumps(dict(revision='C3-P15', resultado='superado', piezas=len(r['piezas_impresas_candidatas']), agujas=5,
        evidencia='Exportaciones recargadas y sondas independientes; cero ensayos físicos'), ensure_ascii=False))


def faults():
    def route(name, lane):
        def change(c):
            pts = c['tubos']['rutas'][name]
            for p in pts[3:]:
                p[0] = lane
        return change

    def drop_patch(c):
        c['suelo']['parches'] = [p for p in c['suelo']['parches'] if p['id'] != 'subida_ampliada']

    def far_needle(c):
        c['cartuchos'][1]['agujas'][1]['fila'] = 6

    cases = {
        'fabricacion_liberada': lambda c: c.update(fabricacion_liberada=True),
        'lectura_en_configuracion': lambda c: c['medidas'].update(aguja_exterior_mm=2.5),
        'ranura_ancha': lambda c: c['cartucho'].update(ranura_mm=9.6),
        'taladro_grueso': lambda c: c['cartucho'].update(taladro_maximo_mm=2.8),
        'aguja_lejos_de_a14': far_needle,
        'tubo_contra_placa': route('T4', 6.5),
        'suelo_sin_ampliar': drop_patch,
        'tuerca_en_celda': lambda c: c['tapa'].update(z_tuerca_mm=185),
    }
    results = []
    for name in ('control', 'fuente_alterada', *cases):
        with tempfile.TemporaryDirectory(prefix='gtwind-p15-fallo-') as directory:
            work = Path(directory)
            with zipfile.ZipFile(ROOT / OUTPUT / ZIP) as z:
                z.extractall(work)
            record = work / OUTPUT / 'registro_temporal.json'
            record.write_text('{"lectura":null,"cero":0,"temporal":true}\n')
            original = sha(record)
            if name == 'fuente_alterada':
                path = work / 'data/peine-trazas-a14.json'
                path.write_text(path.read_text() + '\n')
            elif name in cases:
                path = work / CONFIG
                c = read(path)
                cases[name](c)
                path.write_text(json.dumps(c, ensure_ascii=False, indent=2) + '\n')
            r = subprocess.run([sys.executable, 'cad/entrada_celdas_p15.py'], cwd=work,
                env=dict(os.environ, GTWIND_P15_ANIDADO='1'), capture_output=True, text=True)
            flow = read(work / OUTPUT / 'verificacion-flujo.json')
            assert sha(record) == original
            if name == 'control':
                assert r.returncode == 0 and flow['resultado'] == 'superado', r.stderr[-2000:]
            else:
                assert r.returncode != 0 and flow['resultado'] == 'fallido', name
                assert not any((work / OUTPUT / f).exists() for f in (ZIP, 'manifest.json', 'verificacion-entrada.json',
                    'entrada_frontal_1.step', 'reparto-caudal.json')), name
            results.append(dict(caso=name, resultado='superado', registro_preservado=True,
                fallo_rechazado=name != 'control', error=flow.get('error')))
    (ROOT / OUTPUT / 'verificacion-fallos.json').write_text(json.dumps(
        dict(revision='C3-P15', resultado='superado', casos=results), ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(results, ensure_ascii=False))


if __name__ == '__main__':
    faults() if '--fallos' in sys.argv else checks()
