"""Prepare the offline M10 view and a dry-air bound using actual M10 lengths."""
import csv
import hashlib
import json
from pathlib import Path
import numpy as np
import trimesh
from preparar_recorridos_c3 import viewer
from recorridos_c3 import fillet_path
from analizar_reparto_c3 import resistencia, red
ROOT=Path(__file__).resolve().parents[1]


def main():
    c=json.loads((ROOT/'data/c3-integracion.json').read_text());out=ROOT/c['salida']
    report=json.loads((out/'verificacion-montaje.json').read_text());assert report['pruebas_superadas']
    cat=json.loads((out/'catalogo.json').read_text());scene=trimesh.load(out/'3d/vitrina-ensamblada.glb',force='scene');meshes={}
    for n in scene.graph.nodes_geometry:
        t,g=scene.graph[n];v=scene.geometry[g].copy();v.apply_transform(t);v.apply_scale(1000)
        if n.startswith('boquilla_'):v.visual.vertex_colors=[46,148,188,255]
        if n in ('cuna_distribuidor','marco_distribuidor'):v.visual.vertex_colors=[169,119,50,255]
        meshes[n]=v
    viewer(out,c,meshes,report['rutas']);html=(out/'visor-recorridos.html').read_text()
    html=html.replace('C3-R1 sobre M8','C3-M10').replace('Recorridos de cables y tubos','Integración de cinco boquillas').replace('Piezas impresas M8','Piezas impresas M10')
    html=html.replace('<option value="all">Conjunto completo','<option value="module">Distribuidor y anclajes</option><option value="all">Conjunto completo')
    html=html.replace('Mostrar vidrio</label>','Mostrar vidrio</label><label><input type="checkbox" id="caps" checked>Mostrar tapas</label><label><input type="checkbox" id="frame" checked>Mostrar marco</label>')
    a=html.index('<p class="small">');b=html.index('<div id="details"></div>',a)
    html=html[:a]+'''<p class="small">Un único efecto con cinco boquillas. El distribuidor desmontable tiene cuna y marco; los seis tubos nominales 6/4 mm y cuatro recorridos LED pasan la comprobación de espacio con 0,2 mm adicionales por lado. Cinco puntas rígidas con paso interior de 2 mm. Diseño solo digital: sellado, ventilación del depósito, fabricación y retirada inicial con tubos conectados pendientes.</p>
    <p><a href="LEEME.md">Guía</a> · <a href="verificacion-montaje.json">Comprobaciones</a> · <a href="recorridos.csv">Recorridos</a> · <a href="3d/vitrina-ensamblada.glb">Modelo 3D</a></p>'''+html[b:]
    html=html.replace("if(!glass&&o.name.startsWith('ref_panel'))return false;", "if(!glass&&o.name.startsWith('ref_panel'))return false;if(!document.getElementById('caps').checked&&/^(n2_tapa|tapa_guia_|ref_fijacion_n2_tapa_|ref_fijacion_tapa_guia_)/.test(o.name))return false;if(!document.getElementById('frame').checked&&/^(marco_distribuidor|ref_fijacion_m10_marco_)/.test(o.name))return false;if(mode==='module')return /^(n2_|ref_n2_|ref_fijacion_n2_|cuna_distribuidor|marco_distribuidor|ref_fijacion_m10_)/.test(o.name);")
    html=html.replace('center=[200,120,100]',"center=document.getElementById('mode').value==='module'?[79,117,65]:[200,120,100]")
    html=html.replace('s=zoom/235*Math.min(1,aspect*.92)',"s=zoom/(document.getElementById('mode').value==='module'?65:235)*Math.min(1,aspect*.92)")
    html=html.replace('Rojo: interferencias detectadas; verde: envolvente nominal libre.','Verde: espacio comprobado; agarre de tubos, sellado y ensayo físico pendientes.')
    html=html.replace("window.addEventListener('resize',view);view();","for(const id of ['caps','frame'])document.getElementById(id).addEventListener('change',view);window.addEventListener('resize',view);view();")
    html=html.replace('</style>','nav label{min-width:0;max-width:100%}nav select{min-width:0;max-width:100%;flex:1}</style>')
    (out/'visor-vitrina.html').write_text(html);(out/'visor-recorridos.html').unlink()
    with (out/'recorridos.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['ruta','tipo','radio_mm','radio_cabe','longitud_mm','nominal_libre','galga_radial_02mm_libre','rectos_terminales_8mm','longitud_corte_mm'])
        for r in report['rutas']:
            for e in r['escenarios']:w.writerow([r['id'],r['tipo'],e['radio_mm'],e['radio_cabe'],round(e['longitud_mm'],3) if e['radio_cabe'] else '',e.get('nominal_libre',''),e.get('galga_libre',''),e.get('tramos_rectos_8mm',''),''])
    with (out/'piezas.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['archivo','cantidad','grupo','sha256'])
        for p in cat['piezas']:w.writerow([p['archivo'],p['cantidad'],p['grupo'],p['sha256']])
    with (out/'fijaciones.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['id','grupo','longitud_mm','cabeza'])
        for p in cat['fijaciones']:w.writerow([p['id'],p['grupo'],p['longitud_mm'],p['cabeza']])
    lengths={r['id']:fillet_path(r['puntos_mm'],r['radio_objetivo_mm'])[2]['longitud_mm'] for r in c['rutas']}
    n1=json.loads((ROOT/'outputs/c3-reparto-20261006/analisis-reparto.json').read_text())
    mu=n1['aire_supuesto']['viscosidad_pa_s'];tip=cat['boquillas_desmontables'][0]['longitud_mm']
    cart=resistencia(8,3.2,mu)+resistencia(13,4,mu)
    # Front bores meet the chamber at Y=104: 8 mm after the stem at 96.
    # The rear stem ends at Y=126, directly on the chamber; its 8 mm
    # drilling lies inside the chamber and must not be counted twice.
    rc=resistencia(lengths['COMUN'],4,mu)+cart
    rs=[resistencia(lengths[f'T{i}'],4,mu)+cart+resistencia(8,4.4,mu)+resistencia(13,3.2,mu)+resistencia(tip,2,mu) for i in range(1,6)]
    unit=red(rc,rs,1);qmin=.3*np.pi*.002**2/4;dp=qmin/min(unit['caudales_m3_s']);solved=red(rc,rs,dp)
    provenance=[dict(ruta=str(p.relative_to(ROOT)),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
        for p in (ROOT/'data/c3-integracion.json',out/'catalogo.json',out/'3d/vitrina-ensamblada.glb')]
    hydraulic=dict(fuentes_m10=provenance,revision=c['revision'],rutas_geometricas_integradas=True,longitudes_mm=lengths,
        modelo='Poiseuille: aire seco, estacionario, igual presión en las cinco puntas',viscosidad_pa_s=mu,
        longitud_punta_2mm=tip,receptor_salida_4_4mm_longitud_fuera_camara_mm=8,
        receptor_entrada_4_4mm_longitud_fuera_camara_mm=0,velocidad_minima_supuesta_m_s=.3,ratio_max_min=max(rs)/min(rs),
        presion_tubos_y_conexiones_pa=dp,velocidades_punta_m_s=[q/(np.pi*.002**2/4) for q in solved['caudales_m3_s']],
        presion_disponible_medida_pa=None,aerosol_simulado=False,ensayos_fisicos=0,
        excluye=['Entrada de aire al depósito','Pérdida de cámara común','Codos, contracciones y expansiones','Gotas, humedad y fugas','Holgura e inserción adicional del tubo'],
        fuente_n1_sha256=hashlib.sha256((ROOT/'outputs/c3-reparto-20261006/analisis-reparto.json').read_bytes()).hexdigest())
    (out/'comparacion-reparto.json').write_text(json.dumps(hydraulic,ensure_ascii=False,indent=2)+'\n')
    origin=np.array([25.5,7.5,90]);aero=dict(fuentes=provenance,revision=c['revision'],camara_mm=[349,225,117],origen_camara_cad_mm=origin.tolist(),
        salidas=[dict(id=e['ramal'],cad_mm=e['punta_mm'],camara_mm=(e['punta_mm']-origin).tolist(),direccion=[1,0,0],interior_mm=2) for e in cat['boquillas_desmontables']],
        simulador_a8_adaptado=False,nota='A8 conserva M6 y sus registros. Estas cinco posiciones M10 requieren adaptación explícita.',ensayos_fisicos=0)
    (out/'referencia-aerodinamica-m10.json').write_text(json.dumps(aero,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(revision=c['revision'],visor='visor-vitrina.html',ratio_aire_seco=hydraulic['ratio_max_min'],presion_modelo_pa=dp)))


if __name__=='__main__':main()
