"""Evaluate curved commercial-item envelopes against unchanged M8 exports."""
import base64
import csv
import hashlib
import json
import math
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np
import trimesh
from recorridos_c3 import fillet_path, envelope, intersections

ROOT=Path(__file__).resolve().parents[1]
CONFIG=ROOT/'data/c3-recorridos.json'


def dump(path, value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(config):
    for entry in config['fuentes']:
        if sha(ROOT/entry['ruta']) != entry['sha256']:
            raise ValueError('Fuente cambiada: '+entry['ruta']+'; revisar rutas y actualizar enlace explícitamente')
    source=ROOT/config['fuente_geometria'];cat=json.loads((source/'catalogo.json').read_text())
    world={}
    for item in cat['instancias']:
        part=next(p for p in cat['piezas'] if p['archivo']==item['pieza']+'.stl')
        path=source/'3d'/part['archivo']
        if sha(path)!=part['sha256']:raise ValueError('STL cambiado: '+part['archivo'])
        mesh=trimesh.load_mesh(path);mesh.apply_transform(item['stl_a_mundo_mm'])
        world[item['id']]=mesh
    scene=trimesh.load(source/'3d/vitrina-ensamblada.glb',force='scene');refs={}
    for node in scene.graph.nodes_geometry:
        if node.startswith('ref_') and not node.startswith(('ref_paso_','ref_organizacion_','ref_tubo_')):
            t,g=scene.graph[node];mesh=scene.geometry[g].copy();mesh.apply_transform(t);mesh.apply_scale(1000)
            refs[node]=mesh
    return cat,world,refs


def viewer(out, config, scene, results):
    def label(name):
        for prefix,title in [('ref_fijacion_','Tornillería'),('ref_ventilador','Ventilador'),
            ('ref_deposito','Vaso'),('puente_suelo_','Puente bajo el suelo'),('suelo_camara_','Suelo'),
            ('conducto_entrada_','Conducto de entrada'),('plenum_entrada_','Preparación del aire'),
            ('mastil_boquillas_','Soporte de boquillas'),('guia_tubo_','Guía de tubo'),
            ('tapa_guia_','Tapa de guía'),('peine_tubos','Peine de tubos'),
            ('tapa_peine_tubos','Tapa del peine de tubos'),('campana_deposito','Campana del depósito')]:
            if name.startswith(prefix):return title
        return name.replace('_',' ')
    data=[]
    for name,mesh in scene.items():
        positions=mesh.triangles.reshape(-1,3).astype('<f4')
        normals=np.repeat(mesh.face_normals,3,axis=0).astype('<f4')
        data.append(dict(name=name,color=(mesh.visual.vertex_colors[0]/255).round(4).tolist(),
            count=len(positions),buf=base64.b64encode(np.column_stack((positions,normals)).astype('<f4').tobytes()).decode()))
    t=(ROOT/'cad/visor_vitrina.html').read_text()
    t=t.replace('__GEOMETRY__',json.dumps(data,separators=(',',':')))
    t=t.replace('C2-D1','C3-R1 sobre M8').replace('Vitrina completa','Recorridos de cables y tubos')
    t=t.replace('660 × 432 × 260','400 × 240 × 210').replace('zoom/450','zoom/235').replace('center=[330,216,125]','center=[200,120,100]')
    t=t.replace('s=zoom/235,aspect=canvas.width/canvas.height;',
        'aspect=canvas.width/canvas.height,s=zoom/235*Math.min(1,aspect*.92);')
    start=t.index('<nav>');end=t.index('</nav>',start)+6
    options=''.join(f'<option value="{r["id"]}">{escape(r["id"]+" · "+r["nombre"])}</option>' for r in config['rutas'])
    t=t[:start]+f'''<nav><label>Vista <select id="mode"><option value="routes">Recorridos y obstáculos</option><option value="all">Conjunto completo</option><option value="structure">Piezas impresas M8</option></select></label>
    <label>Recorrido <select id="route"><option value="all">Todos</option>{options}</select></label>
    <button id="reset" type="button">Vista inicial</button><label><input type="checkbox" id="glass">Mostrar vidrio</label></nav>'''+t[end:]
    a=t.index('<p class="small">');b=t.index('</p>',a)+4
    t=t[:a]+'''<p class="small">Las líneas rojas son candidatos con interferencias; las verdes superan esta comprobación nominal. El contexto aparece transparente. Radios de diseño, conexiones y medidas reales pendientes. Mecánica M8 conservada.</p>
    <p><a href="recorridos.svg">Plano y decisiones</a> · <a href="recorridos.csv">Longitudes y resultados CSV</a> · <a href="LEEME.md">Guía</a></p><div id="details"></div>'''+t[b:]
    a=t.index('const visible=');b=t.index('function draw',a)
    t=t[:a]+'''const selected=document.getElementById('route').value;
    const visible=objects.filter(o=>{if(!glass&&o.name.startsWith('ref_panel'))return false;
    if(o.name==='ref_coche_reserva')return false;
    if(o.name.startsWith('ref_recorrido_'))return mode!=='structure'&&(selected==='all'||o.name==='ref_recorrido_'+selected);
    if(mode==='structure')return !o.name.startsWith('ref_');return true;});
    function ghost(o){return mode==='routes'&&!o.name.startsWith('ref_recorrido_');}
    '''+t[b:]
    a=t.index('gl.depthMask(true);visible.filter');b=t.index('\ncanvas.addEventListener',a)
    t=t[:a]+'''gl.depthMask(true);visible.filter(o=>o.color[3]>.99&&!ghost(o)).forEach(o=>draw(o,1));
    gl.depthMask(false);visible.filter(o=>o.color[3]<=.99||ghost(o)).forEach(o=>draw(o,ghost(o)?.10:o.color[3]));gl.depthMask(true);
    document.getElementById('status').textContent='Arrastra para girar; usa la rueda para acercarte. Rojo: interferencias detectadas; verde: envolvente nominal libre.';
    document.getElementById('details').innerHTML=routeDetails(selected);}
    '''+t[b:]
    t=t.replace("window.addEventListener('resize',view);view();","document.getElementById('route').addEventListener('change',view);window.addEventListener('resize',view);view();")
    rows=[]
    for result in results:
        primary=next(v for v in result['escenarios'] if v['radio_mm']==result['radio_objetivo_mm'])
        names=sorted({label(h['pieza']) for h in primary.get('interferencias',[])})
        rows.append(dict(id=result['id'],length=round(primary.get('longitud_mm',0),1),
            state='Interferencias' if names else ('Radio no cabe' if not primary['radio_cabe'] else 'Libre nominal'),
            pieces=names,radius=result['radio_objetivo_mm']))
    functions='''const routeResults=__ROWS__;
    function routeDetails(selected){let rows=routeResults.filter(r=>selected==='all'||r.id===selected);return '<p>Longitud entre puntos de servicio; sin interiores, racores ni holgura de mantenimiento. No usar para corte definitivo.</p><div style="overflow:auto"><table style="border-collapse:collapse;width:100%;font-size:14px"><thead><tr><th>Ruta</th><th>Radio · mm</th><th>Longitud · mm</th><th>Resultado</th><th>Obstáculos</th></tr></thead><tbody>'+rows.map(r=>'<tr><td>'+r.id+'</td><td>'+r.radius+'</td><td>'+r.length+'</td><td>'+r.state+'</td><td>'+r.pieces.join(', ')+'</td></tr>').join('')+'</tbody></table></div>';}
    '''.replace('__ROWS__',json.dumps(rows,ensure_ascii=False))
    t=t.replace("'use strict';","'use strict';\n"+functions)
    t=t.replace('</style>','table{min-width:720px}th,td{text-align:left;vertical-align:top;padding:8px;border-bottom:1px solid #d2dae1}th:first-child,td:first-child{white-space:nowrap}td:last-child{line-height:1.5}</style>')
    (out/'visor-recorridos.html').write_text(t)


def plan(out,config,world,paths,results):
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="920" viewBox="0 0 1200 920" role="img" aria-labelledby="title desc">',
       '<title id="title">GTWIND C3-R1: recorridos candidatos sobre M8</title>',
       '<desc id="desc">Planta con tubos y cables, más longitudes y obstáculos. Las rutas con interferencias son candidatas rechazadas.</desc>',
       '<rect width="1200" height="920" fill="#f5f4f1"/><g font-family="Arial,sans-serif" fill="#243447">']
    def text(x,y,t,size=16):s.append(f'<text x="{x}" y="{y}" font-size="{size}">{escape(t)}</text>')
    def xy(p):return 55+float(p[0])*2,95+(240-float(p[1]))*2
    text(55,44,'GTWIND · C3-R1 · Cables y tubos en la vitrina de 40 cm',28)
    text(55,73,'Estudio de cabida sobre M8 conservado · Escala 1:18 · 6 de octubre de 2026',16)
    s.append('<rect x="55" y="95" width="800" height="480" fill="white" stroke="#81919e"/>')
    for n in ('caja_control_seca','bandeja_deposito','campana_deposito','peine_tubos','peine_cables_frontal','peine_cables_trasero','caja_descarga_ventilador'):
        lo,hi=world[n].bounds;x,y=xy(hi*np.array([0,1,0])+lo*np.array([1,0,0]))
        w,h=(hi-lo)[:2]*2
        s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#dfe4e7" stroke="#9daab3" opacity=".6"/>')
        text(x+3,y+17,n.replace('caja_control_seca','Caja seca').replace('bandeja_deposito','Depósito').replace('campana_deposito','Campana').replace('caja_descarga_ventilador','Extractor').replace('peine_cables_','Peine ').replace('peine_tubos','Peine tubos'),12)
    for i,r in enumerate(config['rutas']):
        points=paths.get(r['id'],np.asarray(r['puntos_mm']))
        color='#ae6430' if r['tipo']=='cable' else '#167ea0'
        coords=' '.join(f'{x:.2f},{y:.2f}' for x,y in map(xy,points))
        s.append(f'<polyline points="{coords}" stroke="{color}" fill="none" stroke-width="2.5" opacity=".85"/>')
        x,y=xy(points[-1]);s.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{color}"/>')
        text(880,125+i*28,r['id']+' · '+r['nombre'],13)
    text(55,615,'Lectura: esta planta oculta la altura. El visor 3D y el informe comprueban el recorrido completo.',17)
    text(55,647,'Naranja: mazos Ø2,4 · Azul: tubos Ø4/2 · Orígenes de distribuidor hipotéticos, sin racores.',15)
    text(55,679,'No se libera ningún corte: faltan interiores de caja, conexiones, bucles y medidas reales.',15)
    for i,r in enumerate(results):
        v=next(e for e in r['escenarios'] if e['radio_mm']==r['radio_objetivo_mm'])
        count=len(v.get('interferencias',[]));l=f'{v["longitud_mm"]:.1f} mm' if v['radio_cabe'] else 'radio no cabe'
        text(55+(i%3)*375,720+(i//3)*40,f'{r["id"]}: {l} · {count} obstáculos',14)
    text(55,860,'Decisión siguiente: ajustar conexiones y guiado en M9 antes de validar arnés y desmontaje.',17)
    s.append('</g></svg>');(out/'recorridos.svg').write_text('\n'.join(s)+'\n')


def main():
    config=json.loads(CONFIG.read_text());out=ROOT/config['salida'];(out/'3d').mkdir(parents=True,exist_ok=True)
    cat,world,refs=load(config);targets={**world,**refs};results=[];primary_meshes={};paths={}
    for route in config['rutas']:
        item={k:route[k] for k in ('id','tipo','nombre','peine','paso','radio_objetivo_mm')};scenarios=[]
        for radius in route['radios_estudio_mm']:
            result=dict(radio_mm=radius,radio_cabe=False)
            try:
                points,tangents,info=fillet_path(route['puntos_mm'],radius)
            except ValueError as error:
                result['motivo']=str(error);scenarios.append(result);continue
            mesh=envelope(points,tangents,route['diametro_mm'])
            hits=intersections(mesh,targets)
            expanded=envelope(points,tangents,route['diametro_mm']+.4)
            clearance=intersections(expanded,targets)
            info['radio_maximo_polilinea_mm']=float(info['radio_maximo_polilinea_mm'])
            result.update(info,radio_cabe=True,interferencias=hits,interferencias_galga_radial_02mm=clearance,
                nominal_libre=not hits,galga_libre=not clearance,
                longitud_polilinea_sin_curvas_mm=float(np.linalg.norm(np.diff(route['puntos_mm'],axis=0),axis=1).sum()),
                geometria_conexiones_confirmada=False,longitud_corte_mm=None)
            if radius==route['radio_objetivo_mm']:
                mesh.visual.vertex_colors=[197,63,50,255] if hits else [36,139,104,255]
                primary_meshes['ref_recorrido_'+route['id']]=mesh;paths[route['id']]=points
            scenarios.append(result)
        item['escenarios']=scenarios;results.append(item)
    mutual=[]
    names=list(primary_meshes)
    for i,name in enumerate(names):
        mutual += [dict(primera=name,segunda=h['pieza'],volumen_interseccion_mm3=h['volumen_interseccion_mm3'])
                   for h in intersections(primary_meshes[name],{n:primary_meshes[n] for n in names[i+1:]})]
    primaries=[next(v for v in r['escenarios'] if v['radio_mm']==r['radio_objetivo_mm']) for r in results]
    report=dict(revision=config['revision'],mecanica_conservada='C3-M8',fuentes=config['fuentes'],
        stl_m8_recargados=len(world),rutas=results,interferencias_entre_rutas=mutual,
        candidatos_nominales_libres=sum(v.get('nominal_libre',False) for v in primaries),
        candidatos_con_radio_posible=sum(v['radio_cabe'] for v in primaries),
        total_escenarios=sum(len(r['escenarios']) for r in results),
        comprobaciones_analiticas=dict(fan=dict(reserva_diametro_mm=4,paso_peine_mm=3,cabe=False),
            salida_comun_campana=dict(diametro_mm=6.3,tubos=5,diametro_tubo_mm=4,
                diametro_minimo_por_area_mm=math.sqrt(5)*4,caben_cinco_tubos=False,
                nota='Cota inferior por área, no solución de empaquetado; hace falta distribuidor tras una salida común')),
        conexiones_reales_verificadas=False,interiores_caja_trazados=False,desconexion_verificada=False,
        alivio_traccion_validado=False,sellado_validado=False,fabricacion_liberada=False,ensayos_fisicos=0,
        alcance='Nueve candidatos geométricos entre puntos de servicio; incluye fallos y curvas rechazadas. No valida arnés completo ni función de niebla. La galga es nominal, no tolerancia certificada.')
    dump(out/'verificacion-recorridos.json',report)
    with (out/'recorridos.csv').open('w',newline='') as f:
        writer=csv.writer(f);writer.writerow(['ruta','tipo','canal','radio_mm','radio_cabe','longitud_curva_mm','longitud_corte_mm','interferencias','galga_radial_02mm_libre','motivo'])
        for r in results:
            for v in r['escenarios']:
                writer.writerow([r['id'],r['tipo'],r['peine'],v['radio_mm'],v['radio_cabe'],round(v['longitud_mm'],3) if v['radio_cabe'] else '', '',
                    '|'.join(h['pieza'] for h in v.get('interferencias',[])),v.get('galga_libre',''),v.get('motivo','')])
    scene={**world,**refs,**primary_meshes};glb=trimesh.Scene()
    for name,mesh in scene.items():glb.add_geometry(mesh.copy(),node_name=name,geom_name=name)
    glb.apply_scale(.001);glb.metadata['units']='m';glb.export(out/'3d/recorridos-m8.glb')
    viewer(out,config,scene,results);plan(out,config,world,paths,results)
    dump(out/'configuracion.json',config)
    print(json.dumps(dict(revision=config['revision'],rutas=len(results),escenarios=report['total_escenarios'],
        radios_posibles=report['candidatos_con_radio_posible'],libres=report['candidatos_nominales_libres'],
        choques_entre_rutas=len(mutual)),ensure_ascii=False))


if __name__=='__main__':main()
