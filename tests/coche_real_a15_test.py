"""Contract and rejection tests. Artificial results exist only in memory or temporary fixtures."""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'cad'))
import coche_real_a15 as a
import revision_circuito_a13 as a13


def copy_inputs(root, config):
    for name in [e['ruta'] for e in config['fuentes']] + [a.CONFIG]:
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((a.ROOT / name).read_bytes())


def solved(name, pressure, backflow, outlets):
    """Synthetic solved case with the fields `pair` reads."""
    return dict(variante=name,
                integrales=dict(presion_estatica_descarga_pa=dict(media_ventana=-pressure, maximo_ventana=-pressure + .1,
                                                                  minimo_ventana=-pressure - .1)),
                diagnostico=dict(camara=dict(retroceso_medio_zona_coche=backflow)),
                estabilidad_camara=[dict(retroceso_medio_zona_coche=backflow + d) for d in (-.002, 0, .002)],
                trazas=dict(salidas=outlets))


def outlet(name, kind, roof, cls, gap=4., near=100.):
    return dict(id=name, tipo=kind, clase=cls, paso_mm=dict(capo=[100, 120], techo=roof, cola=None),
                distancia_minima_coche_mm=gap, longitud_junto_al_coche_mm=near, indice_dispersion=dict(techo=.5))


