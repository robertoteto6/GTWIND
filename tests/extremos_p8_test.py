"""P8: verify exports and reject blocked air passages, seats, nut slots, removals and changed history."""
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
import extremos_parametricos_p8 as p8
import campana_parametrica as p2
import conjunto_parametrico_p4 as p4
from boquillas_parametricas import cylinder

BLOCKED=['caja_fan_261_61','caja_fan_261_179','caja_fan_379_61','caja_fan_379_179','descarga_61','descarga_179']

class EndTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.active,cls.c,_=p8.resolve_inputs()
        cls.cat,cls.world,refs=p2.reference_assembly(cls.active)
        cls.physical=p4.physical_refs(refs)
        cls.fix={f['id']:f for f in cls.cat['fijaciones']}
        cls.g=cls.c['geometria']
        cls.solids=p8.end_solids(cls.c,cls.cat)
        for name in cls.solids:
            cls.world[name]=trimesh.load_mesh(ROOT/p8.OUTPUT/'extremos'/(name+'.stl'))

    def replaced(self,name,solid,directory):
        world=dict(self.world);world[name]=p8.export_mesh(solid.clean(),Path(directory)/'variante.stl')
        return world

    def test_config_rejects_drift_permissions_and_reserved_output(self):
        for key,value in [('unidades','m'),('referencia','C3-M11'),('electronica','C3-Q3'),('revision','C3-P7'),
                ('salida','outputs/mastiles-parametricos-p7-20261011'),('fabricacion_liberada',True),
                ('niebla_habilitada',True),('sustituye_montaje',True)]:
            c=copy.deepcopy(self.c);c[key]=value
            with tempfile.TemporaryDirectory() as d:
                path=Path(d)/'config.json';path.write_text(json.dumps(c))
                with self.assertRaises(ValueError,msg=key):p8.resolve_inputs(path)
        for mutation in ('hash','missing','slots','throat','criteria'):
            c=copy.deepcopy(self.c);parts={p['id']:p for p in c['geometria']['piezas']}
            if mutation=='hash':c['fuentes'][0]['sha256']='0'*64
            elif mutation=='missing':c['fuentes'].pop()
            elif mutation=='slots':parts['rejilla_salida_vertical']['patron_resta']['cuenta'][2]=10
            elif mutation=='throat':parts['placa_ventilador']['resta_cilindros'][0][0]=110
            else:c['parametros']['limite_diferencia_simetrica_porcentaje']=10
            with tempfile.TemporaryDirectory() as d:
                path=Path(d)/'config.json';path.write_text(json.dumps(c))
                with self.assertRaises(ValueError,msg=mutation):p8.resolve_inputs(path)

    def test_real_exports_catalog_and_checks(self):
        out=ROOT/p8.OUTPUT;catalog=read(out/'catalogo.json');report=read(out/'verificacion-conjunto.json')
        self.assertEqual(sum(e['tipo']=='solido_parametrico' for e in catalog['piezas']),46)
        self.assertEqual(sum(e['tipo']=='malla_referencia_m12' for e in catalog['piezas']),51)
        meshes={e['id'] for e in catalog['piezas'] if e['tipo']=='malla_referencia_m12'}
        self.assertFalse(meshes&set(self.solids))
        solid=cq.importers.importStep(str(out/catalog['step_subconjunto'])).val()
        self.assertTrue(solid.isValid());self.assertEqual(len(solid.Solids()),46)
        ends=report['extremos']
        self.assertEqual(len(report['servicios']),18)
        self.assertEqual([len(ends[k]) for k in ('pasos_aire','fijaciones','inserciones_tuercas','mantenimiento')],[9,38,34,5])
        self.assertEqual(sum(a['aberturas'] for a in ends['pasos_aire']),237)
        sections={a['id']:a['seccion_nominal_mm2'] for a in ends['pasos_aire']}
        self.assertAlmostEqual(sections['panal_1']+sections['panal_2'],220*8.7*8.35,places=2)
        self.assertAlmostEqual(sections['rejilla'],11*112*6,places=2)
        self.assertAlmostEqual(sections['garganta_ventilador'],math.pi*56**2,places=2)
        # Registered M12 defect, pinned so that a correction or a new blockage is noticed.
        self.assertEqual(ends['tuercas_sin_trayectoria_m12'],BLOCKED)
        self.assertEqual([n['id'] for n in ends['inserciones_tuercas'] if n['resultado']=='bloqueada'],BLOCKED)
        for row in ends['inserciones_tuercas']:
            self.assertLessEqual(math.dist([0,0,0],row['desplazamiento_mm'])/(row['posiciones']-1),.25)
            self.assertEqual(row['interferencias'],[])
            if row['resultado']=='bloqueada':
                self.assertAlmostEqual(row['bloqueo_desde_mm'],3.73,delta=.3)
                self.assertGreater(row['interferencia_maxima_mm3'],10)
        free=sum(n['resultado']=='libre' for n in ends['inserciones_tuercas'])
        self.assertEqual(free+len(report['soportes']['inserciones_tuercas'])+len(report['mastiles']['inserciones_tuercas']),43)
        self.assertEqual(len(report['mantenimiento'])+len(report['modulo']['mantenimiento'])+len(report['soportes']['mantenimiento'])
            +len(report['mastiles']['mantenimiento'])+len(ends['mantenimiento']),25)
        for row in ends['mantenimiento']:
            self.assertEqual(row['interferencias'],[]);self.assertGreater(row['obstaculos_comprobados'],400)
        worst={row['id']:row['diferencia_simetrica_m12_porcentaje'] for row in report['piezas_reconstruidas'] if row['id'] in self.solids}
        self.assertEqual(len(worst),15)
        # Only the two parts with the Ø112 throat differ visibly: M12 meshes approximate it with 40 chords.
        self.assertLess(worst.pop('placa_ventilador'),.7);self.assertLess(worst.pop('cuello_colector_ventilador'),.2)
        self.assertLess(max(worst.values()),.01)
        for key in ('sellado_validado','acceso_herramienta_validado','caudal_y_perdidas_validados'):
            self.assertIs(ends[key],False)
        self.assertEqual(report['fijaciones'],155)
        self.assertFalse(report['fabricacion_liberada']);self.assertFalse(report['encaje_fisico_validado'])
        for entry in catalog['piezas']:
            if entry['tipo']=='malla_referencia_m12':
                self.assertEqual(hashlib.sha256((out/entry['stl']).read_bytes()).hexdigest(),entry['sha256'])

    def test_plugged_honeycomb_cell_is_rejected(self):
        name='plenum_entrada_1'
        plugged=self.solids[name].fuse(p2.box((2,8.7,8.35),(18,19+4*9.8,93+5*9.45)))
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,'Paso de aire bloqueado: panal_1'):
                p8.air_checks(self.g,self.replaced(name,plugged,d),Path(d),only={'panal_1'})

    def test_widened_grille_slot_without_wall_is_rejected(self):
        name='rejilla_salida_vertical'
        wide=self.solids[name].cut(p2.box((6,113,7),(374,63.5,93.5+3*9)))
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,'Pared de paso de aire no detectada: rejilla'):
                p8.air_checks(self.g,self.replaced(name,wide,d),Path(d),only={'rejilla'})

    def test_narrowed_fan_throat_is_rejected(self):
        name='placa_ventilador'
        ring=cylinder(112,2,(320,120,56),(0,0,1)).cut(cylinder(110,2,(320,120,56),(0,0,1)))
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,'Paso de aire bloqueado: garganta_ventilador'):
                p8.air_checks(self.g,self.replaced(name,self.solids[name].fuse(ring),d),Path(d),only={'garganta_ventilador'})

    def test_plugged_cap_pilot_blocks_the_installed_screw(self):
        name='tapa_salida_1'
        plugged=self.solids[name].fuse(cylinder(3.6,4,(394,35,203),(0,0,1)))
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,'Asiento de extremo bloqueado'):
                p8.fastener_checks(self.g,self.fix,self.replaced(name,plugged,d),self.physical,groups={'tapas_extremos'})

    def test_filled_nut_slot_is_rejected(self):
        name='plenum_entrada_1';f=self.fix['extremo_entrada_1_1']
        # Material left in the side entry: the installed seat is free, but the nut cannot be loaded.
        blocked=self.solids[name].fuse(p2.box((8,1.4,3),(4,.2,92.8)))
        with tempfile.TemporaryDirectory() as d:
            world=self.replaced(name,blocked,d)
            self.assertEqual(p8.intersections(self.physical[f['tuerca']],{name:world[name]}),[])
            with self.assertRaisesRegex(ValueError,'Mantenimiento P8 bloqueado'):
                p8.fastener_checks(self.g,self.fix,world,self.physical,groups={'extremos_a_suelo'})

    def test_extended_pockets_free_the_six_nuts_and_void_the_declaration(self):
        # The same code follows two edited depths. Opening both pockets up to the top of their parts is a
        # design decision for another candidate: it pierces the roof of the discharge duct.
        c=copy.deepcopy(self.c);groups={u['grupo']:u for u in c['geometria']['uniones']}
        groups['caja_fan_a_base']['fondo_tuerca_mm']=21.2;groups['descarga_a_base']['fondo_tuerca_mm']=24.2
        solids=p8.end_solids(c,self.cat)
        with tempfile.TemporaryDirectory() as d:
            world=dict(self.world)
            for name in ('caja_descarga_ventilador','conducto_descarga'):
                world[name]=p8.export_mesh(solids[name],Path(d)/(name+'.stl'))
            with self.assertRaisesRegex(ValueError,'Incidencia M12 declarada que ya no se reproduce'):
                p8.fastener_checks(c['geometria'],self.fix,world,self.physical,groups={'caja_fan_a_base','descarga_a_base'})
            for name in ('caja_fan_a_base','descarga_a_base'):del groups[name]['incidencia_m12']
            _,nuts=p8.fastener_checks(c['geometria'],self.fix,world,self.physical,groups={'caja_fan_a_base','descarga_a_base'})
        self.assertEqual([n['resultado'] for n in nuts],['libre']*6)

    def test_obstacle_over_a_cap_blocks_its_removal(self):
        world=dict(self.world)
        world['obstaculo_temporal']=trimesh.creation.box(extents=(10,10,2)).apply_translation((12,60,216))
        with self.assertRaisesRegex(ValueError,'Mantenimiento P8 bloqueado'):
            p8.service_check(self.g['servicio'][0],self.fix,world,self.physical)

    def test_step_wrong_position_fails_even_with_equal_volume(self):
        name='conducto_descarga';solid=self.solids[name]
        with self.assertRaisesRegex(ValueError,'desplazado'):
            p8.part_check(name,solid,solid.translate((0,.5,0)),self.world[name],self.world[name])

    def test_parameters_drive_the_solids(self):
        # A grille with ten slots instead of eleven keeps one more louvre: such a variant needs its own candidate.
        c=copy.deepcopy(self.c);parts={p['id']:p for p in c['geometria']['piezas']}
        parts['rejilla_salida_vertical']['patron_resta']['cuenta'][2]=10
        grille=p8.end_solids(c,self.cat)['rejilla_salida_vertical']
        self.assertAlmostEqual(grille.Volume()-self.solids['rejilla_salida_vertical'].Volume(),4*112*6,places=3)

if __name__=='__main__':unittest.main()
