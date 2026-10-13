"""Fault injection only in extracted temporary candidates; preserve real sources/records."""
import hashlib,json,os,subprocess,sys,tempfile,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUTPUT=Path('outputs/proteccion-potencia-q7-20261012')
ZIP='proteccion-potencia-c3-q7.zip'
CONFIG='data/proteccion-potencia-q7.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def edit(work,change):
    path=work/CONFIG;q=json.loads(path.read_text());change(q);path.write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n')
def ground_rtn(q):
    # Wiring error that silently disables the reverse-polarity block: device reference tied to system ground.
    q['redes']['UIN_RTN'].remove('UIN:8');q['ampliaciones']['GND'].append('UIN:8')
def weak_divider(q):
    # Lower leg halved: the overvoltage cutoff moves above what the 5 V protection input withstands.
    q['entrada']['divisor_ohm']['RUV3']=4420
def thin_return(q):q['cobre']['redes']['LED_NEG_CONMUTADO']['ancho_mm']=0.18
def no_thermal_vias(q):q['termica_entrada']['vias_mm']=q['termica_entrada']['vias_mm'][:4]
def router(work,old,new):
    path=work/'cad/rutear_proteccion_q7.py';text=path.read_text();assert text.count(old)==1,old;path.write_text(text.replace(old,new))
def main():
    results=[]
    # The untouched copy must pass first: otherwise a rejection would prove nothing about the injected fault.
    for case in ('control','fuente_alterada','json_invalido','fallo_herramienta','permiso_wdi','rtn_a_masa','divisor_debil','retorno_led_fino','vias_termicas_recortadas','planos_sin_alivio','ruteo_incompleto'):
        with tempfile.TemporaryDirectory(prefix='gtwind-q7-fallo-') as tmp:
            work=Path(tmp)
            with zipfile.ZipFile(ROOT/OUTPUT/ZIP) as z:z.extractall(work)
            out=work/OUTPUT
            record=out/'registro-temporal.json';record.write_text('{"lectura":null,"prueba_temporal":true}\n');original=sha(record)
            env=dict(os.environ,GTWIND_Q7_ANIDADO='1')
            if case=='control':
                r=subprocess.run([sys.executable,'cad/proteccion_potencia_q7.py'],cwd=work,env=env,capture_output=True,text=True)
                assert r.returncode==0 and json.loads((out/'verificacion-flujo.json').read_text())['resultado']=='superado',r.stderr[-1500:]
                assert sha(record)==original;results.append(dict(caso=case,superado=True,registro_preservado=True));continue
            if case=='fuente_alterada':
                source=work/'data/fichas-proteccion-q7.json';source.write_text(source.read_text()+'\n')
            elif case=='json_invalido':(work/CONFIG).write_text('{')
            elif case=='fallo_herramienta':env['GTWIND_KICAD_CLI']=str(work/'tool-does-not-exist')
            elif case=='permiso_wdi':edit(work,lambda q:q.update(habilitar_wdi=True))
            elif case=='rtn_a_masa':edit(work,ground_rtn)
            elif case=='divisor_debil':edit(work,weak_divider)
            elif case=='retorno_led_fino':edit(work,thin_return)
            elif case=='vias_termicas_recortadas':edit(work,no_thermal_vias)
            # Board gates: solid plane joints must be caught by the plane analysis, and an unfinished route by the router itself.
            elif case=='planos_sin_alivio':router(work,'(connect_pads thru_hole_only (clearance 0.2))','(connect_pads yes (clearance 0.2))')
            else:router(work,'RETIRADAS_MAX=1500','RETIRADAS_MAX=0')
            r=subprocess.run([sys.executable,'cad/proteccion_potencia_q7.py'],cwd=work,env=env,capture_output=True,text=True)
            assert r.returncode!=0,case
            assert not (out/ZIP).exists() and not (out/'manifest.json').exists() and not (out/'compilaciones.json').exists() and not (out/'verificacion-q7.json').exists(),case
            flow=json.loads((out/'verificacion-flujo.json').read_text());assert flow['resultado']=='fallido',case
            stage={'rtn_a_masa':'pruebas fallido','divisor_debil':'analisis fallido','retorno_led_fino':'analisis fallido','vias_termicas_recortadas':'pruebas fallido','planos_sin_alivio':'analisis fallido','ruteo_incompleto':'ruteo fallido'}.get(case)
            assert stage is None or flow['error'].startswith(stage),(case,flow['error'][:300])
            if stage and stage.startswith('analisis'):
                failed=json.loads((out/'analisis-potencia.json').read_text())['criterios_no_cumplidos']
                expected={'divisor_debil':'umbrales_entrada.corta_antes_de_cada_limite_registrado','retorno_led_fino':'cobre.calentamiento_dentro_de_criterio','planos_sin_alivio':'planos.In1.Cu.alivio_en_todos_los_pasantes'}[case]
                assert expected in failed,(case,failed)
            assert not (out/'validacion-nativa.json').exists(),case
            assert sha(record)==original
            results.append(dict(caso=case,rechazado=True,etapa=stage,aprobaciones_eliminadas=True,registro_preservado=True))
    (ROOT/OUTPUT/'verificacion-fallos.json').write_text(json.dumps(dict(revision='C3-Q7',resultado='superado',pruebas_temporales=results),ensure_ascii=False,indent=2)+'\n')
    print('PASS Q7: untouched control passes; altered source, invalid JSON, missing tool, enabled WDI, grounded RTN, weak divider, thin LED return, trimmed thermal vias, solid plane joints and unfinished route invalidate approvals')
if __name__=='__main__':main()
