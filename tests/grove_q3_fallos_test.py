"""Fault injection only in extracted temporary candidates; preserve real sources/records."""
import hashlib,json,os,shutil,subprocess,sys,tempfile,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUTPUT=Path('outputs/electronica-grove-q3-20261008')
ZIP='electronica-grove-c3-q3.zip'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    results=[]
    for case in ('fuente_alterada','json_invalido','fallo_herramienta'):
        with tempfile.TemporaryDirectory(prefix='gtwind-q3-fallo-') as tmp:
            work=Path(tmp)
            with zipfile.ZipFile(ROOT/OUTPUT/ZIP) as z:z.extractall(work)
            out=work/OUTPUT
            record=out/'registro-temporal.json';record.write_text('{"lectura":null,"prueba_temporal":true}\n');original=sha(record)
            eda=work/'electronica/c3-q3';before={p.name:sha(p) for p in eda.glob('*.kicad_*')}
            env=dict(os.environ)
            if case=='fuente_alterada':
                source=work/'firmware/gtwind_c3_e1/control.h';source.write_text(source.read_text()+'\n// TEMPORARY TEST ONLY\n')
            elif case=='json_invalido':
                (work/'data/electronica-grove-q3.json').write_text('{')
            else:
                env['GTWIND_KICAD_CLI']=str(work/'tool-does-not-exist')
            r=subprocess.run([sys.executable,'cad/grove_q3.py'],cwd=work,env=env,capture_output=True,text=True)
            assert r.returncode!=0,case
            assert not (out/ZIP).exists() and not (out/'manifest.json').exists() and not (out/'compilaciones.json').exists(),case
            assert json.loads((out/'verificacion-flujo.json').read_text())['resultado']=='fallido'
            assert sha(record)==original
            if case in ('fuente_alterada','json_invalido'):assert before=={p.name:sha(p) for p in eda.glob('*.kicad_*')}
            results.append(dict(caso=case,rechazado=True,aprobaciones_eliminadas=True,registro_preservado=True))
    (ROOT/OUTPUT/'verificacion-fallos.json').write_text(json.dumps(dict(revision='C3-Q3',resultado='superado',pruebas_temporales=results),ensure_ascii=False,indent=2)+'\n')
    print('PASS Q3: altered source, invalid JSON and unavailable tool invalidate approvals; records retained')
if __name__=='__main__':main()
