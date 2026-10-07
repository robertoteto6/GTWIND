"""M6: actual anchors, nut loading, preserved catch floor and module service."""
import hashlib
import json
from pathlib import Path
import runpy
import sys

import numpy as np
import trimesh

ROOT=Path(__file__).resolve().parents[1]
sys.argv=[str(ROOT/'tests/servicios_c3_test.py')]+(sys.argv[1:] or ['--config',str(ROOT/'data/c3-modulos.json')])
ctx=runpy.run_path(str(ROOT/'tests/servicios_c3_test.py'))
world=ctx['world'];refs=ctx['refs'];CAT=ctx['CAT'];OUT=ctx['OUT'];C=ctx['C']
hit=ctx['hit'];swept=ctx['swept'];report=ctx['report'];allparts={**world,**refs}
base_ctx=ctx['ctx']['ctx']['context']
removed_upper=set(base_ctx['moving'])|set(base_ctx['removed_hardware'])
removed_upper.update(n for n in allparts if n.startswith(('ref_panel','ref_coche','apoyo_rueda_')))
lower={n:v for n,v in allparts.items() if n not in removed_upper}
assert (len(world),len(CAT['fijaciones']))==({'C3-M6':(64,113),'C3-M7':(73,126),'C3-M8':(79,138)}[C['revision']])
assert 'cuna_deposito' not in world


def box(low,high):
    low=np.asarray(low);high=np.asarray(high)
    m=trimesh.creation.box(extents=high-low);m.apply_translation((high+low)/2);return m


def group_hardware(groups,kind=None):
    return {f[k] for f in CAT['fijaciones'] if f['grupo'] in groups
        for k in ([kind] if kind else ['tornillo','tuerca'])}


insertions=[]
for entry in CAT['inserciones_tuercas_modulos']:
    f=next(f for f in CAT['fijaciones'] if f['id']==entry['fijacion'])
    targets={n:v for n,v in lower.items() if n not in {f['tuerca'],f['tornillo']}}
    if f['grupo']=='tapa_a_caja':targets.pop('tapa_control')
    if f['grupo']=='campana_a_deposito':targets.pop('campana_deposito')
    collisions=hit(swept(refs[f['tuerca']],entry['desplazamiento_mm']),targets)
    assert not collisions,(entry,collisions)
    insertions.append({**entry,'colisiones':collisions})
assert len(insertions)==16

# The entire 74×74 catch floor remains solid, despite the four new anchors.
plate=box((33,136,3.1),(107,210,5.9))
missing=trimesh.boolean.difference([plate,world['bandeja_deposito']],engine='manifold')
assert abs(missing.volume)<.02,('catch floor pierced',missing.volume)
source=ROOT/C['montaje']['fuente_geometria'];old=json.loads((source/'catalogo.json').read_text())
changed={'caja_control_seca.stl','tapa_control.stl','bandeja_deposito.stl','campana_deposito.stl'}
old_hash={p['archivo']:p['sha256'] for p in old['piezas']}
unchanged=[p for p in CAT['piezas'] if not p['archivo'].startswith('base_') and p['archivo'] not in changed]
if C['revision'] in {'C3-M7','C3-M8'}:
    unchanged=[p for p in CAT['piezas'] if p['archivo'] in old_hash
        and not p['archivo'].startswith(('suelo_camara_','canal_luz_','guia_tubo_'))]
if C['revision']=='C3-M8':
    unchanged=[p for p in CAT['piezas'] if p['archivo'] in old_hash
        and not p['archivo'].startswith(('suelo_camara_','puente_suelo_central_1.'))]
assert len(unchanged)==({'C3-M6':54,'C3-M7':49,'C3-M8':66}[C['revision']])
assert all(p['sha256']==old_hash[p['archivo']] for p in unchanged)
i=next(i for i in old['instancias'] if i['id']=='caja_control_seca')
original=trimesh.load_mesh(source/'3d'/f"{i['pieza']}.stl");original.apply_transform(i['stl_a_mundo_mm'])
lost=trimesh.boolean.difference([original,world['caja_control_seca']],engine='manifold')
core=trimesh.boolean.intersection([lost,box((121,6.2,4),(228,122.2,7))],engine='manifold') if len(lost.faces) else lost
assert abs(core.volume)<.02,('existing dry floor altered',core.volume)

# These contacts guide only the nominal Ø50×70 reference. They do not imply
# a physical fit or pressure on an unmeasured glass vessel.
vessel=refs['ref_deposito'];wet={'bandeja_deposito':world['bandeja_deposito'],
    'campana_deposito':world['campana_deposito']}
