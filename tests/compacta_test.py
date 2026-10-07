"""C3 geometry: actual exported solids, reservations and route openings.

Excludes stiffness, fastener access, gasket sealing and actual airflow.
"""
import hashlib
import argparse
import json
from pathlib import Path

import numpy as np
import trimesh

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--config',type=Path,default=ROOT/'data/c3-vitrina-compacta.json')
args=parser.parse_args()
C=json.loads(args.config.read_text())
OUT=ROOT/C['salida']
CAT=json.loads((OUT/'catalogo.json').read_text())
world={}
for part in CAT['piezas']:
    path=OUT/'3d'/part['archivo']
    assert hashlib.sha256(path.read_bytes()).hexdigest()==part['sha256']
    m=trimesh.load_mesh(path)
    assert m.is_volume and len(m.split())==1, path.name
    assert max(m.extents)<=180.0001, path.name
    assert np.allclose(m.extents,part['envolvente_impresion_mm'],atol=1e-4)
    instance=next(v for v in CAT['instancias'] if v['pieza']==path.stem)
    m.apply_transform(instance['stl_a_mundo_mm'])
    assert np.all(m.bounds[0]>=-1e-4) and np.all(m.bounds[1]<=np.asarray(C['exterior_mm'])+1e-4),path.name
    world[instance['id']]=m
glb=trimesh.load(OUT/'3d/vitrina-ensamblada.glb',force='scene')
assert np.allclose(glb.bounds,[[0,0,0],[.4,.24,.21]],atol=1e-6)
refs={}
for node in glb.graph.nodes_geometry:
    if node.startswith('ref_'):
        transform,g=glb.graph[node]
        m=glb.geometry[g].copy()
        m.apply_transform(transform)
        m.apply_scale(1000)
        refs[node]=m


checked=0
thread_pairs={frozenset((f['tornillo'],f['tuerca'])) for f in CAT.get('fijaciones',[])}
def collisions(firsts,seconds,same=False):
    global checked
    result=[]
    for i,(name,m) in enumerate(firsts):
        for j,(other,n) in enumerate(seconds):
            if same and j<=i: continue
            if same and frozenset((name,other)) in thread_pairs:continue
            # Smooth hardware reservations intentionally overlap in the thread
            # engagement. They are the same M1 mating pairs, not structural CAD.
            if same and {name.rsplit('_',2)[-2],other.rsplit('_',2)[-2]}=={'TORNILLO','TUERCA'} and name.rsplit('_',1)[-1]==other.rsplit('_',1)[-1]: continue
            overlap=np.minimum(m.bounds[1],n.bounds[1])-np.maximum(m.bounds[0],n.bounds[0])
            if min(overlap)<=1e-3: continue
            checked+=1
            mesh=trimesh.boolean.intersection([m,n],engine='manifold')
            volume=abs(float(mesh.volume)) if len(mesh.faces) else 0
            if volume>.02: result.append(dict(primera=name,segunda=other,mm3=round(volume,4)))
    return result


printed=collisions(list(world.items()),list(world.items()),True)
commercial=collisions(list(world.items()),list(refs.items()))
components=collisions(list(refs.items()),list(refs.items()),True)
car=np.asarray(C['origen_envolvente_coche_mm'])
car_max=car+C['envolvente_coche_reservada_mm']
ch=np.asarray(C['origen_camara_mm'])
ch_max=ch+C['camara_nominal_mm']
assert np.all(car>=ch) and np.all(car_max<=ch_max)
assert C['envolvente_coche_reservada_mm']==[280,145,90]
assert len(CAT['piezas'])==len(CAT['instancias'])==sum(p['cantidad'] for p in CAT['piezas'])
assert np.allclose(refs['ref_ventilador'].extents,[120,120,25],atol=1e-4)
assert np.allclose(world['caja_control_seca'].extents,(C['montaje']['modulos']['caja_con_apoyos_envolvente_mm'] if C['revision'] in {'C3-M6','C3-M7','C3-M8'} else [113,122,63]),atol=1e-4)
# Actual traversable windows. Probes stay clear of ribs and fan reference.
def probe_box(size,start):
    m=trimesh.creation.box(extents=size)
    m.apply_translation(np.asarray(start)+np.asarray(size)/2)
    return m
route={
    'toma_ambiente':probe_box((23,4,4),(-1,30,40)),
    'subida_entrada_suelo':probe_box((4,4,64),(8,30,30)),
    'celda_enderezador':probe_box((23,3,3),(4,20,94)),
    'rejilla_colector':probe_box((20,4,4),(374,100,95)),
    'descenso_colector':probe_box((8,4,29),(381,100,62)),
    'garganta_ventilador':probe_box((4,4,15),(318,118,54)),
    'descarga_ambiente':probe_box((26,4,4),(378,100,14)),
}
blocked=collisions(list(route.items()),list(world.items()))
old=np.asarray(C['compactacion']['anterior_exterior_mm'])
new=np.asarray(C['exterior_mm'])
report=dict(revision=C['revision'],stl_distintos=len(world),
    mallas_cerradas_un_solo_solido=True,envolvente_maxima_impresa_mm=180,
    exterior_mm=new.tolist(),glb_metros=True,pares_evaluados=checked,
    colisiones_impresas=printed,colisiones_componentes= commercial,
    colisiones_entre_referencias=components,pasos_aire_obstruidos=blocked,
    pasos_aire_evaluados=list(route),
    reserva_coche_mm=C['envolvente_coche_reservada_mm'],
    margenes_reserva_mm=dict(antes=float(car[0]-ch[0]),despues=float(ch_max[0]-car_max[0]),
        laterales=float(car[1]-ch[1]),encima=float(ch_max[2]-car_max[2])),
    reduccion_por_eje_pct=(100*(1-new/old)).round(3).tolist(),
    reduccion_huella_pct=round(100*(1-new[0]*new[1]/(old[0]*old[1])),3),
    reduccion_envolvente_pct=round(100*(1-np.prod(new)/np.prod(old)),3),
    fijaciones_globales_verificadas=False,arnes_compacto_verificado=False,
    ensayos_fisicos=0,cfd_realizado=False,flujo_validado=False,
    alcance='Mallas y choques nominales, ventanas de recorrido; sin probar pérdidas, uniformidad, rigidez ni juntas')
report['contactos_excluidos']='Seis pares tornillo/tuerca M1 con penetración nominal de rosca; taladros PCB abiertos a Ø3,2 mm'
(OUT/'verificacion-digital.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False,indent=2))
assert not printed and not commercial and not components and not blocked, 'See verificacion-digital.json'
