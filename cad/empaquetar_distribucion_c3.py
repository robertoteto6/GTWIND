"""Self-contained M9, including M8 geometry and import-time catalogue inputs."""
import hashlib
import json
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parents[1]


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    c=json.loads((ROOT/'data/c3-distribucion.json').read_text());out=ROOT/c['salida']
    checks=json.loads((out/'verificacion-montaje.json').read_text());assert checks['pruebas_superadas']
    assert json.loads((out/'verificacion-visor.json').read_text())['rutas']==10
    guide='''# GTWIND · C3-M9: distribuidor y boquillas

6/10/2026. Abrir `visor-vitrina.html`; escoger «Distribuidor por dentro» y
quitar «Mostrar tapas» para ver la cámara. Diez rutas nominalmente libres:
cuatro luces, cinco ramales Ø4/2 y alimentación común Ø6/4. Plano:
`distribucion.svg`; longitudes de estudio: `recorridos.csv`, sin cortes definitivos.

Exterior 400×240×210 mm, Huracán Performante 1:18, vidrio sin marcos. 79 STL de
montaje y siete muestras independientes; 138 pares M3 desde D1. 56 STL M8
idénticos; usar las piezas modificadas M9 juntas. GLB en metros, STL en mm.
Tubos, juntas, vidrio y herrajes del GLB son referencias que no se imprimen.

Comprobaciones nominales: espacio de diez recorridos con galga radial 0,2 mm,
cruces entre galgas, 14 inserciones de tuerca/asientos, cinco accesos a guías,
seis sondas que conectan los puertos a la cámara y siete desmontajes locales
en banco. Guías ya fuera del mástil para abrir tapas; suelo ya separado de la
base, tubos/anclajes retirados y módulos inferiores ausentes para sacar el
distribuidor; distribuidor ya fuera del suelo para abrir su tapa. La galga no
certifica una tolerancia de fabricación. Umbral de solape reportado 0,02 mm³.

30 radios estudiados; 24 construibles y seis rechazados sin reducir radio.
Objetivos: R8 para luces/ramales y R10 para común; material y radios de fabricante
pendientes. Sockets con holgura: no fijan axialmente ni demuestran estanqueidad.
Caudal por ramal, racores, alivio de tracción, arnés y desconexión inicial del
conjunto pendientes. La reserva fan Ø4 sigue sin caber en peine Ø3. No hay
ensayos físicos, G-code, fabricación liberada ni habilitación eléctrica E6.

`referencia-aerodinamica-m9.json` declara las puntas nuevas. A8 conserva M6 y
sus registros; no se trasladan automáticamente condiciones ni mediciones.
Guía: `docs/24-distribuidor-y-boquillas-c3.md` en la raíz extraída.

Reconstruir desde esa raíz:
`python cad/generar_distribucion_c3.py`
`python tests/distribucion_c3_test.py`
`python cad/preparar_distribucion_c3.py`

Entorno CAD compatible con `cad/requirements.txt`, no incluido. Playwright y
Chrome sólo para comprobar el visor. Entradas M8 y catálogos de arranque de los
módulos compartidos incluidos; no hace falta ejecutar generadores históricos.
La prueba de reproducción extrae el ZIP, elimina la salida M9 y compara catálogo,
86 STL, GLB, informe, CSV, HTML, SVG y referencia aerodinámica byte a byte.
CRC y SHA-256 cubren el ZIP. Los enlaces históricos en documentos pueden apuntar
a otros paquetes del proyecto, fuera de esta entrega.
'''
    (out/'LEEME.md').write_text(guide)
    names=['data/c3-distribucion.json','cad/generar_distribucion_c3.py','cad/preparar_distribucion_c3.py',
        'cad/empaquetar_distribucion_c3.py','cad/generar_montaje_c3.py','cad/generar_extremos_c3.py',
        'cad/recorridos_c3.py','cad/preparar_recorridos_c3.py','cad/visor_vitrina.html','cad/requirements.txt',
        'tests/distribucion_c3_test.py','tests/distribucion_c3_visor_test.cjs','tests/distribucion_c3_reproduccion_test.py',
        'docs/24-distribuidor-y-boquillas-c3.md','docs/23-recorridos-cables-y-tubos-c3.md',
        'docs/00-versiones-y-nomenclatura.md','docs/aerodinamica/README.md','README.md','cad/README.md','data/README.md']
    files={ROOT/n for n in names}|{ROOT/f['ruta'] for f in c['fuentes']}
    source=ROOT/c['montaje']['fuente_geometria'];files.update((source/'3d').glob('*'));files.add(source/'catalogo.json')
    for name in ('c3-montaje','c3-extremos'):
        config=ROOT/f'data/{name}.json';files.add(config)
        path=json.loads(config.read_text())['montaje']['fuente_geometria'];files.add(ROOT/path/'catalogo.json')
    files.update(p for p in out.rglob('*') if p.is_file() and p.suffix!='.zip'
        and p.name not in {'manifest.json','verificacion-entrega.json'})
    files=sorted(files)
    manifest=dict(revision=c['revision'],archivos=[dict(ruta=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=sha(p)) for p in files])
    (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    archive=out/'estudio-distribucion-c3-m9.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for p in files+[out/'manifest.json']:z.write(p,str(p.relative_to(ROOT)))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for e in manifest['archivos']:assert hashlib.sha256(z.read(e['ruta'])).hexdigest()==e['sha256']
    report=dict(revision=c['revision'],zip_verificado=True,archivos_con_hash=len(files),sha256_zip=sha(archive),
        entradas_m8_conservadas=True,stl_montaje=79,muestras=7,fijaciones=138,rutas=10,escenarios=30,
        fabricacion_liberada=False,ensayos_fisicos=0)
    (out/'verificacion-entrega.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__':main()
