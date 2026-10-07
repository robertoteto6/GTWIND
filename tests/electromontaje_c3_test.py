"""Reload M11 exports and retain every collision, including failed candidates."""
import sys,json,hashlib
from pathlib import Path
import numpy as np,trimesh
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'cad'))
from recorridos_c3 import intersections
from generar_electromontaje_c3 import pathmesh
from preparar_electronica_c3 import dump

def main():
 c=json.loads((ROOT/'data/c3-electromontaje.json').read_text());out=ROOT/c['salida'];cat=json.loads((out/'catalogo.json').read_text());world={};errors=[]
 for name in cat['piezas_m10_identicas']:
  assert (out/'3d'/name).read_bytes()==(ROOT/'outputs/c3-integracion-20261006/3d'/name).read_bytes(),name
 for p in cat['piezas']:
  v=trimesh.load_mesh(out/'3d'/p['archivo']);assert hashlib.sha256((out/'3d'/p['archivo']).read_bytes()).hexdigest()==p['sha256']
  assert v.is_volume and len(v.split())==1 and max(v.extents)<=180.0001,p['archivo']
  i=next(i for i in cat['instancias'] if i['pieza']+'.stl'==p['archivo']);v.apply_transform(i['stl_a_mundo_mm']);world[i['id']]=v
 scene=trimesh.load(out/'3d/vitrina-ensamblada.glb',force='scene');refs={}
 for n in scene.graph.nodes_geometry:
  if n.startswith('ref_'):
   t,g=scene.graph[n];v=scene.geometry[g].copy();v.apply_transform(t);v.apply_scale(1000);refs[n]=v
 physical={n:v for n,v in refs.items() if not n.startswith(('ref_recorrido_','ref_organizacion_','ref_paso_'))}
 changed={'caja_control_seca','tapa_control','suelo_camara_2_1','bandeja_fusibles','soporte_nano_desmontable','registro_caja','registro_suelo','campana_deposito'}
 printed=[]
 for n in changed:
  printed.extend(dict(primera=n,**h) for h in intersections(world[n],{k:v for k,v in world.items() if k!=n and (k not in changed or k>n)}))
 comp=[]
 for n,v in physical.items():comp.extend(dict(referencia=n,**h) for h in intersections(v,world))
 threads={frozenset((f['tornillo'],f['tuerca'])) for f in cat['fijaciones']}
 threads|={frozenset((f'ref_control_TORNILLO_{i}',f'ref_control_TUERCA_{i}')) for i in range(1,7)}
 pairs=[]
 for n,v in physical.items():pairs.extend(dict(primera=n,**h) for h in intersections(v,{k:u for k,u in physical.items() if k>n and frozenset((k,n)) not in threads}))
 routes=[];meshes={};galgas={}
 for r in c['rutas_electricas']:
  e=dict(id=r['id'],radio_objetivo_mm=r['radio_objetivo_mm'],escenarios=[])
  try:
   v,l=pathmesh(r);g,_=pathmesh(r,.4)
   terminals={n:physical[n] for n in r.get('componentes_terminales',[]) if n in physical}
   # Contacts are only permitted inside the named endpoint components; the
   # actual pin fanout is separately recorded as unmeasured, never validated.
   targets={**world,**{n:v for n,v in physical.items() if n not in terminals}}
   h=intersections(v,targets);gh=intersections(g,targets)
   e['escenarios']=[dict(radio_mm=r['radio_objetivo_mm'],radio_cabe=True,longitud_mm=l,interferencias=h,interferencias_galga_radial_02mm=gh,nominal_libre=not h,galga_libre=not gh,contactos_terminales=list(terminals),longitud_corte_mm=None)]
   meshes[r['id']]=v;galgas[r['id']]=g
  except ValueError as x:e['escenarios']=[dict(radio_mm=r['radio_objetivo_mm'],radio_cabe=False,motivo=str(x))]
  routes.append(e)
 # Preserve all six inherited fog routes and check their proximity to M11.
 m10=json.loads((ROOT/'data/c3-integracion.json').read_text());tubes={r['id']:refs['ref_recorrido_'+r['id']] for r in m10['rutas'] if r['tipo']=='tubo'}
 from recorridos_c3 import fillet_path,envelope
 tube_checks=[]
 for n,v in tubes.items():
  meshes[n]=v;r=next(r for r in m10['rutas'] if r['id']==n);p,t,info=fillet_path(r['puntos_mm'],r['radio_objetivo_mm']);galgas[n]=envelope(p,t,r['diametro_mm']+.4)
  source=trimesh.load(ROOT/'outputs/c3-integracion-20261006/3d/vitrina-ensamblada.glb',force='scene');tf,gf=source.graph['ref_recorrido_'+n];original=source.geometry[gf].copy();original.apply_transform(tf);original.apply_scale(1000)
  assert np.allclose(v.bounds,original.bounds,atol=.0002) and abs(v.volume-original.volume)<.03
  tube_checks.append(dict(id=n,interferencias_m11=intersections(galgas[n],{k:u for k,u in world.items() if k in changed})))
 mutual=[]
 for n,v in meshes.items():mutual.extend(dict(primera=n,**h) for h in intersections(v,{k:u for k,u in meshes.items() if k>n}))
 mutual_expanded=[]
 for n,v in galgas.items():mutual_expanded.extend(dict(primera=n,**h) for h in intersections(v,{k:u for k,u in galgas.items() if k>n}))
 # Service states explicitly remove sources, glass, car and relevant fasteners.
 # Rigid bodies are sampled; cable flex and commercial latch force stay open.
 maintenance=[]
 def motion(name,mesh,steps,removed,state):
  hits=[];pos=np.zeros(3);targets={**world,**physical,**{'cable_'+k:v for k,v in galgas.items()}}
  for n in removed:targets.pop(n,None)
  targets.pop(name,None)
  for delta in steps:
   start=pos.copy();end=pos+np.asarray(delta)
   for f in np.linspace(0,1,max(2,int(np.linalg.norm(delta)*4)+1)):
    v=mesh.copy();v.apply_translation(start+(end-start)*f);hits+=intersections(v,targets)
   pos=end
  hits=list({e['pieza']:max((h for h in hits if h['pieza']==e['pieza']),key=lambda h:h['volumen_interseccion_mm3']) for e in hits}.values())
  maintenance.append(dict(pieza=name,movimientos_mm=steps,estado=state,retirados=removed,interferencias=hits,metodo='Posiciones cada 0,25 mm, barrido no certificado'))
 common=[n for n in physical if n.startswith(('ref_coche','ref_panel'))]
 for n,prefix,steps in [('registro_suelo','m11_registro_suelo_',[[0,0,15]]),('registro_caja','m11_registro_caja_',[[0,0,35]])]:
  removed=common+[k for k in physical if k.startswith('ref_fijacion_'+prefix)]+(['registro_suelo'] if n=='registro_caja' else [])
  motion(n,world[n],steps,removed,'Sin tensión, USB fuera, vidrio y miniatura fuera; tornillos propios retirados; registro del suelo abierto antes del registro de caja')
 # Access to the candidate latches is a Ø6 tool reservation, not a hand model.
 from generar_montaje_c3 import cylinder,union
 access=[]
 for i,v in enumerate(c['conectores'][:4],1):
  x=204.3;y=v['centro_mm'][1];z=v['centro_mm'][2]+7
  points=np.array([[x,87,105],[x,87,55],[x,y,z]])
  probes=[cylinder(6,float(np.linalg.norm(b-a)),a,(b-a)/np.linalg.norm(b-a)) for a,b in zip(points,points[1:])]
  target={**world,**physical,**{'cable_'+k:v for k,v in galgas.items()}};target.pop(v['id'],None);target.pop('registro_suelo');target.pop('registro_caja')
  for n in common:target.pop(n,None)
  access.append(dict(interfaz=v['id'],diametro_herramienta_mm=6,interferencias=intersections(union(*probes),target),estado='Ambos registros fuera, fuentes desconectadas; sonda hasta la envolvente propia del cierre candidato',cierre_comercial_medido=False))
 # Nano clears sockets before passing through the two aligned hatches. The
 # fuse tray and its detached harness have been taken out in this bench state.
 nano=union(physical['ref_control_NANO_PCB'],physical['ref_control_NANO_COMPONENTES'])
 removed=common+['registro_suelo','registro_caja','bandeja_fusibles','ref_control_USB_NANO','ref_control_NANO_COMPONENTES']+[k for k in physical if k.startswith('ref_control_HF')]+['cable_ALIMENTACION','ref_control_DCTRL','cable_LED_INTERIOR','cable_GROVE_DRIVER']
 motion('ref_control_NANO_PCB',nano,[[0,0,22],[20,0,0],[0,35,0],[0,0,70]],removed,'Fuentes y USB fuera; registros, bandeja/fusibles, arnés de potencia, ramificación LED interior y cable Grove de baja tensión desconectados retirados. Zócalos y soporte quedan instalados. Flexión de mazos no validada.')
 report=dict(revision=c['revision'],piezas=len(world),fijaciones=len(cat['fijaciones']),colisiones_impresas=printed,colisiones_componentes=comp,colisiones_entre_referencias=pairs,rutas=routes,interferencias_entre_rutas=mutual,interferencias_entre_galgas=mutual_expanded,comprobacion_tubos=tube_checks,mantenimiento=maintenance,accesos_conectores=access,tubos_m10_conservados=list(tubes),ensayos_fisicos=0,fabricacion_liberada=False,comprobacion_completa=False)
 report['geometria_libre']=not(printed or comp or pairs or mutual or mutual_expanded or any(v['interferencias_m11'] for v in tube_checks) or any(not e['escenarios'][0].get('galga_libre') for e in routes))
 report['mantenimiento_rigido_libre']=not(any(e['interferencias'] for e in maintenance+access))
 report['flexion_mazos_verificada']=False
 report['retirada_inicial_arnes_validada']=False
 report['radio_comercial_cables_confirmado']=False
 report['pruebas_digitales_superadas']=report['geometria_libre'] and report['mantenimiento_rigido_libre']
 dump(out/'verificacion-montaje.json',report)
 assert report['pruebas_digitales_superadas'], 'Revisar las interferencias conservadas en verificacion-montaje.json'
 print(json.dumps(dict(impresas=printed,componentes=comp,pares=pairs,rutas=[e for e in routes if not e['escenarios'][0].get('galga_libre')],mutuas=mutual,galgas=mutual_expanded,tubos=tube_checks,mantenimiento=[e for e in maintenance+access if e['interferencias']]),ensure_ascii=False))
if __name__=='__main__':main()
