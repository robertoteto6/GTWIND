"""Contract and rejection tests. Artificial solver rows exist only in temporary fixtures."""
import copy
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import numpy as np
import trimesh
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'cad'))
import circuito_aire_a12 as a12
import openfoam_a12 as of
import revision_circuito_a13 as a
from geometria_cfd_a12 import box, nominal_envelopes


def copy_inputs(root, config):
    for name in [e['ruta'] for e in config['fuentes']] + [a.CONFIG]:
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((a.ROOT / name).read_bytes())


class A13(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c, cls.c12, cls.variants = a.resolve()

    def rejected(self, change, message):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            copy_inputs(root, self.c)
            config = copy.deepcopy(self.c)
            change(config)
            (root / a.CONFIG).write_text(json.dumps(config))
            with self.assertRaisesRegex(ValueError, message):
                a.resolve(root)

    def test_contract(self):
        self.assertEqual([v['id'] for v in self.variants], ['REF', 'E1', 'S1', 'E1S1'])
        self.assertIsNone(self.c['diseno_seleccionado'])
        self.assertTrue(all(v is None for v in self.c['medidas'].values()))
        self.assertEqual(self.c['condicion']['iteraciones'], 800)
        sett = a.setting(self.c, self.c12, a12.derive(a.ROOT, self.c12), self.variants[0])
        self.assertEqual(sett['malla'], 0)
        self.assertAlmostEqual(sett['caudal_principal_m3_s'], .0078975, places=15)
        self.assertAlmostEqual(sett['caudal_fan_m3_s'], .007902231691691753, places=15)
        self.assertEqual(a.numerics_config(self.c, self.c12)['criterios']['iteraciones_max'], 800)
        self.assertEqual(self.c12['criterios']['iteraciones_max'], 4000)

    def test_changed_source_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            copy_inputs(root, self.c)
            a.resolve(root)
            (root / self.c['ventilador_nominal']['fuente_proyecto']).write_text('{}')
            with self.assertRaisesRegex(ValueError, 'Fuente A13 cambiada'):
                a.resolve(root)

    def test_permissions_measures_and_criteria(self):
        for key in ('sustituye_montaje', 'fabricacion_liberada', 'niebla_habilitada', 'validacion_fisica', 'cad_piezas_candidatas'):
            self.rejected(lambda c, key=key: c.update({key: True}), 'permisos')
        self.rejected(lambda c: c.update(diseno_seleccionado='E1S1'), 'permisos')
        self.rejected(lambda c: c['medidas'].update(presion_disponible_pa=0), 'expediente de ensayo')
        self.rejected(lambda c: c['criterios'].update(deriva_presion_max=.2), 'no relajar')
        self.rejected(lambda c: c['criterios'].update(factor_diferencia_minima=1), 'no relajar')
        self.rejected(lambda c: c['criterios'].update(error_balance_max=.01), 'no relajar')
        self.rejected(lambda c: c['condicion'].update(iteraciones=300), 'fuera del plan')
        self.rejected(lambda c: c['condicion'].update(velocidad_equivalente_m_s=.35), 'fuera del plan')
        self.rejected(lambda c: c['fuentes'].pop(0), 'cierre de fuentes')

    def test_variants(self):
        self.rejected(lambda c: c['variantes'][0].update(piezas_retiradas=['rejilla_salida_vertical']), 'control M12 sin cambios')
        self.rejected(lambda c: c['variantes'][3].update(control=True), 'control M12 sin cambios')
        self.rejected(lambda c: c['variantes'][3].update(combina=['E1', 'REF']), 'combinación inválida')
        self.rejected(lambda c: c['variantes'][2]['envolventes_anadidas'][0].update(maximo_mm=[398, 56, 300]), 'fuera del exterior')
        self.rejected(lambda c: c['variantes'][2]['cortes_material_mm'][0].update(minimo_mm=[399, 16, 89.9]), 'caja inválida')
        both = self.variants[3]
        for key in a.LISTS:
            self.assertEqual(len(both.get(key, [])), len(self.variants[1].get(key, [])) + len(self.variants[2].get(key, [])))
        self.assertEqual(set(both['refinamiento_mm']), {'enderezador', 'rejilla'})

    def test_envelopes(self):
        _, nominal = nominal_envelopes()
        boxes, flow = a.envelope(self.variants[0])
        self.assertAlmostEqual(flow.volume, nominal.volume, delta=1e-6 * nominal.volume)
        names = {n for n, _, _ in a.envelope(self.variants[1])[0]}
        self.assertFalse({'boca_entrada', 'subida_entrada', 'plenum_entrada'} & names)
        self.assertIn('entrada_frontal', names)
        with self.assertRaisesRegex(ValueError, 'desconocida'):
            a.envelope(dict(id='X1', envolventes_retiradas=['inexistente']))
        with self.assertRaisesRegex(ValueError, 'duplicada'):
            a.envelope(dict(id='X1', envolventes_anadidas=[dict(id='camara', minimo_mm=[0, 0, 0], maximo_mm=[1, 1, 1])]))

    def test_open_area_and_elements(self):
        solid = a.manifold(box([0, 0, 0], [10, 20, 30]))
        for axis, expected in enumerate((600, 300, 200)):
            self.assertAlmostEqual(a.open_area(solid, axis, 5), expected, places=3)
        self.assertAlmostEqual(a.open_area(solid, 0, 5, (-a.BIG, -a.BIG, 10), (a.BIG, a.BIG, a.BIG)), 400, places=3)
        entry = next(e for e in self.variants[2]['elementos'] if e['tipo'] == 'rejilla_lamas')
        mesh, note = a.slatted_grille(entry)
        self.assertTrue(mesh.is_volume)
        plate = (entry['maximo_mm'][1] - entry['minimo_mm'][1]) * (entry['maximo_mm'][2] - entry['minimo_mm'][2])
        self.assertAlmostEqual(plate - a.open_area(a.manifold(mesh), 0, 377), note['area_abierta_nominal_mm2'], delta=.5)
        self.assertEqual(note['area_abierta_nominal_mm2'], 12276)
        with self.assertRaisesRegex(ValueError, 'fuera de la placa'):
            a.slatted_grille(dict(entry, huecos=13))
        with self.assertRaisesRegex(ValueError, 'incompatibles'):
            a.slatted_grille(dict(entry, nervios_y_mm=[68, 68.5]))
        # A tapered source is not a prismatic straightener stretch.
        cone = trimesh.creation.cone(radius=40, height=30, sections=48)
        cone.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], [1, 0, 0]))
        cone.apply_translation([0, 120, 145])
        honeycomb = dict(tipo='panal_prolongado', id='p', piezas_origen=['cono'], tramo_origen_x_mm=[5, 15],
                         ventana_min_yz_mm=[16, 90], ventana_max_yz_mm=[224, 200], destino_x_mm=[1, 25])
        with self.assertRaisesRegex(ValueError, 'no prismático'):
            a.stretched_honeycomb(honeycomb, dict(cono=union_single(cone)))
        prism = dict(a=box([0, 100, 100], [30, 110, 140]), b=box([0, 150, 100], [30, 160, 140]))
        mesh, note = a.stretched_honeycomb(dict(honeycomb, piezas_origen=['a', 'b']), prism)
        np.testing.assert_allclose(mesh.bounds[:, 0], [1, 25], atol=1e-9)
        self.assertAlmostEqual(mesh.volume, 2 * 10 * 40 * 24, places=4)
        self.assertAlmostEqual(note['porosidad'], 1 - 800 / (208 * 110))

    def test_imposed_discharge_dictionaries(self):
        cfg = a.numerics_config(self.c, self.c12)
        sett = a.setting(self.c, self.c12, a12.derive(a.ROOT, self.c12), self.variants[0])
        patches = {name: name for name in a.PORTS}
        areas = {name: 1e-4 for name in a.PORTS}
        with tempfile.TemporaryDirectory() as temp:
            case = Path(temp)
            of.write_fields(case, cfg, sett, patches, areas)
            of.numerics(case, cfg, patches)
            a.apply_discharge(case, sett, patches)
            velocity, pressure = (case / '0/U').read_text(), (case / '0/p').read_text()
            self.assertIn('salida { type flowRateOutletVelocity; volumetricFlowRate constant 0.007902231691691753;', velocity)
            self.assertIn('entrada { type pressureInletOutletVelocity;', velocity)
            self.assertIn('salida { type zeroGradient; }', pressure)
            self.assertIn('entrada { type totalPressure; p0 uniform 0;', pressure)
            control = (case / 'system/controlDict').read_text()
            self.assertIn('endTime 800;', control)
            self.assertEqual(control.count('p_salida'), 1)
            self.assertNotIn('meanVelocityForce', (case / 'system/fvConstraints').read_text())
            with self.assertRaisesRegex(ValueError, 'inesperado'):
                a.apply_discharge(case, sett, patches)

    def test_refinement_zone_must_exist(self):
        with tempfile.TemporaryDirectory() as temp:
            case = Path(temp)
            path = case / 'system/snappyHexMeshDict'
            path.parent.mkdir(parents=True)
            path.write_text('rejilla { type searchableBox; min (0.374 0.056 0.089); max (0.38 0.184 0.201); }')
            a.refine(case, self.variants[2])
            self.assertEqual(path.read_text(), 'rejilla { type searchableBox; min (0.374 0.016 0.089); max (0.38 0.224 0.201); }')
            with self.assertRaisesRegex(ValueError, 'no encontrada'):
                a.refine(case, self.variants[1])

    def fixture(self, case, sett, pressure, outlet=None, residual='1e-3'):
        """Synthetic integral series for criteria tests only; never a delivery."""
        flows = dict(salida=outlet if outlet is not None else sett['caudal_fan_m3_s'],
                     **{'T' + str(i + 1): -q for i, q in enumerate(sett['caudales_boquillas_m3_s'])})
        flows['entrada'] = -(sett['caudal_fan_m3_s'] - sum(sett['caudales_boquillas_m3_s']))
        times = range(10, 801, 10)
        for name, value in flows.items():
            path = case / 'postProcessing' / ('flux_' + name) / '0/surfaceFieldValue.dat'
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('# Time sum(phi)\n' + ''.join(f'{t}\t{value!r}\n' for t in times))
        path = case / 'postProcessing/p_salida/0/surfaceFieldValue.dat'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('# Time areaAverage(p)\n' + ''.join(f'{t}\t{pressure(t)!r}\n' for t in times))
        (case / 'logs').mkdir(exist_ok=True)
        (case / 'logs/solver.log').write_text(''.join(
            f'\nTime = {t}s\nsmoothSolver:  Solving for Ux, Initial residual = {residual}, Final residual = 1e-5\n' for t in range(1, 801)))

    def test_acceptance_criteria(self):
        cfg = a.numerics_config(self.c, self.c12)
        sett = a.setting(self.c, self.c12, a12.derive(a.ROOT, self.c12), self.variants[0])
        with tempfile.TemporaryDirectory() as temp:
            case = Path(temp)
            self.fixture(case, sett, lambda t: -50 + .5 * math.sin(t / 30))
            result = a.acceptance(case, self.c, cfg, sett)
            self.assertTrue(result['aprobado'])
            self.assertIsNone(result['tiempo_fisico_s'])
            self.assertAlmostEqual(result['presion_estatica_descarga_pa']['media_ventana'], -60, delta=.6)
            self.assertEqual(result['residuos_iniciales_max_ventana'], {'Ux': .001})
            # High residuals alone do not reject: they are a declared, recorded incidence.
            self.fixture(case, sett, lambda t: -50, residual='5e-2')
            self.assertTrue(a.acceptance(case, self.c, cfg, sett)['aprobado'])
            self.fixture(case, sett, lambda t: -50 - t / 20)
            with self.assertRaisesRegex(ValueError, 'estabilidad de la presión'):
                a.acceptance(case, self.c, cfg, sett)
            self.assertFalse(a.read(case / 'verificacion-integrales.json')['aprobado'])
            self.fixture(case, sett, lambda t: -50, outlet=sett['caudal_fan_m3_s'] * 1.01)
            with self.assertRaisesRegex(ValueError, 'balance global, caudales impuestos'):
                a.acceptance(case, self.c, cfg, sett)
            (case / 'postProcessing/flux_T3/0/surfaceFieldValue.dat').write_text('# vacío\n')
            with self.assertRaisesRegex(ValueError, 'Falta serie calculada'):
                a.acceptance(case, self.c, cfg, sett)

    def test_fan_estimate_is_an_assumption(self):
        flow = .0079
        hard = a.fan_estimate(self.c, a.ROOT, 71., flow)
        easy = a.fan_estimate(self.c, a.ROOT, 10., flow)
        self.assertEqual(hard['clasificacion'], 'estimacion_supuesta')
        self.assertFalse(hard['objetivo_alcanzable_a_regimen_nominal'])
        self.assertTrue(easy['objetivo_alcanzable_a_regimen_nominal'])
        self.assertAlmostEqual(hard['presion_maxima_nominal_pa'], 6.9 * 9.80665)
        for case, pressure in ((hard, 71.), (easy, 10.)):
            # At the estimated speed the straight nominal curve meets the circuit at the target flow.
            n, p_max, q_free = case['fraccion_regimen_para_objetivo'], case['presion_maxima_nominal_pa'], case['caudal_libre_nominal_m3_s']
            self.assertAlmostEqual(n * n * p_max - n * p_max / q_free * flow, pressure, places=9)
            q = case['velocidad_camara_a_regimen_nominal_m_s'] * a.CHAMBER[0] * a.CHAMBER[1]
            self.assertAlmostEqual(pressure * (q / flow) ** 2, p_max * (1 - q / q_free), places=9)

    def result(self, name, control, mean, low, high, backflow):
        section = lambda key, total: dict(id=key, presion_total_ponderada_pa=total)
        chamber = lambda value: dict(retroceso_medio_zona_coche=value, retroceso_maximo_zona_coche=value,
                                     tercio_inferior_medio_zona_coche=.3, tercio_superior_medio_zona_coche=.3)
        return dict(variante=name, nombre=name, control=control, caudal_fan_m3_s=.0079,
                    integrales=dict(presion_estatica_descarga_pa=dict(media_ventana=mean, minimo_ventana=low, maximo_ventana=high, final=mean)),
                    diagnostico=dict(secciones=[section('tras_panal', -20.), section('antes_rejilla', -25.)], camara=chamber(backflow[-1])),
                    estabilidad_camara=[dict(iteracion=i, **chamber(v)) for i, v in enumerate(backflow)])

    def test_differences_need_a_margin_over_the_oscillation(self):
        reference = self.result('REF', True, -70., -71., -69., [.40, .42, .41])
        report = a.compare(self.c, a.ROOT, [reference, self.result('X1', False, -30., -30.5, -29.5, [.05, .05, .05]),
                                           self.result('X2', False, -62., -63., -61., [.33, .34, .35])])
        ref, clear, marginal = report['variantes']
        self.assertIsNone(report['diseno_seleccionado'])
        self.assertNotIn('presion_respecto_control', ref)
        self.assertAlmostEqual(ref['perdida_hasta_camara_pa'] + ref['perdida_camara_pa'] + ref['perdida_desde_rejilla_pa'], 70.)
        self.assertAlmostEqual(clear['presion_respecto_control'], 30 / 70)
        self.assertTrue(clear['diferencia_presion_declarable'] and clear['diferencia_retroceso_declarable'])
        self.assertFalse(marginal['diferencia_presion_declarable'] or marginal['diferencia_retroceso_declarable'])

    def test_figures_are_not_rounded_into_other_values(self):
        self.assertEqual(a.percent(1.142), '114 %')
        self.assertEqual(a.percent(.0664), '6,6 %')
        self.assertEqual(a.percent(-.396), '-40 %')
        self.assertEqual(a.percent(None), '—')
        self.assertEqual(a.number(114.2, 3), '114')
        self.assertEqual(a.number(.2118), '0,212')
        self.assertEqual(a.number(None), '—')

    def test_reproduction_comparison_helper(self):
        self.assertTrue(a.close(dict(a=[1., None, 'x']), dict(a=[1. + 1e-12, None, 'x'])))
        self.assertFalse(a.close(dict(a=[1.]), dict(a=[1.001])))
        self.assertFalse(a.close(dict(a=1), dict(b=1)))
        self.assertFalse(a.close([None], [0.]))

    def test_failure_closes_the_delivery(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            out = root / a.OUTPUT
            out.mkdir(parents=True)
            with zipfile.ZipFile(out / a.PACKAGE, 'w') as z:
                z.writestr('anterior.txt', 'entrega anterior')
            (out / 'comparacion.json').write_text('{}')
            with patch.object(a, 'ROOT', root), patch.object(a, 'resolve', return_value=(self.c, self.c12, self.variants)), \
                 patch.object(a, 'preserve', return_value={}), patch.object(a, 'closure', return_value=[]), \
                 patch.object(a, 'render_viewer'), patch.object(a, 'package') as package, \
                 patch.object(a, 'prepare', side_effect=RuntimeError('fallo de malla intencional')):
                with self.assertRaisesRegex(RuntimeError, 'A13 FALLIDO'):
                    a.run()
            self.assertFalse((out / a.PACKAGE).exists())
            self.assertFalse((out / 'comparacion.json').exists())
            self.assertEqual(len(list((root / 'outputs/historico').glob('*.zip'))), 1)
            check = a.read(out / 'verificacion-cribado.json')
            self.assertFalse(check['aprobado'])
            self.assertEqual(check['variantes_aprobadas'], 0)
            self.assertIn('fallo de malla intencional', (out / 'INFORME.md').read_text())
            self.assertNotIn('| REF', (out / 'INFORME.md').read_text())
            self.assertEqual(package.call_args.args[-1]['resultado'], 'fallido')

    def test_isolated_source_closure_keeps_project_state(self):
        with tempfile.TemporaryDirectory(prefix='gtwind-a13-estado-test-') as temp:
            root = Path(temp)
            for name in a.closure(a.ROOT, self.c, self.c12):
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(a.ROOT / name, target)
            result = subprocess.run([sys.executable, 'gtwind.py', 'estado'], cwd=root, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            state = json.loads(result.stdout)
            self.assertEqual(state['mecanica'], 'C3-M12')
            self.assertEqual(state['electronica'], 'C3-E1')
            self.assertEqual(state['estudio_revision_circuito']['estado_calculo'], 'pendiente')
            self.assertIsNone(state['estudio_revision_circuito']['diseno_seleccionado'])

    def test_delivery_is_closed_and_selects_nothing(self):
        out = a.ROOT / a.OUTPUT
        if not (out / 'manifest.json').is_file():
            self.skipTest('Sin entrega A13 actual')
        manifest = a.read(out / 'manifest.json')
        check = a.read(out / 'verificacion-cribado.json')
        self.assertEqual(manifest['aprobado'], check['aprobado'])
        self.assertIsNone(manifest['diseno_seleccionado'])
        self.assertFalse(manifest['validacion_fisica'] or manifest['cad_piezas_candidatas'])
        self.assertEqual((out / a.PACKAGE).is_file(), manifest['aprobado'])
        self.assertEqual((out / a.FAILED).is_file(), not manifest['aprobado'])
        self.assertEqual((out / 'comparacion.json').is_file(), manifest['aprobado'])
        for name, digest in manifest['archivos'].items():
            if not name.startswith('casos/') and name != 'verificacion-reproduccion.json':
                self.assertEqual(a.sha(out / name), digest, name)
        if manifest['aprobado']:
            report = a.read(out / 'comparacion.json')
            self.assertEqual([v['id'] for v in report['variantes']], ['REF', 'E1', 'S1', 'E1S1'])
            self.assertIsNone(report['diseno_seleccionado'])
            geometry = a.read(out / 'geometria-comparada.json')
            self.assertTrue(geometry['variantes'][0]['paridad_con_a12'])
            self.assertFalse(any(v['reservas_atravesadas'] for v in geometry['variantes']))


def union_single(mesh):
    return trimesh.boolean.union([mesh, mesh], engine='manifold')


if __name__ == '__main__':
    unittest.main()
