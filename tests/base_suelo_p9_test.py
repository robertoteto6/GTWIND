"""P9: verify exports and reject blocked passages, openings, seats, nut slots, weak bosses and changed history."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'cad'))
import cadquery as cq
import trimesh
from proyecto import ROOT,read
import base_suelo_parametricos_p9 as p9
import campana_parametrica as p2
import conjunto_parametrico_p4 as p4
from boquillas_parametricas import cylinder

HATCH_NUTS=['m11_registro_suelo_1','m11_registro_suelo_2','m11_registro_suelo_3','m11_registro_suelo_4']
HATCH_BOSSES=['resalte_registro_1','resalte_registro_2','resalte_registro_3','resalte_registro_4']
REDUCED=['suelo_base_2_1','suelo_base_2_2']
CORNERS=((143,69),(221,69),(143,101),(221,101))

class BaseFloorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.active,cls.c,_=p9.resolve_inputs()
        cls.cat,cls.world,refs=p2.reference_assembly(cls.active)
        cls.physical=p4.physical_refs(refs)
        cls.fix={f['id']:f for f in cls.cat['fijaciones']}
        cls.g=cls.c['geometria']
        cls.solids=p9.base_floor_solids(cls.c,cls.cat)
        for name in cls.solids:
            cls.world[name]=trimesh.load_mesh(ROOT/p9.OUTPUT/name.split('_')[0]/(name+'.stl'))

    def replaced(self,name,solid,directory):
        world=dict(self.world);world[name]=p9.export_mesh(solid.clean(),Path(directory)/'variante.stl')
        return world

    def rebuilt(self,c,names,directory):
        solids=p9.base_floor_solids(c,self.cat);world=dict(self.world)
        for name in names:world[name]=p9.export_mesh(solids[name],Path(directory)/(name+'.stl'))
        return world

    def test_config_rejects_drift_permissions_and_reserved_output(self):
        for key,value in [('unidades','m'),('referencia','C3-M11'),('electronica','C3-Q3'),('revision','C3-P8'),
                ('salida','outputs/extremos-parametricos-p8-20261011'),('fabricacion_liberada',True),
                ('niebla_habilitada',True),('sustituye_montaje',True)]:
            c=copy.deepcopy(self.c);c[key]=value
            with tempfile.TemporaryDirectory() as d:
                path=Path(d)/'config.json';path.write_text(json.dumps(c))
                with self.assertRaises(ValueError,msg=key):p9.resolve_inputs(path)
        for mutation in ('hash','missing','seam','port','declaration','criteria'):
            c=copy.deepcopy(self.c);g=c['geometria']
            if mutation=='hash':c['fuentes'][0]['sha256']='0'*64
            elif mutation=='missing':c['fuentes'].pop()
            elif mutation=='seam':g['despiece']['holgura_mm']=.6
            elif mutation=='port':g['cuerpos'][1]['etapas'][-1]['resta_cilindros'][0][0]=7.2
            elif mutation=='declaration':del g['resaltes'][-1]['incidencia_m12']
            else:c['parametros']['limite_diferencia_simetrica_porcentaje']=10
            with tempfile.TemporaryDirectory() as d:
                path=Path(d)/'config.json';path.write_text(json.dumps(c))
                with self.assertRaises(ValueError,msg=mutation):p9.resolve_inputs(path)

    def test_real_exports_catalog_and_checks(self):
        out=ROOT/p9.OUTPUT;catalog=read(out/'catalogo.json');report=read(out/'verificacion-conjunto.json')
        self.assertEqual(sum(e['tipo']=='solido_parametrico' for e in catalog['piezas']),58)
        self.assertEqual(sum(e['tipo']=='malla_referencia_m12' for e in catalog['piezas']),39)
        meshes={e['id'] for e in catalog['piezas'] if e['tipo']=='malla_referencia_m12'}
        self.assertFalse(meshes&set(self.solids))
        solid=cq.importers.importStep(str(out/catalog['step_subconjunto'])).val()
        self.assertTrue(solid.isValid());self.assertEqual(len(solid.Solids()),58)
        floor=report['base_suelo']
        self.assertEqual(len(report['servicios']),18)
        self.assertEqual([len(floor[k]) for k in ('pasos_servicio','aberturas','fijaciones','apoyos_avellanado',
            'inserciones_tuercas','uniones_resaltes','huecos_heredados','mantenimiento')],[9,12,94,88,10,12,6,2])
        self.assertEqual(sorted(p['tipo'] for p in floor['pasos_servicio']),['cable']*4+['tubo']*5)
        sections={a['id']:a['seccion_nominal_mm2'] for a in floor['aberturas']}
        self.assertAlmostEqual(sections['toma_ambiente'],202*50,places=2)
        self.assertAlmostEqual(sections['descarga_ambiente'],120*21,places=2)
        # The rear descent that A13 measured as 22.1 cm2: the slot less the two collector pads.
        self.assertAlmostEqual(sections['bajada_trasera']+sections['bajada_trasera_entre_apoyos'],128*18-2*6*8,places=2)
        # Registered M12 defects, pinned so that a correction or a new one is noticed.
        self.assertEqual(floor['tuercas_sin_trayectoria_m12'],HATCH_NUTS)
        self.assertEqual(floor['resaltes_sin_union_m12'],HATCH_BOSSES)
        self.assertEqual(floor['apoyos_reducidos_m12'],REDUCED)
        for row in floor['inserciones_tuercas']:
            self.assertEqual(row['interferencias'],[])
            if row['resultado']=='bloqueada':
                # A 0.1 mm skin: the nut meets it after 0.93 mm and never clears more than its own thickness.
                self.assertAlmostEqual(row['bloqueo_desde_mm'],1,delta=.26)
                self.assertLess(row['interferencia_maxima_mm3'],2);self.assertGreater(row['interferencia_maxima_mm3'],1)
        self.assertEqual(sum(n['resultado']=='libre' for n in floor['inserciones_tuercas']),6)
        for row in floor['uniones_resaltes']:
            if row['resultado']=='insuficiente':
                self.assertAlmostEqual(row['seccion_union_mm2'],8.4*.2+8.2*.2,delta=.02)
                self.assertLess(row['union_porcentaje'],6)
            else:self.assertGreater(row['union_porcentaje'],99)
        for row in floor['apoyos_avellanado']:
            if row['resultado']=='reducido':
                self.assertLess(row['apoyo_propio_porcentaje'],20);self.assertLess(row['apoyo_total_porcentaje'],56)
            else:
                self.assertGreaterEqual(row['apoyo_propio_porcentaje'],p9.SEAT_OWN)
                self.assertGreaterEqual(row['apoyo_total_porcentaje'],p9.SEAT_TOTAL)
        shared=[r for r in floor['apoyos_avellanado'] if r['grupo']=='suelo_a_base' and r['resultado']=='completo']
        self.assertEqual(len(shared),4)
        for row in shared:self.assertEqual(len(row['reparto_porcentaje']),2)  # floor tile and hidden plinth
        leftovers={h['id']:h for h in floor['huecos_heredados']}
        self.assertEqual([n for n,h in leftovers.items() if h['abierto_a_la_camara']],['taladro_d1_200_12','taladro_d1_200_228'])
        self.assertLess(leftovers['avellanado_m8_36_114']['vacio_porcentaje'],30)
        for row in floor['mantenimiento']:
            self.assertEqual(row['interferencias'],[]);self.assertGreater(row['obstaculos_comprobados'],400)
        ends=report['extremos']
        free=sum(n['resultado']=='libre' for n in ends['inserciones_tuercas']+floor['inserciones_tuercas'])
        self.assertEqual(free+len(report['soportes']['inserciones_tuercas'])+len(report['mastiles']['inserciones_tuercas']),49)
        self.assertEqual(len(report['mantenimiento'])+len(report['modulo']['mantenimiento'])+len(report['soportes']['mantenimiento'])
            +len(report['mastiles']['mantenimiento'])+len(ends['mantenimiento'])+len(floor['mantenimiento']),27)
        worst={row['id']:row['diferencia_simetrica_m12_porcentaje'] for row in report['piezas_reconstruidas'] if row['id'] in self.solids}
        self.assertEqual(len(worst),12)
        # M12 meshes approximate every round hole with 40 chords: nothing else differs.
        self.assertLess(max(worst.values()),.02)
        for key in ('retirada_del_suelo_completo_validada','sellado_validado','acceso_herramienta_validado','rigidez_validada'):
            self.assertIs(floor[key],False)
        self.assertEqual(report['fijaciones'],155)
        self.assertFalse(report['fabricacion_liberada']);self.assertFalse(report['encaje_fisico_validado'])
        for entry in catalog['piezas']:
            if entry['tipo']=='malla_referencia_m12':
                self.assertEqual(hashlib.sha256((out/entry['stl']).read_bytes()).hexdigest(),entry['sha256'])

    def test_plugged_tube_passage_is_rejected(self):
        name='suelo_camara_1_1'
        with tempfile.TemporaryDirectory() as d:
            world=self.replaced(name,self.solids[name].fuse(cylinder(6.8,4,(38,50,86),(0,0,1))),d)
            with self.assertRaisesRegex(ValueError,'Paso de suelo bloqueado: ref_paso_tubo_1_45'):
                p9.passage_checks(self.g,self.cat,world,Path(d),only={'ref_paso_tubo_1_45'})

    def test_cable_passage_without_wall_is_rejected(self):
        name='suelo_camara_1_1'
        with tempfile.TemporaryDirectory() as d:
            world=self.replaced(name,self.solids[name].cut(p2.box((10,10,6),(33,14.75,85))),d)
            with self.assertRaisesRegex(ValueError,'Pared de paso de suelo no detectada: ref_paso_cable_1_1'):
                p9.passage_checks(self.g,self.cat,world,Path(d),only={'ref_paso_cable_1_1'})

    def test_narrowed_rear_descent_is_rejected(self):
        name='suelo_camara_3_1'
        with tempfile.TemporaryDirectory() as d:
            world=self.replaced(name,self.solids[name].fuse(p2.box((2,60,4),(375,56,86))),d)
            with self.assertRaisesRegex(ValueError,'Abertura bloqueada: bajada_trasera'):
                p9.opening_checks(self.g,world,Path(d),only={'bajada_trasera'})

    def test_widened_inlet_without_wall_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            world=dict(self.world)
            for name in ('base_1_1','base_1_2'):
                world[name]=p9.export_mesh(self.solids[name].cut(p2.box((4,206,54),(-.5,17,23))).clean(),Path(d)/(name+'.stl'))
            with self.assertRaisesRegex(ValueError,'Pared de abertura no detectada: toma_ambiente'):
                p9.opening_checks(self.g,world,Path(d),only={'toma_ambiente'})

    def test_plugged_base_pilot_blocks_the_installed_screw(self):
        name='base_1_1'
        with tempfile.TemporaryDirectory() as d:
            world=self.replaced(name,self.solids[name].fuse(cylinder(3.6,3,(115,27,0),(0,0,1))),d)
            with self.assertRaisesRegex(ValueError,'Asiento de base o suelo bloqueado'):
                p9.fastener_checks(self.g,self.cat,world,self.physical,groups={'caja_a_base'})

    def test_filled_nut_slot_under_the_floor_screw_is_rejected(self):
        name='base_1_1';f=self.fix['suelo_base_1_1'];x=f['origen_mm'][0]
        # Material left at the mouth of the side entry: the installed seat is free, but the nut cannot be loaded.
        blocked=self.solids[name].fuse(p2.box((5.9,1.5,2.6),(x-2.95,15.5,79)))
        with tempfile.TemporaryDirectory() as d:
            world=self.replaced(name,blocked,d)
            self.assertEqual(p9.intersections(self.physical[f['tuerca']],{name:world[name]}),[])
            with self.assertRaisesRegex(ValueError,'Mantenimiento P9 bloqueado'):
                p9.fastener_checks(self.g,self.cat,world,self.physical,groups={'suelo_a_base'})

    def test_undeclared_weak_boss_and_reduced_seat_are_rejected(self):
        c=copy.deepcopy(self.c);g=c['geometria']
        for row in g['resaltes']:row.pop('incidencia_m12',None)
        with self.assertRaisesRegex(ValueError,'Resalte sin unión suficiente: resalte_registro_1'):
            p9.joint_checks(g,self.world)
        next(u for u in g['uniones'] if 'incidencias_apoyo_m12' in u).pop('incidencias_apoyo_m12')
        with self.assertRaisesRegex(ValueError,'Apoyo de avellanado insuficiente'):
            p9.fastener_checks(g,self.cat,self.world,self.physical,groups={'suelo_a_base'})

    def test_bosses_extended_under_the_slab_void_both_hatch_declarations(self):
        # The same code follows edited dimensions. Each boss grows 4 mm under the slab on its two outer sides and
        # its nut entry reaches the new face: a design decision for another candidate, not a correction of P9.
        c=copy.deepcopy(self.c);g=c['geometria'];name='suelo_camara_2_1'
        boxes=[[[12.4,12.4,8],[x-(8.2 if x==143 else 4.2),y-(8.2 if y==69 else 4.2),78]] for x,y in CORNERS]
        g['locales'][0]['etapas'][1]['suma']=boxes
        hatch=next(u for u in g['uniones'] if u['grupo']=='registro_suelo')
        for row,(x,y) in zip(hatch['fijaciones'],CORNERS):row['borde_mm']=y-8.2 if y==69 else y+8.2
        bosses=[row for row in g['resaltes'] if row['id'] in HATCH_BOSSES]
        for row,box in zip(bosses,boxes):row['caja']=box
        with tempfile.TemporaryDirectory() as d:
            world=self.rebuilt(c,[name],d)
            with self.assertRaisesRegex(ValueError,'Incidencia M12 declarada que ya no se reproduce: resalte_registro_1'):
                p9.joint_checks(g,world,only=set(HATCH_BOSSES))
            with self.assertRaisesRegex(ValueError,'Incidencia M12 declarada que ya no se reproduce: m11_registro_suelo_1'):
                p9.fastener_checks(g,self.cat,world,self.physical,groups={'registro_suelo'})
            for row in bosses:del row['incidencia_m12']
            del hatch['incidencia_m12']
            joints=p9.joint_checks(g,world,only=set(HATCH_BOSSES))
            _,_,nuts=p9.fastener_checks(g,self.cat,world,self.physical,groups={'registro_suelo'})
        self.assertEqual([j['resultado'] for j in joints],['completa']*4)
        self.assertEqual([n['resultado'] for n in nuts],['libre']*4)

    def test_removing_the_d1_holes_voids_seat_and_leftover_declarations(self):
        c=copy.deepcopy(self.c);g=c['geometria'];holes=g['cuerpos'][1]['etapas'][0]['resta_cilindros']
        g['cuerpos'][1]['etapas'][0]['resta_cilindros']=[h for h in holes if h[2][0]!=200]
        with tempfile.TemporaryDirectory() as d:
            world=self.rebuilt(c,['suelo_camara_2_1','suelo_camara_2_2'],d)
            with self.assertRaisesRegex(ValueError,'Incidencia M12 declarada que ya no se reproduce: suelo_base_2_1'):
                p9.fastener_checks(g,self.cat,world,self.physical,groups={'suelo_a_base'})
            with self.assertRaisesRegex(ValueError,'Hueco heredado declarado que ya no existe: taladro_d1_200_12'):
                p9.leftover_checks(g,world,self.physical)

    def test_obstacles_block_hatch_and_cover(self):
        world=dict(self.world)
        world['obstaculo_temporal']=trimesh.creation.box(extents=(10,10,2)).apply_translation((180,85,96))
        with self.assertRaisesRegex(ValueError,'Mantenimiento P9 bloqueado'):
            p9.service_check(self.g['servicio'][0],self.fix,world,self.physical)
        world['obstaculo_temporal']=trimesh.creation.box(extents=(10,10,2)).apply_translation((200,120,215))
        with self.assertRaisesRegex(ValueError,'Mantenimiento P9 bloqueado'):
            p9.cover_check(self.g,world,self.physical)

    def test_step_wrong_position_fails_even_with_equal_volume(self):
        name='suelo_camara_3_2';solid=self.solids[name]
        with self.assertRaisesRegex(ValueError,'desplazado'):
            p9.part_check(name,solid,solid.translate((0,.5,0)),self.world[name],self.world[name])

    def test_parameters_drive_the_solids(self):
        # A wider seam moves every inner tile edge: such a variant needs its own candidate.
        c=copy.deepcopy(self.c);c['geometria']['despiece']['holgura_mm']=.6
        tile=p9.base_floor_solids(c,self.cat)['base_2_2']
        self.assertAlmostEqual(p2.bounds(tile)[0][0],400/3+.3,places=5)
        self.assertAlmostEqual(p2.bounds(tile)[0][1],120.3,places=5)

if __name__=='__main__':unittest.main()
