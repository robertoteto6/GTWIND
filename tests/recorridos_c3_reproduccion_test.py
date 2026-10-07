"""Extract ZIP, delete generated R1 outputs, reproduce without historic generators."""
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
    c=json.loads((ROOT/'data/c3-recorridos.json').read_text());out=ROOT/c['salida']
    names=['configuracion.json','verificacion-recorridos.json','recorridos.csv','recorridos.svg',
           'visor-recorridos.html','3d/recorridos-m8.glb']
    digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    expected={n:digest(out/n) for n in names}
    with tempfile.TemporaryDirectory(prefix='gtwind-r1-reproduccion-') as folder:
        root=Path(folder)
        with zipfile.ZipFile(out/'estudio-recorridos-c3-r1.zip') as z:
            assert z.testzip() is None
            for n in z.namelist():assert not Path(n).is_absolute() and '..' not in Path(n).parts
            z.extractall(root)
        target=root/c['salida'];shutil.rmtree(target)
        r=subprocess.run([sys.executable,'cad/preparar_recorridos_c3.py'],cwd=root,capture_output=True,text=True)
        assert r.returncode==0,r.stdout+r.stderr
        actual={n:digest(target/n) for n in names};assert actual==expected,[(n,expected[n],actual[n]) for n in names if actual[n]!=expected[n]]
        r=subprocess.run([sys.executable,'tests/recorridos_c3_test.py'],cwd=root,capture_output=True,text=True)
        assert r.returncode==0,r.stdout+r.stderr
    report=dict(revision=c['revision'],zip_extraido_y_salida_r1_eliminada=True,
        reconstruccion_desde_entradas_m8=True,archivos_coinciden_byte_a_byte=names,
        pruebas_geometria_en_paquete_superadas=True,dependencias_runtime_incluidas=False)
    (out/'verificacion-reproduccion.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__':main()
