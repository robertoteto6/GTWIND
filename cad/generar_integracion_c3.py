"""M10: integrate the N2 cartridge manifold with a cradle and wide feeds.

Commercial tubing elasticity, sealing and bend radii are not validated.
The existing M9 and N2 deliveries are immutable inputs to this revision.
"""
import hashlib
import json
from pathlib import Path
import shutil

import numpy as np
import trimesh

import generar_montaje_c3 as m
from generar_extremos_c3 import joint, insertions
from recorridos_c3 import fillet_path, envelope

ROOT=Path(__file__).resolve().parents[1]
C=json.loads((ROOT/'data/c3-integracion.json').read_text())


def load_refs(path):
    scene=trimesh.load(path,force='scene'); world={}
    for name in scene.graph.nodes_geometry:
        t,g=scene.graph[name];v=scene.geometry[g].copy();v.apply_transform(t);v.apply_scale(1000)
        world[name]=v
    return world


def nozzle(y,z):
    p,t,info=fillet_path([[38,y,z-22],[38,y,z],[53,y,z]],8)
    outside=envelope(p,t,4);inside=envelope(p,t,2)
    solid=m.union(outside,m.cylinder(6.4,5.5,(38,y,z-27)),
                  m.cylinder(4.4,8,(38,y,z-35)),m.cylinder(6,2,(47,y,z),(1,0,0)))
    for dz in (z-33,z-30):
        profile=np.array([[0,0],[2.2,0],[2.4,.8],[2.2,1.2],[0,1.2]])
        solid=m.union(solid,m.transform(trimesh.creation.revolve(profile,sections=40),(38,y,dz),(0,0,1)))
    solid=m.cut(solid,inside,m.cylinder(3.2,13.1,(38,y,z-35.1)),
                m.cylinder(2,.3,(53-.1,y,z),(1,0,0)))
    return solid,dict(centro_entrada_mm=[38,y,z-35],punta_mm=[53,y,z],
                      paso_espiga_mm=3.2,longitud_espiga_mm=8,paso_cuerpo_mm=3.2,
                      longitud_cuerpo_mm=5,interior_codo_mm=2,**info)


