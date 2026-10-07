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
    c=json.loads((ROOT/'data/c3-integracion.json').read_text());out=ROOT/c['salida'];cat=json.loads((out/'catalogo.json').read_text())
    for e in c['fuentes']:assert hashlib.sha256((ROOT/e['ruta']).read_bytes()).hexdigest()==e['sha256']
    world={}
    for part in cat['piezas']:
        path=out/'3d'/part['archivo'];assert hashlib.sha256(path.read_bytes()).hexdigest()==part['sha256']
        v=trimesh.load_mesh(path);assert v.is_volume and len(v.split())==1 and max(v.extents)<=180.0001,part['archivo']
        i=next(i for i in cat['instancias'] if i['pieza']==path.stem);v.apply_transform(i['stl_a_mundo_mm']);world[i['id']]=v
        assert np.allclose(v.extents, part['envolvente_impresion_mm'], atol=1e-4)
        assert np.all(v.bounds[0]>=-1e-4) and np.all(v.bounds[1]<=np.asarray(c['exterior_mm'])+1e-4),part['archivo']
    assert len({f['id'] for f in cat['fijaciones']})==143
    assert Counter(f"M3x{f['longitud_mm']}_{f['cabeza']}" for f in cat['fijaciones'])==Counter(c['montaje']['tornillos'])
    assert len(world)==94 and len(cat['fijaciones'])==143
    source=ROOT/c['montaje']['fuente_geometria']
    for n in cat['piezas_m9_identicas']:assert (source/'3d'/n).read_bytes()==(out/'3d'/n).read_bytes()
    s=trimesh.load(out/'3d/vitrina-ensamblada.glb',force='scene');assert np.allclose(s.bounds,[[0,0,0],[.4,.24,.21]],atol=1e-6)
    refs={}
    for n in s.graph.nodes_geometry:
        if n.startswith('ref_'):
            t,g=s.graph[n];v=s.geometry[g].copy();v.apply_transform(t);v.apply_scale(1000);refs[n]=v
    for n,v in world.items():
        t,g=s.graph[n];exported=s.geometry[g].copy();exported.apply_transform(t);exported.apply_scale(1000)
        assert np.allclose(v.bounds,exported.bounds,atol=.0002),n
        assert abs(v.volume-exported.volume)<.03,n
    physical={n:v for n,v in refs.items() if not n.startswith(('ref_recorrido_','ref_organizacion_','ref_paso_'))}
    printed=[];components=[];pairs=[]
    for n,v in world.items():printed.extend(dict(primera=n,**hit) for hit in intersections(v,{k:u for k,u in world.items() if k>n}))
    for n,v in physical.items():components.extend(dict(referencia=n,**hit) for hit in intersections(v,world))
    thread_pairs={frozenset((f['tornillo'],f['tuerca'])) for f in cat['fijaciones']}
    thread_pairs|={frozenset((f'ref_control_TORNILLO_{i}',f'ref_control_TUERCA_{i}')) for i in range(1,7)}
    for n,v in physical.items():
        pairs.extend(dict(primera=n,**hit) for hit in intersections(v,{k:u for k,u in physical.items() if k>n and frozenset((n,k)) not in thread_pairs}))
    n2=json.loads((ROOT/c['fuente_conexiones']/'catalogo.json').read_text())
    routes=[];route_meshes={};galgas={}
    for route in c['rutas']:
        scenarios=[]
        for radius in route['radios_estudio_mm']:
            row=dict(radio_mm=radius,radio_cabe=False)
            try:p,t,info=fillet_path(route['puntos_mm'],radius)
            except ValueError as error:row['motivo']=str(error);scenarios.append(row);continue
            v=envelope(p,t,route['diametro_mm']);expanded=envelope(p,t,route['diametro_mm']+.4)
            h=intersections(v,{**world,**physical});gh=intersections(expanded,{**world,**physical})
            if route['tipo']=='tubo':
                rectos=[float(np.linalg.norm(np.asarray(info['arcos'][0]['inicio_mm'])-p[0])),float(np.linalg.norm(p[-1]-info['arcos'][-1]['fin_mm']))]
                row.update(rectos_terminales_mm=rectos,tramos_rectos_8mm=all(x>=7.9999 for x in rectos))
            row.update(info,radio_cabe=True,interferencias=h,interferencias_galga_radial_02mm=gh,
                nominal_libre=not h,galga_libre=not gh,longitud_corte_mm=None)
            if radius==route['radio_objetivo_mm']:
                if route['tipo']=='tubo':
                    if route['id']=='COMUN':
                        e=n2['interfaces']['COMUN'];assert np.allclose(p[-1],e['entrada_tubo_mm'])
                        assert np.allclose(t[-1],e['direccion_hacia_cuerpo'])
                    else:
                        e=n2['interfaces'][route['id']];assert np.allclose(p[0],e['entrada_tubo_mm'])
                        assert np.allclose(t[0],-np.asarray(e['direccion_hacia_cuerpo']))
                        tip=next(e for e in cat['boquillas_desmontables'] if e['ramal']==route['id'])
                        assert np.allclose(p[-1],tip['centro_entrada_mm']) and np.allclose(t[-1],[0,0,1])
                    assert np.linalg.norm(np.asarray(info['arcos'][0]['inicio_mm'])-p[0])>=7.9999,route['id']
                    assert np.linalg.norm(p[-1]-info['arcos'][-1]['fin_mm'])>=7.9999,route['id']
                route_meshes[route['id']]=v;galgas[route['id']]=expanded
                exported=refs['ref_recorrido_'+route['id']]
                assert np.allclose(v.bounds,exported.bounds,atol=.0001) and abs(v.volume-exported.volume)<.03
            scenarios.append(row)
        routes.append(dict(id=route['id'],nombre=route['nombre'],tipo=route['tipo'],radio_objetivo_mm=route['radio_objetivo_mm'],escenarios=scenarios))
    mutual=[];expanded_mutual=[]
    for n,v in route_meshes.items():mutual.extend(dict(primera=n,**hit) for hit in intersections(v,{k:u for k,u in route_meshes.items() if k>n}))
    for n,v in galgas.items():expanded_mutual.extend(dict(primera=n,**hit) for hit in intersections(v,{k:u for k,u in galgas.items() if k>n}))
    hoses=[]
    for label,e in n2['interfaces'].items():
        carrier='n2_cartucho_'+label
        probe=cylinder(6.4,8,e['entrada_tubo_mm'],e['direccion_hacia_cuerpo'])
        targets={**world,**physical,**{k:v for k,v in galgas.items() if k!=label}};targets.pop(carrier)
        hoses.append(dict(puerto=label,espiga=carrier,longitud_insercion_mm=8,diametro_galga_mm=6.4,
            interferencias=intersections(probe,targets),contacto_elastico_espiga_excluido=True,sellado_validado=False))
    for e in cat['boquillas_desmontables']:
        probe=cylinder(6.4,8,e['centro_entrada_mm'])
        targets={**world,**physical,**{k:v for k,v in galgas.items() if k!=e['ramal']}};targets.pop(e['id'])
        hoses.append(dict(puerto=e['id'],espiga=e['id'],longitud_insercion_mm=8,diametro_galga_mm=6.4,
            interferencias=intersections(probe,targets),contacto_elastico_espiga_excluido=True,sellado_validado=False))
    # Probe the complete rigid nozzle path, including its widened tail.
    nozzles=[];capture=[];maintenance=[]
    for e in cat['boquillas_desmontables']:
        y,z=e['punta_mm'][1:];p,t,info=fillet_path([[38,y,z-22],[38,y,z],[53,y,z]],8)
        probe=trimesh.boolean.union([envelope(p,t,1.6),cylinder(1.6,13.02,(38,y,z-35))],engine='manifold')
        narrow=intersections(probe,world)
        tail=intersections(cylinder(2.8,12.98,(38,y,z-35)),world)
        nozzles.append(dict(boquilla=e['id'],diametro_sonda_curva_mm=1.6,diametro_sonda_cola_mm=2.8,interferencias=narrow+tail))
        g=next(g for g in cat['guias_partidas'] if g['boquilla']==e['id'])
        for dx in (-.5,.5):
            v=world[e['id']].copy();v.apply_translation((dx,0,0))
            hits=intersections(v,{g['guia']:world[g['guia']],g['tapa']:world[g['tapa']]})
            assert hits,(e['id'],dx)
            capture.append(dict(boquilla=e['id'],direccion_x_mm=dx,captura_axial_geometrica=True))
        hits=[]
        for dz in np.linspace(0,15,61):
            v=world[g['tapa']].copy();v.apply_translation((0,0,dz))
            hits+=intersections(v,{g['guia']:world[g['guia']],e['id']:world[e['id']]})
        maintenance.append(dict(pieza=g['tapa'],traslacion_mm=[0,0,15],interferencias=hits,
            estado='Guía y boquilla en banco, tornillo de tapa retirado',metodo='61 posiciones; paso 0,25 mm, sin certificación de barrido continuo'))
    # Frame release in a declared bench state, rather than a claim that it
    # can leave the assembled showcase while the six hoses are attached.
    hits=[];targets={n:v for n,v in world.items() if n.startswith(('n2_','cuna_'))}
    for dz in np.linspace(0,15,61):
        v=world['marco_distribuidor'].copy();v.apply_translation((0,0,dz));hits+=intersections(v,targets)
    maintenance.append(dict(pieza='marco_distribuidor',traslacion_mm=[0,0,15],interferencias=hits,
        estado='Conjunto en banco, dos tornillos del marco retirados; suelo fuera',metodo='61 posiciones; paso 0,25 mm'))
    insertion=[];access=[];support=[]
    for e in cat['inserciones_tuercas_integracion']+cat['inserciones_tuercas_n2']:
        f=next(f for f in cat['fijaciones'] if f['id']==e['fijacion'])
        if f['id'].startswith('tapa_guia_'):receiver='guia_tubo_'+f['id'].removeprefix('tapa_guia_')
        elif f['id'].startswith('guia_'):receiver='mastil_boquillas_'+f['id'].split('_')[1]
        elif f['id'].startswith('m10_'):receiver='cuna_distribuidor'
        else:receiver='n2_distribuidor'
        h=intersections(swept(refs[f['tuerca']],np.asarray(e['desplazamiento_mm'])),{receiver:world[receiver]})
        insertion.append(dict(fijacion=f['id'],interferencias=h,estado='Receptor suelto en banco; contrapartes, boquillas, tornillos y tubos retirados'))
        p=np.asarray(f['origen_mm']);d=np.asarray(f['direccion']);nut=np.asarray(f['tuerca_inicio_mm'])
        head=trimesh.boolean.difference([cylinder(6,.3,p+1.9*d,d),cylinder(3.7,.5,p+1.8*d,d)],engine='manifold')
        seat=trimesh.boolean.difference([cylinder(5.4,.3,nut-.3*d,d),cylinder(3.7,.5,nut-.4*d,d)],engine='manifold')
        support.append(dict(fijacion=f['id'],asiento_cabeza=intersections(head,world),asiento_tuerca=intersections(seat,world)))
        tool=cylinder(6,25,p-.2*d,-d)
        # Access from the actual head in a bounded maintenance state.
        if f['id'].startswith('n2_'):obstacles={n:v for n,v in world.items() if n.startswith('n2_')};state='Módulo en banco, marco y tubos retirados'
        elif f['id'].startswith('m10_marco_'):obstacles=targets|{'marco_distribuidor':world['marco_distribuidor']};state='Conjunto en banco, suelo y tubos retirados'
        elif f['id'].startswith('m10_cuna_'):obstacles={n:v for n,v in world.items() if n.startswith(('suelo_camara_','cuna_','n2_','marco_'))};state='Suelo y módulo separados de la base, cámara y tubos retirados'
        elif f['id'].startswith('tapa_guia_'):obstacles={n:world[n] for n in ('guia_tubo_'+f['id'].removeprefix('tapa_guia_'),'tapa_guia_'+f['id'].removeprefix('tapa_guia_'))};state='Guía en banco'
        else:obstacles=world;state='Cubierta transparente y miniatura fuera, tubos retirados'
        access.append(dict(fijacion=f['id'],diametro_herramienta_mm=6,interferencias=intersections(tool,obstacles),estado=state))
    # Empty cavity / ports remain separate from every new fixing shaft.
    wet=[box([50,104,60],[104,126,69])]
    for x in (52,64,76,88,100):wet += [cylinder(6.8,6,(x,90,64),(0,1,0)),cylinder(4.4,10,(x,96,64),(0,1,0))]
    wet += [cylinder(6.8,6,(95.5,132,64),(0,-1,0)),cylinder(4.4,8,(95.5,126,64),(0,-1,0))]
    wet=trimesh.boolean.union(wet,engine='manifold');wet_hits=[]
    for f in cat['fijaciones']:
        if f['id'].startswith('m10_'):
            wet_hits+=intersections(cylinder(3.6,f['longitud_mm'],f['origen_mm'],f['direccion']),{'camara_y_puertos':wet})
    air=[]
    for label,size,origin in [('toma_ambiente',(23,4,4),(-1,30,40)),('subida',(4,4,64),(8,30,30)),
         ('enderezador',(23,3,3),(4,20,94)),('salida_camara',(20,4,4),(374,100,95)),
         ('descenso',(8,4,29),(381,100,62)),('cuello_ventilador',(4,4,15),(318,118,54)),('descarga',(26,4,4),(378,100,14))]:
        probe=box(origin,np.asarray(origin)+size)
        air.append(dict(paso=label,interferencias=intersections(probe,{**world,**route_meshes})))
    report=dict(revision=c['revision'],pruebas_superadas=False,piezas=len(world),fijaciones=len(cat['fijaciones']),
                stl_m9_identicos=len(cat['piezas_m9_identicas']),colisiones_impresas=printed,colisiones_componentes=components,
                colisiones_entre_referencias=pairs,rutas=routes,interferencias_entre_rutas=mutual,interferencias_entre_galgas=expanded_mutual,
                sondas_boquillas=nozzles,inserciones_tubos=hoses,captura_boquillas=capture,mantenimiento_local=maintenance,inserciones_tuercas=insertion,
                accesos_herramienta=access,asientos_fijaciones=support,herrajes_nuevos_en_camara_humeda=wet_hits,pasos_aire=air,
                conexiones_flexibles_ensayadas=False,sellado_validado=False,ventilacion_deposito_modelada=False,
                recto_terminal_minimo_tubos_mm=8,retirada_inicial_con_enlaces_validada=False,ensayos_fisicos=0,fabricacion_liberada=False)
    file=out/'verificacion-montaje.json';file.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    primaries=[next(v for v in r['escenarios'] if v['radio_mm']==r['radio_objetivo_mm']) for r in routes]
    failures=dict(printed=printed,components=components,pairs=pairs,mutual=mutual,galgas=expanded_mutual,
        rutas=[dict(id=r['id'],interferencias=v.get('interferencias'),galga=v.get('interferencias_galga_radial_02mm'))
               for r,v in zip(routes,primaries) if not v.get('galga_libre')],
        otras=[e for e in nozzles+hoses+maintenance+insertion+access+air if e['interferencias']],
        asientos=[e for e in support if not e['asiento_cabeza'] or not e['asiento_tuerca']])
    print(json.dumps(failures,ensure_ascii=False))
    assert not (printed or components or pairs or mutual or expanded_mutual or wet_hits)
    assert all(v.get('galga_libre') for v in primaries)
    assert all(not e['interferencias'] for e in nozzles+hoses+maintenance+insertion+access+air)
    assert all(e['asiento_cabeza'] and e['asiento_tuerca'] for e in support)
    report.update(pruebas_superadas=True,rutas_nominales_libres=len(primaries),galgas_radiales_libres=len(primaries))
    file.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(revision=c['revision'],piezas=len(world),pares_m3=len(cat['fijaciones']),rutas=len(routes),sondas_boquillas=5,ensayos_fisicos=0)))


if __name__=='__main__':main()
