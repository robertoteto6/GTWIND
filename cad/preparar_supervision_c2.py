"""C2-E5: supply interlock, conditioned tach and dry firmware; no hardware access."""
import copy
import hashlib
import itertools
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs/c2-supervision-20261003'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def dump(p, obj):
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n')


def configuration():
    c = copy.deepcopy(json.loads((ROOT/'data/c2-interfaz.json').read_text()))
    c.update(revision='C2-E5', base_electrica='C2-E4', salida=str(OUT.relative_to(ROOT)),
             alcance='Corte candidato de alimentación fan, supervisión buck y recepción de tacómetro; sin PCB fabricable',
             firmware='firmware/gtwind_c2_e5/gtwind_c2_e5.ino')
    # RTACH ceases to be a pull-up from USB. It becomes the upper tach divider.
    c['alias_partidas']['RPULL'] = ['RSIG', 'RGATE', 'RPWMGATE']
    for p in c['componentes']:
        if p['id'] == 'RPULL':
            p.update(cantidad=3, especificacion='3 × 10 kΩ: RSIG, RGATE y RPWMGATE a GND; RTACH sustituido por divisor C2-E5')
        if p['id'] == 'PBOARD':
            p['especificacion'] = '40×25 mm es reserva histórica; sin layout ni garantía de encaje tras C2-E5'
        if p['id'] == 'QPWM':
            p['nombre'] = 'MOSFET de PWM'
    sources = {x['archivo'].removesuffix('.pdf'): x['url'] for x in json.loads((OUT/'fuentes/fuentes.json').read_text())}
    additions = [
        ('USUP','Supervisor buck','TI TPS3808G01DBVR','tps3808','VDD desde USB; SENSE divisor 100k/10k 0,1 %; CT abierto; /MR a VDD'),
        ('UBUF','Buffer doble Schmitt','TI SN74LVC2G17DBVR','sn74lvc2g17','Canal 1 /RESET a PG; canal 2 TACH filtrado a D7; alimentación USB'),
        ('UAND','Permiso fan','TI SN74LVC1G08DBVR','sn74lvc1g08','D5 AND PG; alimentación USB; salida a QEN'),
        ('QFAN','Corte de positivo fan','AOS AO3401A','ao3401a','P-MOS: S a FFAN, D al fan; G por divisor 47k/47k hacia QEN'),
        ('QEN','Accionamiento del corte','AOS AO3400A',None,'N-MOS: S GND, D al divisor QFAN, G a UAND por 330 Ω'),
        ('RSUPH','Divisor SENSE superior',None,'tps3808','100 kΩ / 0,1 % desde +5V_BUCK'),
        ('RSUPL','Divisor SENSE inferior',None,'tps3808','10 kΩ / 0,1 % a GND'),
        ('RPG','Pull-up /RESET',None,'tps3808','10 kΩ a +5V_LOGICA; antes de Schmitt'),
        ('REN','Entrada permiso por defecto',None,'sn74lvc1g08','10 kΩ de D5 a GND'),
        ('RGEN','Resistencia gate QEN',None,None,'330 Ω / 1 %'),
        ('RGPEN','Gate QEN por defecto',None,None,'10 kΩ / 1 % a GND'),
        ('RFANH','Gate-source QFAN',None,'ao3401a','47 kΩ / 1 %'),
        ('RFANL','Gate QFAN a drain QEN',None,'ao3401a','47 kΩ / 1 %; limita |VGS| nominal a ~6 V'),
        ('RDIS','Descarga pasiva fan',None,None,'100 kΩ entre +12V_FAN y GND; sin tiempo de descarga validado'),
        ('RTACH','Divisor TACH superior',None,None,'33 kΩ / 1 % desde +12V_FAN conmutado; sin pull-up USB'),
        ('RTACHL','Divisor TACH inferior',None,None,'18 kΩ / 1 % a GND'),
        ('RTACHS','Serie filtro TACH',None,None,'1 kΩ / 1 % a entrada Schmitt'),
        ('CTACH','Filtro TACH',None,None,'1 nF C0G ≥25 V / 5 % a GND, candidato; ruido real pendiente'),
        ('CSUP','Desacoplo supervisor',None,'tps3808','100 nF X7R ≥10 V; referencia/capacidad efectiva pendientes'),
        ('CBUF2','Desacoplo Schmitt',None,'sn74lvc2g17','100 nF X7R ≥10 V'),
        ('CAND','Desacoplo AND',None,'sn74lvc1g08','100 nF X7R ≥10 V'),
    ]
    for ident, name, ref, source, spec in additions:
        c['componentes'].append(dict(id=ident,nombre=name,referencia=ref,cantidad=1,unidad='ud',
            especificacion=spec,fuente=sources.get(source),estado='Candidato C2-E5; sin montaje',
            precio_unitario_eur=None,observacion_precio=None))
    next(p for p in c['componentes'] if p['id']=='QEN')['fuente']='https://www.aosmd.com/sites/default/files/res/datasheets/AO3400A.pdf'
    nets = {n['nombre']: n['terminales'] for n in c['redes']}
    nets.pop('TACH_PENDIENTE')
    nets['+5V_LOGICA'].remove('RTACH:2')
    nets['+5V_LOGICA'] += ['USUP:6','USUP:3','UBUF:5','UAND:5','RPG:2','CSUP:1','CBUF2:1','CAND:1']
    nets['GND'] += ['USUP:2','UBUF:2','UAND:3','QEN:S','RSUPL:2','REN:2','RGPEN:2',
                    'RDIS:2','RTACHL:2','CTACH:2','CSUP:2','CBUF2:2','CAND:2']
    nets['+5V_BUCK'] += ['RSUPH:1']
    nets['+12V_FAN'][:] = ['QFAN:D','FAN:2','RTACH:1','RDIS:1']
    nets.update({
        '+12V_FAN_PRE_CORTE':['FFAN:salida','QFAN:S','RFANH:1'],
        'FAN_GATE_P':['QFAN:G','RFANH:2','RFANL:1'],
        'FAN_GATE_RETORNO':['RFANL:2','QEN:D'],
        'BUCK_SENSE':['RSUPH:2','RSUPL:1','USUP:5'],
        'PG_RAW':['USUP:1','RPG:1','UBUF:1'],
        'PG_LOGICA':['UBUF:6','UNO:D8','UAND:2'],
        'FAN_PERMISO':['UNO:D5','UAND:1','REN:1'],
        'FAN_PERMISO_AND':['UAND:4','RGEN:1'],
        'FAN_GATE_N':['RGEN:2','QEN:G','RGPEN:1'],
        'TACH_RAW':['FAN:3','RTACH:2','RTACHL:1','RTACHS:1'],
        'TACH_FILTRADO':['RTACHS:2','CTACH:1','UBUF:3'],
        'TACH_LOGICA':['UBUF:4','UNO:D7'],
    })
    c['redes'] = [dict(nombre=n,terminales=p) for n,p in nets.items()]
    c['terminales_nc'].append('USUP:4')
    c['precios'].update(total_vitrina_eur=None,criterio='62 partidas C2-E5; tres precios heredados, sin nuevas cotizaciones; Excel E2 histórico')
    c['alimentacion']['pwm'].update(
        buck_ausente_con_12v_presentes='USUP/UBUF/UAND retiran alimentación fan en el modelo estático; transición pendiente',
        permiso_adicional='D5 AND PG, con QEN/AO3401A en positivo de fan',
        parada_fisica_verificada=False)
    c['supervision'] = dict(umbral_nominal_buck_v=4.455, alimentacion='USB, no buck',
        PG_pin=8,FAN_ENABLE_pin=5, corte_fan_al_perder_usb_o_buck='Candidato, validado sólo como redes/lógica estática',
        usb_brownout_validado=False, cortocircuito_mosfet_cubierto=False, sobretension_buck_cubierta=False,
        rearme_hardware='Automático tras histéresis + retardo; no es enclavamiento físico',
        rearme_software='Fallo registrado requiere alimentación correcta y reconocimiento; segunda pulsación inicia')
    c['tacometro'] = dict(circuito='Divisor desde rail fan conmutado + RC + Schmitt USB',
        salida_fan='Colector/drain abierto es una hipótesis por confirmar con ARCTIC o medición',
        pulsos_por_vuelta=None,uso='Contar flancos, no convertir a RPM', conexion_directa_uno=False,
        tension_logica_estudiada_v=[4.5,5.5], tension_rail_fan_estudiada_v=[11,12.36],
        proteccion_inversion_o_12v_en_tach=False)
    c['controles_abiertos'] = [
        'Prueba de secuencias USB/buck/12V, brownout, pulso breve y watchdog; corte estático no valida transitorios',
        'Confirmar tacómetro ARCTIC: tipo de salida, VOL/corriente, pulsos/vuelta y cable con masa',
        'Grove: tensión admitida, arranque, condensadores y sobretensión por fallo buck',
        'PCB, footprints, arnés, EMC, temperatura y transitorios del corte de fan; reserva 40×25 mm no aprobada',
        'Coordinación de fusibles, entrada/polaridad/retención y cotización de 62 partidas',
        'Medidas vaso/transductor, miniatura e impresora para finalizar fabricación',
    ]
    return c


