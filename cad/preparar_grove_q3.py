"""Independent native PCB candidate; never writes the preserved E1 reference."""
import copy,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CONFIG=ROOT/'data/electronica-grove-q3.json'
OUTPUT='outputs/electronica-grove-q3-20261008'
EDA='electronica/c3-q3'
FIRMWARE='firmware/gtwind_c3_q3'
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def resolve():
    q=read(CONFIG)
    if (q['revision'],q['salida'],q['eda'],q['firmware'])!=('C3-Q3',OUTPUT,EDA,FIRMWARE):
        raise RuntimeError('Q3 requiere revisión y carpetas independientes declaradas')
    if q['habilitar_banco_seco'] is not False or q['niebla_habilitada'] is not False:
        raise RuntimeError('Q3 requiere niebla y prueba seca deshabilitadas')
    from supervision_grove_q2 import validate_params
    validate_params(q['supuestos_temporales_ms'])
    if any(v>=2**31 for v in q['supuestos_temporales_ms'].values()):
        raise RuntimeError('Tiempos Q3 fuera del dominio uint32')
    if (q['gpio_nuevos']['peticion_grove']['gpio'],q['gpio_nuevos']['fault_grove_n']['gpio'])!=(9,2):
        raise RuntimeError('Q3 sólo admite GPIO9/2; revisar perfiles para otro pinout')
    for s in q['fuentes']:
        if not (ROOT/s['ruta']).resolve().is_relative_to(ROOT):raise RuntimeError('Fuente Q3 fuera del proyecto')
        if sha(ROOT/s['ruta'])!=s['sha256']:raise RuntimeError('Fuente Q3 alterada: '+s['ruta'])
    return q

