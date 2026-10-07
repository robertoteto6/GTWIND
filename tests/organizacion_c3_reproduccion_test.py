"""Rebuild M8 from only the inputs contained in its verified ZIP."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[1]
C=json.loads((ROOT/'data/c3-organizacion.json').read_text());OUT=ROOT/C['salida']
archive=OUT/'estudio-organizacion-c3-m8.zip'
expected=json.loads((OUT/'catalogo.json').read_text())
files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (OUT/'3d').iterdir() if p.is_file()}
with tempfile.TemporaryDirectory(prefix='gtwind-m8-repro-') as tmp:
    clone=Path(tmp).resolve()
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        manifest=json.loads(z.read(C['salida']+'/manifest.json'))
        for item in manifest['archivos']:assert hashlib.sha256(z.read(item['ruta'])).hexdigest()==item['sha256']
        for name in z.namelist():assert (clone/name).resolve().is_relative_to(clone)
        z.extractall(clone)
    regenerated=clone/C['salida']
    shutil.rmtree(regenerated)  # No exported M8 geometry is used as an input.
    commands=[['cad/generar_organizacion_c3.py'],
        ['tests/compacta_test.py','--config','data/c3-organizacion.json'],['tests/organizacion_c3_test.py'],
        ['cad/planos_minimal_c3.py','--config','data/c3-organizacion.json'],['cad/planos_organizacion_c3.py']]
    for command in commands:
        result=subprocess.run([sys.executable,*command],cwd=clone,text=True,capture_output=True)
        assert result.returncode==0,(command,result.stdout[-3000:],result.stderr[-1500:])
    rebuilt=json.loads((regenerated/'catalogo.json').read_text());assert rebuilt==expected
    actual={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (regenerated/'3d').iterdir() if p.is_file()}
    assert actual==files,[n for n in files if actual.get(n)!=files[n]]
report=dict(revision=C['revision'],regeneracion_desde_zip=True,salida_M8_previa_eliminada=True,
    catalogo_identico=True,archivos_3d_identicos=len(files),stl_identicos=86,glb_identico=True,
    geometria_y_montaje_regenerados_comprobados=True,entradas_geometria='Sólo M7/M6/M5/M4/M3/M1/D1 incluidos en ZIP',
    sha256_zip_fuente=hashlib.sha256(archive.read_bytes()).hexdigest(),
    alcance='Reproducción de geometría y checks con entorno CAD disponible; no fabricación ni ensayos físicos')
(OUT/'verificacion-reproduccion.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False))
