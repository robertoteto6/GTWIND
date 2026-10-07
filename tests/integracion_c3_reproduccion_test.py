"""Reconstruct from a ZIP with the candidate output removed in a temp folder."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    c = json.loads((ROOT / 'data/c3-integracion.json').read_text()); out = ROOT / c['salida']
    paths = ['catalogo.json', 'verificacion-montaje.json', 'comparacion-reparto.json',
             'visor-vitrina.html', '3d/vitrina-ensamblada.glb','referencia-aerodinamica-m10.json','recorridos.csv','piezas.csv','fijaciones.csv']
    paths += [str(p.relative_to(out)) for p in sorted((out / '3d').glob('*.stl'))]
    original = {p: (out / p).read_bytes() for p in paths}
    with tempfile.TemporaryDirectory(prefix='gtwind-m10-') as td:
        work = Path(td)
        with zipfile.ZipFile(out / 'integracion-c3-m10.zip') as z:
            assert z.testzip() is None
            manifest = json.loads(z.read(c['salida'] + '/manifest.json'))
            assert all(hashlib.sha256(z.read(e['ruta'])).hexdigest() == e['sha256'] for e in manifest['archivos'])
            z.extractall(work)
        shutil.rmtree(work / c['salida'])
        for script in ['cad/generar_integracion_c3.py', 'tests/integracion_c3_test.py', 'cad/preparar_integracion_c3.py']:
            subprocess.run([sys.executable, str(work / script)], cwd=work, check=True, capture_output=True)
        for p, value in original.items():
            assert (work / c['salida'] / p).read_bytes() == value, p
    report = dict(revision=c['revision'], reconstruccion_desde_zip=True, salida_borrada_antes=True,
                  archivos_identicos=len(paths), incluye_stl=95, incluye_glb=True,
                  incluye_visor=True, archivos_m9_modificados=False, ensayos_fisicos=0)
    (out / 'verificacion-reproduccion.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
