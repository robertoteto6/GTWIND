"""E6: reviewable PCB placement/netlist, harness plan and independently compiled control.

No tracks/Gerber are produced. Requires only standard Python plus downloaded
KiCad footprints. Mechanical mesh verification is in verificar_espacio_e6.py.
"""
import copy
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/c2-placa-arnes-20261003'
EDA=ROOT/'electronica/c2-e6'
W,H=85,30


def dump(p,o): p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()


class Atom(str): pass


def parse(s):
    tokens=re.findall(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+',s)
    stack=[]; root=None
    for t in tokens:
        if t=='(':
            node=[]
            if stack: stack[-1].append(node)
            else:
                assert root is None
                root=node
            stack.append(node)
        elif t==')':
            assert stack
            stack.pop()
        else:
            assert stack
            stack[-1].append(json.loads(t) if t.startswith('"') else Atom(t))
    assert not stack
    return root


def sexpr(o):
    if isinstance(o,list): return '('+' '.join(sexpr(x) for x in o)+')'
    if isinstance(o,Atom): return str(o)
    if isinstance(o,str): return json.dumps(o,ensure_ascii=False)
    return str(o)


def child(o,key): return next(x for x in o if isinstance(x,list) and x[0]==key)


def config():
    c=copy.deepcopy(json.loads((ROOT/'data/c2-supervision.json').read_text()))
    c.update(revision='C2-E6',fecha='2026-10-04',base_electrica='C2-E5',salida=str(OUT.relative_to(ROOT)),
        firmware='firmware/gtwind_c2_e6/gtwind_c2_e6.ino',
        alcance='Supervisión buck/USB, captura PG por interrupción y anteproyecto de placa/arnés')
    source='https://www.ti.com/lit/ds/symlink/tps3808.pdf'
    c['componentes'] += [
        dict(id='USUPUSB',nombre='Supervisor USB',cantidad=1,unidad='ud',referencia='TI TPS3808G50DBVR',
             especificacion='SENSE/VDD USB; /RESET unido a PG_RAW; /MR VDD; CT abierto',fuente=source,
             precio_unitario_eur=None,observacion_precio=None,estado='Candidato E6; sin montaje'),
        dict(id='CUSB',nombre='Desacoplo supervisor USB',cantidad=1,unidad='ud',referencia=None,
             especificacion='100 nF X7R ≥10 V; referencia y capacidad efectiva pendientes',fuente=source,
             precio_unitario_eur=None,observacion_precio=None,estado='Candidato E6; sin montaje')]
    for p in c['componentes']:
        if p['id']=='PBOARD': p['especificacion']='85×30 mm, anteproyecto KiCad con pads/redes y colocación; sin pistas ni DRC'
        if p['id']=='HARNESS': p['especificacion'] += '; E6 añade cuatro grupos de pads de soldadura y retención por seleccionar'
        if p['id']=='RG': p['especificacion']='330 Ω / 1 %, 0805 candidato para señal gate; revisar potencia frente a la reserva histórica 0,25 W'
    nets={n['nombre']:n['terminales'] for n in c['redes']}
    nets['+5V_LOGICA'] += ['USUPUSB:6','USUPUSB:5','USUPUSB:3','CUSB:1']
    nets['GND'] += ['USUPUSB:2','CUSB:2']
    nets['PG_RAW'] += ['USUPUSB:1']
    c['terminales_nc'].append('USUPUSB:4')
    c['redes']=[dict(nombre=n,terminales=p) for n,p in nets.items()]
    c['supervision'].update(supervisor_usb='TPS3808G50DBVR, umbral nominal 4,65 V',
        pg_combinado='/RESET buck y USB en drain abierto, pull-up común, Schmitt',
        usb_brownout_validado=False,captura='PCINT0 de D8 y latch en RAM mientras ciclo armado',
        corte_inmediato_software='ISR baja PORTD PD5/PD3; escritura final atómica vuelve a revisar PG/latch',
        fuses_arduino_leidos_de_placa=False)
    c['precios']['criterio']='64 partidas E6; cotizaciones anteriores históricas; sin total cerrado'
    c['placa']=dict(tamano_mm=[W,H],espesor_mm=1.6,origen_mundo_mm=[211,10,13],
        capas_cobre_propuestas=2,ruteada=False,gerber=False,DRC_ejecutado=False,
        apertura_nativa_kicad_verificada=False,pads_cableado='THT Ø1 mm candidatos; sin retención ni conector aprobado')
    c['controles_abiertos']=[
        'Captura/latencia reales, fallos más breves que muestreo periférico, interrupciones bloqueadas y recuperación bajo USB parcial',
        'Supervisores no mantienen CPU reset ni enclavamiento hardware; validar todo rail intermedio y salidas Grove/LED',
        'Completar ruteo, plano de masas, ERC/DRC nativos, cobre térmico, huellas de proveedor, retención y arnés',
        'Grove/transductor: niveles, medidas, cable original suficiente y sobretensión buck',
        'Tres STL C2-D2 proponen pasos LED y salida seca ampliada; los 72 STL C2-D1 permanecen sin modificar',
        'Cotizar 64 partidas, definir consumos medidos y confirmar fusibles/arranque/glands/radios de curvatura',
    ]
    return c


def foot(kind):
    return parse((OUT/'fuentes'/f'{kind}.kicad_mod').read_text())


def bounds(fp):
    points=[]
    for x in fp:
        if isinstance(x,list) and x[0]=='fp_line' and child(x,'layer')[1]=='F.CrtYd':
            points += [[float(t) for t in child(x,k)[1:3]] for k in ['start','end']]
    assert points
    return [min(p[0] for p in points),min(p[1] for p in points),max(p[0] for p in points),max(p[1] for p in points)]


def intersects(a,b,gap=.10):
    return a[0]<b[2]+gap and a[2]+gap>b[0] and a[1]<b[3]+gap and a[3]+gap>b[1]


def board(c):
    terminal_net={p:n['nombre'] for n in c['redes'] for p in n['terminales']}
    nc=set(c['terminales_nc'])
    mapped={'DCDC':('TSR-1',{1:'1',2:'2',3:'3'},[11,16]),
        'QLED':('TO-220',{1:'G',2:'D',3:'S'},[10,6]),
        'ISOPWM':('SOIC-8',{i:str(i) for i in range(1,9)},[29,11]),
        'BUFMIST':('SOT-23-5',{i:str(i) for i in range(1,6)},[29,21]),
        'UMIST':('SOT-23-6',{i:str(i) for i in range(1,7)},[23,21]),
        'USUP':('SOT-23-6',{i:str(i) for i in range(1,7)},[39,8]),
        'USUPUSB':('SOT-23-6',{i:str(i) for i in range(1,7)},[47,8]),
        'UBUF':('SOT-23-6',{i:str(i) for i in range(1,7)},[56,8]),
        'UAND':('SOT-23-5',{i:str(i) for i in range(1,6)},[65,8]),
        'QPWM':('SOT-23',{1:'G',2:'S',3:'D'},[44,21]),
        'QFAN':('SOT-23',{1:'G',2:'S',3:'D'},[58,21]),
        'QEN':('SOT-23',{1:'G',2:'S',3:'D'},[68,21])}
    resistors={'RG':'330R','RGPWM':'1k5','RSIG':'10k','RGATE':'10k','RPWMGATE':'10k','RIN':'10k',
        'RILIM':'49k9','RPWMIN':'10k','RSUPH':'100k 0.1%','RSUPL':'10k 0.1%','RPG':'10k','REN':'10k',
        'RGEN':'330R','RGPEN':'10k','RFANH':'47k','RFANL':'47k','RDIS':'100k','RTACH':'33k',
        'RTACHL':'18k','RTACHS':'1k'}
    capacitors={r:('1u' if r=='COUTM' else '1n' if r=='CTACH' else '100n') for r in
        ['CBUF','CINM','COUTM','CPWM1','CPWM2','CTACH','CSUP','CBUF2','CAND','CUSB']}
    anchors={'RG':'QLED','RGATE':'QLED','RGPWM':'QPWM','RPWMGATE':'QPWM','RSIG':'BUFMIST','RIN':'BUFMIST',
        'RILIM':'UMIST','RPWMIN':'ISOPWM','RSUPH':'USUP','RSUPL':'USUP','RPG':'USUP','REN':'UAND',
        'RGEN':'QEN','RGPEN':'QEN','RFANH':'QFAN','RFANL':'QFAN','RDIS':'QFAN','RTACH':'UBUF',
        'RTACHL':'UBUF','RTACHS':'UBUF','CBUF':'BUFMIST','CINM':'UMIST','COUTM':'UMIST',
        'CPWM1':'ISOPWM','CPWM2':'ISOPWM','CTACH':'UBUF','CSUP':'USUP','CBUF2':'UBUF','CAND':'UAND','CUSB':'USUPUSB'}
    # Fabrication interface remains solder pads; connector procurement is open.
    ports={'JMCU':dict(at=[82,4],vertical=True,nets=['GND','+5V_LOGICA','MIST_MANDO','LED_MANDO',
                   'FAN_PERMISO','TACH_LOGICA','PG_LOGICA','PWM_MANDO_INVERTIDO']),
           'JFAN':dict(at=[52,27],vertical=False,nets=['GND','+12V_FAN','TACH_RAW','PWM_FAN']),
           'JMIST':dict(at=[24,27],vertical=False,nets=['GND','+5V_MIST','MIST_SIG']),
           'JPOWER':dict(at=[3,15],vertical=True,nets=['GND','+12V_FAN_PRE_CORTE','+12V_BUCK','+12V_LED']),
           'JLEDPCB':dict(at=[9,27],vertical=False,nets=['+12V_LED','LED_NEG_CONMUTADO'])}
    occupied=[[x-2.0,y-2.0,x+2.0,y+2.0] for x,y in [(3,3),(3,27),(77,3),(77,27)]]
    for port in ports.values():
        x,y=port['at']; dx,dy=(0,2.54) if port['vertical'] else (2.54,0)
        occupied.append([x-1.2,y-1.2,x+dx*(len(port['nets'])-1)+1.2,y+dy*(len(port['nets'])-1)+1.2])
    placements=[]
    for ref,(kind,pmap,at) in mapped.items():
        fp=foot(kind); b=bounds(fp); b=[b[0]+at[0],b[1]+at[1],b[2]+at[0],b[3]+at[1]]
        assert not any(intersects(b,z) for z in occupied),ref
        assert b[0]>0 and b[1]>0 and b[2]<W and b[3]<H
        occupied.append(b)
        placements.append(dict(ref=ref,kind=kind,pinmap=pmap,at=at,courtyard=b,
            value=next(p['referencia'] or ref for p in c['componentes'] if p['id']==ref)))
    # Caps first to keep the nearest legal location at their supplied chip.
    for ref,val in list(capacitors.items())+list(resistors.items()):
        kind='C-0805' if ref in capacitors else 'R-0805'; b=bounds(foot(kind))
        target=mapped[anchors[ref]][2]
        candidates=sorted(((x/2,y/2) for x in range(3,2*W-2) for y in range(3,2*H-2)),
                          key=lambda p:(math.dist(p,target),p[1],p[0]))
        for at in candidates:
            rect=[b[0]+at[0],b[1]+at[1],b[2]+at[0],b[3]+at[1]]
            if rect[0]>.75 and rect[1]>.75 and rect[2]<W-.75 and rect[3]<H-.75 and not any(intersects(rect,z) for z in occupied): break
        else: raise AssertionError('No placement for '+ref)
        occupied.append(rect)
        placements.append(dict(ref=ref,kind=kind,pinmap={1:'1',2:'2'},at=list(at),courtyard=rect,
                               value=val,anchor=anchors[ref],distance_to_anchor_mm=math.dist(at,target)))
    net_names=sorted(set(terminal_net.values())); net_ids={n:i+1 for i,n in enumerate(net_names)}
    pcb=parse('(kicad_pcb (version 20221018) (generator pcbnew) (general (thickness 1.6)) (paper "A4") '
        '(layers (0 "F.Cu" signal) (31 "B.Cu" signal) (32 "B.Adhes" user "B.Adhesive") '
        '(33 "F.Adhes" user "F.Adhesive") (34 "B.Paste" user) (35 "F.Paste" user) '
        '(36 "B.SilkS" user "B.Silkscreen") (37 "F.SilkS" user "F.Silkscreen") '
        '(38 "B.Mask" user) (39 "F.Mask" user) (44 "Edge.Cuts" user) (46 "B.CrtYd" user "B.Courtyard") '
        '(47 "F.CrtYd" user "F.Courtyard") (48 "B.Fab" user) (49 "F.Fab" user)) '
        '(setup (pad_to_mask_clearance 0)) (net 0 ""))')
    for n,i in net_ids.items(): pcb.append([Atom('net'),i,n])
    pad_records=[]
    for p in placements:
        fp=foot(p['kind']); fp[0]=Atom('footprint'); fp[1]=f"GTWIND:{p['kind']}"
        fp[:]=[x for x in fp if not isinstance(x,list) or x[0] not in ['tedit','model']]
        fp.insert(2,[Atom('at'),100+p['at'][0],100+p['at'][1]])
        for x in fp:
            if not isinstance(x,list): continue
            if x[0]=='fp_line':
                width=child(x,'width')[1]; x.remove(child(x,'width'))
                x.append([Atom('stroke'),[Atom('width'),width],[Atom('type'),Atom('solid')]])
            if x[0]=='fp_text' and x[1] in ['reference','value']:
                x[2]=p['ref'] if x[1]=='reference' else p['value']
                # Reference text is editable on Fab, avoiding misleading silk overlap.
                child(x,'layer')[1]='F.Fab'
            if x[0]=='pad':
                num=int(x[1]); logical=f"{p['ref']}:{p['pinmap'][num]}"
                assert logical in terminal_net or logical in nc,logical
                n=terminal_net.get(logical)
                if n: x.append([Atom('net'),net_ids[n],n])
                pad_records.append(dict(ref=p['ref'],pad=num,terminal=logical,net=n,NC=n is None))
        pcb.append(fp)
    for ref,p in ports.items():
        fp=[Atom('footprint'),f'GTWIND:WirePads_{len(p["nets"])}',[Atom('layer'),'F.Cu'],
            [Atom('at'),100+p['at'][0],100+p['at'][1]],
            [Atom('fp_text'),Atom('reference'),ref,[Atom('at'),0,-2],[Atom('layer'),'F.Fab'],
             [Atom('effects'),[Atom('font'),[Atom('size'),.8,.8],[Atom('thickness'),.12]]]]]
        for i,n in enumerate(p['nets']):
            x,y=(0,i*2.54) if p['vertical'] else (i*2.54,0)
            fp.append([Atom('pad'),str(i+1),Atom('thru_hole'),Atom('rect' if i==0 else 'circle'),
                       [Atom('at'),x,y],[Atom('size'),1.8,1.8],[Atom('drill'),1],
                       [Atom('layers'),'*.Cu','*.Mask'],[Atom('net'),net_ids[n],n]])
            pad_records.append(dict(ref=ref,pad=i+1,terminal=f'{ref}:{i+1}',net=n,NC=False))
        pcb.append(fp)
    for i,(x,y) in enumerate([(3,3),(3,27),(77,3),(77,27)],1):
        pcb.append(parse(f'(footprint "GTWIND:MountingHole" (layer "F.Cu") (at {100+x} {100+y}) '
            '(pad "" np_thru_hole circle (at 0 0) (size 3.2 3.2) (drill 3.2) (layers "*.Cu" "*.Mask")))'))
    for a,b in [([0,0],[W,0]),([W,0],[W,H]),([W,H],[0,H]),([0,H],[0,0])]:
        pcb.append(parse(f'(gr_line (start {100+a[0]} {100+a[1]}) (end {100+b[0]} {100+b[1]}) '
                         '(stroke (width 0.05) (type solid)) (layer "Edge.Cuts"))'))
    pcb.append(parse('(gr_text "GTWIND C2-E6 / SIN RUTEAR" (at 142.5 134) (layer "F.Fab") '
                      '(effects (font (size 1.2 1.2) (thickness 0.2))))'))
    text=sexpr(pcb)+'\n'; assert sexpr(parse(text))==text.strip()
    (EDA/'gtwind-c2-e6.kicad_pcb').write_text(text)
    # Netlist external component terminals stay present, including NC markers.
    dump(EDA/'netlist-completa.json',dict(revision='C2-E6',redes=c['redes'],terminales_nc=c['terminales_nc'],pads=pad_records))
    with (EDA/'pads-redes.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['ref','pad','terminal','net','NC']); w.writeheader(); w.writerows(pad_records)
    dump(EDA/'colocacion.json',dict(tamano_mm=[W,H],componentes=placements,puertos=ports,
        agujeros_montaje_mm=[[3,3],[3,27],[77,3],[77,27]],ruteada=False,native_parser_verified=False))
    return placements,ports,pad_records


def analysis():
    # DC estimates and assumptions are intentionally separate from measured maxima.
    extra12=12/94000+12/100000+12/51000
    extra5=5/110000
    nominal12=.33+.49875+(5*(.410+extra5))/(.9*12)+extra12
    matrix=[]
    for buck,usb,permission in itertools.product([False,True],[False,True],[False,True]):
        matrix.append(dict(buck_correcto=buck,usb_correcto=usb,permiso=permission,
                           fan_habilitado=buck and usb and permission))
    return dict(revision='C2-E6',usb_falling_v=[4.65*.98,4.65*1.02],
        usb_rising_max_v=4.65*1.02*1.025,usb_rearme_objetivo_min_v=4.90,
        usb_hysteresis_max_pct=2.5,supervisor_ct_abierto_ms=[12,20,28],estados=matrix,
        rail_usb_politica_min_v=4.5,reset_cpu_externo=False,fuente_usb_baja_puede_no_rearmar=True,
        extra_buck_divisor_nominal_a=extra5,extra12_divisores_nominal_a=extra12,
        carga12_subtotal_dc_nominal_supuesto_a=nominal12,potencia12_subtotal_w=nominal12*12,
        auxiliar_usb_estimacion_a=.003,auxiliar_usb_estimacion_w=.015,
        nota='Modelo nominal; conserva reserva E4 10 mA del buck y añade SENSE/fan. USB extra 3 mA es reserva supuesta excluyendo Uno/ISO y no máximo garantizado. Arranque y pérdidas previas pendientes.',
        fuses_ide=dict(extended_fuses='0xFD',BODLEVEL='101',nominal_bod_v=2.7,leidos_en_placa=False,
            fuente='Arduino AVR 1.8.8 boards.txt local; ficha Microchip DS40002061B tabla 29-12'),
        ventanas_evento='ISR debe llegar a leer PG bajo con CPU/interrupciones válidas. Supervisor mantiene su salida baja durante 12–28 ms después de recuperar; no implica capturar cualquier pulso de entrada.',
        flujo_fisico_verificado=False)


def harness():
    routes=[
        dict(id='FAN',conductores=4,diametro_reserva_mm=4,radio_min_objetivo_mm=8,waypoints_mm=[
            [265,37,18],[305,40,42],[310,64.2,45],[318,64.2,45],[325,72,52],[330,72,52],[412.5,72,52],
            [412.5,144,52],[412.5,216,52],[495,216,52],[510,216,52],[510,150,52],[510,150,86],[525,150,86]],
            estado='Recorrido candidato por pasos existentes; salida fan es punto de servicio supuesto',
            transductor_original=False),
        dict(id='TRANSDUCTOR',conductores=None,diametro_reserva_mm=3,radio_min_objetivo_mm=10,waypoints_mm=[
            [275,109,25],[305,110,42],[310,64.2,45],[318,64.2,45],[325,72,52],[325,130,52],
            [250.5,130,52],[250.5,144,52],[250.5,216,52],[165,216,52],[155,216,52],
            [155,270,52],[56,270,52],[56,215,52],[56,215,86],[82,215,86],[82,215,82]],
            estado='Sólo cable original Grove: longitud/diámetro desconocidos; no extender ni sustituir driver',
            transductor_original=True),
        dict(id='LED_FRONTAL',conductores=2,diametro_reserva_mm=3,radio_min_objetivo_mm=8,waypoints_mm=[
            [225,37,18],[305,40,42],[310,64.2,45],[318,64.2,45],[322,64.2,45],[322,30,52],
            [322,30,74],[300,30,74],[300,30,103],[300,35,110],[300,35,254],[300,21,254],[300,21,250]],
            estado='Necesita paso de suelo nuevo Ø6,3 mm en (300,30); C2-D1 no tiene ese paso',
            transductor_original=False),
        dict(id='LED_TRASERO',conductores=2,diametro_reserva_mm=3,radio_min_objetivo_mm=8,waypoints_mm=[
            [225,37,18],[305,40,42],[310,64.2,45],[318,64.2,45],[325,64.2,45],[325,130,52],[250.5,130,52],[250.5,144,52],
            [250.5,216,52],[250.5,288,52],[250.5,360,52],[300,402,52],[300,402,103],
            [300,397,110],[300,397,254],[300,411,254],[300,411,250]],
            estado='Necesita paso de suelo nuevo Ø6,3 mm en (300,402); soporte/giro a luces pendientes',
            transductor_original=False)]
    for r in routes:
        # Separate four bundle centres through the service wall. A 3.5 mm
        # square holds the assumed Ø4/3/3/3 mm bundles without overlap.
        dy,dz={'FAN':(-1.75,1.75),'TRANSDUCTOR':(1.75,1.75),
               'LED_FRONTAL':(-1.75,-1.75),'LED_TRASERO':(1.75,-1.75)}[r['id']]
        points=r['waypoints_mm']; idx=points.index([310,64.2,45])
        points[idx:idx+2]=[[310,64.2+dy,45+dz],[318,64.2+dy,45+dz],[322,64.2+dy,45+dz]]
        length=sum(math.dist(a,b) for a,b in zip(r['waypoints_mm'],r['waypoints_mm'][1:]))
        r.update(longitud_centrolinea_m=length/1000,longitud_preliminar_corte_m=math.ceil((length*1.15+80)/10)/100,
                 criterio_longitud='15 % + 80 mm para conexiones/bucle; no plantilla de corte final',curvas_modeladas=False,
                 conexiones_fisicas_confirmadas=False)
        if r['transductor_original']: r['longitud_preliminar_corte_m']=None
    return dict(revision='C2-E6',rutas=routes,AWG22_candidato_mm2=.33,
        arnes_completo_validado=False,empalmes_awg16_awg22_seleccionados=False,
        salida_caja=dict(centro_mm=[318,64.2,45],diametro_C2_D1_mm=8.3,diametro_propuesto_E6_mm=14.3,
            diametro_libre_min_objetivo_mm=9.5,envolvente_bundle_supuesta_mm=2*(math.sqrt(2)*1.75+2),
            nota='Apertura de servicio mayor propuesta. Retención desmontable y sellado pendientes; el diámetro impreso no es el diámetro libre del pasamuros'),
        mecanica=dict(uno_origen_propuesto_mm=[225,45,13],driver_origen_mm=[255,99,13],
            placa_origen_mm=[211,10,13],portafusibles=[dict(id=f'HF{i+1}',origen_mm=[225,46+16*i,43],
              envolvente_mm=[48.5,11,11],reserva_extremos_mm=10) for i in range(4)],
            soporte_portafusibles='Bandeja superior desmontable por diseñar; no apoyar fusibles sobre Uno',
            reserva_usb_plug=dict(origen_mm=[210,47,18],envolvente_mm=[15,14,12],verificada=False)))


def drawings(placements,ports,h):
    # Native SVG uses the exact exported placement, with reference keys readable at zoom.
    scale=12; x0,y0=65,115
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="1150" height="610" viewBox="0 0 1150 610">',
       '<rect width="1150" height="610" fill="#f2f5f6"/>','<g font-family="Arial,sans-serif">',
       '<text x="65" y="45" font-size="26" fill="#203743">GTWIND C2-E6 · Colocación de placa 85 × 30 mm</text>',
       '<text x="65" y="77" font-size="17" fill="#526c78">Huellas y redes editables en KiCad · Sin pistas, DRC ni aprobación de fabricación</text>',
       f'<rect x="{x0}" y="{y0}" width="{W*scale}" height="{H*scale}" rx="5" fill="#e0efdf" stroke="#2b5c47" stroke-width="2"/>']
    for p in placements:
        b=p['courtyard']; x,y=x0+b[0]*scale,y0+b[1]*scale
        col='#d0e3f3' if p['ref'].startswith(('U','ISO','DCDC')) else '#f4e1b5' if p['ref'].startswith('Q') else '#fff'
        s.append(f'<rect x="{x}" y="{y}" width="{(b[2]-b[0])*scale}" height="{(b[3]-b[1])*scale}" fill="{col}" stroke="#71908a" stroke-width=".8"/>')
        s.append(f'<text x="{x+2}" y="{y+11}" font-size="9" fill="#193d37">{p["ref"]}</text>')
    for ref,p in ports.items():
        x,y=p['at']
        for i in range(len(p['nets'])):
            px,py=x0+(x+(0 if p['vertical'] else 2.54*i))*scale,y0+(y+(2.54*i if p['vertical'] else 0))*scale
            s.append(f'<circle cx="{px}" cy="{py}" r="8" fill="#dab873" stroke="#785c32"/><circle cx="{px}" cy="{py}" r="3" fill="#fff"/>')
        s.append(f'<text x="{x0+x*scale-18}" y="{y0+y*scale-14}" font-size="11" fill="#23483d">{ref}</text>')
    for x,y in [(3,3),(3,27),(77,3),(77,27)]:
        s.append(f'<circle cx="{x0+x*scale}" cy="{y0+y*scale}" r="{1.6*scale}" fill="#f2f5f6" stroke="#2b5c47"/>')
    s += ['<text x="65" y="527" font-size="17" fill="#203743">Vista superior, coordenadas de placa en mm. Cuatro agujeros Ø3,2 mm.</text>',
          '<text x="65" y="557" font-size="16" fill="#526c78">Los pads de cable necesitan retención. Colocación sin solapes de courtyards; falta ruteo y revisión nativa.</text>', '</g></svg>']
    (OUT/'placa-colocacion.svg').write_text('\n'.join(s))
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="680" viewBox="0 0 1000 680">',
         '<rect width="1000" height="680" fill="#f2f5f6"/>','<g font-family="Arial,sans-serif">',
         '<text x="45" y="43" font-size="26">GTWIND C2-E6 · Recorridos propuestos en la base</text>',
         '<text x="45" y="74" font-size="17">Líneas centrales, sin curvas físicas ni montaje de pasacables validado</text>']
    ox,oy,sc=55,115,1.3
    svg.append(f'<rect x="{ox}" y="{oy}" width="{660*sc}" height="{432*sc}" fill="#fff" stroke="#6f8a94"/>')
    for x in [165,330,495]: svg.append(f'<path d="M{ox+x*sc} {oy}V{oy+432*sc}" stroke="#c7d5da"/>')
    for y in [144,288]: svg.append(f'<path d="M{ox} {oy+y*sc}H{ox+660*sc}" stroke="#c7d5da"/>')
    for x,y,bw,bh,label in [(205,3.2,113,122,'Caja seca'),(60,180,70,70,'Depósito'),(525,156,120,120,'Fan')]:
        svg.append(f'<rect x="{ox+x*sc}" y="{oy+y*sc}" width="{bw*sc}" height="{bh*sc}" fill="#e3ecef" stroke="#8ba4ad"/>')
        svg.append(f'<text x="{ox+(x+5)*sc}" y="{oy+(y+20)*sc}" font-size="13">{label}</text>')
    for r,col in zip(h['rutas'],['#2c7896','#9b64a0','#ca8842','#528a53']):
        coords=' '.join(f'{ox+p[0]*sc},{oy+p[1]*sc}' for p in r['waypoints_mm'])
        svg.append(f'<polyline points="{coords}" fill="none" stroke="{col}" stroke-width="2.5"/>')
    svg.append('<text x="655" y="138" font-size="14" fill="#2c7896">Fan · pasos existentes</text>')
    svg.append('<text x="655" y="161" font-size="14" fill="#9b64a0">Transductor · cable original</text>')
    svg.append('<text x="655" y="184" font-size="14" fill="#ca8842">LED frontal · paso nuevo</text>')
    svg.append('<text x="655" y="207" font-size="14" fill="#528a53">LED trasero · paso nuevo</text>')
    svg.append('</g></svg>'); (OUT/'recorridos-arnes.svg').write_text('\n'.join(svg))


