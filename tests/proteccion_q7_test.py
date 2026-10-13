"""Q7: declared protection circuit against Q6, datasheet pin tables, native netlist, board and calculated margins."""
import json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'cad'))
from preparar_proteccion_q7 import resolve,configuration
from preparar_corte_q6 import configuration as configuration_q6
from electronica_q7_base import parse,dump

def read(p):return json.loads((ROOT/p).read_text())

# Function expected on each pin, to be found under that number in the fixed datasheet pin table.
FUNCIONES={'UIN':('interruptor_entrada','pinout_pwp',{1:'IN',2:'IN',3:'UVLO',4:'NC',5:'OVP',6:'MODE',7:'SHDN',8:'RTN',9:'GND',10:'IMON',11:'ILIM',12:'dVdT',13:'NC',14:'FLT',15:'OUT',16:'OUT'}),
    'UOVP5':('proteccion_5v','pinout_drv',{1:'OUT',2:'ILIM',3:'FAULT',4:'EN',5:'GND',6:'IN'}),
    'DTACH':('zener_tacometro','pinout_sot23',{1:'ánodo',2:'sin conexión',3:'cátodo'})}
CIRCUITO={'+12V_ENTRADA':{'F12:salida','UIN:1','UIN:2','CIN12:2','DTVS:1','RUV1:1'},
    '+12V_PROTEGIDO':{'UIN:15','UIN:16','COUT12:1','FFAN:entrada','FLED:entrada','FBUCK:entrada','FCTRL:entrada'},
    'UIN_UVLO':{'UIN:3','RUV1:2','RUV2:1'},'UIN_OVP':{'UIN:5','RUV2:2','RUV3:1'},
    'UIN_RTN':{'UIN:8','UIN:17','RUV3:2','RMODE:2','RILIM12:2','RIMON:2','CDVDT:2'},'UIN_MODE':{'UIN:6','RMODE:1'},
    'UIN_ILIM':{'UIN:11','RILIM12:1'},'UIN_IMON':{'UIN:10','RIMON:1','TPIMON:1'},'UIN_DVDT':{'UIN:12','CDVDT:1'},
    '+5V_BUCK_BRUTO':{'DCDC:3','UOVP5:6','CIN5:1'},'OVP5_ILIM':{'UOVP5:2','RILIM5:1'}}
AMPLIADAS={'GND':{'UIN:9','CIN12:1','DTVS:2','COUT12:2','UOVP5:5','UOVP5:7','CIN5:2','RILIM5:2','DTACH:1','TPGND:1'},'+5V_BUCK':{'UOVP5:1','TP5V:1'},
    '+3V3_LOGICA':{'UOVP5:4'},'TACH_FILTRADO':{'DTACH:3'},'VALIDO':{'TPVAL:1'},'CUALIFICADO':{'TPCUAL:1'},'GROVE_EN':{'TPEN:1'},'WDO_N':{'TPWDO:1'},'PG_LOGICA':{'TPPG:1'}}
RETIRADOS={'+12V_FUSIBLE':{'F12:salida','FFAN:entrada','FLED:entrada','FBUCK:entrada','FCTRL:entrada'},'+5V_BUCK':{'DCDC:3'}}

