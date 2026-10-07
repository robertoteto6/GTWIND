"""Rebuild E1/M11 in this checkout; use a new extracted directory for review."""
import os, json, subprocess, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
    out=ROOT/'outputs/c3-electronica-20261006';out.mkdir(parents=True,exist_ok=True)
    native_python=os.environ.get('GTWIND_KICAD_PYTHON')
    if not native_python:
        raise RuntimeError('GTWIND_KICAD_PYTHON must name the KiCad Python with pcbnew. Validation is blocked; no success reported.')
    node=os.environ.get('GTWIND_NODE','node')
    steps=[
        ('prepare', [sys.executable,'cad/preparar_electronica_c3.py']),
        ('route', [sys.executable,'cad/rutear_electronica_c3.py']),
        ('canonical', [native_python,'cad/normalizar_electronica_c3.py']),
        ('contract', [sys.executable,'cad/preparar_contrato_electrico_c3.py']),
        ('native-and-control', [sys.executable,'cad/verificar_electronica_c3.py']),
        ('geometry', [sys.executable,'cad/generar_electromontaje_c3.py']),
        ('assembly', [sys.executable,'tests/electromontaje_c3_test.py']),
        ('firmware', [sys.executable,'cad/compilar_control_c3.py']),
        ('documentation', [sys.executable,'cad/documentar_electronica_c3.py']),
        ('viewer', [sys.executable,'cad/preparar_entrega_c3_e1.py']),
        ('browser', [node,'tests/electromontaje_c3_visor_test.cjs']),
    ]
    history=[]
    for name,args in steps:
        print('C3 reconstruction: '+name,flush=True);start=time.monotonic()
        try:
            result=subprocess.run(args,cwd=ROOT,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            (out/('reconstruccion-'+name+'.txt')).write_text(result.stdout)
            history.append(dict(paso=name,codigo=result.returncode,segundos=round(time.monotonic()-start,2)))
            (out/'reconstruccion-pasos.json').write_text(json.dumps(history,indent=2)+'\n')
            if result.returncode:raise RuntimeError(f'{name} failed: {result.stdout[-6000:]}')
        except FileNotFoundError as error:
            raise RuntimeError(f'{name}: tool unavailable, validation blocked: {error}') from error
    print('PASS: E1/M11 reconstructed with native checks, both firmware profiles and offline browser',flush=True)

if __name__=='__main__':main()
