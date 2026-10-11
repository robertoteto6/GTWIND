"""Contract and rejection tests. Artificial solver rows exist only in temporary fixtures."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import shutil
import subprocess
import unittest
from unittest.mock import patch
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'cad'))
import circuito_aire_a12 as a
import openfoam_a12 as of
from geometria_cfd_a12 import checked_transform

class A12(unittest.TestCase):
    def setUp(self): self.c=a.resolve()
    def test_sources_and_unknowns(self):
        mini=a.read(a.ROOT/self.c['miniatura'])
        self.assertIsNone(mini['dimensiones_exactas_mm']); self.assertIsNone(mini['ancho_incluye_espejos'])
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            for e in self.c['fuentes']+[{'ruta':a.CONFIG}]:
                target=root/e['ruta'];target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes((a.ROOT/e['ruta']).read_bytes())
            (root/self.c['miniatura']).write_text('{}')
            with self.assertRaisesRegex(ValueError,'Fuente A12 cambiada'): a.resolve(root)
    def test_transform_units_and_order(self):
        checked_transform(np.eye(4)); bad=np.eye(4);bad[0,0]=.001
        with self.assertRaises(ValueError): checked_transform(bad)
        bad=np.eye(4);bad[0,3]=float('nan')
        with self.assertRaises(ValueError): checked_transform(bad)
        r=a.derive(a.ROOT,self.c)
        self.assertEqual([n['ramal'] for n in r['boquillas']],['T1','T2','T3','T4','T5'])
        self.assertEqual(r['boquillas'][0]['punta_si_m'],[.053,.05,.135])
        self.assertAlmostEqual(sum(r['caudales_boquillas_m3_s']),4.731691691753515e-6)
    def test_campaign(self):
        cases=of.campaign(self.c,a.derive(a.ROOT,self.c)); self.assertEqual(len(cases),9)
        self.assertEqual(len({c['id'] for c in cases}),9)
        np.testing.assert_allclose([c['caudal_principal_m3_s'] for c in cases[:3]],[.005265,.0078975,.01053],rtol=1e-14)
        self.assertEqual({c['malla'] for c in cases if c['u']==.3 and c['variante']=='HISTORICA' and c['modelo']=='kOmegaSST'},{0,1,2})
        self.assertEqual(sum(c['modelo']=='laminar' for c in cases),1)
    def test_analytic_rejects_bad_pressure(self):
        with tempfile.TemporaryDirectory() as temp:
            case=Path(temp); ref=of.analytic_case(case,self.c)
            self.assertAlmostEqual(ref['presion_analitica_pa'],.010300403664581547)
            p=case/'1000/uniform/fanIdealProperties';p.parent.mkdir(parents=True)
            p.write_text('gradient 1;')
            with self.assertRaisesRegex(ValueError,'error de presión'):of.validate_analytic(case,self.c,ref)
            p.write_text('gradient '+str(ref['presion_analitica_pa']/(1.2*.1))+';')
            self.assertTrue(of.validate_analytic(case,self.c,ref)['aprobado'])
    def test_disconnected_or_bad_mesh_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            case=Path(temp);log=case/'logs/checkMesh.log';log.parent.mkdir(parents=True)
            log.write_text('Mesh OK.\nNumber of regions: 2\n')
            with self.assertRaisesRegex(ValueError,'discontinuo'):of.mesh_acceptance(case,self.c)
            log.write_text('Number of regions: 1\nFailed 1 mesh checks\n')
            with self.assertRaisesRegex(ValueError,'no aprobada'):of.mesh_acceptance(case,self.c)
            concave=' ***Concave cells (using face planes) found, number of cells: 7\n'
            weight=' ***Faces with small interpolation weight (< 0.05) found, number of faces: 1\n'
            log.write_text('Number of regions: 1\n'+concave+weight+'Failed 2 mesh checks.\nEnd\n')
            with self.assertRaisesRegex(ValueError,'interpolation weight'):of.mesh_acceptance(case,self.c)
            log.write_text('Number of regions: 1\n'+concave+'Failed 2 mesh checks.\nEnd\n')
            with self.assertRaisesRegex(ValueError,'no aprobada'):of.mesh_acceptance(case,self.c)
            log.write_text('Number of regions: 1\n'+concave+'Failed 1 mesh checks.\n')
            with self.assertRaisesRegex(ValueError,'no aprobada'):of.mesh_acceptance(case,self.c)
            log.write_text('Number of regions: 1\n'+concave+'Failed 1 mesh checks.\nEnd\n')
            with self.assertRaises(FileNotFoundError):of.mesh_acceptance(case,self.c)  # reaches the port check
            self.assertEqual(len(a.read(case/'verificacion-malla.json')['incidencias_declaradas']),1)
    def test_balance_cannot_hide_one_wrong_nozzle(self):
        setting=of.campaign(self.c,a.derive(a.ROOT,self.c))[0]
        with tempfile.TemporaryDirectory() as temp:
            case=Path(temp);log=case/'logs/solver.log';log.parent.mkdir(parents=True)
            log.write_text('\nTime = 1\nInitial residual = 1e-8\n'*300)
            expected=setting['caudales_boquillas_m3_s'];q={'T'+str(i+1):-v for i,v in enumerate(expected)}
            q.update(entrada=-setting['caudal_principal_m3_s'],salida=setting['caudal_fan_m3_s'])
            q['T1']*=1.01; q['salida']-=q['T1']+expected[0]
            for name,value in q.items():
                f=case/'postProcessing'/('flux_'+name)/'0/surfaceFieldValue.dat';f.parent.mkdir(parents=True)
                f.write_text('\n'.join(str(t)+' '+str(value) for t in range(10,401,10)))
            with self.assertRaisesRegex(ValueError,'Balance o caudales'):of.acceptance(case,self.c,setting)
    def test_mesh_comparison_requires_distribution(self):
        from postproceso_cfd_a12 import compare_meshes
        results=[{'id':'M12-U030-SST-'+n+'-HISTORICA','presion_necesaria_pa':1,
                  'diagnostico':{'secciones':[{'id':'camara_1','reparto_3x3_m3_s':[1]*9}]}} for n in ('media','fina')]
        self.assertTrue(compare_meshes(results,self.c)['aprobado'])
        results[0]['diagnostico']['secciones'][0]['reparto_3x3_m3_s'][0]=2
        with self.assertRaisesRegex(ValueError,'Diferencia entre mallas'):compare_meshes(results,self.c)

    def test_failure_invalidates_previous_approval(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);out=root/a.OUTPUT;out.mkdir(parents=True)
            (out/'circuito-aire-a12.zip').write_bytes(b'previous-package-fixture')
            (out/'verificacion-cfd.json').write_text('{"aprobado":true}')
            with patch.object(a,'ROOT',root), patch.object(a,'resolve',return_value=self.c), \
                 patch.object(a,'preserve',return_value={}), patch.object(a,'render_viewer'), \
                 patch.object(a,'report'), patch.object(a,'source_closure',return_value=[]), patch.object(a,'package') as package, \
                 patch.object(a,'prepare',side_effect=RuntimeError('fallo de malla intencional')):
                with self.assertRaisesRegex(RuntimeError,'A12 FALLIDO'):a.run()
            self.assertFalse((out/'circuito-aire-a12.zip').exists())
            self.assertEqual(len(list((root/'outputs/historico').glob('*.zip'))),1)
            self.assertFalse(a.read(out/'verificacion-cfd.json')['aprobado'])
            self.assertEqual(package.call_args.args[-1]['resultado'],'fallido')

    def test_isolated_source_closure_keeps_project_state(self):
        with tempfile.TemporaryDirectory(prefix='gtwind-a12-estado-test-') as temp:
            root=Path(temp)
            for name in a.source_closure(a.ROOT,self.c):
                target=root/name; target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(a.ROOT/name,target)
            result=subprocess.run([sys.executable,'gtwind.py','estado'],cwd=root,capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            state=json.loads(result.stdout)
            self.assertEqual(state['mecanica'],'C3-M12'); self.assertEqual(state['electronica'],'C3-E1')
            self.assertEqual(state['estudio_circuito_aire']['estado_calculo'],'pendiente')

    def test_field_retention_and_pseudo_time(self):
        with tempfile.TemporaryDirectory() as temp:
            case=Path(temp);patches={k:k for k in ('entrada','salida','paredes','T1','T2','T3','T4','T5')}
            of.numerics(case,self.c,patches)
            self.assertIn('purgeWrite 4;', (case/'system/controlDict').read_text())
            of.numerics(case,self.c,patches,transient=True)
            self.assertIn('purgeWrite 2;', (case/'system/controlDict').read_text())

    def test_open_ends_and_limited_schemes_only_on_m12(self):
        with tempfile.TemporaryDirectory() as temp:
            case=Path(temp)/'m12';patches={k:k for k in ('entrada','salida','paredes','T1','T2','T3','T4','T5')}
            setting=dict(u=.3,modelo='kOmegaSST',caudales_boquillas_m3_s=[1e-6]*5)
            of.write_fields(case,self.c,setting,patches,{k:1e-5 for k in patches});of.numerics(case,self.c,patches)
            p=(case/'0/p').read_text();schemes=(case/'system/fvSchemes').read_text()
            for name in ('entrada','salida'): self.assertIn(name+' { type totalPressure; p0 uniform 0;',p)
            self.assertNotIn('fixedValue',p)
            self.assertIn('laplacianSchemes { default Gauss linear limited 0.5; }',schemes)
            self.assertIn('grad(U) cellLimited Gauss linear 1;',schemes)
            self.assertIn('consistent no;',(case/'system/fvSolution').read_text())
            duct=Path(temp)/'conducto';of.analytic_case(duct,self.c)
            self.assertIn('laplacianSchemes { default Gauss linear corrected; }',(duct/'system/fvSchemes').read_text())
            self.assertIn('consistent yes;',(duct/'system/fvSolution').read_text())

    def test_imposed_flow_rejects_invalid_response(self):
        setting=of.campaign(self.c,a.derive(a.ROOT,self.c))[0]
        with tempfile.TemporaryDirectory() as temp:
            case=Path(temp)
            with patch.object(of,'solve'),patch.object(of,'pull_case'), \
                 patch.object(of,'flux_history',return_value=[(4000,0)]):
                with self.assertRaisesRegex(ValueError,'no positivo'):
                    of.solve_imposed_flow(('tool','vm','mount'),'case',case,self.c,setting)
            with patch.object(of,'solve'),patch.object(of,'pull_case'), \
                 patch.object(of,'flux_history',return_value=[(4000,setting['caudal_fan_m3_s'])]):
                of.solve_imposed_flow(('tool','vm','mount'),'case',case,self.c,setting)
            self.assertEqual(len(a.read(case/'control-caudal-ideal.json')['intentos']),1)

    def test_stable_global_flow_cannot_hide_section_drift(self):
        import postproceso_cfd_a12 as post
        setting=of.campaign(self.c,a.derive(a.ROOT,self.c))[0]
        def snapshot(case,c,setting,time):
            q=setting['caudal_fan_m3_s']
            bins=[q/9]*9
            if time==3800:bins[0]+=q*.02;bins[1]-=q*.02
            return dict(tiempo=time,secciones=[dict(id='camara_1',caudal_m3_s=q,presion_media_pa=1,reparto_3x3_m3_s=bins)])
        with tempfile.TemporaryDirectory() as temp:
            case=Path(temp)
            with patch.object(of,'pressure_gradient',return_value=[(3800,1),(3900,1),(4000,1)]), \
                 patch.object(post,'summarize',side_effect=snapshot):
                with self.assertRaisesRegex(ValueError,'sin estabilizar'):
                    post.steady_integral_stability(case,self.c,setting,1)
            self.assertFalse(a.read(case/'verificacion-estabilizacion.json')['aprobado'])

if __name__=='__main__': unittest.main()
