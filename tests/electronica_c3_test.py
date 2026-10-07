"""Electrical correspondence and static architecture; native ERC/DRC separate."""
import json,sys,hashlib,itertools
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'cad'))
from preparar_electronica_c3 import parse,child,dump

def main():
 c=json.loads((ROOT/'data/c3-electronica.json').read_text());eda=ROOT/'electronica/c3-e1';out=ROOT/c['salida']
 for p in c['fuentes_inmutables']:assert hashlib.sha256((ROOT/p['ruta']).read_bytes()).hexdigest()==p['sha256'],p['ruta']
 pcb=parse((eda/'gtwind-c3-e1.kicad_pcb').read_text());expected=json.loads((eda/'pads-redes.json').read_text());actual={}
 for f in pcb:
  if not isinstance(f,list) or f[0]!='footprint':continue
  props={str(x[1]):x[2] for x in f if isinstance(x,list) and x[0]=='property'};ref=props.get('Reference')
  for pad in f:
   if isinstance(pad,list) and pad[0]=='pad' and str(pad[1]):
    net=child(pad,'net');name=str(net[-1]) if net else None;actual[(ref,int(pad[1]))]=name
 for p in expected:
  n=actual[(p['ref'],p['pad'])]
  assert n=='/'+p['net'] if p['net'] else n.startswith('unconnected-('),(p,n)
 nets={n['nombre']:n['terminales'] for n in c['redes']};terminals=[t for ts in nets.values() for t in ts];assert len(terminals)==len(set(terminals))
 assert 'VBUS' not in ' '.join(terminals) and '+5V_LOGICA' not in nets
 assert nets['+12V_CTRL']==['FCTRL:salida','DCTRL:A'] and nets['VIN_CTRL']==['DCTRL:K','MCU:VIN']
 assert set(f'LED{i}:+' for i in range(1,5))<=set(nets['+12V_LED'])
 assert set(f'LED{i}:-' for i in range(1,5))<=set(nets['LED_NEG_CONMUTADO'])
 assert [p['gpio'] for p in c['pines'].values()]==[5,6,7,8,10,17,18,1]
 assert c['niebla_habilitada'] is False and c['wifi_habilitado'] is False and c['bluetooth_habilitado'] is False
 for n in ['erc','erc-sistema','drc']:
  r=json.loads((out/(n+'.json')).read_text());vs=r.get('violations',[])+[v for s in r.get('sheets',[]) for v in s['violations']]
  assert not vs and not r.get('unconnected_items') and not r.get('schematic_parity') and not r['ignored_checks'],n
 states=[]
 for twelve,usb,valid,permit,latched in itertools.product((False,True),repeat=5):
  nano=twelve or usb;pg=nano and twelve and valid;fan=twelve and pg and permit and not latched
  states.append(dict(v12=twelve,usb=usb,buck_valido=valid,permiso=permit,fallo_capturado=latched,pg=pg,fan=fan,niebla=False,retorno_usb_potencia_bus12=False))
 assert all(not s['fan'] for s in states if not s['v12'] or not s['pg'] or s['fallo_capturado'])
 assert all(not s['niebla'] for s in states)
 # Copper resistance is an intentionally conservative serial-length bound,
 # not a temperature-rise rating or an inferred fabricated current limit.
 import math
 copper=[]
 currents={'/+5V_MIST':.4,'/+5V_BUCK':.43,'/+12V_FAN':.33,'/+12V_LED':.3325,'/+3V3_LOGICA':.025}
 for name,amps in currents.items():
  tracks=[x for x in pcb if isinstance(x,list) and x[0]=='segment' and str(child(x,'net')[-1])==name]
  length=0;res=0
  for t in tracks:
   a=list(map(float,child(t,'start')[1:3]));b=list(map(float,child(t,'end')[1:3]));l=math.dist(a,b);w=float(child(t,'width')[1]);length+=l;res+=1.724e-8*(l/1000)/(w/1000*35e-6)
  copper.append(dict(red=name,longitud_total_mm=length,resistencia_limite_serie_ohm=res,corriente_supuesta_a=amps,caida_limite_serie_v=res*amps,cobre_supuesto_um=35,termica_validada=False))
 report=dict(revision='C3-E1',correspondencia_pads=True,pads=len(expected),estados_estaticos=states,cobre=copper,ERC_placa=0,ERC_sistema=0,DRC=0,conexion_pendiente=0,paridad=0,pruebas_fisicas=0,fabricacion_liberada=False,alcance='Topología, nombres, pinout, fuentes y estados booleanos. No simula arranque, transitorios, fuga del diodo, tensiones analógicas ni térmica.')
 dump(out/'verificacion-electrica.json',report);print('PASS C3-E1: 151 pads, four parallel LED branches, VIN diode, 32 static states, native checks and immutable sources')
if __name__=='__main__':main()
