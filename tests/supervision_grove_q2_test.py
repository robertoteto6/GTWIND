"""Fault boundaries and delivery integrity; synthetic data stay in temporary folders."""
import copy
import itertools
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'cad'))
import supervision_grove_q2 as q
from proyecto import read, dump, sha


class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c, cls.out = q.resolve()
        cls.p = cls.c['supuestos_temporales_ms']

    def running(self):
        m = q.Supervisor(self.p)
        for t, i in [(0, q.Inputs()), (100, q.Inputs()), (101, q.Inputs(boton=True)), (102, q.Inputs())]:
            row = m.step(t, i)
        self.assertTrue(row['en_modelado'])
        return m

    def test_start_release_and_time_boundaries(self):
        m = q.Supervisor(self.p)
        self.assertFalse(m.step(0, q.Inputs())['en_modelado'])
        self.assertEqual(m.step(99, q.Inputs())['estado'], 'ESTABILIZANDO')
        self.assertEqual(m.step(100, q.Inputs())['estado'], 'ESPERA')
        self.assertTrue(m.step(101, q.Inputs(boton=True))['en_modelado'])
        self.assertEqual(m.step(150, q.Inputs())['estado'], 'ARRANQUE_SECO')
        self.assertEqual(m.step(151, q.Inputs())['estado'], 'LISTO_SECO')
        self.assertTrue(m.step(1100, q.Inputs())['en_modelado'])
        self.assertFalse(m.step(1101, q.Inputs())['en_modelado'])
        self.assertFalse(m.step(1200, q.Inputs())['en_modelado'])

    def test_no_cycle_from_held_button_or_new_instance(self):
        m = q.Supervisor(self.p)
        for t in (0, 100, 101, 200):
            self.assertFalse(m.step(t, q.Inputs(boton=True))['en_modelado'])
        m.step(201, q.Inputs())
        self.assertTrue(m.step(202, q.Inputs(boton=True))['en_modelado'])

    def test_no_start_without_dry_load(self):
        m = q.Supervisor(self.p)
        for t, button in [(0, False), (100, False), (101, True)]:
            self.assertFalse(m.step(t, q.Inputs(banco_seco=False, boton=button))['en_modelado'])

    def test_all_power_and_fault_levels_cut_active_cycle(self):
        for levels in itertools.product((True, False, None), repeat=4):
            if levels == (True, True, True, True):
                continue
            with self.subTest(levels=levels):
                m = self.running()
                row = m.step(103, q.Inputs(logica=levels[0], buck=levels[1], pg=levels[2], fault_n=levels[3], boton=True))
                self.assertFalse(row['en_modelado'])
                self.assertFalse(row['senal_grove'])
                self.assertFalse(row['atomizacion'])
                self.assertFalse(m.step(300, q.Inputs())['en_modelado'])

    def test_fault_and_button_concurrent_do_not_ack(self):
        m = self.running()
        self.assertEqual(m.step(103, q.Inputs(fault_n=False, boton=True))['estado'], 'FALLO')
        self.assertEqual(m.step(104, q.Inputs(boton=True))['estado'], 'FALLO')

    def test_manual_ack_accepts_low_fault_but_never_enables(self):
        m = self.running()
        m.step(103, q.Inputs(fault_n=False))
        row = m.step(104, q.Inputs(fault_n=False, boton=True))
        self.assertEqual(row['estado'], 'REARME')
        self.assertFalse(row['en_modelado'])
        m.step(105, q.Inputs())
        self.assertEqual(m.step(124, q.Inputs())['estado'], 'REARME')
        row = m.step(125, q.Inputs())
        self.assertEqual(row['estado'], 'ESPERA')
        self.assertFalse(row['en_modelado'])
        self.assertTrue(m.step(126, q.Inputs(boton=True))['en_modelado'])
        self.assertEqual(m.step(127, q.Inputs(fault_n=False))['estado'], 'FALLO')

    def test_ack_held_button_requires_release(self):
        m = self.running()
        m.step(103, q.Inputs(fault_n=False))
        m.step(104, q.Inputs(fault_n=False, boton=True))
        for t in (105, 125, 126, 200):
            self.assertFalse(m.step(t, q.Inputs(boton=True))['en_modelado'])
        m.step(201, q.Inputs())
        self.assertTrue(m.step(202, q.Inputs(boton=True))['en_modelado'])

    def test_rearm_fault_high_must_be_continuous(self):
        m = self.running()
        m.step(103, q.Inputs(fault_n=False))
        m.step(104, q.Inputs(boton=True, fault_n=False))
        m.step(105, q.Inputs())
        m.step(120, q.Inputs(fault_n=False))
        m.step(121, q.Inputs())
        self.assertEqual(m.step(140, q.Inputs())['estado'], 'REARME')
        self.assertEqual(m.step(141, q.Inputs())['estado'], 'ESPERA')

    def test_rearm_timeout_and_no_automatic_retry(self):
        m = self.running()
        m.step(103, q.Inputs(fault_n=False))
        m.step(104, q.Inputs(boton=True, fault_n=False))
        self.assertEqual(m.step(603, q.Inputs(fault_n=False))['estado'], 'REARME')
        row = m.step(604, q.Inputs(fault_n=False))
        self.assertEqual(row['estado'], 'FALLO')
        self.assertEqual(row['causa'], 'REARME_AGOTADO')
        self.assertFalse(m.step(1000, q.Inputs())['en_modelado'])

    def test_event_between_samples_reset_and_dry_load_removed(self):
        for v in ({'fallo_capturado': True}, {'reset': True}, {'banco_seco': False}):
            m = self.running()
            self.assertFalse(m.step(103, q.Inputs(**v))['en_modelado'])
            self.assertFalse(m.step(300, q.Inputs(boton=True))['en_modelado'])
            self.assertFalse(m.step(400, q.Inputs(boton=True))['en_modelado'])

    def test_variants_are_model_parameters_not_datasheet_timings(self):
        p = dict(estabilidad_ms=10, en_bajo_rearme_ms=40, confirmacion_fault_alto_ms=60,
                 espera_rearme_max_ms=700, observacion_arranque_ms=80, ciclo_seco_max_ms=1400)
        m = q.Supervisor(p)
        m.step(0, q.Inputs()); m.step(10, q.Inputs()); m.step(11, q.Inputs(boton=True))
        m.step(12, q.Inputs(fault_n=False)); m.step(13, q.Inputs(fault_n=False, boton=True))
        m.step(14, q.Inputs())
        self.assertEqual(m.step(73, q.Inputs())['estado'], 'REARME')
        self.assertEqual(m.step(74, q.Inputs())['estado'], 'ESPERA')

    def test_smallest_timing_variant_has_ordered_traces(self):
        p = dict(estabilidad_ms=1, en_bajo_rearme_ms=1, confirmacion_fault_alto_ms=1,
                 espera_rearme_max_ms=3, observacion_arranque_ms=1, ciclo_seco_max_ms=2)
        report = q.analyze({**self.c, 'supuestos_temporales_ms': p})
        for scenario in report['escenarios']:
            times = [r['ms'] for r in scenario['traza']]
            self.assertEqual(times, sorted(set(times)))
        rearm = next(s for s in report['escenarios'] if s['id'] == 'rearme_manual')
        self.assertEqual(rearm['traza'][-2]['estado'], 'ESPERA')

    def test_captured_fault_survives_partial_power_in_standby(self):
        m = q.Supervisor(self.p)
        m.step(0, q.Inputs(buck=False, fallo_capturado=True))
        m.step(1, q.Inputs())
        row = m.step(101, q.Inputs())
        self.assertEqual(row['estado'], 'FALLO')
        self.assertEqual(row['causa'], 'EVENTO_CAPTURADO')
        self.assertFalse(row['en_modelado'])

    def test_invalid_times_and_input_types(self):
        for t in (-1, 1.0, True):
            with self.assertRaises(ValueError): q.Supervisor(self.p).step(t, q.Inputs())
        m = q.Supervisor(self.p); m.step(0, q.Inputs())
        with self.assertRaises(ValueError): m.step(0, q.Inputs())
        with self.assertRaises(ValueError): q.Supervisor(self.p).step(0, q.Inputs(fault_n=1))
        for v in (0, -1, 1.5, True, None):
            p = {**self.p, 'estabilidad_ms': v}
            with self.assertRaises(ValueError): q.Supervisor(p)

    def test_exhaustive_short_sequences_remain_dry(self):
        choices = [q.Inputs(), q.Inputs(boton=True), q.Inputs(fault_n=False),
                   q.Inputs(pg=False), q.Inputs(fault_n=None),
                   q.Inputs(fallo_capturado=True), q.Inputs(reset=True)]
        count = 0
        for sequence in itertools.product(choices, repeat=4):
            m = self.running()
            for t, i in zip((103, 204, 305, 406), sequence):
                row = m.step(t, i); count += 1
                self.assertFalse(row['senal_grove']); self.assertFalse(row['atomizacion'])
                if row['en_modelado']:
                    self.assertIs(i.pg, True); self.assertIs(i.fault_n, True)
                    self.assertIsNone(row['causa']); self.assertFalse(i.reset)
                    self.assertIn(row['estado'], q.ACTIVE)
        self.assertEqual(count, 9604)

    def test_analysis_unknowns_and_all_scenarios(self):
        r = q.analyze(self.c)
        self.assertTrue(all(v is None for v in r['medidas'].values()))
        self.assertIsNone(r['gpio'])
        self.assertEqual(len(r['matriz_alimentacion']), 243)
        self.assertEqual(sum(x['en_requerido'] for x in r['matriz_alimentacion']), 1)
        self.assertEqual(len(r['escenarios']), 15)
        for scenario in r['escenarios']:
            self.assertEqual(scenario['tipo'], 'SIMULACION_LOGICA')
            for row in scenario['traza']:
                self.assertFalse(row['senal_grove']); self.assertFalse(row['atomizacion'])

    def workspace(self, work):
        names = q.INPUTS | {q.CONFIG, 'data/proyecto-activo.json', 'cad/proyecto.py',
            'cad/supervision_grove_q2.py', 'cad/visor_supervision_q2.html',
            'docs/35-supervision-grove-c3-q2.md', 'tests/supervision_grove_q2_test.py',
            'tests/supervision_grove_q2_visor_test.cjs'}
        for n in names:
            (work / n).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / n, work / n)
        out = work / q.OUTPUT; out.mkdir(parents=True)
        dump(out / 'parametros-resueltos.json', self.c)
        with zipfile.ZipFile(out / q.ZIP, 'w') as z:
            z.writestr('fuente-antigua.txt', 'Prueba exclusivamente temporal')
        return out

    def test_failed_delivery_invalidates_old_approvals_and_preserves_history(self):
        with tempfile.TemporaryDirectory(prefix='gtwind-q2-fallo-') as tmp:
            work = Path(tmp); out = self.workspace(work)
            old = sha(out / q.ZIP)
            for n in ('manifest.json', 'verificacion-modelo.json', 'verificacion-visor.json', 'verificacion-reproduccion.json'):
                dump(out / n, {'resultado': 'superado'})
            record = work / 'outputs/registro-temporal.json'
            record.write_bytes(b'{"lectura":null,"acumulacion":0}\n'); saved = record.read_bytes()
            code = "import sys;sys.path.insert(0,'cad');import supervision_grove_q2 as q\ndef fail(c):raise RuntimeError('Fallo temporal')\nq.analyze=fail\nq.run()"
            r = subprocess.run([sys.executable, '-c', code], cwd=work, capture_output=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertEqual(read(out / 'verificacion-flujo.json')['resultado'], 'fallido')
            for n in (q.ZIP, 'manifest.json', 'verificacion-modelo.json', 'verificacion-visor.json', 'verificacion-reproduccion.json'):
                self.assertFalse((out / n).exists())
            self.assertEqual(record.read_bytes(), saved)
            self.assertEqual(sha(next((work / 'outputs/historico').glob('*.zip'))), old)

    def test_changed_source_rejected_without_touching_delivery(self):
        with tempfile.TemporaryDirectory(prefix='gtwind-q2-fuente-') as tmp:
            work = Path(tmp); out = self.workspace(work)
            previous = sha(out / q.ZIP)
            (work / 'data/c3-electronica.json').write_text('{}\n')
            r = subprocess.run([sys.executable, 'cad/supervision_grove_q2.py'], cwd=work, capture_output=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertEqual(sha(out / q.ZIP), previous)
            self.assertFalse((out / 'verificacion-flujo.json').exists())

    def test_other_delivery_folder_rejected(self):
        with tempfile.TemporaryDirectory(prefix='gtwind-q2-salida-') as tmp:
            work = Path(tmp); out = self.workspace(work)
            c = read(work / q.CONFIG); c['salida'] = 'outputs/c3-entrada-boquillas-20261007'
            dump(work / q.CONFIG, c)
            previous = sha(out / q.ZIP)
            r = subprocess.run([sys.executable, 'cad/supervision_grove_q2.py'], cwd=work, capture_output=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertEqual(sha(out / q.ZIP), previous)


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Contract)
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    if result.wasSuccessful() and (Contract.out / 'analisis-supervision.json').is_file():
        dump(Contract.out / 'verificacion-modelo.json', dict(revision='C3-Q2', resultado='superado',
            pruebas=result.testsRun, secuencias_exhaustivas=2401, pasos_exhaustivos=9604,
            ensayos_fisicos=0, atomizacion=False))
    sys.exit(0 if result.wasSuccessful() else 1)