def calculations():
    thresholds = []
    for high,low,vit,bias in itertools.product([99900,100100],[9990,10010],[.405*.98,.405*1.02],[-25e-9,25e-9]):
        falling = vit*(1+high/low)+bias*high
        # Datasheet maximum hysteresis G01 is 3% of threshold.
        rising = vit*1.03*(1+high/low)+bias*high
        thresholds.append(dict(rhigh=high,rlow=low,vit=vit,bias_a=bias,falling_v=falling,rising_v=rising))
    tach=[]
    for rail,high,low,leak in itertools.product([11,12,12.36],[33000*.99,33000*1.01],
                                               [18000*.99,18000*1.01],[-5e-6,5e-6]):
        rth=high*low/(high+low)+1010
        v=rail*low/(high+low)-leak*rth
        tach.append(dict(rail_v=rail,upper_ohm=high,lower_ohm=low,leak_a=leak,high_v=v,
                         tau_s=rth*1.05e-9))
    gates=[]
    for rail,rh,rl in itertools.product([11,12,12.36],[47000*.99,47000*1.01],[47000*.99,47000*1.01]):
        gates.append(dict(rail_v=rail,vgs_abs_v=rail*rh/(rh+rl),divider_current_a=rail/(rh+rl)))
    states=[]
    for fan12,usb,buck,permit,pwm in itertools.product([False,True],[False,True],[False,True],
                                                     ['bajo','alto','libre/reset'],['alto','bajo']):
        powered=fan12 and usb and buck and permit=='alto'
        states.append(dict(fan12=fan12,usb=usb,buck=buck,D5=permit,D9=pwm,
            fan_alimentado=powered,peticion_pct=(0 if pwm=='alto' else 100) if powered else None,
            nota='Lógica estática; rail válido/ausente. No incluye brownout, cargas capacitivas ni giro residual'))
    return dict(revision='C2-E5',umbrales=thresholds,escenarios_tach=tach,escenarios_gate=gates,estados=states,
        umbral_nominal_v=.405*11, umbral_min_v=min(x['falling_v'] for x in thresholds),
        umbral_max_v=max(x['falling_v'] for x in thresholds),rearme_max_v=max(x['rising_v'] for x in thresholds),
        tach_alto_min_v=min(x['high_v'] for x in tach),tach_alto_max_v=max(x['high_v'] for x in tach),
        tach_bajo_max_v=.8+5e-6*1010,tach_vtplus_max_ficha_5_5_v=3.7,tach_vtminus_min_ficha_4_5_v=1.1,
        gate_off_v_por_ioff_max=10e-6*10100, gate_on_min_v=3.8*9900/(9900+333.3),
        fan_caida_qfan_nominal25c_v=.33*.060,fan_perdida_qfan_nominal25c_w=.33**2*.060,
        delay_rearme_ct_abierto_ms=[12,20,28], consumo_total_actualizado=False,
        nota_consumo='Reservas auxiliares E4 históricas; nuevas ramas USB y 12V no incluidas en su subtotal. Medir/actualizar balance antes de PCB.',
        simulacion_electrica=False,ensayos_fisicos=0)