def main():
    for f in C['fuentes']:
        assert hashlib.sha256((ROOT/f['ruta']).read_bytes()).hexdigest()==f['sha256'],f['ruta']
    m.C=C;m.OUT=ROOT/C['salida'];m.SOURCE=ROOT/C['montaje']['fuente_geometria']
    m.CAT=json.loads((m.SOURCE/'catalogo.json').read_text());basecat=m.CAT
    m.world.clear();m.groups.clear();m.refs.clear();m.fixations.clear();insertions.clear();m.load_source()
    obsolete={f['id'] for f in basecat['fijaciones'] if f['id'].startswith(('guia_','tapa_guia_','distribuidor_','tapa_distribuidor_'))}
    m.fixations.extend(f for f in basecat['fijaciones'] if f['id'] not in obsolete)
    for f in basecat['fijaciones']:
        if f['id'] in obsolete:
            for key in ('tornillo','tuerca'):m.refs.pop(f[key],None)
    for n in list(m.refs):
        if n.startswith(('ref_recorrido_T','ref_recorrido_COMUN','ref_paso_tubo_','ref_junta_distribuidor')):del m.refs[n]
    for n in ('distribuidor_humo','tapa_distribuidor'):del m.world[n];del m.groups[n]
    n2cat=json.loads((ROOT/C['fuente_conexiones']/'catalogo.json').read_text())
    module=load_refs(ROOT/C['fuente_conexiones']/'3d/modulo-conexiones.glb')
    for n,v in module.items():
        if n.startswith('ref_'):m.refs[n]=v
        else:m.world[n]=v;m.groups[n]='humedo'
    m.fixations.extend(n2cat['fijaciones'])
    deck=m.union(*[v for n,v in m.world.items() if n.startswith('suelo_camara_')])
    beam=m.world['puente_suelo_central_1']
    # Close obsolete tube passages and both original manifold anchor holes.
    for port in basecat['pasos_servicios']:
        if port['tipo']!='tubo':continue
        x,y=port['centro_xy_mm'];deck=m.union(deck,m.cylinder(5.05,4,(x,y,86)))
        if port['puente']:beam=m.union(beam,m.cylinder(5.05,10,(x,y,76)))
    for x,y in ((36,100),(104,114)):
        deck=m.union(deck,m.cylinder(6.6,4,(x,y,86)))
        if x==104:beam=m.union(beam,m.cylinder(6.6,10,(x,y,76)))
    guides=[];ports=[];nozzles=[]
    for i,y in enumerate((50,120,190),1):
        name=f'mastil_boquillas_{i}'
        foot=trimesh.boolean.intersection([m.world[name],m.box((28,20,6),(27,y-10,90))],engine='manifold')
        old_y=(114,120,126) if i==2 else (y,)
        for oy in old_y:foot=m.union(foot,m.cylinder(5.05,6,(36,oy,90)))
        post=m.union(foot,m.box((5,24,92),(28,y-19,96)))
        outlets=list(zip(C['integracion']['y_puntas_centrales_mm'],(25,55,80))) if i==2 else [(y,45)]
        for yp,h in outlets:
            suffix=f'{i}_{h}';z=90+h;anchor_y=100 if i==2 and h==25 else y-16
            hole=m.cylinder(6.8,23,(38,yp,75))
            post=m.cut(post,hole);deck=m.cut(deck,hole)
            if i==2:beam=m.cut(beam,hole)
            ports.append(dict(id='ref_paso_tubo_'+suffix,tipo='tubo',centro_xy_mm=[38,yp],
                              z_mm=[76 if i==2 else 86,96],paso_mm=6.8,reserva_mm=6,
                              mastil=name,puente='puente_suelo_central_1' if i==2 else None))
            body=m.union(m.box((8,8,5),(44,yp-4,z-5)),m.box((8,5,9),(44,yp+1,z-9)),
                         m.box((14,9.5,8),(34,anchor_y-6,z-8)),
                         m.box((4,abs(yp-anchor_y)+7,8),(44,anchor_y-6,z-8)))
            cap=m.union(m.box((8,8,5),(44,yp-4,z)),m.box((8,2,5),(44,yp+4,z)))
            post=m.union(post,m.box((7,6,12),(27,anchor_y-3,z-9)))
            post,body=joint(post,body,f'guia_{suffix}','guias_a_mastiles',
                            (42,anchor_y,z-4),(-1,0,0),16,10.5,1,min(y-19,anchor_y-3),
                            ['guía retirada del mástil, boquilla y tubo fuera; en banco'])
            body=m.cut(body,m.cylinder(6.8,6.2,(42,anchor_y,z-4),(1,0,0)))
            body,cap=joint(body,cap,f'tapa_guia_{suffix}','tapas_a_guias',
                           (48,yp+5,z+5),(0,0,-1),12,9.1,1,yp+6,
                           ['guía retirada del mástil, boquilla y tubo fuera; en banco'])
            body=m.union(body,m.box((4,3,5),(46,yp-6,z-5)))
            body=m.cut(body,m.box((2.4,2.4,2.2),(46.8,yp-5.7,z-2.1)))
            cap=m.union(cap,m.box((2,2,2),(47,yp-5.5,z-2)))
            for v in [m.cylinder(4.6,10,(43,yp,z),(1,0,0)),m.cylinder(6.4,2.4,(46.8,yp,z),(1,0,0))]:
                body=m.cut(body,v);cap=m.cut(cap,v)
            m.world['guia_tubo_'+suffix]=body;m.world['tapa_guia_'+suffix]=cap
            nozzle_id='boquilla_'+suffix;v,info=nozzle(yp,z)
            m.world[nozzle_id]=v;m.groups[nozzle_id]='humedo'
            nozzles.append(dict(id=nozzle_id,ramal='T'+str(len(nozzles)+1),**info))
            guides.append(dict(guia='guia_tubo_'+suffix,tapa='tapa_guia_'+suffix,
                               boquilla=nozzle_id,centro_yz_mm=[yp,z],brida_diametro_mm=6,
                               bolsillo_mm=[46.8,49.2],retencion_axial_geometrica=True))
        m.world[name]=post
    # Enlarge the nominal dry crossing in the reservoir hood, offset from
    # the post to the new X=38 riser. Reclose the old open centre first.
    hood=m.world['campana_deposito']
    hood=m.union(hood,m.cylinder(10,10,(36,190,72)),m.cylinder(12.8,10,(38,190,72)))
    hood=m.cut(hood,m.cylinder(6.8,12,(38,190,71)));m.world['campana_deposito']=hood
    # The manifold rests in a cradle; its removable upper frame clamps the
    # dry perimeter of the cover, with long screws into the cradle below.
    cradle=m.union(m.box((74,42,7),(42,90,44.5)),
                   m.box((2,42,23.5),(42,90,48.5)),m.box((2,42,23.5),(114,90,48.5)),
                   m.box((12,12,37.5),(30,88,48.5)),m.box((16,10,3),(30,90,48.5)),
                   m.box((22,6,3),(104,126,48.5)),m.box((12,16,3),(114,126,48.5)),m.box((12,12,37.5),(114,136,48.5)))
    cradle=m.cut(cradle,m.box((3,9,12),(41.5,97.5,61)))
    upper=m.cut(m.box((74,42,3),(42,90,72)),m.box((62,30,3.2),(48,96,71.9)))
    # Reuse the declared dry corners; wet cavity and gasket remain untouched.
    for k,(x,y,edge) in enumerate(((46,94,90),(110,128,132)),1):
        cradle,upper=joint(cradle,upper,f'm10_marco_{k}','marco_a_cuna',
                           (x,y,75),(0,0,-1),30,24.1,1,edge,
                           ['módulo fuera de la base; marco, tubos y cartuchos retirados para cargar tuercas'])
        pilot=m.cylinder(3.6,31,(x,y,44),(0,0,1))
        for n in ('n2_distribuidor','n2_tapa'):m.world[n]=m.cut(m.world[n],pilot)
    for k,(x,y,edge) in enumerate(((36,94,30),(120,142,126)),1):
        cradle,deck=joint(cradle,deck,f'm10_cuna_{k}','cuna_a_suelo',
                          (x,y,90),(0,0,-1),35,31.1,0,edge,
                          ['suelo separado de la base, tubos y módulo retirados; en banco'])
    m.world['cuna_distribuidor']=cradle;m.groups['cuna_distribuidor']='estructura'
    m.world['marco_distribuidor']=upper;m.groups['marco_distribuidor']='estructura'
    m.world['puente_suelo_central_1']=beam;m.split_xy('suelo_camara',deck)
    for r in C['rutas']:
        p,t,_=fillet_path(r['puntos_mm'],r['radio_objetivo_mm'])
        v=envelope(p,t,r['diametro_mm']);v.visual.vertex_colors=[39,146,114,255]
        m.refs['ref_recorrido_'+r['id']]=v
    m.export()
    cat=json.loads((m.OUT/'catalogo.json').read_text())
    old={p['archivo']:p for p in basecat['piezas']};old_instances={i['id']:i for i in basecat['instancias']}
    modified=('suelo_camara_','puente_suelo_central_1.','mastil_boquillas_',
              'guia_tubo_','tapa_guia_','campana_deposito')
    unchanged=[]
    for p in cat['piezas']:
        if p['archivo'] in old and not p['archivo'].startswith(modified):
            shutil.copyfile(m.SOURCE/'3d'/p['archivo'],m.OUT/'3d'/p['archivo']);p.update(old[p['archivo']]);unchanged.append(p['archivo'])
    for i in cat['instancias']:
        if i['pieza']+'.stl' in unchanged:i.update(old_instances[i['id']])
    cat.update(piezas_m9_identicas=unchanged,guias_partidas=guides,boquillas_desmontables=nozzles,
               inserciones_tuercas_integracion=insertions,inserciones_tuercas_n2=n2cat['inserciones_tuercas'],
               pasos_servicios=[p for p in basecat['pasos_servicios'] if p['tipo']=='cable']+ports,
               rutas=C['rutas'],montaje_cuna_a_suelo=True,ventilacion_deposito_modelada=False,
               sellado_validado=False,retirada_inicial_con_enlaces_validada=False)
    for k in ('cubierta_transparente','juntas_extremos','retenedores_led','modulos_inferiores','peines_organizacion'):
        cat[k]=basecat[k]
    (m.OUT/'catalogo.json').write_text(json.dumps(cat,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':main()
