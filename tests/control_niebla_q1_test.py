"""Physical-domain, provenance and failure-path checks; synthetic data only in temp dirs."""
import copy
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'cad'))
import control_niebla_q1 as q
from proyecto import sha


class Q1Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c, cls.out=q.resolve()
        cls.report=q.analyze(cls.c)

    def test_power_equilibrium_and_domain(self):
        for r in self.report['electrica']['escenarios']:
            m=r['modelo_antes_limite'];v=m['tension_v'];i=m['corriente_a']
            resistance=r['resistencia_cable_ida_vuelta_ohm']+r['R_on_ohm']
            self.assertAlmostEqual(v+resistance*i,r['buck_v'],places=12)
            self.assertAlmostEqual((i-.002)*v,2,places=12)
            self.assertLess(v,r['buck_v'])
            self.assertTrue(r['valido_antes_limite'])
        self.assertIsNone(q.constant_power(1,10,2,0))
        self.assertEqual(q.constant_power(5,0,2,0),dict(tension_v=5,corriente_a=.4))
        self.assertEqual(q.constant_power(5,0,0,0),dict(tension_v=5,corriente_a=0))
        for value in (float('nan'),float('inf'),-1):
            with self.assertRaises(ValueError):q.constant_power(value,1,2,0)

    def test_actual_harness_and_units(self):
        e=self.report['electrica']
        self.assertAlmostEqual(e['longitud_eje_mm'],106.61988553580775)
        self.assertAlmostEqual(e['longitud_con_reserva_mm'],131.61988553580775)
        row=next(r for r in e['escenarios'] if r['temperatura_c']==20 and r['reserva_servicio_mm']==25)
        self.assertAlmostEqual(row['resistencia_cable_ida_vuelta_ohm'],.0175*2*.13161988553580775/.33)
        self.assertTrue(.46<e['limite_por_ecuaciones_a']['minimo']<.48)
        self.assertTrue(.58<e['limite_por_ecuaciones_a']['maximo']<.60)
        self.assertNotEqual(e['tabla_fabricante_a'][0],e['limite_por_ecuaciones_a']['minimo'])

    def test_air_conservation_and_unknowns(self):
        air=self.report['aire']
        self.assertEqual(len(air['barrido']),21)
        for s in air['barrido']:
            self.assertEqual([b['id'] for b in s['ramales']],q.IDS)
            self.assertLess(abs(s['residuo_m3_s']),1e-15)
            self.assertAlmostEqual(sum(b['caudal_l_min'] for b in s['ramales']),s['caudal_total_l_min'])
            if s['presion_fuente_pa']==0:
                self.assertIsNone(s['ratio_max_min'])
                self.assertEqual(s['caudal_total_l_min'],0)
        self.assertIsNone(air['presion_disponible_medida_pa'])
        self.assertFalse(air['aerosol_simulado'])
        self.assertIsNone(self.report['electrica']['rango_grove_admisible_v'])
        self.assertFalse(self.report['fabricacion_liberada'])
        self.assertEqual(self.report['niebla'],'OFF')
        self.assertIsNone(q.trial_template()['medidas']['rizado_grove_vpp'])
        self.assertEqual(q.trial_template()['estado'],'no_ejecutado')

    def test_synthetic_high_load_not_reported_valid(self):
        with tempfile.TemporaryDirectory(prefix='q1-domain-') as tmp:
            dest=Path(tmp)
            for name in q.INPUTS:
                (dest/name).parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(ROOT/name,dest/name)
            specs=dest/'data/fichas-control-niebla-q1.json'
            data=json.loads(specs.read_text());data['grove']['potencia_maxima_w']=3
            specs.write_text(json.dumps(data))
            before=q.ROOT;q.ROOT=dest
            try:
                report=q.analyze(self.c)
                self.assertTrue(all(not r['valido_antes_limite'] for r in report['electrica']['escenarios']))
            finally:q.ROOT=before

    def test_isolated_reference_rejections(self):
        with tempfile.TemporaryDirectory(prefix='q1-reject-') as tmp:
            work=Path(tmp)
            names=q.INPUTS | {q.CONFIG,'data/proyecto-activo.json','cad/proyecto.py',
                'cad/control_niebla_q1.py','cad/analizar_niebla_n3.py','cad/analizar_reparto_c3.py'}
            for n in names:
                (work/n).parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,work/n)
            def rejected(pattern):
                result=subprocess.run([sys.executable,'cad/control_niebla_q1.py'],cwd=work,capture_output=True,text=True)
                self.assertNotEqual(result.returncode,0);self.assertIn(pattern,result.stderr)
            source=work/'data/c3-electronica.json';source.write_bytes(source.read_bytes()+b'\n')
            rejected('Fuente cambiada')
            shutil.copyfile(ROOT/'data/c3-electronica.json',source)
            config=work/q.CONFIG;data=copy.deepcopy(self.c);data['salida']='outputs/c3-entrada-boquillas-20261007'
            config.write_text(json.dumps(data));rejected('carpeta propia')
            data=copy.deepcopy(self.c);data['supuestos']['reserva_buffer_a']=True
            config.write_text(json.dumps(data));rejected('no negativo')
            data=copy.deepcopy(self.c);data['supuestos']['temperaturas_c']=[-300]
            config.write_text(json.dumps(data));rejected('fuera del dominio')
            data=copy.deepcopy(self.c);data['fuentes'].pop()
            config.write_text(json.dumps(data));rejected('incompletas')

    def test_current_approvals_removed_on_generation_failure(self):
        with tempfile.TemporaryDirectory(prefix='q1-failure-') as tmp:
            work=Path(tmp)
            names=q.INPUTS | {q.CONFIG,'data/proyecto-activo.json','cad/proyecto.py',
                'cad/control_niebla_q1.py','cad/analizar_niebla_n3.py','cad/analizar_reparto_c3.py'}
            for n in names:
                (work/n).parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,work/n)
            folder=work/self.c['salida'];folder.mkdir(parents=True)
            (folder/'parametros-resueltos.json').write_text(json.dumps(self.c))
            import zipfile
            with zipfile.ZipFile(folder/'control-niebla-q1.zip','w') as z:
                z.writestr('fuente-antigua.txt','Entrega de prueba exclusivamente temporal')
            previous=sha(folder/'control-niebla-q1.zip')
            for name in ('manifest.json','verificacion-flujo.json','verificacion-visor.json','verificacion-reproduccion.json'):
                (folder/name).write_text('{"resultado":"superado"}')
            record=work/'outputs/registro-prueba-temporal.json';record.write_bytes(b'{"lectura":null}\n')
            saved=record.read_bytes()
            code="import sys;sys.path.insert(0,'cad');import control_niebla_q1 as q\ndef fail(c):raise RuntimeError('Fallo inyectado temporal')\nq.analyze=fail\nq.run()"
            result=subprocess.run([sys.executable,'-c',code],cwd=work,capture_output=True,text=True)
            self.assertNotEqual(result.returncode,0)
            self.assertEqual(json.loads((folder/'verificacion-flujo.json').read_text())['resultado'],'fallido')
            for name in ('control-niebla-q1.zip','manifest.json','verificacion-visor.json','verificacion-reproduccion.json'):
                self.assertFalse((folder/name).exists(),name)
            histories=list((work/'outputs/historico').glob('*.zip'))
            self.assertEqual(len(histories),1);self.assertEqual(sha(histories[0]),previous)
            self.assertEqual(record.read_bytes(),saved)


if __name__=='__main__':unittest.main()
