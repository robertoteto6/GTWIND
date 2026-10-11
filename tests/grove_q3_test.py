"""Check native topology, actual firmware port against Q2, and immutable inputs."""
import itertools,json,os,random,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'cad'))
from preparar_grove_q3 import resolve,configuration
from supervision_grove_q2 import Supervisor,Inputs,scenarios
from electronica_q3_base import parse,child,dump
STATES=['SIN_ALIMENTACION','ESTABILIZANDO','ESPERA','ARRANQUE_SECO','LISTO_SECO','FALLO','REARME']
def firmware_test():
    q=resolve();p=q['supuestos_temporales_ms'];vectors=[];expected=[];count=0
    def trace(events,base=0):
        nonlocal count
        m=Supervisor(p);count+=1
        for index,(t,values) in enumerate(events):
            vals={k:False if v is None else v for k,v in values.items()}
            i=Inputs(**vals);report=m.step(t+base,i)
            ordered=[i.logica,i.buck,i.pg,i.fault_n,i.banco_seco,i.boton,i.fallo_capturado,i.reset]
            vectors.append(' '.join(map(str,[int(index==0),(t+base)%2**32,*map(int,ordered)])))
            expected.append((STATES.index(report['estado']),int(report['en_modelado'])))
    for case in scenarios(p):trace([(r['ms'],r['entradas']) for r in case['traza']])
    trace([(0,{}),(100,{}),(101,{'boton':True}),(102,{}),(151,{}),(1101,{})],2**32-120)
    events=[{},dict(boton=True),dict(pg=False),dict(fault_n=False),dict(fallo_capturado=True),dict(reset=True),dict(banco_seco=False)]
    for combo in itertools.product(events,repeat=4):
        trace([(0,{}),(100,{}),(101,{'boton':True}),(102,{})]+[(103+25*k,ev) for k,ev in enumerate(combo)])
    rng=random.Random(31008)
    for _ in range(300):
        t=0;seq=[]
        for k in range(25):
            t+=rng.choice([1,20,50,100,500,1000]);seq.append((t,rng.choice(events)))
        trace(seq)
    with tempfile.TemporaryDirectory(prefix='gtwind-q3-host-') as d:
        binary=Path(d)/'test';compiler=os.environ.get('GTWIND_CXX','clang++')
        subprocess.run([compiler,'-std=c++11','-Wall','-Wextra','-Werror',str(ROOT/'tests/grove_q3_test.cpp'),'-o',str(binary)],check=True)
        result=subprocess.run([str(binary)],input='\n'.join(vectors)+'\n',capture_output=True,text=True,check=True)
        actual=[tuple(map(int,line.split())) for line in result.stdout.splitlines()]
        if actual!=expected:
            bad=next(i for i,(a,b) in enumerate(zip(actual,expected)) if a!=b)
            raise AssertionError(('Divergencia Q2/C++',bad,vectors[bad],actual[bad],expected[bad]))
    return dict(secuencias=count,pasos=len(vectors),paridad_modelo_q2=True,rollover_ms=True,escritura_final=32,niebla=False,banco_seco_habilitado=False,isr_ejecutada=False)
def native_test():
    q=resolve();c,ps,ports=configuration();eda=ROOT/q['eda'];out=ROOT/q['salida']
    pcb=parse((eda/'gtwind-c3-q3.kicad_pcb').read_text());expected=json.loads((eda/'pads-redes.json').read_text());actual={}
    for f in pcb:
        if not isinstance(f,list) or f[0]!='footprint':continue
        props={str(x[1]):x[2] for x in f if isinstance(x,list) and x[0]=='property'}
        for pad in f:
            if isinstance(pad,list) and pad[0]=='pad' and str(pad[1]):
                actual[(props.get('Reference'),int(pad[1]))]=str(child(pad,'net')[-1])
    for p in expected:
        assert actual[(p['ref'],p['pad'])]==('/'+p['net'] if p['net'] else 'unconnected-('+p['ref']+'-Pad'+str(p['pad'])+')'),p
    nets={n['nombre']:set(n['terminales']) for n in c['redes']}
    ts=[t for n in c['redes'] for t in n['terminales']];assert len(ts)==len(set(ts))
    assert 'UMIST:3' not in nets['+5V_BUCK'] and 'UMIST:4' not in c['terminales_nc']
    assert nets['GROVE_EN']=={'GROVEAND:4','UMIST:3','RGENLOW:1'}
    assert nets['GROVE_FAULT_RAW_N']=={'UMIST:4','RFAULTUP:2','FAULTBUF:2'}
    assert nets['GROVE_FAULT_N']=={'FAULTBUF:4','MCU:A1','RFAULTLOW:1'}
    assert {'BUFMIST:1','BUFMIST:5'}<=nets['+3V3_LOGICA'] and 'BUFMIST:6' in nets['+5V_MIST']
    gpios=[x['gpio'] for x in c['pines'].values()];assert len(gpios)==len(set(gpios)) and not set(gpios)&{0,3,45,46,19,20,26,27,28,29,30,31,32,33,34,35,36,37}
    assert c['placa']['tamano_mm']==[85,30]
    for name in ('erc','erc-sistema','drc'):
        r=json.loads((out/(name+'.json')).read_text())
        assert not r['ignored_checks'] and not r.get('violations') and not r.get('unconnected_items') and not r.get('schematic_parity')
        assert not any(s['violations'] for s in r.get('sheets',[])),name
    return dict(componentes=len(ps),pads=len(expected),gpio_sin_conflicto=True,correspondencia=True,ERC_placa=0,ERC_sistema=0,DRC=0,exclusiones=0,encaje_arnes=False,ensayos_fisicos=0,fabricacion_liberada=False)
def main():
    q=resolve();out=ROOT/q['salida'];report=dict(revision='C3-Q3',firmware=firmware_test(),electrica=native_test())
    dump(out/'verificacion-q3.json',report);print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
