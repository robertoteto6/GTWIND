"""C3-E1: reproducible native schematic, placed PCB and electrical contracts.

E6 is an immutable reference; this script never calls its main()/board().
"""
import copy,csv,hashlib,json,math,os,shutil,subprocess,uuid
from pathlib import Path
from preparar_placa_arnes_c2 import Atom,parse,sexpr,child,bounds,intersects
ROOT=Path(__file__).resolve().parents[1]
EDA=ROOT/'electronica/c3-e1'
OUT=ROOT/'outputs/c3-electronica-20261006'
NS=uuid.UUID('c3e10000-0000-4000-8000-000000000001')
def uid(s):return str(uuid.uuid5(NS,s))
def dump(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def part(ref,kind,value,pinmap,at):return dict(id=ref,kind=kind,value=value,pinmap=pinmap,at=at)
def config():
    c=copy.deepcopy(json.loads((ROOT/'data/c2-placa-arnes.json').read_text()))
    old=json.loads((ROOT/'electronica/c2-e6/colocacion.json').read_text())
    c.update(revision='C3-E1',fecha='2026-10-06',base_electrica='C2-E6',base_mecanica='C3-M10',
        salida=str(OUT.relative_to(ROOT)),firmware='firmware/gtwind_c3_e1/gtwind_c3_e1.ino',
        alcance='Nano ESP32 desmontable, una fuente 12 V, lógica 3,3 V, interfaces 5 V, arnés y PCB digitales')
    # Complete external netlist is retained; board-only nets are derived below.
    nets={n['nombre']:n['terminales'] for n in c['redes']}
    nets['+3V3_LOGICA']=nets.pop('+5V_LOGICA')
    for n,ts in nets.items():
        nets[n]=[t.replace('UNO:5V','MCU:3V3').replace('UNO:','MCU:').replace('POT:extremo_5V','POT:extremo_3V3').replace('USUPUSB:','USUP3V3:').replace('PS12:','ENTRADA12:') for t in ts]
    nets['LED_MANDO'].remove('RG:1');nets['LED_MANDO']+=['BUFLED:2','RLEDIN:1']
    nets['LED_BUFFER']=['BUFLED:4','RG:1']
    nets['+5V_BUCK']+=['BUFLED:5','CLED:1']
    nets['GND']+=['BUFLED:1','BUFLED:3','CLED:2','RLEDIN:2','R3L:2']
    nets['+3V3_LOGICA'].remove('USUP3V3:5');nets['+3V3_LOGICA']+=['R3H:1']
    nets['SENSE_3V3']=['R3H:2','R3L:1','USUP3V3:5']
    nets['+12V_FUSIBLE']+=['FCTRL:entrada']
    nets['+12V_CTRL']=['FCTRL:salida','DCTRL:A']
    nets['VIN_CTRL']=['DCTRL:K','MCU:VIN']
    nets['+12V_LED'].remove('LED:+');nets['LED_NEG_CONMUTADO'].remove('LED:-')
    for i in range(1,5):
        nets['+12V_LED'] += [f'LED{i}:+',f'HLED{i}:2']
        nets['LED_NEG_CONMUTADO'] += [f'LED{i}:-',f'HLED{i}:1']
    c['redes']=[dict(nombre=n,terminales=[t.replace('J12:','H12:').replace('J5:','HGROVE:').replace('JLED:','HLEDSTAR:') for t in ts]) for n,ts in nets.items()]
    c['terminales_nc']=[t.replace('USUPUSB:','USUP3V3:') for t in c['terminales_nc']]
    for p in c['componentes']:
        if p['id']=='USUPUSB':p.update(id='USUP3V3',referencia='TI TPS3808G01DBVR',especificacion='VDD/MR desde 3,3 V Nano; divisor 64,9k/10k 0,1 %; CT abierto')
        if p['id']=='BUFMIST':p.update(referencia='TI SN74AHCT1G125DBVR',especificacion='VCC +5V_MIST; A a 3,3 V, VIH mínimo 2 V; OE a GND; SIG con pull-down',fuente='https://www.ti.com/lit/ds/symlink/sn74ahct1g125.pdf')
        if p['id'] in ('UNO','MCU'):p.update(id='MCU',referencia='Arduino Nano ESP32 ABX00083',especificacion='Desmontable; VIN 12 V protegido; GPIO 3,3 V; VBUS no conectado a cargas',fuente='https://docs.arduino.cc/resources/datasheets/ABX00083-datasheet.pdf')
        if p['id']=='USB':p.update(nombre='USB de servicio',especificacion='USB-C Nano ESP32 para programación; banco N16R8 por su USB propio',fuente=None)
        if p['id']=='HFS':p.update(cantidad=5,especificacion='Cinco portafusibles 2AG: F12/FFAN/FLED/FBUCK/FCTRL, transición AWG16 a AWG22 pendiente')
        if p['id']=='ISOPWM':p['especificacion']='ISO7710D: VCC1 3,3 V Nano, VCC2 +5V_BUCK; GND comunes, sin aislamiento de sistema'
        if p['id'] in ('RPWMIN','RPG'):p['especificacion']=p['especificacion'].replace('+5V_LOGICA','+3V3_LOGICA')
        if p['id']=='USUP':p['especificacion']='VDD/MR 3,3 V Nano; SENSE divisor 100k/10k desde buck 5 V; CT abierto'
        if p['id'] in ('UBUF','UAND'):p['especificacion']=p['especificacion'].replace('alimentación USB','alimentación 3,3 V Nano')
        if p['id']=='QPWM':p['especificacion']='AO3400A SOT23: pin 1 G, 2 S/GND, 3 D/PWM_FAN; inversor de drenador abierto'
        if p['id']=='ACR':p['especificacion']='Vidrio transparente nominal 3 mm; tres paneles C3-M10 conservados, dimensiones en catálogo M10'
        if p['id']=='PRINT':p['especificacion']='Catálogo C3-M11; impresión sin liberar'
        if p['id']=='TUBE':p['especificacion']='Cinco ramales y alimentación común 6/4 mm; recorridos M10 conservados'
        if p['id']=='LED':p['especificacion']='Cuatro cortes nominales de 87,5 mm en paralelo, 350 mm instalados; mando común'
        if p['id']=='PBOARD':p['especificacion']='PCB C3-E1 85×30×1,6 mm, dos caras; diseño digital con validación nativa'
    c['componentes'] += [dict(id=i,nombre=i,referencia=r,cantidad=1,unidad='ud',especificacion=s,precio_unitario_eur=None,fuente=f,estado='Candidato digital C3-E1') for i,r,s,f in [
      ('DCTRL','Vishay 1N5819-E3/54','Diodo Schottky serie externo a PCB: A desde FCTRL, K (banda) hacia VIN; evita retorno USB hacia cargas 12 V','https://www.vishay.com/docs/88525/1n5817.pdf'),
      ('BUFLED','TI SN74AHCT1G125DBVR','Gate QLED a 5 V desde mando 3,3 V; OE a GND','https://www.ti.com/lit/ds/symlink/sn74ahct1g125.pdf'),
      ('CLED',None,'100 nF X7R ≥10 V junto a BUFLED',None),('RLEDIN',None,'10 kΩ de mando luz a GND',None),
      ('R3H',None,'64,9 kΩ, 0,1 %, divisor superior de 3,3 V',None),('R3L',None,'10 kΩ, 0,1 %, divisor inferior de 3,3 V',None),
      ('FCTRL','Littelfuse 0229001.MXP','2AG lento 1 A candidato para Nano; arranque real pendiente','https://www.littelfuse.com/assetdocs/littelfuse-fuse-229-230-datasheet?assetguid=4dc83e9a-53ad-466b-a4c5-6d892a1e349b')]]
    c['perfiles']={'nano':dict(fqbn='esp32:esp32:nano_nora:PinNumbers=byGPIONumber',flash_mb=16,psram_mb=8,alimentacion='F12 -> FCTRL -> DCTRL -> VIN 12 V'),
      'n16r8':dict(fqbn='esp32:esp32:esp32s3:FlashSize=16M,PSRAM=opi,PartitionScheme=app3M_fat9M_16MB,FlashMode=qio,CDCOnBoot=cdc',flash_mb=16,psram_mb=8,alimentacion='USB propio en banco; no conectar VIN ni +12V_CTRL; solo GND/3V3/señales',modelo_carrier_identificado=False)}
    c['pines']={name:dict(gpio=g,etiqueta_nano=d) for name,g,d in [('pulsador',5,'D2'),('niebla',6,'D3'),('luz',7,'D4'),('permiso_fan',8,'D5'),('tacometro',10,'D7'),('pg',17,'D8'),('pwm',18,'D9'),('ajuste',1,'A0')]}
    c['alimentacion']={'fuente_externa':'12 V único; candidata GST25E12-P1J','nano':'F12 -> FCTRL -> DCTRL A/K -> VIN; regulación 3,3 V nativa Nano',
      'mist':'FBUCK -> TSR 1-2450 -> TPS2553DBVR-1 -> Grove original','vbus_conectado_a_cargas':False,'masa_comun':True,
      'proteccion_inversion_polaridad_diseniada':False,'usb_vin':'D2 Nano permite USB -> VIN; DCTRL externo en serie con FCTRL impide retorno de VIN al bus 12 V. VBUS sin cargas. N16R8: USB propio, sin 12 V/VIN.'}
    c['supervision']={'buck_divisor_ohm':[100000,10000],'logic_divisor_ohm':[64900,10000],'sense_nominal_v':.405,
      'umbral_nominal_buck_v':4.455,'umbral_nominal_3v3_v':3.03345,'PG_pin_gpio':17,'corte':'Drenadores abiertos juntos PG_RAW, pull-up 3,3 V, Schmitt UBUF, AND permiso para QEN/QFAN',
      'captura':'ISR GPIO, latch RAM y portMUX común ISR/main; no reinicio automático','brownout_validado':False,'enclavamiento_hardware':False}
    c['tacometro']['tension_logica_estudiada_v']=[3.0,3.6]
    c['tacometro']['circuito']='Divisor 33k/18k existente a Schmitt SN74LVC2G17 alimentado a 3,3 V, entrada tolerante 5,5 V; sin 5 V hacia GPIO'
    c['base_mecanica']='C3-M10';c['geometria_base']='C3-M10'
    c['placa']={'tamano_mm':[85,30],'espesor_mm':1.6,'origen_mundo_mm':[124,10,13],'capas_cobre':2,'ruteada':False,'DRC_ejecutado':False,'fabricacion_liberada':False,'gerber':False}
    c['controles_abiertos']=['Medidas y longitud del cable original Grove','Componentes, transitorios, arranque, térmica y fusibles reales','Polaridad entrada y sobretensión de buck sin protección adicional','Ventilación y sellado del depósito; aerosol sin ensayos','Placa N16R8 de banco sin carrier identificado; conexiones por GPIO requieren contrastar etiquetas']
    for p in c['componentes']:p['precio_unitario_eur']=None;p['observacion_precio']=None
    c['precios']={'moneda':'EUR','total_vitrina_eur':None,'criterio':'Referencias y cantidades C3; sin cotización vigente ni total cerrado'}
    c['niebla_habilitada']=False;c['wifi_habilitado']=False;c['bluetooth_habilitado']=False
    c['fuentes_inmutables']=[dict(ruta=str(p.relative_to(ROOT)),sha256=sha(p)) for p in [ROOT/'data/c2-placa-arnes.json',ROOT/'electronica/c2-e6/gtwind-c2-e6.kicad_pcb',ROOT/'data/c3-integracion.json',ROOT/'outputs/c3-integracion-20261006/catalogo.json',ROOT/'outputs/c3-integracion-20261006/3d/vitrina-ensamblada.glb']]
    placements=copy.deepcopy(old['componentes'])
    for p in placements:
        p['id']=p.pop('ref');p.pop('courtyard',None);p['pinmap']={int(k):v for k,v in p['pinmap'].items()}
        if p['id']=='USUPUSB':p.update(id='USUP3V3',value='TPS3808G01DBVR')
        if p['id']=='BUFMIST':p['value']='SN74AHCT1G125DBVR'
        if p['id']=='RGATE':p['at']=[5.5,7.1]  # Clear the H1 M3 head courtyard.
    placements += [part('BUFLED','SOT-23-5','SN74AHCT1G125DBVR',{i:str(i) for i in range(1,6)},[21,5]),
      part('CLED','C-0805','100n',{1:'1',2:'2'},[21,8]),part('RLEDIN','R-0805','10k',{1:'1',2:'2'},[21,2]),
      part('R3H','R-0805','64k9 0.1%',{1:'1',2:'2'},[47,11]),part('R3L','R-0805','10k 0.1%',{1:'1',2:'2'},[47,14])]
    prefixes={};refmap={}
    for p in placements:
        prefix='R' if p['kind']=='R-0805' else 'C' if p['kind']=='C-0805' else 'Q' if p['kind'] in ('SOT-23','TO-220') else 'U'
        prefixes[prefix]=prefixes.get(prefix,0)+1;p['ref']=prefix+str(prefixes[prefix]);refmap[p['id']]=p['ref']
    ports=copy.deepcopy(old['puertos']);ports['JMCU']['nets'][1]='+3V3_LOGICA'
    for i,(n,p) in enumerate(ports.items(),1):p.update(id=n,ref='J'+str(i));refmap[n]=p['ref']
    c['referencias_placa']=refmap
    return c,placements,ports


def footprint(kind):
    return parse((ROOT/'outputs/c2-placa-arnes-20261003/fuentes'/f'{kind}.kicad_mod').read_text())


def add_missing_courtyards(pcb):
    def get(o,k):return next((x for x in o if isinstance(x,list) and x[0]==k),None)
    for f in pcb:
        if not isinstance(f,list) or f[0]!='footprint':continue
        if any(isinstance(x,list) and get(x,'layer') and str(get(x,'layer')[1])=='F.CrtYd' for x in f):continue
        kind=str(f[1]).split(':')[-1];ps=[x for x in f if isinstance(x,list) and x[0]=='pad'];xs=[];ys=[];gap=1.35 if kind=='MountingHole' else .25
        for p in ps:
            at=get(p,'at');size=get(p,'size');x,y=map(float,at[1:3]);sx,sy=map(float,size[1:3]);xs.extend((x-sx/2-gap,x+sx/2+gap));ys.extend((y-sy/2-gap,y+sy/2+gap))
        f.append(parse(f'(fp_rect (start {min(xs)} {min(ys)}) (end {max(xs)} {max(ys)}) (stroke (width 0.05) (type solid)) (layer "F.CrtYd") (uuid {uid("court:"+str(f[1])+str(get(f,"at")))}))'))
    return pcb


def make_board(c,placements,ports):
    term={t:n['nombre'] for n in c['redes'] for t in n['terminales']};nc=set(c['terminales_nc'])
    nets=sorted({term[f"{p['id']}:{v}"] for p in placements for v in p['pinmap'].values() if f"{p['id']}:{v}" in term}|{n for p in ports.values() for n in p['nets']})
    ids={n:i+1 for i,n in enumerate(nets)}
    pcb=parse('(kicad_pcb (version 20221018) (generator pcbnew) (general (thickness 1.6)) (paper "A4") (layers (0 "F.Cu" signal) (31 "B.Cu" signal) (34 "B.Paste" user) (35 "F.Paste" user) (36 "B.SilkS" user "B.Silkscreen") (37 "F.SilkS" user "F.Silkscreen") (38 "B.Mask" user) (39 "F.Mask" user) (44 "Edge.Cuts" user) (46 "B.CrtYd" user "B.Courtyard") (47 "F.CrtYd" user "F.Courtyard") (48 "B.Fab" user) (49 "F.Fab" user)) (setup (pad_to_mask_clearance 0)) (net 0 ""))')
    pcb += [[Atom('net'),i,'/'+n] for n,i in ids.items()]
    allpads=[];occupied=[]
    for p in placements:
        fp=footprint(p['kind']);fp[0]=Atom('footprint');fp[1]='GTWIND_C3:'+p['kind'];fp[:]=[x for x in fp if not isinstance(x,list) or x[0] not in ['tedit','model']]
        fp.insert(2,[Atom('at'),100+p['at'][0],100+p['at'][1]])
        fp.insert(3,parse(f'(property "GTWIND_ID" "{p["id"]}" (at 0 0) (layer "F.Fab") (effects (font (size 1 1)) hide))'))
        fp.insert(3,[Atom('tstamp'),Atom(uid(p['ref']))]);fp.insert(4,[Atom('path'),'/'+uid('root')+'/'+uid('sch:'+p['ref'])])
        for x in fp:
            if not isinstance(x,list):continue
            if x[0]=='fp_line':
                width=child(x,'width')[1];x.remove(child(x,'width'));x.append([Atom('stroke'),[Atom('width'),width],[Atom('type'),Atom('solid')]])
            if x[0]=='fp_text' and x[1] in ['reference','value']:
                x[2]=p['ref'] if x[1]=='reference' else p['value'];child(x,'layer')[1]='F.Fab'
            if x[0]=='pad':
                num=int(x[1]);logical=f"{p['id']}:{p['pinmap'][num]}";assert logical in term or logical in nc,logical
                n=term.get(logical)
                if n:x.append([Atom('net'),ids[n],'/'+n])
                else:x.append([Atom('pinfunction'),'NC']);x.append([Atom('pintype'),'no_connect'])
                at=child(x,'at');sz=child(x,'size');rot=float(at[3]) if len(at)>3 else 0
                size=list(map(float,sz[1:3]));size=size[::-1] if rot in (90,270) else size
                allpads.append(dict(ref=p['ref'],id=p['id'],pad=num,terminal=logical,net=n,net_id=ids.get(n,0),
                  xy_mm=[p['at'][0]+float(at[1]),p['at'][1]+float(at[2])],size_mm=size,through=x[2]=='thru_hole'))
        pcb.append(fp)
        b=bounds(footprint(p['kind']));p['courtyard']=[b[0]+p['at'][0],b[1]+p['at'][1],b[2]+p['at'][0],b[3]+p['at'][1]]
        assert not any(intersects(p['courtyard'],z,.05) for z in occupied),p
        occupied.append(p['courtyard'])
    for name,p in ports.items():
        fp=parse(f'(footprint "GTWIND_C3:WirePads_{len(p["nets"])}{"V" if p["vertical"] and len(p["nets"])==4 else ""}" (layer "F.Cu") (at {100+p["at"][0]} {100+p["at"][1]}) (tstamp {uid(p["ref"])}) (path "/{uid("root")}/{uid("sch:"+p["ref"])}") (fp_text reference "{p["ref"]}" (at 0 -2) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12)))))')
        fp.append(parse(f'(property "GTWIND_ID" "{name}" (at 0 0) (layer "F.Fab") (effects (font (size 1 1)) hide))'))
        for i,n in enumerate(p['nets']):
            x,y=(0,i*2.54) if p['vertical'] else (i*2.54,0)
            fp.append(parse(f'(pad "{i+1}" thru_hole circle (at {x} {y}) (size 1.8 1.8) (drill 1) (layers "*.Cu" "*.Mask") (net {ids[n]} "/{n}"))'))
            allpads.append(dict(ref=p['ref'],id=name,pad=i+1,terminal=f'{name}:{i+1}',net=n,net_id=ids[n],xy_mm=[p['at'][0]+x,p['at'][1]+y],size_mm=[1.8,1.8],through=True))
        pcb.append(fp)
    for i,(x,y) in enumerate([(3,3),(3,27),(77,3),(77,27)],1):
        pcb.append(parse(f'(footprint "GTWIND_C3:MountingHole" (layer "F.Cu") (at {100+x} {100+y}) (tstamp {uid("H"+str(i))}) (attr exclude_from_pos_files exclude_from_bom board_only) (fp_text reference "H{i}" (at 0 -2) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12)))) (pad "" np_thru_hole circle (at 0 0) (size 3.2 3.2) (drill 3.2) (layers "*.Cu" "*.Mask")))'))
    for a,b in [([0,0],[85,0]),([85,0],[85,30]),([85,30],[0,30]),([0,30],[0,0])]:
        pcb.append(parse(f'(gr_line (start {100+a[0]} {100+a[1]}) (end {100+b[0]} {100+b[1]}) (stroke (width 0.05) (type solid)) (layer "Edge.Cuts"))'))
    add_missing_courtyards(pcb)
    (EDA/'gtwind-c3-e1.kicad_pcb').write_text(sexpr(pcb)+'\n')
    dump(EDA/'pads-redes.json',allpads);dump(EDA/'colocacion.json',dict(tamano_mm=[85,30],componentes=placements,puertos=ports,agujeros_montaje_mm=[[3,3],[3,27],[77,3],[77,27]],ruteada=False))
    dump(EDA/'netlist-completa.json',dict(revision='C3-E1',redes=c['redes'],terminales_nc=c['terminales_nc'],pads=allpads))
    return allpads


def pin_type(p,num):
    id=p['id'];n=int(num)
    if p['kind'] in ['R-0805','C-0805','SOT-23','TO-220']:return 'passive'
    if id=='DCDC':return {1:'power_in',2:'power_in',3:'power_out'}[n]
    if id in ['USUP','USUP3V3']:return {1:'open_collector',2:'power_in',3:'input',4:'passive',5:'input',6:'power_in'}[n]
    if id in ['BUFMIST','BUFLED','UAND']:return {1:'input',2:'input',3:'power_in',4:'output',5:'power_in'}[n]
    if id=='UBUF':return {1:'input',2:'power_in',3:'input',4:'output',5:'power_in',6:'output'}[n]
    if id=='ISOPWM':return {1:'power_in',2:'input',3:'input',4:'power_in',5:'power_in',6:'output',7:'passive',8:'power_in'}[n]
    if id=='UMIST':return {1:'power_in',2:'power_in',3:'input',4:'open_collector',5:'passive',6:'power_out'}[n]
    return 'passive'


def make_schematic(c,placements,ports,pads):
    root=uid('root');symbols=[];instances=[];labels=[];connections=[]
    ps=placements+[dict(id=n,ref=p['ref'],value=n,kind='WirePads_'+str(len(p['nets']))+('V' if p['vertical'] and len(p['nets'])==4 else ''),pinmap={i+1:str(i+1) for i in range(len(p['nets']))}) for n,p in ports.items()]
    for i,p in enumerate(ps):
        npins=len(p['pinmap']);name=p['ref'];libid='GTWIND_C3:'+name;h=max(10,(npins+1)*2.54)
        sy=parse(f'(symbol "{libid}" (pin_names (offset 0.5)) (in_bom yes) (on_board yes) (property "Reference" "{name}" (at 0 {h/2+2} 0) (effects (font (size 1 1)))) (property "Value" "{p["value"]}" (at 0 {-h/2-2} 0) (effects (font (size 1 1)))) (property "Footprint" "GTWIND_C3:{p["kind"]}" (at 0 0 0) (effects (font (size 1 1)) hide)))')
        sy.append(parse(f'(symbol "{name}_0_1" (rectangle (start -6 {h/2}) (end 6 {-h/2}) (stroke (width 0.254) (type default)) (fill (type background))))'))
        pinblock=[Atom('symbol'),name+'_1_1']
        x=50.8+(i%5)*55.88;y=30.48+(i//5)*40.64
        for num,logical in sorted(p['pinmap'].items()):
            yy=(npins-1)*1.27-(int(num)-1)*2.54
            typ=pin_type(p,num);pinblock.append(parse(f'(pin {typ} line (at -10.16 {yy} 0) (length 3.81) (name "{logical}" (effects (font (size 0.8 0.8)))) (number "{num}" (effects (font (size 0.8 0.8)))))'))
            pad=next(v for v in pads if v['ref']==name and v['pad']==int(num));wx=x-10.16;wy=y-yy
            if pad['net']:
                # A short wire connects the pin to a net label; never just place
                # text near a pin. Unique UUIDs make native parity reproducible.
                connections.append(parse(f'(wire (pts (xy {wx} {wy}) (xy {wx-2.54} {wy})) (stroke (width 0) (type default)) (uuid {uid("wire:"+name+":"+str(num))}))'))
                labels.append(parse(f'(label "{pad["net"]}" (at {wx-2.54} {wy} 0) (effects (font (size 0.8 0.8)) (justify right bottom)) (uuid {uid("label:"+name+":"+str(num))}))'))
            else:connections.append(parse(f'(no_connect (at {wx} {wy}) (uuid {uid("nc:"+name+":"+str(num))}))'))
        sy.append(pinblock);symbols.append(sy)
        instance=parse(f'(symbol (lib_id "{libid}") (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {uid("sch:"+name)}) (property "Reference" "{name}" (at {x} {y-h/2-2} 0) (effects (font (size 1 1)))) (property "Value" "{p["value"]}" (at {x} {y+h/2+2} 0) (effects (font (size 0.8 0.8)))) (property "Footprint" "GTWIND_C3:{p["kind"]}" (at {x} {y} 0) (effects (font (size 1 1)) hide)) (property "GTWIND_ID" "{p["id"]}" (at {x} {y} 0) (effects (font (size 1 1)) hide)) (instances (project "gtwind-c3-e1" (path "/{root}" (reference "{name}") (unit 1)))))')
        for num in p['pinmap']:instance.append(parse(f'(pin "{num}" (uuid {uid("pin:"+name+":"+str(num))}))'))
        instances.append(instance)
    # Board inputs supplied by the harness/Nano: power flags specify sources,
    # not arbitrary suppression of ERC on output or signal pins.
    flag=parse('(symbol "GTWIND_C3:PWR_FLAG" (pin_names (offset 0)) (in_bom no) (on_board no) (property "Reference" "#FLG" (at 0 3 0) (effects (font (size 1 1)))) (property "Value" "PWR_FLAG" (at 0 -3 0) (effects (font (size 1 1)))) (symbol "PWR_FLAG_0_1" (polyline (pts (xy -1 0) (xy 0 2) (xy 1 0)) (stroke (width 0.2) (type default)) (fill (type none)))) (symbol "PWR_FLAG_1_1" (pin power_out line (at 0 0 90) (length 0) (name "pwr" (effects (font (size 1 1)))) (number "1" (effects (font (size 1 1)))))))')
    symbols.append(flag)
    for i,n in enumerate(['GND','+3V3_LOGICA','+12V_FAN_PRE_CORTE','+12V_BUCK','+12V_LED']):
        x=45.72+i*55.88;y=457.2;ref='#FLG'+str(i+1)
        instances.append(parse(f'(symbol (lib_id "GTWIND_C3:PWR_FLAG") (at {x} {y} 0) (unit 1) (in_bom no) (on_board no) (uuid {uid(ref)}) (property "Reference" "{ref}" (at {x} {y-3} 0) (effects (font (size 1 1)) hide)) (property "Value" "External supply" (at {x} {y+3} 0) (effects (font (size 1 1)))) (instances (project "gtwind-c3-e1" (path "/{root}" (reference "{ref}") (unit 1)))))'))
        labels.append(parse(f'(label "{n}" (at {x} {y} 0) (effects (font (size 1 1)) (justify right bottom)) (uuid {uid("flag-label:"+n)}))'))
    sch=parse(f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {root}) (paper "User" 330 530) (title_block (title "GTWIND - Placa de interfaces") (date "2026-10-07") (rev "C3-E1") (company "GTWIND")) (lib_symbols))')
    child(sch,'lib_symbols').extend(symbols);sch.extend(connections+labels+instances)
    (EDA/'gtwind-c3-e1.kicad_sch').write_text(sexpr(sch)+'\n')
    lib=[Atom('kicad_symbol_lib'),[Atom('version'),20250114],[Atom('generator'),'kicad_symbol_editor']]
    for s in symbols:
        local=copy.deepcopy(s);local[1]=local[1].split(':')[-1];lib.append(local)
    (EDA/'GTWIND_C3.kicad_sym').write_text(sexpr(lib)+'\n')
    (EDA/'sym-lib-table').write_text('(sym_lib_table (lib (name "GTWIND_C3") (type "KiCad") (uri "${KIPRJMOD}/GTWIND_C3.kicad_sym") (options "") (descr "Local verified-pin symbols")))\n')
    (EDA/'fp-lib-table').write_text('(fp_lib_table (lib (name "GTWIND_C3") (type "KiCad") (uri "${KIPRJMOD}/GTWIND_C3.pretty") (options "") (descr "Local footprints from preserved E6 source")))\n')
    libdir=EDA/'GTWIND_C3.pretty';libdir.mkdir(exist_ok=True)
    for p in placements:
        fp=footprint(p['kind']);(libdir/(p['kind']+'.kicad_mod')).write_text(sexpr(fp)+'\n')
    for fp in parse((EDA/'gtwind-c3-e1.kicad_pcb').read_text()):
        if isinstance(fp,list) and fp[0]=='footprint' and 'WirePads_' in fp[1]:
            local=copy.deepcopy(fp);local[1]=local[1].split(':')[-1]
            local[:]=[z for z in local if not isinstance(z,list) or z[0] not in ('at','path','tstamp')]
            for z in local:
                if isinstance(z,list) and z[0]=='pad':z[:]=[q for q in z if not isinstance(q,list) or q[0]!='net']
            (libdir/(local[1]+'.kicad_mod')).write_text(sexpr(local)+'\n')
    project={'meta':{'filename':'gtwind-c3-e1.kicad_pro','version':1},'board':{'design_settings':{'defaults':{'copper_line_width':.18},'rules':{'min_clearance':.15,'min_track_width':.18,'min_via_diameter':.6,'min_through_hole_diameter':.3,'min_hole_clearance':.15,'min_copper_edge_clearance':.25}}},'net_settings':{'classes':[{'name':'Default','clearance':.15,'track_width':.18,'via_diameter':.6,'via_drill':.3,'microvia_diameter':.3,'microvia_drill':.1,'diff_pair_width':.18,'diff_pair_gap':.15,'diff_pair_via_gap':.25}],'meta':{'version':3}},'schematic':{'erc':{'erc_exclusions':[]}}}
    project['erc']={'erc_exclusions':[],'meta':{'version':0},'rule_severities':{k:'warning' for k in ['single_global_label','four_way_junction','simulation_model_issue','footprint_filter']}}
    project['board']['design_settings']['rule_severities']={k:'warning' for k in ['missing_courtyard','track_not_centered_on_via','tuning_profile_track_geometries','footprint_filters_mismatch','footprint_type_mismatch']}
    dump(EDA/'gtwind-c3-e1.kicad_pro',project)
    (EDA/'gtwind-c3-e1.kicad_dru').write_text('(version 1)\n(rule "C3 minimum clearance" (constraint clearance (min 0.15mm)))\n(rule "C3 edge clearance" (constraint edge_clearance (min 0.25mm)))\n')


def main():
    EDA.mkdir(parents=True,exist_ok=True);OUT.mkdir(parents=True,exist_ok=True)
    c,ps,ports=config();pads=make_board(c,ps,ports);make_schematic(c,ps,ports,pads)
    dump(ROOT/'data/c3-electronica.json',c)
    with (OUT/'componentes.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['id','referencia_placa','referencia','cantidad','especificacion','fuente'])
        for p in c['componentes']:w.writerow([p['id'],c['referencias_placa'].get(p['id'],''),p.get('referencia'),p['cantidad'],p['especificacion'],p.get('fuente')])
    print(json.dumps(dict(revision=c['revision'],componentes_placa=len(ps),pads=len(pads),fuentes_conservadas=True)))
if __name__=='__main__':main()
