"""Fail-closed pipeline for the Q6 cutoff circuit candidate; no hardware upload, fabrication not released.

Scope: native schematics with ERC, KiCad netlist against the declared circuit and
datasheet pin tables, circuit model against the Q4 contract, unchanged Q5 firmware
compiled for both profiles, and a routed four-layer board that must pass native DRC
with schematic parity and no exclusions.
"""
import argparse,hashlib,json,os,shutil,subprocess,sys,tempfile,time,zipfile
from pathlib import Path
from preparar_corte_q6 import ROOT,OUTPUT,resolve,sha
ZIP='corte-circuito-c3-q6.zip'
PROPIAS=('data/corte-circuito-q6.json','data/c3-electronica-q6-resuelta.json','cad/corte_circuito_q6.py','cad/preparar_corte_q6.py',
    'cad/electronica_q6_base.py','cad/contrato_corte_q6.py','cad/modelo_corte_q6.py','cad/rutear_corte_q6.py','cad/normalizar_corte_q6.py','cad/compilar_corte_q6.py',
    'tests/corte_q6_test.py','tests/corte_q6_fallos_test.py','docs/46-circuito-corte-c3-q6.md')
APROBACIONES=(ZIP,'manifest.json','verificacion-flujo.json','verificacion-q6.json','verificacion-reproduccion.json','verificacion-fallos.json',
    'compilaciones.json','erc.json','erc-sistema.json','drc.json','validacion-nativa.json','netlist-nativa.net','analisis-circuito.json','ruteo.json')