def electrica():
    q=resolve();c,ps,ports=configuration();c6,ps6,ports6=configuration_q6();f=read('data/fichas-proteccion-q7.json');out=ROOT/q['salida'];eda=ROOT/q['eda']
    nets={n['nombre']:set(n['terminales']) for n in c['redes']};nets6={n['nombre']:set(n['terminales']) for n in c6['redes']}
    for name,expected in CIRCUITO.items():assert nets[name]==expected,(name,nets[name]^expected)
    # Everything Q6 connected stays connected the same way, apart from the declared moves and additions:
    # the cutoff logic that Q6 checked against the Q4 contract is not touched.
    for name,terminals in nets6.items():
        expected=terminals-RETIRADOS.get(name,set())|AMPLIADAS.get(name,set())
        assert nets.get(name,set())==expected,(name,nets.get(name,set())^expected)
    assert set(nets)-set(nets6)==set(CIRCUITO) and set(nets6)-set(nets)=={'+12V_FUSIBLE'}
    # RTN is the device reference: joining it to ground would disable the reverse-polarity block.
    assert not nets['UIN_RTN']&nets['GND'] and {'UIN:8','UIN:17'}<=nets['UIN_RTN'] and 'UIN:9' in nets['GND']
    assert {'UIN:4','UIN:7','UIN:13','UIN:14','UOVP5:3','DTACH:2'}<=set(c['terminales_nc'])
    for part,(key,table,pins) in FUNCIONES.items():
        assert {int(k):v for k,v in f[key][table].items() if int(k) in pins}==pins,part
    owner={t:n for n,ts in nets.items() for t in ts}
    assert owner['UOVP5:4']=='+3V3_LOGICA' and owner['UOVP5:6']=='+5V_BUCK_BRUTO' and owner['UMIST:1']=='+5V_BUCK' and owner['RSUPH:1']=='+5V_BUCK'
    assert owner['DTACH:3']==owner['UBUF:3']=='TACH_FILTRADO' and owner['RTACHS:2']=='TACH_FILTRADO' and owner['RTACHS:1']=='TACH_RAW'
    # Q6 parts keep value and place unless declared; new parts carry the declared values.
    by={p['id']:p for p in ps};by6={p['id']:p for p in ps6}
    for name,p in by6.items():
        assert by[name]['kind']==p['kind'] and by[name]['at']==q['recolocaciones'].get(name,p['at']) and by[name]['value']==q['valores'].get(name,p['value']),name
    assert by['RTACHS']['value'].startswith('10k') and set(q['recolocaciones'])=={'RILIM'} and set(q['valores'])=={'RTACHS'}
    e=q['entrada']['divisor_ohm'];assert (by['RUV1']['value'],by['RUV2']['value'],by['RUV3']['value'])==('100k 1%','4k42 1%','9k09 1%') and (e['RUV1'],e['RUV2'],e['RUV3'])==(100000,4420,9090)
    assert by['RILIM12']['value']=='6k04 1%' and q['entrada']['rilim_ohm']==6040 and by['RILIM5']['value']=='80k6 1%' and q['rail_5v']['rilim_ohm']==80600
    assert by['RMODE']['value']=='402k 1%' and by['UIN']['value']=='TPS26600PWPR' and by['UOVP5']['value']=='TPS25200DRVR' and by['DTVS']['value']=='SMAJ26CA'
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
    gpios=[x['gpio'] for x in c['pines'].values()];assert len(gpios)==len(set(gpios)) and c['pines']==c6['pines']
    ajustes=(ROOT/'firmware/gtwind_c3_q5/ajustes_q5.h').read_text();perfil=(ROOT/'firmware/gtwind_c3_q5/perfil.h').read_text()
    assert 'HABILITAR_BANCO_SECO=false' in ajustes and 'HABILITAR_WDI=false' in ajustes and re.search(r'\bWDI=4\b',perfil)
    assert f['datos_medidos'] is None and all(v is None for v in q['medidas'].values())
    for name in ('erc','erc-sistema'):
        r=json.loads((out/(name+'.json')).read_text())
        assert not r['ignored_checks'] and not any(s['violations'] for s in r.get('sheets',[])),name
    placement=json.loads((eda/'colocacion.json').read_text())
    # Routed four-layer board: native DRC with refilled planes, every severity reported, nothing ignored or excluded.
    drc=json.loads((out/'drc.json').read_text());route=json.loads((out/'ruteo.json').read_text())
    assert not drc['violations'] and not drc['unconnected_items'] and not drc['schematic_parity'] and not drc.get('ignored_checks'),'DRC'
    assert route['ruteada'] and not route['fallos'] and route['capas_cobre']==4
    get=lambda o,k:next((x for x in o if isinstance(x,list) and x[0]==k),None)
    pcb=parse((eda/'gtwind-c3-q7.kicad_pcb').read_text())
    copper=[str(x[1]) for x in get(pcb,'layers')[1:] if str(x[1]).endswith('.Cu')];assert copper==['F.Cu','In1.Cu','In2.Cu','B.Cu'],copper
    zones={str(get(z,'layer')[1]):z for z in pcb if isinstance(z,list) and z[0]=='zone'}
    assert {l:str(get(z,'net')[1]) for l,z in zones.items()}=={'In1.Cu':'/GND','In2.Cu':'/+3V3_LOGICA','B.Cu':'/UIN_RTN'}
    # The bottom RTN area is heat-sinking copper of the switch reference, never part of ground.
    bottom=zones.pop('B.Cu');assert sum(1 for x in bottom if isinstance(x,list) and x[0]=='filled_polygon')==1 and route['vias_termicas']==len(q['termica_entrada']['vias_mm'])==9
    islands={l:sum(1 for x in z if isinstance(x,list) and x[0]=='filled_polygon') for l,z in zones.items()};assert islands=={'In1.Cu':1,'In2.Cu':1},islands
    # Through-hole pads join the planes by thermal spokes; the setting must survive KiCad's own save.
    assert all(str(get(z,'connect_pads')[1])=='thru_hole_only' for z in zones.values())
    tracks=[x for x in pcb if isinstance(x,list) and x[0]=='segment'];vias=[x for x in pcb if isinstance(x,list) and x[0]=='via']
    assert len(tracks)==route['segmentos'] and len(vias)==route['vias'] and {str(get(x,'layer')[1]) for x in tracks}<={'F.Cu','B.Cu'}
    assert min(float(get(x,'width')[1]) for x in tracks)>=.18
    # No Q6 supply net lost width, and the 1 A switched LED return is no longer a signal track.
    widest=lambda n:max(float(get(x,'width')[1]) for x in tracks if str(get(x,'net')[1])=='/'+n)
    assert all(widest(n)>=.5 for n in ('+12V_FAN_PRE_CORTE','+12V_FAN','+12V_BUCK','+12V_LED','LED_NEG_CONMUTADO')) and widest('+12V_ENTRADA')==widest('+12V_PROTEGIDO')==1.0
    load=[x for x in route['enlaces_directos'] if x['hasta'] in ('UIN:1','UIN:16')]
    assert len(load)==2 and all(x['vias']==0 and x['capas']==['F.Cu'] and x['ancho_mm']==1.0 for x in load),load
    smd={n:sum(1 for v in json.loads((eda/'pads-redes.json').read_text()) if v['net']==n and not v['through']) for n in ('GND','+3V3_LOGICA')}
    for item in route['enlaces']:
        if item.get('plano_interior'):assert item['pads_smd_con_via']==smd[item['net']] and item['vias_al_plano']>0,item
    return dict(componentes=len(ps),componentes_nuevos=len(q['componentes']),componentes_q6_conservados=len(ps6),revalorados=sorted(q['valores']),recolocados=sorted(q['recolocaciones']),
        pads=len(json.loads((eda/'pads-redes.json').read_text())),redes_nuevas=sorted(CIRCUITO),redes_q6_sin_cambios=len(nets6)-len(AMPLIADAS)-1,
        netlist_nativa_coincide=True,pines_contra_ficha=sum(len(v[2]) for v in FUNCIONES.values()),gpio_sin_cambios=True,firmware_q5_con_permisos_off=True,
        ERC_placa=0,ERC_sistema=0,exclusiones=0,tamano_mm=placement['tamano_mm'],placa_ruteada=True,capas_cobre=4,DRC_ejecutado=True,
        DRC=dict(infracciones=0,sin_conectar=0,paridad=0,exclusiones=0,planos=islands,segmentos=len(tracks),vias=len(vias)),
        alivio_termico_pasantes=True,caminos_de_carga=load,encaje_arnes=False,ensayos_fisicos=0,fabricacion_liberada=False)

