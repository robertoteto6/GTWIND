"""Fail-closed, self-contained electrical candidate pipeline; no hardware upload."""
import argparse,hashlib,json,os,shutil,subprocess,sys,tempfile,time,zipfile
from pathlib import Path
from preparar_grove_q3 import ROOT,OUTPUT,resolve,sha
ZIP='electronica-grove-c3-q3.zip'
def dump(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def tools():
    cache=Path.home()/'.cache/gtwind/c3-tools/kicad-volume/KiCad/KiCad.app/Contents'
    def locate(env,name,default):
        path=os.environ.get(env) or shutil.which(name)
        if not path and default.is_file():path=str(default)
        if not path:raise RuntimeError('Herramienta necesaria ausente: '+env)
        return path
    return dict(cli=locate('GTWIND_KICAD_CLI','kicad-cli',cache/'MacOS/kicad-cli'),native=locate('GTWIND_KICAD_PYTHON','gtwind-kicad-python',cache/'Frameworks/Python.framework/Versions/3.9/bin/python3'),arduino=locate('GTWIND_ARDUINO_CLI','arduino-cli',Path('/Applications/Arduino IDE.app/Contents/Resources/app/lib/backend/resources/arduino-cli')))
def preserve():
    names={str(p.relative_to(ROOT)) for p in (ROOT/'outputs').rglob('*') if p.is_file() and 'registro' in p.name.lower() and p.suffix in ('.json','.csv')}
    for folder in ['electronica/c3-e1','firmware/gtwind_c3_e1']:
        names.update(str(p.relative_to(ROOT)) for p in (ROOT/folder).rglob('*') if p.is_file())
    names.update(s['ruta'] for s in resolve()['fuentes'])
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
    states=[]
    for logic in (False,True):
        for buck in (False,True):
            for request in (False,True,None):
                # PG is the existing supervised rail signal, not an independently measured buck sensor.
                pg=logic and buck
                states.append(dict(logica_nominal=logic,buck_nominal=buck,peticion=request,PG_supuesto=pg,EN_estatico=logic and pg and request is True,senal_grove=False))
    dump(out/'analisis-interfaz.json',dict(revision='C3-Q3',naturaleza='Candidato electrico y firmware seco; sin integración en M12',estados_nominales=states,niebla='OFF',banco_seco_habilitado=False,medidas=q['medidas'],limites=dict(rampa_brownout_validada=False,fallo_corta_via_isr=True,latencia_corte_ms=None,enclavamiento_hardware=False,watchdog_externo=False,reset_requiere_nueva_pulsacion=True,matriz_q2_instantanea_demostrada=False),fabricacion_liberada=False))
    (out/'LEEME.md').write_text((ROOT/'docs/36-electronica-grove-c3-q3.md').read_text())
def package(q,out):
    names={s['ruta'] for s in q['fuentes']} | {'data/electronica-grove-q3.json','data/fichas-grove-q3.json','data/c3-electronica-q3-resuelta.json','cad/grove_q3.py','cad/proyecto.py','cad/preparar_grove_q3.py','cad/electronica_q3_base.py','cad/contrato_grove_q3.py','cad/rutear_grove_q3.py','cad/normalizar_grove_q3.py','cad/compilar_grove_q3.py','tests/grove_q3_test.py','tests/grove_q3_test.cpp','tests/grove_q3_fallos_test.py','docs/36-electronica-grove-c3-q3.md','cad/requirements-piloto.lock.txt','cad/requirements-piloto.txt'}
    for folder in (ROOT/q['eda'],ROOT/q['firmware'],out):
        names.update(str(p.relative_to(ROOT)) for p in folder.rglob('*') if p.is_file() and p.suffix not in ('.zip','.kicad_prl') and p.name!='manifest.json')
    manifest=dict(revision='C3-Q3',archivos=[dict(ruta=n,sha256=sha(ROOT/n)) for n in sorted(names)],fabricacion_liberada=False)
    dump(out/'manifest.json',manifest);names.add(str((out/'manifest.json').relative_to(ROOT)))
    dest=out/ZIP
    with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
        for n in sorted(names):z.write(ROOT/n,n)
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None
        for e in manifest['archivos']:assert hashlib.sha256(z.read(e['ruta'])).hexdigest()==e['sha256']
    return dest

def reproduce(q,out,t):
    with tempfile.TemporaryDirectory(prefix='gtwind-q3-reconstruccion-') as tmp:
        work=Path(tmp)
        with zipfile.ZipFile(out/ZIP) as z:z.extractall(work)
        eda=Path(q['eda']);relative=Path(q['salida'])
        baseline=json.loads((work/eda/'pads-redes.json').read_text())
        shutil.rmtree(work/eda);shutil.rmtree(work/relative)
        (work/'data/c3-electronica-q3-resuelta.json').unlink()
        env=dict(os.environ,GTWIND_KICAD_CLI=t['cli'],GTWIND_KICAD_PYTHON=t['native'],GTWIND_ARDUINO_CLI=t['arduino'])
        r=subprocess.run([sys.executable,'cad/grove_q3.py'],cwd=work,env=env,capture_output=True,text=True)
        (out/'reconstruccion.txt').write_text(r.stdout+r.stderr)
        if r.returncode:raise RuntimeError('Reconstrucción Q3 fallida: '+(r.stdout+r.stderr)[-4500:])
        assert json.loads((work/eda/'pads-redes.json').read_text())==baseline
        names=['pads-redes.json','colocacion.json','netlist-completa.json']
        for n in names:
            if (work/eda/n).read_bytes()!=(ROOT/eda/n).read_bytes():raise RuntimeError('Divergencia Q3: '+n)
        for n in ['analisis-interfaz.json','conexiones-placa.csv','conexiones-sistema.csv','verificacion-q3.json']:
            if (work/relative/n).read_bytes()!=(out/n).read_bytes():raise RuntimeError('Divergencia Q3: '+n)
        # Native timestamps and build path metadata are not byte-identical; topology/rules are verified anew.
    dump(out/'verificacion-reproduccion.json',dict(revision='C3-Q3',resultado='superado',generados_borrados=True,artefactos_comparados=7,ERC_DRC_recalculados=True,ambos_perfiles_recompilados=True))

def run(rebuild=False):
    # Read the declared output without accepting its inputs, so a source mismatch can invalidate stale approvals.
    out=ROOT/OUTPUT;out.mkdir(parents=True,exist_ok=True)
    if (out/ZIP).exists():
        hist=ROOT/'outputs/historico';hist.mkdir(exist_ok=True);source=out/ZIP;digest=sha(source);dest=hist/('q3-'+digest+'.zip')
        if not dest.exists():shutil.copyfile(source,dest)
        if sha(dest)!=digest:raise RuntimeError('Historia Q3 divergente')
        dump(dest.with_suffix('.json'),dict(origen=str(source.relative_to(ROOT)),sha256=digest))
    approvals=[ZIP,'manifest.json','verificacion-flujo.json','verificacion-q3.json','verificacion-reproduccion.json','compilaciones.json','erc.json','erc-sistema.json','drc.json','validacion-nativa.json','verificacion-fallos.json','verificacion-planos.json']
    for n in approvals:(out/n).unlink(missing_ok=True)
    before=None;history=[];start=time.monotonic()
    try:
        q=resolve();before=preserve();t=tools();env=dict(os.environ,GTWIND_ARDUINO_CLI=t['arduino'])
        steps=[('generacion',[sys.executable,'cad/preparar_grove_q3.py']),('ruteo',[sys.executable,'cad/rutear_grove_q3.py']),('normalizacion',[t['native'],'cad/normalizar_grove_q3.py']),('contrato',[sys.executable,'cad/contrato_grove_q3.py'])]
        for name,args in steps:history.append(execute(out,name,args))
        eda=ROOT/q['eda'];cli=t['cli']
        native=[('erc',[cli,'sch','erc','--format','json','--severity-all','--exit-code-violations','-o',str(out/'erc.json'),str(eda/'gtwind-c3-q3.kicad_sch')]),('erc-sistema',[cli,'sch','erc','--format','json','--severity-all','--exit-code-violations','-o',str(out/'erc-sistema.json'),str(eda/'sistema-c3-q3.kicad_sch')]),('drc',[cli,'pcb','drc','--format','json','--all-track-errors','--schematic-parity','--severity-all','--exit-code-violations','-o',str(out/'drc.json'),str(eda/'gtwind-c3-q3.kicad_pcb')])]
        for name,args in native:history.append(execute(out,name,args))
        history.append(execute(out,'pruebas',[sys.executable,'tests/grove_q3_test.py']))
        history.append(execute(out,'compilacion',[sys.executable,'cad/compilar_grove_q3.py'],env))
        for name,source in [('esquema-placa','gtwind-c3-q3'),('esquema-sistema','sistema-c3-q3')]:
            history.append(execute(out,name,[cli,'sch','export','pdf','-o',str(out/(name+'.pdf')),str(eda/(source+'.kicad_sch'))]))
        history.append(execute(out,'placa-cobre',[cli,'pcb','export','svg','--mode-single','--layers','F.Cu,B.Cu,F.Silkscreen,Edge.Cuts','--fit-page-to-board','--exclude-drawing-sheet','-o',str(out/'placa-cobre.svg'),str(eda/'gtwind-c3-q3.kicad_pcb')]))
        analysis(q,out);check_preserved(before)
        c=json.loads((ROOT/'data/c3-electronica-q3-resuelta.json').read_text());c['placa'].update(ruteada=True,ERC_ejecutado=True,DRC_ejecutado=True);dump(ROOT/'data/c3-electronica-q3-resuelta.json',c)
        placement=json.loads((eda/'colocacion.json').read_text());placement['ruteada']=True;dump(eda/'colocacion.json',placement)
        report=dict(revision='C3-Q3',resultado='superado',pasos=history,fuentes_preservadas=True,registros_preservados=sum('registro' in n for n in before),niebla='OFF',banco_seco_habilitado=False,fabricacion_liberada=False,reconstruccion_desde_zip=False,segundos=round(time.monotonic()-start,2))
        dump(out/'validacion-nativa.json',dict(resultado='superado',exclusiones=0,ERC_placa=0,ERC_sistema=0,DRC=0,paridad=0))
        dump(out/'verificacion-flujo.json',report);package(q,out)
        history.append(execute(out,'pruebas-fallos',[sys.executable,'tests/grove_q3_fallos_test.py']))
        dump(out/'verificacion-flujo.json',report);package(q,out)
        if rebuild:
            reproduce(q,out,t);report['reconstruccion_desde_zip']=True;report['segundos']=round(time.monotonic()-start,2);dump(out/'verificacion-flujo.json',report);package(q,out)
        print(json.dumps(dict(revision='C3-Q3',resultado='superado',paquete=str((out/ZIP).relative_to(ROOT)),reconstruccion=rebuild,niebla='OFF'),ensure_ascii=False))
    except Exception as e:
        for n in approvals:
            if n not in ('erc.json','erc-sistema.json','drc.json'):(out/n).unlink(missing_ok=True)
        p=ROOT/'data/c3-electronica-q3-resuelta.json'
        if p.exists():
            c=json.loads(p.read_text());c['placa'].update(ruteada=False,ERC_ejecutado=False,DRC_ejecutado=False);dump(p,c)
        preservation_error=None
        if before:
            try:check_preserved(before)
            except Exception as issue:preservation_error=str(issue)
        dump(out/'verificacion-flujo.json',dict(revision='C3-Q3',resultado='fallido',error=str(e),error_preservacion=preservation_error,pasos=history,fabricacion_liberada=False,niebla='OFF'))
        raise
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--reproducir',action='store_true');args=p.parse_args();run(args.reproducir)
