"""Q6: native netlist against the declared circuit and datasheets; circuit model against the Q4 contract."""
import json,random,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'cad'))
from preparar_corte_q6 import resolve,configuration
from modelo_corte_q6 import analisis_estatico,comparar,latido,secuencia_base,tiempos,MAPEO
from electronica_q6_base import parse,dump

def read(p):return json.loads((ROOT/p).read_text())

# Function expected on each pin, to be found under that number in the fixed datasheet pin table.
FUNCIONES={'UWD':('watchdog','pinout_drb',{1:'VDD',2:'CWD',3:'EN',4:'GND',5:'SET1',6:'WDI',7:'WDO',8:'ENOUT'}),
    'UQ':('temporizador','pinout_dbv',{1:'RESET',2:'GND',3:'MR',4:'CT',5:'SENSE',6:'VDD'}),
    'ULATCH':('memoria','pinout_dct',{1:'CLK',2:'D',3:'Q negada',4:'GND',5:'Q',6:'CLR negada',7:'PRE negada',8:'VCC'}),
    'UVALID':('puerta_valido','pinout_dbv',{1:'A',2:'GND',3:'B',4:'Y',5:'VCC',6:'C'}),
    'UEN':('puerta_valido','pinout_dbv',{1:'A',2:'GND',3:'B',4:'Y',5:'VCC',6:'C'}),
    'UIDLE':('nor','pinout_dbv',{1:'A',2:'B',3:'GND',4:'Y',5:'VCC'}),
    'UCLK':('and','pinout_dbv',{1:'A',2:'B',3:'GND',4:'Y',5:'VCC'}),
    'USCH':('schmitt','pinout_dbv',{1:'1A',2:'GND',3:'2A',4:'2Y',5:'VCC',6:'1Y'})}
CIRCUITO={'VALIDO':{'UVALID:4','ULATCH:6','UEN:3','UQ:5'},'PERMISO':{'ULATCH:5','UEN:1','TPPERM:1'},
    'CLK_REARME':{'UCLK:4','ULATCH:1'},'CUALIFICADO':{'UQ:1','RQ:2','UCLK:1'},'CUAL_MR_N':{'RMR:2','CMR:1','UQ:3'},
    'CUAL_CT':{'UQ:4','CQT:1'},'REPOSO':{'UIDLE:4','RMR:1'},'REARME':{'USCH:4','UIDLE:2','UCLK:2'},
    'REARME_FILT':{'RARMS:2','CARM:1','USCH:3'},'REARME_RAW':{'BREARME:2','RARMLOW:1','RARMS:1'},
    'REARME_ALIM':{'RARMSRC:2','BREARME:1'},'WDI':{'MCU:A3','UWD:6','RWDI:1'},'WD_CWD':{'UWD:2','RCWD:1'},
    'WDO_RAW_N':{'UWD:7','RWDO:2','USCH:1'},'WDO_N':{'USCH:6','UVALID:1'},
    'GROVE_EN':{'UEN:4','UMIST:3','RGENLOW:1'},'GROVE_REQ':{'MCU:D6','RREQ:1','UEN:6','UIDLE:1'}}

