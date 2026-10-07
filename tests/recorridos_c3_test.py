"""Independent numerical oracles, collision detection and delivered GLB parity."""
import copy
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np
import trimesh

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'cad'))
from recorridos_c3 import fillet_path,envelope,intersections
from preparar_recorridos_c3 import load


def main():
    # Straight length/volume and exact analytic quarter circle, independently
    # known. Verifies radius and path length rather than matching implementation.
    p,t,info=fillet_path([[0,0,0],[0,0,100]],8)
    mesh=envelope(p,t,4)
    assert abs(info['longitud_mm']-100)<1e-8
    assert abs(mesh.volume-math.pi*4*100)/(math.pi*4*100)<.013
    p,t,info=fillet_path([[0,0,0],[40,0,0],[40,40,0]],10)
    assert abs(info['longitud_mm']-(60+5*math.pi))<1e-8
    distances=np.linalg.norm(p-np.array([30,10,0]),axis=1)
    curved=(p[:,0]>=30-1e-6)&(p[:,1]<=10+1e-6)
    assert np.allclose(distances[curved],10,atol=1e-6)
    assert np.allclose(t[0],[1,0,0]) and np.allclose(t[-1],[0,1,0])
    mesh=envelope(p,t,4)
    reloaded=trimesh.load_mesh(file_obj=__import__('io').BytesIO(mesh.export(file_type='stl')),file_type='stl')
    assert reloaded.is_volume and abs(mesh.volume-reloaded.volume)<.01
    # The fillet must leave the sharp corner empty but hit the actual bend.
    corner=trimesh.creation.box(extents=[1,1,1]);corner.apply_translation([40,0,0])
    bend=trimesh.creation.box(extents=[1,1,1]);bend.apply_translation([30+10/math.sqrt(2),10-10/math.sqrt(2),0])
    assert not intersections(mesh,{'corner':corner})
    assert intersections(mesh,{'bend':bend})[0]['pieza']=='bend'
    for points in ([[0,0,0],[5,0,0],[5,5,0]],[[0,0,0],[10,0,0],[0,0,0]]):
        try:fillet_path(points,8)
        except ValueError:pass
        else:raise AssertionError('Infeasible radius silently accepted')
    config=json.loads((ROOT/'data/c3-recorridos.json').read_text());out=ROOT/config['salida']
    cat,world,refs=load(config);assert len(world)==79 and len(config['canales'])==13
    wrong=copy.deepcopy(config);wrong['fuentes'][0]['sha256']='0'*64
    try:load(wrong)
    except ValueError:pass
    else:raise AssertionError('Changed source accepted')
    report=json.loads((out/'verificacion-recorridos.json').read_text())
    assert len(report['rutas'])==9 and report['total_escenarios']==27
    assert report['candidatos_nominales_libres']==4
    assert not any('LED' in p['primera'] or 'LED' in p['segunda']
                   for p in report['interferencias_entre_rutas'])
    scene=trimesh.load(out/'3d/recorridos-m8.glb',force='scene')
    assert np.allclose(scene.bounds,[[0,0,0],[.4,.24,.21]],atol=1e-6)
    meshes={}
    for node in scene.graph.nodes_geometry:
        if node.startswith('ref_recorrido_'):
            transform,g=scene.graph[node];m=scene.geometry[g].copy();m.apply_transform(transform);m.apply_scale(1000);meshes[node]=m
    assert len(meshes)==9
    for r in config['rutas']:
        p,t,v=fillet_path(r['puntos_mm'],r['radio_objetivo_mm']);m=envelope(p,t,r['diametro_mm'])
        exported=meshes['ref_recorrido_'+r['id']]
        assert np.allclose(m.bounds,exported.bounds,atol=.0001)
        assert abs(m.volume-exported.volume)<.02
        saved=next(e for row in report['rutas'] if row['id']==r['id'] for e in row['escenarios'] if e['radio_mm']==r['radio_objetivo_mm'])
        assert abs(saved['longitud_mm']-v['longitud_mm'])<1e-8
        assert saved['longitud_corte_mm'] is None
        if r['tipo']=='cable':assert saved['nominal_libre'] and saved['galga_libre']
        # Verify at least the principal declared obstacle for each rejected
        # candidate using reloaded delivery geometry, never trusting JSON alone.
        if saved['interferencias']:
            obstacle=saved['interferencias'][0]['pieza']
            assert intersections(exported,{obstacle:{**world,**refs}[obstacle]})
        else:
            assert not intersections(exported,{**world,**refs})
    analytic=report['comprobaciones_analiticas']
    assert analytic['salida_comun_campana']['diametro_minimo_por_area_mm']>6.3
    assert not report['fabricacion_liberada'] and not report['desconexion_verificada']
    # Parent manifests still match every original source; no historic package
    # regeneration or measured-data overwrite is allowed in this study.
    for e in config['fuentes']:assert hashlib.sha256((ROOT/e['ruta']).read_bytes()).hexdigest()==e['sha256']
    result=dict(revision='C3-R1',oraculos_numericos=True,radios_imposibles_rechazados=True,
        deteccion_curva_y_obstaculo=True,fuentes_verificadas=True,stl_m8=79,
        rutas_glb_verificadas=9,escenarios=27,ensayos_fisicos=0)
    (out/'verificacion-pruebas.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':main()
