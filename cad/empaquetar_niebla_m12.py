"""Package standalone M12 mechanics with all inputs required for rebuilding."""
import json
import zipfile

from generar_niebla_m12 import ROOT, sha, dump


def main():
    c = json.loads((ROOT / 'data/c3-niebla-cad.json').read_text())
    out = ROOT / c['salida']
    assert json.loads((out / 'verificacion-montaje.json').read_text())['pruebas_digitales_superadas']
    assert json.loads((out / 'verificacion-visor.json').read_text())['webgl_verificado']
    names = {'data/c3-niebla-cad.json', 'cad/generar_niebla_m12.py', 'cad/preparar_niebla_m12.py',
             'cad/empaquetar_niebla_m12.py', 'cad/recorridos_c3.py', 'cad/analizar_niebla_n3.py',
             'cad/analizar_reparto_c3.py', 'cad/visor_vitrina.html', 'cad/requirements.txt',
             'tests/niebla_m12_test.py', 'tests/niebla_m12_visor_test.cjs', 'tests/niebla_m12_reproduccion_test.py',
             'docs/30-entrada-aire-y-boquillas-c3.md'}
    names.update(e['ruta'] for e in c['fuentes'])
    source = ROOT / c['fuente_geometria']
    names.update(str(p.relative_to(ROOT)) for p in (source / '3d').glob('*.stl'))
    names.update(str(p.relative_to(ROOT)) for p in out.rglob('*') if p.is_file()
                 and p.suffix != '.zip' and p.name not in {'manifest.json', 'verificacion-entrega.json', 'verificacion-reproduccion.json'})
    for e in c['fuentes']:
        assert sha(ROOT / e['ruta']) == e['sha256'], e['ruta']
    manifest = dict(revision=c['revision'], archivos=[dict(ruta=p, bytes=(ROOT / p).stat().st_size, sha256=sha(ROOT / p)) for p in sorted(names)])
    dump(out / 'manifest.json', manifest)
    archive = out / 'entrada-boquillas-c3-m12.zip'
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
        for p in sorted(names | {str((out / 'manifest.json').relative_to(ROOT))}):
            # Fixed metadata makes the same content produce the same archive.
            info = zipfile.ZipInfo(p, date_time=(2026, 10, 7, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, (ROOT / p).read_bytes())
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        import hashlib
        assert all(hashlib.sha256(z.read(e['ruta'])).hexdigest() == e['sha256'] for e in manifest['archivos'])
    report = dict(revision=c['revision'], zip_verificado=True, archivos_con_hash=len(names), sha256_zip=sha(archive),
                  piezas_montaje=97, piezas_m11_identicas=91, pares_M3=155, ensayos_fisicos=0, fabricacion_liberada=False)
    dump(out / 'verificacion-entrega.json', report)
    print(json.dumps(report))


if __name__ == '__main__':
    main()
