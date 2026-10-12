"""Huracán Performante body from the supplied mesh: sources pinned, published figures compared, one closed solid."""
import copy
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'cad'))
import carroceria_huracan_malla as body  # noqa: E402

PITCH = .8  # coarse solid for the tests; deliveries use the declared 0.4 mm
POSITION = [55, 120, 94]


class CarroceriaHuracanMalla(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = body.resolve(ROOT)
        cls.a = body.aligned(cls.c, ROOT)
        cls.mesh = body.car_mesh(cls.c, POSITION, pitch=PITCH)

    def test_alineada_sobre_sus_ruedas_y_escalada_al_largo_publicado(self):
        d, m = self.c['dimensiones_publicadas_mm'], self.a['medidas']
        used = self.a['vertices'][np.unique(self.a['faces'])]
        self.assertAlmostEqual(m['largo'], d['largo'], places=6)
        np.testing.assert_allclose(used.min(axis=0)[[0, 2]], 0, atol=1e-6)
        self.assertLess(self.a['otras']['desnivel_neumaticos'], 1)
        self.assertLess(abs(self.a['otras']['asimetria_lateral']), 10)
        self.assertEqual(self.a['grupos_invisibles'], [1, 11, 21, 31])
        self.assertTrue(180 < self.a['mm_por_unidad'] < 300)

    def test_compara_con_lo_publicado_sin_forzarlo(self):
        rows = {r['cota']: r for r in body.comparison(self.c, self.a)}
        self.assertEqual(set(rows), set(self.a['medidas']))
        self.assertTrue(all(r['conforme'] for k, r in rows.items() if k not in ('largo', 'ancho_rueda_delantera')))
        self.assertLess(abs(rows['batalla']['diferencia_pct']), .5)
        # Known departures stay visible: the body sits low and the front tyres are as wide as the rear ones.
        self.assertLess(rows['alto']['diferencia_pct'], -3)
        self.assertIsNone(rows['ancho_rueda_delantera']['conforme'])
        self.assertGreater(rows['ancho_rueda_delantera']['diferencia_pct'], 20)

    def test_solido_unico_cerrado_y_dentro_de_la_reserva(self):
        self.assertTrue(self.mesh.is_volume)
        self.assertEqual(len(self.mesh.split(only_watertight=False)), 1)
        catalogue = json.loads((ROOT / 'outputs/c3-entrada-boquillas-20261007/catalogo.json').read_text())
        reserve = next(r['limites_mm'] for r in catalogue['referencias_no_imprimir'] if r['id'] == 'ref_coche_reserva')
        self.assertTrue(np.all(self.mesh.bounds[0] >= np.array(reserve[0]) - .001))
        self.assertTrue(np.all(self.mesh.bounds[1] <= np.array(reserve[1]) + .001))

    def test_sigue_cerrado_tras_exportar_a_stl_y_restarlo_del_aire(self):
        import trimesh
        from geometria_cfd_a12 import box
        with tempfile.TemporaryDirectory() as temp:
            self.mesh.export(Path(temp) / 'coche.stl')
            again = trimesh.load_mesh(Path(temp) / 'coche.stl')
        self.assertTrue(again.is_volume)
        self.assertEqual(len(again.faces), len(self.mesh.faces))
        self.assertAlmostEqual(again.volume, self.mesh.volume, delta=1)
        air = box([0, 0, POSITION[2]], [400, 240, 210])
        fluid = trimesh.boolean.difference([air, again], engine='manifold')
        self.assertTrue(fluid.is_volume)
        self.assertEqual(len(fluid.split(only_watertight=False)), 1)
        self.assertAlmostEqual(air.volume - fluid.volume, self.mesh.volume, delta=1)

    def test_solido_reproduce_la_envolvente_y_apoya_en_cuatro_huellas(self):
        d, scale = self.c['dimensiones_publicadas_mm'], self.c['escala_nominal']
        size = self.mesh.bounds[1] - self.mesh.bounds[0]
        squash = self.c['solido']['aplastamiento_neumatico_real_mm']['valor']
        expected = [d['largo'], self.a['medidas']['ancho_con_espejos'], self.a['medidas']['alto'] - squash]
        np.testing.assert_allclose(size, np.array(expected) / scale, atol=2 * PITCH)
        self.assertAlmostEqual(self.mesh.bounds[0][0], POSITION[0], places=6)
        self.assertAlmostEqual(self.mesh.bounds[0][2], POSITION[2], places=6)
        flat = np.all(np.abs(self.mesh.triangles[:, :, 2] - POSITION[2]) < 1e-6, axis=1)
        centres = self.mesh.triangles_center[flat]
        wheelbase = self.a['medidas']['batalla'] / scale
        front = POSITION[0] + self.a['otras']['voladizo_delantero'] / scale
        quadrants = {(bool(x > front + wheelbase / 2), bool(y > POSITION[1])) for x, y, _ in centres}
        self.assertEqual(len(quadrants), 4)
        self.assertGreater(self.mesh.area_faces[flat].sum(), 40)
        # Solid, not a shell: the cabin is filled.
        self.assertGreater(self.mesh.volume, .45 * np.prod(size))

    def test_desconocidos_siguen_nulos_y_clasificados(self):
        self.assertTrue(all(v is None for v in self.c['medidas'].values()))
        self.assertIsNone(self.c['malla']['autor'])
        self.assertIsNone(self.c['malla']['licencia'])
        self.assertIn('No es una medición', self.c['clasificacion'])
        self.assertEqual(self.c['dimensiones_publicadas_mm']['clasificacion'], 'nominal_fabricante')
        miniature = json.loads((ROOT / self.c['miniatura']).read_text())
        self.assertIsNone(miniature['dimensiones_medidas_mm'])

    def test_rechaza_declaraciones_incoherentes(self):
        def broken(change, stage=body.resolve):
            c = copy.deepcopy(self.c)
            change(c)
            with tempfile.TemporaryDirectory() as temp:
                temp = Path(temp)
                for path in (c['malla']['ruta'], c['malla']['materiales'], c['dimensiones_publicadas_mm']['fuente']['ruta']):
                    (temp / path).parent.mkdir(parents=True, exist_ok=True)
                    os.symlink(ROOT / path, temp / path)
                (temp / body.CONFIG).parent.mkdir(parents=True)
                (temp / body.CONFIG).write_text(json.dumps(c))
                with self.assertRaises(ValueError):
                    stage(temp)
        broken(lambda c: c['malla'].__setitem__('sha256', '0' * 64))                       # another mesh
        broken(lambda c: c['medidas'].__setitem__('altura_libre_mm', 0))                    # a zero is not an unknown
        broken(lambda c: c['malla']['neumaticos'].__setitem__('trasero_izquierdo', 14))     # one tyre twice
        broken(lambda c: c['solido'].__setitem__('paso_mm', 0))
        broken(lambda c: c['dimensiones_publicadas_mm'].__setitem__('batalla', 5000))       # longer than the car
        compare = lambda root: body.comparison(body.resolve(root), self.a)  # noqa: E731
        broken(lambda c: c['escalado']['limites_pct'].__setitem__('alto', 1), compare)     # mesh too far from published
        broken(lambda c: c['malla']['neumaticos'].update(delantero_derecho=2, delantero_izquierdo=32),
               lambda root: body.comparison(body.resolve(root), body.aligned(body.resolve(root), root)))  # rims taken as tyres

    def test_siluetas_para_dibujo(self):
        o = body.outline(self.c, self.a)
        rows = np.array(o['filas'])
        self.assertEqual(o['columnas'], ['x', 'techo_z', 'bajos_z', 'semiancho'])
        self.assertAlmostEqual(rows[:, 1].max(), self.a['medidas']['alto'] / 18, places=1)
        # Half-widths are taken from the axle midplane, about which the mesh is a few real mm lopsided.
        self.assertAlmostEqual(2 * rows[:, 3].max(), self.a['medidas']['ancho_sin_espejos'] / 18, delta=1)
        self.assertTrue(np.all(np.diff(rows[:, 0]) > 0))


if __name__ == '__main__':
    unittest.main()
