"""P5: real exported geometry, blocked ducts and reserved outputs must fail."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'cad'))
import cadquery as cq
import trimesh
from proyecto import ROOT, read
import distribuidor_parametrico_p5 as p5
import campana_parametrica as p2
from boquillas_parametricas import cylinder


class ManifoldTests(unittest.TestCase):
    def test_sources_units_permissions_and_history(self):
        original = read(ROOT / p5.CONFIG)
        variants = []
        for key, value in [('unidades', 'm'), ('referencia', 'C3-M11'),
                           ('salida', 'outputs/c3-entrada-boquillas-20261007'),
                           ('fabricacion_liberada', True), ('niebla_habilitada', True)]:
            c = copy.deepcopy(original)
            c[key] = value
            variants.append(c)
        c = copy.deepcopy(original)
        c['fuentes'].pop()
        variants.append(c)
        c = copy.deepcopy(original)
        c['fuentes'][0]['sha256'] = '0' * 64
        variants.append(c)
        for c in variants:
            with tempfile.TemporaryDirectory() as d:
                path = Path(d) / 'config.json'
                path.write_text(json.dumps(c))
                with self.assertRaises(ValueError):
                    p5.resolve_inputs(path)

    def test_catalog_allows_only_true_analytic_parts(self):
        cat = read(ROOT / p5.OUTPUT / 'catalogo.json')
        report = read(ROOT / p5.OUTPUT / 'verificacion-conjunto.json')
        analytic = [e for e in cat['piezas'] if e['tipo'] == 'solido_parametrico']
        meshes = [e for e in cat['piezas'] if e['tipo'] == 'malla_referencia_m12']
        self.assertEqual((len(analytic), len(meshes)), (16, 81))
        self.assertEqual(len(report['servicios']), 18)
        self.assertEqual(len(report['modulo']['puertos']), 6)
        self.assertEqual(len(report['mantenimiento']) + len(report['modulo']['mantenimiento']), 15)
        self.assertEqual(report['fijaciones'], 155)
        self.assertFalse(report['fabricacion_liberada'])
        self.assertFalse(report['encaje_fisico_validado'])
        for e in analytic:
            solid = cq.importers.importStep(str(ROOT / p5.OUTPUT / e['step'])).val()
            self.assertTrue(solid.isValid())
            self.assertEqual(len(solid.Solids()), 1)

    def test_plug_in_actual_cartridge_blocks_shared_lumen(self):
        active, c, _ = p5.resolve_inputs()
        cat, world, _ = p2.reference_assembly(active)
        solids, pockets = p5.module_solids(c, cat)
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            for name, s in solids.items():
                world[name] = p5.export_mesh(s, out / (name + '.stl'))
            plugged = solids['n2_cartucho_T3'].fuse(cylinder(3.3, .5, (76, 79, 64), (0, 1, 0))).clean()
            world['n2_cartucho_T3'] = p5.export_mesh(plugged, out / 'plugged.stl')
            with self.assertRaisesRegex(ValueError, 'bloqueado'):
                p5.module_checks(world, {}, c, pockets, out)

    def test_wrong_step_placement_cannot_pass_volume_check(self):
        active, c, _ = p5.resolve_inputs()
        cat, world, _ = p2.reference_assembly(active)
        solid = p5.module_solids(c, cat)[0]['n2_cartucho_T1']
        mesh = trimesh.load_mesh(ROOT / p5.OUTPUT / 'distribuidor/n2_cartucho_T1.stl')
        with self.assertRaisesRegex(ValueError, 'desplazado'):
            p5.part_check('T1', solid, solid.translate((1, 0, 0)), mesh, world['n2_cartucho_T1'])

    def test_increased_narrow_bore_rejected_by_wall_witness(self):
        active, c, _ = p5.resolve_inputs()
        cat, world, _ = p2.reference_assembly(active)
        solids, pockets = p5.module_solids(c, cat)
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            for name, s in solids.items():
                world[name] = p5.export_mesh(s, out / (name + '.stl'))
            widened = solids['n2_cartucho_T1'].cut(cylinder(3.8, 8.2, (52, 74.9, 64), (0, 1, 0))).clean()
            world['n2_cartucho_T1'] = p5.export_mesh(widened, out / 'widened.stl')
            with self.assertRaisesRegex(ValueError, 'Pared'):
                p5.module_checks(world, {}, c, pockets, out)


if __name__ == '__main__':
    unittest.main()
