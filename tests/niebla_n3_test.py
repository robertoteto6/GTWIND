"""Meaningful checks for the network, provenance and preservation of real records."""
import contextlib
import copy
import io
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'cad'))
import analizar_niebla_n3 as n
from analizar_reparto_c3 import red


class NieblaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = json.loads((ROOT / 'data/c3-niebla-n3.json').read_text())
        cls.result = n.analizar(cls.config)

    def test_nonlinear_inverse_and_signed_flow(self):
        for dp in [-100, -.01, 0, .01, 100]:
            q = n.flujo(dp, 7e5, 3e9)
            self.assertAlmostEqual(n.perdida(q, 7e5, 3e9), dp, places=10)
        for invalid in [(1, 0, 0), (float('nan'), 1, 0), (1, 1, -1)]:
            with self.assertRaises(ValueError):
                n.flujo(*invalid)

    def test_series_and_linear_limit(self):
        rs = [1e6, 2e6, 3e6, 4e6, 5e6]
        expected = red(1e6, rs, 3, [0, 0, 0, 0, .5])
        actual = n.resolver(1e6, 0, rs, [0] * 5, 3, [0, 0, 0, 0, .5])
        for a, b in zip(actual['caudales_m3_s'], expected['caudales_m3_s']):
            self.assertAlmostEqual(a, b, places=14)
        single = n.resolver(1e6, 2e9, [3e6], [4e9], 10)
        self.assertAlmostEqual(single['caudal_comun_m3_s'], n.flujo(10, 4e6, 6e9), places=14)

    def test_continuity_and_target_for_all_scenarios(self):
        self.assertEqual(len(self.result['escenarios']), 27)
        for s in self.result['escenarios']:
            target = s['objetivo']
            self.assertAlmostEqual(min(t['velocidad_m_s'] for t in target['ramales']), .3, places=10)
            for t in [target, *s['barrido']]:
                self.assertLess(abs(t['residuo_m3_s']), 1e-15)
                self.assertAlmostEqual(t['presion_fuente_pa'], t['presion_distribuidor_pa']
                                       + t['perdida_entrada_pa'] + t['perdida_comun_pa'], places=10)

    def test_balancing_and_historical_reproduction(self):
        legacy = self.result['reproduccion_m10_sin_entrada']
        self.assertAlmostEqual(legacy['presion_fuente_pa'], 6.2463663154031215, places=10)
        self.assertAlmostEqual(legacy['ratio_max_min'], 1.4312715215917646, places=10)
        ideal = next(s['objetivo'] for s in self.result['escenarios'] if
                     (s['variante'], s['perdidas'], s['entrada_mm']) == ('equilibrado', 'K2', 4))
        self.assertAlmostEqual(ideal['ratio_max_min'], 1, places=10)
        self.assertLess(self.result['referencia']['objetivo']['ratio_max_min'], 1.02)
        self.assertEqual(self.result['variantes'][2]['colas_mm'], [1.8, 2., 2.2, 2.5, 3.2])

    def test_inlet_restriction_and_independent_diameter_errors(self):
        entries = [s for s in self.result['escenarios'] if s['variante'] == 'redondeado' and s['perdidas'] == 'K2']
        self.assertGreater(entries[0]['objetivo']['perdida_entrada_pa'], entries[1]['objetivo']['perdida_entrada_pa'])
        self.assertGreater(entries[1]['objetivo']['perdida_entrada_pa'], entries[2]['objetivo']['perdida_entrada_pa'])
        sensitivity = self.result['sensibilidad_colas']
        self.assertEqual(sensitivity['casos'], 243)
        self.assertGreater(sensitivity['peor_reparto']['ratio'], 1.1)
        self.assertGreater(len(set(sensitivity['peor_reparto']['errores_mm'])), 1)

    def test_backflow_is_preserved_and_limits_are_explicit(self):
        self.assertLess(self.result['sensibilidad_presion_puntas'][0]['ramales'][-1]['caudal_l_min'], 0)
        self.assertFalse(self.result['aerosol_simulado'])
        self.assertFalse(self.result['alternativas_cad_integradas'])
        self.assertIsNone(self.result['presion_disponible_medida_pa'])

    def test_changed_source_rejected(self):
        c = copy.deepcopy(self.config)
        c['fuentes'][0]['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'Entrada modificada'):
            n.analizar(c)

    def test_regeneration_is_deterministic_and_preserves_records(self):
        with tempfile.TemporaryDirectory() as temp:
            c = copy.deepcopy(self.config); c['salida'] = temp
            with contextlib.redirect_stdout(io.StringIO()):
                n.generar(c)
            path = Path(temp) / 'registro-ensayos.json'
            record = json.loads(path.read_text())
            self.assertEqual(len(record['ensayos']), 9)
            self.assertTrue(all(value is None for value in record['ensayos'][0]['medidas'].values()))
            record['ensayos'][0]['medidas']['observaciones'] = 'Ensayo del test; no físico'
            path.write_text(json.dumps(record))
            saved = path.read_bytes()
            analysis = (Path(temp) / 'analisis-niebla.json').read_bytes()
            with contextlib.redirect_stdout(io.StringIO()):
                n.generar(c)
            self.assertEqual(path.read_bytes(), saved)
            self.assertEqual((Path(temp) / 'analisis-niebla.json').read_bytes(), analysis)


if __name__ == '__main__':
    unittest.main()
