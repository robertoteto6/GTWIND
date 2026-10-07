"""Nominal C3 panel outlines, readable catalogue, comparison and study ZIP.

Requires generated geometry and acceptance reports. Never releases fabrication.
"""
import hashlib
import json
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parents[1]
C=json.loads((ROOT/'data/c3-vitrina-compacta.json').read_text())
OUT=ROOT/C['salida']
CAT=json.loads((OUT/'catalogo.json').read_text())


def panel(name,width,height,quantity):
    # Lightweight 2D R12 closed polyline in nominal mm (explicit in LEEME).
    lines=['0','SECTION','2','ENTITIES','0','POLYLINE','8','PANEL','66','1','70','1']
    for x,y in [(0,0),(width,0),(width,height),(0,height)]:
        lines+=['0','VERTEX','8','PANEL','10',str(x),'20',str(y),'30','0']
    lines+=['0','SEQEND','0','ENDSEC','0','EOF']
    (OUT/'planos'/f'{name}.dxf').write_text('\n'.join(lines)+'\n')
    svg=f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="480" viewBox="0 0 900 480">
<rect width="900" height="480" fill="#f2f4f7"/><g font-family="Arial,sans-serif" fill="#243447">
<text x="45" y="45" font-size="27">GTWIND C3-D1 · {name}</text>
<text x="45" y="85" font-size="20">{quantity} unidades · {width} × {height} × 3 mm · dimensiones nominales</text>
<rect x="140" y="150" width="620" height="{min(230,620*height/width)}" fill="#dae8ee" stroke="#467286" stroke-width="2"/>
<text x="430" y="138" font-size="20" text-anchor="middle">{width} mm</text>
<text x="45" y="430" font-size="18">Contorno DXF en mm. No usar este SVG como plantilla a escala.</text>
<text x="45" y="458" font-size="18">Tolerancia, junta y retención pendientes; no ordenar corte sin revisión.</text></g></svg>'''
    (OUT/'planos'/f'{name}-cotas.svg').write_text(svg)


def diagram():
    # Same-scale profiles; all sizes are taken from the master configuration.
    old=C['compactacion']['anterior_exterior_mm']
    l,w,h=C['exterior_mm'];cl,cw,ch=C['camara_nominal_mm']
    ox,oy,oz=C['origen_camara_mm'];rx,ry,rz=C['origen_envolvente_coche_mm']
    rl,rw,rh=C['envolvente_coche_reservada_mm']
    s=1.2;cy=440;newx=75;oldx=650
    to_y=lambda z:cy-z*s
    bits=['<svg xmlns="http://www.w3.org/2000/svg" width="1520" height="920" viewBox="0 0 1520 920">',
      '<defs><marker id="arrow" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0 0L7 3.5L0 7" fill="#218c91"/></marker></defs>',
      '<rect width="1520" height="920" fill="#f2f4f7"/><g font-family="Arial,sans-serif" fill="#243447">',
      '<text x="60" y="54" font-size="30" font-weight="bold">GTWIND · Rediseño compacto C3-D1</text>',
      '<text x="60" y="92" font-size="20">400 × 240 × 210 mm · coche 1:18 y reserva sin reducir</text>',
      f'<rect x="{oldx}" y="{to_y(old[2])}" width="{old[0]*s}" height="{old[2]*s}" fill="#e2e6eb" stroke="#9aa8b5" stroke-width="2"/>',
      f'<text x="{oldx}" y="{to_y(old[2])-18}" font-size="22">C2 anterior · 660 × 432 × 260 mm</text>',
      f'<rect x="{newx}" y="{to_y(h)}" width="{l*s}" height="{h*s}" fill="#e0edf0" stroke="#425769" stroke-width="2"/>',
      f'<rect x="{newx}" y="{to_y(90)}" width="{l*s}" height="{90*s}" fill="#323945"/>',
      f'<rect x="{newx+rx*s}" y="{to_y(rz+rh)}" width="{rl*s}" height="{rh*s}" fill="#e7c080" fill-opacity=".45" stroke="#a77831" stroke-dasharray="5 4"/>',
      f'<rect x="{newx}" y="{to_y(200)}" width="{25*s}" height="{110*s}" fill="#7db9bc"/>',
      f'<rect x="{newx+375*s}" y="{to_y(200)}" width="{25*s}" height="{110*s}" fill="#7db9bc"/>',
      f'<rect x="{newx+260*s}" y="{to_y(55)}" width="{120*s}" height="{25*s}" fill="#6d9ca8"/>',
      f'<text x="{newx}" y="{to_y(h)-18}" font-size="22" font-weight="bold">C3 · largo 400 mm</text>',
      f'<text x="{newx}" y="470" font-size="18">Base 90 mm · cámara 110 mm · techo/marco 10 mm</text>',
      f'<text x="{oldx}" y="470" font-size="18">Perfiles a la misma escala · ancho C3: 240 mm</text>',
      f'<path d="M{newx-25} {to_y(48)}H{newx+12*s}V{to_y(150)}H{newx+385*s}V{to_y(75)}H{newx+320*s}V{to_y(18)}H{newx+420*s}" fill="none" stroke="#218c91" stroke-width="5" marker-end="url(#arrow)"/>',
      '<text x="60" y="520" font-size="20">Flecha: recorrido funcional propuesto, no trayectoria calculada del humo.</text>',
      '<text x="60" y="568" font-size="24" font-weight="bold">Distribución de la base · planta</text>']
    bx,by,bs=75,602,1
    bits.append(f'<rect x="{bx}" y="{by}" width="{l*bs}" height="{w*bs}" fill="#e2e6eb" stroke="#425769" stroke-width="2"/>')
    for x,y,a,b,color,label in [(118,3.2,113,122,'#c5c4da','Caja M1'),(30,147,80,80,'#b5d5e3','Depósito'),(257,57,126,126,'#9ecacd','Fan 120')]:
        bits.append(f'<rect x="{bx+x*bs}" y="{by+y*bs}" width="{a*bs}" height="{b*bs}" fill="{color}" stroke="#627488"/><text x="{bx+(x+a/2)*bs}" y="{by+(y+b/2)*bs}" text-anchor="middle" font-size="15">{label}</text>')
    for row,text in enumerate(['Largo −39,4 % · ancho −44,4 % · alto −19,2 %','Superficie ocupada −66,3 % · envolvente exterior −72,8 %','Reserva del coche: 280 × 145 × 90 mm','Márgenes: 30 delante / 40 detrás / 31,5 a cada lado / 16 encima','Sin choques en el montaje digital comprobado.','Fijaciones, arnés, flujo y medidas reales pendientes.']):
        bits.append(f'<text x="560" y="{626+row*41}" font-size="20">{text}</text>')
    bits.append('<text x="60" y="892" font-size="18">Anteproyecto C3-D1 · 4/10/2026 · STL de estudio; no liberado para fabricación.</text></g></svg>')
    (OUT/'comparacion-recorrido.svg').write_text(''.join(bits))


def main():
    verification=json.loads((OUT/'verificacion-digital.json').read_text())
    browser=json.loads((OUT/'verificacion-visor.json').read_text())
    assert not any(verification[k] for k in ['colisiones_impresas','colisiones_componentes','colisiones_entre_referencias','pasos_aire_obstruidos'])
    assert browser['escenarios_paridad_python']==27 and browser['preajustes_paridad_python']==7
    (OUT/'planos').mkdir(exist_ok=True)
    panel('panel-lateral',*C['paneles_transparentes']['laterales_mm'],2)
    panel('panel-techo',*C['paneles_transparentes']['techo_mm'],1)
    diagram()
    lines=['# C3-D1 · Catálogo de estudio','',
       '**59 STL de estudio. Fijaciones globales y juntas pendientes; no kit liberado para fabricar.**','',
       'STL en mm, sin escala de reducción. GLB ensamblado en metros. No hay laminado ni G-code.','',
       '| Pieza | Cantidad | Envolvente STL (mm) | Grupo |','| --- | ---: | --- | --- |']
    for p in CAT['piezas']:
        lines.append(f"| {p['archivo']} | {p['cantidad']} | {' × '.join(str(v) for v in p['envolvente_impresion_mm'])} | {p['grupo']} |")
    (OUT/'piezas-estudio.md').write_text('\n'.join(lines)+'\n')
    (OUT/'LEEME.md').write_text('''# GTWIND C3-D1 · Vitrina de 40 cm

