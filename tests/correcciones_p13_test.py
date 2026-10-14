"""P13: corrected walls measured again with rays on the exported STL, and fault injection on temporary copies."""
import copy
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
sys.path.insert(0, str(ROOT / 'cad'))
OUTPUT = Path('outputs/correcciones-estructurales-p13-20261014')
ZIP = 'correcciones-estructurales-c3-p13.zip'
CONFIG = 'data/correcciones-estructurales-p13.json'
# Stated here, apart from the configuration: the fifteen parts that change and the walls they must reach.
PIEZAS = {'caja_descarga_ventilador', 'conducto_descarga', 'puente_suelo_central_1', 'puente_suelo_lateral_1',
          'puente_suelo_lateral_2', 'suelo_camara_1_1', 'suelo_camara_1_2', 'suelo_camara_2_1', 'suelo_camara_2_2',
          *{f'zocalo_oculto_{s}_{k}' for s in (1, 2) for k in (1, 2, 3)}}
PARED = .8


def read(p):
    return json.loads((ROOT / p).read_text())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def intervals(mesh, origin, axis):
    """Material along a line parallel to one axis, as (start, end) pairs: an independent look at the walls."""
    u_axis, v_axis = [k for k in range(3) if k != axis]
    point = np.array(origin, float) + np.array([1.3e-4, 1.7e-4, 2.3e-4])  # off any edge
    t = mesh.triangles
    a, e0, e1 = t[:, 0], t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    # Solve a + s*e0 + r*e1 = point in the two coordinates across the line; the third gives the crossing.
    den = e0[:, u_axis] * e1[:, v_axis] - e1[:, u_axis] * e0[:, v_axis]
    ok = np.abs(den) > 1e-12
    dn = np.where(ok, den, 1)
    du, dv = point[u_axis] - a[:, u_axis], point[v_axis] - a[:, v_axis]
    s, r = (du * e1[:, v_axis] - e1[:, u_axis] * dv) / dn, (e0[:, u_axis] * dv - du * e0[:, v_axis]) / dn
    hit = ok & (s >= 0) & (r >= 0) & (s + r <= 1)
    hits = np.sort(a[hit, axis] + s[hit] * e0[hit, axis] + r[hit] * e1[hit, axis])
    hits = hits[np.concatenate(([True], np.diff(hits) > 1e-6))]
    assert len(hits) % 2 == 0, (origin, hits)
    return [(float(a), float(b)) for a, b in zip(hits[::2], hits[1::2])]


