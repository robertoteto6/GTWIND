"""Estimated Huracán Performante body: published figures reproduced, unknowns kept null, one closed solid."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'cad'))
import carroceria_huracan as body  # noqa: E402


class CarroceriaHuracan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = body.resolve(ROOT)
        cls.mesh = body.car_mesh(cls.c, [55, 120, 94])

    def test_reproduce_las_cotas_publicadas_a_escala(self):
        d = self.c['dimensiones_publicadas_mm']
        size = self.mesh.bounds[1] - self.mesh.bounds[0]
        np.testing.assert_allclose(size, [d['largo'] / 18, d['ancho_con_espejos'] / 18, d['alto'] / 18], atol=.01)
        np.testing.assert_allclose(self.mesh.bounds[0], [55, 120 - d['ancho_con_espejos'] / 36, 94], atol=.01)
        solids = body.parts(self.c)
        self.assertAlmostEqual(np.ptp(solids['carroceria'].bounds[:, 1]), d['ancho_sin_espejos'])
        front, rear = solids['rueda_delantera_1'].bounds.mean(axis=0), solids['rueda_trasera_1'].bounds.mean(axis=0)
        self.assertAlmostEqual(rear[0] - front[0], d['batalla'])
        self.assertAlmostEqual(-2 * front[1], d['via_delantera'])
        self.assertAlmostEqual(-2 * rear[1], d['via_trasera'])

    def test_solido_unico_cerrado_y_dentro_de_la_reserva(self):
        self.assertTrue(self.mesh.is_volume)
        self.assertEqual(len(self.mesh.split(only_watertight=False)), 1)
        catalogue = json.loads((ROOT / 'outputs/c3-entrada-boquillas-20261007/catalogo.json').read_text())
        reserve = next(r['limites_mm'] for r in catalogue['referencias_no_imprimir'] if r['id'] == 'ref_coche_reserva')
        self.assertTrue(np.all(self.mesh.bounds[0] >= np.array(reserve[0]) - .01))
        self.assertTrue(np.all(self.mesh.bounds[1] <= np.array(reserve[1]) + .01))

    def test_desconocidos_siguen_nulos_y_clasificados(self):
        self.assertTrue(all(v is None for v in self.c['medidas'].values()))
        self.assertIn('supuesto', self.c['supuestos_mm']['clasificacion'])
        self.assertIn('supuesto', self.c['secciones']['clasificacion'])
        miniature = json.loads((ROOT / self.c['miniatura']).read_text())
        self.assertIsNone(miniature['dimensiones_medidas_mm'])

    def test_rechaza_declaraciones_incoherentes(self):
        def broken(change):
            c = copy.deepcopy(self.c)
            change(c)
            with tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / body.CONFIG
                path.parent.mkdir(parents=True)
                path.write_text(json.dumps(c))
                with self.assertRaises(ValueError):
                    body.resolve(Path(temp))
        broken(lambda c: c['secciones']['filas'][-1].__setitem__(0, 4400))       # shorter than published
        broken(lambda c: c['secciones']['filas'][7].__setitem__(6, 1200))        # taller than published
        broken(lambda c: c['secciones']['filas'][5].__setitem__(3, 1000))        # wider than published
        broken(lambda c: c['medidas'].__setitem__('altura_libre_mm', 0))         # a zero is not an unknown
        broken(lambda c: c['supuestos_mm'].__setitem__('voladizo_delantero', 2000))

    def test_siluetas_para_dibujo(self):
        o = body.outline(self.c)
        self.assertAlmostEqual(o['perfil_superior'][-1][0], 4506 / 18, places=1)
        self.assertAlmostEqual(max(z for _, z in o['perfil_superior']), 1165 / 18, places=1)
        self.assertEqual(len(o['ruedas']), 2)


if __name__ == '__main__':
    unittest.main()
