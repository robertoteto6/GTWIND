"""Self-contained E1/M11 ZIP with immutable input hashes and fixed zip dates."""
import hashlib, json, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/c3-electronica-20261006'
MOUNT=ROOT/'outputs/c3-electromontaje-20261006'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def eligible(p):
    return p.is_file() and p.suffix not in ('.zip','.pyc','.kicad_prl') and p.name!='.DS_Store' and '__pycache__' not in p.parts

def main():
    assert json.loads((MOUNT/'verificacion-montaje.json').read_text())['pruebas_digitales_superadas']
    assert json.loads((MOUNT/'verificacion-visor.json').read_text())['webgl_verificado']
    assert all(p['compilacion_superada'] for p in json.loads((OUT/'compilaciones.json').read_text())['perfiles'].values())
    files=set()
    for folder in ('cad','data','firmware','electronica/c3-e1','electronica/c2-e6','docs'):
        files.update(p for p in (ROOT/folder).rglob('*') if eligible(p))
    files.add(ROOT/'README.md')
    # Modules read these catalogues at import time; only M10 geometry is loaded.
    files.update((ROOT/'outputs').glob('*/catalogo.json'))
    source=ROOT/'outputs/c3-integracion-20261006'
    files.update(p for p in (source/'3d').rglob('*') if eligible(p))
    files.update(p for p in (ROOT/'outputs/c2-placa-arnes-20261003/fuentes').glob('*.kicad_mod'))
    for name in ('catalogo.json','colocacion.json'):
        p=ROOT/'electronica/c2-e6'/name
        if p.exists():files.add(p)
    tests=['electronica_c3_test.py','control_c3_e1_test.cpp','electromontaje_c3_test.py','electromontaje_c3_visor_test.cjs','electronica_c3_reproduccion_test.py']
    files.update(ROOT/'tests'/name for name in tests)
    for folder in (OUT,MOUNT):
        files.update(p for p in folder.rglob('*') if eligible(p) and p.name not in ('manifest-c3-e1.json','verificacion-entrega.json','gtwind-c3-e1-m11.zip.sha256'))
    sources=json.loads((ROOT/'data/c3-electronica.json').read_text())['fuentes_inmutables']
    antecedents=dict(revision='C3-E1/M11',entradas=sources,criterio='C2-E6 y C3-M10 conservados; dependencias de importación incluidas sin regenerar antecedentes')
    (OUT/'antecedentes.json').write_text(json.dumps(antecedents,ensure_ascii=False,indent=2)+'\n');files.add(OUT/'antecedentes.json')
    files=sorted(files)
    assert all(p.is_file() for p in files)
    manifest=dict(revision='C3-E1/M11',fecha='2026-10-07',archivos=[dict(ruta=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=sha(p)) for p in files])
    (OUT/'manifest-c3-e1.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    archive=OUT/'gtwind-c3-e1-m11.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for p in sorted(files+[OUT/'manifest-c3-e1.json']):
            info=zipfile.ZipInfo(str(p.relative_to(ROOT)),(2026,10,7,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16
            z.writestr(info,p.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for e in manifest['archivos']:assert hashlib.sha256(z.read(e['ruta'])).hexdigest()==e['sha256']
    digest=sha(archive)
    (OUT/'gtwind-c3-e1-m11.zip.sha256').write_text(digest+'  gtwind-c3-e1-m11.zip\n')
    report=dict(revision='C3-E1/M11',zip_verificado=True,archivos_con_hash=len(files),bytes=archive.stat().st_size,sha256_zip=digest,reproduccion_temporal='verificacion-reproduccion.json' if (OUT/'verificacion-reproduccion.json').exists() else 'Pendiente',fabricacion_liberada=False)
    (OUT/'verificacion-entrega.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report))

if __name__=='__main__':main()