def margenes():
    q=resolve();a=read(q['salida']+'/analisis-potencia.json');v=q['alimentacion_estudiada']['tension_v']
    assert a['resultado']=='superado' and not a['criterios_no_cumplidos']
    th=a['umbrales_entrada'];lim=a['corriente_entrada']['limite_a']
    # Pinned windows: a later change of divider, limit or clamp is noticed even if it still meets its criterion.
    assert v['max']<th['sobretension_bajada_v']['min']<th['sobretension_subida_v']['min'] and 14<th['sobretension_subida_v']['min'] and th['sobretension_subida_v']['max']<16
    assert th['subtension_bajada_v']['min']>8.5 and th['subtension_subida_v']['max']<v['min']
    assert 1.8<lim['min'] and lim['max']<2.2 and 1.5<a['corriente_entrada']['rampa_ms']<3
    assert a['tvs']['criterios']['no_conduce_hasta_el_corte'] and a['rail_5v']['limitacion_salida_v']['max']==5.55 and a['tacometro']['tension_falta_max_v']==5.4
    c=a['cobre'];assert all(n['calentamiento_c']<=q['cobre']['calentamiento_max_c'] and n['camino_de_carga_a_ancho_completo'] for n in c['redes'].values())
    assert c['redes']['LED_NEG_CONMUTADO']['anchos_ruteados_mm']==[0.5]
    heat=a['termica_entrada'];assert heat['vias_bajo_la_almohadilla']==9 and heat['cobre_rtn_inferior_mm2']>=q['termica_entrada']['area_min_mm2']
    assert heat['estimacion']['con_vias_y_cobre_c_w']<heat['estimacion']['sin_vias_ni_cobre_c_w'] and set(a['planos'])=={'In1.Cu','In2.Cu'}
    for plane in a['planos'].values():assert plane['paso_garantizado_mm']>=q['planos']['paso_minimo_mm'] and not plane['pads_sin_alivio'] and plane['poligonos']==1
    return dict(sobretension_subida_v=th['sobretension_subida_v'],sobretension_bajada_v=th['sobretension_bajada_v'],subtension_subida_v=th['subtension_subida_v'],
        limite_a=lim,rampa_ms=a['corriente_entrada']['rampa_ms'],termica_entrada=dict(vias=heat['vias_bajo_la_almohadilla'],cobre_rtn_inferior_mm2=heat['cobre_rtn_inferior_mm2'],estimacion_c_w=[heat['estimacion']['sin_vias_ni_cobre_c_w'],heat['estimacion']['con_vias_y_cobre_c_w']]),limitacion_5v=a['rail_5v']['limitacion_salida_v'],
        calentamiento_max_c=max(n['calentamiento_c'] for n in c['redes'].values()),paso_planos_mm={l:p['paso_garantizado_mm'] for l,p in a['planos'].items()},
        criterios_comprobados=sum(len(b['criterios']) for b in a.values() if isinstance(b,dict) and 'criterios' in b)+sum(len(p['criterios']) for p in a['planos'].values()),
        naturaleza='Cotas calculadas de ficha y de la placa; sin lecturas')

def main():
    q=resolve();out=ROOT/q['salida'];report=dict(revision='C3-Q7',electrica=electrica(),margenes=margenes())
    dump(out/'verificacion-q7.json',report);print(json.dumps(dict(revision='C3-Q7',componentes=report['electrica']['componentes'],DRC=report['electrica']['DRC'],margenes=report['margenes']['criterios_comprobados']),ensure_ascii=False))
if __name__=='__main__':main()