def checks():
    out = ROOT / OUTPUT
    c, report, summary = read(CONFIG), read(OUTPUT / 'verificacion-conjunto.json'), read(OUTPUT / 'correcciones.json')
    assert c['sustituye_montaje'] is False and c['fabricacion_liberada'] is False and c['niebla_habilitada'] is False
    assert report['comprobaciones_superadas'] and report['fabricacion_liberada'] is False and report['niebla'] == 'OFF'
    assert summary['incidencias_m12_restantes'] == [] and len(summary['correcciones']) == 6
    # P8–P10 sources are read by their hash and never rewritten.
    for entry in c['fuentes']:
        assert sha(ROOT / entry['ruta']) == entry['sha256'], entry['ruta']
    assert {r['id'] for r in report['cambios']} == PIEZAS and report['piezas_corregidas'] == 15
    assert report['exterior_mm'] == [[0, 0, 0], [400, 240, 210]]
    meshes = {}
    for row in report['exportaciones']:
        mesh = trimesh.load_mesh(out / row['stl'])
        assert mesh.is_volume and len(mesh.split()) == 1, row['id']
        assert abs(mesh.volume - row['volumen_mm3']) / row['volumen_mm3'] < .005, row['id']
        meshes[row['id']] = mesh

    # Discharge nuts: a line through the hexagon at nut height, clear of the screw bore, is free from the outer face to the nut.
    for part, x, y, edge in (('caja_descarga_ventilador', 263.3, 61, 57), ('caja_descarga_ventilador', 380.7, 179, 183),
                             ('conducto_descarga', 391.7, 61, 57)):
        z = 10.3 if part.startswith('caja') else 7.3
        cuts = intervals(meshes[part], (x, 0, z), 1)
        assert all(b <= min(edge, y) + 1e-3 or a >= max(edge, y) - 1e-3 for a, b in cuts), (part, cuts)
    # Hatch bosses: material without a break from the bottom of each boss to the top of the slab, beside the opening.
    for x, y in ((136, 70), (136, 100), (231, 70), (231, 100)):
        assert intervals(meshes['suelo_camara_2_1'], (x, y, 0), 2) == [(78, 90)] or np.allclose(
            intervals(meshes['suelo_camara_2_1'], (x, y, 0), 2), [(78, 90)], atol=1e-3), (x, y)
    # Obsolete holes: the slab is whole where only they removed material.
    for part, x, y in (('suelo_camara_1_1', 30, 50), ('suelo_camara_1_1', 30, 118), ('suelo_camara_1_2', 30, 190),
                       ('suelo_camara_2_1', 200.8, 14.3), ('suelo_camara_2_2', 200.8, 225.7), ('suelo_camara_1_1', 34.75, 116.5)):
        assert np.allclose(intervals(meshes[part], (x, y, 0), 2), [(86, 90)], atol=1e-3), (part, x, y)
    # Bridges: wall between each passage and its edge, along Y at the passage axis and mid-height.
    front = intervals(meshes['puente_suelo_central_1'], (38, 0, 81), 1)
    assert abs(front[0][0] - 105) < 1e-3 and front[0][1] - front[0][0] >= 1.3, front
    assert front[-1][1] < 129.5 - 3.4 + 1e-3, front  # the rear passage opens into its notch up to the edge
    assert intervals(meshes['puente_suelo_central_1'], (60, 0, 81), 1) == [(107, 133)] or np.allclose(
        intervals(meshes['puente_suelo_central_1'], (60, 0, 81), 1), [(107, 133)], atol=1e-3)
    side1 = intervals(meshes['puente_suelo_lateral_1'], (271, 0, 81), 1)
    side2 = intervals(meshes['puente_suelo_lateral_2'], (271, 0, 81), 1)
    assert abs(side1[0][0] - 16) < 1e-3 and side1[0][1] - side1[0][0] >= 1.4, side1
    assert abs(side2[-1][1] - 224) < 1e-3 and side2[-1][1] - side2[-1][0] >= 1.4, side2
    # Side 2 nut slots now open to -Y, as on side 1: clear from the inner edge to the nut.
    for x in (257.67 + 2.3, 275.67 + 2.3):
        cuts = intervals(meshes['puente_suelo_lateral_2'], (x, 0, 80.2), 1)
        assert all(b <= 207 + 1e-3 or a >= 215 for a, b in cuts) and cuts[0][0] > 215, (x, cuts)
    # Plinth lips: beside the screw bore, 1 mm of flange over each nut and 0.5 mm under it.
    for part in (n for n in PIEZAS if n.startswith('zocalo_')):
        fix = [f for f in read('outputs/c3-entrada-boquillas-20261007/catalogo.json')['fijaciones']
               if f['grupo'] == 'zocalos_a_suelo' and part.endswith(f['id'][len('zocalo'):-2])]
        assert len(fix) == 2, part
        for f in fix:
            x, y = f['origen_mm'][:2]
            cuts = intervals(meshes[part], (x + 2.3, y, 0), 2)
            assert len(cuts) == 2 and abs(cuts[1][1] - 86) < 1e-3, (part, cuts)
            assert cuts[1][1] - cuts[1][0] >= 1 - 1e-3 and cuts[0][1] - cuts[0][0] >= .5 - 1e-3, (part, cuts)
    # Every wall that P10 measures is above the criterion, and the only open passage is the declared notch.
    frame = report['estructura']
    assert {p['resultado'] for p in frame['pasos_puentes']} == {'completo'}
    assert [m['id'] for m in frame['muescas']] == [m['paso'] for m in c['muescas']] == ['ref_paso_tubo_2_80']
    assert min(w['pared_cabeza_mm'] for w in frame['paredes_tuercas']) >= PARED
    assert {n['resultado'] for n in report['extremos']['inserciones_tuercas'] + report['base_suelo']['inserciones_tuercas']} == {'libre'}
    svg = ET.parse(out / 'secciones-correcciones.svg').getroot()
    texts = [t.text for t in svg.iter('{http://www.w3.org/2000/svg}text')]
    assert texts.count('antes (P10)') == 6 and texts.count('después (P13)') == 6
    print(json.dumps(dict(revision='C3-P13', comprobaciones_independientes='superadas', piezas=len(meshes)), ensure_ascii=False))