def electrica():
    q=resolve();c,ps,ports=configuration();f=read('data/fichas-corte-q6.json');out=ROOT/q['salida'];eda=ROOT/q['eda']
    nets={n['nombre']:set(n['terminales']) for n in c['redes']}
    for name,expected in CIRCUITO.items():assert nets[name]==expected,(name,nets[name])
    assert {'UVALID:3'}<=nets['PG_LOGICA'] and 'UVALID:6' in nets['GROVE_FAULT_N']
    # Fixed ties: D, /PRE, watchdog EN and SET1 high; thermal pad and timer capacitors to ground.
    assert {'ULATCH:2','ULATCH:7','ULATCH:8','UWD:1','UWD:3','UWD:5','RCWD:2','RWDO:1','RQ:1','RARMSRC:1'}<=nets['+3V3_LOGICA']
    assert {'UWD:4','UWD:9','RWDI:2','RARMLOW:2','CARM:2','CMR:2','CQT:2'}<=nets['GND']
    assert {'UWD:8','ULATCH:3'}<=set(c['terminales_nc']) and not any(t.startswith('GROVEAND:') for ts in nets.values() for t in ts)
    for part,(key,table,pins) in FUNCIONES.items():
        assert {int(k):v for k,v in f[key][table].items() if int(k) in pins}==pins,part
    owner={t:n for n,ts in nets.items() for t in ts}
    assert owner['UWD:6']=='WDI' and owner['UWD:7']=='WDO_RAW_N' and owner['ULATCH:6']=='VALIDO' and owner['ULATCH:1']=='CLK_REARME'
    assert owner['UQ:3']=='CUAL_MR_N' and owner['UQ:5']=='VALIDO' and owner['UQ:4']=='CUAL_CT'
    # KiCad's own netlist of the generated schematic must contain exactly the declared on-board terminals.
    native={}
    for net in parse((out/'netlist-nativa.net').read_text()):
        if isinstance(net,list) and net[0]=='nets':
            for item in net[1:]:
                name=next(str(x[1]) for x in item if isinstance(x,list) and x[0]=='name').lstrip('/')
                native[name]={(str(next(y[1] for y in x if isinstance(y,list) and y[0]=='ref')),str(next(y[1] for y in x if isinstance(y,list) and y[0]=='pin'))) for x in item if isinstance(x,list) and x[0]=='node'}
    refs=dict(c['referencias_placa']);pinmap={p['id']:p['pinmap'] for p in ps}
    declared={}
    for name,terminals in nets.items():
        for t in terminals:
            part,pin=t.split(':',1)
            if part in pinmap:declared.setdefault(name,set()).add((refs[part],next(str(k) for k,v in pinmap[part].items() if v==pin)))
    for name,port in ports.items():
        for i,net in enumerate(port['nets'],1):declared.setdefault(net,set()).add((port['ref'],str(i)))
    flags={n for n in native if n not in declared}
    assert all(n.startswith('unconnected-') for n in flags),flags
    for name,nodes in declared.items():
        real={x for x in native[name] if not x[0].startswith('#')}
        assert real==nodes,(name,real^nodes)
    gpios=[x['gpio'] for x in c['pines'].values()];assert len(gpios)==len(set(gpios)) and not set(gpios)&{0,3,45,46,19,20,26,27,28,29,30,31,32,33,34,35,36,37}
    q5=read('data/control-coordinado-q5.json');perfil=(ROOT/'firmware/gtwind_c3_q5/perfil.h').read_text();ajustes=(ROOT/'firmware/gtwind_c3_q5/ajustes_q5.h').read_text()
    assert c['pines']['latido_wdi']['gpio']==q5['latido']['gpio']==4 and re.search(r'\bWDI=4\b',perfil)
    assert 'HABILITAR_BANCO_SECO=false' in ajustes and 'HABILITAR_WDI=false' in ajustes and q5['latido']['habilitar_salida'] is False
    assert 2*q5['latido']['semiperiodo_ms']+q5['latido']['pausa_max_ms']<f['watchdog']['timeout_ms']['min']
    for name in ('erc','erc-sistema'):
        r=json.loads((out/(name+'.json')).read_text())
        assert not r['ignored_checks'] and not any(s['violations'] for s in r.get('sheets',[])),name
    placement=json.loads((eda/'colocacion.json').read_text())
    # Routed four-layer board: native DRC with refilled planes, every severity reported, nothing ignored or excluded.
    drc=json.loads((out/'drc.json').read_text());route=json.loads((out/'ruteo.json').read_text())
    assert not drc['violations'] and not drc['unconnected_items'] and not drc['schematic_parity'] and not drc.get('ignored_checks'),'DRC'
    assert route['ruteada'] and not route['fallos'] and route['capas_cobre']==4
    get=lambda o,k:next((x for x in o if isinstance(x,list) and x[0]==k),None)
    pcb=parse((eda/'gtwind-c3-q6.kicad_pcb').read_text())
    copper=[str(x[1]) for x in get(pcb,'layers')[1:] if str(x[1]).endswith('.Cu')];assert copper==['F.Cu','In1.Cu','In2.Cu','B.Cu'],copper
    zones={str(get(z,'layer')[1]):z for z in pcb if isinstance(z,list) and z[0]=='zone'}
    assert {l:str(get(z,'net')[1]) for l,z in zones.items()}=={'In1.Cu':'/GND','In2.Cu':'/+3V3_LOGICA'}
    # One connected filled island per plane: no orphan copper and no split return path.
    islands={l:sum(1 for x in z if isinstance(x,list) and x[0]=='filled_polygon') for l,z in zones.items()};assert islands=={'In1.Cu':1,'In2.Cu':1},islands
    tracks=[x for x in pcb if isinstance(x,list) and x[0]=='segment'];vias=[x for x in pcb if isinstance(x,list) and x[0]=='via']
    # Signals stay on the outer layers; nothing but the two planes uses the inner ones.
    assert len(tracks)==route['segmentos'] and len(vias)==route['vias'] and {str(get(x,'layer')[1]) for x in tracks}<={'F.Cu','B.Cu'}
    assert min(float(get(x,'width')[1]) for x in tracks)>=.18
    assert all(float(get(x,'width')[1])>=.5 for x in tracks if str(get(x,'net')[1]).startswith('/+12'))
    smd={n:sum(1 for v in json.loads((eda/'pads-redes.json').read_text()) if v['net']==n and not v['through']) for n in ('GND','+3V3_LOGICA')}
    for item in route['enlaces']:
        if item.get('plano_interior'):assert item['pads_smd_con_via']==smd[item['net']] and item['vias_al_plano']>0,item
    return dict(componentes=len(ps),componentes_nuevos=len(q['componentes']),sustituidos=len(q['sustituciones']),pads=len(json.loads((eda/'pads-redes.json').read_text())),
        redes_declaradas=len(declared),netlist_nativa_coincide=True,pines_contra_ficha=sum(len(v[2]) for v in FUNCIONES.values()),gpio_sin_conflicto=True,
        gpio_wdi=4,firmware_q5_con_permisos_off=True,ERC_placa=0,ERC_sistema=0,exclusiones=0,cortesias_sin_solape=True,
        tamano_mm=placement['tamano_mm'],placa_ruteada=True,capas_cobre=4,DRC_ejecutado=True,
        DRC=dict(infracciones=0,sin_conectar=0,paridad=0,exclusiones=0,planos=islands,segmentos=len(tracks),vias=len(vias)),encaje_arnes=False,ensayos_fisicos=0,fabricacion_liberada=False)

