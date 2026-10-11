"""Independent Q6 board candidate: Q3 netlist plus the Q4 cutoff blocks from JSON.

Never writes Q3/E1 sources. The delta (parts, nets, ports, placement) is data in
data/corte-circuito-q6.json; this module only applies and checks it.
"""
import copy,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CONFIG=ROOT/'data/corte-circuito-q6.json'
OUTPUT='outputs/corte-circuito-q6-20261010'
EDA='electronica/c3-q6'
FIRMWARE='firmware/gtwind_c3_q5'
PINES={'VSON-8-DRB':9,'SM8-DCT':8,'SOT-23-6':6,'SOT-23-5':5,'R-0805':2,'C-0805':2,'TP-1mm':1}
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def resolve():
    q=read(CONFIG)
    if (q['revision'],q['salida'],q['eda'],q['firmware'],q['mecanica'],q['electronica_referencia'])!=('C3-Q6',OUTPUT,EDA,FIRMWARE,'C3-M12','C3-E1'):
        raise RuntimeError('Q6 requiere revisión, referencias y carpetas independientes declaradas')
    if any(q[k] is not False for k in ('sustituye_referencia','fabricacion_liberada','niebla_habilitada','habilitar_banco_seco','habilitar_wdi')):
        raise RuntimeError('Q6 requiere niebla, banco seco, WDI y fabricación deshabilitados')
    if any(v is not None for v in q['medidas'].values()):
        raise RuntimeError('Q6 no incorpora lecturas; usar un expediente de ensayo separado')
    if q['gpio_wdi']['gpio']!=4:
        raise RuntimeError('Q6 sólo admite GPIO4 para WDI; revisar perfiles para otro pinout')
    for s in q['fuentes']:
        path=(ROOT/s['ruta']).resolve()
        if not path.is_relative_to(ROOT):raise RuntimeError('Fuente Q6 fuera del proyecto')
        if not path.is_file() or sha(path)!=s['sha256']:raise RuntimeError('Fuente Q6 alterada: '+s['ruta'])
    return q

def configuration():
    q=resolve()
    from preparar_grove_q3 import configuration as base
    c,ps,ports=base();c=copy.deepcopy(c)
    c.update(revision='C3-Q6',fecha=q['fecha'],salida=q['salida'],firmware=q['firmware']+'/gtwind_c3_q5.ino',sustituye_referencia=False,base_electrica='C3-Q3')
    c['placa'].update(ruteada=False,DRC_ejecutado=False,ERC_ejecutado=False,fabricacion_liberada=False)
    ns={n['nombre']:list(n['terminales']) for n in c['redes']}
    for change in q['sustituciones']:
        old=change['id_anterior'];part=next(p for p in ps if p['id']==old)
        part.update(id=change['id'],kind=change['kind'],value=change['value'],pinmap={i:str(i) for i in range(1,change['pines']+1)})
        for ts in ns.values():ts[:]=[t for t in ts if not t.startswith(old+':')]
        c['referencias_placa'].pop(old);c['componentes']=[x for x in c['componentes'] if x['id']!=old]
        c['componentes'].append(dict(id=change['id'],nombre=change['id'],referencia=change['referencia'],cantidad=1,unidad='ud',especificacion=change['especificacion'],precio_unitario_eur=None,fuente=None,estado='Candidato C3-Q6'))
    for item in q['componentes']:
        kind=item['kind'];prefix={'R-0805':'R','C-0805':'C','TP-1mm':'TP'}.get(kind,'U')
        num=max([int(p['ref'][len(prefix):]) for p in ps if p['ref'].startswith(prefix) and p['ref'][len(prefix):].isdigit()],default=0)+1
        ps.append(dict(id=item['id'],ref=prefix+str(num),kind=kind,value=item['value'],at=item['at'],pinmap={i:str(i) for i in range(1,PINES[kind]+1)}))
        c['componentes'].append(dict(id=item['id'],nombre=item['id'],referencia=item.get('referencia'),cantidad=1,unidad='ud',especificacion=item.get('especificacion',item['value']),precio_unitario_eur=None,fuente=None,estado='Candidato C3-Q6'))
    for name,terminals in q['redes'].items():
        if name in ns:raise RuntimeError('Red Q6 ya existente: '+name)
        ns[name]=list(terminals)
    for name,terminals in q['ampliaciones'].items():ns[name]+=terminals
    for name,port in q['puertos'].items():
        ports[name]=dict(id=name,ref=port['ref'],at=port['at'],vertical=port['vertical'],nets=port['nets'])
    c['terminales_nc']+=q['terminales_nc']
    c['redes']=[dict(nombre=n,terminales=ts) for n,ts in ns.items()]
    c['referencias_placa'].update({p['id']:p['ref'] for p in ps});c['referencias_placa'].update({n:p['ref'] for n,p in q['puertos'].items()})
    wdi={k:q['gpio_wdi'][k] for k in ('gpio','etiqueta_nano','header','posicion')}
    c['pines']['latido_wdi']=wdi;c['nano_terminales']['latido_wdi']=wdi
    c['interfaces_arnes']['HCORTE']={'1':'WDI','2':'REARME_ALIM','3':'REARME_RAW'}
    c['controles_abiertos']+=['Q6 candidato: hilo WDI, pulsador de rearme y su recorrido en M12 sin comprobar',
        'RST del MCU sin cablear: el reset se cubre por pull-down de petición y vigilante; alta impedancia de GPIO9 en reset pendiente de confirmar en ambos perfiles',
        'Tiempos de cualificación, pulso CLK, corte y descarga sin medir; rampas de alimentación sin validar']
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
    import electronica_q6_base as b
    c,ps,ports=configuration();b.EDA.mkdir(parents=True,exist_ok=True);b.OUT.mkdir(parents=True,exist_ok=True)
    pads=b.make_board(c,ps,ports);b.make_schematic(c,ps,ports,pads)
    b.dump(ROOT/'data/c3-electronica-q6-resuelta.json',c)
    print('Q6: '+str(len(ps))+' componentes, '+str(len(pads))+' pads; Q3 y E1 preservados')
if __name__=='__main__':main()
