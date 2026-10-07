"""C3-M1 clamp geometry, tool access and conservative continuous floor lift."""
from collections import Counter
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--config',type=Path,default=ROOT/'data/c3-montaje.json')
C=json.loads(parser.parse_args().config.read_text());OUT=ROOT/C['salida']
CAT=json.loads((OUT/'catalogo.json').read_text())
source=ROOT/C['montaje']['fuente_geometria']
assert hashlib.sha256((source/'catalogo.json').read_bytes()).hexdigest()==CAT['sha256_catalogo_fuente']
original=json.loads((source/'catalogo.json').read_text())
for p in original['piezas']:
    assert hashlib.sha256((source/'3d'/p['archivo']).read_bytes()).hexdigest()==p['sha256']
world={}
for item in CAT['instancias']:
    m=trimesh.load_mesh(OUT/'3d'/f"{item['pieza']}.stl")
    m.apply_transform(item['stl_a_mundo_mm']);world[item['id']]=m
scene=trimesh.load(OUT/'3d/vitrina-ensamblada.glb',force='scene');refs={}
for n in scene.graph.nodes_geometry:
    if n.startswith('ref_'):
        t,g=scene.graph[n];m=scene.geometry[g].copy();m.apply_transform(t);m.apply_scale(1000);refs[n]=m
fixations=CAT['fijaciones']
coupon_info=CAT['cupon_fuera_del_montaje']
coupon_path=OUT/'3d'/coupon_info['archivo'];coupon=trimesh.load_mesh(coupon_path)
assert hashlib.sha256(coupon_path.read_bytes()).hexdigest()==coupon_info['sha256']
assert coupon.is_volume and len(coupon.split())==1 and max(coupon.extents)<=180
counts=Counter(f"M3x{f['longitud_mm']}_{f['cabeza']}" for f in fixations)
assert counts==Counter(C['montaje']['tornillos_nuevos']),counts
assert len(fixations)==C['montaje']['tuercas_m3_nuevas']
assert len([n for n in refs if n.startswith('ref_fijacion_') and n.endswith('_arandela')])==4


def cylinder(d,h,start,direction):
    m=trimesh.creation.cylinder(radius=d/2,height=h,sections=32)
    m.apply_transform(trimesh.geometry.align_vectors((0,0,1),direction))
    m.apply_translation(np.asarray(start)+np.asarray(direction)*h/2);return m


def intersections(probe,targets):
    result=[]
    for name,m in targets.items():
        overlap=np.minimum(probe.bounds[1],m.bounds[1])-np.maximum(probe.bounds[0],m.bounds[0])
        if min(overlap)<=1e-3:continue
        both=trimesh.boolean.intersection([probe,m],engine='manifold')
        volume=abs(float(both.volume)) if len(both.faces) else 0
        if volume>.02:result.append(dict(pieza=name,mm3=round(volume,4)))
    return result


