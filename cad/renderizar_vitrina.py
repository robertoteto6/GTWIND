"""CAD views and offline interactive viewer built from the actual delivered GLB."""
import base64
import argparse
import json
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--config', type=Path, default=ROOT / 'data/c2-vitrina-digital.json')
args = parser.parse_args()
C = json.loads(args.config.read_text())
OUT = ROOT / C["salida"]
S = trimesh.load(OUT / "3d/vitrina-ensamblada.glb", force="scene")
meshes = []
for node in S.graph.nodes_geometry:
    transform, geometry = S.graph[node]
    m = S.geometry[geometry].copy()
    m.apply_transform(transform)
    m.apply_scale(1000)
    meshes.append((node, m))


def font(size):
    path = Path('/System/Library/Fonts/Supplemental/Arial.ttf')
    return ImageFont.truetype(str(path), size) if path.exists() else ImageFont.load_default(size=size)


def render(filename, cutaway=False):
    img = Image.new('RGB', (1800, 1120), '#F2F4F7')
    draw = ImageDraw.Draw(img, 'RGBA')
    draw.text((60, 40), f"GTWIND · {C['revision']}", font=font(38), fill='#243447')
    draw.text((60, 96), 'Distribución interior de la base' if cutaway else ('Vitrina compacta · Anteproyecto digital' if C['revision'].startswith('C3') else 'Primera fabricación completa · Modelo digital'), font=font(27), fill='#243447')
    dimensions = ' × '.join(str(v) for v in C['exterior_mm'])
    draw.text((60, 141), f"{dimensions} mm · Escala 1:18 · {C['fecha']}", font=font(21), fill='#657489')
    triangles = []
    vertices = []
    for name, mesh in meshes:
        if C['revision'] in {'C3-M3','C3-M4','C3-M5','C3-M6','C3-M7','C3-M8'} and name.startswith('ref_coche'):
            continue
        if cutaway and not (name.startswith(('base_', 'caja_', 'tapa_control', 'bandeja_', 'cuna_', 'campana_', 'cuello_', 'placa_', 'puente_suelo_', 'conducto_', 'rejilla_', 'ref_fijacion_', 'ref_uno', 'ref_driver', 'ref_control_', 'ref_deposito', 'ref_ventilador'))):
            continue
        # Hide the dry lid in the cutaway so component reservations remain visible.
        if cutaway and name.startswith('tapa_control'):
            continue
        pts = mesh.triangles
        normals = mesh.face_normals
        color = mesh.visual.vertex_colors[0]
        if cutaway and name.startswith('base_'):
            # Actual walls retained, with transparent display for internal access.
            color = np.array([70, 77, 89, 70])
        for tri, normal in zip(pts, normals):
            if float(normal @ np.array([-.57, -.82, .51])) <= 0:
                continue
            screen = np.column_stack((.82 * tri[:, 0] - .57 * tri[:, 1], -.29 * tri[:, 0] - .42 * tri[:, 1] - tri[:, 2]))
            depth = float(tri.mean(axis=0) @ np.array([-.57, -.82, .51]))
            shade = .64 + .32 * abs(float(normal @ np.array([.4, -.5, .76])))
            fill = tuple(int(v * shade) for v in color[:3]) + (int(color[3]),)
            triangles.append((depth, screen, fill))
            vertices.append(screen)
    all_pts = np.concatenate(vertices)
    scale = min(1520 / np.ptp(all_pts[:, 0]), 680 / np.ptp(all_pts[:, 1]))
    low = all_pts.min(axis=0)
    xy = np.array([140, 225]) - low * scale
    for _, tri, fill in sorted(triangles, key=lambda row: row[0]):
        draw.polygon([tuple(p * scale + xy) for p in tri], fill=fill)
    draw.text((60, 955), ('Vidrio continuo · Apoyo oculto en la base · Cubierta desmontable en una pieza' if C['revision'] in {'C3-M3','C3-M4','C3-M5','C3-M6','C3-M7','C3-M8'} else 'Ventanas: paneles comerciales cortados. Bloque ámbar: reserva de espacio para el coche.') if not cutaway else 'Azul: depósito y goteo · Violeta: caja seca · Extracción integrada', font=font(23), fill='#243447')
    draw.text((60, 1002), 'Geometría del montaje; impresión, resistencia y circulación de niebla pendientes de verificar.', font=font(22), fill='#657489')
    img.save(OUT / filename)


