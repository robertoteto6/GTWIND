"""P10: verify exports and reject blocked passages, seats, nut slots, false splices, glass slots and thin walls."""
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
import estructura_parametrica_p10 as p10
import base_suelo_parametricos_p9 as p9
import campana_parametrica as p2
import conjunto_parametrico_p4 as p4
from boquillas_parametricas import cylinder

OPEN=['ref_paso_cable_2_2','ref_paso_tubo_2_25']
THIN=['ref_paso_cable_1_2','ref_paso_tubo_2_80']
LIPS=[f'zocalo_{side}_{segment}_{k}' for side in (1,2) for segment in (1,2,3) for k in (1,2)]

class StructureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.active,cls.c,_=p10.resolve_inputs()
        cls.cat,cls.world,refs=p2.reference_assembly(cls.active)
        cls.physical=p4.physical_refs(refs)
        cls.fix={f['id']:f for f in cls.cat['fijaciones']}
        cls.g=cls.c['geometria'];cls.g9=read(ROOT/p9.CONFIG)['geometria']
        cls.solids=p10.structure_solids(cls.c,cls.cat)
        folders={**{n:'estructura' for n in cls.solids},**{n:n.split('_')[0] for n in p9.tile_names(cls.g9)}}
        for name,folder in folders.items():
            cls.world[name]=trimesh.load_mesh(ROOT/p10.OUTPUT/folder/(name+'.stl'))

    def replaced(self,name,solid,directory):
        world=dict(self.world);world[name]=p10.export_mesh(solid.clean(),Path(directory)/'variante.stl')
        return world

    def rebuilt(self,c,names,directory,cat=None):
        solids=p10.structure_solids(c,cat or self.cat);world=dict(self.world)
        for name in names:world[name]=p10.export_mesh(solids[name],Path(directory)/(name+'.stl'))
        return world

    def part(self,c,name):
        return next(p for p in c['geometria']['piezas'] if p['id']==name)

    def test_config_rejects_drift_permissions_and_reserved_output(self):
        for key,value in [('unidades','m'),('referencia','C3-M11'),('electronica','C3-Q3'),('revision','C3-P9'),
                ('salida','outputs/base-suelo-parametricos-p9-20261011'),('fabricacion_liberada',True),
                ('niebla_habilitada',True),('sustituye_montaje',True)]:
            c=copy.deepcopy(self.c);c[key]=value
            with tempfile.TemporaryDirectory() as d:
                path=Path(d)/'config.json';path.write_text(json.dumps(c))
                with self.assertRaises(ValueError,msg=key):p10.resolve_inputs(path)
        for mutation in ('hash','missing','plate','passage','declaration','criteria'):
            c=copy.deepcopy(self.c);g=c['geometria']
            if mutation=='hash':c['fuentes'][0]['sha256']='0'*64
            elif mutation=='missing':c['fuentes'].pop()
            elif mutation=='plate':self.part(c,'placa_union_base_1')['etapas'][0]['suma'][0][0][1]=8
            elif mutation=='passage':self.part(c,'puente_suelo_central_1')['etapas'][2]['resta_cilindros'][0][0]=6
            elif mutation=='declaration':del g['pasos_puentes']['incidencias_m12']['ref_paso_tubo_2_25']
            else:c['parametros']['limite_diferencia_simetrica_porcentaje']=10
            with tempfile.TemporaryDirectory() as d:
                path=Path(d)/'config.json';path.write_text(json.dumps(c))
                with self.assertRaises(ValueError,msg=mutation):p10.resolve_inputs(path)

    def test_real_exports_catalog_and_checks(self):
        out=ROOT/p10.OUTPUT;catalog=read(out/'catalogo.json');report=read(out/'verificacion-conjunto.json')
        self.assertEqual(sum(e['tipo']=='solido_parametrico' for e in catalog['piezas']),75)
        self.assertEqual(sum(e['tipo']=='malla_referencia_m12' for e in catalog['piezas']),22)
        meshes={e['id'] for e in catalog['piezas'] if e['tipo']=='malla_referencia_m12'}
        self.assertFalse(meshes&set(self.solids))
        solid=cq.importers.importStep(str(out/catalog['step_subconjunto'])).val()
        self.assertTrue(solid.isValid());self.assertEqual(len(solid.Solids()),75)
        frame=report['estructura']
        self.assertEqual(len(report['servicios']),18)
        self.assertEqual([len(frame[k]) for k in ('pasos_puentes','secciones_puentes','empalmes','cuerpos_unidos','fijaciones',
            'apoyos_avellanado','inserciones_tuercas','paredes_tuercas','cuellos_zocalos','asientos_vidrio')],[5,4,10,2,46,6,34,34,12,2])
        self.assertEqual(sorted(p['tipo'] for p in frame['pasos_puentes']),['cable']*2+['tubo']*3)
        # Registered M12 weaknesses, pinned so that a correction or a new one is noticed.
        self.assertEqual(frame['pasos_abiertos_m12'],OPEN);self.assertEqual(frame['pasos_finos_m12'],THIN)
        self.assertEqual(frame['labios_finos_m12'],LIPS)
        widths={p['id']:p['ligamento_minimo_mm'] for p in frame['pasos_puentes']}
        self.assertEqual(widths['ref_paso_tubo_2_25'],0);self.assertEqual(widths['ref_paso_cable_2_2'],0)
        self.assertAlmostEqual(widths['ref_paso_tubo_2_80'],.1,delta=.01)
        self.assertAlmostEqual(widths['ref_paso_cable_1_2'],.5,delta=.01)
        self.assertGreater(widths['ref_paso_tubo_2_55'],1.3)
        cable=next(p for p in frame['pasos_puentes'] if p['id']=='ref_paso_cable_2_2')
        # The breach is only as tall as the nut slot; elsewhere the same 0.5 mm as its mirror remains.
        self.assertEqual(cable['cotas_del_minimo_mm'],[79.25,81.25]);self.assertAlmostEqual(cable['ligamento_maximo_mm'],.5,delta=.01)
        sections={s['id']:s for s in frame['secciones_puentes']}
        # Three Ø6.8 passages across 26 mm leave ligaments of 3.2 and 2.7 mm and a 0.1 mm skin.
        self.assertAlmostEqual(sections['puente_suelo_central_1']['seccion_minima_mm2'],(3.2+2.7+.1)*10,delta=.05)
        self.assertAlmostEqual(sections['puente_suelo_central_1']['x_mm'],38,delta=.26)
        self.assertEqual(sections['puente_suelo_central_1']['tramos'],3)
        for name in ('puente_suelo_central_2','puente_suelo_lateral_1','puente_suelo_lateral_2'):
            self.assertGreater(sections[name]['porcentaje'],60)
        for row in frame['empalmes']:
            self.assertGreaterEqual(len(row['modulos']),2)
            for tile in row['modulos']:
                self.assertEqual(len(tile['tornillos']),1);self.assertGreater(tile['contacto_mm2'],150)
        self.assertEqual(len(next(r for r in frame['empalmes'] if r['id']=='puente_suelo_central_1')['modulos']),4)
        self.assertEqual([(b['cuerpo'],b['empalmes'],b['conexo']) for b in frame['cuerpos_unidos']],
            [('base',6,True),('suelo_camara',4,True)])
        for row in frame['fijaciones']+frame['inserciones_tuercas']:self.assertEqual(row['interferencias'],[])
        self.assertEqual({n['resultado'] for n in frame['inserciones_tuercas']},{'libre'})
        for row in frame['apoyos_avellanado']:self.assertGreater(row['apoyo_propio_porcentaje'],99)
        walls={}
        for row in frame['paredes_tuercas']:walls.setdefault(row['grupo'],set()).add((row['pared_cabeza_mm'],row['pared_opuesta_mm']))
        self.assertEqual(walls,{'uniones_base':{(3,0)},'puentes_suelo':{(4.4,3)},'zocalos_a_suelo':{(.4,.5)}})
        for row in frame['cuellos_zocalos']:
            self.assertAlmostEqual(row['seccion_union_mm2'],12*2,places=2);self.assertAlmostEqual(row['ancho_mm'],2,places=3)
        for row in frame['asientos_vidrio']:
            self.assertEqual(row['paredes_detectadas'],6);self.assertGreater(row['apoyo_total_porcentaje'],99.5)
            self.assertAlmostEqual(sum(v for n,v in row['reparto_porcentaje'].items() if n.startswith('zocalo_')),96.56,delta=.05)
        # The checks of P9 are recalculated with the analytic plinths, hatch and bridges in place.
        floor=report['base_suelo']
        self.assertEqual(len(floor['tuercas_sin_trayectoria_m12']),4);self.assertEqual(len(floor['apoyos_reducidos_m12']),2)
        free=sum(n['resultado']=='libre' for n in report['extremos']['inserciones_tuercas']+floor['inserciones_tuercas'])
        self.assertEqual(free+len(report['soportes']['inserciones_tuercas'])+len(report['mastiles']['inserciones_tuercas'])
            +len(frame['inserciones_tuercas']),83)
        self.assertEqual(len(report['mantenimiento'])+len(report['modulo']['mantenimiento'])+len(report['soportes']['mantenimiento'])
            +len(report['mastiles']['mantenimiento'])+len(report['extremos']['mantenimiento'])+len(floor['mantenimiento']),27)
        worst={row['id']:row['diferencia_simetrica_m12_porcentaje'] for row in report['piezas_reconstruidas'] if row['id'] in self.solids}
        self.assertEqual(len(worst),17)
        # M12 meshes approximate every round hole with 40 chords: nothing else differs.
        self.assertLess(max(worst.values()),.03)
        for key in ('retirada_del_suelo_completo_validada','acceso_herramienta_validado','rigidez_validada',
                'union_del_vidrio_validada','impresion_validada'):
            self.assertIs(frame[key],False)
        self.assertEqual(report['fijaciones'],155)
        self.assertFalse(report['fabricacion_liberada']);self.assertFalse(report['encaje_fisico_validado'])
        for entry in catalog['piezas']:
            if entry['tipo']=='malla_referencia_m12':
                self.assertEqual(hashlib.sha256((out/entry['stl']).read_bytes()).hexdigest(),entry['sha256'])

    def test_registered_m12_meshes_show_the_same_weaknesses(self):
        # What P10 declares belongs to M12, not to the migration: the same checks on its meshes alone.
        cat,world,_=p2.reference_assembly(self.active)
        with tempfile.TemporaryDirectory() as d:
            frame=p10.structure_checks(cat,world,self.physical,self.c,Path(d))
        self.assertEqual(frame['pasos_abiertos_m12'],OPEN);self.assertEqual(frame['pasos_finos_m12'],THIN)
        self.assertEqual(frame['labios_finos_m12'],LIPS)
        section=next(s for s in frame['secciones_puentes'] if s['id']=='puente_suelo_central_1')
        self.assertAlmostEqual(section['seccion_minima_mm2'],60,delta=.05);self.assertEqual(section['tramos'],3)
        self.assertEqual({(w['pared_cabeza_mm'],w['pared_opuesta_mm']) for w in frame['paredes_tuercas'] if w['resultado']=='fino'},{(.4,.5)})
        self.assertEqual({n['resultado'] for n in frame['inserciones_tuercas']},{'libre'})

    def test_plugged_bridge_passage_is_rejected(self):
        name='puente_suelo_central_1'
        with tempfile.TemporaryDirectory() as d:
            world=self.replaced(name,self.solids[name].fuse(cylinder(6.8,3,(38,120,80),(0,0,1))),d)
            with self.assertRaisesRegex(ValueError,'Paso de puente bloqueado: ref_paso_tubo_2_55'):
                p10.passage_checks(self.g,self.cat,world,Path(d),only={'ref_paso_tubo_2_55'})

    def test_bridge_passage_without_wall_is_rejected(self):
        name='puente_suelo_lateral_1'
        with tempfile.TemporaryDirectory() as d:
            world=self.replaced(name,self.solids[name].cut(p2.box((8,8,12),(267,15.75,75))),d)
            with self.assertRaisesRegex(ValueError,'Pared de paso de puente no detectada: ref_paso_cable_1_2'):
                p10.passage_checks(self.g,self.cat,world,Path(d),only={'ref_paso_cable_1_2'})

    def test_undeclared_thin_ligament_and_nut_lip_are_rejected(self):
        g=copy.deepcopy(self.g);g['pasos_puentes']['incidencias_m12']={}
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,'Pared por debajo del criterio sin declarar: ref_paso_cable_1_2'):
                p10.passage_checks(g,self.cat,self.world,Path(d))
        del next(u for u in g['uniones'] if u['grupo']=='zocalos_a_suelo')['incidencia_pared_m12']
        with self.assertRaisesRegex(ValueError,'Pared por debajo del criterio sin declarar: zocalo_1_1_1'):
            p10.wall_checks(g,self.cat,self.world)

    def test_wider_bridge_voids_both_edge_declarations(self):
        # The same code follows edited dimensions. Two millimetres more on each edge enclose the outer passages:
        # a design decision for another candidate, not a correction of P10.
        c=copy.deepcopy(self.c);g=c['geometria'];name='puente_suelo_central_1'
        self.part(c,name)['etapas'][0]['suma']=[[[124.8,30,10],[25,105,76]]]
        tubes={'ref_paso_tubo_2_25','ref_paso_tubo_2_55','ref_paso_tubo_2_80'}
        with tempfile.TemporaryDirectory() as d:
            world=self.rebuilt(c,[name],d)
            with self.assertRaisesRegex(ValueError,'Incidencia M12 declarada que ya no se reproduce: ref_paso_tubo_2_25'):
                p10.passage_checks(g,self.cat,world,Path(d),only=tubes)
            for port in ('ref_paso_tubo_2_25','ref_paso_tubo_2_80'):del g['pasos_puentes']['incidencias_m12'][port]
            rows=p10.passage_checks(g,self.cat,world,Path(d),only=tubes)
            section=next(s for s in p10.section_checks(g,world) if s['id']==name)
        self.assertEqual([r['resultado'] for r in rows],['completo']*3)
        # Above the countersinks of the mast screws, what limits each outer passage is now its distance to the edge.
        self.assertAlmostEqual(rows[0]['ligamento_maximo_mm'],1.6,delta=.02);self.assertAlmostEqual(rows[2]['ligamento_maximo_mm'],2.1,delta=.02)
        self.assertGreater(min(r['ligamento_minimo_mm'] for r in rows),1)
        self.assertAlmostEqual(section['seccion_minima_mm2'],(30-3*6.8)*10,delta=.05);self.assertEqual(section['tramos'],4)

    def test_mirrored_nut_slots_close_the_breach_of_the_rear_side_bridge(self):
        c=copy.deepcopy(self.c);g=c['geometria'];name='puente_suelo_lateral_2'
        for row in next(u for u in g['uniones'] if u['grupo']=='puentes_suelo')['fijaciones']:
            if row['pieza']==name:row['borde_mm']=207
        with tempfile.TemporaryDirectory() as d:
            world=self.rebuilt(c,[name],d)
            row=p10.passage_checks(g,self.cat,world,Path(d),only={'ref_paso_cable_2_2'})[0]
            _,_,nuts=p10.fastener_checks(g,self.cat,world,self.physical,groups={'puentes_suelo'})
        # The 0.5 mm ligament to the edge stays, as in the front bridge; the passage no longer enters a nut slot.
        self.assertEqual(row['resultado'],'fino');self.assertAlmostEqual(row['ligamento_minimo_mm'],.5,delta=.01)
        self.assertEqual({n['resultado'] for n in nuts},{'libre'})

    def test_plugged_plate_pilot_blocks_the_installed_screw(self):
        name='placa_union_base_1';f=self.fix['base_1_1'];x=f['origen_mm'][0]
        with tempfile.TemporaryDirectory() as d:
            world=self.replaced(name,self.solids[name].fuse(cylinder(3.6,2,(x,3.5,79),(0,1,0))),d)
            with self.assertRaisesRegex(ValueError,'Asiento de estructura bloqueado'):
                p10.fastener_checks(self.g,self.cat,world,self.physical,groups={'uniones_base'})

    def test_filled_nut_slot_in_a_bridge_is_rejected(self):
        name='puente_suelo_central_2';f=self.fix['puente_2_230_113']
        # Material left at the mouth of the side entry: the installed seat is free, but the nut cannot be loaded.
        blocked=self.solids[name].fuse(p2.box((5.9,1.5,2.6),(230-2.95,107,79)))
        with tempfile.TemporaryDirectory() as d:
            world=self.replaced(name,blocked,d)
            self.assertEqual(p10.intersections(self.physical[f['tuerca']],{name:world[name]}),[])
            with self.assertRaisesRegex(ValueError,'Mantenimiento P10 bloqueado'):
                p10.fastener_checks(self.g,self.cat,world,self.physical,groups={'puentes_suelo'})

    def test_plate_beside_the_seam_and_missing_bridges_are_rejected(self):
        c=copy.deepcopy(self.c);g=c['geometria'];name='placa_union_base_1'
        self.part(c,name)['etapas'][0]['suma'][0][1][0]-=20  # both screws still exist, the plate reaches one tile only
        with tempfile.TemporaryDirectory() as d:
            world=self.rebuilt(c,[name],d)
            with self.assertRaisesRegex(ValueError,'Empalme que no une los módulos declarados: placa_union_base_1'):
                p10.splice_checks(g,self.g9,self.cat,world)
        g=copy.deepcopy(self.g);g['empalmes']=[s for s in g['empalmes'] if 'lateral' not in s['id']]
        with self.assertRaisesRegex(ValueError,'Módulos sin unir por sus empalmes: suelo_camara'):
            p10.splice_checks(g,self.g9,self.cat,self.world)

    def test_narrowed_widened_and_unsupported_glass_slots_are_rejected(self):
        name='zocalo_oculto_1_2';only={'asiento_vidrio_1'}
        with tempfile.TemporaryDirectory() as d:
            world=self.replaced(name,self.solids[name].fuse(p2.box((2,.5,3),(200,4.1,87))),d)
            with self.assertRaisesRegex(ValueError,'Ranura del vidrio bloqueada: asiento_vidrio_1'):
                p10.glass_checks(self.g,self.cat,world,self.physical,Path(d),only=only)
            world=self.replaced(name,self.solids[name].cut(p2.box((127.6,4.4,3.2),(136.2,3.8,87))),d)
            with self.assertRaisesRegex(ValueError,'Pared de ranura del vidrio no detectada: zocalo_oculto_1_2'):
                p10.glass_checks(self.g,self.cat,world,self.physical,Path(d),only=only)
            world=dict(self.world)
            for part in ('zocalo_oculto_1_1','zocalo_oculto_1_3'):  # the rail keeps 5 mm of its bottom at each end
                lo=p2.bounds(self.solids[part])[0]
                world[part]=p10.export_mesh(self.solids[part].cut(p2.box((94.8,3.8,1.2),(lo[0]+5,4.1,85.9))).clean(),Path(d)/(part+'.stl'))
            with self.assertRaisesRegex(ValueError,'Asiento del vidrio insuficiente: asiento_vidrio_1'):
                p10.glass_checks(self.g,self.cat,world,self.physical,Path(d),only=only)

    def test_thin_flange_neck_is_rejected(self):
        c=copy.deepcopy(self.c);g=c['geometria'];name='zocalo_oculto_1_1'
        self.part(c,name)['etapas'][0]['suma'][1]=[[12,13.5,3.5],[39,9.5,82.5]]  # the flange only reaches 0.5 mm under the rail
        with tempfile.TemporaryDirectory() as d:
            world=self.rebuilt(c,[name],d)
            with self.assertRaisesRegex(ValueError,'Cuello de pestaña insuficiente: cuello_zocalo_1_1_1'):
                p10.neck_checks(g,world,only={'cuello_zocalo_1_1_1'})

    def test_reduced_head_bearing_is_rejected(self):
        name='registro_suelo'
        with tempfile.TemporaryDirectory() as d:
            world=self.replaced(name,self.solids[name].cut(cylinder(5,6,(146.5,69,85),(0,0,1))),d)
            with self.assertRaisesRegex(ValueError,'Apoyo de avellanado insuficiente'):
                p10.fastener_checks(self.g,self.cat,world,self.physical,groups={'registro_suelo'})

    def test_deeper_nut_and_thicker_flange_void_the_lip_declaration(self):
        # A nut 0.6 mm lower under a flange 0.6 mm thicker leaves a 1 mm lip: the declaration must then be withdrawn.
        c=copy.deepcopy(self.c);g=c['geometria'];cat=copy.deepcopy(self.cat);name='zocalo_oculto_1_1';ids={'zocalo_1_1_1','zocalo_1_1_2'}
        for box in self.part(c,name)['etapas'][0]['suma'][1:]:box[0][2]=4.1;box[1][2]=81.9
        physical=dict(self.physical)
        for f in cat['fijaciones']:
            if f['id'] in ids:
                f['tuerca_inicio_mm'][2]-=.6;physical[f['tuerca']]=self.physical[f['tuerca']].copy().apply_translation((0,0,-.6))
        with tempfile.TemporaryDirectory() as d:
            world=self.rebuilt(c,[name],d,cat)
            with self.assertRaisesRegex(ValueError,'Incidencia M12 declarada que ya no se reproduce: zocalo_1_1_1'):
                p10.wall_checks(g,cat,world,only=ids)
            del next(u for u in g['uniones'] if u['grupo']=='zocalos_a_suelo')['incidencia_pared_m12']
            rows=p10.wall_checks(g,cat,world,only=ids)
            _,_,nuts=p10.fastener_checks(g,cat,world,physical,groups={'zocalos_a_suelo'})
        self.assertEqual([(r['pared_cabeza_mm'],r['pared_opuesta_mm'],r['resultado']) for r in rows],[(1,.5,'completo')]*2)
        self.assertEqual({n['resultado'] for n in nuts},{'libre'})

    def test_step_wrong_position_fails_even_with_equal_volume(self):
        name='puente_suelo_lateral_1';solid=self.solids[name]
        with self.assertRaisesRegex(ValueError,'desplazado'):
            p10.part_check(name,solid,solid.translate((0,.5,0)),self.world[name],self.world[name])

    def test_parameters_drive_the_solids_and_their_checks(self):
        # One millimetre more of plate moves its inner face past the end of the nut pocket, which was open
        # there: the nut can no longer be loaded. Such a variant needs its own candidate.
        c=copy.deepcopy(self.c);name='placa_union_base_5';self.part(c,name)['etapas'][0]['suma'][0][0][0]=8
        with tempfile.TemporaryDirectory() as d:
            world=self.rebuilt(c,[name],d)
            self.assertAlmostEqual(world[name].bounds[1][0],11,places=5)
            with self.assertRaisesRegex(ValueError,'Mantenimiento P10 bloqueado'):
                p10.fastener_checks(c['geometria'],self.cat,world,self.physical,groups={'uniones_base'})

if __name__=='__main__':unittest.main()