shafts=[];tools=[];supports=[]
for f in fixations:
    p=np.asarray(f['origen_mm']);d=np.asarray(f['direccion']);length=f['longitud_mm']
    shaft=cylinder(3,length-1.8,p+1.8*d,d)
    hit=intersections(shaft,world)
    if hit:shafts.append(dict(fijacion=f['id'],choques=hit))
    # A screw needs printed material beside the hole at BOTH clamped sides;
    # otherwise a clear shaft alone could falsely approve a floating clamp.
    annulus=trimesh.boolean.difference([cylinder(6,0.3,p+1.9*d,d),cylinder(3.7,.5,p+1.8*d,d)],engine='manifold')
    head_support=intersections(annulus,world)
    nut_p=np.asarray(f['tuerca_inicio_mm'])
    annulus_n=trimesh.boolean.difference([cylinder(5.4,.3,nut_p-.3*d,d),cylinder(3.7,.5,nut_p-.4*d,d)],engine='manifold')
    support_targets={**world,**{n:m for n,m in refs.items() if n=='ref_ventilador' or n.endswith('_arandela')}}
    nut_support=intersections(annulus_n,support_targets)
    assert head_support and nut_support,(f['id'],'unseated head/nut',head_support,nut_support)
    supports.append(dict(fijacion=f['id'],asiento_cabeza=[r['pieza'] for r in head_support],asiento_tuerca=[r['pieza'] for r in nut_support]))
    # Upper pieces and miniature must be removed to reach screws in the floor.
    targets={n:m for n,m in world.items() if m.bounds[1,2]<=90.001}
    if f['grupo'] in {'marcos_a_suelo','bridas_techo'}:
        targets={n:m for n,m in {**world,**refs}.items() if n!=f['tornillo']}
        if f['grupo']=='marcos_a_suelo':
            targets={n:m for n,m in targets.items() if not n.startswith(('ref_panel','ref_coche','apoyo_rueda_'))}
    if f['grupo']=='zocalos_a_suelo':
        targets={n:m for n,m in {**world,**refs}.items() if n!=f['tornillo']
            and not n.startswith(('ref_panel','ref_coche','apoyo_rueda_','canal_luz_','ref_led_',
                'retenedor_led_','ref_fijacion_reten_led_'))}
    if f['grupo'] in {'extremos_a_suelo','tapas_extremos','rejilla_a_salida'}:
        targets={n:m for n,m in {**world,**refs}.items() if n!=f['tornillo']
            and not n.startswith(('ref_panel','ref_coche','apoyo_rueda_','canal_luz_','ref_led_',
                'retenedor_led_','ref_fijacion_reten_led_'))}
        if f['grupo']=='extremos_a_suelo':
            # Access is on the bench after removing the complete upper floor.
            targets={n:m for n,m in targets.items() if n.startswith(('suelo_camara_',
                'puente_suelo_','zocalo_oculto_','plenum_entrada_','pared_salida_',
                'tapa_entrada_','tapa_salida_','rejilla_salida_', 'ref_junta_'))}
    if f['grupo'] in {'luces_a_suelo','mastiles_a_suelo','guias_a_mastiles'}:
        targets={n:v for n,v in {**world,**refs}.items() if n!=f['tornillo']
            and not n.startswith(('ref_panel','ref_coche','apoyo_rueda_'))}
        if f['grupo'] in {'luces_a_suelo','mastiles_a_suelo'}:
            # Screw heads underneath: the whole floor assembly is on the bench.
            targets={n:v for n,v in targets.items() if n.startswith(('suelo_camara_',
                'puente_suelo_','zocalo_oculto_','plenum_entrada_','pared_salida_',
                'tapa_entrada_','tapa_salida_','rejilla_salida_','mastil_boquillas_',
                'guia_tubo_', 'canal_luz_', 'ref_paso_', 'ref_tubo_', 'ref_led_', 'ref_fijacion_'))}
            targets={n:v for n,v in targets.items() if not n.startswith(('ref_fijacion_base_',
                'ref_fijacion_entrada_', 'ref_fijacion_caja_fan_', 'ref_fijacion_descarga_', 'ref_fijacion_fan_'))}
    if f['grupo'] in {'tapa_a_caja','campana_a_deposito'}:
        # Whole upper floor is removed before opening the lower modules.
        targets={n:v for n,v in {**world,**refs}.items() if n!=f['tornillo']
            and not n.startswith(('suelo_camara_','puente_suelo_','zocalo_oculto_',
                'plenum_entrada_','pared_salida_','tapa_entrada_','tapa_salida_',
                'rejilla_salida_','mastil_boquillas_','guia_tubo_','canal_luz_',
                'ref_panel','ref_coche','apoyo_rueda_','ref_junta_','ref_led_',
                'ref_tubo_','ref_paso_','retenedor_led_','tapa_guia_','peine_','tapa_peine_','ref_organizacion_'))}
    if f['grupo'] in {'tapa_a_caja','campana_a_deposito'}:
        removed_upper={n for a in fixations if a['grupo'] in {'puentes_suelo','zocalos_a_suelo',
            'extremos_a_suelo','tapas_extremos','rejilla_a_salida','luces_a_suelo',
            'mastiles_a_suelo','guias_a_mastiles','suelo_a_base','colector_a_suelo',
            'retenedores_a_canales','tapas_a_guias','peines_a_suelo','tapas_a_peines'}
            for n in (a['tornillo'],a['tuerca'])}
        targets={n:v for n,v in targets.items() if n not in removed_upper}
    if f['grupo']=='retenedores_a_canales':
        suffix='_'.join(f['id'].split('_')[2:4])
        targets={n:v for n,v in {**world,**refs}.items() if n!=f['tornillo']
            and (n in {'canal_luz_'+suffix,'retenedor_led_'+suffix,'ref_led_'+suffix}
                or n.startswith('ref_fijacion_reten_led_'+suffix+'_'))}
    if f['grupo']=='tapas_a_guias':
        suffix=f['id'].removeprefix('tapa_guia_')
        targets={n:v for n,v in {**world,**refs}.items() if n!=f['tornillo']
            and n in {'guia_tubo_'+suffix,'tapa_guia_'+suffix,'ref_tubo_'+suffix,f['tuerca']}}
    if f['grupo']=='peines_a_suelo':
        targets={n:v for n,v in {**world,**refs}.items() if n!=f['tornillo']
            and (n.startswith(('suelo_camara_','puente_suelo_','peine_',
                'tapa_peine_','ref_organizacion_')))}
    if f['grupo']=='tapas_a_peines':
        targets={n:v for n,v in {**world,**refs}.items() if n!=f['tornillo']
            and n.startswith(('peine_','tapa_peine_','ref_organizacion_',
                'suelo_camara_','puente_suelo_'))}
        # The comb has been removed from the floor and placed on the bench.
        # The floor no longer covers the straight approach to its cap.
        targets={n:v for n,v in targets.items() if not n.startswith(('suelo_camara_','puente_suelo_'))}
    if f['grupo']=='fan_a_placa':
        targets={n:m for n,m in targets.items() if not n.startswith(('suelo_camara_','puente_suelo_','cuello_colector_'))}
    tool=cylinder(6,14.9,p-15*d,d)
    hit=intersections(tool,targets)
    if hit:tools.append(dict(fijacion=f['id'],choques=hit))

