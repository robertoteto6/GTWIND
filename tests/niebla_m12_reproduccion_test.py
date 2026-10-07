"""Rebuild M12 from only its ZIP; preserve an existing measured trial."""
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
    c = json.loads((ROOT / 'data/c3-niebla-cad.json').read_text())
    out = ROOT / c['salida']
    paths = ['catalogo.json', 'verificacion-montaje.json', 'comparacion-aire.json', 'inspeccion-condensado.json',
             'visor-vitrina.html', '3d/vitrina-ensamblada.glb', 'boquillas.csv', 'piezas.csv', 'fijaciones.csv', 'registro-ensayos.json']
    paths += [str(p.relative_to(out)) for p in sorted((out / '3d').glob('*.stl'))]
    original = {p: (out / p).read_bytes() for p in paths}
    with tempfile.TemporaryDirectory(prefix='gtwind-m12-') as td:
        work = Path(td)
        with zipfile.ZipFile(out / 'entrada-boquillas-c3-m12.zip') as z:
            assert z.testzip() is None
            manifest = json.loads(z.read(c['salida'] + '/manifest.json'))
            assert all(hashlib.sha256(z.read(e['ruta'])).hexdigest() == e['sha256'] for e in manifest['archivos'])
            z.extractall(work)
        old_inputs = {e['ruta']: (work / e['ruta']).read_bytes() for e in c['fuentes']}
        shutil.rmtree(work / c['salida'])
        for script in ['cad/generar_niebla_m12.py', 'tests/niebla_m12_test.py', 'cad/preparar_niebla_m12.py']:
            r = subprocess.run([sys.executable, str(work / script)], cwd=work, text=True, capture_output=True)
            assert r.returncode == 0, r.stdout + r.stderr
        for p, value in original.items():
            assert (work / c['salida'] / p).read_bytes() == value, p
        record = work / c['salida'] / 'registro-ensayos.json'
        data = json.loads(record.read_text())
        data['ensayos'][0]['observaciones'] = 'Dato ficticio exclusivo de la prueba de preservación.'
        data['ensayos'][0]['reparto_caudal_l_min']['T1'] = 0
        record.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
        saved = record.read_bytes()
        subprocess.run([sys.executable, str(work / 'cad/preparar_niebla_m12.py')], cwd=work, check=True, capture_output=True)
        assert record.read_bytes() == saved
        assert all((work / p).read_bytes() == v for p, v in old_inputs.items())
        # A changed input must be rejected before any output is overwritten.
        changed = work / c['fuentes'][0]['ruta']
        changed.write_bytes(changed.read_bytes() + b'\n')
        rejected = subprocess.run([sys.executable, str(work / 'cad/generar_niebla_m12.py')], cwd=work, capture_output=True)
        assert rejected.returncode != 0 and b'Fuente cambiada' in rejected.stderr
        assert record.read_bytes() == saved
    report = dict(revision=c['revision'], reconstruccion_desde_zip=True, archivos_identicos=len(paths),
                  registro_existente_conservado=True, cero_preservado=True, entradas_modificadas_rechazadas=True,
                  fuentes_anteriores_conservadas=True, ensayos_fisicos=0)
    (out / 'verificacion-reproduccion.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
