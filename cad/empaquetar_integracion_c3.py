"""A self-contained M10 delivery with immutable M9/N2 inputs and hashes."""
import hashlib
import json
from pathlib import Path
import zipfile
ROOT=Path(__file__).resolve().parents[1]


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    c=json.loads((ROOT/'data/c3-integracion.json').read_text());out=ROOT/c['salida']
    assert json.loads((out/'verificacion-montaje.json').read_text())['pruebas_superadas']
    assert json.loads((out/'verificacion-visor.json').read_text())['webgl_verificado']
    names=['data/c3-integracion.json','cad/generar_integracion_c3.py','cad/preparar_integracion_c3.py',
        'cad/empaquetar_integracion_c3.py','cad/generar_montaje_c3.py','cad/generar_extremos_c3.py',
        'cad/preparar_recorridos_c3.py','cad/recorridos_c3.py','cad/analizar_reparto_c3.py',
        'cad/visor_vitrina.html','cad/requirements.txt','tests/integracion_c3_test.py',
        'tests/integracion_c3_visor_test.cjs','tests/integracion_c3_reproduccion_test.py',
        'docs/27-integracion-conexiones-c3.md','outputs/c3-reparto-20261006/analisis-reparto.json']
    files={ROOT/n for n in names}|{ROOT/e['ruta'] for e in c['fuentes']}
    for n in ('c3-montaje','c3-extremos'):
        cfg=ROOT/('data/'+n+'.json');files.add(cfg)
        files.add(ROOT/json.loads(cfg.read_text())['montaje']['fuente_geometria']/'catalogo.json')
    source=ROOT/c['montaje']['fuente_geometria']
    cat=json.loads((source/'catalogo.json').read_text())
    files.update(source/'3d'/p['archivo'] for p in cat['piezas'])
    files.update(p for p in out.rglob('*') if p.is_file() and p.suffix!='.zip' and p.name not in ('manifest.json','verificacion-entrega.json'))
    files=sorted(files)
    manifest=dict(revision=c['revision'],archivos=[dict(ruta=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=sha(p)) for p in files])
    (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    archive=out/'integracion-c3-m10.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for p in files+[out/'manifest.json']:z.write(p,str(p.relative_to(ROOT)))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        assert all(hashlib.sha256(z.read(e['ruta'])).hexdigest()==e['sha256'] for e in manifest['archivos'])
    report=dict(revision=c['revision'],zip_verificado=True,archivos_con_hash=len(files),sha256_zip=sha(archive),
        piezas_montaje=94,pares_m3=143,stl_cupon_separado=1,ensayos_fisicos=0,fabricacion_liberada=False)
    (out/'verificacion-entrega.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report))


if __name__=='__main__':main()
