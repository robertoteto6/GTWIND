"""Prove the input closure in the ZIP; reject drift before touching outputs."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    config = json.loads((ROOT / 'data/cad-parametrico.json').read_text())
    out = ROOT / config['salida']
    expected = json.loads((out / 'catalogo.json').read_text())
    calculated = (out / 'comparacion-aire.json').read_bytes()
    with tempfile.TemporaryDirectory(prefix='gtwind-p1-') as directory:
        work = Path(directory)
        with zipfile.ZipFile(out / 'cad-parametrico-p1.zip') as archive:
            manifest = json.loads(archive.read(config['salida'] + '/manifest.json'))
            for entry in manifest['archivos']:
                assert hashlib.sha256(archive.read(entry['ruta'])).hexdigest() == entry['sha256'], entry['ruta']
            archive.extractall(work)
        shutil.rmtree(work / config['salida'])
        # Fictitious data lives only in this temporary extraction, never in a delivered record.
        record = work / 'outputs/registro-prueba.csv'
        record.write_bytes(b'ramal,caudal_l_min\nT1,0\n')
        saved = record.read_bytes()
        result = subprocess.run([sys.executable, 'gtwind.py', 'piloto'], cwd=work, capture_output=True, text=True)
        assert result.returncode == 0, result.stdout + result.stderr
        assert record.read_bytes() == saved
        reproduced = work / config['salida']
        status = subprocess.run([sys.executable, 'gtwind.py', 'estado'], cwd=work, capture_output=True, text=True)
        assert status.returncode == 0, status.stdout + status.stderr
        catalog = json.loads((reproduced / 'catalogo.json').read_text())
        assert (reproduced / 'comparacion-aire.json').read_bytes() == calculated
        for original, regenerated in zip(expected['piezas'], catalog['piezas']):
            assert abs(original['volumen_mm3'] - regenerated['volumen_mm3']) < 1e-6
            assert original['dimensiones_mm'] == regenerated['dimensiones_mm']
            assert original['interior_cola_mm'] == regenerated['interior_cola_mm']
        report = json.loads((reproduced / 'verificacion-cad.json').read_text())
        assert report['comprobaciones_superadas']
        before = {str(p.relative_to(reproduced)): sha(p) for p in reproduced.rglob('*') if p.is_file()}
        source = work / 'data/c3-niebla-cad.json'
        source.write_bytes(source.read_bytes() + b'\n')
        rejected = subprocess.run([sys.executable, 'gtwind.py', 'piloto'], cwd=work, capture_output=True, text=True)
        assert rejected.returncode != 0 and 'Fuente cambiada' in rejected.stderr
        assert record.read_bytes() == saved
        assert before == {str(p.relative_to(reproduced)): sha(p) for p in reproduced.rglob('*') if p.is_file()}
    result = dict(revision=config['revision'], reconstruccion_desde_zip=True, step_volumen_reproducido=True,
                  calculo_identico=True, registro_con_cero_preservado=True, fuente_modificada_rechazada=True,
                  salida_intacta_tras_rechazo=True, fabricacion_liberada=False)
    (out / 'verificacion-reproduccion.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
