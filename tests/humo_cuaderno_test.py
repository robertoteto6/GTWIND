"""A8 registration uses current M6; generated CSV never replaces observations."""
import csv
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'cad'))
from preparar_simulacion_proyecto import prepare, derive, read
from generar_simulacion_humo import generar


class NotebookTests(unittest.TestCase):
    def test_m6_registration_and_history(self):
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            cfg, out = prepare(ROOT/'data/c3-modulos.json', temp/'a8.json', temp/'out', study_revision='A8-C3')
            self.assertEqual(cfg['integracion']['revision_mecanica'], 'C3-M6')
            self.assertEqual(cfg['integracion']['domains'][0]['id'], 'm6-visible')
            self.assertEqual(cfg['settings']['nozzle'], [19.5, 112.5, 55])
            self.assertEqual(len(cfg['integracion']['plans']), 18)
            self.assertTrue(all(p['id'].startswith('A8-M6-') for p in cfg['integracion']['plans']))
            self.assertEqual(cfg['cuaderno']['registros_previos'][0]['revision_mecanica'], 'C3-M5')
            self.assertTrue(all(hashlib.sha256((ROOT/s['path']).read_bytes()).hexdigest() == s['sha256'] for s in cfg['integracion']['sources']))
            rows = list(csv.DictReader((out/'registro-ensayos.csv').open()))
            self.assertEqual(len(rows), 18)
            self.assertTrue(all(row['U_medida_m_s'] == '' for row in rows))
            register = out/'registro-ensayos.csv'
            register.write_text('OBSERVACIONES: conservar exactamente\n')
            prepare(ROOT/'data/c3-modulos.json', temp/'a8.json', out, study_revision='A8-C3')
            self.assertEqual(register.read_text(), 'OBSERVACIONES: conservar exactamente\n')
            generar(temp/'a8.json', out)
            self.assertIn('Cuaderno de pruebas reales', (out/'simulador-humo.html').read_text())
            cfg['integracion']['sources'][0]['sha256'] = '0'*64
            (temp/'bad.json').write_text(json.dumps(cfg))
            with self.assertRaises(ValueError):
                generar(temp/'bad.json', out)

    def test_a7_adapter_does_not_silently_accept_m6(self):
        m = read(ROOT/'data/c3-modulos.json')
        out = ROOT/m['salida']
        with self.assertRaises(ValueError):
            derive(m, read(out/'catalogo.json'), read(out/'secciones-y-caudales.json'), read(ROOT/'data/simulacion-humo-a6.json'))


if __name__ == '__main__':
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(NotebookTests))
    if result.wasSuccessful():
        (ROOT/'outputs/simulacion-humo-a8-20261005/verificacion-enlace-cad.json').write_text(json.dumps(dict(revision='A8-C3',fecha='2026-10-05',testsPassed=result.testsRun,registro_preservado=True,fuentes_cambiadas_rechazadas=True,validacion_fisica=False),indent=2)+'\n')
    sys.exit(not result.wasSuccessful())
