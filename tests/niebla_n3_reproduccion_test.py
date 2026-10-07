"""Rebuild only from the delivered ZIP, checking bytes and record preservation."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs/c3-niebla-20261007'


def main():
    archive = OUT / 'estudio-niebla-c3-n3.zip'
    generated = ['analisis-niebla.json', 'comparacion.csv', 'visor-niebla.html', 'LEEME.md']
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        with zipfile.ZipFile(archive) as z:
            assert z.testzip() is None
            z.extractall(root)
        manifest = json.loads((root / 'outputs/c3-niebla-20261007/manifest-sha256.json').read_text())
        for entry in manifest['archivos']:
            assert hashlib.sha256((root / entry['ruta']).read_bytes()).hexdigest() == entry['sha256']
        out = root / 'outputs/c3-niebla-20261007'
        expected = {name: (out / name).read_bytes() for name in generated}
        for name in generated:
            (out / name).unlink()
        record_path = out / 'registro-ensayos.json'
        record = json.loads(record_path.read_text())
        record['ensayos'][0]['medidas']['observaciones'] = 'Prueba de preservación; no medida física'
        record_path.write_text(json.dumps(record))
        saved_record = record_path.read_bytes()
        for script in ['cad/analizar_niebla_n3.py', 'cad/preparar_niebla_n3.py', 'tests/niebla_n3_test.py']:
            subprocess.run([sys.executable, str(root / script)], cwd=root, check=True,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        for name in generated:
            assert (out / name).read_bytes() == expected[name], name
        assert record_path.read_bytes() == saved_record
    report = {'revision': 'C3-N3', 'sha256_zip': hashlib.sha256(archive.read_bytes()).hexdigest(),
              'reconstruccion_desde_zip': True, 'archivos_identicos': generated,
              'registro_existente_conservado': True, 'pruebas_calculo': 8, 'pruebas_superadas': True}
    (OUT / 'verificacion-reproduccion.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
