"""Verified M8 package including local combs, prior geometry and service records."""
import hashlib
import json
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parents[1]
C=json.loads((ROOT/'data/c3-organizacion.json').read_text());OUT=ROOT/C['salida']


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    cat=json.loads((OUT/'catalogo.json').read_text())
    reports={n:json.loads((OUT/f'verificacion-{n}.json').read_text()) for n in ('digital','montaje','visor','paneles')}
    assert all(r['revision']==C['revision'] for r in reports.values())
    geo,mech,view=reports['digital'],reports['montaje'],reports['visor']
    assert not any(geo[n] for n in ('colisiones_impresas','colisiones_componentes','colisiones_entre_referencias','pasos_aire_obstruidos'))
    assert mech['fijaciones']==138 and not mech['vastagos_obstruidos'] and not mech['accesos_obstruidos']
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
    assert view['piezas_y_herrajes']==dict(pieces=79,screws=138,nuts=138,frames=0)
    assert not view['errores_navegador'] and not view['solicitudes_red'] and 'services' in view['modos_comprobados']
    assert view['cambios_reales_webgl_cubierta_y_reserva'] and reports['paneles']['dimensiones_conformes_catalogo_glb']
    assert mech['retenedores_y_tapas_conectados_por_asientos'] and mech['tiras_led_retenidas_geometria_nominal']
    for key,count in [('inserciones_tuercas_retencion',13),('desmontaje_retencion',18)]:
        assert len(mech[key])==count and not any(i['colisiones'] for i in mech[key])
    assert len(mech['retencion_led_nominal'])==4 and len(mech['guias_partidas_comprobadas'])==5
    assert mech['muestras_retencion_verificadas']==2 and mech['piezas_fuente_identicas']==66
    assert view['sujeciones_interactivas_comprobadas'] and 'retention' in view['modos_comprobados']
    for key,count in [('inserciones_tuercas_organizacion',12),('galgas_peines',13),
                      ('desmontaje_peines',3),('apertura_peines',3),('retirada_reservas_peines',13)]:
        assert len(mech[key])==count and not any(i['colisiones'] for i in mech[key])
    assert mech['muestra_peine_verificada'] and mech['peines_conectados_por_asientos']
    assert view['peines_interactivos_comprobados'] and view['plano_organizacion_comprobado']
    assert 'organisation' in view['modos_comprobados'] and len(view['modos_comprobados'])==8
    assembly={p['archivo'] for p in cat['piezas']}
    samples={cat[n]['archivo'] for n in ('cupon_fuera_del_montaje','muestra_zocalo_fuera_montaje','muestra_pie_mastil_fuera_montaje','muestra_anclaje_modulo_fuera_montaje','muestra_retenedor_led_fuera_montaje','muestra_guia_partida_fuera_montaje','muestra_peine_fuera_montaje')}
    assert len(assembly)==79 and len(samples)==7
    assert {p.name for p in (OUT/'3d').glob('*.stl')}==assembly|samples
    for p in cat['piezas']:assert sha(OUT/'3d'/p['archivo'])==p['sha256']
    for key in ('cupon_fuera_del_montaje','muestra_zocalo_fuera_montaje','muestra_pie_mastil_fuera_montaje',
                'muestra_anclaje_modulo_fuera_montaje','muestra_retenedor_led_fuera_montaje','muestra_guia_partida_fuera_montaje','muestra_peine_fuera_montaje'):
        assert sha(OUT/'3d'/cat[key]['archivo'])==cat[key]['sha256']
    sources=[ROOT/'outputs/c3-retencion-20261005',ROOT/'outputs/c3-modulos-20261005']+[ROOT/'outputs'/f'c3-{n}-20261004' for n in ('servicios','extremos','minimal','montaje','compacta')]
    chain=cat
    for src in sources:
        assert sha(src/'catalogo.json')==chain['sha256_catalogo_fuente']
        chain=json.loads((src/'catalogo.json').read_text())
        for p in chain['piezas']:assert sha(src/'3d'/p['archivo'])==p['sha256']
        manifest=json.loads((src/'manifest.json').read_text());prefix=str(src.relative_to(ROOT))+'/'
        for entry in manifest['archivos']:
            if entry['ruta'].startswith(prefix):assert sha(ROOT/entry['ruta'])==entry['sha256']

    lines=['# C3-M8 · Piezas, fijaciones y organización','',
        '79 STL de montaje y siete muestras separadas. Referencias de vidrio, herraje, componentes, cable y tubo: no imprimir.','',
        '| Pieza | Cantidad | Envolvente mm | Grupo |','| --- | ---: | --- | --- |']
    for p in cat['piezas']:lines.append(f"| {p['archivo']} | {p['cantidad']} | {' × '.join(map(str,p['envolvente_impresion_mm']))} | {p['grupo']} |")
    lines+=['','## Herrajes nominales','',
        '138 tornillos y tuercas nuevos desde D1, cuatro arandelas y seis pares internos antiguos C2-M1. M8 añade cuatro M3×16 y dos M3×25 para anclajes, y seis M3×10 para tapas de peines.','',
        '| Tornillo | Cantidad desde D1 |','| --- | ---: |']
    for n,count in C['montaje']['tornillos_nuevos'].items():lines.append(f'| {n} | {count} |')
    lines+=['','| ID | Función | Tornillo | Origen XYZ mm | Dirección |','| --- | --- | --- | --- | --- |']
    for f in cat['fijaciones']:lines.append(f"| {f['id']} | {f['grupo']} | M3×{f['longitud_mm']} {f['cabeza']} | {f['origen_mm']} | {f['direccion']} |")
    lines+=['','## Reservas en los peines','',
        '| ID | Peine | Centro XYZ mm | Eje | Paso / reserva mm |','| --- | --- | --- | --- | --- |']
    for comb in cat['peines_organizacion']:
        for r in comb['referencias']:lines.append(f"| {r['id']} | {comb['id']} | {r['centro_mm']} | {r['eje']} | {comb['diametro_paso_mm']} / {r['diametro_nominal_mm']} |")
    lines+=['','Identificadores locales, sin asignar funciones ni conexiones. Los peines ordenan reservas con holgura radial nominal 0,3 mm; retención axial y alivio de tracción sin validar.','',
        'Nueve pasos del suelo, cuatro retenedores LED y cinco guías partidas M7 conservados. Vidrio: dos 349×120×3 mm y techo 349×231×3 mm; unión y cortes reales pendientes.','',
        'Para abrir tapas, retirar primero el suelo completo a banco y separar el peine del suelo. Retirar mástil central para acceder al anclaje del peine de tubos. Cargar tuercas de apoyos del vidrio antes de instalar peines.']
    (OUT/'piezas-y-fijaciones.md').write_text('\n'.join(lines)+'\n')
    (OUT/'LEEME.md').write_text('''# GTWIND C3-M8 · Organización interior

5/10/2026. Exterior 400×240×210 mm, Huracán Performante 1:18, vidrio sin marcos.
Abrir `visor-vitrina.html`, vista «Cables y tubos». «Mostrar tapas de peines» revela alojamientos; no simula mantenimiento físico. `organizacion-interior.svg` identifica las reservas y los pasos del suelo.

79 STL de montaje en mm, siete muestras separadas y GLB en metros. Tres peines partidos con tapa: dos para cuatro mazos locales cada uno y uno para cinco tubos. Paso Ø3 para reserva de mazo Ø2,4; paso Ø4,6 para tubo 4/2. Holgura radial nominal 0,3 mm; sin compresión ni retención axial validada. Los segmentos sólo ocupan el peine; no son recorridos completos, no asignan circuitos/destinos ni validan radios de curva, conectores o aislamiento.

M8 añade cuatro pares M3×16 y dos M3×25 para anclajes al suelo/puente, y seis M3×10 para tapas. Total desde D1: 138 pares, cuatro arandelas y seis pares internos antiguos C2-M1 contados aparte. 66 piezas M7 idénticas byte a byte; seis suelos y un puente central reciben nuevos taladros. Fondo de goteo, módulos, luces y guías M7 conservados.

Cargar primero las tuercas de los apoyos ocultos del vidrio antes de montar peines. Preparar cada peine suelto en banco y cargar sus cuatro tuercas con tapa y reservas fuera. Cerrar tapa con dos M3×10. Sujetar cada peine al suelo con sus dos tornillos de anclaje. Retirar antes el mástil central y sus tubos para acceder al anclaje del peine de tubos, bajo su pie.

Mantenimiento: desconectar todos los enlaces reales y retirar el suelo completo a banco según las guías previas. Quitar dos tornillos de anclaje y separar el peine 20 mm hacia abajo. Sólo entonces quitar dos tornillos de tapa y elevarla 15 mm, con reservas nominales colocadas. Las reservas salen 10 mm arriba con tapa fuera y enlaces desconectados. No se declara este recorrido con la caja/depósito debajo, ni acceso a tapas con el peine bajo el suelo instalado.

Conserva retención M7, módulos M6, servicios M5, extremos/juntas M4 y vidrio M3. Caja y tapa siguen deslizando 15 mm antes de subir; vaso real/transductor pendientes. Tira 87,5×6×1,8, abertura 86,5×5,2, holgura superior 0,15; emisores/temperatura reales sin validar. Guías Ø4,3 para tubo 4/2, sin retención axial comprobada.

Comprobaciones digitales: STL recargados, choques, siete ventanas de aire, 138 vástagos/asientos/accesos, 12 inserciones de tuerca nuevas, 13 galgas de paso y 19 operaciones de peines. Barridos de tapas particionados conservando volumen. Pruebas anteriores de cubierta/suelo/fusibles/extremos/servicios/módulos/retención conservadas. Visor: ocho modos, controles WebGL y anchos de 390/768/1360, sin solicitudes de red.

Muestra nueva `cupon_peine_tubos.stl`: cuerpo real completo, fuera del montaje, sin ensayo físico. Requiere tapa/herrajes complementarios para probar el ajuste cerrado. Guía `docs/22-organizacion-interior-vitrina-40cm.md`, fuentes editables y entradas M7/M6/M5/M4/M3/M1/D1 incluidas. Reproducción: elimina salida M8 extraída y regenera catálogo, 86 STL y GLB; entorno CAD compatible requerido, no incluido. Algunos enlaces de contexto remiten a entregas independientes.

Pendientes: arnés y tubos completos, conexiones, curvaturas, conectores/pasamuros, aislamiento, alivio de tracción, retención axial, vaso/transductor, LED reales/temperatura, vidrio, juntas, impresión y rigidez. E6 sigue seco; aerodinámica independiente. Sin fabricación liberada, compras, G-code ni ensayos físicos.
''')
    names=['docs/22-organizacion-interior-vitrina-40cm.md','data/c3-organizacion.json',
        'cad/generar_organizacion_c3.py','cad/planos_organizacion_c3.py','cad/empaquetar_organizacion_c3.py',
        'tests/organizacion_c3_test.py','tests/organizacion_c3_reproduccion_test.py','README.md','cad/README.md','data/README.md',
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
    archive=OUT/'estudio-organizacion-c3-m8.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for p in files+[OUT/'manifest.json']:z.write(p,str(p.relative_to(ROOT)))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for entry in manifest['archivos']:assert hashlib.sha256(z.read(entry['ruta'])).hexdigest()==entry['sha256']
    report=dict(revision=C['revision'],zip_verificado=True,sha256_zip=sha(archive),archivos_con_hash=len(files),
        piezas_montaje=79,muestras_fuera_montaje=7,fijaciones_total_desde_D1=138,marcos_en_cristal=0,
        pasos_servicio=9,peines=3,reservas_locales=13,fuentes_M7_M6_M5_M4_M3_M1_D1_conservadas=True,conexiones_completas_modeladas=False,
        fabricacion_liberada=False,ensayos_fisicos=0)
    (OUT/'verificacion-entrega.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__':main()
