"""Independent checks on P14 exports and fail-closed delivery faults in temporary copies."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

import cadquery as cq
import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
CONFIG = 'data/caja-modular-p14.json'
OUTPUT = 'outputs/caja-modular-p14-20261014'
ZIP = 'caja-modular-c3-p14.zip'


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checks():
    out = ROOT / OUTPUT
    report = read(out / 'verificacion-caja.json')
    c = read(ROOT / CONFIG)
    assert report['resultado'] == 'superado'
    assert all(c[k] is False for k in ('fabricacion_liberada', 'niebla_habilitada', 'sustituye_montaje'))
    assert all(v is None for v in c['medidas'].values())
    expected = dict(caja_control_seca=[[0, 0, 0], [130, 122, 64]],
        tapa_control=[[6, 0, 56], [119, 122, 67]], registro_caja=[[37.2, 70, 64], [102.8, 101.6, 67]],
        placa_inferior=[[10, 4, 0], [110, 118, 2.4]], placa_superior=[[10, 4, 0], [110, 118, 2.4]])
    for name, bb in expected.items():
        mesh = trimesh.load(out / (name + '.stl'))
        step = cq.importers.importStep(str(out / (name + '.step'))).val()
        assert mesh.is_volume and len(mesh.split()) == 1 and len(step.Solids()) == 1 and step.isValid()
        assert np.allclose(mesh.bounds, bb, atol=.005), name
        assert abs(mesh.volume / step.Volume() - 1) < .002
    assert len(report['resaltes']) == 4 and min(r['union_porcentaje'] for r in report['resaltes']) >= 30
    assert all(r['union_porcentaje'] > r['union_m12_porcentaje'] * 8 for r in report['resaltes'])
    assert len(report['inserciones_tuercas']) == 12 and max(r['interferencia_max_mm3'] for r in report['inserciones_tuercas']) < .02
    assert report['encaje']['interferencias'] == [] and report['encaje']['pares_comprobados'] >= 270
    h = read(out / 'alojamiento-recalculado.json')
    assert h['resultado'] == 'superado' and h['criterios_de_encaje_no_cumplidos'] == []
    a = read(out / 'arnes-recalculado.json')['comprobacion_p12']
    assert a['resultado'] == 'superado' and a['criterios_no_cumplidos'] == []
    assert len(a['conductores']) == report['conductores_secos'] == 41
    assert len(report['envolventes_cables']) == 41 and max(r['interferencia_max_mm3'] for r in report['envolventes_cables']) <= .02
    assert all(e['q8_mm'] == e['pedir_min_mm'] for e in a['latiguillos'].values())
    # The floor stays a continuous 3 mm layer: no screws or obsolete sockets in the dry cavity.
    case = cq.importers.importStep(str(out / 'caja_control_seca.step')).val()
    for x in (20, 50, 80, 110):
        for y in (10, 35, 65, 95, 115):
            coupon = cq.Solid.makeBox(1, 1, 2.8, cq.Vector(x, y, 1.1))
            assert abs(case.intersect(coupon).Volume() - 2.8) < 1e-5
    # Hatch and lid stay coplanar; all four original screw axes cross open holes in the exported hatch.
    hatch = cq.importers.importStep(str(out / 'registro_caja.step')).val()
    for x in (41, 99):
        for y in (73.8, 97.8):
            probe = cq.Solid.makeCylinder(1.5, 5, cq.Vector(x, y, 63))
            assert hatch.intersect(probe).Volume() < 1e-6
    assert all(sha(ROOT / f['ruta']) == f['sha256'] for f in c['fuentes'])
    print(json.dumps(dict(revision='C3-P14', resultado='superado', piezas=5, tuercas=12,
        conductores=41, evidencia='Exportaciones recargadas y cuentas independientes; cero ensayos físicos'), ensure_ascii=False))


def faults():
    cases = {
        'fabricacion_liberada': lambda c: c.update(fabricacion_liberada=True),
        'lectura_en_configuracion': lambda c: c['medidas'].update(modulos_reales_mm=[1, 2, 3]),
        'ventana_cerrada': lambda c: c['geometria']['caja'].update(ventana=[[5,64,22],[130,47,23]]),
        'resalte_sin_union': lambda c: c['geometria']['tapa']['resaltes'][0].update(caja=[[8.4,8.4,8],[36.8,69.6,56]]),
        'ranura_corta': lambda c: c['geometria']['tapa']['resaltes'][0].update(borde_mm=70),
    }
    results = []
    for name in ('control', 'fuente_alterada', *cases):
        with tempfile.TemporaryDirectory(prefix='gtwind-p14-fallo-') as directory:
            work = Path(directory)
            with zipfile.ZipFile(ROOT / OUTPUT / ZIP) as z:
                z.extractall(work)
            record = work / OUTPUT / 'registro_temporal.json'
            record.write_text('{"lectura":null,"cero":0,"temporal":true}\n')
            original = sha(record)
            if name == 'fuente_alterada':
                path = work / 'data/electronica-modular-q8.json'
                path.write_text(path.read_text() + '\n')
            elif name in cases:
                path = work / CONFIG
                c = read(path)
                cases[name](c)
                path.write_text(json.dumps(c, ensure_ascii=False, indent=2) + '\n')
            r = subprocess.run([sys.executable, 'cad/caja_modular_p14.py'], cwd=work,
                env=dict(os.environ, GTWIND_P14_ANIDADO='1'), capture_output=True, text=True)
            flow = read(work / OUTPUT / 'verificacion-flujo.json')
            assert sha(record) == original
            if name == 'control':
                assert r.returncode == 0 and flow['resultado'] == 'superado', r.stderr[-2000:]
            else:
                assert r.returncode != 0 and flow['resultado'] == 'fallido', name
                assert not any((work / OUTPUT / f).exists() for f in (ZIP, 'manifest.json', 'verificacion-caja.json',
                    'caja_control_seca.step', 'alojamiento-recalculado.json', 'arnes-recalculado.json')), name
            results.append(dict(caso=name, resultado='superado', registro_preservado=True,
                fallo_rechazado=name != 'control', error=flow.get('error')))
    (ROOT / OUTPUT / 'verificacion-fallos.json').write_text(json.dumps(
        dict(revision='C3-P14', resultado='superado', casos=results), ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(results, ensure_ascii=False))


if __name__ == '__main__':
    faults() if '--fallos' in sys.argv else checks()
