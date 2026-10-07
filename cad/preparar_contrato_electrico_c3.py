"""External harness contract, native system schematic and human connections."""
import csv,json,copy
from pathlib import Path
from xml.sax.saxutils import escape
from preparar_electronica_c3 import ROOT,EDA,OUT,dump,uid,parse,sexpr,Atom,config

def main():
 c,_,_=config();c['fecha']='2026-10-07'
 c['placa'].update(ruteada=True,DRC_ejecutado=True,ERC_ejecutado=True)
 c['interfaces_arnes']={'H12':{'1':'GND','2':'+12V_PRE_F12'},'HGROVE':{'1':'GND','2':'+5V_MIST','3':'MIST_SIG','4':'NC'}}
 for i in range(1,5):c['interfaces_arnes']['HLED'+str(i)]={'1':'LED_NEG_CONMUTADO','2':'+12V_LED','3':'NC','4':'NC'}
 c['orientacion']='PCB vista de componentes: X a derecha, Y abajo, origen local (0,0); pin 1 definido por coordenadas, no color de cable'
 c['nano_terminales']={name:dict(v,header='JP2',posicion={'pulsador':5,'niebla':6,'luz':7,'permiso_fan':8,'tacometro':10,'pg':11,'pwm':12}.get(name)) for name,v in c['pines'].items() if name!='ajuste'}
 c['nano_terminales']['ajuste']=dict(c['pines']['ajuste'],header='JP1',posicion=4)
 c['nano_terminales'].update(VIN={'header':'JP1','posicion':15},GND={'header':'JP1','posicion':14},rail_3v3={'header':'JP1','posicion':2},VBUS={'header':'JP1','posicion':12,'conexion':'NC'})
 for p in c['nano_terminales'].values():
  p['centro_cad_candidato_mm']=[round(142.72+(p['posicion']-1)*2.54,2) if p['header']=='JP1' else round(178.28-(p['posicion']-1)*2.54,2),61.62 if p['header']=='JP1' else 46.38,24.5]
  p['altura_y_formato_mecanico_medido']=False
 c['interfaces_arnes'].update(HMCU={str(i+1):v for i,v in enumerate(['GND','+3V3_LOGICA','MIST_MANDO','LED_MANDO','FAN_PERMISO','TACH_LOGICA','PG_LOGICA','PWM_MANDO_INVERTIDO'])},HPOWER={'1':'GND','2':'+12V_FAN_PRE_CORTE','3':'+12V_BUCK','4':'+12V_LED'},HCTRL={'1':'GND','2':'VIN_CTRL'},HPOT={'1':'GND','2':'+3V3_LOGICA','3':'AJUSTE'},HBUTTON={'1':'GND','2':'BUTTON_SIGNAL'})
 c['reservas_mantenimiento_mm']={'pares_LED':25,'fan':40,'MCU':25,'pot':25,'alimentacion':30,'GROVE_ORIGINAL':None}
 c['longitudes_corte_liberadas']=False;c['comprobaciones_fisicas']=0
 dump(ROOT/'data/c3-electronica.json',c)
 netlist=json.loads((EDA/'netlist-completa.json').read_text());netlist['redes']=c['redes'];dump(EDA/'netlist-completa.json',netlist)
 dump(EDA/'sistema-c3-e1.kicad_pro',{'meta':{'filename':'sistema-c3-e1.kicad_pro','version':1},'erc':{'erc_exclusions':[],'meta':{'version':0},'rule_severities':{k:'warning' for k in ['single_global_label','four_way_junction','simulation_model_issue','footprint_filter']}}})
 ports=json.loads((EDA/'colocacion.json').read_text())['puertos'];pads=json.loads((EDA/'pads-redes.json').read_text())
 external={}
 board_ids=set(c['referencias_placa'])
 for net in c['redes']:
  for t in net['terminales']:
   component,pin=t.split(':',1)
   if component not in board_ids:external.setdefault(component,{})[pin]=net['nombre']
 for n,p in ports.items():external[n]={str(i+1):v for i,v in enumerate(p['nets'])}
 # Native external schematic: loads and module outputs have real electrical types;
 # fuses, diodes and connectors remain passive, with explicit power flags after
 # series protection elements. Internal PCB circuits are in gtwind-c3-e1.
 syms=[];instances=[];labels=[];wires=[];root=uid('sistema-root')
 def typ(name,pin):
  if name=='ENTRADA12':return 'power_out'
  if name=='MCU':return 'power_out' if pin=='3V3' else 'power_in' if pin in ('VIN','GND') else 'input' if pin in ('D2','D7','D8','A0') else 'output'
  if name.startswith('LED'):return 'power_in' if pin=='+' else 'passive'
  if name=='GROVE':return 'input' if pin=='SIG' else 'power_in'
  if name=='FAN':return 'open_collector' if pin=='3' else 'input' if pin=='4' else 'power_in'
  if name=='JFAN' and pin=='2' or name=='JMIST' and pin=='2':return 'power_out'
  return 'passive'
 for idx,(name,ns) in enumerate(external.items()):
  lib='SYS_'+name;x=50.8+(idx%5)*101.6;y=30.48+(idx//5)*60.96;h=max(12,(len(ns)+1)*2.54)
  symbol=parse(f'(symbol "{lib}" (pin_names (offset 0.5)) (in_bom yes) (on_board no) (property "Reference" "{name}" (at 0 {h/2+2} 0) (effects (font (size 1 1)))) (property "Value" "{name}" (at 0 {-h/2-2} 0) (effects (font (size 1 1)))))')
  symbol.append(parse(f'(symbol "{lib}_0_1" (rectangle (start -12 {h/2}) (end 12 {-h/2}) (stroke (width 0.25) (type default)) (fill (type background))))'))
  block=[Atom('symbol'),lib+'_1_1']
  for j,(pin,net) in enumerate(ns.items(),1):
   yy=(len(ns)-1)*1.27-(j-1)*2.54;xx=x-16.51;wy=y-yy
   block.append(parse(f'(pin {typ(name,pin)} line (at -16.51 {yy} 0) (length 4.51) (name "{pin}" (effects (font (size 0.8 0.8)))) (number "{j}" (effects (font (size 0.8 0.8)))))'))
   wires.append(parse(f'(wire (pts (xy {xx} {wy}) (xy {xx-2.54} {wy})) (stroke (width 0) (type default)) (uuid {uid("sysw:"+name+pin)}))'))
   labels.append(parse(f'(label "{net}" (at {xx-2.54} {wy} 0) (effects (font (size 0.8 0.8)) (justify right bottom)) (uuid {uid("sysl:"+name+pin)}))'))
  symbol.append(block);syms.append(symbol)
  ins=parse(f'(symbol (lib_id "{lib}") (at {x} {y} 0) (unit 1) (in_bom yes) (on_board no) (uuid {uid("sys:"+name)}) (property "Reference" "{name}" (at {x} {y-h/2-2} 0) (effects (font (size 1 1)))) (property "Value" "{name}" (at {x} {y+h/2+2} 0) (effects (font (size 1 1)))) (instances (project "sistema-c3-e1" (path "/{root}" (reference "{name}") (unit 1)))))')
  for j in range(1,len(ns)+1):ins.append(parse(f'(pin "{j}" (uuid {uid("syspin:"+name+str(j))}))'))
  instances.append(ins)
 flag=parse('(symbol "SYS_FLAG" (pin_names (offset 0)) (in_bom no) (on_board no) (property "Reference" "#FLG" (at 0 3 0) (effects (font (size 1 1)))) (property "Value" "PWR_FLAG" (at 0 -3 0) (effects (font (size 1 1)))) (symbol "SYS_FLAG_0_1" (polyline (pts (xy -1 0) (xy 0 2) (xy 1 0)) (stroke (width 0.2) (type default)) (fill (type none)))) (symbol "SYS_FLAG_1_1" (pin power_out line (at 0 0 90) (length 0) (name "PWR" (effects (font (size 1 1)))) (number "1" (effects (font (size 1 1)))))))');syms.append(flag)
 for i,n in enumerate(['+12V_LED','VIN_CTRL']):
  x=50.8+i*101.6;y=457.2;ref='#FLG'+str(i+1)
  instances.append(parse(f'(symbol (lib_id "SYS_FLAG") (at {x} {y} 0) (unit 1) (in_bom no) (on_board no) (uuid {uid("sysflag:"+n)}) (property "Reference" "{ref}" (at {x} {y-3} 0) (effects (font (size 1 1)) hide)) (property "Value" "Supply after fuse/diode" (at {x} {y+3} 0) (effects (font (size 1 1)))) (instances (project "sistema-c3-e1" (path "/{root}" (reference "{ref}") (unit 1)))))'))
  labels.append(parse(f'(label "{n}" (at {x} {y} 0) (effects (font (size 1 1)) (justify right bottom)) (uuid {uid("sysflagl:"+n)}))'))
 sch=parse(f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {root}) (paper "User" 510 530) (title_block (title "GTWIND - Sistema y arnes") (date "2026-10-07") (rev "C3-E1") (company "GTWIND")) (lib_symbols))');sch[-1].extend(syms);sch.extend(wires+labels+instances)
 for sy in syms:sy[1]='GTWIND_SYS:'+str(sy[1])
 for ins in instances:
  for item in ins:
   if isinstance(item,list) and item[0]=='lib_id':item[1]='GTWIND_SYS:'+str(item[1])
 lib=[Atom('kicad_symbol_lib'),[Atom('version'),20250114],[Atom('generator'),'kicad_symbol_editor']]
 for sy in syms:
  v=copy.deepcopy(sy);v[1]=str(v[1]).split(':')[-1];lib.append(v)
 (EDA/'GTWIND_SYS.kicad_sym').write_text(sexpr(lib)+'\n')
 table='(sym_lib_table (lib (name \"GTWIND_C3\") (type \"KiCad\") (uri \"${KIPRJMOD}/GTWIND_C3.kicad_sym\") (options \"\") (descr \"PCB\")) (lib (name \"GTWIND_SYS\") (type \"KiCad\") (uri \"${KIPRJMOD}/GTWIND_SYS.kicad_sym\") (options \"\") (descr \"External system\")))'
 (EDA/'sym-lib-table').write_text(table+'\n')
 (EDA/'sistema-c3-e1.kicad_sch').write_text(sexpr(sch)+'\n')
 with (OUT/'conexiones-placa.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['grupo','referencia_KiCad','pad','red','X_local_mm','Y_local_mm','correspondencia'])
  mappings={'JMCU':['MCU:GND','MCU:3V3','MCU:D3','MCU:D4','MCU:D5','MCU:D7','MCU:D8','MCU:D9'],'JFAN':['FAN:1','FAN:2','FAN:3','FAN:4'],'JMIST':['GROVE:GND','GROVE:VCC','GROVE:SIG'],'JPOWER':['ENTRADA12:-','FFAN:salida','FBUCK:salida','FLED:salida'],'JLEDPCB':['HLEDSTAR:2','HLEDSTAR:1']}
  for n,p in ports.items():
   for i,net in enumerate(p['nets'],1):
    pad=next(z for z in pads if z['id']==n and z['pad']==i);w.writerow([n,p['ref'],i,net,*pad['xy_mm'],mappings[n][i-1]])
 with (OUT/'conexiones-sistema.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['red','terminales'])
  for n in c['redes']:w.writerow([n['nombre'],' | '.join(n['terminales'])])
 with (OUT/'componentes.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['id','referencia_placa','referencia','cantidad','especificacion','fuente'])
  for p in c['componentes']:w.writerow([p['id'],c['referencias_placa'].get(p['id'],''),p.get('referencia'),p['cantidad'],p['especificacion'],p.get('fuente')])
 print('Native system schematic and two physical/electrical connection maps generated')
if __name__=='__main__':main()