# Every base and floor tile must connect through actual clamping seats.
graph={}
for item in supports:
    for a in item['asiento_cabeza']:
        for b in item['asiento_tuerca']:
            graph.setdefault(a,set()).add(b);graph.setdefault(b,set()).add(a)
visited=set();queue=['base_1_1']
while queue:
    n=queue.pop()
    if n in visited:continue
    visited.add(n);queue.extend(graph.get(n,()))
required={n for n in world if n.startswith(('base_','suelo_camara_','puente_suelo_','placa_union_base_','conducto_entrada_'))}
required.update(('cuello_colector_ventilador','caja_descarga_ventilador','conducto_descarga'))
if C['revision']=='C3-M2':
    required.update(n for n in world if n.startswith(('marco_lateral_','brida_techo_')))
if C['revision'] in {'C3-M3','C3-M4','C3-M5','C3-M6','C3-M7','C3-M8'}:
    required.update(n for n in world if n.startswith('zocalo_oculto_'))
if C['revision'] in {'C3-M4','C3-M5','C3-M6','C3-M7','C3-M8'}:
    required.update(n for n in world if n.startswith(('plenum_entrada_', 'pared_salida_',
        'tapa_entrada_', 'tapa_salida_', 'rejilla_salida_')))
if C['revision'] in {'C3-M5','C3-M6','C3-M7','C3-M8'}:
    required.update(n for n in world if n.startswith(('canal_luz_', 'mastil_boquillas_', 'guia_tubo_')))
