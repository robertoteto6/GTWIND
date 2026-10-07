"""C3-M3 frameless study package, preserving M1/D1 geometry inputs."""
import hashlib
import json
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parents[1]
C=json.loads((ROOT/'data/c3-minimal.json').read_text());OUT=ROOT/C['salida']


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    cat=json.loads((OUT/'catalogo.json').read_text())
    reports={name:json.loads((OUT/f'verificacion-{name}.json').read_text()) for name in ('digital','montaje','visor','paneles')}
    assert all(r['revision']==C['revision'] for r in reports.values())
    geo,mech,viewer=reports['digital'],reports['montaje'],reports['visor']
    assert not any(geo[k] for k in ('colisiones_impresas','colisiones_componentes','colisiones_entre_referencias','pasos_aire_obstruidos'))
    assert mech['fijaciones']==58 and not mech['vastagos_obstruidos'] and not mech['accesos_obstruidos']
    assert mech['sin_marcos_ni_bridas_en_cristal'] and mech['zonas_laterales_sin_piezas_opacas']
    assert not any(mech[k]['colisiones'] for k in ('extraccion_suelo','extraccion_bandeja','extraccion_cubierta'))
    assert len(mech['insercion_tuercas_zocalos'])==12 and not any(i['colisiones'] for i in mech['insercion_tuercas_zocalos'])
    assert not viewer['errores_navegador'] and not viewer['solicitudes_red']
    assert viewer['piezas_y_herrajes']==dict(pieces=69,screws=58,nuts=58,frames=0)
    assert viewer['cambios_reales_webgl_cubierta_y_reserva']
    assert reports['paneles']['dimensiones_conformes_catalogo_glb']
    assembly={p['archivo'] for p in cat['piezas']}
    samples={cat['cupon_fuera_del_montaje']['archivo'],cat['muestra_zocalo_fuera_montaje']['archivo']}
    assert {p.name for p in (OUT/'3d').glob('*.stl')}==assembly|samples
    assert len(assembly)==69 and len(samples)==2
    sources=[ROOT/C['montaje']['fuente_geometria'],ROOT/'outputs/c3-compacta-20261004'];chain=cat
    for source in sources:
        assert sha(source/'catalogo.json')==chain['sha256_catalogo_fuente']
        chain=json.loads((source/'catalogo.json').read_text())
        for part in chain['piezas']:assert sha(source/'3d'/part['archivo'])==part['sha256']
        manifest=json.loads((source/'manifest.json').read_text());prefix=str(source.relative_to(ROOT))+'/'
        for item in manifest['archivos']:
            if item['ruta'].startswith(prefix):assert sha(ROOT/item['ruta'])==item['sha256'],item['ruta']

    lines=['# C3-M3 · Piezas del estudio sin marcos','',
        '**69 piezas STL de montaje y dos muestras separadas. Fabricación no liberada.**','',
        '| Pieza | Cantidad | Envolvente mm | Grupo |','| --- | ---: | --- | --- |']
    for p in cat['piezas']:
        lines.append(f"| {p['archivo']} | {p['cantidad']} | {' × '.join(str(v) for v in p['envolvente_impresion_mm'])} | {p['grupo']} |")
    lines+=['','## Fijaciones nominales','',
        'Doce M3×8/tuercas fijan los zócalos; total desde D1: 58 tornillos y tuercas, cuatro arandelas. Se conservan seis pares internos C2-M1.','',
        '| ID | Uso | Tornillo | Origen XYZ mm | Dirección |','| --- | --- | --- | --- | --- |']
    for f in cat['fijaciones']:
        lines.append(f"| {f['id']} | {f['grupo']} | M3×{f['longitud_mm']} {f['cabeza']} | {f['origen_mm']} | {f['direccion']} |")
    lines+=['','Vidrio: dos laterales 349×120×3 mm y techo 349×231×3; uniones a canto pendientes de especificar/validar. No imprimir referencias de vidrio o herraje.','',
        'Cupón general y `cupon_zocalo_oculto.stl` fuera del montaje. La muestra de zócalo estudia ranura, inserción de tuerca y labio de 0,5 mm.']
    (OUT/'piezas-y-fijaciones.md').write_text('\n'.join(lines)+'\n')
    (OUT/'LEEME.md').write_text('''# GTWIND C3-M3 · Vitrina sin marcos

4/10/2026. Exterior 400 × 240 × 210 mm; coche 1:18.
Abrir `visor-vitrina.html`. «Levantar cubierta» muestra cómo sale el vidrio completo.

Cambios: postes y bridas superiores eliminados de la geometría; tres paneles propuestos como cubierta transparente en U. Apoyo oculto a ras de base, luz trasladada al suelo y acabado negro candidato.
Se conservan los extremos técnicos de entrada/salida. La cubierta se apoya por peso y guía lateral; no hay cierre vertical positivo ni transporte validado.

69 STL de montaje en mm, cupón general y muestra de zócalo separados; GLB en metros.
58 pares nuevos de tornillo/tuerca desde D1: los 46 inferiores M1 más doce M3×8 de zócalos. Cuatro arandelas, y seis pares internos antiguos, se mantienen.
Vidrio nominal 3 mm: dos laterales 349×120 y techo 349×231 mm. No usar cortes anteriores. DXF y SVG sin compensación de herramienta; cristalería debe confirmar uniones y dimensiones finales.

Comprobaciones digitales: ausencia real de marcos, 69 sólidos, choques, 58 vástagos/asientos/accesos, doce inserciones de tuerca y retirada continua de cubierta 130 mm, suelo con zócalos 60 mm y bandeja/fusibles 75 mm, tras el desmontaje indicado.
Visor sin red, con imagen WebGL comprobada al elevar cubierta/mostrar reserva, cuatro vistas y anchuras de 390/768/1360 px. La vista inicial omite el bloque de reserva del coche; el GLB y catálogo lo conservan para verificar espacio.

Sección visible entre cristales 225×117 mm; paso nominal de entrada 208×110. La ficha `secciones-y-caudales.json` distingue sus balances ideales. A3 no está sincronizado con esa nueva sección visible; no hay CFD ni flujo real validado.

Guía: `docs/17-vitrina-sin-marcos-40cm.md` desde la raíz del paquete. Fuentes editables y geometrías de entrada M1/D1 incluidas; reproducir según `cad/README.md`. El paquete se centra en el incremento mecánico y algunos enlaces de contexto remiten a otras entregas del proyecto.

Pendientes: unión transparente/rigidez del vidrio, sellado, transporte, extremos, luces, boquillas, depósito, caja seca, arnés y ensayos físicos. E6 sigue seco y sin cambios. No hay laminado/G-code ni fabricación completa liberada.
''')
    names=['README.md','cad/README.md','data/README.md','docs/17-vitrina-sin-marcos-40cm.md',
        'docs/15-montaje-vitrina-40cm.md','docs/14-vitrina-40cm.md',
        'data/c3-minimal.json','data/c3-montaje.json','data/c3-vitrina-compacta.json',
        'cad/generar_minimal_c3.py','cad/generar_montaje_c3.py','cad/planos_minimal_c3.py',
        'cad/renderizar_vitrina.py','cad/empaquetar_minimal_c3.py','cad/visor_vitrina.html','cad/requirements.txt',
        'tests/compacta_test.py','tests/montaje_c3_test.py','tests/minimal_c3_test.py','tests/minimal_c3_visor_test.cjs']
    files={ROOT/n for n in names}
    for folder in [OUT,*sources]:
        files.update(p for p in folder.rglob('*') if p.is_file() and p.suffix!='.zip'
            and not (folder==OUT and p.name in {'manifest.json','verificacion-entrega.json'}))
    files=sorted(files)
    manifest=dict(revision=C['revision'],estado='Estudio digital, unión del vidrio y fabricación pendientes',
        archivos=[dict(ruta=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=sha(p)) for p in files])
    (OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    archive=OUT/'estudio-minimal-c3-m3.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for p in files+[OUT/'manifest.json']:z.write(p,str(p.relative_to(ROOT)))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for item in manifest['archivos']:assert hashlib.sha256(z.read(item['ruta'])).hexdigest()==item['sha256']
    report=dict(revision=C['revision'],zip_verificado=True,sha256_zip=sha(archive),archivos_con_hash=len(files),
        piezas_montaje=69,muestras_fuera_montaje=2,marcos_en_cristal=0,bridas_visibles_techo=0,
        fijaciones_total_desde_D1=58,fuentes_M1_D1_conservadas=True,
        union_transparente_validada=False,cierre_vertical_positivo=False,fabricacion_liberada=False,ensayos_fisicos=0)
    (OUT/'verificacion-entrega.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__':main()
