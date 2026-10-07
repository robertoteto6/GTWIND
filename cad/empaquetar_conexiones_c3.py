"""Package the standalone N2 module and the exact reference inputs it reads."""
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    c = json.loads((ROOT / 'data/c3-conexiones.json').read_text()); out = ROOT / c['salida']
    assert json.loads((out / 'verificacion-conexiones.json').read_text())['pruebas_superadas']
    assert json.loads((out / 'verificacion-visor.json').read_text())['webgl_verificado']
    names = ['data/c3-conexiones.json', 'cad/generar_conexiones_c3.py', 'cad/preparar_conexiones_c3.py',
             'cad/empaquetar_conexiones_c3.py', 'cad/generar_montaje_c3.py', 'cad/generar_extremos_c3.py',
             'cad/preparar_recorridos_c3.py', 'cad/recorridos_c3.py', 'cad/analizar_reparto_c3.py',
             'cad/visor_vitrina.html', 'cad/requirements.txt', 'tests/conexiones_c3_test.py',
             'tests/conexiones_c3_visor_test.cjs', 'tests/conexiones_c3_reproduccion_test.py',
             'docs/26-conexiones-desmontables-c3.md', 'docs/25-reparto-de-niebla-c3.md',
             'outputs/c3-reparto-20261006/LEEME.md', 'outputs/c3-reparto-20261006/analisis-reparto.json']
    files = {ROOT / n for n in names} | {ROOT / e['ruta'] for e in c['fuentes']}
    n1 = json.loads((ROOT / 'outputs/c3-reparto-20261006/analisis-reparto.json').read_text())
    files.update(ROOT / e['ruta'] for e in n1['fuentes_locales'])
    # Shared geometry helpers read these catalogues at import time, although
    # N2 does not load their STL or generate any historic mechanical revision.
    for n in ('c3-montaje', 'c3-extremos'):
        config = ROOT / ('data/' + n + '.json'); files.add(config)
        files.add(ROOT / json.loads(config.read_text())['montaje']['fuente_geometria'] / 'catalogo.json')
    files.update(p for p in out.rglob('*') if p.is_file() and p.suffix != '.zip'
                 and p.name not in ('manifest.json', 'verificacion-entrega.json'))
    files = sorted(files)
    manifest = dict(revision=c['revision'], archivos=[dict(ruta=str(p.relative_to(ROOT)),
                                                         bytes=p.stat().st_size, sha256=sha(p)) for p in files])
    (out / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    archive = out / 'modulo-conexiones-c3-n2.zip'
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
        for p in files + [out / 'manifest.json']:
            z.write(p, str(p.relative_to(ROOT)))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        assert all(hashlib.sha256(z.read(e['ruta'])).hexdigest() == e['sha256'] for e in manifest['archivos'])
    report = dict(revision=c['revision'], zip_verificado=True, archivos_con_hash=len(files),
                  sha256_zip=sha(archive), piezas_candidatas=10, fijaciones_candidatas=5,
                  sustituye_m9=False, rutas_anchas_integradas=False, fabricacion_liberada=False, ensayos_fisicos=0)
    (out / 'verificacion-entrega.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
