"""Verified M6 package including source geometry and lower module records."""
import hashlib
import json
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parents[1]
C=json.loads((ROOT/'data/c3-modulos.json').read_text());OUT=ROOT/C['salida']


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    cat=json.loads((OUT/'catalogo.json').read_text())
    reports={n:json.loads((OUT/f'verificacion-{n}.json').read_text()) for n in ('digital','montaje','visor','paneles')}
    assert all(r['revision']==C['revision'] for r in reports.values())
    geo,mech,view=reports['digital'],reports['montaje'],reports['visor']
    assert not any(geo[n] for n in ('colisiones_impresas','colisiones_componentes','colisiones_entre_referencias','pasos_aire_obstruidos'))
    assert mech['fijaciones']==113 and not mech['vastagos_obstruidos'] and not mech['accesos_obstruidos']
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
    assert view['piezas_y_herrajes']==dict(pieces=64,screws=113,nuts=113,frames=0)
    assert not view['errores_navegador'] and not view['solicitudes_red'] and 'services' in view['modos_comprobados']
    assert view['cambios_reales_webgl_cubierta_y_reserva'] and reports['paneles']['dimensiones_conformes_catalogo_glb']
    assembly={p['archivo'] for p in cat['piezas']}
    samples={cat[n]['archivo'] for n in ('cupon_fuera_del_montaje','muestra_zocalo_fuera_montaje','muestra_pie_mastil_fuera_montaje','muestra_anclaje_modulo_fuera_montaje')}
    assert len(assembly)==64 and len(samples)==4
    assert {p.name for p in (OUT/'3d').glob('*.stl')}==assembly|samples
    for p in cat['piezas']:assert sha(OUT/'3d'/p['archivo'])==p['sha256']
    sources=[ROOT/'outputs'/f'c3-{n}-20261004' for n in ('servicios','extremos','minimal','montaje','compacta')]
    chain=cat
    for src in sources:
        assert sha(src/'catalogo.json')==chain['sha256_catalogo_fuente']
        chain=json.loads((src/'catalogo.json').read_text())
        for p in chain['piezas']:assert sha(src/'3d'/p['archivo'])==p['sha256']
        manifest=json.loads((src/'manifest.json').read_text());prefix=str(src.relative_to(ROOT))+'/'
        for entry in manifest['archivos']:
            if entry['ruta'].startswith(prefix):assert sha(ROOT/entry['ruta'])==entry['sha256']

    lines=['# C3-M6 · Piezas, fijaciones y módulos','',
        '64 STL de montaje y cuatro cupones separados. Referencias de vidrio, herraje, LED, cable y tubo: no imprimir.','',
        '| Pieza | Cantidad | Envolvente mm | Grupo |','| --- | ---: | --- | --- |']
    for p in cat['piezas']:lines.append(f"| {p['archivo']} | {p['cantidad']} | {' × '.join(map(str,p['envolvente_impresion_mm']))} | {p['grupo']} |")
    lines+=['','## Herrajes nominales','',
        '113 tornillos y tuercas nuevos desde D1, cuatro arandelas y seis pares internos antiguos C2-M1. M6 añade doce M3×12 para anclajes de caja/depósito y tapa electrónica, y cuatro M3×16 para la campana.','',
        '| Tornillo | Cantidad desde D1 |','| --- | ---: |']
    for n,count in C['montaje']['tornillos_nuevos'].items():lines.append(f'| {n} | {count} |')
    lines+=['','| ID | Función | Tornillo | Origen XYZ mm | Dirección |','| --- | --- | --- | --- | --- |']
    for f in cat['fijaciones']:lines.append(f"| {f['id']} | {f['grupo']} | M3×{f['longitud_mm']} {f['cabeza']} | {f['origen_mm']} | {f['direccion']} |")
    lines+=['','## Pasos locales','',
        '| ID | Tipo | Centro XY mm | Paso mm | Reserva mm | Z mm |','| --- | --- | --- | ---: | ---: | --- |']
    for p in cat['pasos_servicios']:lines.append(f"| {p['id']} | {p['tipo']} | {p['centro_xy_mm']} | {p['paso_mm']} | {p['reserva_mm']} | {p['z_mm']} |")
    lines+=['','Los nueve pasos no representan conexiones completas, conectores, aislamiento, pasamuros o alivio de tracción. Las tiras LED aún requieren fijación propia.','',
        'Paneles conservados: dos 349×120×3 mm y techo 349×231×3 mm. Corte, unión y juntas reales pendientes. M6 sustituye bases y módulos inferiores; suelo, puentes y servicios M5 se conservan.']
    (OUT/'piezas-y-fijaciones.md').write_text('\n'.join(lines)+'\n')
    (OUT/'LEEME.md').write_text("""# GTWIND C3-M6 · Caja y depósito desmontables

5/10/2026. Exterior 400×240×210 mm; Huracán Performante 1:18; vidrio sin marcos.
Abrir `visor-vitrina.html`. La vista «Caja y depósito» muestra base transparente y módulos inferiores; «Mostrar tapas interiores» permite inspeccionarlos.

64 STL de montaje en mm, cuatro muestras separadas y GLB en metros. Cada módulo se fija a la base con cuatro tornillos; cada tapa lleva cuatro. M6 añade doce pares M3×12 y cuatro M3×16. Total desde D1: 113 pares y cuatro arandelas, más seis pares antiguos internos C2-M1.

Bandeja y cuna unidas con fondo de contención sin nuevos taladros. Depósito desplazado 14 mm hacia el centro para librar apoyos existentes. Vaso nominal Ø50×70, holgura radial 2 mm y superior 3 mm; vaso real, pico, borde, transductor y apoyos blandos pendientes. No equivale a un encaje comprobado del vaso comercial ni prueba impermeabilidad.

Retirar suelo completo y desconectar conexiones antes de abrir módulos. Caja y tapa requieren deslizar 15 mm hacia el depósito antes de elevar: caja 75 mm y tapa 20 mm. Campana sube 20 mm, conjunto húmedo 120 mm. Las cabezas de anclaje están bajo la base. Tuercas cargadas antes de montar los módulos. Ver la guía para preparación y secuencia.

Conserva suelo/servicios M5, extremos/juntas M4 y vidrio M3. Paneles: dos 349×120×3 y techo 349×231×3 mm; corte/unión/juntas pendientes. Cubierta apoyada por peso, sin cierre positivo. Pasos locales de cable/tubo conservados; arnés, tubos completos, fijación de tiras LED, pasamuros y alivio de tracción sin cerrar.

Comprobaciones digitales: sólidos recargados, choques, siete pasos de aire, 113 vástagos/asientos/accesos, 16 inserciones nuevas y cuatro operaciones de módulos, además de cubierta/suelo/fusibles/extremos/servicios. Cupón `cupon_anclaje_modulo.stl` recortado del anclaje real, fuera del montaje. Las cuatro muestras requieren ensayos en la impresora elegida.

Guía `docs/20-caja-y-deposito-vitrina-40cm.md`, fuentes e instrucciones de regeneración incluidas. Entradas M5/M4/M3/M1/D1 conservadas. El ensayo de reproducción elimina la salida M6 extraída antes de reconstruir; compara catálogo, 68 STL y GLB. Entorno CAD requerido, no incluido en el ZIP. Algunos enlaces de antecedentes apuntan a entregas independientes.

Sin fabricación liberada, compras, G-code ni ensayos físicos. E6 seco conservado. Los estudios de aerodinámica son independientes y no validan el flujo instalado de esta geometría.
""")
    names=['README.md','cad/README.md','data/README.md',
        'docs/00-versiones-y-nomenclatura.md','docs/20-caja-y-deposito-vitrina-40cm.md',
        'data/c3-servicios.json','cad/generar_modulos_c3.py','cad/empaquetar_modulos_c3.py',
        'tests/modulos_c3_test.py','tests/modulos_c3_reproduccion_test.py',
        'docs/19-luces-boquillas-y-pasos-40cm.md','docs/18-extremos-y-juntas-vitrina-40cm.md',
        'docs/17-vitrina-sin-marcos-40cm.md','docs/15-montaje-vitrina-40cm.md','docs/14-vitrina-40cm.md',
        'data/c3-modulos.json','data/c3-extremos.json','data/c3-minimal.json','data/c3-montaje.json','data/c3-vitrina-compacta.json',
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
    archive=OUT/'estudio-modulos-c3-m6.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for p in files+[OUT/'manifest.json']:z.write(p,str(p.relative_to(ROOT)))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for entry in manifest['archivos']:assert hashlib.sha256(z.read(entry['ruta'])).hexdigest()==entry['sha256']
    report=dict(revision=C['revision'],zip_verificado=True,sha256_zip=sha(archive),archivos_con_hash=len(files),
        piezas_montaje=64,muestras_fuera_montaje=4,fijaciones_total_desde_D1=113,marcos_en_cristal=0,
        pasos_servicio=9,fuentes_M5_M4_M3_M1_D1_conservadas=True,conexiones_completas_modeladas=False,
        fabricacion_liberada=False,ensayos_fisicos=0)
    (OUT/'verificacion-entrega.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__':main()
