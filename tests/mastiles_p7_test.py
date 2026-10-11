"""P7: verify exports and reject blocked passages, seats, nut slots, lift-off and changed history."""
import copy
import hashlib
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'cad'))
import cadquery as cq
import trimesh
from proyecto import ROOT,read
import mastiles_parametricos_p7 as p7
import campana_parametrica as p2
import conjunto_parametrico_p4 as p4
from boquillas_parametricas import cylinder

class MastTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.active,cls.c,_=p7.resolve_inputs()
        cls.cat,cls.world,refs=p2.reference_assembly(cls.active)
        cls.physical=p4.physical_refs(refs)
        cls.fix={f['id']:f for f in cls.cat['fijaciones']}
        cls.g=cls.c['geometria'];cls.rows={r['indice']:r for r in cls.g['mastiles']}
        cls.solids=p7.mast_solids(cls.c,cls.cat)
        for name in cls.solids:
            cls.world[name]=trimesh.load_mesh(ROOT/p7.OUTPUT/'mastiles'/(name+'.stl'))

    def replaced(self,name,solid,directory):
        world=dict(self.world);world[name]=p7.export_mesh(solid.clean(),Path(directory)/'variante.stl')
        return world

    def test_config_rejects_drift_permissions_and_reserved_output(self):
        for key,value in [('unidades','m'),('referencia','C3-M11'),('electronica','C3-Q3'),('revision','C3-P6'),
                ('salida','outputs/soportes-parametricos-p6-20261009'),('fabricacion_liberada',True),
                ('niebla_habilitada',True),('sustituye_montaje',True)]:
            c=copy.deepcopy(self.c);c[key]=value
            with tempfile.TemporaryDirectory() as d:
                path=Path(d)/'config.json';path.write_text(json.dumps(c))
                with self.assertRaises(ValueError,msg=key):p7.resolve_inputs(path)
        for mutation in ('hash','missing','geometry','height','criteria'):
            c=copy.deepcopy(self.c)
            if mutation=='hash':c['fuentes'][0]['sha256']='0'*64
            elif mutation=='missing':c['fuentes'].pop()
            elif mutation=='geometry':c['geometria']['paso_diametro_mm']+=.2
            elif mutation=='height':c['geometria']['mastiles'][1]['guias'][1]['z_mm']+=10
            else:c['parametros']['limite_diferencia_simetrica_porcentaje']=10
            with tempfile.TemporaryDirectory() as d:
                path=Path(d)/'config.json';path.write_text(json.dumps(c))
                with self.assertRaises(ValueError,msg=mutation):p7.resolve_inputs(path)

    def test_real_exports_catalog_and_maintenance(self):
        out=ROOT/p7.OUTPUT;catalog=read(out/'catalogo.json');report=read(out/'verificacion-conjunto.json')
        self.assertEqual(sum(e['tipo']=='solido_parametrico' for e in catalog['piezas']),31)
        self.assertEqual(sum(e['tipo']=='malla_referencia_m12' for e in catalog['piezas']),66)
        self.assertFalse(any(e['id'].startswith('mastil_') for e in catalog['piezas'] if e['tipo']=='malla_referencia_m12'))
        solid=cq.importers.importStep(str(out/catalog['step_subconjunto'])).val()
        self.assertTrue(solid.isValid());self.assertEqual(len(solid.Solids()),31)
        masts=report['mastiles']
        self.assertEqual(len(report['servicios']),18)
        self.assertEqual([len(masts[k]) for k in ('pasos','fijaciones','inserciones_tuercas','mantenimiento')],[5,11,11,3])
        self.assertEqual(len(report['mantenimiento'])+len(report['modulo']['mantenimiento'])
            +len(report['soportes']['mantenimiento'])+len(masts['mantenimiento']),20)
        self.assertEqual(len(report['soportes']['inserciones_tuercas'])+len(masts['inserciones_tuercas']),15)
        for row in masts['inserciones_tuercas']+masts['mantenimiento']:
            self.assertLessEqual(math.dist([0,0,0],row['desplazamiento_mm'])/(row['posiciones']-1),.25)
            self.assertEqual(row['interferencias'],[]);self.assertFalse(row['barrido_continuo'])
        for row in masts['mantenimiento']:
            # Glass, car reserve and floor stay in place; only the two foot screws are absent.
            self.assertEqual(len(row['componentes_retirados']),2)
            self.assertGreater(row['obstaculos_comprobados'],400)
        for row in report['piezas_reconstruidas']:
            if row['id'].startswith('mastil_'):
                self.assertLess(row['diferencia_simetrica_m12_porcentaje'],.1)
        for key in ('acceso_previo_validado','extraccion_completa_validada','flexion_tubos_validada'):
            self.assertIs(masts[key],False)
        self.assertEqual(report['fijaciones'],155)
        self.assertFalse(report['fabricacion_liberada']);self.assertFalse(report['encaje_fisico_validado'])
        for entry in catalog['piezas']:
            if entry['tipo']=='malla_referencia_m12':
                self.assertEqual(hashlib.sha256((out/entry['stl']).read_bytes()).hexdigest(),entry['sha256'])

    def test_plug_in_mast_passage_is_rejected(self):
        name='mastil_boquillas_1'
        plugged=self.solids[name].fuse(cylinder(7.2,1,(38,50,93),(0,0,1)))
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,'Paso de mástil bloqueado'):
                p7.passage_checks(self.rows[1],self.g,self.replaced(name,plugged,d),Path(d))

    def test_oversized_passage_without_wall_is_rejected(self):
        name='mastil_boquillas_1'
        wide=self.solids[name].cut(cylinder(7.4,23,(38,50,75),(0,0,1)))
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,'Pared de paso no detectada'):
                p7.passage_checks(self.rows[1],self.g,self.replaced(name,wide,d),Path(d))

    def test_edge_passages_of_centre_mast_keep_a_detectable_wall(self):
        # Two centre passages break through the foot edge; gauge and witness must still discriminate.
        with tempfile.TemporaryDirectory() as d:
            rows=p7.passage_checks(self.rows[2],self.g,self.world,Path(d))
        self.assertEqual([r['id'] for r in rows],['2_25','2_55','2_80'])
        self.assertTrue(all(r['pared_detectada'] for r in rows))

    def test_filled_nut_slot_is_rejected(self):
        name='mastil_boquillas_3';f=self.fix['mastil_3_1']
        # Material left in the side entry: the installed seat is free, but the nut cannot be loaded.
        blocked=self.solids[name].fuse(p2.box((8,1.4,3),(40,180.2,91.8)))
        with tempfile.TemporaryDirectory() as d:
            world=self.replaced(name,blocked,d)
            self.assertEqual(p7.intersections(self.physical[f['tuerca']],{name:world[name]}),[])
            with self.assertRaisesRegex(ValueError,'Mantenimiento P7 bloqueado'):
                p7.fastener_checks(self.rows[3],self.fix,world,self.physical)

    def test_missing_guide_pilot_blocks_the_installed_screw(self):
        name='mastil_boquillas_1'
        solid=self.solids[name].fuse(cylinder(3.6,4,(28.5,34,131),(1,0,0)))
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,'Asiento de mástil bloqueado'):
                p7.fastener_checks(self.rows[1],self.fix,self.replaced(name,solid,d),self.physical)

    def test_obstacle_over_the_mast_blocks_lift_off(self):
        world=dict(self.world)
        world['obstaculo_temporal']=trimesh.creation.box(extents=(4,10,2)).apply_translation((30.5,43,194))
        with self.assertRaisesRegex(ValueError,'Mantenimiento P7 bloqueado'):
            p7.liftoff_check(self.rows[1],self.fix,world,self.physical)

    def test_step_wrong_position_fails_even_with_equal_volume(self):
        name='mastil_boquillas_2';solid=self.solids[name]
        with self.assertRaisesRegex(ValueError,'desplazado'):
            p7.part_check(name,solid,solid.translate((0,.5,0)),self.world[name],self.world[name])

    def test_parameters_drive_the_solids(self):
        # The same code follows an edited height; such a variant needs its own candidate and criteria.
        c=copy.deepcopy(self.c);c['geometria']['poste_dimensiones_mm'][2]+=10
        taller=p7.mast_solids(c,self.cat)['mastil_boquillas_1']
        self.assertAlmostEqual(p2.bounds(taller)[1][2],198,places=6)
        self.assertAlmostEqual(taller.Volume()-self.solids['mastil_boquillas_1'].Volume(),5*24*10,places=3)

if __name__=='__main__':unittest.main()
