"""Use the existing offline WebGL viewer to compare P1 solids with M12 meshes."""
import base64
import csv
import json
import numpy as np
import trimesh
from proyecto import ROOT, read


def prepare(active, config):
    out = ROOT / config['salida']
    catalog = read(out / 'catalogo.json')
    source = read(ROOT / active['mecanica']['catalogo'])
    geometry = []
    for n, entry in zip(config['boquillas'], catalog['piezas']):
        new = trimesh.load_mesh(out / entry['stl'])
        ref = trimesh.load_mesh(ROOT / active['mecanica']['salida'] / '3d' / (n['id'] + '.stl'))
        transform = next(i['stl_a_mundo_mm'] for i in source['instancias'] if i['id'] == n['id'])
        ref.apply_transform(transform)
        ref.apply_translation(-np.array(n['centro_entrada_mm']))
        half = trimesh.creation.box(extents=[100, 50, 100])
        half.apply_translation([0, 25, 20])
        cut = trimesh.boolean.intersection([new, half], engine='manifold')
        for name, mesh, color in [(n['ramal'], new, [.12, .57, .66, 1]),
                                  ('ref_' + n['ramal'], ref, [.85, .53, .13, .28]),
                                  ('cut_' + n['ramal'], cut, [.12, .57, .66, 1])]:
            positions = mesh.triangles.reshape(-1, 3).astype('<f4')
            normals = np.repeat(mesh.face_normals, 3, axis=0).astype('<f4')
            geometry.append(dict(name=name, color=color, count=len(positions),
                                 buf=base64.b64encode(np.column_stack((positions, normals)).astype('<f4').tobytes()).decode()))
    html = (ROOT / 'cad/visor_vitrina.html').read_text()
    html = html.replace('__GEOMETRY__', json.dumps(geometry, separators=(',', ':')))
    html = html.replace('C2-D1', config['revision']).replace('Vitrina completa', 'Boquillas paramétricas')
    html = html.replace('660 × 432 × 260 mm · Diseño digital para el Huracán Performante 1:18',
                        'Referencia M12 · Sólidos editables · Cinco salidas simultáneas')
    start, end = html.index('<nav>'), html.index('</nav>') + len('</nav>')
    choices = ''.join(f'<option value="{n["ramal"]}">{n["ramal"]} · Ø{d:g} mm</option>'
                      for n, d in zip(config['boquillas'], config['parametros']['colas_mm']))
    html = html[:start] + ('<nav><label>Boquilla <select id="nozzle">' + choices + '</select></label>'
        '<label>Vista <select id="mode"><option value="candidate">Nuevo sólido</option>'
        '<option value="cut">Corte interior</option><option value="compare">Comparar con M12</option>'
        '<option value="reference">Referencia M12</option></select></label>'
        '<button id="reset" type="button">Vista inicial</button><input id="glass" type="checkbox" hidden></nav>') + html[end:]
    html = html.replace('s=zoom/450,aspect=canvas.width/canvas.height;',
                        'aspect=canvas.width/canvas.height,s=zoom/25*Math.min(1,aspect*.92);')
    html = html.replace('center=[330,216,125]', 'center=[6,0,19]')
    start, end = html.index('const visible='), html.index('function draw(')
    html = html[:start] + """const selected=document.getElementById('nozzle').value;
const visible=objects.filter(o=>mode==='cut'?o.name==='cut_'+selected:mode==='reference'?o.name==='ref_'+selected:mode==='compare'?(o.name===selected||o.name==='ref_'+selected):o.name===selected);
""" + html[end:]
    start = html.index('document.getElementById(\'status\').textContent=mode===')
    end = html.index(';}', start)
    html = html[:start] + "document.getElementById('status').textContent=mode==='compare'?'Azul: sólido paramétrico. Ámbar: malla M12 de referencia. Arrastra para girar.':'Arrastra para girar y usa la rueda para acercarte. Candidato sin integración ni ensayo físico.'" + html[end:]
    html = html.replace("document.getElementById('mode').addEventListener('change',view);",
                        "document.getElementById('nozzle').addEventListener('change',view);document.getElementById('mode').addEventListener('change',view);")
    start, end = html.index('<p class="small">'), html.index('</main>')
    report = read(out / 'verificacion-cad.json')
    rows = ''.join(f'<tr><td>{n["ramal"]}</td><td>{d:g}</td><td>{r["diferencia_simetrica_porcentaje"]:.2f} %</td>'
                   f'<td><a href="{n["id"]}.step">STEP</a> · <a href="{n["id"]}.stl">STL</a></td></tr>'
                   for n, d, r in zip(config['boquillas'], config['parametros']['colas_mm'], report['boquillas']))
    html = html[:start] + ('<p class="small">El codo ahora es circular analítico. Los diámetros de cola y el cálculo '
        'leen la misma configuración. La comparación cuantifica volumen añadido y retirado; no acredita encaje físico.</p>'
        '<div class="scroll"><table><thead><tr><th>Salida</th><th>Interior · mm</th><th>Diferencia con M12</th><th>Archivos</th></tr></thead><tbody>'
        + rows + '</tbody></table></div><p><a href="LEEME.md">Guía</a> · <a href="comparacion-aire.json">Cálculo de aire seco</a> · '
        '<a href="verificacion-cad.json">Comprobaciones</a></p><p>Sin montaje integrado, aerosol simulado ni fabricación liberada.</p>') + html[end:]
    html = html.replace('</style>', 'nav select{max-width:100%}.scroll{overflow:auto}table{width:100%;border-collapse:collapse}td,th{text-align:left;padding:10px;border-bottom:1px solid #ccd4dc}</style>')
    (out / 'visor-boquillas.html').write_text(html)
    with (out / 'boquillas.csv').open('w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['ramal', 'interior_cola_mm', 'longitud_cola_mm', 'step', 'stl', 'estado'])
        for n, entry in zip(config['boquillas'], catalog['piezas']):
            writer.writerow([n['ramal'], entry['interior_cola_mm'], config['parametros']['longitud_cola_mm'],
                             entry['step'], entry['stl'], 'Candidato digital P1'])
    (out / 'LEEME.md').write_text((ROOT / 'docs/31-flujo-codex-y-cad-parametrico.md').read_text())
