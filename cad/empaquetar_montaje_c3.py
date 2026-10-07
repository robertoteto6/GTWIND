"""C3-M1 study delivery, preserving source geometry and physical unknowns."""
import hashlib
import json
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parents[1]
C=json.loads((ROOT/'data/c3-montaje.json').read_text());OUT=ROOT/C['salida']
CAT=json.loads((OUT/'catalogo.json').read_text())


def main():
    geom=json.loads((OUT/'verificacion-digital.json').read_text())
    mech=json.loads((OUT/'verificacion-montaje.json').read_text())
    viewer=json.loads((OUT/'verificacion-visor.json').read_text())
    assert geom['revision']==mech['revision']==viewer['revision']==C['revision']
    assert not any(geom[k] for k in ('colisiones_impresas','colisiones_componentes','colisiones_entre_referencias','pasos_aire_obstruidos'))
    assert mech['fijaciones']==46 and not mech['vastagos_obstruidos'] and not mech['accesos_obstruidos']
    assert not mech['extraccion_suelo']['colisiones'] and not mech['extraccion_bandeja']['colisiones']
    assert not viewer['errores_navegador']
    lines=['# C3-M1 · Piezas y fijaciones','',
        '**69 piezas STL de montaje y un cupón separado. Fabricación no liberada.**','',
        '| Pieza | Cantidad | Envolvente mm | Grupo |','| --- | ---: | --- | --- |']
    for p in CAT['piezas']:
        lines.append(f"| {p['archivo']} | {p['cantidad']} | {' × '.join(str(v) for v in p['envolvente_impresion_mm'])} | {p['grupo']} |")
    lines+=['','## Fijaciones nominales','',
        '| ID | Uso | Tornillo | Cabeza | Origen XYZ mm | Dirección |','| --- | --- | --- | --- | --- | --- |']
    for f in CAT['fijaciones']:
        lines.append(f"| {f['id']} | {f['grupo']} | M3×{f['longitud_mm']} | {f['cabeza']} | {f['origen_mm']} | {f['direccion']} |")
    lines+=['','Las 46 tuercas y cuatro arandelas nuevas son herrajes, no STL. Se mantienen además los seis pares internos antiguos de M1.','',
        'Cupón: 70×26×12 mm; estaciones AF 5,7/5,9/6,1 y boca 6,3/6,5/6,7. Probar con impresora y herraje real.']
    (OUT/'piezas-y-fijaciones.md').write_text('\n'.join(lines)+'\n')
    (OUT/'LEEME.md').write_text('''# GTWIND C3-M1 · Montaje inferior desmontable

4/10/2026. Tamaño 400 × 240 × 210 mm; coche a escala 1:18.
Abrir `visor-vitrina.html` y seleccionar «Interior y fijaciones».

69 STL del montaje (mm), cupón de calibración separado y GLB ensamblado (m).
Seis placas unen la base; cuatro puentes unen el suelo; 46 fijaciones nuevas sujetan estructura inferior, extractor y conductos inferiores.
Paneles: dimensiones D1 conservadas. No mezclar los suelos y bases D1/M1.
Catálogo y lista de fijaciones incluyen posiciones y estados de acceso.

Comprobaciones: mallas cerradas, choques, vástagos y acceso de 46 fijaciones; retirada vertical continua de suelo 60 mm y bandeja/fusibles 75 mm tras desmontar lo indicado.
La extracción exige retirar estructura superior/coche/paneles y desconectar tubos/luces; para fusibles, liberar además su cableado y dos tornillos de bandeja.
Las penetraciones de pares roscados lisos son intencionadas y se excluyen de colisiones entre referencias.

Estado: estudio digital. Pendientes retención superior, caja/depósito, juntas, arnés, rigidez, estanqueidad y pruebas reales. No hay laminado, G-code ni CFD.
La geometría de entrada C3-D1 se incluye con sus rutas bajo `outputs/c3-compacta-20261004`; el generador M1 no necesita regenerar C2.
Las fuentes editables y la guía de montaje se incluyen con rutas de proyecto. El firmware E6 no cambia y sigue seco.
''')
    source=ROOT/C['montaje']['fuente_geometria']
    extras=[ROOT/p for p in ['README.md','docs/15-montaje-vitrina-40cm.md','docs/14-vitrina-40cm.md',
        'data/c3-montaje.json','data/c3-vitrina-compacta.json',
        'cad/generar_montaje_c3.py','cad/renderizar_vitrina.py','cad/empaquetar_montaje_c3.py',
        'cad/visor_vitrina.html','cad/requirements.txt',
        'tests/compacta_test.py','tests/montaje_c3_test.py','tests/montaje_c3_visor_test.cjs']]
    extras+=sorted(p for p in source.rglob('*') if p.is_file() and p.suffix!='.zip' and p.name not in {'manifest.json','verificacion-entrega.json'})
    files=sorted(p for p in OUT.rglob('*') if p.is_file() and p.suffix!='.zip' and p.name not in {'manifest.json','verificacion-entrega.json'})+extras
    manifest=dict(revision=C['revision'],estado='Estudio digital, fabricación no liberada',
        archivos=[dict(ruta=str(p.relative_to(ROOT)),bytes=p.stat().st_size,
            sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in files])
    (OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    archive=OUT/'estudio-montaje-c3-m1.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for p in files+[OUT/'manifest.json']:z.write(p,str(p.relative_to(ROOT)))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for item in manifest['archivos']:
            assert hashlib.sha256(z.read(item['ruta'])).hexdigest()==item['sha256']
    report=dict(revision=C['revision'],zip_verificado=True,archivos_con_hash=len(files),
        piezas_montaje=69,cupones_fuera_del_montaje=1,fijaciones_nuevas=46,
        entrada_D1_incluida=True,fabricacion_liberada=False,ensayos_fisicos=0)
    (OUT/'verificacion-entrega.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__':main()
