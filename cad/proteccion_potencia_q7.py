"""Fail-closed pipeline for the Q7 power protection candidate; no hardware upload, fabrication not released.

Scope: Q7 circuit plus input, 5 V and tachometer protection; native schematics with ERC,
KiCad netlist against the declared circuit and datasheet pin tables, routed four-layer
board with thermal reliefs that must pass native DRC with schematic parity and no
exclusions, calculated margins, copper heating and plane necks, and the unchanged Q5
firmware compiled for both profiles.
"""
import argparse,hashlib,json,os,shutil,subprocess,sys,tempfile,time,zipfile
from pathlib import Path
from preparar_proteccion_q7 import ROOT,OUTPUT,resolve,sha
ZIP='proteccion-potencia-c3-q7.zip'
PROPIAS=('data/proteccion-potencia-q7.json','data/c3-electronica-q7-resuelta.json','cad/proteccion_potencia_q7.py','cad/preparar_proteccion_q7.py',
    'cad/electronica_q7_base.py','cad/contrato_proteccion_q7.py','cad/rutear_proteccion_q7.py','cad/normalizar_proteccion_q7.py','cad/analisis_proteccion_q7.py','cad/compilar_proteccion_q7.py',
    'tests/proteccion_q7_test.py','tests/proteccion_q7_fallos_test.py','docs/54-proteccion-potencia-c3-q7.md')
APROBACIONES=(ZIP,'manifest.json','verificacion-flujo.json','verificacion-q7.json','verificacion-reproduccion.json','verificacion-fallos.json',
    'compilaciones.json','erc.json','erc-sistema.json','drc.json','validacion-nativa.json','netlist-nativa.net','analisis-potencia.json','ruteo.json')
COMPARADOS_EDA=('pads-redes.json','colocacion.json','netlist-completa.json')
COMPARADOS_SALIDA=('analisis-potencia.json','conexiones-placa.csv','conexiones-sistema.csv','componentes.csv','verificacion-q7.json','ruteo.json')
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
    for folder in ('electronica/c3-e1','electronica/c3-q3','electronica/c3-q6','firmware/gtwind_c3_e1','firmware/gtwind_c3_q3','firmware/gtwind_c3_q5'):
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
    (out/'LEEME.md').write_text((ROOT/'docs/54-proteccion-potencia-c3-q7.md').read_text())
def package(q,out):
    names={s['ruta'] for s in q['fuentes']}|set(PROPIAS)
    for folder in (ROOT/q['eda'],out):
        names.update(str(p.relative_to(ROOT)) for p in folder.rglob('*') if p.is_file() and p.suffix not in ('.zip','.kicad_prl') and p.name!='manifest.json')
    manifest=dict(revision='C3-Q7',archivos=[dict(ruta=n,sha256=sha(ROOT/n)) for n in sorted(names)],fabricacion_liberada=False,niebla='OFF')
    dump(out/'manifest.json',manifest);names.add(str((out/'manifest.json').relative_to(ROOT)))
    with zipfile.ZipFile(out/ZIP,'w',zipfile.ZIP_DEFLATED) as z:
        for n in sorted(names):z.write(ROOT/n,n)
    with zipfile.ZipFile(out/ZIP) as z:
        if z.testzip() is not None or any(hashlib.sha256(z.read(e['ruta'])).hexdigest()!=e['sha256'] for e in manifest['archivos']):raise RuntimeError('Paquete Q7 inconsistente')
