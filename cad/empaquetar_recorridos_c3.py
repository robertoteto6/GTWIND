"""Self-contained R1 study, including the unchanged M8 input meshes."""
import hashlib
import json
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parents[1]


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    c=json.loads((ROOT/'data/c3-recorridos.json').read_text());out=ROOT/c['salida']
    guide='''# GTWIND · C3-R1: recorridos sobre M8

6/10/2026. Abrir `visor-recorridos.html`: cuatro recorridos de luces verdes,
nominalmente libres; cinco candidatos de tubo rojos, con interferencias.
El selector permite consultar cada ruta y sus obstáculos. Plano: `recorridos.svg`.

Exterior 400×240×210 mm, Huracán Performante 1:18. M8 sigue siendo la referencia
mecánica. Sus 79 STL se incluyen como entradas conservadas, no como una revisión
nueva liberada. El GLB R1 está en metros y contiene referencias de rutas que
no se imprimen. Conexiones reales, bucles y diámetros comerciales pendientes.

Luces: cuatro ramales nominales Ø2,4 con radio de diseño 8 mm; longitudes entre
puntos de servicio __LONGITUDES__ mm. Galga radial de 0,2 mm libre
frente a piezas y referencias; envolventes nominales LED sin choques mutuos.
Interiores, conectores y reserva de mantenimiento no incluidos: no son cortes.
Los pasos de entrada usan X=37,6 dentro del taladro centrado en X=38 para evitar
el labio del zócalo por debajo de Z=86.

Tubos: cinco rutas candidatas Ø4/2 a puntos hipotéticos de distribuidor. Hay
choques con campana, entrada de aire, soportes y otras piezas, y diez cruces
entre tubos. Sus longitudes no se usan para cortar. No se demuestra que toda
alternativa sea imposible. Falta una salida común/distribuidor y revisar guiado.
La reserva fan Ø4 no cabe en los peines Ø3; cable Grove original sin extensión.

27 escenarios de radios; 18 construibles y nueve R=12 rechazados sin reducir
automáticamente el radio. Los radios son objetivos, no valores de fabricante.
Informes: `verificacion-recorridos.json`, `verificacion-pruebas.json`,
`verificacion-visor.json` y, tras comprobar ZIP, `verificacion-reproduccion.json`.

Guía completa: `docs/23-recorridos-cables-y-tubos-c3.md` en la raíz extraída.
El paquete incluye código, configuración y entradas necesarias para reproducir
el estudio. Usar entorno CAD compatible con `cad/requirements.txt`; no incluido.
Playwright/Chrome necesarios sólo para la prueba del visor. Enlaces de contexto
en README/docs pueden apuntar a otros paquetes del proyecto, fuera de este ZIP.

Reconstruir: `python cad/preparar_recorridos_c3.py`; comprobar geometría con
`python tests/recorridos_c3_test.py`. La reproducción temporal compara JSON,
CSV, SVG, HTML y GLB byte a byte. CRC y SHA-256 cubren los archivos del ZIP.
No sustituye ensayos físicos, prueba de sellado o funcionamiento de niebla.
'''
    report=json.loads((out/'verificacion-recorridos.json').read_text())
    lengths=[next(v['longitud_mm'] for v in r['escenarios'] if v['radio_mm']==r['radio_objetivo_mm'])
             for r in report['rutas'] if r['tipo']=='cable']
    guide=guide.replace('__LONGITUDES__',' / '.join(f'{v:.1f}'.replace('.',',') for v in lengths))
    (out/'LEEME.md').write_text(guide)
    names=['data/c3-recorridos.json','cad/recorridos_c3.py','cad/preparar_recorridos_c3.py',
        'cad/empaquetar_recorridos_c3.py','cad/visor_vitrina.html','cad/requirements.txt',
        'tests/recorridos_c3_test.py','tests/recorridos_c3_visor_test.cjs','tests/recorridos_c3_reproduccion_test.py',
        'docs/23-recorridos-cables-y-tubos-c3.md','docs/22-organizacion-interior-vitrina-40cm.md',
        'docs/00-versiones-y-nomenclatura.md','README.md','cad/README.md','data/README.md']
    files={ROOT/n for n in names}|{ROOT/f['ruta'] for f in c['fuentes']}
    source=ROOT/c['fuente_geometria'];files.update((source/'3d').glob('*'));files.add(source/'catalogo.json')
    files.update(p for p in out.rglob('*') if p.is_file() and p.suffix!='.zip'
        and p.name not in {'manifest.json','verificacion-entrega.json'})
    files=sorted(files)
    manifest=dict(revision=c['revision'],archivos=[dict(ruta=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=sha(p)) for p in files])
    (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    archive=out/'estudio-recorridos-c3-r1.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for p in files+[out/'manifest.json']:z.write(p,str(p.relative_to(ROOT)))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for e in manifest['archivos']:assert hashlib.sha256(z.read(e['ruta'])).hexdigest()==e['sha256']
    report=dict(revision=c['revision'],zip_verificado=True,archivos_con_hash=len(files),sha256_zip=sha(archive),
        entradas_m8_conservadas=True,rutas_estudiadas=9,escenarios=27,nuevos_stl=0,
        fabricacion_liberada=False,ensayos_fisicos=0)
    (out/'verificacion-entrega.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__':main()
