"""Extract M9 ZIP, remove outputs and regenerate from unchanged M8 geometry."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[1]


def main():
    c=json.loads((ROOT/'data/c3-distribucion.json').read_text());out=ROOT/c['salida']
    names=['catalogo.json','configuracion.json','verificacion-montaje.json','recorridos.csv',
        'piezas.csv','fijaciones.csv','distribucion.svg','visor-vitrina.html','referencia-aerodinamica-m9.json']
    names+=sorted(str(p.relative_to(out)) for p in (out/'3d').glob('*'))
    assert len([n for n in names if n.endswith('.stl')])==86
    digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    expected={n:digest(out/n) for n in names}
    with tempfile.TemporaryDirectory(prefix='gtwind-m9-reproduccion-') as folder:
        root=Path(folder)
        with zipfile.ZipFile(out/'estudio-distribucion-c3-m9.zip') as z:
            assert z.testzip() is None
            for n in z.namelist():assert not Path(n).is_absolute() and '..' not in Path(n).parts
            z.extractall(root)
        target=root/c['salida'];shutil.rmtree(target)
        for command in ('cad/generar_distribucion_c3.py','tests/distribucion_c3_test.py','cad/preparar_distribucion_c3.py'):
            r=subprocess.run([sys.executable,command],cwd=root,capture_output=True,text=True)
            assert r.returncode==0,r.stdout+r.stderr
        actual={n:digest(target/n) for n in names}
        assert actual==expected,[(n,expected[n],actual[n]) for n in names if actual[n]!=expected[n]]
        assert sorted(p.name for p in (target/'3d').glob('*'))==sorted(p.name for p in (out/'3d').glob('*'))
    report=dict(revision=c['revision'],zip_extraido_y_salida_m9_eliminada=True,
        reconstruccion_desde_entradas_m8=True,archivos_coinciden_byte_a_byte=names,
        pruebas_geometria_en_paquete_superadas=True,dependencias_runtime_incluidas=False)
    (out/'verificacion-reproduccion.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(revision=c['revision'],reproduccion_superada=True,archivos_identicos=len(names)),ensure_ascii=False))


if __name__=='__main__':main()
