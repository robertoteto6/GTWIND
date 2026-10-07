"""M9 offline viewer, route tables and an explicitly separate aerodynamic record."""
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh
from preparar_recorridos_c3 import viewer,plan
from recorridos_c3 import fillet_path

ROOT=Path(__file__).resolve().parents[1]


def main():
    c=json.loads((ROOT/'data/c3-distribucion.json').read_text());out=ROOT/c['salida']
    report=json.loads((out/'verificacion-montaje.json').read_text())
    assert report['pruebas_superadas'], 'Completar las comprobaciones antes de preparar entregables'
    assert report['rutas_nominales_libres']==report['galgas_radiales_libres']==10
    assert not report['interferencias_entre_galgas'] and not report['colisiones_impresas']
    scene=trimesh.load(out/'3d/vitrina-ensamblada.glb',force='scene');meshes={}
    for n in scene.graph.nodes_geometry:
        transform,g=scene.graph[n];v=scene.geometry[g].copy();v.apply_transform(transform);v.apply_scale(1000);meshes[n]=v
    for name in ('distribuidor_humo','tapa_distribuidor'):
        meshes[name].visual.vertex_colors=[54,62,70,255]
    viewer(out,c,meshes,report['rutas'])
    html=(out/'visor-recorridos.html').read_text()
    html=html.replace('C3-R1 sobre M8','C3-M9').replace('Recorridos de cables y tubos','Distribución y recorridos').replace('Piezas impresas M8','Piezas impresas M9').replace('Mecánica M8 conservada.','Distribuidor, campana, pasos y guías actualizados.')
    html=html.replace('<option value="all">Conjunto completo', '<option value="distributor">Distribuidor por dentro</option><option value="all">Conjunto completo')
    html=html.replace('Mostrar vidrio</label>','Mostrar vidrio</label><label><input type="checkbox" id="caps" checked>Mostrar tapas</label>')
    html=html.replace("if(!glass&&o.name.startsWith('ref_panel'))return false;", "if(!glass&&o.name.startsWith('ref_panel'))return false;if(!document.getElementById('caps').checked&&/^(tapa_distribuidor|tapa_guia_|ref_fijacion_tapa_distribuidor_|ref_fijacion_tapa_guia_)/.test(o.name))return false;")
    html=html.replace("if(mode==='structure')return !o.name.startsWith('ref_');return true;", "if(mode==='distributor')return /^(distribuidor_humo|tapa_distribuidor|ref_junta_distribuidor|ref_fijacion_distribuidor_|ref_fijacion_tapa_distribuidor_)/.test(o.name);if(mode==='structure')return !o.name.startsWith('ref_');return true;")
    html=html.replace("return mode==='routes'&&!o.name.startsWith('ref_recorrido_');", "return (mode==='routes'||mode==='distributor')&&!o.name.startsWith('ref_recorrido_')&&!(mode==='distributor'&&/^(distribuidor_humo|tapa_distribuidor|ref_junta_distribuidor)/.test(o.name));")
    html=html.replace("window.addEventListener('resize',view);view();", "document.getElementById('caps').addEventListener('change',view);window.addEventListener('resize',view);view();")
    html=html.replace('recorridos.svg','distribucion.svg').replace('Plano y decisiones','Plano de distribución')
    html=html.replace('Las líneas rojas son candidatos con interferencias; las verdes superan esta comprobación nominal.',
        'Los diez recorridos verdes pasan la comprobación de espacio nominal. «Distribuidor por dentro» y «Mostrar tapas» permiten ver sus canales.')
    html=html.replace('Rojo: interferencias detectadas; verde: envolvente nominal libre.', 'Verde: recorrido nominal libre; conexiones y pruebas físicas pendientes.')
    html=html.replace('s=zoom/235*Math.min(1,aspect*.92)', "s=zoom/(document.getElementById('mode').value==='distributor'?75:235)*Math.min(1,aspect*.92)")
    html=html.replace('center=[200,120,100]', "center=document.getElementById('mode').value==='distributor'?[75,110,68]:[200,120,100]")
    (out/'visor-vitrina.html').write_text(html);(out/'visor-recorridos.html').unlink()
    with (out/'recorridos.csv').open('w',newline='') as f:
        writer=csv.writer(f);writer.writerow(['ruta','tipo','radio_mm','radio_cabe','longitud_curva_mm','longitud_corte_mm','interferencias','galga_radial_02mm_libre'])
        for r in report['rutas']:
            for v in r['escenarios']:writer.writerow([r['id'],r['tipo'],v['radio_mm'],v['radio_cabe'],round(v['longitud_mm'],3) if v['radio_cabe'] else '', '', '|'.join(h['pieza'] for h in v.get('interferencias',[])),v.get('galga_libre','')])
    (out/'configuracion.json').write_text(json.dumps(c,ensure_ascii=False,indent=2)+'\n')
    cat=json.loads((out/'catalogo.json').read_text())
    with (out/'piezas.csv').open('w',newline='') as f:
        writer=csv.writer(f);writer.writerow(['archivo','cantidad','grupo','sha256'])
        for p in cat['piezas']:writer.writerow([p['archivo'],p['cantidad'],p['grupo'],p['sha256']])
    with (out/'fijaciones.csv').open('w',newline='') as f:
        writer=csv.writer(f);writer.writerow(['id','grupo','longitud_mm','cabeza','origen_x_mm','origen_y_mm','origen_z_mm'])
        for p in cat['fijaciones']:writer.writerow([p['id'],p['grupo'],p['longitud_mm'],p['cabeza'],*p['origen_mm']])
    paths={r['id']:fillet_path(r['puntos_mm'],r['radio_objetivo_mm'])[0] for r in c['rutas']}
    alias={**{n:v for n,v in meshes.items() if not n.startswith('ref_')},'peine_tubos':meshes['distribuidor_humo']}
    plan(out,c,alias,paths,report['rutas'])
    svg=(out/'recorridos.svg').read_text().replace('C3-R1','C3-M9').replace('Peine tubos','Distribuidor')
    svg=svg.replace('recorridos candidatos sobre M8','distribución y recorridos M9')
    svg=svg.replace('Planta con tubos y cables, más longitudes y obstáculos. Las rutas con interferencias son candidatas rechazadas.', 'Planta de diez recorridos nominalmente libres, con distribuidor y longitudes de estudio.')
    svg=svg.replace('Estudio de cabida sobre M8 conservado','Distribuidor y guías actualizados sobre M8')
    svg=svg.replace('Naranja: mazos Ø2,4 · Azul: tubos Ø4/2 · Orígenes de distribuidor hipotéticos, sin racores.',
        'Naranja: luces Ø2,4 · Azul: ramales Ø4/2 y alimentación Ø6/4 · Conexiones nominales.')
    svg=svg.replace('Decisión siguiente: ajustar conexiones y guiado en M9 antes de validar arnés y desmontaje.',
        'Diez rutas nominalmente libres; material, conexiones, mantenimiento completo y estanqueidad pendientes.')
    (out/'distribucion.svg').write_text(svg);(out/'recorridos.svg').unlink()
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    origin=[25.5,7.5,90];tips=[]
    for r in c['rutas']:
        if r['id'] in {'T1','T2','T3','T4','T5'}:
            point=r['puntos_mm'][-1]
            tips.append(dict(id=r['id'],cad_mm=point,camara_mm=(np.asarray(point)-origin).tolist(),direccion=[1,0,0],interior_mm=2))
    aero=dict(revision='C3-M9',camara_mm=[349,225,117],origen_camara_cad_mm=origin,salidas=tips,
        fuentes=[dict(ruta=str(p.relative_to(ROOT)),sha256=sha(p)) for p in [ROOT/'data/c3-distribucion.json',out/'catalogo.json',out/'3d/vitrina-ensamblada.glb']],
        simulador_a8_adaptado=False,nota='Posiciones M9 nuevas. A8 conserva M6 y sus registros; no usar automáticamente condiciones M6 como si fueran M9.',ensayos_fisicos=0)
    (out/'referencia-aerodinamica-m9.json').write_text(json.dumps(aero,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(revision=c['revision'],visor='visor-vitrina.html',rutas=10,referencia_aerodinamica_separada=True),ensure_ascii=False))


if __name__=='__main__':main()
