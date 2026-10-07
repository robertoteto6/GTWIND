"""Package the N3 study and precisely the local inputs needed to rebuild it."""
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    c = json.loads((ROOT / 'data/c3-niebla-n3.json').read_text())
    out = ROOT / c['salida']
    files = {'data/c3-niebla-n3.json', 'docs/29-niebla-y-equilibrado-c3.md',
             'cad/analizar_niebla_n3.py', 'cad/analizar_reparto_c3.py',
             'cad/preparar_niebla_n3.py', 'cad/niebla_n3.html', 'cad/empaquetar_niebla_n3.py',
             'tests/niebla_n3_test.py', 'tests/niebla_n3_visor_test.cjs', 'tests/niebla_n3_reproduccion_test.py'}
    files.update(s['ruta'] for s in c['fuentes'])
    cat = json.loads((ROOT / 'outputs/c3-electromontaje-20261006/catalogo.json').read_text())
    for n in cat['boquillas_desmontables']:
        files.add('outputs/c3-electromontaje-20261006/3d/' + n['id'] + '.stl')
    for filename in ['analisis-niebla.json', 'comparacion.csv', 'registro-ensayos.json',
                     'LEEME.md', 'visor-niebla.html', 'verificacion-visor.json', 'visor-390.png']:
        files.add(str((out / filename).relative_to(ROOT)))
    manifest = {'revision': c['revision'], 'archivos': [
        {'ruta': p, 'sha256': hashlib.sha256((ROOT / p).read_bytes()).hexdigest()} for p in sorted(files)]}
    manifest_path = out / 'manifest-sha256.json'
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    files.add(str(manifest_path.relative_to(ROOT)))
    archive = out / 'estudio-niebla-c3-n3.zip'
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(files):
            info = zipfile.ZipInfo(p, date_time=(2026, 10, 7, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED; info.external_attr = 0o644 << 16
            z.writestr(info, (ROOT / p).read_bytes())
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for item in manifest['archivos']:
            assert hashlib.sha256(z.read(item['ruta'])).hexdigest() == item['sha256']
    report = {'revision': c['revision'], 'archivo': archive.name, 'archivos': len(files),
              'sha256': hashlib.sha256(archive.read_bytes()).hexdigest(), 'crc_y_huellas_superados': True}
    (out / 'verificacion-paquete.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