def verify(c,pads,a,placements):
    assert len(c['componentes'])==len({x['id'] for x in c['componentes']})==64
    seen={}
    for n in c['redes']:
        for t in n['terminales']:
            assert t not in seen,t
            seen[t]=n['nombre']
    assert not set(c['terminales_nc'])&set(seen)
    assert seen['USUP:1']==seen['USUPUSB:1']=='PG_RAW'
    assert seen['USUPUSB:5']==seen['USUPUSB:6']=='+5V_LOGICA'
    assert a['usb_falling_v'][0]>a['rail_usb_politica_min_v']
    assert a['usb_rising_max_v']<4.90
    assert sum(r['fan_habilitado'] for r in a['estados'])==1
    assert all(not intersects(x['courtyard'],y['courtyard']) for i,x in enumerate(placements) for y in placements[i+1:])
    bypad={(x['ref'],x['pad']):x['net'] for x in pads}
    assert bypad['QLED',2]=='LED_NEG_CONMUTADO' and bypad['QFAN',2]=='+12V_FAN_PRE_CORTE'
    assert bypad['QFAN',3]=='+12V_FAN' and bypad['QPWM',2]=='GND'
    for src in json.loads((OUT/'fuentes/fuentes.json').read_text()):
        assert sha(OUT/'fuentes'/src['archivo'])==src['sha256']
    # E5 sources/data/archives are preserved; root guides and firmware index evolve.
    for x in json.loads((ROOT/'outputs/c2-supervision-20261003/manifest.json').read_text())['archivos']:
        if x['ruta'] in ['README.md','cad/README.md','data/README.md','firmware/README.md']: continue
        assert sha(ROOT/x['ruta'])==x['sha256'],x['ruta']
    catalog=json.loads((ROOT/'outputs/c2-vitrina-completa-20261003/catalogo.json').read_text())
    for part in catalog['piezas']:
        assert sha(ROOT/'outputs/c2-vitrina-completa-20261003/3d'/part['archivo'])==part['sha256']
    assert 'HABILITAR_NIEBLA = false' in (ROOT/'firmware/gtwind_c2_e6/control.h').read_text()
    compiler=shutil.which('clang++') or shutil.which('g++'); assert compiler
    results={}
    with tempfile.TemporaryDirectory(prefix='gtwind-e6-test-') as tmp:
        for name in ['control_c2_e6_test','control_c2_e5_test','control_c2_test']:
            binary=str(Path(tmp)/name)
            subprocess.run([compiler,'-std=c++11','-Wall','-Wextra','-Werror',str(ROOT/'tests'/f'{name}.cpp'),'-o',binary],check=True,capture_output=True)
            results[name]=subprocess.check_output([binary],text=True).strip()
    cli=shutil.which('arduino-cli') or '/Applications/Arduino IDE.app/Contents/Resources/app/lib/backend/resources/arduino-cli'
    build=dict(compilado=False,cargado_en_placa=False)
    if Path(cli).is_file():
        with tempfile.TemporaryDirectory(prefix='gtwind-e6-build-') as tmp:
            r=subprocess.run([cli,'compile','--fqbn','arduino:avr:uno','--warnings','all','--build-path',tmp,str(ROOT/'firmware/gtwind_c2_e6')],capture_output=True,text=True)
            (OUT/'compilacion-uno.txt').write_text(r.stdout+r.stderr); assert r.returncode==0,r.stderr
            shutil.copyfile(Path(tmp)/'gtwind_c2_e6.ino.hex',OUT/'gtwind-c2-e6-seco.hex'); build.update(compilado=True,sha256_hex=sha(OUT/'gtwind-c2-e6-seco.hex'))
    return dict(revision='C2-E6',partidas=64,componentes_en_placa=len(placements),pads=len(pads),
        placa_mm=[W,H],sin_solapes_courtyards=True,coincidencia_pads_redes=True,tests=results,
        compilacion_uno=build,fuentes_e5_preservadas=True,STL_conservados=72,ruteada=False,
        DRC_nativo=False,apertura_KiCad_verificada=False,ensayos_fisicos=0,niebla_habilitada=False)