COMPARADOS_EDA=('pads-redes.json','colocacion.json','netlist-completa.json')
COMPARADOS_SALIDA=('analisis-circuito.json','conexiones-placa.csv','conexiones-sistema.csv','componentes.csv','verificacion-q6.json','ruteo.json')
def dump(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def tools():
    cache=Path.home()/'.cache/gtwind/c3-tools/kicad-volume/KiCad/KiCad.app/Contents'
    def locate(env,name,default):
        path=os.environ.get(env) or shutil.which(name)
        if not path and default.is_file():path=str(default)
        if not path or not Path(path).is_file():raise RuntimeError('Herramienta necesaria ausente: '+env)
        return path
    return dict(cli=locate('GTWIND_KICAD_CLI','kicad-cli',cache/'MacOS/kicad-cli'),native=locate('GTWIND_KICAD_PYTHON','gtwind-kicad-python',cache/'Frameworks/Python.framework/Versions/3.9/bin/python3'),arduino=locate('GTWIND_ARDUINO_CLI','arduino-cli',Path('/Applications/Arduino IDE.app/Contents/Resources/app/lib/backend/resources/arduino-cli')))
def preserve(q):
    # References, earlier candidates and every existing trial record stay byte-identical.
    names={str(p.relative_to(ROOT)) for p in (ROOT/'outputs').rglob('*') if p.is_file() and 'registro' in p.name.lower() and p.suffix in ('.json','.csv')}
    for folder in ('electronica/c3-e1','electronica/c3-q3','firmware/gtwind_c3_e1','firmware/gtwind_c3_q3','firmware/gtwind_c3_q5'):
        if (ROOT/folder).is_dir():names.update(str(p.relative_to(ROOT)) for p in (ROOT/folder).rglob('*') if p.is_file())
    names.update(s['ruta'] for s in q['fuentes'])
    return {n:sha(ROOT/n) for n in names}
def check_preserved(before):
    for name,digest in before.items():
        if not (ROOT/name).is_file() or sha(ROOT/name)!=digest:raise RuntimeError('Entrada o registro modificado: '+name)
def execute(out,name,args,env=None):
    start=time.monotonic();r=subprocess.run(args,cwd=ROOT,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (out/(name+'.txt')).write_text(r.stdout)
    if r.returncode:raise RuntimeError(name+' fallido: '+r.stdout[-4500:])
    return dict(paso=name,codigo=r.returncode,segundos=round(time.monotonic()-start,3))
def analysis(q,out):
    report=json.loads((out/'verificacion-q6.json').read_text());model=report['modelo'];study=json.loads((out/'ruteo.json').read_text())
    dump(out/'analisis-circuito.json',dict(revision='C3-Q6',naturaleza='Circuito candidato del corte independiente Q4; esquema, modelo y placa de cuatro capas con DRC nativo; sin hardware',
        mecanica=q['mecanica'],electronica_referencia=q['electronica_referencia'],continua=q['continua_candidatos'],sustituye_referencia=False,
        ecuaciones=dict(VALIDO='WDO_N AND PG_LOGICA AND GROVE_FAULT_N',PERMISO='1G74: D=1, /PRE=1, /CLR=VALIDO, CLK=CLK_REARME',
            CLK_REARME='CUALIFICADO AND REARME',REPOSO='NOR(GROVE_REQ, REARME)',
            CUALIFICADO='TPS3808: SENSE=VALIDO y /MR=REPOSO filtrado, ambos sostenidos durante el retardo CT',
            GROVE_EN='PERMISO AND VALIDO AND GROVE_REQ'),
        bloques_q4=dict(vigilante='TPS3431 con CWD 10 kΩ a VDD, SET1 y EN altos; /WDO con pull-up y Schmitt',
            supervisor_rails_y_reset='PG_RAW de los dos TPS3808 existentes (5 V y 3,3 V), ya acondicionado como PG_LOGICA',
            memoria='SN74LVC1G74 con borrado asíncrono por VALIDO',
            cualificador='Segundo TPS3808 como temporizador reiniciable; cubre estabilidad, petición baja, fallo alto, liberación del pulsador y dos flancos por duración',
            puerta_final='SN74LVC1G11 con términos directos de memoria, validez y petición; sustituye la AND de Q3',
            rearme='Pulsador propio a +3V3 limitado por 1 kΩ, filtro RC y Schmitt; independiente del botón de ciclo',
            wdi='GPIO4/A3 por J7 con pull-down de 10 kΩ; salida deshabilitada en el firmware entregado'),
        tiempos=model['tiempos'],analisis_estatico=model['analisis_estatico'],mapeo_entradas=model['mapeo_entradas'],
        desviaciones_declaradas=model['desviaciones_declaradas'],corte_tras_ultimo_flanco_ms=model['corte_tras_ultimo_flanco_ms'],
        puntos_de_medida=q['puntos_de_medida'],
        placa=dict(capas_cobre=study['capas_cobre'],planos_interiores=study['planos_interiores'],segmentos=study['segmentos'],vias=study['vias'],
            enlaces_sin_resolver=len(study['fallos']),DRC_nativo=report['electrica']['DRC'],fabricacion_liberada=False),
        limites=['Esquema y modelo lógico: no acredita un corte físico ni tiempos instalados.',
            'Placa ruteada con DRC nativo: comprueba reglas geométricas y paridad, no fabricabilidad, impedancias ni comportamiento térmico.',
            'Planos interiores con unión maciza a pads pasantes: soldadura manual de conectores sin evaluar.',
            'No cubre interruptor de potencia en cortocircuito, fallo del propio vigilante ni energía almacenada.',
            'Rampas y alimentación parcial sin validar; la cota de EN vale sólo con la lógica exactamente a 0 V.',
            'El reset del controlador no llega a la placa; depende del pull-down de petición y del vigilante.',
            'Hilo WDI, pulsador de rearme y su recorrido en M12 sin comprobar.'],
        medidas=q['medidas'],niebla='OFF',banco_seco_habilitado=False,wdi_habilitado=False,fabricacion_liberada=False,ensayos_fisicos=0))
    (out/'LEEME.md').write_text((ROOT/'docs/46-circuito-corte-c3-q6.md').read_text())
def package(q,out):
    names={s['ruta'] for s in q['fuentes']}|set(PROPIAS)
    for folder in (ROOT/q['eda'],out):
        names.update(str(p.relative_to(ROOT)) for p in folder.rglob('*') if p.is_file() and p.suffix not in ('.zip','.kicad_prl') and p.name!='manifest.json')
    manifest=dict(revision='C3-Q6',archivos=[dict(ruta=n,sha256=sha(ROOT/n)) for n in sorted(names)],fabricacion_liberada=False,niebla='OFF')
    dump(out/'manifest.json',manifest);names.add(str((out/'manifest.json').relative_to(ROOT)))
    with zipfile.ZipFile(out/ZIP,'w',zipfile.ZIP_DEFLATED) as z:
        for n in sorted(names):z.write(ROOT/n,n)
    with zipfile.ZipFile(out/ZIP) as z:
        if z.testzip() is not None or any(hashlib.sha256(z.read(e['ruta'])).hexdigest()!=e['sha256'] for e in manifest['archivos']):raise RuntimeError('Paquete Q6 inconsistente')
def reproduce(q,out,t):
    with tempfile.TemporaryDirectory(prefix='gtwind-q6-reconstruccion-') as tmp:
        work=Path(tmp)
        with zipfile.ZipFile(out/ZIP) as z:z.extractall(work)
        eda=Path(q['eda']);relative=Path(q['salida'])
        shutil.rmtree(work/eda);shutil.rmtree(work/relative);(work/'data/c3-electronica-q6-resuelta.json').unlink()
        env=dict(os.environ,GTWIND_KICAD_CLI=t['cli'],GTWIND_KICAD_PYTHON=t['native'],GTWIND_ARDUINO_CLI=t['arduino'],GTWIND_Q6_ANIDADO='1')
        r=subprocess.run([sys.executable,'cad/corte_circuito_q6.py'],cwd=work,env=env,capture_output=True,text=True)
        (out/'reconstruccion.txt').write_text(r.stdout+r.stderr)
        if r.returncode:raise RuntimeError('Reconstrucción Q6 fallida: '+(r.stdout+r.stderr)[-4500:])
        for n in COMPARADOS_EDA:
            if (work/eda/n).read_bytes()!=(ROOT/eda/n).read_bytes():raise RuntimeError('Divergencia Q6: '+n)
        for n in COMPARADOS_SALIDA:
            if (work/relative/n).read_bytes()!=(out/n).read_bytes():raise RuntimeError('Divergencia Q6: '+n)
        # Native UUID/date fields and build path metadata are not byte-identical; ERC and compilation are run anew.
    dump(out/'verificacion-reproduccion.json',dict(revision='C3-Q6',resultado='superado',generados_borrados=True,
        artefactos_comparados=len(COMPARADOS_EDA)+len(COMPARADOS_SALIDA),ERC_DRC_recalculados=True,ambos_perfiles_recompilados=True))

def run(rebuild=False):
    # Fixed output, so a source mismatch invalidates stale approvals instead of leaving them in place.
    out=ROOT/OUTPUT;out.mkdir(parents=True,exist_ok=True)
    if (out/ZIP).exists():
        hist=ROOT/'outputs/historico';hist.mkdir(exist_ok=True);source=out/ZIP;digest=sha(source);dest=hist/('q6-'+digest+'.zip')
        if not dest.exists():shutil.copyfile(source,dest)
        if sha(dest)!=digest:raise RuntimeError('Historia Q6 divergente')
        dump(dest.with_suffix('.json'),dict(origen=str(source.relative_to(ROOT)),sha256=digest))
    for n in APROBACIONES:(out/n).unlink(missing_ok=True)
    before=None;history=[];start=time.monotonic()
    try:
        q=resolve();before=preserve(q);t=tools();env=dict(os.environ,GTWIND_ARDUINO_CLI=t['arduino']);eda=ROOT/q['eda'];cli=t['cli']
        for name,args in (('generacion',[sys.executable,'cad/preparar_corte_q6.py']),('ruteo',[sys.executable,'cad/rutear_corte_q6.py']),
                ('normalizacion',[t['native'],'cad/normalizar_corte_q6.py']),('contrato',[sys.executable,'cad/contrato_corte_q6.py'])):
            history.append(execute(out,name,args))
        for name,source in (('erc','gtwind-c3-q6'),('erc-sistema','sistema-c3-q6')):
            history.append(execute(out,name,[cli,'sch','erc','--format','json','--severity-all','--exit-code-violations','-o',str(out/(name+'.json')),str(eda/(source+'.kicad_sch'))]))
        # Refill the two inner planes, check every rule and schematic parity, and keep the filled board.
        history.append(execute(out,'drc',[cli,'pcb','drc','--format','json','--all-track-errors','--schematic-parity','--severity-all','--exit-code-violations','--refill-zones','--save-board','-o',str(out/'drc.json'),str(eda/'gtwind-c3-q6.kicad_pcb')]))
        history.append(execute(out,'netlist-nativa',[cli,'sch','export','netlist','--format','kicadsexpr','-o',str(out/'netlist-nativa.net'),str(eda/'gtwind-c3-q6.kicad_sch')]))
        history.append(execute(out,'pruebas',[sys.executable,'tests/corte_q6_test.py']))
        history.append(execute(out,'compilacion',[sys.executable,'cad/compilar_corte_q6.py'],env))
        for name,source in (('esquema-placa','gtwind-c3-q6'),('esquema-sistema','sistema-c3-q6')):
            history.append(execute(out,name,[cli,'sch','export','pdf','-o',str(out/(name+'.pdf')),str(eda/(source+'.kicad_sch'))]))
        for name,layers in (('placa-cobre','F.Cu,B.Cu,F.Silkscreen,Edge.Cuts'),('placa-planos','In1.Cu,In2.Cu,Edge.Cuts')):
            history.append(execute(out,name,[cli,'pcb','export','svg','--mode-single','--layers',layers,'--fit-page-to-board','--exclude-drawing-sheet','-o',str(out/(name+'.svg')),str(eda/'gtwind-c3-q6.kicad_pcb')]))
        analysis(q,out);check_preserved(before)
        study=json.loads((out/'ruteo.json').read_text())
        c=json.loads((ROOT/'data/c3-electronica-q6-resuelta.json').read_text());c['placa'].update(ruteada=True,capas_cobre=4,ERC_ejecutado=True,DRC_ejecutado=True);dump(ROOT/'data/c3-electronica-q6-resuelta.json',c)
        placement=json.loads((eda/'colocacion.json').read_text());placement['ruteada']=True;dump(eda/'colocacion.json',placement)
        dump(out/'validacion-nativa.json',dict(resultado='superado',exclusiones=0,ERC_placa=0,ERC_sistema=0,DRC=0,sin_conectar=0,paridad=0,planos_rellenados=True))
        report=dict(revision='C3-Q6',resultado='superado',alcance='Esquemas, netlist, modelo de circuito, compilación y placa de cuatro capas con DRC nativo; sin hardware',
            pasos=[dict(paso=h['paso'],codigo=h['codigo']) for h in history],fuentes_preservadas=True,registros_preservados=sum('registro' in n for n in before),
            ERC_placa=0,ERC_sistema=0,exclusiones=0,placa_ruteada=True,capas_cobre=4,DRC_ejecutado=True,DRC=0,sin_conectar=0,paridad=0,
            enlaces_sin_resolver=len(study['fallos']),hardware_construido=False,niebla='OFF',banco_seco_habilitado=False,wdi_habilitado=False,
            fabricacion_liberada=False,reconstruccion_desde_zip=False,inyeccion_de_fallos=False)
        dump(out/'verificacion-flujo.json',report);package(q,out)
        if os.environ.get('GTWIND_Q6_ANIDADO')!='1':
            history.append(execute(out,'pruebas-fallos',[sys.executable,'tests/corte_q6_fallos_test.py']));report['inyeccion_de_fallos']=True
            if rebuild:reproduce(q,out,t);report['reconstruccion_desde_zip']=True
            check_preserved(before);report['pasos']=[dict(paso=h['paso'],codigo=h['codigo']) for h in history]
            dump(out/'verificacion-flujo.json',report);package(q,out)
        print(json.dumps(dict(revision='C3-Q6',resultado='superado',paquete=str((out/ZIP).relative_to(ROOT)),reconstruccion=report['reconstruccion_desde_zip'],placa_ruteada=True,DRC=0,niebla='OFF'),ensure_ascii=False))
    except Exception as e:
        for n in APROBACIONES:
            if n not in ('erc.json','erc-sistema.json','drc.json','ruteo.json'):(out/n).unlink(missing_ok=True)
        p=ROOT/'data/c3-electronica-q6-resuelta.json'
        if p.exists():
            try:c=json.loads(p.read_text());c['placa'].update(ruteada=False,ERC_ejecutado=False,DRC_ejecutado=False);dump(p,c)
            except (ValueError,KeyError):pass
        preservation_error=None
        if before:
            try:check_preserved(before)
            except Exception as issue:preservation_error=str(issue)
        dump(out/'verificacion-flujo.json',dict(revision='C3-Q6',resultado='fallido',error=str(e),error_preservacion=preservation_error,
            pasos=[dict(paso=h['paso'],codigo=h['codigo']) for h in history],fabricacion_liberada=False,niebla='OFF'))
        raise
if __name__=='__main__':
    p=argparse.ArgumentParser(description='Circuito candidato de corte C3-Q6 con placa de cuatro capas; sin control de hardware')
    p.add_argument('--reproducir',action='store_true');args=p.parse_args()
    try:run(args.reproducir)
    except (RuntimeError,ValueError,OSError,AssertionError,subprocess.CalledProcessError) as error:
        print('GTWIND Q6: '+str(error)[-3000:],file=sys.stderr);sys.exit(1)
