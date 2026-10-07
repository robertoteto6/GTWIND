"""M5: receiver loading, local passages and removable service components."""
import hashlib
import json
from pathlib import Path
import runpy
import sys

import numpy as np
import trimesh

ROOT=Path(__file__).resolve().parents[1]
sys.argv=[str(ROOT/'tests/extremos_c3_test.py')]+(sys.argv[1:] or ['--config',str(ROOT/'data/c3-servicios.json')])
ctx=runpy.run_path(str(ROOT/'tests/extremos_c3_test.py'))
world=ctx['world'];refs=ctx['refs'];hit=ctx['hit'];swept=ctx['swept']
CAT=ctx['CAT'];OUT=ctx['OUT'];C=ctx['C'];report=ctx['report'];allparts={**world,**refs}
assert len(CAT['inserciones_tuercas_servicios'])==19

insertions=[]
for entry in CAT['inserciones_tuercas_servicios']:
    f=next(f for f in CAT['fijaciones'] if f['id']==entry['fijacion'])
    targets={n:v for n,v in allparts.items() if n not in {f['tornillo'],f['tuerca']}
        and not n.startswith(('ref_panel','ref_coche','apoyo_rueda_'))}
    if f['grupo']=='guias_a_mastiles':
        key='guia_tubo_'+f['id'].removeprefix('guia_');targets.pop(key)
    collisions=hit(swept(refs[f['tuerca']],entry['desplazamiento_mm']),targets)
    assert not collisions,(entry,collisions)
    insertions.append({**entry,'colisiones':collisions})

passages=[]
assert len(CAT['pasos_servicios'])==9
assert len([p for p in CAT['pasos_servicios'] if p['tipo']=='tubo'])==5
for p in CAT['pasos_servicios']:
    x,y=p['centro_xy_mm'];z0,z1=p['z_mm']
    # Solid gauge, rather than the hollow tube reference, verifies the entire
    # reserved cross section through all plates and bridges at once.
    diameter=p['reserva_mm']+.2
    probe=trimesh.creation.cylinder(radius=diameter/2,height=z1-z0+.02,sections=40)
    probe.apply_translation((x,y,(z0+z1)/2))
    collisions=hit(probe,world);assert not collisions,(p,collisions)
    assert np.allclose(refs[p['id']].extents[:2],[p['reserva_mm']]*2,atol=.001)
    if p['tipo']=='tubo':assert refs[p['id']].bounds[1,0]<55
    passages.append(dict(id=p['id'],galga_solida_mm=diameter,z_mm=[z0,z1],colisiones=collisions))