def package():
    files=[ROOT/'data/c2-placa-arnes.json',ROOT/'cad/preparar_placa_arnes_c2.py',ROOT/'cad/verificar_espacio_e6.py',
        ROOT/'docs/12-placa-arnes-y-fallos-c2.md',ROOT/'tests/control_c2_e6_test.cpp',ROOT/'README.md',
        ROOT/'firmware/README.md',ROOT/'cad/README.md',ROOT/'data/README.md']
    files+=sorted((ROOT/'firmware/gtwind_c2_e6').glob('*'))+sorted(p for p in EDA.rglob('*') if p.is_file())
    files+=sorted(p for p in OUT.rglob('*') if p.is_file() and p.suffix!='.zip' and p.name!='manifest.json')
    dump(OUT/'manifest.json',dict(revision='C2-E6',archivos=[dict(ruta=str(p.relative_to(ROOT)),sha256=sha(p)) for p in files]))
    with zipfile.ZipFile(OUT/'kit-placa-arnes-c2-e6.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in files+[OUT/'manifest.json']:z.write(p,p.relative_to(ROOT))


def main():
    OUT.mkdir(parents=True,exist_ok=True); EDA.mkdir(parents=True,exist_ok=True)
    c=config(); placements,ports,pads=board(c); a,h=analysis(),harness()
    report=verify(c,pads,a,placements)
    dump(ROOT/'data/c2-placa-arnes.json',c); dump(OUT/'analisis-alimentacion-e6.json',a)
    dump(OUT/'arnes.json',h); dump(OUT/'verificacion-placa-arnes.json',report)
    drawings(placements,ports,h)
    rows=['# C2-E6 · Redes completas','', '| Red | Terminales |','| --- | --- |']
    rows += [f"| {n['nombre']} | {', '.join(n['terminales'])} |" for n in c['redes']]
    rows += ['', 'NC: '+', '.join(c['terminales_nc'])+'.','', 'USUPUSB DBV: 1 /RESET, 2 GND, 3 /MR, 4 CT abierto, 5 SENSE, 6 VDD.',
        'Los dos /RESET se unen sólo por ser drain abierto; UBUF canal 1 los recibe mediante el pull-up RPG común.',
        'Pads internos, numeración de MOSFET y puertos en electronica/c2-e6/pads-redes.csv. No fabricar la placa sin ruteo y DRC.','']
    (OUT/'conexiones.md').write_text('\n'.join(rows))
    bom=['# C2-E6 · 64 partidas para cotizar','', '| ID | Cantidad | Referencia | Especificación |','| --- | --- | --- | --- |']
    bom += [f"| {p['id']} | {p['cantidad'] if p['cantidad'] is not None else 'Pendiente'} {p['unidad']} | {p['referencia'] or 'Por seleccionar'} | {p['especificacion']} |" for p in c['componentes']]
    (OUT/'componentes.md').write_text('\n'.join(bom)+'\n')
    reg=OUT/'registro-validacion.json'
    if not reg.exists():
        names=['PG y captura por interrupción','USB parcial y retorno por señales','Ruteo/DRC/cobre térmico',
            'Portafusibles/bandeja/arnés/glands','Cable original del transductor','Nuevos pasos de LED y sellado']
        dump(reg,dict(revision='C2-E6',pruebas=[dict(id=f'E6-{i:02}',nombre=n,estado='pendiente',resultado=None,mediciones={},evidencias=[]) for i,n in enumerate(names,1)]))
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__': main()