def configuration():
    q=resolve();c=copy.deepcopy(read(ROOT/'data/c3-electronica.json'))
    placed=copy.deepcopy(read(ROOT/'electronica/c3-e1/colocacion.json'))
    ps=placed['componentes'];ports=placed['puertos']
    for p in ps:p['pinmap']={int(k):v for k,v in p['pinmap'].items()};p.pop('courtyard',None)
    c.update(revision='C3-Q3',fecha=q['fecha'],salida=q['salida'],firmware=q['firmware']+'/gtwind_c3_q3.ino',sustituye_referencia=False,base_mecanica='C3-M12',geometria_base='C3-M12')
    c['placa'].update(ruteada=False,DRC_ejecutado=False,ERC_ejecutado=False,fabricacion_liberada=False)
    ns={n['nombre']:n['terminales'] for n in c['redes']}
    ns['+5V_BUCK'].remove('UMIST:3')
    # Replace the single-supply buffer to isolate the Grove signal when either rail is off.
    for ts in ns.values():ts[:]=[t for t in ts if not t.startswith('BUFMIST:')]
    ns['GND']+=['BUFMIST:2']
    ns['+3V3_LOGICA']+=['BUFMIST:1','BUFMIST:5']
    ns['+5V_MIST']+=['BUFMIST:6']
    ns['MIST_MANDO']+=['BUFMIST:3'];ns['MIST_SIG']+=['BUFMIST:4']
    c['terminales_nc'].remove('UMIST:4');c['terminales_nc'].append('FAULTBUF:1')
    additions=[
        ('GROVEAND','SOT-23-5','SN74LVC1G08DBVR',[74,20],{1:'1',2:'2',3:'3',4:'4',5:'5'}),
        ('FAULTBUF','SOT-23-5','SN74LVC1G17DBVR',[74,14],{1:'1',2:'2',3:'3',4:'4',5:'5'}),
        ('RREQ','R-0805','10k 1%',[74,23],{1:'1',2:'2'}),
        ('RGENLOW','R-0805','10k 1%',[78,20],{1:'1',2:'2'}),
        ('RFAULTUP','R-0805','10k 1%',[74,11],{1:'1',2:'2'}),
        ('RFAULTLOW','R-0805','10k 1%',[78,14],{1:'1',2:'2'}),
        ('CGROVEAND','C-0805','100n',[74,17],{1:'1',2:'2'}),
        ('CFAULTBUF','C-0805','100n',[78,11],{1:'1',2:'2'}),
        ('CMISTLOGIC','C-0805','100n',[33,18],{1:'1',2:'2'}),
    ]
    for id,kind,value,at,pinmap in additions:
        prefix='R' if kind=='R-0805' else 'C' if kind=='C-0805' else 'U'
        num=max(int(p['ref'][1:]) for p in ps if p['ref'].startswith(prefix))+1
        ps.append(dict(id=id,ref=prefix+str(num),kind=kind,value=value,at=at,pinmap=pinmap))
    for p in ps:
        if p['id']=='BUFMIST':p.update(kind='SOT-23-6',value='SN74LVC1T45DBVR',pinmap={i:str(i) for i in range(1,7)})
    ns['+3V3_LOGICA']+=['GROVEAND:5','FAULTBUF:5','CGROVEAND:1','CFAULTBUF:1','CMISTLOGIC:1']
    ns['GND']+=['GROVEAND:3','FAULTBUF:3','RREQ:2','RGENLOW:2','RFAULTLOW:2','CGROVEAND:2','CFAULTBUF:2','CMISTLOGIC:2']
    ns['PG_LOGICA']+=['GROVEAND:2']
    ns['+5V_BUCK']+=['RFAULTUP:1']
    ns['GROVE_REQ']=['MCU:D6','GROVEAND:1','RREQ:1']
    ns['GROVE_EN']=['GROVEAND:4','UMIST:3','RGENLOW:1']
    ns['GROVE_FAULT_RAW_N']=['UMIST:4','RFAULTUP:2','FAULTBUF:2']
    ns['GROVE_FAULT_N']=['FAULTBUF:4','MCU:A1','RFAULTLOW:1']
    ports['JGROVESUP']=dict(id='JGROVESUP',ref='J6',at=[72,5],vertical=True,nets=['GROVE_REQ','GROVE_FAULT_N'])
    c['redes']=[dict(nombre=n,terminales=ts) for n,ts in ns.items()]
    c['referencias_placa'].update({p['id']:p['ref'] for p in ps});c['referencias_placa']['JGROVESUP']='J6'
    c['pines'].update(q['gpio_nuevos']);c['nano_terminales'].update(q['gpio_nuevos'])
    c['interfaces_arnes']['HGROVESUP']={'1':'GROVE_REQ','2':'GROVE_FAULT_N'}
    c['controles_abiertos']+=['Q3 candidato sin encaje de dos hilos extra ni ensayo de caída gradual de rail','Captura ISR y watchdog de tarea: no hay enclavamiento ni watchdog externo','GPIO2/9 N16R8 por número; carrier real pendiente']
    for comp in c['componentes']:
        if comp['id']=='BUFMIST':comp.update(referencia='TI SN74LVC1T45DBVR',especificacion='VCCA 3,3 V; VCCB +5V_MIST; DIR 3,3 V; A GPIO6, B Grove SIG; aislamiento cuando un rail=0 V',fuente='https://www.ti.com/lit/ds/symlink/sn74lvc1t45.pdf')
    for id,kind,value,at,pinmap in additions:
        c['componentes'].append(dict(id=id,nombre=id,referencia='TI '+value if id in ('GROVEAND','FAULTBUF') else None,cantidad=1,unidad='ud',especificacion=value,precio_unitario_eur=None,fuente=None,estado='Candidato C3-Q3'))
    c['fuentes_inmutables']=q['fuentes'];c['fabricacion_liberada']=False
    return c,ps,ports

def main():
    import electronica_q3_base as b
    c,ps,ports=configuration();b.EDA.mkdir(parents=True,exist_ok=True);b.OUT.mkdir(parents=True,exist_ok=True)
    pads=b.make_board(c,ps,ports);b.make_schematic(c,ps,ports,pads)
    b.dump(ROOT/'data/c3-electronica-q3-resuelta.json',c)
    # The candidate uses the same timings as the executable Q2 model.
    q=resolve();values=q['supuestos_temporales_ms']
    names=['estabilidad_ms','en_bajo_rearme_ms','confirmacion_fault_alto_ms','espera_rearme_max_ms','observacion_arranque_ms','ciclo_seco_max_ms']
    text='#pragma once\n#include <stdint.h>\nnamespace AjustesGroveQ3 {\n'
    text+='constexpr bool HABILITAR_BANCO_SECO = false;\n'
    for name in names:text+=f'constexpr uint32_t {name} = {values[name]};\n'
    text+='}\n'
    (ROOT/'firmware/gtwind_c3_q3/ajustes_grove.h').write_text(text)
    print('Q3: '+str(len(ps))+' componentes, '+str(len(pads))+' pads; E1 preservado')
if __name__=='__main__':main()