services=[]
for n,v in world.items():
    if n.startswith('canal_luz_'):
        suffix=n.removeprefix('canal_luz_');group='luces_a_suelo';prefix='luz_'+suffix+'_'
        moving={n:v,'ref_led_'+suffix:refs['ref_led_'+suffix]};delta=(0,0,20)
        if C['revision'] in {'C3-M7','C3-M8'}:
            moving['retenedor_led_'+suffix]=world['retenedor_led_'+suffix]
            for f in CAT['fijaciones']:
                if f['id'].startswith('reten_led_'+suffix+'_'):
                    moving[f['tornillo']]=refs[f['tornillo']];moving[f['tuerca']]=refs[f['tuerca']]
        requires='Suelo en banco; desconectar luz por debajo y retirar sus dos tornillos'
    elif n.startswith('mastil_boquillas_'):
        i=n.removeprefix('mastil_boquillas_');group='mastiles_a_suelo';prefix='mastil_'+i+'_'
        moving={n:v,**{k:m for k,m in world.items() if k.startswith('guia_tubo_'+i+'_')}}
        for f in CAT['fijaciones']:
            if f['id'].startswith('guia_'+i+'_'):
                moving[f['tornillo']]=refs[f['tornillo']];moving[f['tuerca']]=refs[f['tuerca']]
        if C['revision'] in {'C3-M7','C3-M8'}:
            moving.update({k:v for k,v in world.items() if k.startswith('tapa_guia_'+i+'_')})
            for f in CAT['fijaciones']:
                if f['id'].startswith('tapa_guia_'+i+'_'):
                    moving[f['tornillo']]=refs[f['tornillo']];moving[f['tuerca']]=refs[f['tuerca']]
        delta=(0,0,20);requires='Suelo en banco; retirar tubos y dos tornillos inferiores; conservar guías montadas'
    elif n.startswith('guia_tubo_'):
        suffix=n.removeprefix('guia_tubo_');group='guias_a_mastiles';prefix='guia_'+suffix
        moving={n:v}
        if C['revision'] in {'C3-M7','C3-M8'}:
            moving['tapa_guia_'+suffix]=world['tapa_guia_'+suffix]
            for f in CAT['fijaciones']:
                if f['id']=='tapa_guia_'+suffix:
                    moving[f['tornillo']]=refs[f['tornillo']];moving[f['tuerca']]=refs[f['tuerca']]
        delta=(10,0,0);requires='Retirar cubierta, coche y tubo de esa salida; quitar su tornillo'
    else:continue
    removed={name for f in CAT['fijaciones'] if f['grupo']==group and f['id'].startswith(prefix)
        for name in (f['tornillo'],f['tuerca'])}
    targets={k:m for k,m in allparts.items() if k not in moving and k not in removed
        and not k.startswith(('ref_panel','ref_coche','ref_tubo_','ref_paso_','apoyo_rueda_'))}
    components=list(moving.values())
    if C['revision'] in {'C3-M7','C3-M8'} and n.startswith('canal_luz_'):
        lo,hi=v.bounds.copy();lo[:2]-=.1;hi[:2]+=.1
        def region(z0,z1):
            b=trimesh.creation.box(extents=[hi[0]-lo[0],hi[1]-lo[1],z1-z0]);b.apply_translation([(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,(z0+z1)/2]);return b
        upper=trimesh.boolean.intersection([v,region(90,96)],engine='manifold')
        lower=trimesh.boolean.intersection([v,region(86.9,90)],engine='manifold')
        assert abs(upper.volume+lower.volume-v.volume)<.02
        lower.update_faces(np.any(lower.triangles[:,:,2]<89.9999,axis=1));lower.remove_unreferenced_vertices()
        components=[m for key,m in moving.items() if key!=n]+[upper,*lower.split(only_watertight=False)]
    collisions=[entry for m in components for entry in hit(swept(m,delta),targets)]
    assert not collisions,(n,collisions)
    services.append(dict(pieza=n,recorrido_mm=list(delta),colisiones=collisions,requiere=requires,
        objetos_moviles=len(moving)))
assert len(services)==12

sample=CAT['muestra_pie_mastil_fuera_montaje'];path=OUT/'3d'/sample['archivo']
mesh=trimesh.load_mesh(path)
assert hashlib.sha256(path.read_bytes()).hexdigest()==sample['sha256']
assert mesh.is_volume and len(mesh.split())==1 and path.stem not in world
assert np.allclose(mesh.extents,[28,20,6],atol=.001)
report.update(inserciones_tuercas_servicios=insertions,pasos_servicios_comprobados=passages,
    desmontaje_servicios=services,muestra_pie_mastil_verificada=True,
    canales_mastiles_y_guias_conectados_por_asientos=True,
    arnes_completo_modelado=False,tubos_alimentacion_completos_modelados=False,
    tiras_led_retenidas_validadas=False,sellado_pasamuros_validado=False,alivio_traccion_validado=False,
    alcance='Montaje nominal y pasos locales de luz/tubo, sin validar impresión, resistencia, cableado completo, alimentación, vidrio ni fugas')
(OUT/'verificacion-montaje.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(revision=C['revision'],tornillos=len(CAT['fijaciones']),inserciones_servicios=len(insertions),
    pasos=len(passages),desmontajes=len(services),colisiones=0,ensayos_fisicos=0),ensure_ascii=False))
