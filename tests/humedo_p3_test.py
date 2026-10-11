"""P3 threshold semantics, unknowns, isolation, provenance and route consistency."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'cad'))
from proyecto import ROOT, read, resolve_humedo
from humedo_p3 import analyze, compare_level, ports, verify_report


class WetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.active, cls.config = resolve_humedo()
        cls.report = analyze(cls.active, cls.config)

    def resolve_modified(self, mutate):
        config = read(ROOT / self.active['estudio_humedo']['configuracion'])
        mutate(config)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'candidate.json'
            path.write_text(json.dumps(config))
            return resolve_humedo(path)[1]

    def test_thresholds_and_signed_distances(self):
        port = ports(self.config)[0]
        cases = [(74.9, 'por_debajo', .1), (75., 'en_borde_inferior', 0.),
                 (75.1, 'interseca_intervalo_z', -.1), (79., 'en_borde_superior', -4.),
                 (79.1, 'por_encima', -4.1)]
        for z, relation, distance in cases:
            with self.subTest(z=z):
                result = compare_level(z, port)
                self.assertEqual(relation, result['relacion'])
                self.assertAlmostEqual(distance, result['distancia_borde_inferior_mm'])
                self.assertFalse(result['contacto_agua_validado'])
        for value in (True, float('nan'), float('inf')):
            with self.assertRaises(ValueError):
                compare_level(value, port)

    def test_unknowns_and_zero_retained_without_operating_claims(self):
        config = self.resolve_modified(lambda c: c['medidas'].update(condensado_acumulado_ml=0,
            nivel_agua_minimo_z_mm=0, transductor_posicion_mm=[0, 0, 0]))
        report = analyze(self.active, config)
        self.assertEqual(report['medidas']['condensado_acumulado_ml'], 0)
        self.assertEqual(report['medidas']['nivel_agua_minimo_z_mm'], 0)
        self.assertEqual(report['medidas']['transductor_posicion_mm'], [0, 0, 0])
        self.assertIsNone(report['medidas']['transductor_diametro_mm'])
        self.assertIsNone(report['datos_nominales']['capacidad_util_ml'])
        self.assertIsNone(report['datos_nominales']['rango_operativo_llenado_mm'])
        self.assertEqual(report['completitud_fisica'], 'pendiente')
        self.assertFalse(report['interfaz_atomizador']['soporte_definido'])

    def test_rejected_configuration_and_output_isolation(self):
        changes = [('unidades', 'm'), ('referencia', 'C3-M11'), ('revision', 'C3-M13')]
        for key, value in changes:
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.resolve_modified(lambda c: c.update({key:value}))
        reserved = [self.active['mecanica']['salida'], 'outputs', 'outputs/historico/p3',
                    read(ROOT / self.active['piloto']['configuracion'])['salida'],
                    read(ROOT / self.active['piloto_campana']['configuracion'])['salida']]
        for folder in reserved + [p + '/p3' for p in reserved[:1]]:
            with self.subTest(folder=folder), self.assertRaises(ValueError):
                self.resolve_modified(lambda c: c.update(salida=folder))
        with self.assertRaises(ValueError):
            self.resolve_modified(lambda c: c['fuentes'][0].update(sha256='0'*64))
        with self.assertRaises(ValueError):
            self.resolve_modified(lambda c: c['fuentes'].pop())
        for field, value in [('condensado_acumulado_ml', -1), ('transductor_diametro_mm', 0),
                             ('comba_maxima_tubo_mm', True), ('cable_original_longitud_mm', float('nan')),
                             ('transductor_posicion_mm', [1, 2])]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.resolve_modified(lambda c: c['medidas'].update({field:value}))
        with self.assertRaises(ValueError):
            self.resolve_modified(lambda c: c['medidas'].update(nivel_agua_minimo_z_mm=80, nivel_agua_maximo_z_mm=70))

    def test_scene_units_ports_routes_and_pending_physics(self):
        n = self.report['datos_nominales']
        for row_mm, row_m in zip(n['vaso_limites_mundo_mm'], n['envolvente_glb_m']):
            for mm, m in zip(row_mm, row_m):
                self.assertAlmostEqual(mm, m*1000, places=8)
        for got, want in zip(n['rango_planos_estudio_mm'], [6,76]):
            self.assertAlmostEqual(got, want, places=5)
        routes = self.report['resultados_calculados']['condensado']
        self.assertEqual([r['id'] for r in routes], ['T1','T2','T3','T4','T5','COMUN'])
        for r, z in zip(routes, [64,44,32,20,8,64]):
            self.assertAlmostEqual(r['z_minimo_eje_mm'], z, places=6)
            self.assertFalse(r['drenaje_instalado'])
            self.assertIsNone(r['acumulacion_real_por_ruta_ml'])
        self.assertTrue(verify_report(self.report)['comprobaciones_superadas'])
        self.assertEqual(self.report['niebla'], 'OFF')
        self.assertEqual(self.report['ensayos_fisicos'], 0)

    def test_invalid_generated_result_detected(self):
        report = copy.deepcopy(self.report)
        report['datos_nominales']['envolvente_glb_m'][0][0] *= 1000
        with self.assertRaisesRegex(ValueError, 'Conversión'):
            verify_report(report)
        report = copy.deepcopy(self.report)
        report['datos_nominales']['puertos'][0]['intervalo_z_mm'] = [0,4]
        with self.assertRaisesRegex(ValueError, 'umbral'):
            verify_report(report)
        config = copy.deepcopy(self.config)
        config['parametros']['plano_estudio_z_mm'] = 100
        with self.assertRaisesRegex(ValueError, 'envolvente'):
            analyze(self.active, config)
        import humedo_p3
        original = humedo_p3.read
        def inconsistent(path):
            data = original(path)
            if str(path).endswith('inspeccion-condensado.json'):
                data['rutas'][0]['z_minimo_eje_mm'] += 1
            return data
        with patch.object(humedo_p3, 'read', side_effect=inconsistent), self.assertRaisesRegex(ValueError, 'divergente'):
            analyze(self.active, self.config)


if __name__ == '__main__':
    unittest.main()