render('vitrina-completa.png')
render('base-interior.png', True)

# Compact embedded triangle buffers. Local viewer works without CDN/network.
data = []
for name, mesh in meshes:
    positions = mesh.triangles.reshape(-1, 3).astype('<f4')
    normals = np.repeat(mesh.face_normals, 3, axis=0).astype('<f4')
    buffer = np.column_stack((positions, normals)).astype('<f4').tobytes()
    data.append({'name': name, 'color': (mesh.visual.vertex_colors[0] / 255).round(4).tolist(),
                 'count': len(positions), 'buf': base64.b64encode(buffer).decode()})
template = (ROOT / 'cad/visor_vitrina.html').read_text()
template = template.replace('__GEOMETRY__', json.dumps(data, separators=(',', ':')))
if C['revision'] != 'C2-D1':
    template = template.replace('C2-D1', C['revision'])
    template = template.replace('Vitrina completa', 'Vitrina compacta')
    template = template.replace('660 × 432 × 260', ' × '.join(str(v) for v in C['exterior_mm']))
    template = template.replace('zoom/450', f"zoom/{max(C['exterior_mm'])/1.7:.4f}")
    template = template.replace('center=[330,216,125]', 'center='+json.dumps([v/2 for v in C['exterior_mm']]))
    template = template.replace('|ref_uno|ref_driver|', '|ref_control_|ref_uno|ref_driver|')
    template = template.replace('El modelo permite inspeccionar encajes y accesos;', 'Anteproyecto: fijaciones de carcasa, juntas y arnés requieren adaptación;')
if C['revision']=='C3-M1':
    template = template.replace('|ref_control_|', '|puente_suelo_|ref_fijacion_|ref_control_|')
    template = template.replace('Anteproyecto: fijaciones de carcasa, juntas y arnés requieren adaptación;',
        'Base, suelo y extractor con 46 fijaciones nominales; marcos superiores, juntas y arnés pendientes;')
    template = template.replace('Interior de la base</option>', 'Interior y fijaciones</option>')
    template = template.replace('La base se muestra transparente.', 'La base se muestra transparente. Puentes y herrajes del montaje inferior incluidos.')
if C['revision']=='C3-M2':
    template = template.replace('|ref_control_|', '|puente_suelo_|ref_fijacion_|ref_control_|')
    template = template.replace('Anteproyecto: fijaciones de carcasa, juntas y arnés requieren adaptación;',
        'Marcos laterales y techo desmontables: 24 fijaciones adicionales, 70 en total. Extremos, luces, juntas y arnés pendientes;')
    template = template.replace('<option value="structure">', '<option value="upper">Marcos y techo</option><option value="structure">')
    template = template.replace("if(mode==='structure')", "if(mode==='upper')return /^(marco_lateral_|brida_techo_|suelo_camara_|ref_panel|ref_fijacion_marco_|ref_fijacion_techo_)/.test(o.name);if(mode==='structure')")
    template = template.replace("mode==='inside'?'Interior:", "mode==='upper'?'Techo: retirar 12 tornillos y 8 bridas; después subir techo y paneles. Marcos: 12 tornillos al suelo.':mode==='inside'?'Interior:")
    template = template.replace('La base se muestra transparente.', 'La base se muestra transparente. Puentes y herrajes del montaje inferior incluidos.')
    template = template.replace('el flujo de aire y el efecto de la niebla siguen sin validar.',
        'el flujo de aire y el efecto de la niebla siguen sin validar. Paneles M2: laterales 349 × 110,5 mm (dos), techo 349 × 230 mm; espesor 3 mm. No mezclar cortes M1/M2.')