class Fixture:
    """Corrected configurations, rebuilt parts and the M12 world around them, built once."""

    def __init__(self):
        import correcciones_estructurales_p13 as p13
        self.p13 = p13
        self.active, self.c, self.base, self.configs = p13.resolve()
        self.cat0, world, refs = p13.p2.reference_assembly(self.active)
        self.physical0 = p13.p4.physical_refs(refs)
        self.directory = tempfile.TemporaryDirectory(prefix='gtwind-p13-fallos-')
        self.work = Path(self.directory.name)
        self.before = p13.structural_solids(self.configs, self.cat0)
        self.old = {n: p13.p6.export_mesh(s, self.work / (n + '-antes.stl')) for n, s in self.before.items()}
        self.world0 = world

    def build(self, c):
        p13 = self.p13
        configs, cat, physical = p13.apply(c, self.configs, self.cat0, self.physical0)
        solids = p13.structural_solids(configs, cat)
        meshes = {n: p13.p6.export_mesh(s, self.work / (n + '.stl')) for n, s in solids.items()}
        return configs, cat, physical, solids, meshes, {**self.world0, **meshes}


def fix(c, ident):
    return next(f for f in c['correcciones'] if f['id'] == ident)


def drop(c, ident, test):
    f = fix(c, ident)
    f['parches'] = [p for p in f['parches'] if not test(p)]