class A15(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = a.resolve()

    def rejected(self, change, message):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            copy_inputs(root, self.r['c'])
            config = copy.deepcopy(self.r['c'])
            change(config)
            (root / a.CONFIG).write_text(json.dumps(config))
            with self.assertRaisesRegex(ValueError, message):
                a.resolve(root)

    def test_contract(self):
        variants = self.r['variantes']
        self.assertEqual([v['id'] for v in variants], ['M12S', 'M12R', 'CELDAS', 'CELDAR'])
        self.assertEqual([v['coche'] for v in variants], ['SUPUESTO', 'MALLA', 'SUPUESTO', 'MALLA'])
        self.assertEqual([v['referencia'] for v in variants], [True, False, False, False])
        self.assertEqual(self.r['parejas'], dict(M12=dict(SUPUESTO='M12S', MALLA='M12R'),
                                                 CELDA=dict(SUPUESTO='CELDAS', MALLA='CELDAR')))
        # Each variant is the A14 support, unchanged: same outlets and retired parts for both cars.
        supports = {v['id']: v for v in a.a14().resolve()[4]}
        for v in variants:
            for key in a.a14().CHANGES:
                self.assertEqual(v.get(key), supports[v['soporte']].get(key), v['id'] + ' ' + key)
            self.assertEqual(v['control'], supports[v['soporte']]['control'])
        self.assertEqual(self.r['base13']['id'], 'E1S1')
        self.assertEqual(self.r['carroceria']['id'], 'HURACAN-PERFORMANTE-MALLA')
        listed = {e['ruta'] for e in self.r['c']['fuentes']}
        self.assertTrue({e['ruta'] for e in self.r['c14']['fuentes']} <= listed)
        self.assertIn(self.r['carroceria']['malla']['ruta'], listed)

    def test_changed_source_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            copy_inputs(root, self.r['c'])
            with (root / self.r['carroceria']['malla']['ruta']).open('a') as mesh:
                mesh.write('v 0 0 0\n')
            with self.assertRaisesRegex(ValueError, 'Fuente A15 cambiada'):
                a.resolve(root)

    def test_permissions_measures_and_variants(self):
        self.rejected(lambda c: c.update(niebla_habilitada=True), 'permisos')
        self.rejected(lambda c: c.update(diseno_seleccionado='M12R'), 'permisos')
        self.rejected(lambda c: c['medidas'].update(dimensiones_miniatura_mm=[250, 110, 62]), 'expediente')
        self.rejected(lambda c: c['medidas'].update(velocidad_camara_m_s=0), 'expediente')  # a zero is not an unknown
        self.rejected(lambda c: c['variantes'][0].update(coche='MALLA'), 'control E1S1 con el coche supuesto')
        self.rejected(lambda c: c['variantes'][1].update(coche='SUPUESTO'), 'repetidos')
        self.rejected(lambda c: c['variantes'].pop(), 'dos coches')
        self.rejected(lambda c: c['variantes'][2].update(soporte='OTRO'), 'mal declarada')
        self.rejected(lambda c: c['variantes'][3].update(coche='MEDIDO'), 'mal declarada')
        self.rejected(lambda c: c['paridad_supuesto']['sha256_dominio'].pop('CELDA'), 'paridad')
        self.rejected(lambda c: c['refinamiento_coche'].update(nivel=1), 'zona fina')
        self.rejected(lambda c: c['refinamiento_coche'].update(nivel=2.5), 'zona fina')
        self.rejected(lambda c: c['comparacion'].update(desplazamiento_apreciable_mm=0), 'desplazamiento')
        self.rejected(lambda c: c['fuentes'].pop(), 'cierre|fijar')

    def test_car_zone_is_added_once_to_the_generated_dictionary(self):
        zone = self.r['c']['refinamiento_coche']
        with tempfile.TemporaryDirectory() as temp:
            case = Path(temp)
            (case / 'system').mkdir()
            path = case / 'system/snappyHexMeshDict'
            path.write_text('geometry { rejilla { type searchableBox; min (0 0 0); max (1 1 1); } }\n'
                            'refinementRegions { rejilla { mode inside; level 2; } };\n')
            a.refine_car(case, zone)
            text = path.read_text()
            self.assertIn('coche { type searchableBox; min (0.047 0.048 0.09); max (0.316 0.192 0.168); }', text)
            self.assertIn('coche { mode inside; level 2; }', text)
            self.assertEqual(text.count('rejilla'), 2)
            with self.assertRaisesRegex(ValueError, 'inesperado'):
                path.write_text('geometry { }\n')
                a.refine_car(case, zone)

    def test_pair_reads_the_change_of_car_outlet_by_outlet(self):
        reading = dict(desplazamiento_apreciable_mm=5, factor_diferencia_minima=2)
        before = solved('XS', 14., .08, [outlet('T1', 'activa', [120, 150], 'limpia'), outlet('T2', 'activa', [120, 160], 'limpia'),
                                         outlet('S11', 'sonda', None, 'impacta')])
        after = solved('XR', 14.1, .05, [outlet('T1', 'activa', [123, 154], 'limpia', gap=2.), outlet('T2', 'activa', [130, 160], 'agitada'),
                                         outlet('S11', 'sonda', [85, 150], 'limpia')])
        p = a.pair(reading, before, after)
        self.assertEqual((p['supuesto'], p['malla'], p['puntos'], p['cambian_de_clase']), ('XS', 'XR', 3, 2))
        self.assertEqual([o['desplazamiento_mm']['techo'] for o in p['salidas']], [5.0, 10.0, None])
        self.assertEqual(p['desplazamiento_techo_mm'], dict(mediana=7.5, maximo=10.0, apreciables=1, comparables=2))
        self.assertEqual(p['salidas'][0]['distancia_minima_coche_mm'], [4., 2.])
        self.assertEqual(p['clases']['SUPUESTO']['limpia'], 2)
        self.assertEqual(p['clases']['MALLA'], dict(limpia=2, agitada=1, revuelta=0, impacta=0, no_llega=0))
        # 0.1 Pa is inside the 0.2 Pa window of the synthetic cases; three points of backflow are not.
        self.assertFalse(p['diferencia_presion_declarable'])
        self.assertTrue(p['diferencia_retroceso_declarable'])
        self.assertFalse(a.pair(reading, before, solved('XR', 14., .083, after['trazas']['salidas']))['diferencia_retroceso_declarable'])

    def test_outlines_are_closed_drawings_in_cad_mm(self):
        base = dict(posicion_coche=[55., 120., 94.], dimensiones_coche=[250., 124., 64.])
        drawn = a.assumed_outline(base, a.ROOT)
        for view, axis, low, high in (('perfil', 1, 94, 158), ('planta', 1, 58, 182)):
            points = drawn[view]
            self.assertEqual(len(points) % 2, 0)
            self.assertTrue(all(55 <= p[0] <= 305 and low <= p[axis] <= high for p in points), view)

    def test_failure_closes_the_delivery(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            out = root / a.OUTPUT
            out.mkdir(parents=True)
            with zipfile.ZipFile(out / a.PACKAGE, 'w') as z:
                z.writestr('anterior.txt', 'entrega anterior')
            (out / 'comparacion.json').write_text('{}')
            with patch.object(a, 'ROOT', root), patch.object(a, 'resolve', return_value=self.r), \
                 patch.object(a, 'preserve', return_value={}), patch.object(a, 'closure', return_value=[]), \
                 patch.object(a, 'render_viewer'), patch.object(a, 'package') as package, \
                 patch.object(a, 'prepare', side_effect=RuntimeError('fallo de malla intencional')):
                with self.assertRaisesRegex(RuntimeError, 'A15 FALLIDO'):
                    a.run()
            self.assertFalse((out / a.PACKAGE).exists())
            self.assertFalse((out / 'comparacion.json').exists())
            self.assertEqual(len(list((root / 'outputs/historico').glob('*.zip'))), 1)
            check = a13.read(out / 'verificacion-cribado.json')
            self.assertFalse(check['aprobado'])
            self.assertEqual(check['variantes_aprobadas'], 0)
            self.assertIn('fallo de malla intencional', (out / 'INFORME.md').read_text())
            self.assertNotIn('| M12S', (out / 'INFORME.md').read_text())
            self.assertEqual(package.call_args.args[-1]['resultado'], 'fallido')

    def test_isolated_source_closure_keeps_project_state(self):
        with tempfile.TemporaryDirectory(prefix='gtwind-a15-estado-test-') as temp:
            root = Path(temp)
            for name in a.closure(a.ROOT, self.r):
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(a.ROOT / name, target)
            result = subprocess.run([sys.executable, 'gtwind.py', 'estado'], cwd=root, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            state = json.loads(result.stdout)
            self.assertEqual(state['mecanica'], 'C3-M12')
            self.assertEqual(state['electronica'], 'C3-E1')
            self.assertEqual(state['estudio_coche_real']['estado_calculo'], 'pendiente')
            self.assertIsNone(state['estudio_coche_real']['diseno_seleccionado'])
            self.assertFalse(state['estudio_coche_real']['validacion_fisica'])
            self.assertEqual(state['estudio_coche_real']['coche_para_estudios_nuevos'], 'MALLA')

    def test_delivery_is_closed_and_selects_no_design(self):
        out = a.ROOT / a.OUTPUT
        if not (out / 'manifest.json').is_file():
            self.skipTest('Sin entrega A15 actual')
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
            self.assertEqual([v['id'] for v in report['variantes']], ['M12S', 'M12R', 'CELDAS', 'CELDAR'])
            self.assertEqual(set(report['parejas']), {'M12', 'CELDA'})
            self.assertIsNone(report['diseno_seleccionado'])
            geometry = a13.read(out / 'geometria-comparada.json')
            by_id = {v['id']: v for v in geometry['variantes']}
            self.assertTrue(by_id['M12S']['paridad_con_a14'] and by_id['CELDAS']['paridad_con_a14'])
            # Same circuit and supports, another car: only the volume the car takes changes.
            for support, ids in report['orden_soportes'].items():
                self.assertEqual(sorted(ids), ['CELDA', 'M12'])
            for old, new in (('M12S', 'M12R'), ('CELDAS', 'CELDAR')):
                self.assertEqual(by_id[old]['seccion_libre_minima'], by_id[new]['seccion_libre_minima'])
                self.assertAlmostEqual((by_id[old]['volumen_m3'] - by_id[new]['volumen_m3']) * 1e9,
                                       by_id[new]['volumen_coche_restado_mm3'] - by_id[old]['volumen_coche_restado_mm3'], delta=1)
            self.assertFalse(geometry['validacion_fisica'])


if __name__ == '__main__':
    unittest.main()