if C['revision'] in {'C3-M3','C3-M4','C3-M5','C3-M6','C3-M7','C3-M8'}:
    template=template.replace('Vitrina compacta '+C['revision'],'Vitrina sin marcos '+C['revision'])
    template=template.replace('|ref_control_|','|zocalo_oculto_|puente_suelo_|ref_fijacion_|ref_control_|')
    template=template.replace('<option value="structure">','<option value="upper">Vidrio y apoyo oculto</option><option value="structure">')
    template=template.replace(' Mostrar ventanas</label>',' Mostrar vidrio</label><label><input type="checkbox" id="lift"> Levantar cubierta</label><label><input type="checkbox" id="reservation"> Mostrar espacio del coche</label>')
    template=template.replace("if(mode==='structure')","if(!document.getElementById('reservation').checked&&o.name.startsWith('ref_coche'))return false;if(mode==='upper')return /^(ref_panel|zocalo_oculto_|suelo_camara_|ref_fijacion_zocalo_)/.test(o.name);if(mode==='structure')")
    template=template.replace('attribute vec3 p;attribute vec3 n;uniform mat4 m;','attribute vec3 p;attribute vec3 n;uniform mat4 m;uniform vec3 coverShift;')
    template=template.replace('m*vec4(p,1.0)','m*vec4(p+coverShift,1.0)')
    template=template.replace("const p=gl.getAttribLocation(program,'p')","const coverShift=gl.getUniformLocation(program,'coverShift');const p=gl.getAttribLocation(program,'p')")
    template=template.replace('function draw(o,alpha){','function draw(o,alpha){gl.uniform3f(coverShift,0,0,document.getElementById("lift").checked&&o.name.startsWith("ref_panel")?30:0);')
    template=template.replace("mode==='inside'?'Interior:","mode==='upper'?'Cubierta transparente: laterales y techo unidos. Apoyo enterrado en la base.':mode==='inside'?'Interior:")
    template=template.replace('La base se muestra transparente.','La base se muestra transparente. Apoyos ocultos incluidos.')
    template=template.replace("window.addEventListener('resize',view);view();","document.getElementById('lift').addEventListener('change',view);document.getElementById('reservation').addEventListener('change',view);window.addEventListener('resize',view);view();")
    template=template.replace('El bloque ámbar reserva 280 × 145 × 90 mm para el coche. Ventanas y componentes comerciales aparecen como referencias. Anteproyecto: fijaciones de carcasa, juntas y arnés requieren adaptación; el flujo de aire y el efecto de la niebla siguen sin validar.',
        'Laterales y techo continuos, sin postes ni sujeciones sobre el vidrio. La cubierta se levanta completa para acceder al coche; los extremos conservan la entrada y salida de aire. La unión del vidrio, las juntas y el funcionamiento real siguen pendientes de comprobar.')
    template=template.replace('#eef1f5','#f5f4f1').replace('#e8ecf1','#eff1ef').replace('gl.clearColor(.91,.93,.95,1)','gl.clearColor(.94,.95,.94,1)')
if C['revision'] in {'C3-M4','C3-M5','C3-M6','C3-M7','C3-M8'}:
    template=template.replace("if(mode==='inside')return", "if(mode==='inside'&&/^(ref_fijacion_(tapa_|rejilla_|extremo_)|rejilla_salida_)/.test(o.name))return false;if(mode==='inside')return")
    template=template.replace('Vidrio y apoyo oculto</option>', 'Vidrio y extremos</option>')
    template=template.replace('^(ref_panel|zocalo_oculto_|suelo_camara_|ref_fijacion_zocalo_)',
        '^(ref_panel|zocalo_oculto_|suelo_camara_|ref_fijacion_(zocalo_|extremo_|tapa_|rejilla_)|plenum_entrada_|pared_salida_|tapa_entrada_|tapa_salida_|rejilla_salida_|ref_junta_)')
    template=template.replace('la entrada y salida de aire. La unión', 'la entrada y salida de aire, con tapas y rejilla atornilladas. Alojamientos de juntas preparados; su ajuste real está pendiente. La unión')
