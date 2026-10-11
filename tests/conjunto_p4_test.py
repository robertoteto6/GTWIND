"""P4: reject unsafe inputs and real assembled interferences; propagate bores."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'cad'))
import numpy as np
import trimesh
from proyecto import ROOT, read, resolve
from conjunto_parametrico_p4 import resolve_inputs, installed_checks, guide_checks, check_native_placement
from campana_parametrica import reference_assembly
from boquillas_parametricas import nozzle, cylinder, hydraulic


class AssemblyTests(unittest.TestCase):
    def test_sources_units_permissions_and_reserved_output(self):
        base = read(ROOT / 'data/conjunto-parametrico-p4.json')
        variants = []
        for key, value in [('unidades', 'm'), ('referencia', 'C3-M11'),
                           ('salida', 'outputs/c3-entrada-boquillas-20261007'),
                           ('niebla_habilitada', True), ('fabricacion_liberada', True)]:
            c = copy.deepcopy(base)
            c[key] = value
            variants.append(c)
        c = copy.deepcopy(base)
        c['fuentes'][0]['sha256'] = '0' * 64
        variants.append(c)
        c = copy.deepcopy(base)
        c['fuentes'].pop()
        variants.append(c)
        for c in variants:
            with tempfile.TemporaryDirectory() as d:
                p = Path(d) / 'config.json'
                p.write_text(json.dumps(c))
                with self.assertRaises(ValueError):
                    resolve_inputs(p)

    def test_actual_overlap_rejected_but_contact_allowed(self):
        a = trimesh.creation.box([4, 4, 4])
        touching = a.copy().apply_translation([4, 0, 0])
        installed_checks({'A': a, 'B': touching}, {})
        overlapping = a.copy().apply_translation([3, 0, 0])
        with self.assertRaisesRegex(ValueError, 'Colisión'):
            installed_checks({'A': a, 'B': overlapping}, {})
        with self.assertRaisesRegex(ValueError, 'Colisión'):
            installed_checks({'A': a}, {'ref': overlapping})

    def test_candidate_brida_is_captured_by_delivered_guides(self):
        active, c = resolve_inputs()
        catalog, world, _ = reference_assembly(active)
        for spec in c['boquillas']['boquillas']:
            mesh = trimesh.load_mesh(ROOT / c['salida'] / 'boquillas' / (spec['id'] + '.stl'))
            world[spec['id']] = mesh.apply_translation(spec['centro_entrada_mm'])
        captured, checks = guide_checks(catalog, world)
        self.assertEqual(len(captured), 10)
        self.assertTrue(all(not r['interferencias'] for r in checks))
        # Moving one nozzle away loses retention and must fail.
        world[c['boquillas']['boquillas'][0]['id']].apply_translation([0, 8, 0])
        with self.assertRaisesRegex(ValueError, 'captura axial'):
            guide_checks(catalog, world)

    def test_same_order_drives_installed_cad_and_network_variant(self):
        active, c = resolve_inputs()
        base = c['boquillas']
        self.assertEqual([n['ramal'] for n in base['boquillas']], ['T1', 'T2', 'T3', 'T4', 'T5'])
        changed = copy.deepcopy(read(ROOT / 'data/cad-parametrico.json'))
        changed['parametros']['colas_mm'] = base['parametros']['colas_mm'].copy()
        old = changed['parametros']['colas_mm'][0]
        new = 2.2 if old < 2 else 1.8
        changed['parametros']['colas_mm'][0] = new
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / 'variant.json'
            config.write_text(json.dumps(changed))
            _, variant = resolve(config)
        origin = base['boquillas'][0]['centro_entrada_mm']
        a = nozzle(base['parametros'], old).translate(tuple(origin))
        b = nozzle(variant['parametros'], new).translate(tuple(origin))
        witness = cylinder((old + new) / 2, 4, np.asarray(origin) + [0, 0, 2])
        narrow, wide = (a, b) if old < new else (b, a)
        self.assertGreater(narrow.intersect(witness).Volume(), .01)
        self.assertLess(wide.intersect(witness).Volume(), 1e-6)
        before, after = hydraulic(active, base), hydraulic(active, variant)
        self.assertEqual(after['colas_mm'], variant['parametros']['colas_mm'])
        self.assertNotEqual(before['escenarios'][1]['objetivo']['ramales'][0]['caudal_l_min'],
                            after['escenarios'][1]['objetivo']['ramales'][0]['caudal_l_min'])

    def test_step_with_correct_volume_but_wrong_placement_rejected(self):
        import cadquery as cq
        active, c = resolve_inputs()
        p = c['boquillas']['parametros']
        solid = nozzle(p, p['colas_mm'][0])
        mesh = trimesh.load_mesh(ROOT / c['salida'] / 'boquillas/boquilla_1_45.stl')
        mesh.apply_translation([38, 50, 100])
        with self.assertRaisesRegex(ValueError, 'Posición'):
            check_native_placement(solid, {'T1': mesh}, {'T1': solid.Volume()})
        with tempfile.TemporaryDirectory() as directory:
            placed = solid.translate((38, 50, 100))
            path = Path(directory) / 'placed.step'
            cq.exporters.export(placed, str(path))
            loaded = cq.importers.importStep(str(path)).val()
            self.assertEqual(len(check_native_placement(loaded, {'T1': mesh}, {'T1': solid.Volume()})), 1)


if __name__ == '__main__':
    unittest.main()