def modelo():
    q=resolve();f=read('data/fichas-corte-q6.json');q4=read('data/corte-independiente-q4.json')
    assert f['watchdog']['timeout_ms']==q4['watchdog']['timeout_ms'] and f['watchdog']['pulso_fallo_ms']==q4['watchdog']['pulso_fallo_ms']
    t=tiempos(q,f);tq=t['cualificacion_ms'];wd=f['watchdog']['timeout_ms'];rst=f['watchdog']['pulso_fallo_ms']
    assert t['dos_flancos_por_duracion']['margen_ms']>0 and tq['min']>=q4['supuestos_ms']['estabilidad']
    static=analisis_estatico(q,f);assert all(v['superado'] for v in static.values() if isinstance(v,dict) and 'superado' in v),static
    corners=[(a,b,c) for a in wd.values() for b in rst.values() for c in tq.values()];steps=0
    def run(events,corner,**kw):
        nonlocal steps
        rows=comparar(q4,events,*corner,**kw);steps+=len(rows);return rows
    def refine(rows):
        bad=[r for r in rows if (r['en_circuito'] and not r['en_contrato']) or (r['permiso_circuito'] and not r['armado_contrato'])]
        assert not bad,bad[:3]
    for corner in corners:
        base,press=secuencia_base(corner[2])
        rows=run(base,corner);refine(rows)
        assert rows[press-1]['cualificado'] and not rows[press-1]['permiso_circuito'] and rows[press]['permiso_circuito']
        assert not any(r['en_circuito'] for r in rows[:press+120]) and all(r['en_circuito'] and r['en_contrato'] for r in rows[press+121:])
        # Every cut cause clears the memory at once; its recovery never re-energises.
        for key in ('fault_n','pg_hardware','reset_n','logica_valida','buck_valido','vigilante_listo'):
            rows=run(base+[(press+300,{key:False}),(press+301,{key:True})],corner);refine(rows)
            assert rows[press+299]['en_circuito'] and not any(r['en_circuito'] or r['permiso_circuito'] for r in rows[press+300:]),key
        # Fault simultaneous with the press dominates; the later release does not arm.
        rows=run([(t0,ch) for t0,ch in base if t0<press]+latido(press,press+600)+[(press,{'rearme_fisico':True,'fault_n':False}),(press+1,{'fault_n':True}),(press+80,{'rearme_fisico':False}),(press+120,{'peticion':True})],corner)
        refine(rows);assert not any(r['permiso_circuito'] for r in rows)
        # Contact bounce: one arming, never a disarm, no energy without a request.
        bounce=[(press+k,{'rearme_fisico':k%2==0}) for k in range(0,12)]
        rows=run([e for e in base if e[0]<press or 'wdi' in e[1]]+bounce,corner);refine(rows)
        assert all(r['permiso_circuito'] for r in rows[press:]) and not any(r['en_circuito'] for r in rows)
    # Controller stopped with request high: off exactly at the watchdog limit, and no rearm while dead.
    limits=[]
    for a in wd.values():
        corner=(a,rst['typ'],tq['min']);base,press=secuencia_base(corner[2]);stop=press+400
        alive=[e for e in base if not ('wdi' in e[1] and e[0]>stop)]
        last=max(t0 for t0,ch in alive if ch.get('wdi') is False)
        tries=[(last+a+rst['typ']+k,{'rearme_fisico':bool(i%2==0)}) for i,k in enumerate(range(5,2600,97))]
        rows=run(alive+[(last+a+rst['typ']+1,{'peticion':False})]+tries,corner);refine(rows)
        off=next(r['t_ms'] for r in rows if r['t_ms']>last and not r['en_circuito'])
        assert off-last==a and not any(r['permiso_circuito'] for r in rows[off:])
        limits.append(off-last)
    # Never-alive and single-edge heartbeats cannot qualify at the shortest timer.
    dead=0
    for a in wd.values():
        for b in rst.values():
            corner=(a,b,tq['min'])
            for press in range(300,300+2*(a+b)+tq['min'],37):
                rows=run([(0,{}),(press,{'rearme_fisico':True}),(press+60,{'rearme_fisico':False}),(press+90,{'peticion':True}),(press+200,{})],corner)
                assert not any(r['permiso_circuito'] or r['en_circuito'] for r in rows);dead+=1
            for s in (10,a//2,a-5):
                fall=a+b+s
                for press in range(a+b,fall+a+40,23):
                    rows=run([(0,{}),(fall-1,{'wdi':True}),(fall,{'wdi':False}),(press,{'rearme_fisico':True}),(press+200,{})],corner)
                    assert not any(r['permiso_circuito'] for r in rows);dead+=1
    corner=(wd['typ'],rst['typ'],tq['typ'])
    # Held button never arms; an early press restarts the wait; request stuck high blocks.
    beat=latido(1,3*tq['max']+2000)
    rows=run([(0,{'rearme_fisico':True})]+beat,corner);assert not any(r['permiso_circuito'] for r in rows)
    release=1000
    rows=run([(0,{'rearme_fisico':True})]+beat+[(release,{'rearme_fisico':False}),(release+tq['typ']-5,{'rearme_fisico':True}),(release+tq['typ']+40,{'rearme_fisico':False}),(release+tq['typ']+45+tq['typ'],{'rearme_fisico':True})],corner)
    refine(rows);assert not any(r['permiso_circuito'] for r in rows[:release+2*tq['typ']+45]) and rows[release+2*tq['typ']+45]['permiso_circuito']
    rows=run([(0,{'peticion':True})]+beat+[(k,{'rearme_fisico':i%2==0}) for i,k in enumerate(range(900,3*tq['max'],211))],corner)
    refine(rows);assert not any(r['permiso_circuito'] or r['en_circuito'] for r in rows)
    # Random histories with a live heartbeat: the circuit never grants what the contract denies.
    rng=random.Random(61010);armed=0;trials=60
    for _ in range(trials):
        c3=rng.choice(corners);end=rng.randrange(4500,7500);used=set();events=[(0,{})]+latido(1,end)
        def at():
            while True:
                x=rng.randrange(5,end-5)
                if x not in used:used.add(x);return x
        level=dict(rearme_fisico=False,peticion=False)
        for x in sorted(at() for _ in range(rng.randrange(8,22))):
            key=rng.choice(('rearme_fisico','rearme_fisico','peticion','peticion','fault_n','pg_hardware','reset_n','buck_valido'))
            if key in level:level[key]=not level[key];events.append((x,{key:level[key]}))
            else:
                events.append((x,{key:False}));y=x+rng.choice((1,3,25,140))
                if y<end-5 and y not in used:used.add(y);events.append((y,{key:True}))
                else:events.append((end-2,{key:True}))
        rows=run(events,c3);refine(rows)
        armed+=sum(1 for a0,b0 in zip(rows,rows[1:]) if b0['permiso_circuito'] and not a0['permiso_circuito'])
    assert armed>=5,armed
    # Declared deviations, pinned so that a later change of behaviour is noticed.
    a=wd['max'];corner=(a,rst['typ'],tq['min']);base,press=secuencia_base(corner[2]);stop=press-60
    alive=[e for e in base if not ('wdi' in e[1] and e[0]>stop)];last=max(t0 for t0,ch in alive if ch.get('wdi') is False)
    assert q4['supuestos_ms']['periodo_latido_max']<press-last<a
    rows=run([e for e in alive if 'peticion' not in e[1]]+[(press+5,{'peticion':True}),(last+a+300,{})],corner)
    extra=[r['t_ms'] for r in rows if r['en_circuito'] and not r['en_contrato']]
    assert extra and min(extra)>=press and max(extra)<last+a and not any(r['en_circuito'] or r['permiso_circuito'] for r in rows[last+a:])
    recency=dict(rearme_admitido_ms_tras_ultimo_flanco=press-last,contrato_ms=q4['supuestos_ms']['periodo_latido_max'],en_adicional_ms=len(extra),corte_a_ms_del_ultimo_flanco=a)
    corner=(wd['typ'],rst['typ'],tq['typ']);base,press=secuencia_base(corner[2])
    rows=run(base+[(press+300,{'peticion':None}),(press+320,{'peticion':True}),(press+500,{})],corner)
    assert not rows[press+310]['en_circuito'] and rows[press+330]['en_circuito'] and not rows[press+330]['en_contrato']
    both=[e for e in base if 'peticion' not in e[1]]+[(press,{'peticion':True})]
    assert run(both,corner,simultaneo='rearme_primero')[press+1]['en_circuito'] and not any(r['permiso_circuito'] for r in run(both,corner,simultaneo='peticion_primero'))
    return dict(esquinas_temporales=len(corners),pasos_ms=steps,historias_aleatorias=trials,rearmes_en_aleatorias=armed,intentos_sin_latido=dead,
        refinamiento_contrato_q4=True,corte_tras_ultimo_flanco_ms=limits,tiempos=t,analisis_estatico=static,mapeo_entradas=MAPEO,
        desviaciones_declaradas=dict(recencia_latido=recency,peticion_indeterminada='resuelta como baja por RREQ; el permiso no se borra',
            simultaneidad='petición y rearme en el mismo instante: el orden por debajo de la reacción del temporizador no está definido',
            pulsos_cortos=static['pulso_minimo_no_reiniciado']),
        naturaleza='Modelo lógico a 1 ms y cotas analíticas de ficha; sin lecturas ni tiempos instalados')

def main():
    q=resolve();out=ROOT/q['salida'];report=dict(revision='C3-Q6',electrica=electrica(),modelo=modelo())
    dump(out/'verificacion-q6.json',report);print(json.dumps(dict(revision='C3-Q6',electrica=report['electrica'],pasos_ms=report['modelo']['pasos_ms']),ensure_ascii=False))
if __name__=='__main__':main()
