"""M7: LED edge capture, open optical reservation and guide-cap service."""
import hashlib
import json
from pathlib import Path
import runpy
import sys

import numpy as np
import trimesh

ROOT=Path(__file__).resolve().parents[1]
sys.argv=[str(ROOT/'tests/modulos_c3_test.py')]+(sys.argv[1:] or ['--config',str(ROOT/'data/c3-retencion.json')])
ctx=runpy.run_path(str(ROOT/'tests/modulos_c3_test.py'))
world=ctx['world'];refs=ctx['refs'];CAT=ctx['CAT'];OUT=ctx['OUT'];C=ctx['C']
hit=ctx['hit'];swept=ctx['swept'];box=ctx['box'];report=ctx['report'];allparts={**world,**refs}
assert (len(world),len(CAT['fijaciones']))==({'C3-M7':(73,126),'C3-M8':(79,138)}[C['revision']])

insertions=[]
for entry in CAT['inserciones_tuercas_retencion']:
    f=next(f for f in CAT['fijaciones'] if f['id']==entry['fijacion'])
    if f['grupo']=='retenedores_a_canales':
        suffix='_'.join(f['id'].split('_')[2:4]);targets={'canal_luz_'+suffix:world['canal_luz_'+suffix]}
    else:
        suffix=f['id'].removeprefix('tapa_guia_');targets={'guia_tubo_'+suffix:world['guia_tubo_'+suffix]}
    collisions=hit(swept(refs[f['tuerca']],entry['desplazamiento_mm']),targets)
    assert not collisions,(entry,collisions)
    insertions.append({**entry,'colisiones':collisions})
assert len(insertions)==13

services=[];led_checks=[];tube_checks=[]
def check_service(label,mesh,parts,targets,delta,requires):
    assert abs(sum(p.volume for p in parts)-mesh.volume)<.02,(label,'partition volume')
    collisions=[v for p in parts for v in hit(swept(p,delta),targets)]
    assert not collisions,(label,collisions)
    services.append(dict(pieza=label,desplazamiento_mm=list(delta),particiones=len(parts),
        volumen_particion_conservado=True,colisiones=collisions,requiere=requires))

for entry in CAT['retenedores_led']:
    led=refs[entry['tira']];frame=world[entry['retenedor']];channel=world[entry['canal']]
    targets={entry['retenedor']:frame,entry['canal']:channel}
    assert not hit(led,targets)
    # A vertical escape is blocked by the retainer; the original channel
    # constrains lateral/longitudinal displacement. Actual LED pads unmeasured.
    for delta in ((0,0,.3),(0,1,0),(0,-1,0),(2,0,0),(-2,0,0),(0,0,-.3)):
        probe=led.copy();probe.apply_translation(delta);assert hit(probe,targets),(entry,delta)
    lo,hi=led.bounds
    optical=box((lo[0]+.6,lo[1]+.5,93.81),(hi[0]-.6,hi[1]-.5,96))
    assert not hit(optical,world),(entry,'central optical reservation obstructed')
    led_checks.append(dict(tira=entry['tira'],escapes_evaluados=6,
        apertura_central_nominal_mm=[86.5,5.2],altura_libre_nominal_mm=.15,
        emisores_reales_validados=False,temperatura_validada=False))
    side=int(entry['retenedor'].split('_')[-2]);seg=int(entry['retenedor'].split('_')[-1]);start=36 if seg==1 else 269
    regions=[((lo[0]-.5,lo[1]-1.1,93.95),(hi[0]+.5,lo[1]+.4,94.95)),
        ((lo[0]-.5,hi[1]-.4,93.95),(hi[0]+.5,hi[1]+1.1,94.95)),
        ((lo[0]-.5,lo[1]+.4,93.95),(lo[0]+.5,hi[1]-.4,94.95)),
        ((hi[0]-.5,lo[1]+.4,93.95),(hi[0]+.5,hi[1]-.4,94.95))]
    for x in (start+46,start+67):
        y0,y1=(hi[1]+.25,34.5) if side==1 else (205.5,lo[1]-.25)
        regions.append(((x-6,y0,93),(x+6,y1,93.95)))
        if side==1:
            regions += [((x-6,hi[1]+1.1,93.95),(x+6,y1,95)),((x-6,y0,94.95),(x+6,hi[1]+1.1,95))]
        else:
            regions += [((x-6,y0,93.95),(x+6,lo[1]-1.1,95)),((x-6,lo[1]-1.1,94.95),(x+6,y1,95))]
    parts=[trimesh.boolean.intersection([frame,box(a,b)],engine='manifold') for a,b in regions]
    check_service(entry['retenedor'],frame,parts,{entry['canal']:channel,entry['tira']:led},(0,0,20),
        'Canal retirado del suelo y en banco; quitar sus dos tornillos de retenedor')
    check_service(entry['tira'],led,[led],{entry['canal']:channel},(0,0,10),
        'Desconectar cables y retirar retenedor; no tirar de soldaduras')

