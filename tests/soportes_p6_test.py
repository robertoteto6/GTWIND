"""P6: verify exports and reject blocked seats, missing keys and changed history."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'cad'))
import cadquery as cq
import trimesh
from proyecto import ROOT,read
import soportes_parametricos_p6 as p6
import campana_parametrica as p2
import conjunto_parametrico_p4 as p4
from boquillas_parametricas import cylinder

class SupportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.active,cls.c,_=p6.resolve_inputs()
        cls.cat,cls.world,refs=p2.reference_assembly(cls.active)
        cls.physical=p4.physical_refs(refs)
        cls.solids=p6.support_solids(cls.c,cls.cat)
        for name in cls.solids:
            cls.world[name]=trimesh.load_mesh(ROOT/p6.OUTPUT/'distribuidor'/(name+'.stl'))

    def test_config_rejects_drift_permissions_and_reserved_output(self):
        for key,value in [('unidades','m'),('referencia','C3-M11'),('salida','outputs/c3-entrada-boquillas-20261007'),('fabricacion_liberada',True),('niebla_habilitada',True),('sustituye_montaje',True)]:
            c=copy.deepcopy(self.c);c[key]=value
            with tempfile.TemporaryDirectory() as d:
                path=Path(d)/'config.json';path.write_text(json.dumps(c))
                with self.assertRaises(ValueError):p6.resolve_inputs(path)
        for mutation in ('hash','missing','geometry'):
            c=copy.deepcopy(self.c)
            if mutation=='hash':c['fuentes'][0]['sha256']='0'*64
            elif mutation=='missing':c['fuentes'].pop()
            else:c['geometria']['cuna_cajas'][0][0][0]+=1
            with tempfile.TemporaryDirectory() as d:
                path=Path(d)/'config.json';path.write_text(json.dumps(c))
                with self.assertRaises(ValueError):p6.resolve_inputs(path)

    def test_real_exports_catalog_and_maintenance(self):
        out=ROOT/p6.OUTPUT;catalog=read(out/'catalogo.json');report=read(out/'verificacion-conjunto.json')
        self.assertEqual(sum(e['tipo']=='solido_parametrico' for e in catalog['piezas']),28)
        self.assertEqual(sum(e['tipo']=='malla_referencia_m12' for e in catalog['piezas']),69)
        solid=cq.importers.importStep(str(out/catalog['step_subconjunto'])).val()
        self.assertTrue(solid.isValid());self.assertEqual(len(solid.Solids()),28)
        self.assertEqual(len(report['servicios']),18)
        self.assertEqual(len(report['soportes']['guias']),5)
        self.assertEqual(len(report['soportes']['fijaciones']),14)
        self.assertEqual(len(report['soportes']['inserciones_tuercas']),4)
        self.assertEqual(len(report['mantenimiento'])+len(report['modulo']['mantenimiento'])+len(report['soportes']['mantenimiento']),17)
        for row in report['soportes']['inserciones_tuercas']+report['soportes']['mantenimiento']:
            import math
            self.assertLessEqual(math.dist([0,0,0],row['desplazamiento_mm'])/(row['posiciones']-1),.25)
        self.assertEqual(report['fijaciones'],155)
        self.assertFalse(report['fabricacion_liberada']);self.assertFalse(report['encaje_fisico_validado'])
        for entry in catalog['piezas']:
            if entry['tipo']=='malla_referencia_m12':
                import hashlib
                self.assertEqual(hashlib.sha256((out/entry['stl']).read_bytes()).hexdigest(),entry['sha256'])

    def test_plug_in_guide_is_rejected(self):
        world=copy.deepcopy(self.world);name='guia_tubo_1_45'
        plugged=self.solids[name].fuse(cylinder(4.7,1,(44,50,135),(1,0,0))).clean()
        with tempfile.TemporaryDirectory() as d:
            out=Path(d);world[name]=p6.export_mesh(plugged,out/'plugged.stl')
            with self.assertRaisesRegex(ValueError,'Paso de guía bloqueado'):
                p6.support_checks(self.cat,world,self.physical,self.c,out)

    def test_missing_cap_key_is_rejected(self):
        world=copy.deepcopy(self.world);name='tapa_guia_1_45'
        no_key=self.solids[name].cut(p2.box((3,3,2.1),(46.5,44,132.9))).clean()
        with tempfile.TemporaryDirectory() as d:
            out=Path(d);world[name]=p6.export_mesh(no_key,out/'no-key.stl')
            with self.assertRaisesRegex(ValueError,'Llave'):
                p6.support_checks(self.cat,world,self.physical,self.c,out)

    def test_step_wrong_position_fails_even_with_equal_volume(self):
        name='cuna_distribuidor';solid=self.solids[name]
        with self.assertRaisesRegex(ValueError,'desplazado'):
            p6.part_check(name,solid,solid.translate((.5,0,0)),self.world[name],self.world[name])

    def test_obstacle_in_actual_frame_removal_is_rejected(self):
        world=copy.deepcopy(self.world)
        obstacle=trimesh.creation.box(extents=(4,4,2)).apply_translation((44,110,82))
        world['n2_obstaculo_temporal']=obstacle
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,'Mantenimiento P6 bloqueado'):
                p6.support_checks(self.cat,world,self.physical,self.c,Path(d))

if __name__=='__main__':unittest.main()
