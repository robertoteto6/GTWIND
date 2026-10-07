"""M9: replace the tube comb by a nominal manifold and route five elbow feeds.

Commercial diameters and bend radii are design assumptions. Port sockets do
not provide a validated fluid seal or axial grip. No hardware/firmware enabled.
"""
import hashlib
import json
from pathlib import Path
import shutil

import numpy as np
import trimesh

import generar_montaje_c3 as m
from generar_extremos_c3 import joint,insertions
from recorridos_c3 import fillet_path,envelope

ROOT=Path(__file__).resolve().parents[1]
C=json.loads((ROOT/'data/c3-distribucion.json').read_text())
m.C=C;m.OUT=ROOT/C['salida'];m.SOURCE=ROOT/C['montaje']['fuente_geometria']
m.CAT=json.loads((m.SOURCE/'catalogo.json').read_text())


def bore_path(points,diameter):
    return m.union(*[m.cylinder(diameter,np.linalg.norm(np.asarray(b)-a),a,
                    (np.asarray(b)-a)/np.linalg.norm(np.asarray(b)-a))
                    for a,b in zip(points,points[1:])])


def main():
    for f in C['fuentes']:
        assert hashlib.sha256((ROOT/f['ruta']).read_bytes()).hexdigest()==f['sha256'],f['ruta']
    m.load_source()
    obsolete={f['id'] for f in m.CAT['fijaciones'] if f['id'].startswith(('guia_','tapa_guia_','peine_tubos_','tapa_peine_tubos_'))}
    m.fixations.extend(f for f in m.CAT['fijaciones'] if f['id'] not in obsolete)
    for f in m.CAT['fijaciones']:
        if f['id'] in obsolete:
            for key in ('tornillo','tuerca'):m.refs.pop(f[key],None)
    for name in list(m.refs):
        if name.startswith(('ref_tubo_','ref_paso_tubo_','ref_organizacion_tubo_')):del m.refs[name]
    for name in ('peine_tubos','tapa_peine_tubos'):del m.world[name];del m.groups[name]
    deck=m.union(*[v for n,v in m.world.items() if n.startswith('suelo_camara_')])
    beam=m.world['puente_suelo_central_1']
    # Close obsolete X=51.5 passages only in their original solid slabs.
    for port in m.CAT['pasos_servicios']:
        if port['tipo']!='tubo':continue
        x,y=port['centro_xy_mm']
        deck=m.union(deck,m.cylinder(5.3,4,(x,y,86)))
        if port['puente']:beam=m.union(beam,m.cylinder(5.3,10,(x,y,76)))
    ports=[];guides=[]
    for i,y in enumerate((50,120,190),1):
        name=f'mastil_boquillas_{i}'
        foot=trimesh.boolean.intersection([m.world[name],m.box((28,20,6),(27,y-10,90))],engine='manifold')
        old_y=(114,120,126) if i==2 else (y,)
        for oy in old_y:foot=m.union(foot,m.cylinder(5.3,6,(51.5,oy,90)))
        post=m.union(foot,m.box((5,24,92),(28,y-19,96)))
        outlets=[(114,25),(120,55),(126,80)] if i==2 else [(y,45)]
        for yp,h in outlets:
            suffix=f'{i}_{h}';z=90+h;anchor_y=y-16
            hole=m.cylinder(5,23,(36,yp,75))
            foot=m.cut(foot,hole);post=m.cut(post,hole);deck=m.cut(deck,hole)
            if i==2:beam=m.cut(beam,hole)
            key=f'ref_paso_tubo_{suffix}'
            ports.append(dict(id=key,tipo='tubo',centro_xy_mm=[36,yp],z_mm=[76 if i==2 else 86,96],paso_mm=5,reserva_mm=4,interior_mm=2,mastil=name,guia='guia_tubo_'+suffix,puente='puente_suelo_central_1' if i==2 else None,conexion_superior_modelada=True))
            # Body and top cap hold the straight final portion of the elbow.
            body=m.union(m.box((8,8,5),(44,yp-4,z-5)),
                m.box((8,5,9),(44,yp+1,z-9)),
                m.box((14,9.5,8),(34,anchor_y-6,z-8)),
                m.box((4,abs(yp-anchor_y)+7,8),(44,anchor_y-6,z-8)))
            cap=m.union(m.box((8,8,5),(44,yp-4,z)),m.box((8,2,5),(44,yp+4,z)))
            post=m.union(post,m.box((7,6,12),(27,anchor_y-3,z-9)))
            post,body=joint(post,body,f'guia_{suffix}','guias_a_mastiles',
                (42,anchor_y,z-4),(-1,0,0),16,10.5,1,y-19,
                ['guía retirada del mástil, sin tubo y en banco'])
            body=m.cut(body,m.cylinder(6.8,6.2,(42,anchor_y,z-4),(1,0,0)))
            body,cap=joint(body,cap,f'tapa_guia_{suffix}','tapas_a_guias',
                (48,yp+5,z+5),(0,0,-1),12,9.1,1,yp+6,
                ['guía retirada del mástil y en banco, tapa y tubo retirados'])
            body=m.union(body,m.box((4,3,5),(46,yp-6,z-5)))
            body=m.cut(body,m.box((2.4,2.4,2.2),(46.8,yp-5.7,z-2.1)))
            cap=m.union(cap,m.box((2,2,2),(47,yp-5.5,z-2)))
            opening=m.cylinder(4.6,10,(43,yp,z),(1,0,0));body=m.cut(body,opening);cap=m.cut(cap,opening)
            m.world['guia_tubo_'+suffix]=body;m.world['tapa_guia_'+suffix]=cap
            guides.append(dict(guia='guia_tubo_'+suffix,tapa='tapa_guia_'+suffix,tubo='ref_recorrido_T'+str(len(guides)+1),centro_yz_mm=[yp,z],diametro_guia_mm=4.6,diametro_tubo_mm=4,llave_posicion_tapa=True,retencion_axial_validada=False))
        m.world[name]=post
    # Manifold sockets sit below the floor bridge, with separate outlet axes.
    body=m.union(m.box((48,36,10),(52,95,61)),
        m.box((34,12,10),(30,94,61)),m.box((12,12,25),(30,94,61)),
        m.box((12,12,15),(98,108,61)))
    cap=m.cut(m.box((48,36,3),(52,95,71)),m.box((2.4,12.4,3.2),(97.8,107.8,70.9)))
    channel=m.box((10,22,11),(74,104,64))
    voids=[channel]
    for yp in (114,120,126):
        voids.extend([m.cylinder(4.6,7,(51,yp,66),(1,0,0)),m.cylinder(2.4,24,(58,yp,66),(1,0,0))])
    voids += [m.cylinder(4.6,9,(66,92,66),(0,1,0)),
        bore_path([[66,101,66],[66,108,66],[80,108,66]],2.4),
        m.cylinder(4.6,7,(94,100,66),(1,0,0)),
        bore_path([[94,100,66],[80,100,66],[80,108,66]],2.4),
        m.cylinder(6.8,7,(80,94,66),(0,1,0)),m.cylinder(4.4,13,(80,101,66),(0,1,0))]
    body=m.cut(body,*voids)
    for k,(x,y,receiver) in enumerate(((36,100,deck),(104,114,beam)),1):
        body,receiver=joint(body,receiver,f'distribuidor_{k}','distribuidor_a_suelo',
            (x,y,90),(0,0,-1),25,21.1,0,x-6 if k==1 else x+6,
            ['suelo fuera de la base y en banco, tubos desconectados'])
        if k==1:deck=receiver
        else:beam=receiver
    for k,(x,y,edge) in enumerate(((56,100,94),(94,126,131)),1):
        body,cap=joint(body,cap,f'tapa_distribuidor_{k}','tapa_a_distribuidor',
            (x,y,74),(0,0,-1),10,6.1,1,edge,
            ['distribuidor retirado del suelo, tapa y tubos fuera, en banco'])
    ring=m.cut(m.box((14,26,1),(72,102,70.2)),m.box((10,22,1.2),(74,104,70.1)))
    body=m.cut(body,ring);cap=m.cut(cap,ring)
    ring.visual.vertex_colors=[80,88,92,255];m.refs['ref_junta_distribuidor']=ring
    m.world['distribuidor_humo']=body;m.groups['distribuidor_humo']='humedo'
    m.world['tapa_distribuidor']=cap;m.groups['tapa_distribuidor']='humedo'
    m.world['puente_suelo_central_1']=beam;m.split_xy('suelo_camara',deck)
    # Lateral outlet avoids the insufficient height above the hood roof.
    hood=m.world['campana_deposito']
    hood=m.union(hood,m.cylinder(6.5,3,(85,173,79)),m.box((4,14,10),(110,166,72)),
        m.cylinder(10,10,(36,190,72)))
    hood=m.cut(hood,m.cylinder(6.8,14,(102,173,77),(1,0,0)),m.cylinder(5,12,(36,190,71)))
    m.world['campana_deposito']=hood
    for route in C['rutas']:
        p,t,_=fillet_path(route['puntos_mm'],route['radio_objetivo_mm'])
        mesh=envelope(p,t,route['diametro_mm']);mesh.visual.vertex_colors=[39,146,114,255]
        m.refs['ref_recorrido_'+route['id']]=mesh
    m.export()
    cat=json.loads((m.OUT/'catalogo.json').read_text());old_parts={p['archivo']:p for p in m.CAT['piezas']};unchanged=[]
    modified=('suelo_camara_','puente_suelo_central_1','mastil_boquillas_','guia_tubo_','tapa_guia_','campana_deposito')
    old_instances={i['id']:i for i in m.CAT['instancias']}
    for part in cat['piezas']:
        if part['archivo'] in old_parts and not part['archivo'].startswith(modified):
            shutil.copyfile(m.SOURCE/'3d'/part['archivo'],m.OUT/'3d'/part['archivo']);part.update(old_parts[part['archivo']]);unchanged.append(part['archivo'])
    for instance in cat['instancias']:
        if instance['pieza']+'.stl' in unchanged:instance.update(old_instances[instance['id']])
    for key in ('cubierta_transparente','muestra_zocalo_fuera_montaje','juntas_extremos','retenedores_led',
                'modulos_inferiores','muestra_anclaje_modulo_fuera_montaje','muestra_retenedor_led_fuera_montaje'):
        cat[key]=m.CAT[key]
    for key in ('inserciones_tuercas_extremos','inserciones_tuercas_servicios','inserciones_tuercas_modulos','inserciones_tuercas_retencion','inserciones_tuercas_organizacion'):
        cat[key]=[e for e in m.CAT.get(key,[]) if e['fijacion'] not in obsolete]
    cat['inserciones_tuercas_distribucion']=insertions
    cat['peines_organizacion']=[v for v in m.CAT['peines_organizacion'] if v['tipo']=='cables']
    cat['pasos_servicios']=[v for v in m.CAT['pasos_servicios'] if v['tipo']=='cable']+ports
    cat['guias_partidas']=guides;cat['rutas']=C['rutas'];cat['distribucion']=C['distribucion'];cat['piezas_m8_identicas']=unchanged
    for key in ('muestra_zocalo_fuera_montaje','muestra_anclaje_modulo_fuera_montaje','muestra_retenedor_led_fuera_montaje'):
        shutil.copyfile(m.SOURCE/'3d'/cat[key]['archivo'],m.OUT/'3d'/cat[key]['archivo'])
    for key,name,mesh,file in (
        ('muestra_pie_mastil_fuera_montaje','mastil_boquillas_1',trimesh.boolean.intersection([m.world['mastil_boquillas_1'],m.box((28,20,6),(27,40,90))],engine='manifold'),'cupon_pie_mastil.stl'),
        ('muestra_guia_partida_fuera_montaje','guia_tubo_1_45',m.world['guia_tubo_1_45'].copy(),'cupon_guia_partida.stl'),
        ('muestra_distribuidor_fuera_montaje','distribuidor_humo',body.copy(),'cupon_distribuidor.stl')):
        origin=mesh.bounds[0].copy();mesh.apply_translation(-origin);path=m.OUT/'3d'/file;mesh.export(path)
        cat[key]=dict(archivo=file,fuente=name,origen_en_montaje_mm=origin.tolist(),envolvente_mm=mesh.extents.tolist(),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),estado='Muestra real de M9; sin ensayo físico')
    cat['mantenimiento_con_enlaces_verificado']=False
    (m.OUT/'catalogo.json').write_text(json.dumps(cat,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':main()
