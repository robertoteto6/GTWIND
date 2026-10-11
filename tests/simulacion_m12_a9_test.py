"""A9 geometry registration, SI flow parity, preservation and fail-closed delivery."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'cad'))
import simulacion_m12_a9 as a9


class RegistrationTests(unittest.TestCase):
    def test_geometry_and_network_match_m12_not_m6(self):
        report = a9.derive(a9.resolve())
        self.assertEqual(report['camara_mm'], [349, 225, 117])
        self.assertEqual(report['origen_cad_mm'], [25.5, 7.5, 90])
        tips = [n['punta_cad_mm'] for n in report['nozzles']]
        self.assertEqual(tips, [[53, 50, 135], [53, 110, 115], [53, 120, 145],
                              [53, 129.5, 170], [53, 190, 135]])
        for n in report['nozzles']:
            self.assertEqual([v+o for v, o in zip(n['punta_local_mm'], report['origen_cad_mm'])], n['punta_cad_mm'])
        self.assertEqual([n['interior_cola_mm'] for n in report['nozzles']], [1.8, 2, 2.2, 2.5, 3.2])
        self.assertTrue(all(n['interior_punta_mm'] == 2 for n in report['nozzles']))
        self.assertTrue(all(v is None for v in report['medidas'].values()))
        self.assertEqual(len(report['casos']), 18)
        for c in report['casos']:
            self.assertEqual([j['id'] for j in c['settings']['jets']], ['T1', 'T2', 'T3', 'T4', 'T5'])
            self.assertIsNone(c['medidas'])

    def test_wrong_units_tip_direction_and_list_order_rejected(self):
        config = a9.resolve()
        catalog = a9.read(ROOT / a9.SOURCE_PATHS[3])
        original_read = a9.read
        def with_catalog(candidate):
            def changed(path):
                return candidate if str(path).endswith('/catalogo.json') else original_read(path)
            return patch.object(a9, 'read', side_effect=changed)
        for mutation in ('units', 'order', 'tip', 'diameter'):
            cat = copy.deepcopy(catalog)
            if mutation == 'units':
                cat['unidades_stl'] = 'm'
            elif mutation == 'order':
                cat['boquillas_desmontables'].reverse()
            elif mutation == 'tip':
                cat['boquillas_desmontables'][0]['punta_mm'][1] += 1
            else:
                cat['boquillas_desmontables'][0]['interior_codo_mm'] = 1.8
            with with_catalog(cat), self.assertRaises(ValueError):
                a9.derive(config)

    def test_existing_record_preserved_and_no_measures_generated(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            a9.prepare(a9.resolve(), out)
            record = out / 'registro-ensayos.json'
            self.assertEqual(json.loads(record.read_text())['ensayos'], [])
            record.write_bytes(b'TEMPORARY TEST BYTES; not an actual trial\n')
            before = record.read_bytes()
            a9.prepare(a9.resolve(), out)
            self.assertEqual(record.read_bytes(), before)

    def test_failed_configuration_invalidates_previous_approvals(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            out = root / a9.OUTPUT
            out.mkdir(parents=True)
            for name in a9.APPROVALS:
                (out / name).write_text('{}')
            with zipfile.ZipFile(out / a9.ZIP, 'w') as archive:
                archive.writestr('old.txt', 'old delivery')
            (root / 'data').mkdir()
            (root / a9.CONFIG).write_text('{broken')
            with patch.object(a9, 'ROOT', root), self.assertRaises(json.JSONDecodeError):
                a9.run()
            self.assertEqual(a9.read(out / 'verificacion-flujo.json')['resultado'], 'fallido')
            for name in a9.APPROVALS:
                if name != 'verificacion-flujo.json':
                    self.assertFalse((out / name).exists(), name)
            self.assertEqual(len(list((root / 'outputs/historico').glob('*.zip'))), 1)


if __name__ == '__main__':
    unittest.main()
