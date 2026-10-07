"""Native rules, readable exports and host control tests; no hardware access."""
import json, os, platform, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'outputs/c3-electronica-20261006'
EDA = ROOT/'electronica/c3-e1'

def main():
    cli = os.environ.get('GTWIND_KICAD_CLI', 'kicad-cli')
    commands = [
        ('erc', [cli,'sch','erc','--format','json','--severity-all','--exit-code-violations','-o',str(OUT/'erc.json'),str(EDA/'gtwind-c3-e1.kicad_sch')]),
        ('erc-sistema', [cli,'sch','erc','--format','json','--severity-all','--exit-code-violations','-o',str(OUT/'erc-sistema.json'),str(EDA/'sistema-c3-e1.kicad_sch')]),
        ('drc', [cli,'pcb','drc','--format','json','--all-track-errors','--schematic-parity','--severity-all','--exit-code-violations','-o',str(OUT/'drc.json'),str(EDA/'gtwind-c3-e1.kicad_pcb')]),
        ('esquema-placa', [cli,'sch','export','pdf','-o',str(OUT/'esquema-placa.pdf'),str(EDA/'gtwind-c3-e1.kicad_sch')]),
        ('esquema-sistema', [cli,'sch','export','pdf','-o',str(OUT/'esquema-sistema.pdf'),str(EDA/'sistema-c3-e1.kicad_sch')]),
        ('placa-cobre', [cli,'pcb','export','svg','--mode-single','--layers','F.Cu,B.Cu,F.Silkscreen,Edge.Cuts','--fit-page-to-board','--exclude-drawing-sheet','-o',str(OUT/'placa-cobre.svg'),str(EDA/'gtwind-c3-e1.kicad_pcb')]),
    ]
    log=[]
    for name, args in commands:
        result=subprocess.run(args,cwd=ROOT,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        log.append({'paso':name,'codigo':result.returncode,'salida':result.stdout})
        if result.returncode:
            (OUT/'validacion-nativa.json').write_text(json.dumps(log,ensure_ascii=False,indent=2)+'\n')
            raise RuntimeError(f'{name}: {result.stdout}')
    for name in ('erc','erc-sistema','drc'):
        r=json.loads((OUT/(name+'.json')).read_text())
        assert not r['ignored_checks'] and not r.get('violations') and not r.get('unconnected_items') and not r.get('schematic_parity')
        assert not any(s['violations'] for s in r.get('sheets',[]))
    (OUT/'validacion-nativa.json').write_text(json.dumps(log,ensure_ascii=False,indent=2)+'\n')
    subprocess.run([sys.executable,str(ROOT/'tests/electronica_c3_test.py')],cwd=ROOT,check=True)
    compiler=os.environ.get('GTWIND_CXX','clang++')
    with tempfile.TemporaryDirectory(prefix='gtwind-c3-control-') as temp:
        binary=str(Path(temp)/'control-test')
        result=subprocess.run([compiler,'-std=c++11','-Wall','-Wextra','-Werror',str(ROOT/'tests/control_c3_e1_test.cpp'),'-o',binary],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        assert result.returncode==0,result.stdout
        test=subprocess.run([binary],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        assert test.returncode==0,test.stdout
    (OUT/'verificacion-control.json').write_text(json.dumps(dict(revision='C3-E1',pruebas_host_superadas=True,resultado=test.stdout,compiler=subprocess.check_output([compiler,'--version'],text=True).splitlines()[0],alcance='Lógica y modelo de escritura bajo exclusión mutua; sin ejecución de ISR, PWM ni watchdog sobre una placa.',reinicio_automatico=False,niebla_habilitada=False),ensure_ascii=False,indent=2)+'\n')
    (OUT/'herramientas.json').write_text(json.dumps(dict(python=sys.version.split()[0],kicad=subprocess.check_output([cli,'version'],text=True).strip(),sistema=platform.system(),firmware='Ver compilaciones.json',cad='Ver cad/requirements.txt',validacion_nativa_superada=True),ensure_ascii=False,indent=2)+'\n')
    print('PASS C3-E1: native ERC/DRC, parity, exports and host control')

if __name__=='__main__': main()
