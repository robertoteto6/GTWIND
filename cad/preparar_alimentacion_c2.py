"""C2-E3: candidate power architecture, dry calculations and digital checks only."""
import copy
import hashlib
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs/c2-alimentacion-20261003'
SOURCE = {
    'traco': 'https://www.mouser.com/datasheet/2/687/tsr1_datasheet-3049675.pdf',
    'fuses': 'https://www.littelfuse.com/assetdocs/littelfuse-fuse-229-230-datasheet?assetguid=4dc83e9a-53ad-466b-a4c5-6d892a1e349b',
    'holder': 'https://www.littelfuse.com/assetdocs/fuse-holder-150-datasheet?assetguid=662e5ae4-2c3a-4d7a-8642-e7d9db02703d',
    'buffer': 'https://www.ti.com/lit/ds/symlink/sn74lvc1g125.pdf',
    'meanwell': 'https://www.meanwell.com/Upload/PDF/GST25E/GST25E-SPEC.PDF',
}


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def config():
    base = json.loads((ROOT / 'data/c2-aprovisionamiento.json').read_text())
    c = copy.deepcopy(base)
    c.update(revision='C2-E3', base_electrica='C2-E2', salida=str(OUT.relative_to(ROOT)),
             alcance='Alimentación de cargas desde una sola fuente 12 V y buck fijo; candidato digital')
    c['componentes'] = [p for p in c['componentes'] if p['id'] != 'PS5']
    replacements = {
        'F12': ('Littelfuse 0229002.MXP', 'Fusible lento 2 A / 2AG; sustituye 1,5 A preliminar'),
        'FFAN': ('Littelfuse 0229.500MXP', 'Fusible lento 0,5 A / 2AG'),
        'FLED': ('Littelfuse 0229001.MXP', 'Fusible lento 1 A / 2AG'),
        'FMIST': ('Littelfuse 0229.750MXP', 'Fusible lento 0,75 A / 2AG; caída de tensión por verificar'),
    }
    fuse_specs = [
        ('F12', 2.0, 0.0698, 30.0), ('FFAN', 0.5, 0.6935, 1.64),
        ('FLED', 1.0, 0.2120, 5.64), ('FMIST', 0.75, 0.3430, 2.95),
        ('FBUCK', 1.5, 0.1077, 20.0),
    ]
    for p in c['componentes']:
        if p['id'] in replacements:
            p.update(referencia=replacements[p['id']][0], especificacion=replacements[p['id']][1],
                     estado='Candidato con especificación DC; arranque y coordinación pendientes', fuente=SOURCE['fuses'])
        if p['id'] == 'HARNESS':
            p.update(especificacion='Tres parejas SM de 2/3/4 vías, Grove, ventilador y entrada 12 V. Excluye cable, fusibles, portafusibles y placa, cotizados aparte',
                     estado='Sin segundo adaptador P1J; retención y espacio de cables pendientes')
    additions = [
        ('DCDC', 'Convertidor 12 a 5 V', 'TRACO POWER TSR 1-2450', 1, 'ud', '5 V fijos / 1 A; entrada 6,5–36 V; SIP3; no ajustable', SOURCE['traco']),
        ('FBUCK', 'Fusible entrada del convertidor', 'Littelfuse 022901.5MXP', 1, 'ud', 'Lento 1,5 A / 2AG; candidato de aplicación, distinto de los 1,6 A recomendados para el TSR', SOURCE['fuses']),
        ('HFS', 'Portafusibles', 'Littelfuse 01500274Z', 5, 'ud', 'Para 2AG; cuerpo Ø11 × 47,5 ±1 mm; cables AWG16 de fábrica, no crimpables en SM', SOURCE['holder']),
        ('BUFMIST', 'Buffer de señal de atomización', 'TI SN74LVC1G125DBVR', 1, 'ud', 'SOT-23-5; VCC desde +5V_MIST, entrada D3 y salida SIG; Ioff a VCC=0', SOURCE['buffer']),
        ('CBUF', 'Desacoplo del buffer', None, 1, 'ud', '100 nF cerámico, ≥10 V, junto a BUFMIST; referencia pendiente', SOURCE['buffer']),
        ('RIN', 'Resistencia entrada del buffer', None, 1, 'ud', '10 kΩ / 0,25 W, entrada A a GND; referencia pendiente', None),
        ('PBOARD', 'Placa de distribución y control', None, 1, 'ud', 'Reserva de estudio 40 × 25 mm; sin PCB, pistas, soporte o capacidad térmica validados', None),
    ]
    for ident, name, reference, qty, unit, spec, source in additions:
        c['componentes'].append(dict(id=ident, nombre=name, referencia=reference, cantidad=qty,
                                    unidad=unit, especificacion=spec, fuente=source, estado='Candidato digital; sin montaje',
                                    precio_unitario_eur=None, observacion_precio=None))
    c['precios'].update(total_vitrina_eur=None, observaciones_con_precio=3,
                        criterio='C2-E2 histórico: retirar PS5, añadir siete líneas y revisar arnés. Tres precios heredados, sin nueva cotización; total pendiente')
    c['alimentacion'] = dict(adaptadores_12v=1, adaptadores_5v_de_cargas=0, fuente_logica='USB independiente para Uno',
                            conversion='TSR 1-2450 fijo, interno y no aislado', intercambio_dos_p1j_eliminado_en_esquema=True,
                            entrada_12v_polaridad='Centro positivo; conector y retención por seleccionar',
                            proteccion_inversion_polaridad_diseniada=False,
                            rail_5v_mist_rango_verificado=False,
                            traco=dict(entrada_v=[6.5,36], salida_v=5, salida_max_a=1, rizado_tipico_mvpp=50,
                                       exactitud_max_pct=2, limitacion_corriente_tipica_a=2.5, fusible_entrada_recomendado_a=1.6,
                                       patillas={'1':'+Vin','2':'GND','3':'+Vout'}, envolvente_cuerpo_mm=[11.7,7.5,10.1],
                                       ficha_revision='2025-08-07', fuente=SOURCE['traco']))
    c['protecciones'] = dict(serie='Littelfuse 229; lenta 2AG', fuente=SOURCE['fuses'],
                            rango_dc_ficha_v=125, interrupcion_dc_ficha_a=10000,
                            apertura_200pct_s=[3,20], apertura_135pct_max_s=3600,
                            selectividad_validada=False,
                            fusibles=[dict(id=i, corriente_nominal_a=a, resistencia_fria_nominal_ohm=r, i2t_fusion_nominal_a2s=t) for i,a,r,t in fuse_specs])
    c['conectores']['retencion_adaptaciones_p1j_resuelta'] = None
    c['conectores']['nota_retencion'] = 'Dos adaptaciones P1J dejan de existir; retención de la única entrada aún pendiente'
    # Replace power nets and keep the controller's logical pins unchanged.
    c['redes'] = [n for n in c['redes'] if n['nombre'] not in {'+5V_PRE_FMIST','+5V_MIST','MIST_SIG'}]
    for n in c['redes']:
        if n['nombre'] == 'GND':
            n['terminales'].remove('PS5:-')
            n['terminales'] += ['DCDC:2','BUFMIST:3','BUFMIST:1','CBUF:2','RIN:2']
        if n['nombre'] == '+12V_FUSIBLE':
            n['terminales'].append('FBUCK:entrada')
    c['redes'] += [
        dict(nombre='+12V_BUCK', terminales=['FBUCK:salida','DCDC:1']),
        dict(nombre='+5V_BUCK', terminales=['DCDC:3','FMIST:entrada']),
        dict(nombre='+5V_MIST', terminales=['FMIST:salida','J5:2','GROVE:VCC','BUFMIST:5','CBUF:1']),
        dict(nombre='MIST_MANDO', terminales=['UNO:D3','BUFMIST:2','RIN:1']),
        dict(nombre='MIST_SIG', terminales=['BUFMIST:4','GROVE:SIG','RSIG:1']),
    ]
    c['controles_abiertos'] = [
        'Tacómetro 0–5 V por confirmar antes de conectar D7',
        'Polaridad y retención de la única entrada 12 V',
        'Curvas de arranque, tensión en Grove y coordinación fuente/fusibles',
        'PCB de potencia, disipación, empalmes AWG16–AWG22 y acceso a portafusibles',
        'Secuencia de fuentes, caída parcial de 5 V y comportamiento del ventilador al perder USB',
        'Disco, mecha, vaso y cámara libre sin cotas suficientes',
    ]
    # The E2 wire scenarios assumed a separate 5 V source; avoid keeping stale results.
    c.pop('calculo_cable')
    return c


