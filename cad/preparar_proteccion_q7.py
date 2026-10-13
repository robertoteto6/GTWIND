"""Independent Q7 board candidate: Q6 netlist plus input, 5 V and tachometer protection from JSON.

Never writes Q6/Q3/E1 sources. The delta (parts, nets, ports, placement, copper
classes) is data in data/proteccion-potencia-q7.json; this module only applies and checks it.
"""
import copy,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CONFIG=ROOT/'data/proteccion-potencia-q7.json'
OUTPUT='outputs/proteccion-potencia-q7-20261012'
EDA='electronica/c3-q7'
FIRMWARE='firmware/gtwind_c3_q5'
PINES={'HTSSOP-16-PWP':17,'WSON-6-DRV':7,'SMA':2,'SOT-23':3,'R-0805':2,'C-0805':2,'TP-1mm':1}
PREFIJOS={'R-0805':'R','C-0805':'C','TP-1mm':'TP','SMA':'D','SOT-23':'D'}
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def resolve():
    q=read(CONFIG)
    if (q['revision'],q['salida'],q['eda'],q['firmware'],q['mecanica'],q['electronica_referencia'])!=('C3-Q7',OUTPUT,EDA,FIRMWARE,'C3-M12','C3-E1'):
        raise RuntimeError('Q7 requiere revisión, referencias y carpetas independientes declaradas')
    if any(q[k] is not False for k in ('sustituye_referencia','fabricacion_liberada','niebla_habilitada','habilitar_banco_seco','habilitar_wdi')):
        raise RuntimeError('Q7 requiere niebla, banco seco, WDI y fabricación deshabilitados')
    if any(v is not None for v in q['medidas'].values()):
        raise RuntimeError('Q7 no incorpora lecturas; usar un expediente de ensayo separado')
    for s in q['fuentes']:
        path=(ROOT/s['ruta']).resolve()
        if not path.is_relative_to(ROOT):raise RuntimeError('Fuente Q7 fuera del proyecto')
        if not path.is_file() or sha(path)!=s['sha256']:raise RuntimeError('Fuente Q7 alterada: '+s['ruta'])
    return q

