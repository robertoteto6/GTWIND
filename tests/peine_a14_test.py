"""Contract and rejection tests. Artificial fields exist only in memory or temporary fixtures."""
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
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'cad'))
import peine_trazas_a14 as a
import revision_circuito_a13 as a13
from geometria_cfd_a12 import cylinder


def copy_inputs(root, config):
    for name in [e['ruta'] for e in config['fuentes']] + [a.CONFIG]:
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((a.ROOT / name).read_bytes())


def uniform_field(velocity, viscosity):
    """Synthetic air block over the whole exterior, in m: only for the trace reader."""
    import vtk
    from vtk.util.numpy_support import numpy_to_vtk
    grid = vtk.vtkImageData()
    grid.SetOrigin(0, 0, .08)
    grid.SetSpacing(.01, .01, .01)
    grid.SetDimensions(41, 25, 14)
    count = grid.GetNumberOfPoints()
    for name, values in (('U', np.tile(np.array(velocity, float), (count, 1))), ('nut', np.full(count, float(viscosity)))):
        array = numpy_to_vtk(np.ascontiguousarray(values), deep=True)
        array.SetName(name)
        grid.GetPointData().AddArray(array)
    return grid


class A14(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c, cls.c13, cls.c12, cls.base13, cls.variants = a.resolve()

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
        self.assertEqual([v['id'] for v in self.variants], ['M12', 'FINO', 'PANAL', 'CELDA'])
        self.assertEqual(self.base13['id'], 'E1S1')
        self.assertIsNone(self.c['diseno_seleccionado'])
        self.assertTrue(all(v is None for v in self.c['medidas'].values()))
        self.assertEqual(self.c13['condicion']['iteraciones'], 800)
        for v in self.variants[1:]:
            self.assertEqual([s['ramal'] for s in v['salidas']], list(a.BRANCHES))
            self.assertEqual(len(v['salidas_anadidas']), 9)
            self.assertEqual(len(v['piezas_retiradas']), 18)
        # Same outlets in both combs: only the support and its plane change. CELDA follows the cells.
        self.assertEqual(self.variants[2]['salidas'], self.variants[1]['salidas'])
        self.assertEqual(self.variants[2]['salidas_anadidas'], self.variants[1]['salidas_anadidas'])
        cells = self.variants[3]
        self.assertEqual((len(cells['panal_abierto_mm']), cells['soportes'], cells['punta_x_mm']), (11, [], 27))
        self.assertNotIn('panal_prolongado', [e['tipo'] for e in a.declaration(self.c, self.base13, cells)['elementos']])
        self.assertIn('panal_prolongado', [e['tipo'] for e in a.declaration(self.c, self.base13, self.variants[1])['elementos']])
        self.assertEqual(len(self.c['sondas_libres']['puntos']), 6)
        declared = a.declaration(self.c, self.base13, self.variants[1])
        self.assertEqual(declared['refinamiento_mm']['enderezador']['maximo_mm'][0], 58)
        self.assertIn('rejilla', declared['refinamiento_mm'])
        self.assertEqual(len(declared['piezas_retiradas']), len(self.base13['piezas_retiradas']) + 18)

    def test_changed_source_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            copy_inputs(root, self.c)
            a.resolve(root)
            with (root / a13.CONFIG).open('a') as handle:
                handle.write(' ')
            with self.assertRaisesRegex(ValueError, 'Fuente A14 cambiada'):
                a.resolve(root)

    def test_permissions_measures_and_reading(self):
        for key in ('sustituye_montaje', 'fabricacion_liberada', 'niebla_habilitada', 'validacion_fisica', 'cad_piezas_candidatas'):
            self.rejected(lambda c, key=key: c.update({key: True}), 'referencias o permisos')
        self.rejected(lambda c: c.update(diseno_seleccionado='PANAL'), 'referencias o permisos')
        self.rejected(lambda c: c.update(variante_base='E1'), 'referencias o permisos')
        self.rejected(lambda c: c['medidas'].update(visibilidad_trazas=1.), 'expediente de ensayo')
        self.rejected(lambda c: c['fuentes'].pop(0), 'cierre de fuentes')
        self.rejected(lambda c: c['paridad_control'].update(sha256_dominio='b096'), 'paridad del control')
        self.rejected(lambda c: c['paridad_control']['areas_m2'].pop('T3'), 'paridad del control')
        # A13 packages every registered source and rebuilds into an empty folder: nothing of its delivery is pinned.
        self.assertFalse([e['ruta'] for e in self.c['fuentes'] if e['ruta'].startswith(a13.OUTPUT)])
        self.rejected(lambda c: c['trazas']['clases_indice'].update(limpia_hasta=20), 'lectura de trazas')
        self.rejected(lambda c: c['trazas'].update(tramo_inicial_mm=0), 'lectura de trazas')
        self.rejected(lambda c: c['trazas'].update(distancia_impacto_mm=-1), 'lectura de trazas')
        self.rejected(lambda c: c['refinamiento_mm']['enderezador'].update(maximo_mm=[40, 224, 200]), 'zona fina')
        self.rejected(lambda c: c['sondas_libres']['puntos'][0].update(id='X1'), 'sondas libres')
        self.rejected(lambda c: c['sondas_libres']['puntos'][0].update(z_mm=300), 'fuera de la cámara')

    def test_variants(self):
        self.rejected(lambda c: c['variantes'][0].update(soportes=[]), 'control E1S1 sin cambios')
        self.rejected(lambda c: c['variantes'][1].update(control=True), 'control E1S1 sin cambios')
        self.rejected(lambda c: c['variantes'][1]['salidas'].reverse(), 'T1–T5 en orden')
        self.rejected(lambda c: c['variantes'][1]['salidas_anadidas'].append(dict(id='C15', y_mm=120, z_mm=100)), 'duplicada')
        # An outlet may not reach the assumed car, nor leave the chamber.
        self.rejected(lambda c: c['variantes'][1].update(punta_x_mm=60), 'entre el panal y el coche')
        self.rejected(lambda c: c['variantes'][1]['salidas'][0].update(y_mm=5), 'fuera de la cámara')
        self.rejected(lambda c: c['variantes'][1]['soportes'][0].update(tipo='malla'), 'Soporte candidato desconocido')
        self.rejected(lambda c: c['variantes'][1]['soportes'].append(dict(c['variantes'][1]['soportes'][0])), 'soporte duplicado')
        # The showcase may not grow: nothing is accepted outside 400 × 240 × 210 mm.
        self.rejected(lambda c: c['variantes'][1]['soportes'][0].update(z_mm=[90, 215]), 'fuera del exterior')
        self.rejected(lambda c: c['variantes'][2]['soportes'][1].update(minimo_mm=[-5, 47.3, 90]), 'fuera del exterior')
        self.rejected(lambda c: c['variantes'][3]['panal_abierto_mm'][0].update(maximo_mm=[25.5, 121.9, 90]), 'caja inválida')
        self.rejected(lambda c: c['variantes'][0].update(panal_abierto_mm=[]), 'control E1S1 sin cambios')

    def test_prism_and_needle(self):
        profile = self.variants[1]['soportes'][0]
        mesh = a.prism(profile)
        points = np.array(profile['contorno_xy_mm'])
        area = abs(np.dot(points[:, 0], np.roll(points[:, 1], -1)) - np.dot(points[:, 1], np.roll(points[:, 0], -1))) / 2
        self.assertTrue(math.isclose(mesh.volume, area * 98, rel_tol=1e-9))
        self.assertAlmostEqual(float(np.ptp(points[:, 1])), 4.)
        dent = copy.deepcopy(profile)
        dent['contorno_xy_mm'][3] = [41, 119.5]
        with self.assertRaisesRegex(ValueError, 'no convexo'):
            a.prism(dent)
        with self.assertRaisesRegex(ValueError, 'mal declarado'):
            a.prism(dict(id='x', contorno_xy_mm=[[0, 0], [1, 0]], z_mm=[0, 1]))
        # A needle is the Ø2 mouth A12 expects: same cap area tolerance as the registered nozzles.
        needle = cylinder(2, [45, 120, 115], [50, 120, 115], 40)
        cap = needle.triangles[np.all(np.abs(needle.triangles[:, :, 0] - 50) < 1e-6, axis=1)]
        cap_area = float(np.linalg.norm(np.cross(cap[:, 1] - cap[:, 0], cap[:, 2] - cap[:, 0]), axis=1).sum() / 2)
        self.assertTrue(math.isclose(cap_area, math.pi, rel_tol=.015))

    def test_support_may_not_enter_the_car_reserve(self):
        variant = copy.deepcopy(self.variants[1])
        variant['soportes'] = [dict(tipo='caja', id='intruso', minimo_mm=[50, 100, 95], maximo_mm=[60, 110, 120])]
        base = dict(boquillas=[], rellenos=[])
        with self.assertRaisesRegex(ValueError, 'reserva del coche'):
            a.variant_base(base, variant, [[55, 47.5, 94], [335, 192.5, 184]])
        own, notes, honeycomb = a.variant_base(base, self.variants[2], [[55, 47.5, 94], [335, 192.5, 184]])
        self.assertIsNone(honeycomb)
        self.assertEqual(len(own['rellenos']), 5 + 5)
        self.assertEqual([n['id'] for n in notes][0], 'carena_central')
        self.assertEqual(own['boquillas'][3], dict(ramal='T4', punta_mm=[40, 120, 170]))

    def test_outlets_and_probes(self):
        registered = dict(boquillas=[dict(ramal=b, punta_cad_mm=[53, 100 + i, 120]) for i, b in enumerate(a.BRANCHES)])
        control = a.outlets(self.c, self.variants[0], registered)
        self.assertEqual([o['tipo'] for o in control], ['activa'] * 5 + ['sonda'] * 6)
        self.assertTrue(all(o['punta_mm'][0] == 53 for o in control))
        comb = a.outlets(self.c, self.variants[2], registered)
        self.assertEqual([o['tipo'] for o in comb].count('anadida'), 9)
        self.assertTrue(all(o['punta_mm'][0] == 40 for o in comb))

    def test_trace_reading_on_artificial_fields(self):
        t, marks = self.c['trazas'], dict(capo=.1176 * 1000, techo=180.2, cola=305.3)
        outlet = dict(id='T2', tipo='activa', punta_mm=[40., 120., 115.])
        clean = a.trace(uniform_field([.3, 0, 0], 1.6e-5), outlet, t, marks, None, .3, 1.6e-5)
        self.assertTrue(clean['llega_a_cola'] and not clean['retrocede'])
        self.assertAlmostEqual(clean['velocidad_inicial_relativa'], 1., places=6)
        for value in clean['indice_dispersion'].values():
            self.assertAlmostEqual(value, 1., delta=.03)
        self.assertAlmostEqual(clean['paso_mm']['techo'][1], 115., places=3)
        self.assertLessEqual(max(p[0] for p in clean['camino_mm']), a.AIR[1][0])  # drawn only inside the chamber
        self.assertNotIn('clase', clean)  # the class needs the stability over the saved fields

        def label(row, stable=True, final=50.):
            return a.classify(dict(row, recorrido_estable=stable, distancia_final_coche_mm=final), t)
        self.assertEqual(label(clean), 'limpia')
        # A clean index is not enough: a path that changes between saved fields or goes back is not clean.
        self.assertEqual(label(clean, stable=False), 'agitada')
        self.assertEqual(label(dict(clean, retrocede=True)), 'agitada')
        # The index grows with the modelled viscosity and with the time spent, not with the label.
        self.assertEqual(label(a.trace(uniform_field([.3, 0, 0], 8e-5), outlet, t, marks, None, .3, 1.6e-5)), 'agitada')
        self.assertEqual(label(a.trace(uniform_field([.3, 0, 0], 4e-4), outlet, t, marks, None, .3, 1.6e-5)), 'revuelta')
        slow = a.trace(uniform_field([.1, 0, 0], 1.6e-5), outlet, t, marks, None, .3, 1.6e-5)
        self.assertAlmostEqual(slow['indice_dispersion']['techo'], 3., delta=.1)
        self.assertEqual(label(slow), 'agitada')
        back = a.trace(uniform_field([-.3, 0, 0], 1.6e-5), outlet, t, marks, None, .3, 1.6e-5)
        self.assertFalse(back['llega_a_cola'])
        self.assertTrue(back['retrocede'])
        self.assertIsNone(back['indice_dispersion']['techo'])
        self.assertEqual(label(back), 'no_llega')
        self.assertEqual(label(back, final=2.), 'impacta')
        with self.assertRaisesRegex(ValueError, 'fuera del aire'):
            a.trace(uniform_field([.3, 0, 0], 1.6e-5), dict(id='X', tipo='sonda', punta_mm=[40., 120., 400.]), t, marks, None, .3, 1.6e-5)
        near = a.trace(uniform_field([.3, 0, 0], 1.6e-5), outlet, t, marks, lambda p: 4., .3, 1.6e-5)
        self.assertAlmostEqual(near['distancia_minima_coche_mm'], 4.)
        self.assertAlmostEqual(near['distancia_final_coche_mm'], 4.)
        self.assertGreater(near['longitud_junto_al_coche_mm'], 300)

    def test_digest_counts_do_not_score(self):
        rows = [dict(tipo='activa', llega_a_cola=True, retrocede=False, clase='limpia', recorrido_estable=True,
                     velocidad_inicial_relativa=1., indice_dispersion=dict(techo=1.)),
                dict(tipo='activa', llega_a_cola=False, retrocede=True, clase='no_llega', recorrido_estable=False,
                     velocidad_inicial_relativa=.2, indice_dispersion=dict(techo=None)),
                dict(tipo='sonda', llega_a_cola=True, retrocede=False, clase='revuelta', recorrido_estable=True,
                     velocidad_inicial_relativa=.9, indice_dispersion=dict(techo=30.))]
        live = a.digest(rows, 'activa')
        self.assertEqual((live['salidas'], live['llegan_a_cola'], live['limpias'], live['no_llegan'], live['impactan']), (2, 1, 1, 1, 0))
        self.assertEqual(live['indice_dispersion_techo_mediana'], 1.)
        self.assertIsNone(a.digest(rows, 'anadida'))
        self.assertNotIn('puntuacion', live)

    def test_inlet_viscosity_is_read_from_the_generated_case(self):
        with tempfile.TemporaryDirectory() as temp:
            case = Path(temp)
            (case / '0').mkdir()
            (case / '0/k').write_text('entrada { type fixedValue; value uniform 1.35e-05; }\n')
            (case / '0/omega').write_text('entrada { type fixedValue; value uniform 0.84; }\n')
            self.assertAlmostEqual(a.inlet_viscosity(case), 1.35e-05 / .84)
            (case / '0/omega').write_text('entrada { type zeroGradient; }\n')
            with self.assertRaisesRegex(ValueError, 'Turbulencia de entrada'):
                a.inlet_viscosity(case)

    def test_failure_closes_the_delivery(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            out = root / a.OUTPUT
            out.mkdir(parents=True)
            with zipfile.ZipFile(out / a.PACKAGE, 'w') as z:
                z.writestr('anterior.txt', 'entrega anterior')
            (out / 'comparacion.json').write_text('{}')
            resolved = (self.c, self.c13, self.c12, self.base13, self.variants)
            with patch.object(a, 'ROOT', root), patch.object(a, 'resolve', return_value=resolved), \
                 patch.object(a, 'preserve', return_value={}), patch.object(a, 'closure', return_value=[]), \
                 patch.object(a, 'render_viewer'), patch.object(a, 'package') as package, \
                 patch.object(a, 'prepare', side_effect=RuntimeError('fallo de malla intencional')):
                with self.assertRaisesRegex(RuntimeError, 'A14 FALLIDO'):
                    a.run()
            self.assertFalse((out / a.PACKAGE).exists())
            self.assertFalse((out / 'comparacion.json').exists())
            self.assertEqual(len(list((root / 'outputs/historico').glob('*.zip'))), 1)
            check = a13.read(out / 'verificacion-cribado.json')
            self.assertFalse(check['aprobado'])
            self.assertEqual(check['variantes_aprobadas'], 0)
            self.assertIn('fallo de malla intencional', (out / 'INFORME.md').read_text())
            self.assertNotIn('| M12', (out / 'INFORME.md').read_text())
            self.assertEqual(package.call_args.args[-1]['resultado'], 'fallido')

    def test_isolated_source_closure_keeps_project_state(self):
        with tempfile.TemporaryDirectory(prefix='gtwind-a14-estado-test-') as temp:
            root = Path(temp)
            for name in a.closure(a.ROOT, self.c, self.c13, self.c12):
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(a.ROOT / name, target)
            result = subprocess.run([sys.executable, 'gtwind.py', 'estado'], cwd=root, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            state = json.loads(result.stdout)
            self.assertEqual(state['mecanica'], 'C3-M12')
            self.assertEqual(state['electronica'], 'C3-E1')
            self.assertEqual(state['estudio_peine_trazas']['estado_calculo'], 'pendiente')
            self.assertIsNone(state['estudio_peine_trazas']['diseno_seleccionado'])
            self.assertFalse(state['estudio_peine_trazas']['cad_piezas_candidatas'])

    def test_delivery_is_closed_and_selects_nothing(self):
        out = a.ROOT / a.OUTPUT
        if not (out / 'manifest.json').is_file():
            self.skipTest('Sin entrega A14 actual')
        manifest = a13.read(out / 'manifest.json')
        check = a13.read(out / 'verificacion-cribado.json')
        self.assertEqual(manifest['aprobado'], check['aprobado'])
        self.assertIsNone(manifest['diseno_seleccionado'])
        self.assertFalse(manifest['validacion_fisica'] or manifest['cad_piezas_candidatas'])
        self.assertEqual((out / a.PACKAGE).is_file(), manifest['aprobado'])
        self.assertEqual((out / a.FAILED).is_file(), not manifest['aprobado'])
        self.assertEqual((out / 'comparacion.json').is_file(), manifest['aprobado'])
        for name, digest in manifest['archivos'].items():
            if not name.startswith('casos/') and name != 'verificacion-reproduccion.json':
                self.assertEqual(a13.sha(out / name), digest, name)
        if manifest['aprobado']:
            report = a13.read(out / 'comparacion.json')
            self.assertEqual([v['id'] for v in report['variantes']], ['M12', 'FINO', 'PANAL', 'CELDA'])
            self.assertIsNone(report['diseno_seleccionado'])
            geometry = a13.read(out / 'geometria-comparada.json')
            self.assertTrue(geometry['variantes'][0]['paridad_con_a13'])
            # No candidate occupies more of the section than the registered masts.
            occupied = [v['seccion_libre_minima']['fraccion_ocupada'] for v in geometry['variantes']]
            self.assertLess(max(occupied[1:]), occupied[0])
            self.assertEqual(geometry['variantes'][3]['panal']['celdas_abiertas'], 11)
            self.assertEqual(geometry['variantes'][3]['soportes'], [])


if __name__ == '__main__':
    unittest.main()