def reproduce(q,out,t):
    with tempfile.TemporaryDirectory(prefix='gtwind-q7-reconstruccion-') as tmp:
        work=Path(tmp)
        with zipfile.ZipFile(out/ZIP) as z:z.extractall(work)
        eda=Path(q['eda']);relative=Path(q['salida'])
        shutil.rmtree(work/eda);shutil.rmtree(work/relative);(work/'data/c3-electronica-q7-resuelta.json').unlink()
        env=dict(os.environ,GTWIND_KICAD_CLI=t['cli'],GTWIND_KICAD_PYTHON=t['native'],GTWIND_ARDUINO_CLI=t['arduino'],GTWIND_Q7_ANIDADO='1')
        r=subprocess.run([sys.executable,'cad/proteccion_potencia_q7.py'],cwd=work,env=env,capture_output=True,text=True)
        (out/'reconstruccion.txt').write_text(r.stdout+r.stderr)
        if r.returncode:raise RuntimeError('Reconstrucción Q7 fallida: '+(r.stdout+r.stderr)[-4500:])
        for n in COMPARADOS_EDA:
            if (work/eda/n).read_bytes()!=(ROOT/eda/n).read_bytes():raise RuntimeError('Divergencia Q7: '+n)
        for n in COMPARADOS_SALIDA:
            if (work/relative/n).read_bytes()!=(out/n).read_bytes():raise RuntimeError('Divergencia Q7: '+n)
        # Native UUID/date fields and build path metadata are not byte-identical; ERC and compilation are run anew.
    dump(out/'verificacion-reproduccion.json',dict(revision='C3-Q7',resultado='superado',generados_borrados=True,
        artefactos_comparados=len(COMPARADOS_EDA)+len(COMPARADOS_SALIDA),ERC_DRC_recalculados=True,ambos_perfiles_recompilados=True))

