"""Check the resistance network with analytic limits and the M9 inputs."""
import copy
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'cad'))
from analizar_reparto_c3 import analizar, red, resistencia


class RedTest(unittest.TestCase):
    def test_tubo_analitico(self):
        # Previously documented dry-air case: 300 mm, 2 mm, 0.10 L/min.
        self.assertAlmostEqual(resistencia(300, 2, 1.81e-5) * (0.1 / 60000), 23.05, places=2)
        self.assertAlmostEqual(resistencia(300, 2, 1.81e-5) / resistencia(300, 4, 1.81e-5), 16)

    def test_ramal_unico_equivale_a_serie(self):
        r = red(3, [7], 20)
        self.assertAlmostEqual(r['caudal_comun_m3_s'], 2)
        self.assertAlmostEqual(r['caudales_m3_s'][0], 2)
        self.assertAlmostEqual(r['presion_distribuidor_pa'], 14)

    def test_simetria_y_cero(self):
        r = red(2, [5] * 5, 12)
        for q in r['caudales_m3_s']:
            self.assertAlmostEqual(q, 0.8)
        self.assertEqual(red(2, [5] * 5, 0)['caudales_m3_s'], [0] * 5)

    def test_continuidad_presiones_distintas(self):
        r = red(2, [3, 5, 7], 1, [0, 2, -1])
        self.assertAlmostEqual(sum(r['caudales_m3_s']), r['caudal_comun_m3_s'])
        self.assertLess(r['caudales_m3_s'][1], 0)

    def test_cambio_referencia_y_reversion(self):
        a = red(2, [3, 5, 7], 1, [0, 2, -1])
        b = red(2, [3, 5, 7], 101, [100, 102, 99])
        c = red(2, [3, 5, 7], -1, [0, -2, 1])
        for qa, qb, qc in zip(a['caudales_m3_s'], b['caudales_m3_s'], c['caudales_m3_s']):
            self.assertAlmostEqual(qa, qb)
            self.assertAlmostEqual(qa, -qc)

    def test_invalido(self):
        for args in ((0, [1], 1), (1, [], 1), (1, [-2], 1), (1, [2], math.nan), (1, [2], 1, [0, 1])):
            with self.assertRaises(ValueError):
                red(*args)
        for args in ((-1, 2, 1), (1, 0, 1), (1, 2, math.inf)):
            with self.assertRaises(ValueError):
                resistencia(*args)

    def test_m9_y_alternativas(self):
        c = json.loads((ROOT / 'data/c3-reparto-niebla.json').read_text())
        r = analizar(c)
        lengths = {b['id']: b['longitud_mm'] for b in r['rutas']}
        self.assertAlmostEqual(r['alternativas'][0]['ratio_max_min_caudal'], lengths['T5'] / lengths['T2'])
        self.assertEqual(r['alternativas'][1]['ratio_max_min_caudal'], 1)
        self.assertLess(r['alternativas'][3]['ratio_max_min_caudal'], r['alternativas'][2]['ratio_max_min_caudal'])
        for variant in r['alternativas']:
            for target in variant['objetivos']:
                self.assertAlmostEqual(min(b['velocidad_salida_m_s'] for b in target['ramales']),
                                       target['velocidad_minima_salida_m_s'])
                self.assertLess(max(b['reynolds_salida'] for b in target['ramales']), 2000)
                self.assertAlmostEqual(target['residuo_continuidad_m3_s'], 0, places=15)
        self.assertIsNone(r['presion_disponible_medida_pa'])
        self.assertFalse(r['aerosol_simulado'])
        self.assertEqual(r['ensayos_fisicos'], 0)
        bad = copy.deepcopy(c)
        bad['geometria'] = 'C3-M6'
        with self.assertRaises(ValueError):
            analizar(bad)

    def test_regeneracion_preserva_ensayo_y_reproduce_calculo(self):
        # Isolate outputs so that the user's future measurements are never modified.
        c = json.loads((ROOT / 'data/c3-reparto-niebla.json').read_text())
        with tempfile.TemporaryDirectory() as td:
            task_root = Path(td)
            (task_root / 'cad').mkdir()
            (task_root / 'data').mkdir()
            d = 'outputs/c3-distribucion-20261006'
            (task_root / d).parent.mkdir(parents=True, exist_ok=True)
            (task_root / d).symlink_to(ROOT / d, target_is_directory=True)
            (task_root / 'data/c3-distribucion.json').symlink_to(ROOT / 'data/c3-distribucion.json')
            (task_root / 'data/c3-reparto-niebla.json').write_text(json.dumps(c))
            script = task_root / 'cad/analizar_reparto_c3.py'
            script.write_bytes((ROOT / 'cad/analizar_reparto_c3.py').read_bytes())
            def run():
                subprocess.run([sys.executable, str(script)], check=True, capture_output=True)
            run()
            out = task_root / c['salida']
            original = (out / 'analisis-reparto.json').read_bytes()
            registry = out / 'registro-reparto.json'
            p = json.loads(registry.read_text())
            self.assertTrue(all(v is None for t in p['ensayos'] for v in t['resultados'].values()))
            p['ensayos'][0]['resultados']['caudal_ramal_l_min'] = 0  # Zero is a real value.
            registry.write_text(json.dumps(p))
            saved = registry.read_bytes()
            run()
            self.assertEqual((out / 'analisis-reparto.json').read_bytes(), original)
            self.assertEqual(registry.read_bytes(), saved)


if __name__ == '__main__':
    unittest.main()
