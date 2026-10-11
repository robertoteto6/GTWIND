"""Behavioral requirements + bounded histories; all inputs are logical test cases."""
import copy
import itertools
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'cad'))
from corte_independiente_q4 import Cutoff, Inputs, Watchdog, base_events, dump, gate, resolve, scenarios, trace

C = resolve()
BASE = base_events(C)
START = BASE[-1][0]
LAST = max(t for t, change in BASE if change.get('wdi') is False)
COUNTS = {'historias': 0, 'pasos': 0, 'combinaciones_puerta': 0}


class Requirements(unittest.TestCase):
    def test_start_is_not_permission(self):
        for button in (True, False, None):
            rows = trace(C, [(0, {'peticion': True, 'rearme_fisico': button}), (100, {})])
            self.assertTrue(all(not r['en_modelado'] and r['enclavado'] for r in rows))

    def test_arm_is_separate_from_power_request(self):
        rows = trace(C, BASE)
        armed = next(r for r in rows if r['rearme_aceptado'])
        self.assertIs(armed['entradas']['peticion'], False)
        self.assertFalse(armed['en_modelado'])
        self.assertTrue(rows[-1]['en_modelado'])

    def test_stalled_high_low_or_unknown(self):
        for timeout in (170, 200, 230):
            for wdi in (True, False, None):
                rows = trace(C, BASE + [(START + 1, {'wdi': wdi}),
                    (LAST + timeout - 1, {}), (LAST + timeout, {})], timeout)
                self.assertTrue(rows[-2]['en_modelado'])
                self.assertFalse(rows[-1]['en_modelado'])
                self.assertTrue(rows[-1]['enclavado'])

    def test_watchdog_release_does_not_reenable(self):
        for reset in (170, 200, 230):
            rows = trace(C, BASE + [(LAST + 200, {}), (LAST + 200 + reset, {}),
                (LAST + 201 + reset, {'rearme_fisico': True})], reset=reset)
            self.assertTrue(rows[-2]['wdo_n'])
            self.assertTrue(rows[-1]['enclavado'])
            self.assertFalse(rows[-1]['en_modelado'])

    def test_pulse_between_observations_still_clears(self):
        rows = trace(C, BASE + [(LAST + 401, {})])
        self.assertTrue(rows[-1]['wdo_n'])
        self.assertTrue(rows[-1]['evento_watchdog'])
        self.assertFalse(rows[-1]['en_modelado'])

    def test_edge_at_expiry_does_not_beat_clear(self):
        rows = trace(C, BASE + [(LAST + 199, {'wdi': True}), (LAST + 200, {'wdi': False})])
        self.assertFalse(rows[-1]['en_modelado'])
        self.assertTrue(rows[-1]['evento_watchdog'])

    def test_rising_edges_only_do_not_feed(self):
        wd = Watchdog(200, 200)
        wd.step(0, True, False)
        wd.step(50, True, True)
        self.assertEqual(wd.step(200, True, True), (False, True, False))

    def test_partial_supplies_and_unknowns_cut_and_retain(self):
        for key in ('logica_valida', 'buck_valido', 'pg_hardware', 'reset_n', 'vigilante_listo', 'fault_n', 'peticion'):
            for level in (False, None):
                if key == 'peticion' and level is False:
                    continue  # Normal cancellation need not discard a valid permission.
                rows = trace(C, BASE + [(START + 1, {key: level}), (START + 2, {key: True})])
                self.assertFalse(rows[-2]['en_modelado'])
                self.assertTrue(rows[-2]['enclavado'])
                self.assertFalse(rows[-1]['en_modelado'])
                if level is None:
                    self.assertIsNone(rows[-2]['entradas'][key])

    def test_two_fresh_falls_required(self):
        for events in ([(0, {}), (100, {}), (101, {'rearme_fisico': True})],
                       [(0, {}), (49, {'wdi': True}), (50, {'wdi': False}),
                        (100, {}), (101, {'rearme_fisico': True})]):
            rows = trace(C, events)
            self.assertTrue(rows[-1]['enclavado'])
            self.assertFalse(rows[-1]['rearme_aceptado'])

    def test_button_held_during_recovery_requires_release(self):
        by_id = {s['id']: s for s in scenarios(C)}
        self.assertTrue(by_id['rearme_mantenido']['traza'][-1]['enclavado'])
        rows = by_id['rearme_y_reincidencia']['traza']
        self.assertEqual(sum(r['rearme_aceptado'] for r in rows), 2)
        self.assertTrue(rows[-3]['en_modelado'])
        self.assertFalse(rows[-1]['en_modelado'])
        self.assertTrue(rows[-1]['enclavado'])

    def test_fault_wins_over_manual_reset(self):
        rows = trace(C, BASE + [(START + 1, {'fault_n': False, 'peticion': False, 'rearme_fisico': True})])
        self.assertTrue(rows[-1]['enclavado'])
        self.assertFalse(rows[-1]['rearme_aceptado'])

    def test_heartbeat_in_another_task_is_a_coverage_gap(self):
        rows = next(s for s in scenarios(C) if s['id'] == 'fallo_latido_autonomo')['traza']
        self.assertTrue(rows[-1]['en_modelado'])

    def test_all_ternary_gate_states(self):
        for armed, values in itertools.product((False, True), itertools.product((True, False, None), repeat=6)):
            expected = armed and values == (True,) * 6
            self.assertIs(gate(armed, *values), expected)
            COUNTS['combinaciones_puerta'] += 1
        self.assertFalse(gate(True, 1, True))

    def test_event_histories_and_no_automatic_rearm(self):
        alphabet = ({'wdi': True}, {'wdi': False}, {'fault_n': False}, {'fault_n': True},
                    {'peticion': False}, {'peticion': True}, {'rearme_fisico': True},
                    {'rearme_fisico': False}, {'logica_valida': None})
        for timeout in (170, 200, 230):
            for history in itertools.product(alphabet, repeat=4):
                events = BASE + [(START + 60 * (n + 1), change) for n, change in enumerate(history)]
                rows = trace(C, events, timeout)
                COUNTS['historias'] += 1
                previous = rows[len(BASE) - 1]
                for row in rows[len(BASE):]:
                    COUNTS['pasos'] += 1
                    if row['en_modelado']:
                        for key in ('logica_valida', 'buck_valido', 'pg_hardware', 'reset_n',
                                    'vigilante_listo', 'fault_n', 'peticion'):
                            self.assertIs(row['entradas'][key], True)
                        self.assertIs(row['wdo_n'], True)
                        self.assertFalse(row['enclavado'])
                    if previous['enclavado'] and not row['rearme_aceptado']:
                        self.assertTrue(row['enclavado'])
                    if row['rearme_aceptado']:
                        self.assertIs(row['entradas']['peticion'], False)
                        self.assertFalse(row['en_modelado'])
                    self.assertFalse(row['senal_grove'] or row['atomizacion'])
                    previous = row

    def test_variants_keep_temporal_contract(self):
        for stable, period in ((101, 50), (20, 10), (90, 60)):
            c = copy.deepcopy(C)
            c['supuestos_ms'].update(estabilidad=stable, periodo_latido_max=period)
            rows = trace(c, base_events(c))
            self.assertTrue(rows[-1]['en_modelado'])

    def test_invalid_inputs_and_time(self):
        for value in (1, 0, 'false'):
            with self.assertRaises(ValueError):
                Cutoff(C).step(0, Inputs(wdi=value))
        m = Cutoff(C)
        m.step(100)
        with self.assertRaises(ValueError):
            m.step(99)
        with self.assertRaises(ValueError):
            Cutoff(C).step(float('nan'))


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Requirements)
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    if not result.wasSuccessful():
        sys.exit(1)
    out = ROOT / C['salida']
    dump(out / 'verificacion-modelo.json', dict(revision='C3-Q4', resultado='superado',
        pruebas=result.testsRun, **COUNTS, ensayos_fisicos=0, circuito_implementado=False))
