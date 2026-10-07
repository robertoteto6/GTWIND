"""Meaningful boundaries: changed bores reach CAD and hydraulics; invalid inputs fail."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'cad'))
from proyecto import ROOT, read, resolve
from boquillas_parametricas import cylinder, hydraulic, nozzle


class PilotTests(unittest.TestCase):
    def test_changed_bore_reaches_solid_and_network(self):
        active, baseline = resolve()
        changed = copy.deepcopy(read(ROOT / active['piloto']['configuracion']))
        old_diameter = baseline['parametros']['colas_mm'][0]
        new_diameter = 2.2 if old_diameter < 2 else 1.8
        changed['parametros']['colas_mm'] = baseline['parametros']['colas_mm'].copy()
        changed['parametros']['colas_mm'][0] = new_diameter
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'candidate.json'
            path.write_text(json.dumps(changed))
            _, candidate = resolve(path)
        # A probe between both bore sizes must distinguish the exported wall.
        probe = cylinder((old_diameter + new_diameter) / 2, 4, (0, 0, 2))
        old = nozzle(baseline['parametros'], baseline['parametros']['colas_mm'][0])
        new = nozzle(candidate['parametros'], candidate['parametros']['colas_mm'][0])
        narrower, wider = (old, new) if old_diameter < new_diameter else (new, old)
        self.assertGreater(narrower.intersect(probe).Volume(), .01)
        self.assertLess(wider.intersect(probe).Volume(), 1e-6)
        before, after = hydraulic(active, baseline), hydraulic(active, candidate)
        self.assertEqual(after['colas_mm'], candidate['parametros']['colas_mm'])
        self.assertNotEqual(before['escenarios'][1]['objetivo']['ramales'][0]['caudal_l_min'],
                            after['escenarios'][1]['objetivo']['ramales'][0]['caudal_l_min'])

    def test_invalid_diameters_do_not_generate(self):
        active, _ = resolve()
        for bad in ([0, 2, 2, 2, 2], [True, 2, 2, 2, 2], [float('nan'), 2, 2, 2, 2],
                    [4, 2, 2, 2, 2], [2, 2], [None, 2, 2, 2, 2]):
            with self.subTest(bad=bad), tempfile.TemporaryDirectory() as directory:
                c = read(ROOT / active['piloto']['configuracion'])
                c['parametros']['colas_mm'] = bad
                path = Path(directory) / 'candidate.json'
                path.write_text(json.dumps(c))
                with self.assertRaises(ValueError):
                    resolve(path)

    def test_wrong_units_rejected(self):
        active, _ = resolve()
        c = read(ROOT / active['piloto']['configuracion'])
        c['unidades'] = 'm'
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'candidate.json'
            path.write_text(json.dumps(c))
            with self.assertRaises(ValueError):
                resolve(path)


if __name__ == '__main__':
    unittest.main()