def faults():
    fx = Fixture()
    p13, results = fx.p13, []

    def expect(case, start, action):
        try:
            action()
        except (ValueError, KeyError) as error:
            assert str(error).startswith(start), (case, str(error)[:300])
            results.append(dict(caso=case, rechazado=True, error=str(error)[:160]))
            return
        raise AssertionError('Caso no rechazado: ' + case)

    def config(change):
        c = copy.deepcopy(fx.c)
        change(c)
        return c

    def built(change):
        return fx.build(config(change))

    # Patches that do nothing, point nowhere or leave a declaration behind.
    def no_effect(c):
        next(p for p in fix(c, 'puentes_laterales')['parches'] if p['ruta'][-1] == 'borde_mm')['valor'] = 223
    expect('parche_sin_efecto', 'Parche sin efecto', lambda: fx.build(config(no_effect)))
    expect('ruta_inexistente', 'Parche con ruta', lambda: fx.build(config(
        lambda c: fix(c, 'puentes_laterales')['parches'][0]['ruta'].__setitem__(2, {'id': 'puente_suelo_lateral_9'}))))
    expect('declaracion_sin_retirar', 'Incidencias M12 sin corregir', lambda: fx.build(config(
        lambda c: drop(c, 'registro_suelo', lambda p: p.get('borrar')))))

    # Geometry left as M12 while its declaration is withdrawn: the P8–P10 checks must find it.
    def lips(c):
        f = fix(c, 'labios_zocalos')
        f['parches'] = [p for p in f['parches'] if p.get('borrar')]
        del f['tuercas']
    configs, cat, _, _, _, world = built(lips)
    expect('labio_sin_corregir', 'Pared por debajo del criterio sin declarar',
           lambda: p13.p10.wall_checks(configs['p10']['geometria'], cat, world))

    def short_boss(c):
        original = [[8.4, 8.4, 8], [138.8, 96.8, 78]]
        fix(c, 'registro_suelo')['parches'][0]['valor'][2] = original
        next(p for p in fix(c, 'registro_suelo')['parches'] if p['ruta'][-1] == {'id': 'resalte_registro_3'})['valor']['caja'] = original
    configs, _, _, _, _, world = built(short_boss)
    expect('resalte_que_no_crece', 'Resalte sin unión suficiente: resalte_registro_3',
           lambda: p13.p9.joint_checks(configs['p9']['geometria'], world))

    configs, cat, _, _, _, world = built(lambda c: drop(c, 'puentes_laterales', lambda p: p['ruta'][-1] == 'borde_mm'))
    expect('ranuras_sin_espejo', 'Pared por debajo del criterio sin declarar: ref_paso_cable_2_2',
           lambda: p13.p10.passage_checks(configs['p10']['geometria'], cat, world, fx.work, only={'ref_paso_cable_2_2'}))

    _, _, _, _, _, world = built(lambda c: drop(c, 'huecos_d1', lambda p: p['ruta'][-1] == 'resta_cilindros'))
    expect('hueco_abierto', 'Hueco heredado sin cerrar', lambda: p13.closure_checks(
        fx.configs['p9']['geometria']['huecos_heredados'], world, fx.c['testigos_de_cierre']))

    _, cat, _, _, _, world = built(lambda c: drop(c, 'puente_central', lambda p: p.get('nuevo')))
    expect('muesca_tapada', 'Muesca bloqueada', lambda: p13.notch_checks(fx.c, cat, world, fx.work))

    def no_slot(c):
        fix(c, 'tuercas_descarga')['parches'][0]['valor']['fijaciones'][0]['borde_mm'] = 61
    configs, cat, physical, _, _, world = built(no_slot)
    expect('tuerca_de_la_descarga_sin_salida', 'Mantenimiento P8 bloqueado', lambda: p13.p8.fastener_checks(
        configs['p8']['geometria'], {f['id']: f for f in cat['fijaciones']}, world, physical, groups={'caja_fan_a_base'}))

    # Changes outside what a correction declares.
    _, _, _, solids, meshes, _ = fx.build(fx.c)
    tight = config(lambda c: fix(c, 'puentes_laterales')['zonas'].__setitem__('puente_suelo_lateral_1', [[[30, 1, 10], [248, 16, 76]]]))
    expect('cambio_fuera_de_zona', 'Cambio fuera de las zonas declaradas: puente_suelo_lateral_1',
           lambda: p13.change_checks(tight, fx.before, solids, fx.old, meshes))

    def undeclared(c):
        f = fix(c, 'huecos_d1')
        f['piezas'].remove('suelo_camara_2_2')
        del f['zonas']['suelo_camara_2_2']
    expect('pieza_cambiada_sin_declarar', 'Pieza cambiada sin corrección que la declare: suelo_camara_2_2',
           lambda: p13.change_checks(config(undeclared), fx.before, solids, fx.old, meshes))

    with tempfile.TemporaryDirectory() as d:
        altered = config(lambda c: c['fuentes'][0].update(sha256='0' * 64))
        (Path(d) / 'c.json').write_text(json.dumps(altered))
        expect('fuente_alterada', 'Fuente cambiada', lambda: p13.resolve(Path(d) / 'c.json'))
    fx.directory.cleanup()

    # The whole flow in a copy of the package: a forbidden permission fails it, removes approvals and keeps records.
    with tempfile.TemporaryDirectory(prefix='gtwind-p13-flujo-') as tmp:
        work = Path(tmp)
        with zipfile.ZipFile(ROOT / OUTPUT / ZIP) as z:
            z.extractall(work)
        out = work / OUTPUT
        record = out / 'registro-temporal.json'
        record.write_text('{"lectura":null,"prueba_temporal":true}\n')
        original = sha(record)
        path = work / CONFIG
        q = json.loads(path.read_text())
        q['fabricacion_liberada'] = True
        path.write_text(json.dumps(q, ensure_ascii=False, indent=2) + '\n')
        r = subprocess.run([sys.executable, 'cad/correcciones_estructurales_p13.py'], cwd=work,
                           env=dict(os.environ, GTWIND_P13_ANIDADO='1'), capture_output=True, text=True)
        flow = json.loads((out / 'verificacion-flujo.json').read_text())
        assert r.returncode != 0 and flow['resultado'] == 'fallido' and 'permisos' in flow['error'], flow
        assert sha(record) == original
        for name in (ZIP, 'manifest.json', 'verificacion-conjunto.json', 'correcciones.json'):
            assert not (out / name).exists(), name
        results.append(dict(caso='fabricacion_liberada', rechazado=True, aprobaciones_eliminadas=True, registro_preservado=True))
    (ROOT / OUTPUT / 'verificacion-fallos.json').write_text(json.dumps(
        dict(revision='C3-P13', resultado='superado', pruebas_temporales=results), ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(dict(revision='C3-P13', casos_rechazados=len(results)), ensure_ascii=False))


if __name__ == '__main__':
    faults() if '--fallos' in sys.argv else checks()
