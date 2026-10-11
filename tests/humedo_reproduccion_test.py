"""Rebuild P3 and independently packaged P1/P2 only in temporary checkouts."""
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


def run(work, *args):
    result = subprocess.run([sys.executable, *args], cwd=work, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    return result


def main():
    config = json.loads((ROOT / 'data/humedo-p3.json').read_text())
    out = ROOT / config['salida']
    expected = (out / 'analisis-humedo.json').read_bytes()
    with tempfile.TemporaryDirectory(prefix='gtwind-p3-') as directory:
        work = Path(directory)
        with zipfile.ZipFile(out / 'modulo-humedo-p3.zip') as archive:
            manifest = json.loads(archive.read(config['salida'] + '/manifest.json'))
            for entry in manifest['archivos']:
                assert hashlib.sha256(archive.read(entry['ruta'])).hexdigest() == entry['sha256'], entry['ruta']
            archive.extractall(work)
        shutil.rmtree(work / config['salida'])
        record = work / 'outputs/registro-prueba-p3.json'
        record.write_bytes(b'{"agua_ml":0,"nivel_mm":null}\n')
        saved = record.read_bytes()
        sources = {e['ruta']:sha(work / e['ruta']) for e in manifest['archivos']
                   if e['ruta'].startswith('outputs/') and not e['ruta'].startswith(config['salida'] + '/')}
        print('Reconstruyendo P3 en carpeta temporal…', flush=True)
        run(work, 'gtwind.py', 'humedo')
        reproduced = work / config['salida']
        assert (reproduced / 'analisis-humedo.json').read_bytes() == expected
        run(work, 'gtwind.py', 'estado')
        assert record.read_bytes() == saved
        # P1/P2 are generated and independently rebuilt from their new ZIPs here;
        # no current or historical P1/P2 delivery in ROOT is modified.
        print('Comprobando P1 y su ZIP independiente en carpeta temporal…', flush=True)
        run(work, 'gtwind.py', 'piloto', '--reproducir')
        print('Comprobando P2 y su ZIP independiente en carpeta temporal…', flush=True)
        run(work, 'gtwind.py', 'campana', '--reproducir')
        for key, folder, filename in [('piloto','cad-parametrico-p1-20261007','cad-parametrico-p1.zip'),
                                     ('piloto_campana','cad-campana-p2-20261007','cad-campana-p2.zip')]:
            package = work / 'outputs' / folder / filename
            with tempfile.TemporaryDirectory(prefix='gtwind-estado-') as empty:
                with zipfile.ZipFile(package) as archive:
                    archive.extractall(empty)
                state = json.loads(run(Path(empty), 'gtwind.py', 'estado').stdout)
                assert state['estudio_humedo']['revision'] == 'C3-P3'
        assert sources == {n:sha(work / n) for n in sources}
        assert record.read_bytes() == saved
        before = {p.name:sha(p) for p in reproduced.iterdir() if p.is_file()}
        source = work / 'data/atomizador-seeed-p3.json'
        original = source.read_bytes()
        source.write_bytes(original + b'\n')
        rejected = subprocess.run([sys.executable,'gtwind.py','humedo'],cwd=work,capture_output=True,text=True)
        assert rejected.returncode != 0 and 'Fuente cambiada' in rejected.stderr
        assert before == {p.name:sha(p) for p in reproduced.iterdir() if p.is_file()}
        source.write_bytes(original)
        previous = sha(reproduced / 'modulo-humedo-p3.zip')
        generator = work / 'cad/humedo_p3.py'
        with generator.open('a') as f:
            f.write('\n_original_analyze=analyze\ndef analyze(active,config):\n    report=_original_analyze(active,config)\n    report["datos_nominales"]["puertos"][0]["intervalo_z_mm"]=[0,4]\n    return report\n')
        failed = subprocess.run([sys.executable,'gtwind.py','humedo'],cwd=work,capture_output=True,text=True)
        assert failed.returncode != 0
        flow = json.loads((reproduced / 'verificacion-flujo.json').read_text())
        assert flow['resultado'] == 'fallido'
        for name in ('modulo-humedo-p3.zip','manifest.json','verificacion-estudio.json',
                     'verificacion-visor.json','verificacion-reproduccion.json'):
            assert not (reproduced / name).exists(), name
        assert any(sha(p)==previous for p in (work/'outputs/historico').glob('*.zip'))
        assert record.read_bytes() == saved
        assert sources == {n:sha(work / n) for n in sources}
    result = dict(revision=config['revision'], reconstruccion_desde_zip=True,
        analisis_identico=True, manifest_verificado=True, referencias_preservadas=True,
        registro_cero_y_null_preservado=True, fuente_modificada_rechazada=True,
        salida_intacta_tras_rechazo=True, fallo_sin_zip_ni_aprobacion_antigua=True,
        entrega_anterior_conservada_con_huella=True, regresiones_p1_p2_temporales=True,
        zip_p1_p2_independientes=True, estado_p3_en_zip_p1_p2=True, fabricacion_liberada=False)
    (out/'verificacion-reproduccion.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False))


if __name__ == '__main__':
    main()
