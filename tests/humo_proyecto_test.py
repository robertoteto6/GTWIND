"""CAD registration, source drift detection and preservation of physical observations."""
import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'cad'))
from preparar_simulacion_proyecto import derive, prepare, read
from generar_simulacion_humo import generar


class ProjectTests(unittest.TestCase):
    def setUp(self):
        self.mechanical = read(ROOT/'data/c3-servicios.json')
        self.catalog = read(ROOT/'outputs/c3-servicios-20261004/catalogo.json')
        self.sections = read(ROOT/'outputs/c3-servicios-20261004/secciones-y-caudales.json')
        self.base = read(ROOT/'data/simulacion-humo-a6.json')

    def derive(self):
        return derive(self.mechanical, self.catalog, self.sections, self.base)

    def test_registration_uses_inner_glass_faces_and_tube_tips(self):
        cfg = self.derive()
        self.assertEqual(cfg['settings']['chamber'], [349, 225, 117])
        self.assertEqual(cfg['integracion']['domains'][0]['originCAD'], [25.5, 7.5, 90])
        self.assertEqual(cfg['settings']['nozzle'], [19.5, 112.5, 55])
        self.assertEqual(cfg['settings']['front'], 29.5)
        points = {n['id']: n['pointCAD'] for n in cfg['integracion']['nozzles']}
        self.assertEqual(points['ref_tubo_2_25'], [45, 120, 115])
        self.assertEqual(points['ref_tubo_2_80'], [45, 120, 170])
        self.assertEqual(points['ref_tubo_1_45'], [45, 50, 135])
        self.assertEqual(points['ref_tubo_3_45'], [45, 190, 135])

    def test_matrix_contains_five_single_outlets_and_one_control_per_speed(self):
        plans = self.derive()['integracion']['plans']
        self.assertEqual(len(plans), 18)
        self.assertEqual(len({p['id'] for p in plans}), 18)
        for u in [.2, .3, .4]:
            group = [p for p in plans if p['settings']['u'] == u]
            control = next(p for p in group if not p['settings']['withCar'])
            self.assertEqual(len(group), 6)
            self.assertEqual(sum(p['settings']['withCar'] for p in group), 5)
            self.assertTrue(all(p['controlId'] == control['id'] for p in group))
            self.assertTrue(all(p['physicalMeasurements'] is None for p in group))

    def test_incompatible_snapshots_fail(self):
        self.sections['seccion_visible_mm'][0] += 1
        with self.assertRaises(ValueError):
            self.derive()
        self.sections = read(ROOT/'outputs/c3-servicios-20261004/secciones-y-caudales.json')
        self.catalog['revision'] = 'C3-M4'
        with self.assertRaises(ValueError):
            self.derive()

    def test_generator_preserves_register_and_rejects_changed_source_fingerprint(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            cfg, out = prepare(config_path=tmp/'a7.json', output=tmp/'output')
            rows = list(csv.DictReader((out/'registro-ensayos.csv').open()))
            self.assertEqual(len(rows), 18)
            self.assertTrue(all(r['video_referencia'] == '' and r['U_medida_m_s'] == '' for r in rows))
            register = out/'registro-ensayos.csv'
            register.write_text('OBSERVACION DE PRUEBA; preservar bytes\n')
            prepare(config_path=tmp/'a7.json', output=out)
            self.assertEqual(register.read_text(), 'OBSERVACION DE PRUEBA; preservar bytes\n')
            generar(tmp/'a7.json', out)
            cfg['integracion']['sources'][0]['sha256'] = '0'*64
            (tmp/'bad.json').write_text(json.dumps(cfg))
            with self.assertRaisesRegex(ValueError, 'Fuente del proyecto cambiada'):
                generar(tmp/'bad.json', out)


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(ProjectTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if result.wasSuccessful():
        path = ROOT/'outputs/simulacion-humo-a7-20261005/verificacion-enlace-cad.json'
        path.write_text(json.dumps(dict(revision='A7-C3',testsPassed=result.testsRun,registro_preservado=True,
            fuentes_cambiadas_rechazadas=True,origen_cad_mm=[25.5,7.5,90],validacion_fisica=False),indent=2)+'\n')
    sys.exit(not result.wasSuccessful())