if C['revision'] in {'C3-M5','C3-M6','C3-M7','C3-M8'}:
    template=template.replace('<option value="structure">','<option value="services">Luces y boquillas</option><option value="structure">')
    template=template.replace("if(mode==='structure')", "if(mode==='services')return /^(canal_luz_|mastil_boquillas_|guia_tubo_|suelo_camara_|puente_suelo_|ref_led_|ref_tubo_|ref_paso_|ref_fijacion_(luz_|mastil_|guia_))/.test(o.name);if(mode==='structure')")
    template=template.replace("mode==='inside'?'Interior:", "mode==='services'?'Servicios: canales y mástiles sujetos por debajo; guías desmontables. Pasos para cables y tubos preparados.':mode==='inside'?'Interior:")
    template=template.replace("mode==='inside'&&o.name.startsWith('base_')", "(mode==='inside'&&o.name.startsWith('base_')||mode==='services'&&o.name.startsWith('suelo_camara_'))")
    template=template.replace('Alojamientos de juntas preparados;', 'Canales de luz, mástiles y guías atornillados, con pasos de cable y tubo en el suelo. Alojamientos de juntas preparados;')
    template=template.replace('La unión del vidrio, las juntas y el funcionamiento real siguen pendientes de comprobar.', 'Las referencias cortas de cable y tubo muestran sus pasos; el arnés y la alimentación completos siguen pendientes. La unión del vidrio, las juntas y el funcionamiento real necesitan pruebas.')
if C['revision'] in {'C3-M6','C3-M7','C3-M8'}:
    template=template.replace('<option value="structure">','<option value="modules">Caja y depósito</option><option value="structure">')
    template=template.replace(' Mostrar vidrio</label>',' Mostrar vidrio</label><label><input type="checkbox" id="moduleCaps" checked> Mostrar tapas interiores</label>')
    template=template.replace("if(mode==='structure')", "if(!document.getElementById('moduleCaps').checked&&/^(tapa_control|campana_deposito|ref_fijacion_(tapa_caja_|campana_))/.test(o.name))return false;if(mode==='modules')return /^(base_|caja_control_|tapa_control|bandeja_|campana_|ref_control_|ref_deposito|ref_fijacion_(caja_[12]_|tapa_caja_|deposito_|campana_))/.test(o.name);if(mode==='structure')")
    template=template.replace("mode==='inside'?'Interior:", "mode==='modules'?'Caja y depósito: anclajes en la base y tapas desmontables. Oculta las tapas para ver el interior.':mode==='inside'?'Interior:")
    template=template.replace("mode==='inside'&&o.name.startsWith('base_')", "(mode==='inside'||mode==='modules')&&o.name.startsWith('base_')")
    template=template.replace("window.addEventListener('resize',view);view();", "document.getElementById('moduleCaps').addEventListener('change',view);window.addEventListener('resize',view);view();")
    template=template.replace('Las referencias cortas de cable y tubo', 'Caja electrónica y soporte del depósito atornillados a la base; fondo de goteo sin perforaciones. Vaso real y transductor por adaptar. Las referencias cortas de cable y tubo')