def calculations(c):
    rows = []
    for efficiency in [0.8, 0.9, 0.94]:
        for voltage in [11.64,12,12.36]:
            for factor in [1.0,1.2]:
                fan = 0.33 * factor
                led = 0.49875 * factor
                mist_power = 2.0 * factor
                buck = mist_power / efficiency / voltage
                current = fan + led + buck
                rows.append(dict(eficiencia_supuesta=efficiency, entrada_v=voltage, factor_carga_supuesto=factor,
                                 corriente_ventilador_a=fan, corriente_led_a=led, potencia_salida_buck_w=mist_power,
                                 corriente_buck_a=buck, corriente_total_12v_a=current,
                                 perdida_buck_w=mist_power*(1/efficiency-1), margen_fuente_nominal_a=2.08-current))
    nominal = next(p for p in rows if p['eficiencia_supuesta']==0.9 and p['entrada_v']==12 and p['factor_carga_supuesto']==1)
    fuse_r = {p['id']:p['resistencia_fria_nominal_ohm'] for p in c['protecciones']['fusibles']}
    wire_loop = 0.0175*2*0.5/0.33
    current = nominal['corriente_total_12v_a']
    drop_common = current*(wire_loop+fuse_r['F12'])
    drops = dict(modelo='Resistencias nominales de fusibles fríos; cobre ideal, 0,5 m de ida y retorno iguales por tramo. Contactos/fuente y calentamiento excluidos',
                 caida_comun_12v_v=drop_common,
                 caida_fan_desde_fuente_v=drop_common+0.33*(wire_loop+fuse_r['FFAN']),
                 caida_led_desde_fuente_v=drop_common+0.49875*(wire_loop+fuse_r['FLED']),
                 caida_mist_desde_buck_v=0.4*(wire_loop+fuse_r['FMIST']),
                 grove_v_con_buck_nominal=5-0.4*(wire_loop+fuse_r['FMIST']),
                 grove_v_con_solo_error_ajuste_menos_2pct=4.9-0.4*(wire_loop+fuse_r['FMIST']),
                 tolerancia_admitida_grove_v=None)
    coordination=[]
    for fuse in c['protecciones']['fusibles']:
        coordination.append(dict(id=fuse['id'], corriente_para_200pct_a=fuse['corriente_nominal_a']*2,
                                 apertura_garantizable_en_circuito=False))
    return dict(revision='C2-E3', modelo='Ventilador, LED y Grove 2 W; consumo adicional de buffer, SIG y placa no cuantificado. Uno y sus resistencias por USB separado', escenarios=rows, nominal=nominal, caidas_frias=drops,
                coordinacion=coordination, eficiencia_94pct='Valor típico de ficha a Vin mínimo; no garantía a 12 V / 0,4 A',
                factor_120pct='Escenario de sensibilidad, no corriente de arranque medida', ensayos_fisicos=0)