if C['revision'] in {'C3-M6','C3-M7','C3-M8'}:
    required.update(('caja_control_seca','tapa_control','bandeja_deposito','campana_deposito'))
if C['revision'] in {'C3-M7','C3-M8'}:
    required.update(n for n in world if n.startswith(('retenedor_led_','tapa_guia_')))
if C['revision']=='C3-M8':
    required.update(n for n in world if n.startswith(('peine_','tapa_peine_')))
assert required<=visited,required-visited

# Floor plates and their ten bridge screws travel as one removable assembly.
moving={n:m for n,m in world.items() if n.startswith(('suelo_camara_','puente_suelo_'))}
if C['revision'] in {'C3-M3','C3-M4','C3-M5','C3-M6','C3-M7','C3-M8'}:
    moving.update({n:m for n,m in world.items() if n.startswith('zocalo_oculto_')})
if C['revision'] in {'C3-M4','C3-M5','C3-M6','C3-M7','C3-M8'}:
    moving.update({n:m for n,m in {**world,**refs}.items() if n.startswith(('plenum_entrada_',
        'pared_salida_', 'tapa_entrada_', 'tapa_salida_', 'rejilla_salida_', 'ref_junta_'))})
if C['revision'] in {'C3-M5','C3-M6','C3-M7','C3-M8'}:
    moving.update({n:v for n,v in {**world,**refs}.items() if n.startswith(('canal_luz_',
        'mastil_boquillas_', 'guia_tubo_', 'retenedor_led_', 'tapa_guia_', 'peine_', 'tapa_peine_', 'ref_organizacion_', 'ref_paso_', 'ref_tubo_', 'ref_led_'))})
for f in fixations:
    if f['grupo'] in {'puentes_suelo','zocalos_a_suelo','extremos_a_suelo','tapas_extremos','rejilla_a_salida','luces_a_suelo','mastiles_a_suelo','guias_a_mastiles','retenedores_a_canales','tapas_a_guias','peines_a_suelo','tapas_a_peines'}:
        moving[f['tornillo']]=refs[f['tornillo']];moving[f['tuerca']]=refs[f['tuerca']]
    if f['grupo']=='marcos_a_suelo':
        moving[f['tuerca']]=refs[f['tuerca']]
