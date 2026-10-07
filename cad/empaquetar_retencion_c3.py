"""Verified M7 package including source geometry and lower module records."""
import hashlib
import json
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parents[1]
C=json.loads((ROOT/'data/c3-retencion.json').read_text());OUT=ROOT/C['salida']


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    cat=json.loads((OUT/'catalogo.json').read_text())
    reports={n:json.loads((OUT/f'verificacion-{n}.json').read_text()) for n in ('digital','montaje','visor','paneles')}
    assert all(r['revision']==C['revision'] for r in reports.values())
    geo,mech,view=reports['digital'],reports['montaje'],reports['visor']
    assert not any(geo[n] for n in ('colisiones_impresas','colisiones_componentes','colisiones_entre_referencias','pasos_aire_obstruidos'))
    assert mech['fijaciones']==126 and not mech['vastagos_obstruidos'] and not mech['accesos_obstruidos']
    assert mech['sin_marcos_ni_bridas_en_cristal'] and mech['canales_mastiles_y_guias_conectados_por_asientos']
    assert mech['caja_y_deposito_conectados_por_asientos'] and mech['fondo_bandeja_sin_taladros']
    assert mech['muestra_anclaje_modulo_verificada']
    assert len(mech['inserciones_tuercas_modulos'])==16 and not any(i['colisiones'] for i in mech['inserciones_tuercas_modulos'])
    assert len(mech['desmontaje_modulos'])==4 and not any(i['colisiones'] for i in mech['desmontaje_modulos'])
    assert view['tapas_interiores_interactivas_comprobadas'] and 'modules' in view['modos_comprobados']
    for n in ('extraccion_suelo','extraccion_bandeja','extraccion_cubierta'):assert not mech[n]['colisiones']
    for n,count in [('insercion_tuercas_zocalos',12),('insercion_tuercas_extremos',20),('retirada_tapas_y_rejilla',5),
                    ('inserciones_tuercas_servicios',19),('pasos_servicios_comprobados',9),('desmontaje_servicios',12)]:
        assert len(mech[n])==count and not any(i['colisiones'] for i in mech[n])
    assert mech['muestra_pie_mastil_verificada'] and mech['alojamientos_juntas_comprobados']==2
    assert view['piezas_y_herrajes']==dict(pieces=73,screws=126,nuts=126,frames=0)
    assert not view['errores_navegador'] and not view['solicitudes_red'] and 'services' in view['modos_comprobados']
    assert view['cambios_reales_webgl_cubierta_y_reserva'] and reports['paneles']['dimensiones_conformes_catalogo_glb']
    assert mech['retenedores_y_tapas_conectados_por_asientos'] and mech['tiras_led_retenidas_geometria_nominal']
    for key,count in [('inserciones_tuercas_retencion',13),('desmontaje_retencion',18)]:
        assert len(mech[key])==count and not any(i['colisiones'] for i in mech[key])
    assert len(mech['retencion_led_nominal'])==4 and len(mech['guias_partidas_comprobadas'])==5
    assert mech['muestras_retencion_verificadas']==2 and mech['piezas_fuente_identicas']==49
    assert view['sujeciones_interactivas_comprobadas'] and 'retention' in view['modos_comprobados']
    assembly={p['archivo'] for p in cat['piezas']}
    samples={cat[n]['archivo'] for n in ('cupon_fuera_del_montaje','muestra_zocalo_fuera_montaje','muestra_pie_mastil_fuera_montaje','muestra_anclaje_modulo_fuera_montaje','muestra_retenedor_led_fuera_montaje','muestra_guia_partida_fuera_montaje')}
    assert len(assembly)==73 and len(samples)==6
    assert {p.name for p in (OUT/'3d').glob('*.stl')}==assembly|samples
    for p in cat['piezas']:assert sha(OUT/'3d'/p['archivo'])==p['sha256']
    for key in ('cupon_fuera_del_montaje','muestra_zocalo_fuera_montaje','muestra_pie_mastil_fuera_montaje',
                'muestra_anclaje_modulo_fuera_montaje','muestra_retenedor_led_fuera_montaje','muestra_guia_partida_fuera_montaje'):
        assert sha(OUT/'3d'/cat[key]['archivo'])==cat[key]['sha256']
    sources=[ROOT/'outputs/c3-modulos-20261005']+[ROOT/'outputs'/f'c3-{n}-20261004' for n in ('servicios','extremos','minimal','montaje','compacta')]
    chain=cat
    for src in sources:
        assert sha(src/'catalogo.json')==chain['sha256_catalogo_fuente']
        chain=json.loads((src/'catalogo.json').read_text())
        for p in chain['piezas']:assert sha(src/'3d'/p['archivo'])==p['sha256']
        manifest=json.loads((src/'manifest.json').read_text());prefix=str(src.relative_to(ROOT))+'/'
        for entry in manifest['archivos']:
            if entry['ruta'].startswith(prefix):assert sha(ROOT/entry['ruta'])==entry['sha256']

    lines=['# C3-M7 · Piezas, fijaciones y retención','',
        '73 STL de montaje y seis cupones separados. Referencias de vidrio, herraje, LED, cable y tubo: no imprimir.','',
        '| Pieza | Cantidad | Envolvente mm | Grupo |','| --- | ---: | --- | --- |']
    for p in cat['piezas']:lines.append(f"| {p['archivo']} | {p['cantidad']} | {' × '.join(map(str,p['envolvente_impresion_mm']))} | {p['grupo']} |")
    lines+=['','## Herrajes nominales','',
        '126 tornillos y tuercas nuevos desde D1, cuatro arandelas y seis pares internos antiguos C2-M1. M7 añade ocho M3×6 para retenedores LED y cinco M3×12 para tapas de guía.','',
        '| Tornillo | Cantidad desde D1 |','| --- | ---: |']
    for n,count in C['montaje']['tornillos_nuevos'].items():lines.append(f'| {n} | {count} |')
    lines+=['','| ID | Función | Tornillo | Origen XYZ mm | Dirección |','| --- | --- | --- | --- | --- |']
    for f in cat['fijaciones']:lines.append(f"| {f['id']} | {f['grupo']} | M3×{f['longitud_mm']} {f['cabeza']} | {f['origen_mm']} | {f['direccion']} |")
    lines+=['','## Pasos locales','',
        '| ID | Tipo | Centro XY mm | Paso mm | Reserva mm | Z mm |','| --- | --- | --- | ---: | ---: | --- |']
    for p in cat['pasos_servicios']:lines.append(f"| {p['id']} | {p['tipo']} | {p['centro_xy_mm']} | {p['paso_mm']} | {p['reserva_mm']} | {p['z_mm']} |")
    lines+=['','Los nueve pasos no representan conexiones completas, conectores, aislamiento, pasamuros o alivio de tracción. Las tiras nominales tienen retenedor; emisores, altura, temperatura y cableado reales sin validar.','',
        'Paneles conservados: dos 349×120×3 mm y techo 349×231×3 mm. Corte, unión y juntas reales pendientes. M7 sustituye suelos, canales y guías, y añade retenedores/tapas; las bases y módulos M6 se conservan.']
    (OUT/'piezas-y-fijaciones.md').write_text('\n'.join(lines)+'\n')
    (OUT/'LEEME.md').write_text("""# GTWIND C3-M7 · Tiras y guías desmontables

5/10/2026. Exterior 400×240×210 mm, Huracán Performante 1:18, vidrio sin marcos.
Abrir `visor-vitrina.html`, vista «Tiras y guías». «Mostrar sujeciones» permite ver u ocultar retenedores y tapas; no simula una operación física.

73 STL de montaje en mm, seis muestras separadas y GLB en metros. Cuatro retenedores LED con dos tornillos cada uno y cinco tapas de guía con un tornillo y llave frontal. M7 añade ocho pares M3×6 y cinco M3×12. Total desde D1: 126 pares, cuatro arandelas y seis pares antiguos internos C2-M1.

Tira nominal 87,5×6×1,8 mm, abertura central 86,5×5,2, holgura superior 0,15. Retenedores cubren bordes; emisores/altura reales y temperatura sin validar. Canales mantienen Z máximo 95; receptores bajan a 87 y requieren los huecos del suelo M7. Preparar canal, tuercas, tira y retenedor en banco antes de montarlo sobre el suelo.

Guías partidas Ø4,3 para tubo nominal 4/2, holgura radial 0,15, sin compresión ni retención axial comprobada. Retirar guía del mástil para abrirla en banco: tornillo horizontal fuera y 10 mm hacia la cámara. Quitar tornillo de tapa; sube 15 mm con tubo nominal colocado. Con tapa retirada, tubo sale 10 mm hacia arriba. Desconectar sus enlaces reales, no modelados.

Conserva bases/módulos M6, puentes/servicios M5, extremos/juntas M4 y vidrio M3. 49 piezas M6 idénticas byte a byte. Caja/tapa siguen deslizando 15 mm antes de subir; depósito conserva su recorrido y fondo de contención sin taladros. Vaso real y transductor pendientes.

Comprobaciones digitales: STL recargados, choques, siete pasos de aire, 126 vástagos/asientos/accesos, 13 inserciones nuevas, cuatro tiras nominales contenidas, cinco guías partidas y 18 operaciones locales. Se conservan pruebas de cubierta/suelo/fusibles/extremos/servicios/módulos. Las cavidades de retención se particionan conservando volumen para comprobar barridos continuos.

Dos muestras nuevas recortadas de cuerpos reales: `cupon_retenedor_led.stl` y `cupon_guia_partida.stl`. Fuera del montaje; requieren ensayo en la impresora elegida junto con sus piezas complementarias.

Guía `docs/21-tiras-led-y-guias-desmontables-40cm.md`, fuentes editables e instrucciones CAD incluidas. Entradas M6/M5/M4/M3/M1/D1 conservadas. Reproducción: elimina salida M7 extraída y reconstruye catálogo, 79 STL y GLB con las entradas incluidas. Entorno CAD requerido, no incluido en el ZIP; algunos enlaces de contexto remiten a entregas independientes.

Pendientes: LED reales y temperatura, sujeción axial/alimentación completa de tubos, arnés, conectores/pasamuros, alivio de tracción, vaso/transductor, vidrio, juntas, impresión y rigidez. E6 sigue seco. Estudios aerodinámicos independientes. Sin fabricación liberada, compras, G-code ni ensayos físicos.
""")
    names=['README.md','cad/README.md','data/README.md',
        'docs/21-tiras-led-y-guias-desmontables-40cm.md','data/c3-modulos.json',
        'cad/generar_retencion_c3.py','cad/empaquetar_retencion_c3.py',
        'tests/retencion_c3_test.py','tests/retencion_c3_reproduccion_test.py',
        'docs/00-versiones-y-nomenclatura.md','docs/20-caja-y-deposito-vitrina-40cm.md',
        'data/c3-servicios.json','cad/generar_modulos_c3.py','cad/empaquetar_modulos_c3.py',
        'tests/modulos_c3_test.py','tests/modulos_c3_reproduccion_test.py',
        'docs/19-luces-boquillas-y-pasos-40cm.md','docs/18-extremos-y-juntas-vitrina-40cm.md',
        'docs/17-vitrina-sin-marcos-40cm.md','docs/15-montaje-vitrina-40cm.md','docs/14-vitrina-40cm.md',
        'data/c3-retencion.json','data/c3-extremos.json','data/c3-minimal.json','data/c3-montaje.json','data/c3-vitrina-compacta.json',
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
    archive=OUT/'estudio-retencion-c3-m7.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for p in files+[OUT/'manifest.json']:z.write(p,str(p.relative_to(ROOT)))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for entry in manifest['archivos']:assert hashlib.sha256(z.read(entry['ruta'])).hexdigest()==entry['sha256']
    report=dict(revision=C['revision'],zip_verificado=True,sha256_zip=sha(archive),archivos_con_hash=len(files),
        piezas_montaje=73,muestras_fuera_montaje=6,fijaciones_total_desde_D1=126,marcos_en_cristal=0,
        pasos_servicio=9,fuentes_M6_M5_M4_M3_M1_D1_conservadas=True,conexiones_completas_modeladas=False,
        fabricacion_liberada=False,ensayos_fisicos=0)
    (OUT/'verificacion-entrega.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__':main()