for entry in CAT['guias_partidas']:
    body=world[entry['guia']];cap=world[entry['tapa']];tube=refs[entry['tubo']];y,z=entry['centro_yz_mm']
    targets={entry['guia']:body,entry['tapa']:cap}
    assert not hit(tube,targets)
    for delta in ((0,.5,0),(0,-.5,0),(0,0,.5),(0,0,-.5)):
        t=tube.copy();t.apply_translation(delta);assert hit(t,targets),(entry,delta)
    gauge=trimesh.creation.cylinder(radius=2.1,height=19,sections=40)
    gauge.apply_transform(trimesh.geometry.align_vectors((0,0,1),(1,0,0)));gauge.apply_translation((35.5,y,z))
    assert not hit(gauge,world),(entry,'solid 4.2 mm tube path blocked')
    # Keep the front key separate. Fine bands bound the actual circular cap
    # arch without filling its clearance around the retained nominal tube.
    regions=[((33,y-10,z-2.1),(43,y+10,z))]
    edges=[-9,-2.15,*np.linspace(-2.15,2.15,21)[1:-1],2.15,9]
    regions += [((33,y+a,z),(43,y+b,z+5.1)) for a,b in zip(edges[:-1],edges[1:])]
    parts=[trimesh.boolean.intersection([cap,box(a,b)],engine='manifold') for a,b in regions]
    # Cut-plane-only faces would falsely connect the small lower key to the
    # entire cap rim. Retain the key boundary, reconstruct its exact hull and
    # check volume against the original clipped key before sweeping.
    key=parts[0].copy();key.update_faces(np.any(key.triangles[:,:,2]<z-.0001,axis=1));key.remove_unreferenced_vertices()
    key_hull=swept(key,(0,0,0));assert abs(key_hull.volume-parts[0].volume)<.02
    parts[0]=key_hull
    parts=[p for p in parts if len(p.faces) and p.volume>1e-6]
    check_service(entry['tapa'],cap,parts,{entry['guia']:body,entry['tubo']:tube},(0,0,15),
        'Guía retirada del mástil y en banco; quitar tornillo de tapa, conservar tubo nominal')
    check_service(entry['tubo'],tube,[tube],{entry['guia']:body},(0,0,10),
        'Guía en banco y tapa retirada; desconectar alimentación del tubo')
    tube_checks.append(dict(guia=entry['guia'],galga_solida_mm=4.2,diametro_guia_mm=4.3,
        holgura_radial_nominal_mm=.15,retencion_axial_validada=False,compresion_modelada=False))
assert len(services)==18
for key in ('muestra_retenedor_led_fuera_montaje','muestra_guia_partida_fuera_montaje'):
    sample=CAT[key];p=OUT/'3d'/sample['archivo'];m=trimesh.load_mesh(p)
    assert hashlib.sha256(p.read_bytes()).hexdigest()==sample['sha256']
    assert m.is_volume and len(m.split())==1 and p.stem not in world
    if key=='muestra_guia_partida_fuera_montaje':
        assert np.allclose(m.extents,[8,18,9],atol=.001)
        m.apply_translation(sample['origen_en_montaje_mm'])
        original=world[sample['fuente']]
        assert abs(m.volume-original.volume)<.02
        missing=trimesh.boolean.difference([original,m],engine='manifold')
        assert abs(missing.volume)<.02

report.update(inserciones_tuercas_retencion=insertions,retencion_led_nominal=led_checks,
    guias_partidas_comprobadas=tube_checks,desmontaje_retencion=services,
    muestras_retencion_verificadas=2,retenedores_y_tapas_conectados_por_asientos=True,
    tiras_led_retenidas_geometria_nominal=True,tiras_led_reales_validadas=False,
    emisores_y_temperatura_validados=False,retencion_axial_tubos_validada=False,
    alcance='Retención y mantenimiento nominal M7; componentes reales, óptica, temperatura, sujeción axial, arnés, vidrio, sellado e impresión pendientes')
(OUT/'verificacion-montaje.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(revision=C['revision'],fijaciones=len(CAT['fijaciones']),inserciones_nuevas=13,
    retenedores_led=4,guias_partidas=5,operaciones_retencion=18,colisiones=0,ensayos_fisicos=0),ensure_ascii=False))
