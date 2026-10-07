"""Verified C3-M2 study package, with complete M1/D1 geometry inputs."""
import hashlib
import json
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parents[1]
C=json.loads((ROOT/'data/c3-superior.json').read_text());OUT=ROOT/C['salida']


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    cat=json.loads((OUT/'catalogo.json').read_text())
    reports={name:json.loads((OUT/f'verificacion-{name}.json').read_text()) for name in ('digital','montaje','visor','paneles')}
    assert all(r['revision']==C['revision'] for r in reports.values())
    geo,mech,viewer=reports['digital'],reports['montaje'],reports['visor']
    assert not any(geo[k] for k in ('colisiones_impresas','colisiones_componentes','colisiones_entre_referencias','pasos_aire_obstruidos'))
    assert mech['fijaciones']==70 and not mech['vastagos_obstruidos'] and not mech['accesos_obstruidos']
    assert mech['marcos_y_bridas_conectados_a_base_por_asientos'] and mech['retencion_laterales_y_techo_nominal']
    assert mech['insercion_tuercas_superiores']['recorridos_evaluados']==24
    assert not any(r['colisiones'] for r in mech['insercion_tuercas_superiores']['recorridos'])
    assert not any(mech[k]['colisiones'] for k in ('extraccion_suelo','extraccion_bandeja','extraccion_techo'))
    assert not any(r['colisiones'] for r in mech['extraccion_paneles_laterales'])
    assert len(mech['extraccion_marcos']['recorridos'])==6
    assert not any(r['colisiones'] for r in mech['extraccion_marcos']['recorridos'])
    assert not viewer['errores_navegador'] and viewer['piezas_y_herrajes']==dict(pieces=77,screws=70,nuts=70)
    assert reports['paneles']['dimensiones_conformes_catalogo_glb']
    assembly={p['archivo'] for p in cat['piezas']}
    coupons={cat['cupon_fuera_del_montaje']['archivo'],*[p['archivo'] for p in cat['cupones_superiores_fuera_del_montaje']]}
    assert {p.name for p in (OUT/'3d').glob('*.stl')}==assembly|coupons
    assert len(assembly)==77 and len(coupons)==5
    # Follow the hash-linked source chain and verify original GLB/STL inputs,
    # restricting historical manifests to their artifact folders (not shared
    # project docs which legitimately evolve in subsequent revisions).
    sources=[ROOT/C['montaje']['fuente_geometria'],ROOT/'outputs/c3-compacta-20261004']
    chain=cat
    for source in sources:
        assert sha(source/'catalogo.json')==chain['sha256_catalogo_fuente']
        chain=json.loads((source/'catalogo.json').read_text())
        for part in chain['piezas']:assert sha(source/'3d'/part['archivo'])==part['sha256']
        manifest=json.loads((source/'manifest.json').read_text())
        prefix=str(source.relative_to(ROOT))+'/'
        for item in manifest['archivos']:
            if item['ruta'].startswith(prefix):assert sha(ROOT/item['ruta'])==item['sha256'],item['ruta']

    lines=['# C3-M2 · Piezas y fijaciones','',
        '**77 piezas STL del montaje y cinco muestras separadas. Estudio digital.**','',
        '| Pieza | Cantidad | Envolvente mm | Grupo |','| --- | ---: | --- | --- |']
    for p in cat['piezas']:
        lines.append(f"| {p['archivo']} | {p['cantidad']} | {' × '.join(str(v) for v in p['envolvente_impresion_mm'])} | {p['grupo']} |")
    lines+=['','## Herrajes nominales','',
        '24 M3×12/tuercas añadidos en M2; 70 pares nuevos desde D1. Se mantienen además seis pares internos C2-M1. No imprimir herrajes.','',
        '| ID | Uso | Tornillo | Cabeza | Origen XYZ mm | Dirección |','| --- | --- | --- | --- | --- | --- |']
    for f in cat['fijaciones']:
        lines.append(f"| {f['id']} | {f['grupo']} | M3×{f['longitud_mm']} | {f['cabeza']} | {f['origen_mm']} | {f['direccion']} |")
    lines+=['','## Muestras fuera del montaje','',
        'Cupón general: AF 5,7/5,9/6,1 y boca 6,3/6,5/6,7. Dos parejas adicionales: suelo/pie y carril/brida. Posiciones de origen en el catálogo; no sumarlas a las 77 piezas.','']
    for p in cat['cupones_superiores_fuera_del_montaje']:
        lines.append(f"- {p['archivo']}: muestra de {p['fuente']}, {' × '.join(str(v) for v in p['envolvente_mm'])} mm.")
    (OUT/'piezas-y-fijaciones.md').write_text('\n'.join(lines)+'\n')
    (OUT/'LEEME.md').write_text('''# GTWIND C3-M2 · Marcos y techo de la vitrina de 40 cm

4/10/2026. Exterior 400 × 240 × 210 mm; coche a escala 1:18.
Abrir `visor-vitrina.html`; la vista «Marcos y techo» muestra los nuevos pies y bridas.

77 STL del montaje (mm), cupón general y cuatro muestras de interfaz separadas; GLB ensamblado en metros.
24 fijaciones adicionales: doce pies de marcos y doce tornillos en ocho bridas de techo. Total nuevo desde D1: 70 tornillos/tuercas y cuatro arandelas. Se conservan seis pares internos antiguos.

Paneles de 3 mm: dos laterales de 349 × 110,5 mm; techo 349 × 230 mm. Techo Z=203–206 y bridas hasta Z=210. Los laterales anteriores de 112,5 mm son incompatibles. Usar marcos, suelo y cortes M2 juntos.
DXF en mm, SVG legible y JSON de cortes nominales. Material, protección del canto, juntas y compensación de corte pendientes.

Comprobado en digital: sólidos y choques; 70 vástagos/asientos/accesos; 24 entradas de tuerca; retirada continua de techo 75 mm, laterales 130 mm, marcos 120 mm, suelo 60 mm y bandeja/fusibles 75 mm, en los estados de desmontaje indicados.
Las luces/coche/apoyos se retiran antes de levantar marcos. Tubos y cables deben desconectarse antes del mantenimiento; no participan en los barridos.
Muestras inferiores de tuerca: labios de 0,5 mm (suelo) y 0,4 mm (carril); impresión/resistencia pendientes, no valida transporte.

Guía completa: `docs/16-marcos-techo-vitrina-40cm.md` desde la raíz del paquete. Fuentes editables, entradas geométricas M1/D1 y verificaciones incluidas. Reproducir según `cad/README.md` con el entorno CAD y Playwright/Chrome existentes.
Este paquete se centra en el incremento mecánico; algunos enlaces de contexto apuntan a otras entregas del proyecto.

Estado: estudio digital. Extremos, rejilla, luces, boquillas, caja seca, depósito, juntas y arnés siguen pendientes. No hay rigidez, estanqueidad ni flujo real validados, ni laminado/G-code. E6 sigue seco y sin cambios. Fabricación completa no liberada.
''')
    extra_names=['README.md','cad/README.md','data/README.md',
        'docs/16-marcos-techo-vitrina-40cm.md','docs/15-montaje-vitrina-40cm.md','docs/14-vitrina-40cm.md',
        'data/c3-superior.json','data/c3-montaje.json','data/c3-vitrina-compacta.json',
        'cad/generar_superior_c3.py','cad/generar_montaje_c3.py','cad/planos_paneles_c3.py',
        'cad/renderizar_vitrina.py','cad/empaquetar_superior_c3.py','cad/visor_vitrina.html','cad/requirements.txt',
        'tests/compacta_test.py','tests/montaje_c3_test.py','tests/superior_c3_test.py','tests/superior_c3_visor_test.cjs']
    exclude={'manifest.json','verificacion-entrega.json'}
    files={ROOT/p for p in extra_names}
    for folder in [OUT,*sources]:
        files.update(p for p in folder.rglob('*') if p.is_file() and p.suffix!='.zip'
            and not (folder==OUT and p.name in exclude))
    files=sorted(files)
    manifest=dict(revision=C['revision'],estado='Estudio digital, fabricación no liberada',
        archivos=[dict(ruta=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=sha(p)) for p in files])
    (OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    archive=OUT/'estudio-montaje-c3-m2.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for p in files+[OUT/'manifest.json']:z.write(p,str(p.relative_to(ROOT)))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for item in manifest['archivos']:assert hashlib.sha256(z.read(item['ruta'])).hexdigest()==item['sha256']
    result=dict(revision=C['revision'],zip_verificado=True,sha256_zip=sha(archive),
        archivos_con_hash=len(files),piezas_montaje=77,muestras_fuera_montaje=5,
        fijaciones_total_desde_D1=70,fijaciones_adicionales_M2=24,
        fuentes_M1_y_D1_verificadas_e_incluidas=True,fabricacion_liberada=False,ensayos_fisicos=0)
    (OUT/'verificacion-entrega.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':main()
