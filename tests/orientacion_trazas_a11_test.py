"""A11 contracts: proposed geometry, inherited flow, and rejected false evidence."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'cad'))
import orientacion_trazas_a11 as a
from proyecto import read,ROOT

class DesignTests(unittest.TestCase):
    def test_contract_rejects_permission_source_and_measurement_changes(self):
        original=a.resolve()
        mutations=[('fabricacion_liberada',True),('niebla_habilitada',True),('sustituye_montaje',True),
            ('salida','outputs/simulacion-m12-a9-20261009'),('mecanica_referencia','C3-M6')]
        for key,value in mutations:
            c=copy.deepcopy(original);c[key]=value
            with tempfile.TemporaryDirectory() as d:
                p=Path(d)/'c.json';p.write_text(json.dumps(c))
                with self.assertRaises(ValueError):a.resolve(p)
        for kind in ('hash','missing','measurement','geometry'):
            c=copy.deepcopy(original)
            if kind=='hash':c['fuentes'][0]['sha256']='0'*64
            if kind=='missing':c['fuentes'].pop()
            if kind=='measurement':c['medidas']['presion_disponible_pa']=0
            if kind=='geometry':c['alternativas'][1]['elevacion_t2_mm']=100
            with tempfile.TemporaryDirectory() as d:
                p=Path(d)/'c.json';p.write_text(json.dumps(c))
                with self.assertRaises(ValueError):a.resolve(p)

    def test_layouts_keep_order_diameters_flow_and_reserve(self):
        campaign=a.derive(a.resolve());ref=campaign['casos'][0]['settings']
        for case in campaign['casos']:
            s=case['settings'];self.assertEqual([j['id'] for j in s['jets']],['T1','T2','T3','T4','T5'])
            self.assertEqual([j['v'] for j in s['jets']],[j['v'] for j in ref['jets']])
            self.assertTrue(all(j['diameter']==2 for j in s['jets']))
            self.assertEqual(s['jets'][0],ref['jets'][0]);self.assertEqual(s['jets'][2:],ref['jets'][2:])
            self.assertFalse(case['encaje_cad_validado'])
            self.assertAlmostEqual(sum(v*v for v in s['jets'][1]['direction']),1)
        self.assertEqual(campaign['casos'][0]['separacion_puntas_morro_supuesta_mm'],2)
        self.assertTrue(all(v is None for v in campaign['medidas'].values()))

    def test_all_calculations_are_current_balanced_and_label_proposals(self):
        results=read(ROOT/a.OUTPUT/'resultados-comparacion.json')
        self.assertEqual(len(results['results']),27)
        self.assertIsNone(results['diseno_seleccionado']);self.assertFalse(results['visibilidad_predicha'])
        for r in results['results']:
            self.assertTrue(r['allConverged']);self.assertLess(r['maxMass'],1e-5);self.assertLess(r['maxResidual'],2e-5)
            self.assertEqual(len(r['metrics']['sources']),5)
            for j in r['summary']['sources']:
                self.assertEqual(j['muestras']['emitted'],54);self.assertEqual(j['cohorte'],18)
                self.assertEqual(j['muestras']['emitted'],sum(j['muestras'][k] for k in ('active','car','wall','exited')))
                self.assertLessEqual(j['llegan_zona_trasera'],j['cohorte'])
            self.assertEqual(r['metrics']['studyRevision'],'A11-C3')
            if r['alternativa']!='REF':self.assertNotEqual(r['metrics']['mechanicalRevision'],'C3-M12')

if __name__=='__main__':unittest.main()
