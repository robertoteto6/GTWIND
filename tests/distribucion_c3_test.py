"""M9 reloaded meshes, nominal sockets, curved routes, anchors and fluid probes."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import warnings

import manifold3d
import numpy as np
import trimesh

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'cad'))
from recorridos_c3 import fillet_path,envelope,intersections
warnings.filterwarnings('ignore',category=RuntimeWarning,module='trimesh.triangles')


def cylinder(d,h,p,axis=(0,0,1)):
    v=trimesh.creation.cylinder(radius=d/2,height=h,sections=40)
    v.apply_transform(trimesh.geometry.align_vectors((0,0,1),axis));v.apply_translation(np.asarray(p)+np.asarray(axis)*h/2)
    return v


def swept(mesh,delta):
    h=manifold3d.Manifold.hull_points(np.vstack((mesh.vertices,mesh.vertices+delta))).to_mesh()
    return trimesh.Trimesh(vertices=h.vert_properties[:,:3],faces=h.tri_verts)


def box(lo,hi):
    v=trimesh.creation.box(extents=np.asarray(hi)-lo);v.apply_translation((np.asarray(hi)+lo)/2);return v


def main():
    c=json.loads((ROOT/'data/c3-distribucion.json').read_text());out=ROOT/c['salida'];cat=json.loads((out/'catalogo.json').read_text())
    for e in c['fuentes']:assert hashlib.sha256((ROOT/e['ruta']).read_bytes()).hexdigest()==e['sha256']
    world={}
    for part in cat['piezas']:
        path=out/'3d'/part['archivo'];assert hashlib.sha256(path.read_bytes()).hexdigest()==part['sha256']
        v=trimesh.load_mesh(path);assert v.is_volume and len(v.split())==1 and max(v.extents)<=180.0001,part['archivo']
        i=next(i for i in cat['instancias'] if i['pieza']==path.stem);v.apply_transform(i['stl_a_mundo_mm']);world[i['id']]=v
        assert np.allclose(v.extents, part['envolvente_impresion_mm'], atol=1e-4)
        assert np.all(v.bounds[0]>=-1e-4) and np.all(v.bounds[1]<=np.asarray(c['exterior_mm'])+1e-4),part['archivo']
    assert len(world)==79 and len(cat['fijaciones'])==138
    assert Counter(f"M3x{f['longitud_mm']}_{f['cabeza']}" for f in cat['fijaciones'])==Counter(c['montaje']['tornillos_nuevos'])
    source=ROOT/c['montaje']['fuente_geometria']
    for n in cat['piezas_m8_identicas']:assert (source/'3d'/n).read_bytes()==(out/'3d'/n).read_bytes()
    s=trimesh.load(out/'3d/vitrina-ensamblada.glb',force='scene');assert np.allclose(s.bounds,[[0,0,0],[.4,.24,.21]],atol=1e-6)
    refs={}
    for n in s.graph.nodes_geometry:
        if n.startswith('ref_'):
            t,g=s.graph[n];v=s.geometry[g].copy();v.apply_transform(t);v.apply_scale(1000);refs[n]=v
    physical={n:v for n,v in refs.items() if not n.startswith(('ref_recorrido_','ref_organizacion_','ref_paso_'))}
    printed=[];components=[];pairs=[]
    for n,v in world.items():printed.extend(dict(primera=n,**hit) for hit in intersections(v,{k:u for k,u in world.items() if k>n}))
    for n,v in physical.items():components.extend(dict(referencia=n,**hit) for hit in intersections(v,world))
    thread_pairs={frozenset((f['tornillo'],f['tuerca'])) for f in cat['fijaciones']}
    thread_pairs|={frozenset((f'ref_control_TORNILLO_{i}',f'ref_control_TUERCA_{i}')) for i in range(1,7)}
    for n,v in physical.items():
        pairs.extend(dict(primera=n,**hit) for hit in intersections(v,{k:u for k,u in physical.items() if k>n and frozenset((n,k)) not in thread_pairs}))
    routes=[];route_meshes={};galgas={}
    for route in c['rutas']:
        scenarios=[]
        for radius in route['radios_estudio_mm']:
            row=dict(radio_mm=radius,radio_cabe=False)
            try:p,t,info=fillet_path(route['puntos_mm'],radius)
            except ValueError as error:row['motivo']=str(error);scenarios.append(row);continue
            v=envelope(p,t,route['diametro_mm']);expanded=envelope(p,t,route['diametro_mm']+.4)
            h=intersections(v,{**world,**physical});gh=intersections(expanded,{**world,**physical})
            row.update(info,radio_cabe=True,interferencias=h,interferencias_galga_radial_02mm=gh,
                nominal_libre=not h,galga_libre=not gh,longitud_corte_mm=None)
            if radius==route['radio_objetivo_mm']:
                route_meshes[route['id']]=v;galgas[route['id']]=expanded
                exported=refs['ref_recorrido_'+route['id']]
                assert np.allclose(v.bounds,exported.bounds,atol=.0001) and abs(v.volume-exported.volume)<.03
            scenarios.append(row)
        routes.append(dict(id=route['id'],nombre=route['nombre'],tipo=route['tipo'],radio_objetivo_mm=route['radio_objetivo_mm'],escenarios=scenarios))
    mutual=[];expanded_mutual=[]
    for n,v in route_meshes.items():mutual.extend(dict(primera=n,**hit) for hit in intersections(v,{k:u for k,u in route_meshes.items() if k>n}))
    for n,v in galgas.items():expanded_mutual.extend(dict(primera=n,**hit) for hit in intersections(v,{k:u for k,u in galgas.items() if k>n}))
    # Continuous insertion for all fourteen changed nut receivers, in the
    # declared local bench state (other clamped parts and tubes removed).
    insertion=[];support=[];access=[]
    for e in cat['inserciones_tuercas_distribucion']:
        f=next(f for f in cat['fijaciones'] if f['id']==e['fijacion'])
        if f['id'].startswith('tapa_guia_'):receiver='guia_tubo_'+f['id'].removeprefix('tapa_guia_')
        elif f['id'].startswith('guia_'):receiver='mastil_boquillas_'+f['id'].split('_')[1]
        else:receiver='distribuidor_humo'
        h=intersections(swept(refs[f['tuerca']],np.asarray(e['desplazamiento_mm'])),{receiver:world[receiver]})
        insertion.append(dict(fijacion=f['id'],interferencias=h,estado='Receptor suelto en banco, sin contraparte, tornillo ni tubos'))
        p=np.asarray(f['origen_mm']);d=np.asarray(f['direccion']);nut=np.asarray(f['tuerca_inicio_mm'])
        a=trimesh.boolean.difference([cylinder(6,.3,p+1.9*d,d),cylinder(3.7,.5,p+1.8*d,d)],engine='manifold')
        b=trimesh.boolean.difference([cylinder(5.4,.3,nut-.3*d,d),cylinder(3.7,.5,nut-.4*d,d)],engine='manifold')
        ha=intersections(a,world);hb=intersections(b,world)
        support.append(dict(fijacion=f['id'],asiento_cabeza=ha,asiento_tuerca=hb))
        # Actual tool access to each new guide anchor. Cover and miniature are
        # removed; unlike a clear screw shaft, this catches buried heads.
        if f['id'].startswith('guia_'):
            tool=cylinder(6,30,p-.2*d,-d)
            h=intersections(tool,world)
            access.append(dict(fijacion=f['id'],interferencias=h,diametro_herramienta_mm=6))
    # Witnesses connect all six ports to the shared chamber. This proves a
    # nominal open path, never balanced flow, cleanability or airtightness.
    probes=[]
    paths=[('T1',[[66,101,66],[66,108,66],[80,108,66],[80,115,66]],2),
        *[(f'T{i}',[[58,y,66],[80,y,66],[80,115,66]],2) for i,y in zip((2,3,4),(114,120,126))],
        ('T5',[[94,100,66],[80,100,66],[80,108,66],[80,115,66]],2),
        ('COMUN',[[80,101,66],[80,115,66]],4)]
    for label,points,diameter in paths:
        hs=[]
        for a,b in zip(points,points[1:]):
            delta=np.asarray(b)-a;hs.extend(intersections(cylinder(diameter,np.linalg.norm(delta),a,delta/np.linalg.norm(delta)),
                {n:world[n] for n in ('distribuidor_humo','tapa_distribuidor')}))
        probes.append(dict(puerto=label,diametro_sonda_mm=diameter,interferencias=hs))
    # Check the hood's new side outlet and the dry T5 crossing separately.
    # These nominal witnesses do not prove a fluid seal or mist transport.
    hood=world['campana_deposito']
    hood_probes=[]
    for label,diameter,length,origin,axis in (
        ('salida_lateral',4,14,[102,173,77],[1,0,0]),
        ('paso_seco_T5',4,12,[36,190,71],[0,0,1])):
        hits=intersections(cylinder(diameter,length,origin,axis),{'campana_deposito':hood})
        hood_probes.append(dict(paso=label,diametro_sonda_mm=diameter,interferencias=hits))
    # Retain the seven inherited local air-window checks after moving tubes.
    # The route envelopes are included as obstacles where they now cross air.
    air_specs=[('toma_ambiente',[23,4,4],[-1,30,40]),
        ('subida_entrada_suelo',[4,4,64],[8,30,30]),
        ('celda_enderezador',[23,3,3],[4,20,94]),
        ('rejilla_colector',[20,4,4],[374,100,95]),
        ('descenso_colector',[8,4,29],[381,100,62]),
        ('garganta_ventilador',[4,4,15],[318,118,54]),
        ('descarga_ambiente',[26,4,4],[378,100,14])]
    air=[]
    for label,size,origin in air_specs:
        probe=box(origin,np.asarray(origin)+size)
        air.append(dict(paso=label,interferencias=intersections(probe,{**world,**route_meshes})))
    operations=[];radial=[]
    # Guide caps are opened off the post, with all tubes disconnected. Split
    # the cap and its locating peg so a hull cannot fill the keyed pocket.
    for e in cat['guias_partidas']:
        yp,z=e['centro_yz_mm'];cap=world[e['tapa']];body=world[e['guia']]
        parts=[trimesh.boolean.intersection([cap,box([40,yp-10,z],[60,yp+10,z+6])],engine='manifold'),
               trimesh.boolean.intersection([cap,box([47,yp-5.5,z-2],[49,yp-3.5,z])],engine='manifold')]
        assert abs(sum(p.volume for p in parts)-cap.volume)<.03
        hs=[h for p in parts for h in intersections(swept(p,np.array([0,0,15])),{e['guia']:body})]
        operations.append(dict(pieza=e['tapa'],desplazamiento_mm=[0,0,15],interferencias=hs,
            estado='Guía fuera del mástil, tubo y tornillo de tapa retirados; en banco'))
        tube=cylinder(4,8,[44,yp,z],(1,0,0))
        for delta in ([0,.6,0],[0,-.6,0],[0,0,.6],[0,0,-.6]):
            shifted=tube.copy();shifted.apply_translation(delta)
            assert intersections(shifted,{e['guia']:body,e['tapa']:cap}),(e,delta)
        radial.append(dict(guia=e['guia'],desplazamientos_bloqueados=4,holgura_radial_mm=.3,retencion_axial_validada=False))
    # The floor is already separated and all lower modules are absent.
    # Two conservative body partitions avoid filling the elevated left foot's
    # empty wedge above the body, while bounding the whole downward withdrawal.
    body=world['distribuidor_humo'];lo,hi=body.bounds;parts=[]
    for x0,x1 in [(lo[0],42.1),(42.1,hi[0])]:
        lower=lo.copy()-.01;upper=hi.copy()+.01;lower[0]=x0;upper[0]=x1
        parts.append(trimesh.boolean.intersection([body,box(lower,upper)],engine='manifold'))
    assert abs(sum(p.volume for p in parts)-body.volume)<.03
    upper={n:v for n,v in world.items() if n.startswith(('suelo_camara_','puente_suelo_','zocalo_oculto_',
        'plenum_entrada_','pared_salida_','tapa_entrada_','tapa_salida_','rejilla_salida_',
        'canal_luz_','retenedor_led_','mastil_boquillas_','guia_tubo_','tapa_guia_','peine_cables_','tapa_peine_'))}
    hs=[h for p in parts+[world['tapa_distribuidor']] for h in intersections(swept(p,np.array([0,0,-20])),upper)]
    operations.append(dict(pieza='distribuidor_humo_y_tapa',desplazamiento_mm=[0,0,-20],interferencias=hs,
        estado='Suelo completo ya separado de base y en banco; seis tubos y dos anclajes desconectados/retirados'))
    cap=world['tapa_distribuidor'];parts=[]
    # Separate the roof from its recessed underside. A hull across both
    # heights would fill the gasket recess and invent an interference.
    cells=[(52,97.8,95,131,71.2,74.1),
           (97.8,100,95,107.8,71.2,74.1),(97.8,100,120.2,131,71.2,74.1),
           (52,72,95,131,71,71.2),(86,97.8,95,131,71,71.2),
           (97.8,100,95,107.8,71,71.2),(97.8,100,120.2,131,71,71.2),
           (72,86,95,102,71,71.2),(72,86,128,131,71,71.2),
           (74,84,104,126,71,71.2)]
    for x0,x1,y0,y1,z0,z1 in cells:
        p=trimesh.boolean.intersection([cap,box([x0,y0,z0],[x1,y1,z1])],engine='manifold')
        if len(p.faces) and p.volume>1e-5:parts.append(p)
    assert abs(sum(p.volume for p in parts)-cap.volume)<.03
    hs=[h for p in parts for h in intersections(swept(p,np.array([0,0,15])),
        {'distribuidor_humo':body,'junta':refs['ref_junta_distribuidor']})]
    operations.append(dict(pieza='tapa_distribuidor',desplazamiento_mm=[0,0,15],interferencias=hs,
        particiones=len(parts),estado='Distribuidor retirado del suelo y en banco; dos tornillos de tapa y tubos fuera, junta nominal colocada'))
    samples=[]
    for key,value in cat.items():
        if not key.startswith(('muestra_','cupon_')) or not isinstance(value,dict) or 'archivo' not in value:continue
        path=out/'3d'/value['archivo'];v=trimesh.load_mesh(path)
        assert v.is_volume and len(v.split())==1 and hashlib.sha256(path.read_bytes()).hexdigest()==value['sha256'],key
        if 'origen_en_montaje_mm' in value:
            v.apply_translation(value['origen_en_montaje_mm'])
            difference=trimesh.boolean.difference([v,world[value['fuente']]],engine='manifold')
            assert not len(difference.faces) or abs(difference.volume)<.03,key
            if value['fuente'] in {'distribuidor_humo','guia_tubo_1_45'}:
                assert abs(v.volume-world[value['fuente']].volume)<.03,key
        samples.append(value['archivo'])
    primaries=[next(v for v in r['escenarios'] if v['radio_mm']==r['radio_objetivo_mm']) for r in routes]
    report=dict(pruebas_superadas=False,revision=c['revision'],piezas=79,fijaciones=138,muestras=len(samples),stl_m8_identicos=len(cat['piezas_m8_identicas']),
        colisiones_impresas=printed,colisiones_componentes=components,colisiones_entre_referencias=pairs,
        rutas=routes,interferencias_entre_rutas=mutual,interferencias_entre_galgas=expanded_mutual,
        inserciones_tuercas=insertion,asientos_nuevos=support,accesos_guias=access,sondas_distribuidor=probes,
        sondas_campana=hood_probes,pasos_aire_locales=air,
        mantenimiento_local=operations,captura_radial_guias=radial,
        rutas_nominales_libres=sum(v.get('nominal_libre',False) for v in primaries),
        galgas_radiales_libres=sum(v.get('galga_libre',False) for v in primaries),
        escenarios=len(c['rutas'])*3,escenarios_construibles=sum(v['radio_cabe'] for r in routes for v in r['escenarios']),
        caudal_por_ramal_validado=False,sellado_validado=False,alivio_traccion_validado=False,
        retirada_suelo_con_enlaces_validada=False,fabricacion_liberada=False,ensayos_fisicos=0)
    (out/'verificacion-montaje.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    assert not printed and not components and not pairs,(printed,components,pairs)
    assert all(v.get('nominal_libre') and v.get('galga_libre') for v in primaries),[(r['id'],v) for r,v in zip(routes,primaries) if not v.get('galga_libre')]
    assert not mutual and not expanded_mutual,(mutual,expanded_mutual)
    assert all(not v['interferencias'] for v in insertion+access+probes+operations),(insertion,access,probes,operations)
    assert all(not v['interferencias'] for v in hood_probes+air),(hood_probes,air)
    assert all(v['asiento_cabeza'] and v['asiento_tuerca'] for v in support),support
    report['pruebas_superadas']=True
    (out/'verificacion-montaje.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    print(json.dumps(dict(revision=c['revision'],piezas=79,fijaciones=138,rutas_libres=len(routes),galgas_libres=len(routes),inserciones=14,sondas=6,ensayos_fisicos=0),ensure_ascii=False))


if __name__=='__main__':main()
