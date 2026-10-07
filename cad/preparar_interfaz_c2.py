"""C2-E4: logical power/PWM draft and reproducible calculations; no hardware access."""
import copy
import hashlib
import json
import math
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs/c2-interfaz-20261003'
SOURCES = {
    'tps2553': 'https://www.ti.com/lit/ds/symlink/tps2553.pdf',
    'iso7710': 'https://www.ti.com/lit/ds/symlink/iso7710.pdf',
    'ao3400a': 'https://www.aosmd.com/sites/default/files/res/datasheets/AO3400A.pdf',
    'arctic': 'https://support.arctic.de/p12-pro-pst/',
    'grove': 'https://wiki.seeedstudio.com/Grove-Water_Atomization/',
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


def config():
    c = copy.deepcopy(json.loads((ROOT / 'data/c2-alimentacion.json').read_text()))
    c.update(revision='C2-E4', base_electrica='C2-E3', salida=str(OUT.relative_to(ROOT)),
             alcance='Borrador lógico de protección 5 V y PWM con USB ausente; sin PCB fabricable')
    c['componentes'] = [p for p in c['componentes'] if p['id'] != 'FMIST']
    changes = {
        'QPWM': dict(referencia='Alpha & Omega AO3400A', fuente=SOURCES['ao3400a'],
                     especificacion='MOSFET N SOT-23, drain abierto sobre FAN:4; sustituye P2N2222A. G/S/D pendientes de asociar al footprint'),
        'RB': dict(nombre='Resistencia de puerta PWM', referencia=None,
                   especificacion='RGPWM: 1,5 kΩ / 1 %, salida ISO7710 a puerta QPWM; sustituye RB 1 kΩ'),
        'RPULL': dict(especificacion='4 × 10 kΩ: RSIG a GND, RGATE LED a GND, RPWMGATE a GND y RTACH a +5V_LOGICA. RBASE desaparece'),
        'HFS': dict(cantidad=4, especificacion='4 portafusibles 2AG para F12/FFAN/FLED/FBUCK; AWG16 necesita transición a AWG22'),
        'PBOARD': dict(especificacion='Reserva 40 × 25 mm heredada; no hay pistas, footprints, bornes ni encaje completo. Revisar con ocho partidas nuevas'),
    }
    for p in c['componentes']:
        if p['id'] in changes:
            p.update(changes[p['id']], estado='Candidato C2-E4; sin montaje')
    additions = [
        ('UMIST', 'Protección electrónica 5 V', 'TI TPS2553DBVR-1', 1,
         'DBV 6 pines; EN alto, bloqueo tras sobrecorriente sostenida. No confundir con TPS2553DBVR sin -1', SOURCES['tps2553']),
        ('RILIM', 'Resistencia de límite de corriente', None, 1, '49,9 kΩ / 1 % entre ILIM y GND; candidato con arranque desconocido', SOURCES['tps2553']),
        ('CINM', 'Desacoplo entrada protección', None, 1, '100 nF cerámico ≥10 V junto a IN/GND; valor efectivo mínimo 100 nF por verificar', SOURCES['tps2553']),
        ('COUTM', 'Reserva condensador salida', None, 1, '1 µF cerámico ≥10 V candidato; capacidad real de Grove y transitorios pendientes', SOURCES['tps2553']),
        ('ISOPWM', 'Interfaz PWM con estado alto por defecto', 'TI ISO7710D', 1,
         'SOIC D-8; sin F. VCC1 Uno/USB; VCC2 +5V_BUCK antes de UMIST; GND1/GND2 comunes', SOURCES['iso7710']),
        ('CPWM1', 'Desacoplo lado lógico PWM', None, 1, '100 nF cerámico ≥10 V junto a VCC1/GND1', SOURCES['iso7710']),
        ('CPWM2', 'Desacoplo lado cargas PWM', None, 1, '100 nF cerámico ≥10 V junto a VCC2/GND2', SOURCES['iso7710']),
        ('RPWMIN', 'Resistencia entrada PWM', None, 1, '10 kΩ de IN de ISO7710 a +5V_LOGICA; reset alto por defecto', SOURCES['iso7710']),
    ]
    for ident, name, ref, qty, spec, source in additions:
        c['componentes'].append(dict(id=ident, nombre=name, referencia=ref, cantidad=qty, unidad='ud',
                                    especificacion=spec, fuente=source, estado='Candidato digital; sin montaje',
                                    precio_unitario_eur=None, observacion_precio=None))
    c['precios'].update(total_vitrina_eur=None, criterio='41 partidas C2-E4; tres precios heredados, sin cotización nueva. Excel C2-E2 histórico')
    c['protecciones']['fusibles'] = [f for f in c['protecciones']['fusibles'] if f['id'] != 'FMIST']
    c['protecciones']['proteccion_mist'] = dict(referencia='TPS2553DBVR-1', RILIM_ohm=49900, tolerancia_resistor_pct=1,
        r_on_tipica_25c_ohm=0.085, r_on_max_25c_ohm=0.095, r_on_max_menos40_a125c_ohm=0.135,
        nominal_ficha_49_9k_a=0.520, bloqueo_sobrecorriente_sostenida=True, retardo_fault_ms=[5,10],
        respuesta_corto_tipica_us=2, rearme='Cambiar EN o cortar/restaurar entrada; no mediante botón del firmware actual',
        proteccion_sobretension_5v=False, arranque_grove_validado=False, fuente=SOURCES['tps2553'])
    c['alimentacion']['rail_5v_mist_rango_verificado'] = False
    c['alimentacion']['pwm'] = dict(aislador='ISO7710D sin F', alimentacion_salida='+5V_BUCK',
        usb_ausente_con_buck_valido='Salida alta -> QPWM conduce -> PWM ventilador bajo -> petición 0 %',
        buck_ausente_con_12v_presentes='Sin estado garantizado; PWM abierto y giro máximo posibles',
        aislamiento_galvanico_del_sistema=False, polaridad_firmware_cambia=False, parada_fisica_verificada=False)
    # Replace the changed nets, merge all ground aliases, and leave the tachometer pending.
    remove = {'MIST_SIG_PULLDOWN','LED_GATE_PULLDOWN','PWM_MANDO_INVERTIDO','PWM_BASE','PWM_FAN'}
    c['redes'] = [n for n in c['redes'] if n['nombre'] not in remove]
    nets = {n['nombre']: n['terminales'] for n in c['redes']}
    nets['GND'].remove('QPWM:E')
    nets['GND'] += ['QPWM:S','RSIG:2','RGATE:2','RPWMGATE:2','UMIST:2','RILIM:2',
                    'CINM:2','COUTM:2','ISOPWM:4','ISOPWM:5','CPWM1:2','CPWM2:2']
    nets['+5V_LOGICA'].remove('RBASE:2')
    nets['+5V_LOGICA'] += ['ISOPWM:1','ISOPWM:3','CPWM1:1','RPWMIN:2']
    nets['+5V_BUCK'][:] = ['DCDC:3','UMIST:1','UMIST:3','CINM:1','ISOPWM:8','CPWM2:1']
    nets['+5V_MIST'].remove('FMIST:salida')
    nets['+5V_MIST'] += ['UMIST:6','COUTM:1']
    c['redes'] += [
        dict(nombre='PWM_MANDO_INVERTIDO', terminales=['UNO:D9','ISOPWM:2','RPWMIN:1']),
        dict(nombre='PWM_SALIDA_AISLADOR', terminales=['ISOPWM:6','RGPWM:1']),
        dict(nombre='PWM_GATE', terminales=['RGPWM:2','QPWM:G','RPWMGATE:1']),
        dict(nombre='PWM_FAN', terminales=['QPWM:D','FAN:4']),
        dict(nombre='MIST_ILIM', terminales=['UMIST:5','RILIM:1']),
    ]
    c['terminales_nc'] = ['UMIST:4','ISOPWM:7','J12:3','JLED:3','JLED:4']
    c['alias_partidas'] = dict(RB=['RGPWM'], RPULL=['RSIG','RGATE','RPWMGATE','RTACH'])
    c['conectores']['nota_j5'] = 'Interno; pin 2 después de UMIST. No existe FMIST en esta revisión'
    c['controles_abiertos'] = [
        'Grove: rango de tensión admisible, consumo, impulso de arranque y capacidad interna',
        'Fallo de buck con 12 V presentes, brownout USB y retorno por tacómetro por resolver',
        'Disparo/rearme electrónico y estados SIG durante pérdida parcial de alimentación',
        'PCB, footprints, temperaturas, EMC, terminales, empalmes y espacio de servicio',
        'Coordinación de los cuatro fusibles restantes e inversión/sobretensión no desarrolladas',
        'Cotización de 41 partidas y actualización del Excel histórico',
        'Interfaz de vaso/mecha/transductor y perfil de impresión sin medidas suficientes',
    ]
    return c


def wire_resistance(length, temperature):
    return 0.0175 * (1 + 0.00393 * (temperature - 20)) * 2 * length / 0.33


def limit_bounds(resistor_kohm=49.9, tolerance=0.01):
    # TI equation (1), page 15: process/temperature envelopes + resistor tolerance.
    return dict(min_a=25230/(resistor_kohm*(1+tolerance))**1.016/1000,
                nominal_a=23950/resistor_kohm**0.977/1000,
                max_a=22980/(resistor_kohm*(1-tolerance))**0.94/1000)


def constant_power(v_source, resistance, power, auxiliary_current):
    a = v_source - resistance * auxiliary_current
    discriminant = a*a - 4*resistance*power
    if discriminant < 0:
        return None
    v = (a+math.sqrt(discriminant))/2
    return dict(tension_v=v, corriente_a=power/v+auxiliary_current)


def calculations():
    scenarios = []
    for current in [.36,.4,.44]:
        for length in [.1,.15,.5]:
            for r_switch in [.085,.095,.135]:
                for temperature in [20,60]:
                    r_wire = wire_resistance(length,temperature)
                    drop = (current+.002)*(r_wire+r_switch)
                    scenarios.append(dict(grove_corriente_supuesta_a=current, auxiliar_mist_reserva_a=.002,
                        longitud_ida_m=length, temperatura_cobre_supuesta_c=temperature,
                        resistencia_switch_ohm=r_switch, resistencia_cable_ohm=r_wire,
                        caida_v=drop, v_grove_buck5=5-drop, v_grove_buck4_87=4.87-drop))
    reference_wire = wire_resistance(.5,20)
    previous_drop = .4*(.343+reference_wire)
    comparison = dict(longitud_ida_m=.5, corriente_a=.4, temperatura_cobre_c=20,
        caida_e3_fusible_frio_v=previous_drop,
        caida_e4_switch_tipico25_v=.4*(.085+reference_wire),
        caida_e4_switch_max125_v=.4*(.135+reference_wire),
        modelos_no_equivalen_a_medicion=True)
    nominal = next(s for s in scenarios if s['grove_corriente_supuesta_a']==.4 and
                   s['longitud_ida_m']==.15 and s['resistencia_switch_ohm']==.085 and s['temperatura_cobre_supuesta_c']==20)
    conditional = constant_power(4.87,.135+wire_resistance(.15,60),2,.002)
    return dict(revision='C2-E4', escenarios=scenarios, nominal=nominal, comparacion=comparison,
        limites_corriente=limit_bounds(), comprobacion_formula_tabla_ti_52_3k=limit_bounds(52.3),
        carga_potencia_constante_supuesta=conditional,
        buck_min_dc_solo_ajuste_linea_carga_v=4.87,
        criterio_buck='5 V menos 2 % ajuste, 0,2 % línea y 0,4 % carga, sumados como envolvente de estudio. Temperatura, envejecimiento y transitorios sin acotar',
        rizado_50mvpp='Típico TRACO, no cota garantizada. No se resta como peor caso certificado',
        cable='Cobre ideal 0,33 mm², rho20=0,0175 Ω·mm²/m, alpha=0,00393/°C supuestos; contactos/empalmes excluidos',
        reserva_consumo_auxiliar_buck_a=.010, reserva_consumo_auxiliar_mist_a=.002,
        reservas='10 mA totales de estudio para interfaces en el buck; 2 mA incluidos dentro de esos 10 para Grove SIG/buffer. No son medidas ni máximos de catálogo del conjunto',
        corriente_buck_salida_nominal_supuesta_a=.410,
        corriente_12v_subtotal_nominal_supuesta_a=.33+.49875+(5*.410)/(.9*12),
        margen_limite_vs_carga442ma_a=limit_bounds()['min_a']-.442,
        tension_admisible_grove=None, ensayos_fisicos=0)


def power_states():
    rows = []
    for load_state in ['12V ausentes','12V presentes, buck ausente','12V y buck válidos']:
        for controller in ['USB ausente','USB válido, D9 alto','USB válido, D9 bajo','USB válido, D9 libre/reset']:
            if load_state=='12V ausentes':
                out,pwm,request = 'sin alimentar','sin relevancia','sin alimentación; giro residual posible'
            elif load_state=='12V presentes, buck ausente':
                out,pwm,request = 'indeterminado','no garantizado','giro máximo posible; caso pendiente'
            elif controller=='USB válido, D9 bajo':
                out,pwm,request = 'bajo','abierto','100 % solicitado'
            else:
                out,pwm,request = 'alto','bajo','0 % solicitado; parada no medida'
            rows.append(dict(cargas=load_state, controlador=controller, salida_ISO=out, PWM_fan=pwm,
                             resultado=request, modelo='Lógica estática ideal según ficha; no simulación eléctrica'))
    return rows


def verify(c,a,states):
    assert len(c['componentes'])==41
    assert len({p['id'] for p in c['componentes']})==41
    assert len(c['protecciones']['fusibles'])==4
    assert next(p for p in c['componentes'] if p['id']=='HFS')['cantidad']==4
    assert not any(p['id']=='FMIST' for p in c['componentes'])
    pins={}
    for net in c['redes']:
        for pin in net['terminales']:
            assert pin not in pins, pin
            pins[pin]=net['nombre']
    assert len(set(c['terminales_nc']))==len(c['terminales_nc'])
    assert not set(c['terminales_nc'])&set(pins)
    assert pins['ISOPWM:1']==pins['ISOPWM:3']==pins['UNO:5V']=='+5V_LOGICA'
    assert pins['ISOPWM:8']==pins['UMIST:1']==pins['DCDC:3']=='+5V_BUCK'
    assert pins['GROVE:VCC']==pins['UMIST:6']==pins['BUFMIST:5']=='+5V_MIST'
    assert pins['ISOPWM:8']!=pins['GROVE:VCC']
    assert pins['ISOPWM:6']!=pins['UNO:D9']
    assert pins['UMIST:3']==pins['UMIST:1']
    assert pins['QPWM:S']==pins['RPWMGATE:2']=='GND'
    for chip,pin_count in [('ISOPWM',8),('UMIST',6),('BUFMIST',5),('DCDC',3)]:
        assert {f'{chip}:{n}' for n in range(1,pin_count+1)} <= set(pins)|set(c['terminales_nc'])
    # Check formulas against a separately published table value, not only their own output.
    table=a['comprobacion_formula_tabla_ti_52_3k']
    assert abs(table['min_a']-.4483)<.0001
    assert abs(table['nominal_a']-.5016)<.0001
    assert abs(table['max_a']-.5624)<.0001
    assert len(a['escenarios'])==54
    assert a['limites_corriente']['min_a']>.442
    assert a['limites_corriente']['max_a']<1
    assert a['comparacion']['caida_e4_switch_max125_v']<a['comparacion']['caida_e3_fusible_frio_v']
    cp=a['carga_potencia_constante_supuesta']
    assert abs(cp['tension_v']+(2/cp['tension_v']+.002)*(.135+wire_resistance(.15,60))-4.87)<1e-12
    assert len(states)==12
    absent=next(r for r in states if r['cargas']=='12V y buck válidos' and r['controlador']=='USB ausente')
    assert absent['PWM_fan']=='bajo'
    assert all(r['PWM_fan']=='no garantizado' for r in states if r['cargas']=='12V presentes, buck ausente')
    # Preserve all prior revision source files, CAD meshes and historical budgets.
    e1=json.loads((ROOT/'outputs/c2-desarrollo-digital-20261003/verificacion-desarrollo.json').read_text())
    for file,digest in e1['sha256_fuentes'].items(): assert sha(ROOT/file)==digest,file
    for folder in ['c2-alimentacion-20261003','01a1015c-b590-73d0-8893-10f483f62665']:
        manifest=json.loads((ROOT/'outputs'/folder/'manifest.json').read_text())
        for item in manifest['archivos']:
            # Root summaries are living documents, archived copies remain in previous ZIPs.
            if item['ruta'] in ['README.md','data/README.md','cad/README.md']: continue
            assert sha(ROOT/item['ruta'])==item['sha256'],item['ruta']
    catalog=json.loads((ROOT/'outputs/c2-vitrina-completa-20261003/catalogo.json').read_text())
    for part in catalog['piezas']:
        assert sha(ROOT/'outputs/c2-vitrina-completa-20261003/3d'/part['archivo'])==part['sha256']
    assert 'HABILITAR_NIEBLA = false' in (ROOT/'firmware/gtwind_c2/control.h').read_text()
    return dict(revision='C2-E4',partidas=41,redes=len(c['redes']),terminales=len(pins),
        escenarios_caida=54, estados_estaticos=12, ecuaciones_contrastadas_tabla_TI=True,
        fuentes_e1_e2_e3_preservadas=True,stl_verificados=len(catalog['piezas']),
        firmware_niebla_habilitada=False, PCB_fabricable=False, rango_grove_aprobado=False,
        buck_ausente_parada_fan_demostrada=False, compras=0, impresiones=0, ensayos_fisicos=0)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    c,a,states=config(),calculations(),power_states()
    report=verify(c,a,states)
    dump(ROOT/'data/c2-interfaz.json',c)
    dump(OUT/'analisis-interfaz.json',a)
    dump(OUT/'estados-alimentacion.json',dict(revision='C2-E4',escenarios=states, mediciones_fisicas=0))
    dump(OUT/'verificacion-interfaz.json',report)
    lines=['# C2-E4 · Componentes candidatos','',
           '41 partidas, tres precios heredados. Total pendiente. El Excel C2-E2 representa otra arquitectura.','',
           '| ID | Cantidad | Referencia / alcance |','| --- | --- | --- |']
    for p in c['componentes']:
        qty='Pendiente' if p['cantidad'] is None else f"{p['cantidad']} {p['unidad']}"
        lines.append(f"| {p['id']} | {qty} | {p['referencia'] or 'Por seleccionar'} · {p['especificacion']} |")
    (OUT/'componentes.md').write_text('\n'.join(lines)+'\n')
    lines=['# C2-E4 · Redes lógicas','',
        'Borrador de esquema, sin PCB ni orientación de fabricación. UMIST según DBV; ISO según D-8 (vista superior). QPWM por G/S/D; números de footprint pendientes.','',
        '| Red | Terminales |','| --- | --- |']
    lines += [f"| {n['nombre']} | {', '.join(n['terminales'])} |" for n in c['redes']]
    lines += ['', 'NC intencionados: '+', '.join(c['terminales_nc'])+'.',
        'RB es la partida de RGPWM (1,5 kΩ). RPULL agrupa cuatro 10 kΩ: RSIG, RGATE, RPWMGATE y RTACH. RPWMIN y RIN se cotizan aparte.',
        'ISOPWM:1 y :3 son ambos VCC1. :7 es NC. No intercambiar con otra variante ni deducir pinout de una familia distinta.',
        'UMIST: 1 IN, 2 GND, 3 EN a IN, 4 /FAULT NC, 5 ILIM a RILIM, 6 OUT. /FAULT no se conecta a Uno en esta revisión.',
        'J5 es interno, después de UMIST; no hay FMIST. El retorno JLED:1 está conmutado, no unido a GND.',
        'Masas comunes, positivos USB/cargas separados. El componente ISO no convierte el conjunto en un sistema galvánicamente aislado.',
        'Tacómetro pendiente: no se autoriza conectarlo con niveles sin confirmar. No hay fuente externa de 5 V de cargas.', '']
    (OUT/'conexiones.md').write_text('\n'.join(lines))
    record=OUT/'registro-interfaz.json'
    if not record.exists():
        tasks=[
            ('Grove: tensión admisible y tensión real','Obtener rango admisible de Seeed y comprobar tensión/rizado en los bornes, incluidos arranque, contactos y temperatura'),
            ('Límite y arranque del atomizador','Medir corriente e impulso antes de fijar RILIM; verificar disparo de sobrecorriente y rearme sin confundir 2 µs típico con parada garantizada'),
            ('PWM con USB ausente/reset','Medir PWM, corriente por señales y giro con buck válido; validar 0 %, 20–80 %, 100 % a 25 kHz y recuperación sin inicio espontáneo'),
            ('Pérdida de buck y caída parcial de fuentes','Cerrar antes la solución de interbloqueo; verificar estado del ventilador, SIG y tacómetro en rampas/transitorios'),
            ('PCB y caja de control','Cerrar footprints, disipación, desacoplos, empalmes AWG16–AWG22, terminales, EMC y espacio de mantenimiento antes de fabricar'),
        ]
        dump(record,dict(revision='C2-E4',pruebas=[dict(id=f'I{i+1:02}',nombre=n,criterio=k,
            estado='pendiente',mediciones={},evidencias=[],criterio_cumplido=None) for i,(n,k) in enumerate(tasks)]))
    # Source copies are immutable evidence of the PDFs actually read in this revision.
    source_index=[]
    for name in ['tps2553','iso7710','ao3400a']:
        file=OUT/'fuentes'/f'{name}.pdf'
        assert file.read_bytes().startswith(b'%PDF'),file
        source_index.append(dict(archivo=file.name,url=SOURCES[name],fecha_consulta='2026-10-03',
                                 bytes=file.stat().st_size,sha256=sha(file)))
    dump(OUT/'fuentes/indice.json',source_index)
    for doc in [ROOT/'README.md',ROOT/'docs/10-interfaz-y-proteccion-c2.md',OUT/'LEEME.md']:
        for target in re.findall(r'\]\(([^)]+)\)',doc.read_text()):
            if '://' in target or target.startswith('#'): continue
            dest=(doc.parent/target.split('#')[0]).resolve()
            assert dest.exists() or dest==OUT/'kit-interfaz-c2-e4.zip',(doc,target)
    files=[ROOT/'data/c2-interfaz.json',ROOT/'docs/10-interfaz-y-proteccion-c2.md',ROOT/'README.md',
           ROOT/'data/README.md',ROOT/'cad/README.md',Path(__file__)]
    files += sorted(p for p in OUT.rglob('*') if p.is_file() and p.name not in ['manifest.json','kit-interfaz-c2-e4.zip'])
    manifest=dict(revision='C2-E4',tipo='Complemento digital sobre revisiones anteriores',
                  archivos=[dict(ruta=str(p.relative_to(ROOT)),sha256=sha(p)) for p in files])
    dump(OUT/'manifest.json',manifest)
    with zipfile.ZipFile(OUT/'kit-interfaz-c2-e4.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in files+[OUT/'manifest.json']: z.write(p,str(p.relative_to(ROOT)))
    with zipfile.ZipFile(OUT/'kit-interfaz-c2-e4.zip') as z:
        assert z.testzip() is None
        for f in manifest['archivos']: assert hashlib.sha256(z.read(f['ruta'])).hexdigest()==f['sha256']
    print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__':
    main()
