"""Rebuild P2 from its complete ZIP; prove preservation and failure behaviour."""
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
    config = json.loads((ROOT / 'data/cad-campana-p2.json').read_text())
    out = ROOT / config['salida']
    expected = json.loads((out / 'catalogo.json').read_text())
    with tempfile.TemporaryDirectory(prefix='gtwind-p2-') as directory:
        work = Path(directory)
        with zipfile.ZipFile(out / 'cad-campana-p2.zip') as archive:
            manifest = json.loads(archive.read(config['salida'] + '/manifest.json'))
            for entry in manifest['archivos']:
                assert hashlib.sha256(archive.read(entry['ruta'])).hexdigest() == entry['sha256'], entry['ruta']
            archive.extractall(work)
        shutil.rmtree(work / config['salida'])
        # Only temporary fixtures have test measurements.
        record = work / 'outputs/registro-prueba.json'
        record.write_text('{"caudal_l_min":0,"presion_pa":null}\n')
        saved = record.read_bytes()
        before_inputs = {e['ruta']: sha(work / e['ruta']) for e in manifest['archivos']
                         if e['ruta'].startswith('outputs/') and not e['ruta'].startswith(config['salida'] + '/')}
        result = subprocess.run([sys.executable, 'gtwind.py', 'campana'], cwd=work, capture_output=True, text=True)
        assert result.returncode == 0, result.stdout + result.stderr
        assert record.read_bytes() == saved
        assert before_inputs == {name: sha(work / name) for name in before_inputs}
        reproduced = work / config['salida']
        catalog = json.loads((reproduced / 'catalogo.json').read_text())
        assert abs(expected['volumen_mm3'] - catalog['volumen_mm3']) < 1e-6
        assert expected['dimensiones_mm'] == catalog['dimensiones_mm']
        report = json.loads((reproduced / 'verificacion-cad.json').read_text())
        assert report['comprobaciones_superadas'] and len(report['rutas_galga_radial_02mm']) == 18
        assert len(report['pasos']) == 4 and report['mantenimiento']['posiciones'] == 81
        before = {str(p.relative_to(reproduced)): sha(p) for p in reproduced.rglob('*') if p.is_file()}
        source = work / 'data/campana-m12-referencia.json'
        original = source.read_bytes()
        source.write_bytes(original + b'\n')
        rejected = subprocess.run([sys.executable, 'gtwind.py', 'campana'], cwd=work, capture_output=True, text=True)
        assert rejected.returncode != 0 and 'Fuente cambiada' in rejected.stderr
        assert record.read_bytes() == saved
        assert before == {str(p.relative_to(reproduced)): sha(p) for p in reproduced.rglob('*') if p.is_file()}
        source.write_bytes(original)
        # A valid solid with wrong geometry must invalidate the previous approval
        # and ZIP. Inject only into the isolated copy of the editable generator.
        generator = work / 'cad/campana_parametrica.py'
        prior_zip = sha(reproduced / 'cad-campana-p2.zip')
        with generator.open('a') as f:
            f.write('\ndef hood(config):\n    return box([80,80,10], [30,133,72])\n')
        failed = subprocess.run([sys.executable, 'gtwind.py', 'campana'], cwd=work, capture_output=True, text=True)
        assert failed.returncode != 0, failed.stdout + failed.stderr
        flow = json.loads((reproduced / 'verificacion-flujo.json').read_text())
        assert flow['resultado'] == 'fallido'
        assert not (reproduced / 'cad-campana-p2.zip').exists()
        assert not (reproduced / 'verificacion-cad.json').exists()
        history = list((work / 'outputs/historico').glob('*.zip'))
        assert any(sha(p) == prior_zip for p in history), 'Entrega anterior no conservada'
        assert record.read_bytes() == saved
    result = dict(revision=config['revision'], reconstruccion_desde_zip=True,
                  step_volumen_reproducido=True, interfaces_recalculadas=True,
                  referencias_preservadas=True, registro_cero_y_null_preservado=True,
                  fuente_modificada_rechazada=True, salida_intacta_tras_rechazo=True,
                  fallo_geometrico_sin_zip_ni_aprobacion_antigua=True, fabricacion_liberada=False)
    result['entrega_anterior_conservada_con_huella'] = True
    (out / 'verificacion-reproduccion.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