def run(rebuild=False):
    # Fixed output, so a source mismatch invalidates stale approvals instead of leaving them in place.
    out=ROOT/OUTPUT;out.mkdir(parents=True,exist_ok=True)
    if (out/ZIP).exists():
        hist=ROOT/'outputs/historico';hist.mkdir(exist_ok=True);source=out/ZIP;digest=sha(source);dest=hist/('q7-'+digest+'.zip')
        if not dest.exists():shutil.copyfile(source,dest)
        if sha(dest)!=digest:raise RuntimeError('Historia Q7 divergente')
        dump(dest.with_suffix('.json'),dict(origen=str(source.relative_to(ROOT)),sha256=digest))
    for n in APROBACIONES:(out/n).unlink(missing_ok=True)
    before=None;history=[];start=time.monotonic()
    try:
        q=resolve();before=preserve(q);t=tools();env=dict(os.environ,GTWIND_ARDUINO_CLI=t['arduino']);eda=ROOT/q['eda'];cli=t['cli']
        for name,args in (('generacion',[sys.executable,'cad/preparar_proteccion_q7.py']),('ruteo',[sys.executable,'cad/rutear_proteccion_q7.py']),
                ('normalizacion',[t['native'],'cad/normalizar_proteccion_q7.py']),('contrato',[sys.executable,'cad/contrato_proteccion_q7.py'])):
            history.append(execute(out,name,args))
        for name,source in (('erc','gtwind-c3-q7'),('erc-sistema','sistema-c3-q7')):
            history.append(execute(out,name,[cli,'sch','erc','--format','json','--severity-all','--exit-code-violations','-o',str(out/(name+'.json')),str(eda/(source+'.kicad_sch'))]))
        # Refill the two inner planes, check every rule and schematic parity, and keep the filled board.
        history.append(execute(out,'drc',[cli,'pcb','drc','--format','json','--all-track-errors','--schematic-parity','--severity-all','--exit-code-violations','--refill-zones','--save-board','-o',str(out/'drc.json'),str(eda/'gtwind-c3-q7.kicad_pcb')]))
        history.append(execute(out,'analisis',[sys.executable,'cad/analisis_proteccion_q7.py']))
        history.append(execute(out,'netlist-nativa',[cli,'sch','export','netlist','--format','kicadsexpr','-o',str(out/'netlist-nativa.net'),str(eda/'gtwind-c3-q7.kicad_sch')]))
        history.append(execute(out,'pruebas',[sys.executable,'tests/proteccion_q7_test.py']))
        history.append(execute(out,'compilacion',[sys.executable,'cad/compilar_proteccion_q7.py'],env))
        for name,source in (('esquema-placa','gtwind-c3-q7'),('esquema-sistema','sistema-c3-q7')):
            history.append(execute(out,name,[cli,'sch','export','pdf','-o',str(out/(name+'.pdf')),str(eda/(source+'.kicad_sch'))]))
        for name,layers in (('placa-cobre','F.Cu,B.Cu,F.Silkscreen,Edge.Cuts'),('placa-planos','In1.Cu,In2.Cu,Edge.Cuts')):
            history.append(execute(out,name,[cli,'pcb','export','svg','--mode-single','--layers',layers,'--fit-page-to-board','--exclude-drawing-sheet','-o',str(out/(name+'.svg')),str(eda/'gtwind-c3-q7.kicad_pcb')]))
        analysis(q,out);check_preserved(before)
        study=json.loads((out/'ruteo.json').read_text())
        c=json.loads((ROOT/'data/c3-electronica-q7-resuelta.json').read_text());c['placa'].update(ruteada=True,capas_cobre=4,ERC_ejecutado=True,DRC_ejecutado=True);dump(ROOT/'data/c3-electronica-q7-resuelta.json',c)
        placement=json.loads((eda/'colocacion.json').read_text());placement['ruteada']=True;dump(eda/'colocacion.json',placement)
        dump(out/'validacion-nativa.json',dict(resultado='superado',exclusiones=0,ERC_placa=0,ERC_sistema=0,DRC=0,sin_conectar=0,paridad=0,planos_rellenados=True,alivio_termico_pasantes=True))
        report=dict(revision='C3-Q7',resultado='superado',alcance='Esquemas, netlist, márgenes calculados, compilación y placa de cuatro capas con DRC nativo; sin hardware',
            pasos=[dict(paso=h['paso'],codigo=h['codigo']) for h in history],fuentes_preservadas=True,registros_preservados=sum('registro' in n for n in before),
            ERC_placa=0,ERC_sistema=0,exclusiones=0,placa_ruteada=True,capas_cobre=4,DRC_ejecutado=True,DRC=0,sin_conectar=0,paridad=0,
            enlaces_sin_resolver=len(study['fallos']),hardware_construido=False,niebla='OFF',banco_seco_habilitado=False,wdi_habilitado=False,
            fabricacion_liberada=False,reconstruccion_desde_zip=False,inyeccion_de_fallos=False)
        dump(out/'verificacion-flujo.json',report);package(q,out)
        if os.environ.get('GTWIND_Q7_ANIDADO')!='1':
            history.append(execute(out,'pruebas-fallos',[sys.executable,'tests/proteccion_q7_fallos_test.py']));report['inyeccion_de_fallos']=True
            if rebuild:reproduce(q,out,t);report['reconstruccion_desde_zip']=True
            check_preserved(before);report['pasos']=[dict(paso=h['paso'],codigo=h['codigo']) for h in history]
            dump(out/'verificacion-flujo.json',report);package(q,out)
        print(json.dumps(dict(revision='C3-Q7',resultado='superado',paquete=str((out/ZIP).relative_to(ROOT)),reconstruccion=report['reconstruccion_desde_zip'],placa_ruteada=True,DRC=0,niebla='OFF'),ensure_ascii=False))
    except Exception as e:
        for n in APROBACIONES:
            if n not in ('erc.json','erc-sistema.json','drc.json','ruteo.json','analisis-potencia.json'):(out/n).unlink(missing_ok=True)
        p=ROOT/'data/c3-electronica-q7-resuelta.json'
        if p.exists():
            try:c=json.loads(p.read_text());c['placa'].update(ruteada=False,ERC_ejecutado=False,DRC_ejecutado=False);dump(p,c)
            except (ValueError,KeyError):pass
        preservation_error=None
        if before:
            try:check_preserved(before)
            except Exception as issue:preservation_error=str(issue)
        dump(out/'verificacion-flujo.json',dict(revision='C3-Q7',resultado='fallido',error=str(e),error_preservacion=preservation_error,
            pasos=[dict(paso=h['paso'],codigo=h['codigo']) for h in history],fabricacion_liberada=False,niebla='OFF'))
        raise
if __name__=='__main__':
    p=argparse.ArgumentParser(description='Candidato C3-Q7 de protección de potencia y fabricabilidad; sin control de hardware')
    p.add_argument('--reproducir',action='store_true');args=p.parse_args()
    try:run(args.reproducir)
    except (RuntimeError,ValueError,OSError,AssertionError,subprocess.CalledProcessError) as error:
        print('GTWIND Q7: '+str(error)[-3000:],file=sys.stderr);sys.exit(1)