4 de octubre de 2026. Exterior **400 × 240 × 210 mm**, largo × ancho × alto.
Cámara 350 × 208 × 110 mm; reserva 280 × 145 × 90 mm, coche 1:18.

Abrir `visor-vitrina.html` para girar el montaje; `aerodinamica/calculador-aerodinamica.html` explora las nuevas condiciones.
59 STL de estudio en mm y montaje GLB en metros; los paneles/comerciales/bloque ámbar no se imprimen.
DXF: contornos nominales en mm, dos laterales 349×112,5×3 y techo 349×230×3. Faltan tolerancias/juntas antes de ordenar corte.
Configuración, generador y documentación editables se incluyen en el ZIP con rutas de proyecto.
El generador requiere las fuentes M1 históricas, incluidas bajo `outputs/c2-sujeciones-20261004` en el ZIP.
La geometría se comprueba sin choques y siete pasos sondeados quedan libres. Se excluyen seis parejas de rosca intencionadas.
El visor se comprueba en tres anchuras y el calculador coincide con Python en 34 condiciones.

**Anteproyecto; no kit listo para fabricar.** Faltan uniones entre módulos, fijaciones del suelo/marcos/ductos, juntas, arnés nuevo y comprobación de mantenimiento.
No hay CFD ni pruebas físicas; no se valida la uniformidad del aire, efecto del trazador, ruido ni condensación.
La caja M1 se traslada 87 mm sin escalar; los recorridos eléctricos C2 no se transfieren. E6 sigue seco.
Los registros de ensayos previos se conservan; el registro C3 está separado y permanece pendiente.
''')
    extras=[ROOT/'README.md',ROOT/'docs/14-vitrina-40cm.md',ROOT/'data/c3-vitrina-compacta.json',
      ROOT/'data/aerodinamica-c3.json',ROOT/'data/c2-sujeciones.json',ROOT/'cad/generar_compacta.py',
      ROOT/'cad/renderizar_vitrina.py',ROOT/'cad/empaquetar_compacta.py',ROOT/'cad/visor_vitrina.html',
      ROOT/'cad/analizar_aerodinamica.py',ROOT/'cad/visor_aerodinamica.html',ROOT/'cad/requirements.txt',
      ROOT/'tests/compacta_test.py',ROOT/'tests/compacta_visor_test.cjs',
      ROOT/'outputs/c2-sujeciones-20261004/catalogo-sujeciones.json',
      ROOT/'outputs/c2-sujeciones-20261004/montaje-caja.glb',
      ROOT/'outputs/c2-sujeciones-20261004/3d/caja_control_seca-m1.stl',
      ROOT/'outputs/c2-sujeciones-20261004/3d/bandeja_fusibles-m1.stl']
    archive=OUT/'estudio-vitrina-c3-d1.zip'
    files=sorted(p for p in OUT.rglob('*') if p.is_file() and p.suffix!='.zip' and p.name not in {'manifest.json','verificacion-entrega.json'})+extras
    manifest=dict(revision=C['revision'],estado='Anteproyecto; fabricación no liberada',
       archivos=[dict(ruta=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in files])
    (OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for p in files+[OUT/'manifest.json']:z.write(p,str(p.relative_to(ROOT)))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for item in manifest['archivos']:
            assert hashlib.sha256(z.read(item['ruta'])).hexdigest()==item['sha256']
    report=dict(revision=C['revision'],archivos_con_hash=len(files),zip_verificado=True,
       zip=archive.name,stl_estudio=len(CAT['piezas']),fuentes_m1_incluidas=True,
       fabricacion_liberada=False,ensayos_fisicos=0)
    (OUT/'verificacion-entrega.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__':main()