def verify(c,a):
    assert len(c['componentes']) == len({p['id'] for p in c['componentes']}) == 62
    pins={}
    for n in c['redes']:
        for pin in n['terminales']:
            assert pin not in pins, pin
            pins[pin]=n['nombre']
    assert not set(c['terminales_nc']) & set(pins)
    assert len(set(c['terminales_nc'])) == len(c['terminales_nc'])
    for name,count in [('USUP',6),('UBUF',6),('UAND',5),('UMIST',6),('ISOPWM',8)]:
        assert {f'{name}:{i}' for i in range(1,count+1)} <= set(pins)|set(c['terminales_nc'])
    assert pins['FAN:2']==pins['QFAN:D']!='+12V_FAN_PRE_CORTE'
    assert pins['QFAN:S']==pins['FFAN:salida']=='+12V_FAN_PRE_CORTE'
    assert pins['USUP:6']==pins['UAND:5']==pins['UBUF:5']=='+5V_LOGICA'
    assert pins['USUP:5']!=pins['USUP:6']
    assert pins['FAN:3']!=pins['UNO:D7']
    assert pins['RTACH:1']==pins['FAN:2']
    assert a['rearme_max_v']<4.87
    assert a['tach_alto_min_v']>3.7 and a['tach_alto_max_v']<5.5
    assert a['tach_bajo_max_v']<1.1
    assert a['gate_off_v_por_ioff_max']<.65 and a['gate_on_min_v']>2.5
    assert all(4.5<s['vgs_abs_v']<12 for s in a['escenarios_gate'])
    assert len(a['estados'])==48
    assert all(not s['fan_alimentado'] for s in a['estados'] if not s['buck'] or not s['usb'] or s['D5']!='alto')
    assert sum(s['fan_alimentado'] for s in a['estados'])==2
    # Compare previous archived files against their original manifests.
    for folder in ['c2-interfaz-20261003','c2-alimentacion-20261003','01a1015c-b590-73d0-8893-10f483f62665']:
        for entry in json.loads((ROOT/'outputs'/folder/'manifest.json').read_text())['archivos']:
            if entry['ruta'] in ['README.md','cad/README.md','data/README.md']: continue
            assert sha(ROOT/entry['ruta'])==entry['sha256'],entry['ruta']
    catalog=json.loads((ROOT/'outputs/c2-vitrina-completa-20261003/catalogo.json').read_text())
    for p in catalog['piezas']:
        assert sha(ROOT/'outputs/c2-vitrina-completa-20261003/3d'/p['archivo'])==p['sha256']
    assert 'HABILITAR_NIEBLA = false' in (ROOT/'firmware/gtwind_c2_e5/control.h').read_text()
    for src in json.loads((OUT/'fuentes/fuentes.json').read_text()):
        assert sha(OUT/'fuentes'/src['archivo'])==src['sha256']
    return dict(revision='C2-E5',partidas=62,redes=len(c['redes']),estados_estaticos=48,
        escenarios_umbral=len(a['umbrales']),escenarios_tach=len(a['escenarios_tach']),escenarios_gate=len(a['escenarios_gate']),
        stl_conservados=len(catalog['piezas']),revisiones_anteriores_conservadas=True,
        firmware_niebla_habilitada=False,hardware_validado=False,PCB_fabricable=False)


