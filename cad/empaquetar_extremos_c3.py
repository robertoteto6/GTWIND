"""Verified M4 delivery with complete M3/M1/D1 geometry inputs."""
import hashlib
import json
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parents[1]
C=json.loads((ROOT/'data/c3-extremos.json').read_text());OUT=ROOT/C['salida']


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    cat=json.loads((OUT/'catalogo.json').read_text())
    reports={n:json.loads((OUT/f'verificacion-{n}.json').read_text()) for n in ('digital','montaje','visor','paneles')}
    assert all(r['revision']==C['revision'] for r in reports.values())
    geo,mech,view=reports['digital'],reports['montaje'],reports['visor']
    assert not any(geo[n] for n in ('colisiones_impresas','colisiones_componentes','colisiones_entre_referencias','pasos_aire_obstruidos'))
    assert mech['fijaciones']==78 and not mech['vastagos_obstruidos'] and not mech['accesos_obstruidos']
    assert mech['sin_marcos_ni_bridas_en_cristal'] and mech['extremos_tapas_rejilla_conectados_por_asientos']
    for n in ('extraccion_suelo','extraccion_bandeja','extraccion_cubierta'):assert not mech[n]['colisiones']
    for n,count in [('insercion_tuercas_zocalos',12),('insercion_tuercas_extremos',20),('retirada_tapas_y_rejilla',5)]:
        assert len(mech[n])==count and not any(i['colisiones'] for i in mech[n])
    assert len(mech['bocas_tuercas_cubiertas_por_tapas'])==8
    assert mech['alojamientos_juntas_comprobados']==2 and mech['ranuras_rejilla_verificadas']['area_nominal_mm2']==7392
    assert view['piezas_y_herrajes']==dict(pieces=65,screws=78,nuts=78,frames=0)
    assert not view['errores_navegador'] and not view['solicitudes_red'] and view['cambios_reales_webgl_cubierta_y_reserva']
    assert reports['paneles']['dimensiones_conformes_catalogo_glb']
    assembly={p['archivo'] for p in cat['piezas']}
    samples={cat['cupon_fuera_del_montaje']['archivo'],cat['muestra_zocalo_fuera_montaje']['archivo']}
    assert len(assembly)==65 and len(samples)==2
    assert {p.name for p in (OUT/'3d').glob('*.stl')}==assembly|samples
    for p in cat['piezas']:assert sha(OUT/'3d'/p['archivo'])==p['sha256']
    sources=[ROOT/'outputs/c3-minimal-20261004',ROOT/'outputs/c3-montaje-20261004',ROOT/'outputs/c3-compacta-20261004']
    chain=cat
    for src in sources:
        assert sha(src/'catalogo.json')==chain['sha256_catalogo_fuente']
        chain=json.loads((src/'catalogo.json').read_text())
        for p in chain['piezas']:assert sha(src/'3d'/p['archivo'])==p['sha256']
        manifest=json.loads((src/'manifest.json').read_text());prefix=str(src.relative_to(ROOT))+'/'
        for entry in manifest['archivos']:
            if entry['ruta'].startswith(prefix):assert sha(ROOT/entry['ruta'])==entry['sha256']

    lines=['# C3-M4 · Piezas y fijaciones','',
        '65 STL de montaje y dos cupones separados. Vidrio y juntas: referencias comerciales, no imprimir.','',
        '| Pieza | Cantidad | Envolvente mm | Grupo |','| --- | ---: | --- | --- |']
    for p in cat['piezas']:lines.append(f"| {p['archivo']} | {p['cantidad']} | {' × '.join(map(str,p['envolvente_impresion_mm']))} | {p['grupo']} |")
    lines+=['','## Herrajes nominales','',
        'Total nuevo desde D1: 78 tornillos y 78 tuercas M3, cuatro arandelas. Se conservan seis pares internos C2-M1. M4 añade ocho M3×12 bajo el suelo, ocho M3×20 en tapas y cuatro M3×12 en rejilla.','',
        '| Tornillo | Cantidad desde D1 |','| --- | ---: |']
    for n,count in C['montaje']['tornillos_nuevos'].items():lines.append(f'| {n} | {count} |')
    lines+=['','| ID | Función | Tornillo | Origen XYZ mm | Dirección |','| --- | --- | --- | --- | --- |']
    for f in cat['fijaciones']:lines.append(f"| {f['id']} | {f['grupo']} | M3×{f['longitud_mm']} {f['cabeza']} | {f['origen_mm']} | {f['direccion']} |")
    lines+=['','Paneles conservados: dos 349×120×3 mm y techo 349×231×3 mm; corte y unión finales por validar. Las dos juntas en U representan 1 mm instalado, con material pendiente.','',
        'No mezclar suelo ni extremos M3/M4. Usar `docs/18-extremos-y-juntas-vitrina-40cm.md` para secuencia y acceso.']
    (OUT/'piezas-y-fijaciones.md').write_text('\n'.join(lines)+'\n')
    (OUT/'LEEME.md').write_text('''# GTWIND C3-M4 · Extremos sujetos, vidrio sin marcos

4/10/2026. Exterior 400×240×210 mm; Huracán Performante 1:18.
Abrir `visor-vitrina.html`: conjunto, vidrio/extremos, interior y piezas impresas. La cubierta se puede mostrar elevada.

65 STL de montaje en mm, dos cupones fuera del montaje, GLB en metros. Se integran los enderezadores en dos plenums delanteros, se fijan los extremos desde el reverso del suelo y se atornillan tapas/rejilla. Las tapas cubren ocho entradas de tuerca mediante prolongaciones con holgura de montaje, sin sellado validado. Son 78 pares nuevos de tornillo/tuerca desde D1 y cuatro arandelas; seis pares antiguos de caja conservados.

Vidrio nominal M3 conservado: dos 349×120×3 mm y techo 349×231×3 mm. El vidrio sigue sin postes ni bridas. La cubierta se apoya por peso, sin cierre vertical positivo ni transporte validado. Confirmar material, cantos y unión antes del corte.

Dos alojamientos de juntas en U, con rebaje 0,5 mm y holgura de vidrio 0,5 mm. Espesor instalado representado 1 mm; libre 1,2 mm y compresión 16,7 % son supuestos, sin material elegido ni simulación. No hay estanqueidad demostrada. Esquinas, encuentros de base y separación tapa/pared pendientes de cerrar físicamente.

Comprobados en digital: sólidos, choques, siete ventanas de aire, 78 vástagos/asientos/accesos, veinte inserciones nuevas y doce de zócalos; retirada de cubierta, suelo con extremos, bandeja, tapas y rejilla. Las tapas requieren retirar junta y tornillos previamente. El suelo conserva los extremos al levantarse; sus tornillos inferiores se alcanzan en banco.

Rejilla: once ranuras 112×6 mm, área nominal 7.392 mm²; pérdidas no calculadas. Sección visible 225×117 mm, 28,43 m³/h ideales a 0,30 m/s. La simulación A4 del proyecto es independiente; M4 no demuestra uniformidad ni rendimiento instalado.

Guía `docs/18-extremos-y-juntas-vitrina-40cm.md` desde la raíz del paquete. Entradas M3/M1/D1 y fuentes editables incluidas; reproducir según `cad/README.md`. Algunos enlaces de contexto remiten a entregas independientes.

Pendientes: unión y rigidez del vidrio, material/ajuste de juntas y fugas, transporte, retención de luces/boquillas, depósito/caja, arnés compacto, impresión y ensayos reales. Firmware E6 seco conservado. Fabricación completa no liberada.
''')
    names=['README.md','cad/README.md','data/README.md',
        'docs/18-extremos-y-juntas-vitrina-40cm.md','docs/17-vitrina-sin-marcos-40cm.md','docs/15-montaje-vitrina-40cm.md','docs/14-vitrina-40cm.md',
        'data/c3-extremos.json','data/c3-minimal.json','data/c3-montaje.json','data/c3-vitrina-compacta.json',
        'cad/generar_extremos_c3.py','cad/generar_minimal_c3.py','cad/generar_montaje_c3.py',
        'cad/renderizar_vitrina.py','cad/visor_vitrina.html','cad/planos_minimal_c3.py','cad/requirements.txt',
        'cad/empaquetar_extremos_c3.py','cad/empaquetar_minimal_c3.py',
        'tests/compacta_test.py','tests/montaje_c3_test.py','tests/minimal_c3_test.py','tests/extremos_c3_test.py',
        'tests/extremos_c3_reproduccion_test.py','tests/minimal_c3_visor_test.cjs']
    files={ROOT/n for n in names}
    for folder in [OUT,*sources]:
        files.update(p for p in folder.rglob('*') if p.is_file() and p.suffix!='.zip'
            and not(folder==OUT and p.name in {'manifest.json','verificacion-entrega.json'}))
    files=sorted(files)
    manifest=dict(revision=C['revision'],estado='Montaje nominal sin marcos; vidrio, juntas y fabricación sin validar',
        archivos=[dict(ruta=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=sha(p)) for p in files])
    (OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    archive=OUT/'estudio-extremos-c3-m4.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for p in files+[OUT/'manifest.json']:z.write(p,str(p.relative_to(ROOT)))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for entry in manifest['archivos']:assert hashlib.sha256(z.read(entry['ruta'])).hexdigest()==entry['sha256']
    report=dict(revision=C['revision'],zip_verificado=True,sha256_zip=sha(archive),archivos_con_hash=len(files),
        piezas_montaje=65,muestras_fuera_montaje=2,marcos_en_cristal=0,fijaciones_total_desde_D1=78,
        fuentes_M3_M1_D1_conservadas=True,vidrio_y_estanqueidad_validados=False,fabricacion_liberada=False,ensayos_fisicos=0)
    (OUT/'verificacion-entrega.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__':main()
