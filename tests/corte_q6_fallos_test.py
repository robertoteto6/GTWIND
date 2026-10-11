"""Fault injection only in extracted temporary candidates; preserve real sources/records."""
import hashlib,json,os,subprocess,sys,tempfile,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUTPUT=Path('outputs/corte-circuito-q6-20261010')
ZIP='corte-circuito-c3-q6.zip'
CONFIG='data/corte-circuito-q6.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def edit(work,change):
    path=work/CONFIG;q=json.loads(path.read_text());change(q);path.write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n')
def swap(q):
    # Electrical error: the memory clear and the watchdog output exchange places.
    q['redes']['VALIDO']=['UVALID:4','UEN:3','UQ:5','USCH:1'];q['redes']['WDO_RAW_N']=['UWD:7','RWDO:2','ULATCH:6']
def short_timer(q):q['temporizador']['condensador_ct_nf']=100
def router(work,old,new):
    path=work/'cad/rutear_corte_q6.py';text=path.read_text();assert text.count(old)==1,old;path.write_text(text.replace(old,new))
def main():
    results=[]
    # The untouched copy must pass first: otherwise a rejection would prove nothing about the injected fault.
    for case in ('control','fuente_alterada','json_invalido','fallo_herramienta','permiso_wdi','red_intercambiada','temporizador_corto','vias_gemelas','ruteo_incompleto'):
        with tempfile.TemporaryDirectory(prefix='gtwind-q6-fallo-') as tmp:
            work=Path(tmp)
            with zipfile.ZipFile(ROOT/OUTPUT/ZIP) as z:z.extractall(work)
            out=work/OUTPUT
            record=out/'registro-temporal.json';record.write_text('{"lectura":null,"prueba_temporal":true}\n');original=sha(record)
            env=dict(os.environ,GTWIND_Q6_ANIDADO='1')
            if case=='control':
                r=subprocess.run([sys.executable,'cad/corte_circuito_q6.py'],cwd=work,env=env,capture_output=True,text=True)
                assert r.returncode==0 and json.loads((out/'verificacion-flujo.json').read_text())['resultado']=='superado',r.stderr[-1500:]
                assert sha(record)==original;results.append(dict(caso=case,superado=True,registro_preservado=True));continue
            if case=='fuente_alterada':
                source=work/'firmware/gtwind_c3_q5/latido.h';source.write_text(source.read_text()+'\n// TEMPORARY TEST ONLY\n')
            elif case=='json_invalido':(work/CONFIG).write_text('{')
            elif case=='fallo_herramienta':env['GTWIND_KICAD_CLI']=str(work/'tool-does-not-exist')
            elif case=='permiso_wdi':edit(work,lambda q:q.update(habilitar_wdi=True))
            elif case=='red_intercambiada':edit(work,swap)
            # Board gates: same-net holes drilled too close must be caught by native DRC, and an unfinished route by the router itself.
            elif case=='vias_gemelas':router(work,'GEMELA=.7 ','GEMELA=.05')
            elif case=='ruteo_incompleto':router(work,'RETIRADAS_MAX=600','RETIRADAS_MAX=0')
            else:edit(work,short_timer)
            r=subprocess.run([sys.executable,'cad/corte_circuito_q6.py'],cwd=work,env=env,capture_output=True,text=True)
            assert r.returncode!=0,case
            assert not (out/ZIP).exists() and not (out/'manifest.json').exists() and not (out/'compilaciones.json').exists() and not (out/'verificacion-q6.json').exists(),case
            flow=json.loads((out/'verificacion-flujo.json').read_text());assert flow['resultado']=='fallido',case
            stage={'vias_gemelas':'drc fallido','ruteo_incompleto':'ruteo fallido'}.get(case)
            assert stage is None or flow['error'].startswith(stage),(case,flow['error'][:300])
            assert not (out/'validacion-nativa.json').exists(),case
            assert sha(record)==original
            results.append(dict(caso=case,rechazado=True,aprobaciones_eliminadas=True,registro_preservado=True))
    (ROOT/OUTPUT/'verificacion-fallos.json').write_text(json.dumps(dict(revision='C3-Q6',resultado='superado',pruebas_temporales=results),ensure_ascii=False,indent=2)+'\n')
    print('PASS Q6: untouched control passes; altered source, invalid JSON, missing tool, enabled WDI, swapped net, short timer, crowded same-net vias and unfinished route invalidate approvals')
if __name__=='__main__':main()
