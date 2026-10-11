"""Reject changed references, units, occupied outputs and blocked actual STEP bores."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'cad'))
from proyecto import ROOT, read, resolve_campana
from campana_parametrica import hood, cylinder, verify


class HoodTests(unittest.TestCase):
    def test_invalid_inputs_and_reserved_output_rejected(self):
        active, _ = resolve_campana()
        config = read(ROOT / active['piloto_campana']['configuracion'])
        variants = []
        for field, value in [('unidades', 'm'), ('referencia', 'C3-M11'),
                             ('salida', active['mecanica']['salida']),
                             ('salida', read(ROOT / active['piloto']['configuracion'])['salida'])]:
            changed = copy.deepcopy(config)
            changed[field] = value
            variants.append(changed)
        for value in (0, True, float('nan'), .1):
            changed = copy.deepcopy(config)
            changed['parametros']['tolerancia_exportacion_mm'] = value
            variants.append(changed)
        changed = copy.deepcopy(config)
        changed['fuentes'][0]['sha256'] = '0' * 64
        variants.append(changed)
        for changed in variants:
            with self.subTest(changed=changed), tempfile.TemporaryDirectory() as directory:
                p = Path(directory) / 'config.json'
                p.write_text(json.dumps(changed))
                with self.assertRaises(ValueError):
                    resolve_campana(p)

    def test_blocked_inlet_detected_in_reloaded_step(self):
        active, config = resolve_campana()
        # Corrupted candidate and probes live only in a temporary folder.
        import cadquery as cq
        from campana_parametrica import digital_checks
        solid = hood(config).fuse(cylinder(4, 1, [90, 225, 77], [0, 1, 0])).clean()
        with tempfile.TemporaryDirectory() as directory:
            step_path = Path(directory) / 'blocked.step'
            cq.exporters.export(solid, str(step_path))
            reloaded = cq.importers.importStep(str(step_path)).val()
            # Use the delivered exterior so the check must inspect the STEP
            # lumen itself, instead of stopping on the symmetric-volume check.
            import trimesh
            mesh = trimesh.load_mesh(ROOT / config['salida'] / 'campana_deposito.stl')
            with self.assertRaisesRegex(ValueError, 'Paso interior bloqueado: entrada_aire'):
                digital_checks(active, config, reloaded, mesh)

    def test_modified_export_rejected(self):
        active, config = resolve_campana()
        import campana_parametrica
        with patch.object(campana_parametrica, 'sha', return_value='0' * 64):
            with self.assertRaisesRegex(ValueError, 'Exportación P2 modificada'):
                verify(active, config)


if __name__ == '__main__':
    unittest.main()
