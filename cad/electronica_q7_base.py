"""Q6 native exporter adapted to independent Q7; adds the input switch, 5 V protection, clamp and test pads."""
import copy,csv,hashlib,json,math,os,shutil,subprocess,uuid
from pathlib import Path
from preparar_placa_arnes_c2 import Atom,parse,sexpr,child,bounds,intersects
ROOT=Path(__file__).resolve().parents[1]
EDA=ROOT/'electronica/c3-q7'
OUT=ROOT/'outputs/proteccion-potencia-q7-20261012'
NS=uuid.UUID('c3e10000-0000-4000-8000-000000000001')
def uid(s):return str(uuid.uuid5(NS,s))
def dump(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def part(ref,kind,value,pinmap,at):return dict(id=ref,kind=kind,value=value,pinmap=pinmap,at=at)
def config():
    from preparar_proteccion_q7 import configuration
    return configuration()


NUEVAS=('VSON-8-DRB','SM8-DCT','TP-1mm')
NUEVAS_Q7=('HTSSOP-16-PWP','WSON-6-DRV','SMA')
def footprint(kind):
    # Q7 land patterns come from the preserved package drawings (PWP0016A, DRV0006A, Vishay 88390); Q6 ones stay where Q6 fixed them.
    folder=ROOT/'cad/huellas_q7' if kind in NUEVAS_Q7 else ROOT/'cad/huellas_q6' if kind in NUEVAS else ROOT/'outputs/c2-placa-arnes-20261003/fuentes'
    return parse((folder/f'{kind}.kicad_mod').read_text())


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
    pcb=parse('(kicad_pcb (version 20221018) (generator pcbnew) (general (thickness 1.6)) (paper "A4") (layers (0 "F.Cu" signal) (1 "In1.Cu" power) (2 "In2.Cu" power) (31 "B.Cu" signal) (34 "B.Paste" user) (35 "F.Paste" user) (36 "B.SilkS" user "B.Silkscreen") (37 "F.SilkS" user "F.Silkscreen") (38 "B.Mask" user) (39 "F.Mask" user) (44 "Edge.Cuts" user) (46 "B.CrtYd" user "B.Courtyard") (47 "F.CrtYd" user "F.Courtyard") (48 "B.Fab" user) (49 "F.Fab" user)) (setup (pad_to_mask_clearance 0)) (net 0 ""))')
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
        fp=parse(f'(footprint "GTWIND_C3:WirePads_{len(p["nets"])}{"V" if p["vertical"] and len(p["nets"]) in (2,4) else ""}" (layer "F.Cu") (at {100+p["at"][0]} {100+p["at"][1]}) (tstamp {uid(p["ref"])}) (path "/{uid("root")}/{uid("sch:"+p["ref"])}") (fp_text reference "{p["ref"]}" (at 0 -2) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12)))))')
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
    (EDA/'gtwind-c3-q7.kicad_pcb').write_text(sexpr(pcb)+'\n')
    dump(EDA/'pads-redes.json',allpads);dump(EDA/'colocacion.json',dict(tamano_mm=[85,30],componentes=placements,puertos=ports,agujeros_montaje_mm=[[3,3],[3,27],[77,3],[77,27]],ruteada=False))
    dump(EDA/'netlist-completa.json',dict(revision='C3-Q7',redes=c['redes'],terminales_nc=c['terminales_nc'],pads=allpads))
    return allpads


def pin_type(p,num):
    id=p['id'];n=int(num)
    if p['kind'] in ['R-0805','C-0805','SOT-23','TO-220','TP-1mm','SMA']:return 'passive'
    # TPS26600: one of the two OUT pins is the driver, RTN and the pad are the device reference, not system ground.
    if id=='UIN':return {1:'power_in',2:'power_in',3:'input',4:'no_connect',5:'input',6:'passive',7:'input',8:'passive',9:'power_in',10:'output',11:'passive',12:'passive',13:'no_connect',14:'open_collector',15:'power_out',16:'passive',17:'passive'}[n]
    if id=='UOVP5':return {1:'power_out',2:'passive',3:'open_collector',4:'input',5:'power_in',6:'power_in',7:'power_in'}[n]
    if id=='DCDC':return {1:'power_in',2:'power_in',3:'power_out'}[n]
    if id in ['USUP','USUP3V3','UQ']:return {1:'open_collector',2:'power_in',3:'input',4:'passive',5:'input',6:'power_in'}[n]
    if id in ['BUFLED','UAND','UIDLE','UCLK']:return {1:'input',2:'input',3:'power_in',4:'output',5:'power_in'}[n]
    if id in ['UBUF','USCH']:return {1:'input',2:'power_in',3:'input',4:'output',5:'power_in',6:'output'}[n]
    if id in ['UVALID','UEN']:return {1:'input',2:'power_in',3:'input',4:'output',5:'power_in',6:'input'}[n]
    if id=='UWD':return {1:'power_in',2:'passive',3:'input',4:'power_in',5:'input',6:'input',7:'open_collector',8:'open_collector',9:'power_in'}[n]
    if id=='ULATCH':return {1:'input',2:'input',3:'output',4:'power_in',5:'output',6:'input',7:'input',8:'power_in'}[n]
    if id=='ISOPWM':return {1:'power_in',2:'input',3:'input',4:'power_in',5:'power_in',6:'output',7:'passive',8:'power_in'}[n]
    if id=='GROVEAND':return {1:'input',2:'input',3:'power_in',4:'output',5:'power_in'}[n]
    if id=='FAULTBUF':return {1:'no_connect',2:'input',3:'power_in',4:'output',5:'power_in'}[n]
    if id=='BUFMIST':return {1:'power_in',2:'power_in',3:'input',4:'output',5:'input',6:'power_in'}[n]
    if id=='UMIST':return {1:'power_in',2:'power_in',3:'input',4:'open_collector',5:'passive',6:'power_out'}[n]
    return 'passive'


def make_schematic(c,placements,ports,pads):
    root=uid('root');symbols=[];instances=[];labels=[];connections=[]
    ps=placements+[dict(id=n,ref=p['ref'],value=n,kind='WirePads_'+str(len(p['nets']))+('V' if p['vertical'] and len(p['nets']) in (2,4) else ''),pinmap={i+1:str(i+1) for i in range(len(p['nets']))}) for n,p in ports.items()]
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
        instance=parse(f'(symbol (lib_id "{libid}") (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {uid("sch:"+name)}) (property "Reference" "{name}" (at {x} {y-h/2-2} 0) (effects (font (size 1 1)))) (property "Value" "{p["value"]}" (at {x} {y+h/2+2} 0) (effects (font (size 0.8 0.8)))) (property "Footprint" "GTWIND_C3:{p["kind"]}" (at {x} {y} 0) (effects (font (size 1 1)) hide)) (property "GTWIND_ID" "{p["id"]}" (at {x} {y} 0) (effects (font (size 1 1)) hide)) (instances (project "gtwind-c3-q7" (path "/{root}" (reference "{name}") (unit 1)))))')
        for num in p['pinmap']:instance.append(parse(f'(pin "{num}" (uuid {uid("pin:"+name+":"+str(num))}))'))
        instances.append(instance)
    # Board inputs supplied by the harness/Nano: power flags specify sources,
    # not arbitrary suppression of ERC on output or signal pins.
    flag=parse('(symbol "GTWIND_C3:PWR_FLAG" (pin_names (offset 0)) (in_bom no) (on_board no) (property "Reference" "#FLG" (at 0 3 0) (effects (font (size 1 1)))) (property "Value" "PWR_FLAG" (at 0 -3 0) (effects (font (size 1 1)))) (symbol "PWR_FLAG_0_1" (polyline (pts (xy -1 0) (xy 0 2) (xy 1 0)) (stroke (width 0.2) (type default)) (fill (type none)))) (symbol "PWR_FLAG_1_1" (pin power_out line (at 0 0 90) (length 0) (name "pwr" (effects (font (size 1 1)))) (number "1" (effects (font (size 1 1)))))))')
    symbols.append(flag)
    for i,n in enumerate(['GND','+3V3_LOGICA','+12V_FAN_PRE_CORTE','+12V_BUCK','+12V_LED','+12V_ENTRADA']):
        x=45.72+i*55.88;y=660.4;ref='#FLG'+str(i+1)
        instances.append(parse(f'(symbol (lib_id "GTWIND_C3:PWR_FLAG") (at {x} {y} 0) (unit 1) (in_bom no) (on_board no) (uuid {uid(ref)}) (property "Reference" "{ref}" (at {x} {y-3} 0) (effects (font (size 1 1)) hide)) (property "Value" "External supply" (at {x} {y+3} 0) (effects (font (size 1 1)))) (instances (project "gtwind-c3-q7" (path "/{root}" (reference "{ref}") (unit 1)))))'))
        labels.append(parse(f'(label "{n}" (at {x} {y} 0) (effects (font (size 1 1)) (justify right bottom)) (uuid {uid("flag-label:"+n)}))'))
    sch=parse(f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {root}) (paper "User" 330 780) (title_block (title "GTWIND - Placa de interfaces") (date "2026-10-12") (rev "C3-Q7") (company "GTWIND")) (lib_symbols))')
    child(sch,'lib_symbols').extend(symbols);sch.extend(connections+labels+instances)
    (EDA/'gtwind-c3-q7.kicad_sch').write_text(sexpr(sch)+'\n')
    lib=[Atom('kicad_symbol_lib'),[Atom('version'),20250114],[Atom('generator'),'kicad_symbol_editor']]
    for s in symbols:
        local=copy.deepcopy(s);local[1]=local[1].split(':')[-1];lib.append(local)
    (EDA/'GTWIND_C3.kicad_sym').write_text(sexpr(lib)+'\n')
    (EDA/'sym-lib-table').write_text('(sym_lib_table (lib (name "GTWIND_C3") (type "KiCad") (uri "${KIPRJMOD}/GTWIND_C3.kicad_sym") (options "") (descr "Local verified-pin symbols")))\n')
    (EDA/'fp-lib-table').write_text('(fp_lib_table (lib (name "GTWIND_C3") (type "KiCad") (uri "${KIPRJMOD}/GTWIND_C3.pretty") (options "") (descr "Local footprints from preserved E6 source")))\n')
    libdir=EDA/'GTWIND_C3.pretty';libdir.mkdir(exist_ok=True)
    for p in placements:
        fp=footprint(p['kind']);(libdir/(p['kind']+'.kicad_mod')).write_text(sexpr(fp)+'\n')
    for fp in parse((EDA/'gtwind-c3-q7.kicad_pcb').read_text()):
        if isinstance(fp,list) and fp[0]=='footprint' and 'WirePads_' in fp[1]:
            local=copy.deepcopy(fp);local[1]=local[1].split(':')[-1]
            local[:]=[z for z in local if not isinstance(z,list) or z[0] not in ('at','path','tstamp')]
            for z in local:
                if isinstance(z,list) and z[0]=='pad':z[:]=[q for q in z if not isinstance(q,list) or q[0]!='net']
            (libdir/(local[1]+'.kicad_mod')).write_text(sexpr(local)+'\n')
    project={'meta':{'filename':'gtwind-c3-q7.kicad_pro','version':1},'board':{'design_settings':{'defaults':{'copper_line_width':.18},'rules':{'min_clearance':.15,'min_track_width':.18,'min_via_diameter':.6,'min_through_hole_diameter':.3,'min_hole_clearance':.15,'min_copper_edge_clearance':.25}}},'net_settings':{'classes':[{'name':'Default','clearance':.15,'track_width':.18,'via_diameter':.6,'via_drill':.3,'microvia_diameter':.3,'microvia_drill':.1,'diff_pair_width':.18,'diff_pair_gap':.15,'diff_pair_via_gap':.25}],'meta':{'version':3}},'schematic':{'erc':{'erc_exclusions':[]}}}
    project['erc']={'erc_exclusions':[],'meta':{'version':0},'rule_severities':{k:'warning' for k in ['single_global_label','four_way_junction','simulation_model_issue','footprint_filter']}}
    project['board']['design_settings']['rule_severities']={k:'warning' for k in ['missing_courtyard','track_not_centered_on_via','tuning_profile_track_geometries','footprint_filters_mismatch','footprint_type_mismatch']}
    dump(EDA/'gtwind-c3-q7.kicad_pro',project)
    (EDA/'gtwind-c3-q7.kicad_dru').write_text('(version 1)\n(rule "C3 minimum clearance" (constraint clearance (min 0.15mm)))\n(rule "C3 edge clearance" (constraint edge_clearance (min 0.25mm)))\n')