assert not hit(vessel,wet)
for delta in ((3,0,0),(-3,0,0),(0,3,0),(0,-3,0),(0,0,-1),(0,0,4)):
    v=vessel.copy();v.apply_translation(delta);assert hit(v,wet),('nominal guide absent',delta)
assert np.isclose(79-vessel.bounds[1,2],3,atol=.001)

services=[]
def service(label,names,remove,steps,requires,components=None):
    moving={n:lower[n] for n in names};targets={n:v for n,v in lower.items() if n not in names|remove}
    offset=np.zeros(3);checks=[]
    for delta in steps:
        collisions=[]
        for n,m in moving.items():
            parts=components.get(n,[m]) if components else [m]
            for part in parts:
                shifted=part.copy();shifted.apply_translation(offset)
                collisions.extend(hit(swept(shifted,delta),targets))
        assert not collisions,(label,delta,collisions)
        checks.append(dict(desplazamiento_mm=list(delta),colisiones=collisions))
        offset+=delta
    services.append(dict(modulo=label,objetos_moviles=len(moving),pasos=checks,
        colisiones=[],requiere=requires,metodo='Envolventes convexas del barrido continuo; particiones donde hay cavidades'))

service('tapa_caja',{'tapa_control'},group_hardware({'tapa_a_caja'}),
    [(0,15,0),(0,0,20)],'Retirar suelo completo y cuatro tornillos de tapa; deslizar 15 mm hacia el depósito antes de subir')
# Partition the ACTUAL hollow hood: four walls and roof. A full convex hull
# would fill the vessel cavity and falsely reject a valid vertical withdrawal.
hood=world['campana_deposito'];regions=[((30,133,72),(33,213,79)),((107,133,72),(110,213,79)),
    ((33,133,72),(107,136,79)),((33,210,72),(107,213,79)),((30,133,79),(110,213,82))]
parts=[trimesh.boolean.intersection([hood,box(a,b)],engine='manifold') for a,b in regions]
assert abs(sum(p.volume for p in parts)-hood.volume)<.02
service('campana_deposito',{'campana_deposito'},group_hardware({'campana_a_deposito'}),
    [(0,0,20)],'Retirar suelo y cuatro tornillos de campana; desconectar enlaces del depósito',{'campana_deposito':parts})
wet_names=set(wet)|{'ref_deposito'}|group_hardware({'campana_a_deposito'})|group_hardware({'deposito_a_base'},'tuerca')
service('deposito_completo',wet_names,group_hardware({'deposito_a_base'},'tornillo'),
    [(0,0,120)],'Retirar suelo, desconectar agua/niebla/transductor y cuatro tornillos inferiores; sujetar el vaso nominal')
dry_names={'caja_control_seca','tapa_control','bandeja_fusibles'}
dry_names.update(n for n in lower if n.startswith('ref_control_'))
dry_names|=group_hardware({'tapa_a_caja'})|group_hardware({'caja_a_base'},'tuerca')
service('caja_completa',dry_names,group_hardware({'caja_a_base'},'tornillo'),
    [(0,15,0),(0,0,75)],'Retirar suelo, desconectar arnés y cuatro tornillos inferiores; deslizar 15 mm antes de elevar')

sample=CAT['muestra_anclaje_modulo_fuera_montaje'];path=OUT/'3d'/sample['archivo'];m=trimesh.load_mesh(path)
assert hashlib.sha256(path.read_bytes()).hexdigest()==sample['sha256']
assert m.is_volume and len(m.split())==1 and path.stem not in world
assert np.allclose(m.extents,[12,12,12],atol=.001)
report.update(inserciones_tuercas_modulos=insertions,desmontaje_modulos=services,
    caja_y_deposito_conectados_por_asientos=True,fondo_bandeja_sin_taladros=True,
    fondo_caja_original_conservado=True,piezas_fuente_identicas=len(unchanged),particion_campana_volumen_conservado=True,
    muestra_anclaje_modulo_verificada=True,
    vaso_nominal_guiado_con_holgura=dict(diametro_altura_mm=[50,70],holgura_radial_mm=2,
        holgura_superior_mm=3,ensayos_desplazamiento=6,ajuste_vaso_real_validado=False),
    alcance='Montaje y mantenimiento nominal M6: vaso real, sellado, transductor, arnés, vidrio y fabricación pendientes')
(OUT/'verificacion-montaje.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(revision=C['revision'],fijaciones=len(CAT['fijaciones']),inserciones_modulos=16,
    desmontajes_modulos=len(services),fondo_bandeja_sin_taladros=True,colisiones=0,ensayos_fisicos=0),ensure_ascii=False))
