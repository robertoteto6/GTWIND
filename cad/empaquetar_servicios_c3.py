"""Verified M5 package including source geometry and local service records."""
import hashlib
import json
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parents[1]
C=json.loads((ROOT/'data/c3-servicios.json').read_text());OUT=ROOT/C['salida']


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    cat=json.loads((OUT/'catalogo.json').read_text())
    reports={n:json.loads((OUT/f'verificacion-{n}.json').read_text()) for n in ('digital','montaje','visor','paneles')}
    assert all(r['revision']==C['revision'] for r in reports.values())
    geo,mech,view=reports['digital'],reports['montaje'],reports['visor']
    assert not any(geo[n] for n in ('colisiones_impresas','colisiones_componentes','colisiones_entre_referencias','pasos_aire_obstruidos'))
    assert mech['fijaciones']==97 and not mech['vastagos_obstruidos'] and not mech['accesos_obstruidos']
    assert mech['sin_marcos_ni_bridas_en_cristal'] and mech['canales_mastiles_y_guias_conectados_por_asientos']
    for n in ('extraccion_suelo','extraccion_bandeja','extraccion_cubierta'):assert not mech[n]['colisiones']
    for n,count in [('insercion_tuercas_zocalos',12),('insercion_tuercas_extremos',20),('retirada_tapas_y_rejilla',5),
                    ('inserciones_tuercas_servicios',19),('pasos_servicios_comprobados',9),('desmontaje_servicios',12)]:
        assert len(mech[n])==count and not any(i['colisiones'] for i in mech[n])
    assert mech['muestra_pie_mastil_verificada'] and mech['alojamientos_juntas_comprobados']==2
    assert view['piezas_y_herrajes']==dict(pieces=65,screws=97,nuts=97,frames=0)
    assert not view['errores_navegador'] and not view['solicitudes_red'] and 'services' in view['modos_comprobados']
    assert view['cambios_reales_webgl_cubierta_y_reserva'] and reports['paneles']['dimensiones_conformes_catalogo_glb']
    assembly={p['archivo'] for p in cat['piezas']}
    samples={cat[n]['archivo'] for n in ('cupon_fuera_del_montaje','muestra_zocalo_fuera_montaje','muestra_pie_mastil_fuera_montaje')}
    assert len(assembly)==65 and len(samples)==3
    assert {p.name for p in (OUT/'3d').glob('*.stl')}==assembly|samples
    for p in cat['piezas']:assert sha(OUT/'3d'/p['archivo'])==p['sha256']
    sources=[ROOT/'outputs'/f'c3-{n}-20261004' for n in ('extremos','minimal','montaje','compacta')]
    chain=cat
    for src in sources:
        assert sha(src/'catalogo.json')==chain['sha256_catalogo_fuente']
        chain=json.loads((src/'catalogo.json').read_text())
        for p in chain['piezas']:assert sha(src/'3d'/p['archivo'])==p['sha256']
        manifest=json.loads((src/'manifest.json').read_text());prefix=str(src.relative_to(ROOT))+'/'
        for entry in manifest['archivos']:
            if entry['ruta'].startswith(prefix):assert sha(ROOT/entry['ruta'])==entry['sha256']

    lines=['# C3-M5 · Piezas, fijaciones y pasos','',
        '65 STL de montaje y tres cupones separados. Referencias de vidrio, herraje, LED, cable y tubo: no imprimir.','',
        '| Pieza | Cantidad | Envolvente mm | Grupo |','| --- | ---: | --- | --- |']
    for p in cat['piezas']:lines.append(f"| {p['archivo']} | {p['cantidad']} | {' × '.join(map(str,p['envolvente_impresion_mm']))} | {p['grupo']} |")
    lines+=['','## Herrajes nominales','',
        '97 tornillos y tuercas nuevos desde D1, cuatro arandelas y seis pares internos antiguos C2-M1. M5 añade ocho M3×8 de canales, cuatro M3×10 de mástiles laterales, dos M3×20 del mástil central y cinco M3×16 de guías.','',
        '| Tornillo | Cantidad desde D1 |','| --- | ---: |']
    for n,count in C['montaje']['tornillos_nuevos'].items():lines.append(f'| {n} | {count} |')
    lines+=['','| ID | Función | Tornillo | Origen XYZ mm | Dirección |','| --- | --- | --- | --- | --- |']
    for f in cat['fijaciones']:lines.append(f"| {f['id']} | {f['grupo']} | M3×{f['longitud_mm']} {f['cabeza']} | {f['origen_mm']} | {f['direccion']} |")
    lines+=['','## Pasos locales','',
        '| ID | Tipo | Centro XY mm | Paso mm | Reserva mm | Z mm |','| --- | --- | --- | ---: | ---: | --- |']
    for p in cat['pasos_servicios']:lines.append(f"| {p['id']} | {p['tipo']} | {p['centro_xy_mm']} | {p['paso_mm']} | {p['reserva_mm']} | {p['z_mm']} |")
    lines+=['','Los nueve pasos no representan conexiones completas, conectores, aislamiento, pasamuros o alivio de tracción. Las tiras LED aún requieren fijación propia.','',
        'Paneles conservados: dos 349×120×3 mm y techo 349×231×3 mm. Corte, unión y juntas reales pendientes. Suelo, puentes con pasos y servicios M5 deben usarse juntos.']
    (OUT/'piezas-y-fijaciones.md').write_text('\n'.join(lines)+'\n')
    (OUT/'LEEME.md').write_text('''# GTWIND C3-M5 · Luces y boquillas sujetas, vidrio sin marcos

4/10/2026. Exterior 400×240×210 mm; Huracán Performante 1:18.
Abrir `visor-vitrina.html`. La vista «Luces y boquillas» muestra suelo transparente, componentes y pasos locales; la cubierta se puede mostrar elevada.

65 STL de montaje en mm, tres muestras separadas, GLB en metros. Canales LED, mástiles y guías sujetos con diecinueve pares nuevos de tornillo/tuerca. Total desde D1: 97 pares y cuatro arandelas; seis pares antiguos de la caja conservados. Los canales y mástiles se atornillan desde el reverso del suelo en banco.

Cuatro pasos de cables Ø4,5 mm con reservas de mazo Ø2,4 mm. Cinco pasos de tubo Ø5 mm, con referencias locales 4/2 mm. Los pasos posteriores/centrales atraviesan los puentes. No representan un arnés, tubos completos, conectores, retención de tiras, alivio de tracción ni sellado. Tampoco prueban cinco salidas de niebla simultáneas.

Vidrio M3 conservado: dos 349×120×3 mm y techo 349×231×3 mm, sin marcos ni bridas. La cubierta sigue apoyada por peso, sin cierre positivo; unión y transporte pendientes. Juntas nominales M4 conservadas, sin material/compresión reales validados.

Comprobados en digital: sólidos, choques, reserva del coche, siete ventanas de aire, 97 vástagos/asientos/accesos, diecinueve inserciones nuevas, nueve pasos con galgas sólidas y doce desmontajes de servicio. Se conservan checks de juntas, extremos, cubierta, suelo y fusibles. El suelo se eleva con luces, mástiles y extremos tras desconectar todos los enlaces inferiores. No prueba impresión, apriete ni resistencia real.

Cupón general, zócalo y nuevo `cupon_pie_mastil.stl` fuera del montaje. La muestra del pie se recorta de la geometría real; requiere ensayo en la impresora elegida.

Guía `docs/19-luces-boquillas-y-pasos-40cm.md` desde la raíz del paquete. Entradas M4/M3/M1/D1 y fuentes editables incluidas; instrucciones de regeneración en `cad/README.md`. Algunos enlaces de contexto remiten a entregas independientes. La simulación A4 es independiente de este incremento mecánico; sin flujo instalado validado.

Pendientes: retención de caja seca/depósito, arnés compacto, tubos de alimentación, fijación de tiras, pasamuros, alivio de tracción, vidrio, juntas y ensayos físicos. Firmware E6 seco conservado. No hay fabricación completa liberada, compras ni G-code.
''')
    names=['README.md','cad/README.md','data/README.md',
        'docs/19-luces-boquillas-y-pasos-40cm.md','docs/18-extremos-y-juntas-vitrina-40cm.md',
        'docs/17-vitrina-sin-marcos-40cm.md','docs/15-montaje-vitrina-40cm.md','docs/14-vitrina-40cm.md',
        'data/c3-servicios.json','data/c3-extremos.json','data/c3-minimal.json','data/c3-montaje.json','data/c3-vitrina-compacta.json',
        'cad/generar_servicios_c3.py','cad/generar_extremos_c3.py','cad/generar_minimal_c3.py','cad/generar_montaje_c3.py',
        'cad/renderizar_vitrina.py','cad/visor_vitrina.html','cad/planos_minimal_c3.py','cad/requirements.txt',
        'cad/empaquetar_servicios_c3.py','cad/empaquetar_extremos_c3.py','cad/empaquetar_minimal_c3.py',
        'tests/compacta_test.py','tests/montaje_c3_test.py','tests/minimal_c3_test.py','tests/extremos_c3_test.py',
        'tests/servicios_c3_test.py','tests/servicios_c3_reproduccion_test.py','tests/extremos_c3_reproduccion_test.py','tests/minimal_c3_visor_test.cjs']
    files={ROOT/n for n in names}
    for folder in [OUT,*sources]:
        files.update(p for p in folder.rglob('*') if p.is_file() and p.suffix!='.zip'
            and not(folder==OUT and p.name in {'manifest.json','verificacion-entrega.json'}))
    files=sorted(files)
    manifest=dict(revision=C['revision'],estado='Montaje y pasos nominales; conexiones, fabricación y ensayos pendientes',
        archivos=[dict(ruta=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=sha(p)) for p in files])
    (OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    archive=OUT/'estudio-servicios-c3-m5.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for p in files+[OUT/'manifest.json']:z.write(p,str(p.relative_to(ROOT)))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for entry in manifest['archivos']:assert hashlib.sha256(z.read(entry['ruta'])).hexdigest()==entry['sha256']
    report=dict(revision=C['revision'],zip_verificado=True,sha256_zip=sha(archive),archivos_con_hash=len(files),
        piezas_montaje=65,muestras_fuera_montaje=3,fijaciones_total_desde_D1=97,marcos_en_cristal=0,
        pasos_servicio=9,fuentes_M4_M3_M1_D1_conservadas=True,conexiones_completas_modeladas=False,
        fabricacion_liberada=False,ensayos_fisicos=0)
    (OUT/'verificacion-entrega.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__':main()