def configuration():
    q=resolve()
    from preparar_corte_q6 import configuration as base
    c,ps,ports=base();c=copy.deepcopy(c)
    c.update(revision='C3-Q7',fecha=q['fecha'],salida=q['salida'],firmware=q['firmware']+'/gtwind_c3_q5.ino',sustituye_referencia=False,base_electrica='C3-Q6')
    c['placa'].update(ruteada=False,DRC_ejecutado=False,ERC_ejecutado=False,fabricacion_liberada=False)
    ns={n['nombre']:list(n['terminales']) for n in c['redes']}
    byid={p['id']:p for p in ps}
    # Q6 parts keep their place and value unless the change is declared here.
    for name,value in q['valores'].items():
        byid[name]['value']=value
        next(x for x in c['componentes'] if x['id']==name)['especificacion']=value+' (C3-Q7)'
    for name,at in q['recolocaciones'].items():byid[name]['at']=at
    for item in q['componentes']:
        kind=item['kind'];prefix=PREFIJOS.get(kind,'U')
        num=max([int(p['ref'][len(prefix):]) for p in ps if p['ref'].startswith(prefix) and p['ref'][len(prefix):].isdigit()],default=0)+1
        ps.append(dict(id=item['id'],ref=prefix+str(num),kind=kind,value=item['value'],at=item['at'],pinmap={i:str(i) for i in range(1,PINES[kind]+1)}))
        c['componentes'].append(dict(id=item['id'],nombre=item['id'],referencia=item.get('referencia'),cantidad=1,unidad='ud',especificacion=item.get('especificacion',item['value']),precio_unitario_eur=None,fuente=item.get('fuente'),estado='Candidato C3-Q7'))
    # A moved terminal leaves its Q6 net; a net left empty disappears.
    for terminal,name in q['traslados'].items():
        old=next(n for n,ts in ns.items() if terminal in ts);ns[old].remove(terminal);ns.setdefault(name,[]).append(terminal)
    for name,terminals in q['redes'].items():
        if name in ns and not set(q['traslados'].values())&{name}:raise RuntimeError('Red Q7 ya existente: '+name)
        ns.setdefault(name,[]);ns[name]+=terminals
    for name,terminals in q['ampliaciones'].items():ns[name]+=terminals
    ns={n:ts for n,ts in ns.items() if ts}
    for name,port in q['puertos'].items():
        ports[name]=dict(id=name,ref=port['ref'],at=port['at'],vertical=port['vertical'],nets=port['nets'])
    c['terminales_nc']+=q['terminales_nc']
    c['redes']=[dict(nombre=n,terminales=ts) for n,ts in ns.items()]
    c['referencias_placa'].update({p['id']:p['ref'] for p in ps});c['referencias_placa'].update({n:p['ref'] for n,p in q['puertos'].items()})
    c['interfaces_arnes']['HENTRADA']={'1':'+12V_ENTRADA','2':'+12V_PROTEGIDO'}
    c['alimentacion'].update(proteccion_inversion_polaridad_diseniada=True,
        entrada='ENTRADA12 -> F12 -> J8 -> TPS26600 (inversión, sobretensión, subtensión, límite) -> J9 -> FFAN/FLED/FBUCK/FCTRL',
        mist='FBUCK -> TSR 1-2450 -> TPS25200 (corte y limitación de sobretensión) -> TPS2553DBVR-1 -> Grove original')
    c['protecciones']['proteccion_mist']['proteccion_sobretension_5v']=True
    c['tacometro']['proteccion_inversion_o_12v_en_tach']=True
    c['tacometro']['circuito']+='; Q7: serie 10 kΩ y zener BZX84-C5V1 a GND en la entrada del Schmitt'
    c['controles_abiertos']=[x for x in c['controles_abiertos'] if not x.startswith('Polaridad entrada')]+[
        'Q7 candidato: dos hilos de 2 A (J8/J9) entre F12, placa y fusibles de rama sin recorrido ni conector comprobados en M12',
        'Q7: umbrales, límite de corriente, rampa y disipación del interruptor de entrada calculados de ficha, sin medir; consumo real de las ramas desconocido',
        'Q7: tensiones máximas admisibles de ventilador, tiras LED y transductor no registradas; el corte por sobretensión no se contrasta con ellas']
    c['fuentes_inmutables']=q['fuentes'];c['fabricacion_liberada']=False
    check(c,ps,ports)
    return c,ps,ports

def check(c,ps,ports):
    # Every pad of every placed part is either on exactly one net or declared NC.
    owner={}
    for n in c['redes']:
        for t in n['terminales']:
            if t in owner:raise RuntimeError('Terminal en dos redes: '+t)
            owner[t]=n['nombre']
    nc=set(c['terminales_nc'])
    for p in ps:
        for v in p['pinmap'].values():
            t=p['id']+':'+v
            if (t in owner)==(t in nc):raise RuntimeError('Terminal sin red única o NC: '+t)
    names={n['nombre'] for n in c['redes']}
    for name,p in ports.items():
        if not set(p['nets'])<=names:raise RuntimeError('Puerto con red desconocida: '+name)
    ids=[p['id'] for p in ps];refs=[p['ref'] for p in ps]+[p['ref'] for p in ports.values()]
    if len(ids)!=len(set(ids)) or len(refs)!=len(set(refs)):raise RuntimeError('Identificadores o referencias duplicados')

def main():
    import electronica_q7_base as b
    c,ps,ports=configuration();b.EDA.mkdir(parents=True,exist_ok=True);b.OUT.mkdir(parents=True,exist_ok=True)
    pads=b.make_board(c,ps,ports);b.make_schematic(c,ps,ports,pads)
    b.dump(ROOT/'data/c3-electronica-q7-resuelta.json',c)
    print('Q7: '+str(len(ps))+' componentes, '+str(len(pads))+' pads; Q6, Q3 y E1 preservados')
if __name__=='__main__':main()