def software(report):
    results={}
    compiler=shutil.which('clang++') or shutil.which('g++')
    assert compiler
    with tempfile.TemporaryDirectory(prefix='gtwind-e5-tests-') as tmp:
        for name in ['control_c2_e5_test','control_c2_test','ciclo_test']:
            binary=str(Path(tmp)/name)
            subprocess.run([compiler,'-std=c++11','-Wall','-Wextra','-Werror',str(ROOT/'tests'/f'{name}.cpp'),'-o',binary],check=True,capture_output=True)
            results[name]=subprocess.check_output([binary],text=True).strip()
    report['tests']=results
    cli=shutil.which('arduino-cli') or '/Applications/Arduino IDE.app/Contents/Resources/app/lib/backend/resources/arduino-cli'
    report['compilacion_uno']=dict(compilado=False,cargado_en_placa=False)
    if Path(cli).is_file():
        with tempfile.TemporaryDirectory(prefix='gtwind-e5-build-') as tmp:
            run=subprocess.run([cli,'compile','--fqbn','arduino:avr:uno','--warnings','all','--build-path',tmp,
                                str(ROOT/'firmware/gtwind_c2_e5')],capture_output=True,text=True)
            (OUT/'compilacion-uno.txt').write_text(run.stdout+run.stderr)
            assert run.returncode==0,run.stderr
            shutil.copyfile(Path(tmp)/'gtwind_c2_e5.ino.hex',OUT/'gtwind-c2-e5-seco.hex')
            report['compilacion_uno'].update(compilado=True,sha256=sha(OUT/'gtwind-c2-e5-seco.hex'))


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    c,a=configuration(),calculations()
    report=verify(c,a)
    software(report)
    dump(ROOT/'data/c2-supervision.json',c)
    dump(OUT/'analisis-supervision.json',a)
    dump(OUT/'verificacion-supervision.json',report)
    connections=['# C2-E5 · Redes completas','', 'Esquema candidato, sin PCB ni orientación de montaje. Sustituye las redes E4.','',
                 '| Red | Terminales |','| --- | --- |']
    connections += [f"| {n['nombre']} | {', '.join(n['terminales'])} |" for n in c['redes']]
    connections += ['', 'NC: '+', '.join(c['terminales_nc'])+'.', '',
        'USUP DBV: 1 /RESET, 2 GND, 3 /MR, 4 CT abierto, 5 SENSE, 6 VDD.',
        'UBUF DBV: 1 1A (PG), 2 GND, 3 2A (TACH), 4 2Y (D7), 5 VCC, 6 1Y (D8/UAND).',
        'UAND DBV: 1 A (D5), 2 B (PG), 3 GND, 4 Y (QEN), 5 VCC.',
        'MOSFET por G/S/D: confirmar números/orientación de footprint antes de fabricar.',
        'TACH_RAW no se conecta a Uno ni a una placa base externa. Pull-up/divisor desde fan conmutado, no USB.',
        'RTACH reemplaza el antiguo pull-up de la partida RPULL; esa partida agrupa sólo tres resistencias.',
        'Masas comunes; positivos buck/USB separados. Sin aislamiento galvánico del conjunto.','']
    (OUT/'conexiones.md').write_text('\n'.join(connections))
    bom=['# C2-E5 · Lista para cotizar','', '62 partidas candidatas; precios heredados sin total cerrado.','',
         '| ID | Cantidad | Referencia | Especificación |','| --- | --- | --- | --- |']
    bom += [f"| {p['id']} | {p['cantidad'] if p['cantidad'] is not None else 'Pendiente'} {p['unidad']} | {p['referencia'] or 'Por seleccionar'} | {p['especificacion']} |" for p in c['componentes']]
    (OUT/'componentes.md').write_text('\n'.join(bom)+'\n')
    record=OUT/'registro-supervision.json'
    if not record.exists():
        names=['Secuencias USB/buck/12V y brownout','Gate/corte fan, fugas, transitorios y temperatura',
               'Tacómetro: niveles, salida, RC y ausencia USB','Fallos/rearme/watchdog en placa seca',
               'Grove: tensión, arranque y sobrecorriente','PCB, arnés y acceso a servicio']
        dump(record,dict(revision='C2-E5',pruebas=[dict(id=f'S{i:02}',nombre=n,estado='pendiente',mediciones={},evidencias=[],resultado=None)
                                                for i,n in enumerate(names,1)]))
    paths=[ROOT/'data/c2-supervision.json',ROOT/'cad/preparar_supervision_c2.py',ROOT/'docs/11-supervision-y-tacometro-c2.md',
           ROOT/'tests/control_c2_e5_test.cpp',ROOT/'firmware/README.md',ROOT/'README.md',ROOT/'cad/README.md',ROOT/'data/README.md']
    paths+=list((ROOT/'firmware/gtwind_c2_e5').glob('*'))
    paths+=sorted(p for p in OUT.rglob('*') if p.is_file() and p.suffix!='.zip' and p.name!='manifest.json')
    manifest=dict(revision='C2-E5',archivos=[dict(ruta=str(p.relative_to(ROOT)),sha256=sha(p)) for p in paths])
    dump(OUT/'manifest.json',manifest)
    with zipfile.ZipFile(OUT/'kit-supervision-c2-e5.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in paths+[OUT/'manifest.json']: z.write(p,p.relative_to(ROOT))
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
