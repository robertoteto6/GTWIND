"""M8 local combs: gauges, nut loading and declared bench service states."""
import hashlib
import json
from pathlib import Path
import runpy
import sys

import numpy as np
import trimesh

ROOT=Path(__file__).resolve().parents[1]
sys.argv=[str(ROOT/'tests/retencion_c3_test.py'),'--config',str(ROOT/'data/c3-organizacion.json')]
ctx=runpy.run_path(str(ROOT/'tests/retencion_c3_test.py'))
world=ctx['world'];refs=ctx['refs'];CAT=ctx['CAT'];OUT=ctx['OUT'];report=ctx['report']
hit=ctx['hit'];swept=ctx['swept'];box=ctx['box'];allparts={**world,**refs}
combs=CAT['peines_organizacion'];assert len(combs)==3
assert sum(c['canales'] for c in combs)==13
insertions=[];gauges=[];withdrawals=[];openings=[];reservations=[]
for c in combs:
    name=c['id'];capname=c['tapa'];body=world[name];cap=world[capname]
    names={name,capname}|{r['id'] for r in c['referencias']}
    suffix=name.removeprefix('peine_cables_') if c['tipo']=='cables' else 'tubos'
    anchors=[f for f in CAT['fijaciones'] if f['id'].startswith('peine_'+suffix+'_')]
    caps=[f for f in CAT['fijaciones'] if f['id'].startswith('tapa_peine_'+suffix+'_')]
    assert len(anchors)==len(caps)==2
    for f in anchors+caps:
        entry=next(e for e in CAT['inserciones_tuercas_organizacion'] if e['fijacion']==f['id'])
        collisions=hit(swept(refs[f['tuerca']],entry['desplazamiento_mm']),{name:body})
        assert not collisions,(f['id'],collisions)
        insertions.append({**entry,'colisiones':collisions,'requiere':'Peine suelto en banco, tapa retirada y referencias fuera; cargar tuercas antes del montaje'})
    local={name:body,capname:cap}
    for r in c['referencias']:
        assert r.get('red_asignada',r.get('conexion_asignada')) is None
        v=refs[r['id']];assert not hit(v,local)
        diameter=r['diametro_nominal_mm']+.2;axis=(1,0,0) if r['eje']=='X' else (0,1,0)
        gauge=trimesh.creation.cylinder(radius=diameter/2,height=r['longitud_local_mm'],sections=40)
        gauge.apply_transform(trimesh.geometry.align_vectors((0,0,1),axis));gauge.apply_translation(r['centro_mm'])
        assert not hit(gauge,world),(r['id'],'gauge blocked')
        lateral=(0,.6,0) if r['eje']=='X' else (.6,0,0)
        for d in ((0,0,.6),(0,0,-.6),lateral,tuple(-v for v in lateral)):
            shifted=v.copy();shifted.apply_translation(d);assert hit(shifted,local)
        for sign in (-1,1):
            shifted=v.copy();shifted.apply_translation(np.asarray(axis)*sign)
            assert not hit(shifted,local),(r['id'],'unexpected axial capture')
        assert np.isclose((c['diametro_paso_mm']-r['diametro_nominal_mm'])/2,.3)
        gauges.append(dict(id=r['id'],galga_solida_mm=diameter,holgura_radial_nominal_mm=.3,
            colisiones=[],retencion_axial_validada=False,conexion_asignada=None))
    # The whole floor has first been removed from the base. Consequently the
    # lower electronics, vessel and fan are absent from this BENCH state.
    moving=set(names)
    moving|={f['tuerca'] for f in anchors}
    moving|={f[k] for f in caps for k in ('tuerca','tornillo')}
    removed={f['tornillo'] for f in anchors}
    upper=ctx['ctx']['base_ctx']['moving']
    targets={n:v for n,v in upper.items() if n not in moving|removed}
    collisions=[]
    for n in moving:
        collisions.extend(hit(swept(allparts[n],(0,0,-20)),targets))
    assert not collisions,(name,'comb removal',collisions)
    withdrawals.append(dict(pieza=name,desplazamiento_mm=[0,0,-20],colisiones=[],
        requiere='Suelo completo fuera de la base y en banco; desconectar todos los enlaces, quitar dos tornillos de anclaje; mástil central retirado para el peine de tubos'))
    # Partition the real cap into fine transverse bands. Sweeping the complete
    # convex hull would falsely fill all thirteen circular passage cavities.
    lo,hi=cap.bounds;ax=1 if c['tipo']=='cables' else 0
    edges=np.linspace(lo[ax],hi[ax],181)
    parts=[]
    for a,b in zip(edges[:-1],edges[1:]):
        low=lo.copy()-.01;high=hi.copy()+.01;low[ax]=a;high[ax]=b
        # The tube cap also has two foot notches at Y=107.8…120.2.
        # Split these spans so a hull cannot bridge across the empty notch.
        spans=[(lo[1],107.8),(107.8,120.2),(120.2,hi[1])] if c['tipo']=='tubos' else [(low[1],high[1])]
        for y0,y1 in spans:
            lower=low.copy();upper=high.copy();lower[1]=y0;upper[1]=y1
            p=trimesh.boolean.intersection([cap,box(lower,upper)],engine='manifold')
            if len(p.faces) and p.volume>1e-6:parts.append(p)
    assert abs(sum(p.volume for p in parts)-cap.volume)<.02,(name,'cap partition')
    targets={name:body,**{r['id']:refs[r['id']] for r in c['referencias']}}
    collisions=[v for p in parts for v in hit(swept(p,(0,0,15)),targets)]
    assert not collisions,(capname,'cap opening',collisions)
    openings.append(dict(pieza=capname,desplazamiento_mm=[0,0,15],particiones=len(parts),
        volumen_particion_conservado=True,colisiones=[],requiere='Peine retirado del suelo en banco; quitar los dos tornillos de tapa; referencias nominales colocadas'))
    for r in c['referencias']:
        collisions=hit(swept(refs[r['id']],(0,0,10)),{name:body})
        assert not collisions,(r['id'],'reservation removal',collisions)
        reservations.append(dict(id=r['id'],desplazamiento_mm=[0,0,10],colisiones=[],
            requiere='Peine en banco y tapa fuera; enlaces reales desconectados'))
assert len(insertions)==12 and len(gauges)==len(reservations)==13
sample=CAT['muestra_peine_fuera_montaje'];p=OUT/'3d'/sample['archivo'];mesh=trimesh.load_mesh(p)
assert hashlib.sha256(p.read_bytes()).hexdigest()==sample['sha256'] and mesh.is_volume and len(mesh.split())==1
mesh.apply_translation(sample['origen_en_montaje_mm']);original=world[sample['fuente']]
assert abs(mesh.volume-original.volume)<.02
assert abs(trimesh.boolean.difference([original,mesh],engine='manifold').volume)<.02
report.update(inserciones_tuercas_organizacion=insertions,galgas_peines=gauges,
    desmontaje_peines=withdrawals,apertura_peines=openings,retirada_reservas_peines=reservations,
    muestra_peine_verificada=True,peines_conectados_por_asientos=True,
    conexiones_completas_modeladas=False,alivio_traccion_validado=False,
    alcance='Organización local nominal M8 y mantenimiento en banco; arnés, conexiones, retención axial, aislamiento, sellado, impresión y pruebas físicas pendientes')
(OUT/'verificacion-montaje.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(revision='C3-M8',peines=3,tapas=3,reservas_locales=13,inserciones_nuevas=12,
    operaciones_locales=19,colisiones=0,ensayos_fisicos=0),ensure_ascii=False))