removed_hardware={n for f in fixations if f['grupo'] in {'suelo_a_base','colector_a_suelo'} for n in (f['tornillo'],f['tuerca'])}
fixed={n:m for n,m in {**world,**refs}.items() if n not in moving and n not in removed_hardware and m.bounds[1,2]<=90.001}
swept_collisions=[]
partitions=[]
for n,m in moving.items():
    # A bounding prism over the complete 60 mm travel is conservative: if
    # empty of obstacles, every intermediate actual mesh position is clear.
    components=[m]
    if n.startswith(('suelo_camara_','zocalo_oculto_')) and m.bounds[0,2]<85.999:
        # New receiver feet project below the slab. An overall bounding box
        # would fill the air holes and falsely hit the collector. Partition
        # the ACTUAL mesh at Z=86, verify volume, then bound every lower solid.
        lo,hi=m.bounds.copy();lo[:2]-=.1;hi[:2]+=.1
        def region(z0,z1):
            b=trimesh.creation.box(extents=[hi[0]-lo[0],hi[1]-lo[1],z1-z0])
            b.apply_translation([(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,(z0+z1)/2]);return b
        upper=trimesh.boolean.intersection([m,region(86,91)],engine='manifold')
        lower=trimesh.boolean.intersection([m,region(82,86)],engine='manifold')
        assert abs(upper.volume+lower.volume-m.volume)<.02,(n,'partition volume')
        # Coplanar zero-thickness faces at the cut can bridge separate feet.
        # The upper slab bound already covers that entire plane. Bound each
        # connected lower boundary after removing these plane-only triangles;
        # no actual material below Z=86 is discarded.
        lower.update_faces(np.any(lower.triangles[:,:,2]<85.9999,axis=1))
        lower.remove_unreferenced_vertices()
        components=[upper,*lower.split(only_watertight=False)]
        partitions.append(dict(pieza=n,envolventes_apoyos_inferiores=len(components)-1,volumen_particion_conservado=True,
            plano_corte_mm=86,caras_coplanares_cubiertas_por_losa=True))
    for k,part in enumerate(components):
        low,high=part.bounds.copy();high[2]+=60
        sweep=trimesh.creation.box(extents=high-low);sweep.apply_translation((high+low)/2)
        hit=intersections(sweep,fixed)
        if hit:swept_collisions.append(dict(pieza_movil=n,particion=k,choques=hit))

# Tray and four fuse reservations lift after the entire floor and dry lid are
# removed. Fuse leads are absent and must be disconnected before this step.
tray_moving={'bandeja_fusibles':world['bandeja_fusibles']}
tray_moving.update({n:m for n,m in refs.items() if n.startswith('ref_control_HF')})
tray_fixed={n:m for n,m in {**world,**refs}.items() if n not in moving and n not in tray_moving
    and n!='tapa_control' and n not in removed_hardware
    and n not in {'ref_control_TORNILLO_5','ref_control_TORNILLO_6'} and m.bounds[1,2]<=90.001}
tray_collisions=[]
for n,m in tray_moving.items():
    low,high=m.bounds.copy();high[2]+=75
    sweep=trimesh.creation.box(extents=high-low);sweep.apply_translation((high+low)/2)
    hit=intersections(sweep,tray_fixed)
    if hit:tray_collisions.append(dict(pieza_movil=n,choques=hit))

report=dict(revision=C['revision'],stl_distintos=len(world),fijaciones=len(fixations),
    cupon_calibracion_malla_verificada=True,
    tornillos_nuevos=dict(counts),tuercas_nuevas=len(fixations),arandelas_nuevas=4,
    recorridos_vastago_evaluados=len(fixations),vastagos_obstruidos=shafts,
    asientos_cabeza_y_tuerca= supports,
    herramientas_rectas_diametro_mm=6,accesos_evaluados=len(fixations),accesos_obstruidos=tools,
    extraccion_suelo=dict(desplazamiento_mm=60,metodo='Prismas envolventes conservadores del barrido continuo',
        piezas_moviles=len(moving),colisiones=swept_collisions,particiones_suelo=partitions,
        requiere=['Retirar coche, apoyos, paneles y estructura superior','Desconectar tubos y luces',
            'Retirar seis tornillos de suelo a base y cuatro de colector a suelo',
            'Dejar los diez tornillos de puentes en el suelo']),
    fuentes_D1_conservadas=True,envolvente_mm=C['exterior_mm'],
    base_suelo_y_ductos_conectados_por_asientos=True,
    extraccion_bandeja=dict(desplazamiento_mm=75,piezas_moviles=len(tray_moving),colisiones=tray_collisions,
        requiere=['Retirar suelo completo y tapa de caja seca','Soltar cableado de fusibles y guía de salida',
            'Retirar los dos tornillos M1 de la bandeja'],cables_individuales_modelados=False),
    fijaciones_inferiores_comprobadas=True,fijaciones_superiores_cerradas=False,
    rigidez_validada=False,estanqueidad_validada=False,arnes_verificado=False,ensayos_fisicos=0,
    alcance='Geometría nominal y acceso según desmontaje; no prueba apriete, rosca, resistencia ni impresión')
(OUT/'verificacion-montaje.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='asientos_cabeza_y_tuerca'},ensure_ascii=False,indent=2))
assert not shafts and not tools and not swept_collisions and not tray_collisions,'See verificacion-montaje.json'