def layout():
    # Envelope study only: holder bodies, no cable bends, terminations or service space.
    return [dict(id='UNO', x=3, y=3, w=68.6, h=53.4, estado='Envolvente de placa, no enchufes'),
            dict(id='GROVE', x=3, y=65, w=40, h=20, estado='Reserva heredada, dimensiones pendientes'),
            dict(id='PBOARD', x=3, y=88, w=40, h=25, estado='Reserva de diseño, no PCB'),
            dict(id='HF5', x=83, y=3, w=11, h=48.5, estado='Cuerpo máximo, cables excluidos')] + [
                dict(id=f'HF{i+1}', x=53, y=y, w=48.5, h=11, estado='Cuerpo máximo, cables excluidos') for i,y in enumerate([62,75,88,101])]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    c=config()
    dump(ROOT/'data/c2-alimentacion.json',c)
    a=calculations(c)
    assert len(a['escenarios'])==18
    assert 1.01<a['nominal']['corriente_total_12v_a']<1.02
    assert all(p['margen_fuente_nominal_a']>0 for p in a['escenarios'])
    assert abs(a['caidas_frias']['caida_mist_desde_buck_v']-0.15841212121212123)<1e-10
    assert len(c['componentes'])==34
    assert len({p['id'] for p in c['componentes']})==34
    assert not any(p['id']=='PS5' for p in c['componentes'])
    assert len(c['protecciones']['fusibles'])==5
    # No duplication of a physical endpoint and no joining the two positive rails.
    terminals={}
    for net in c['redes']:
        for terminal in net['terminales']:
            if terminal=='GND': continue
            assert terminal not in terminals,terminal
            terminals[terminal]=net['nombre']
    assert terminals['DCDC:1']=='+12V_BUCK'
    assert terminals['DCDC:3']=='+5V_BUCK'
    assert terminals['GROVE:VCC']==terminals['BUFMIST:5']=='+5V_MIST'
    assert terminals['UNO:5V']=='+5V_LOGICA'
    assert terminals['UNO:D3']!=terminals['GROVE:SIG']
    assert terminals['BUFMIST:1']==terminals['BUFMIST:3']=='GND'
    dump(OUT/'analisis-alimentacion.json',a)
    parts=layout()
    for p in parts:
        assert p['x']>=0 and p['y']>=0 and p['x']+p['w']<=107 and p['y']+p['h']<=116
    for i,p in enumerate(parts):
        for q in parts[i+1:]:
            assert min(p['x']+p['w'],q['x']+q['w'])<=max(p['x'],q['x']) or min(p['y']+p['h'],q['y']+q['h'])<=max(p['y'],q['y']), (p,q)
    dump(OUT/'estudio-caja.json',dict(interior_mm=[107,116], piezas=parts, encaje_montaje_verificado=False,
                                    cables_contactos_retencion_servicio_incluidos=False))
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="880" height="850" viewBox="0 0 880 850">',
         '<rect width="880" height="850" fill="#f5f7fa"/>',
         '<g font-family="Arial,sans-serif" fill="#23334b"><text x="35" y="42" font-size="24" font-weight="bold">GTWIND · Estudio de espacio C2-E3</text>',
         '<text x="35" y="74" font-size="16">Cuerpos y reservas en 107 × 116 mm. Sin cables ni acceso de mantenimiento.</text>',
         '<rect x="85" y="110" width="535" height="580" fill="white" stroke="#24364b" stroke-width="3"/>']
    for p in parts:
        x,y=85+p['x']*5,110+p['y']*5
        color='#dce7f4' if p['id']=='UNO' else '#ffe7ba' if p['id'] in {'GROVE','PBOARD'} else '#e0ece7'
        svg += [f'<rect x="{x}" y="{y}" width="{p["w"]*5}" height="{p["h"]*5}" rx="4" fill="{color}" stroke="#52677d"/>',
                f'<text x="{x+7}" y="{y+23}" font-size="15">{p["id"]}</text>']
    svg += ['<text x="650" y="145" font-size="16">Azul: Uno</text><text x="650" y="180" font-size="16">Ámbar: reservas</text><text x="650" y="215" font-size="16">Verde: portafusibles</text>',
            '<text x="35" y="740" font-size="17">Los portafusibles llevan cable AWG16: necesitan transición a AWG22.</text>',
            '<text x="35" y="770" font-size="17">Este reparto no cambia el CAD ni demuestra que el montaje completo quepa.</text>',
            '<text x="35" y="800" font-size="17">La placa de 40 × 25 mm es una reserva, sin pistas o disipación verificadas.</text></g></svg>']
    (OUT/'estudio-caja.svg').write_text('\n'.join(svg))
    lines=['# C2-E3 · Lista candidata vigente', '', '34 partidas. Sin pedidos. Precios heredados de C2-E2; nuevos candidatos sin cotizar.', '',
           '| ID | Cantidad | Referencia / alcance |', '| --- | --- | --- |']
    for p in c['componentes']:
        qty='Pendiente' if p['cantidad'] is None else str(p['cantidad'])+' '+p['unidad']
        lines.append(f"| {p['id']} | {qty} | {p['referencia'] or 'Por seleccionar'}: {p['especificacion']} |")
    lines += ['', 'Los portafusibles y la placa se cotizan aparte del arnés. La fuente PS5 externa se elimina; J5 es ahora una conexión interna desde el buck, después de FMIST. El presupuesto C2-E2 se conserva como histórico y necesita aplicar este cambio antes de representar C2-E3.', '']
    (OUT/'componentes.md').write_text('\n'.join(lines))
    lines=['# C2-E3 · Conexiones lógicas', '', 'Plano lógico candidato. No instrucciones de actuación sobre equipo. Números de BUFMIST según DBV de TI; DCDC según vista inferior de ficha TRACO. Falta PCB y orientación de montaje.', '', '| Red | Terminales |', '| --- | --- |']
    for net in c['redes']:
        lines.append(f"| {net['nombre']} | {', '.join(net['terminales'])} |")
    lines += ['', 'BUFMIST: 1 /OE a GND, 2 A desde D3 con RIN 10 kΩ a GND, 3 GND, 4 Y a SIG con RSIG 10 kΩ a GND, 5 VCC desde +5V_MIST. CBUF 100 nF entre 5 y 3. El buffer mantiene la polaridad del firmware y limita el retorno por la señal cuando VCC=0; no valida transitorios de alimentación.', '',
              'DCDC: 1 +Vin, 2 GND, 3 +Vout. Uno continúa por USB independiente; no unir +5V_MIST a UNO:5V. JLED:1 sigue siendo retorno conmutado del MOSFET, no GND. El transductor conserva su driver y cable originales.', '']
    (OUT/'conexiones.md').write_text('\n'.join(lines))
    checks=[
        ('Rango de 12 V, polaridad, arranque y consumos', 'Confirmar polaridad, tensiones y picos reales dentro de los límites documentados de cada componente; sin confundir el factor 120 % con una medida'),
        ('Tensión y rizado en Grove, frío y tras ciclos', 'Conseguir rango admisible documentado del Grove y medir tensión/rizado a sus bornes en frío y caliente antes de declarar compatible la cadena'),
        ('Señal SIG con USB y buck presentes/ausentes', 'Mantener SIG inactiva en espera con cada secuencia de fuentes; comprobar corriente por señal, reset y caída parcial, con agua ausente'),
        ('Pérdida de USB y mando real del ventilador', 'Registrar estado PWM y giro al perder y recuperar USB; revisar diseño si no satisface el estado requerido, sin atribuir una parada solo al firmware'),
        ('Protecciones: corriente limitada, calentamiento y coordinación', 'Definir previamente el procedimiento de fallo controlado y los límites de cable/componentes; registrar actuación real y temperaturas, sin presuponer apertura por la corriente nominal'),
        ('Cableado, acceso a cinco portafusibles y disipación', 'Cerrar PCB y referencias, demostrar retención/aislamiento de transiciones y recorrido real; comprobar desmontaje y temperatura antes de declarar encaje'),
    ]
    record=OUT/'registro-alimentacion.json'
    if not record.exists():
        dump(record,dict(revision='C2-E3', pruebas=[dict(id=f'E{i+1:02d}',nombre=name,criterio=criterion,estado='pendiente',mediciones={},evidencias=[],criterio_cumplido=None) for i,(name,criterion) in enumerate(checks)]))
    else:
        existing=json.loads(record.read_text())
        criteria={f'E{i+1:02d}':criterion for i,(_,criterion) in enumerate(checks)}
        for item in existing['pruebas']:
            if item['id'] in criteria:
                item.setdefault('criterio',criteria[item['id']])
        dump(record,existing)
    old=json.loads((ROOT/'outputs/c2-desarrollo-digital-20261003/verificacion-desarrollo.json').read_text())
    for filename,digest in old['sha256_fuentes'].items(): assert sha(ROOT/filename)==digest,filename
    cat=json.loads((ROOT/'outputs/c2-vitrina-completa-20261003/catalogo.json').read_text())
    for p in cat['piezas']: assert sha(ROOT/'outputs/c2-vitrina-completa-20261003/3d'/p['archivo'])==p['sha256']
    assert 'HABILITAR_NIEBLA = false' in (ROOT/'firmware/gtwind_c2/control.h').read_text()
    # The E2 workbook is a historical artifact. Verify that it was not overwritten.
    old_manifest=json.loads((ROOT/'outputs/01a1015c-b590-73d0-8893-10f483f62665/manifest.json').read_text())
    historical=[p for p in old_manifest['archivos'] if p['ruta'].endswith('presupuesto-c2-e2.xlsx')][0]
    assert sha(ROOT/historical['ruta'])==historical['sha256']
    report=dict(revision='C2-E3',partidas=34,redes=len(c['redes']),escenarios_electricos=18,
                escenario_nominal_a=a['nominal']['corriente_total_12v_a'], max_corriente_sensibilidad_a=max(p['corriente_total_12v_a'] for p in a['escenarios']),
                presupuesto_e2_sin_modificar=True,fuentes_e1_sin_modificar=True,stl_originales_verificados=len(cat['piezas']),
                envolventes_2d_sin_solape=True,encaje_total_demostrado=False,coordinacion_fusibles_demostrada=False,
                firmware_niebla_habilitada=False,compras=0,impresiones=0,ensayos_fisicos=0)
    dump(OUT/'verificacion-alimentacion.json',report)
    docs=[ROOT/'README.md',ROOT/'docs/09-alimentacion-y-protecciones-c2.md',OUT/'LEEME.md']
    for doc in docs:
        for target in re.findall(r'\]\(([^)]+)\)',doc.read_text()):
            if '://' in target or target.startswith('#'): continue
            dest=(doc.parent/target.split('#')[0]).resolve()
            assert dest.exists() or (dest.parent==OUT and dest.name=='kit-alimentacion-c2-e3.zip'),(doc,target)
    files=[ROOT/'data/c2-alimentacion.json',ROOT/'docs/09-alimentacion-y-protecciones-c2.md',ROOT/'README.md',ROOT/'data/README.md',ROOT/'cad/README.md',Path(__file__)] + [OUT/name for name in ['LEEME.md','componentes.md','conexiones.md','analisis-alimentacion.json','estudio-caja.json','estudio-caja.svg','registro-alimentacion.json','verificacion-alimentacion.json']]
    manifest=dict(revision='C2-E3',base='Complemento sobre GTWIND con revisiones anteriores',archivos=[dict(ruta=str(p.relative_to(ROOT)),sha256=sha(p)) for p in files])
    dump(OUT/'manifest.json',manifest)
    with zipfile.ZipFile(OUT/'kit-alimentacion-c2-e3.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in files+[OUT/'manifest.json']: z.write(p,str(p.relative_to(ROOT)))
    with zipfile.ZipFile(OUT/'kit-alimentacion-c2-e3.zip') as z:
        assert z.testzip() is None
        for p in manifest['archivos']: assert hashlib.sha256(z.read(p['ruta'])).hexdigest()==p['sha256']
    print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__': main()