if C['revision'] in {'C3-M7','C3-M8'}:
    template=template.replace('<option value="structure">','<option value="retention">Tiras y guías</option><option value="structure">')
    template=template.replace(' Mostrar tapas interiores</label>',' Mostrar tapas interiores</label><label><input type="checkbox" id="retentionCaps" checked> Mostrar sujeciones</label>')
    template=template.replace("if(mode==='structure')", "if(!document.getElementById('retentionCaps').checked&&/^(retenedor_led_|tapa_guia_|ref_fijacion_(reten_led_|tapa_guia_))/.test(o.name))return false;if(mode==='retention')return /^(canal_luz_|retenedor_led_|mastil_boquillas_|guia_tubo_|tapa_guia_|suelo_camara_|puente_suelo_|ref_led_|ref_tubo_|ref_paso_|ref_fijacion_(luz_|mastil_|guia_|reten_led_|tapa_guia_))/.test(o.name);if(mode==='structure')")
    template=template.replace('^(canal_luz_|mastil_boquillas_|guia_tubo_|suelo_camara_', '^(canal_luz_|retenedor_led_|mastil_boquillas_|guia_tubo_|tapa_guia_|suelo_camara_')
    template=template.replace('ref_fijacion_(luz_|mastil_|guia_))', 'ref_fijacion_(luz_|mastil_|guia_|reten_led_|tapa_guia_))')
    template=template.replace("mode==='services'&&o.name.startsWith('suelo_camara_')", "(mode==='services'||mode==='retention')&&o.name.startsWith('suelo_camara_')")
    template=template.replace("mode==='inside'?'Interior:", "mode==='retention'?'Tiras y guías: retenedores de bordes y tapas desmontables. Oculta las sujeciones para ver los alojamientos.':mode==='inside'?'Interior:")
    template=template.replace("window.addEventListener('resize',view);view();", "document.getElementById('retentionCaps').addEventListener('change',view);window.addEventListener('resize',view);view();")
    template=template.replace('Vaso real y transductor por adaptar.', 'Tiras sujetas por sus bordes en el modelo; guías de tubo con tapas extraíbles. Componentes reales, retención axial de tubos, temperatura, vaso y transductor por comprobar.')
if C['revision']=='C3-M8':
    template=template.replace('<option value="structure">','<option value="organisation">Cables y tubos</option><option value="structure">')
    template=template.replace(' Mostrar sujeciones</label>',' Mostrar sujeciones</label><label><input type="checkbox" id="combCaps" checked> Mostrar tapas de peines</label>')
    template=template.replace("if(mode==='structure')", "if(!document.getElementById('combCaps').checked&&/^(tapa_peine_|ref_fijacion_tapa_peine_)/.test(o.name))return false;if(mode==='organisation')return /^(base_|suelo_camara_|puente_suelo_|caja_control_|tapa_control|bandeja_deposito|campana_deposito|peine_|tapa_peine_|ref_organizacion_|ref_paso_|ref_fijacion_(peine_|tapa_peine_))/.test(o.name);if(mode==='structure')")
    template=template.replace('|zocalo_oculto_|puente_suelo_|ref_fijacion_|', '|zocalo_oculto_|puente_suelo_|peine_|tapa_peine_|ref_organizacion_|ref_fijacion_|')
    template=template.replace("function draw(o,alpha){", "function ghost(o){return ((mode==='inside'||mode==='modules')&&o.name.startsWith('base_'))||((mode==='services'||mode==='retention')&&o.name.startsWith('suelo_camara_'))||(mode==='organisation'&&/^(base_|suelo_camara_|caja_control_|tapa_control|bandeja_deposito|campana_deposito)/.test(o.name));}function draw(o,alpha){")
    template=template.replace("((mode==='inside'||mode==='modules')&&o.name.startsWith('base_')||(mode==='services'||mode==='retention')&&o.name.startsWith('suelo_camara_'))", "ghost(o)")
    template=template.replace("mode==='inside'?'Interior:", "mode==='organisation'?'Cables y tubos: tres peines desmontables. Naranja: ocho reservas de mazos; azul: cinco tubos locales. Conexiones por definir.':mode==='inside'?'Interior:")
    template=template.replace("window.addEventListener('resize',view);view();", "document.getElementById('combCaps').addEventListener('change',view);window.addEventListener('resize',view);view();")
    template=template.replace('</nav>','<a href="organizacion-interior.svg" target="_blank" rel="noopener">Plano de organización</a></nav>')
    template=template.replace('Componentes reales, retención axial de tubos, temperatura, vaso y transductor por comprobar.', 'Tres peines bajo el suelo para organizar mazos y tubos; tapas abiertas únicamente con el peine retirado en banco. Conexiones, componentes reales, retención axial de tubos, temperatura, vaso y transductor por comprobar.')
(OUT / 'visor-vitrina.html').write_text(template)
print('Vistas y visor local exportados')
