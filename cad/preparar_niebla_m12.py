"""Offline M12 inspection, actual 30 mm inlet budget and condensate locations."""
import base64
import copy
import csv
import json
from pathlib import Path

import numpy as np
import trimesh

from generar_niebla_m12 import ROOT, dump, sha, box
from analizar_niebla_n3 import red_actual, objetivo


def main():
    c = json.loads((ROOT / 'data/c3-niebla-cad.json').read_text())
    out = ROOT / c['salida']
    report = json.loads((out / 'verificacion-montaje.json').read_text())
    assert report['pruebas_digitales_superadas']
    cat = json.loads((out / 'catalogo.json').read_text())
    n3 = json.loads((ROOT / 'outputs/c3-niebla-20261007/analisis-niebla.json').read_text())
    cfg3 = json.loads((ROOT / 'data/c3-niebla-n3.json').read_text())
    hydraulic_cfg = copy.deepcopy(cfg3)
    hydraulic_cfg['entrada_aire_candidata']['longitud_mm'] = c['entrada']['longitud_recta_mm']
    scenarios = []
    for ks in cfg3['sensibilidades_locales']:
        network = red_actual(n3['rutas'], hydraulic_cfg, ks, c['colas_mm'], 4)
        scenarios.append(dict(perdidas=ks['id'], objetivo=objetivo(network, n3['rutas'], hydraulic_cfg)))
    hydraulic = dict(revision=c['revision'], estudio=c['estudio'], fuentes=c['fuentes'],
                     fuente_catalogo=dict(ruta=str((out / 'catalogo.json').relative_to(ROOT)), sha256=sha(out / 'catalogo.json')),
                     longitud_entrada_mm=30, interior_entrada_mm=4, colas_mm=c['colas_mm'],
                     escenarios=scenarios, presion_disponible_medida_pa=None, aerosol_simulado=False,
                     perdidas_locales_calibradas=False, contracciones_cola_calibradas=False,
                     camara_humeda_resuelta=False, fabricacion_liberada=False, ensayos_fisicos=0)
    dump(out / 'comparacion-aire.json', hydraulic)
    with (out / 'boquillas.csv').open('w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['ramal', 'pieza', 'interior_cola_mm', 'longitud_cola_mm', 'interior_codo_mm', 'estado'])
        for n, d in zip(cat['boquillas_desmontables'], c['colas_mm']):
            w.writerow([n['ramal'], n['id'] + '.stl', d, 13, 2, 'Candidato digital; diámetro real sin medir'])
    for filename, fields, rows in [('piezas.csv', ['archivo', 'cantidad', 'grupo', 'sha256'], cat['piezas']),
                                    ('fijaciones.csv', ['id', 'grupo', 'longitud_mm', 'cabeza'], cat['fijaciones'])]:
        with (out / filename).open('w', newline='') as f:
            w = csv.DictWriter(f, fields, extrasaction='ignore')
            w.writeheader()
            w.writerows(rows)
    # Fixed rigid-route low locations, not a forecast of flexible-tube sag
    # or a claim that water drains back through an uphill nozzle circuit.
    m10 = json.loads((ROOT / 'data/c3-integracion.json').read_text())
    low = []
    for r in m10['rutas']:
        if r['tipo'] != 'tubo':
            continue
        points = np.array(r['puntos_mm'])
        zmin = float(points[:, 2].min())
        low.append(dict(id=r['id'], z_minimo_eje_mm=zmin,
                        vertices_bajos_mm=points[np.isclose(points[:, 2], zmin)].tolist(),
                        punto_servicio_inicial_mm=points[0].tolist(), punto_servicio_final_mm=points[-1].tolist(),
                        tubo_flexible_medido=False, drenaje_instalado=False))
    dump(out / 'inspeccion-condensado.json', dict(revision=c['revision'], rutas=low,
                                                nota='Inspeccionar tras ciclos. No instalar un drenaje abierto sin revisar fugas; el fondo de bandeja no vacía los tubos.'))
    # Separate revision-local empty records; never migrate real N3 readings.
    record = out / 'registro-ensayos.json'
    if not record.exists():
        trials = []
        for phase in ['aire_seco', 'niebla_camara_vacia', 'niebla_con_miniatura']:
            for repeat in range(1, 4):
                trials.append(dict(id=f'N4-{phase}-{repeat}', fase=phase, cinco_salidas_abiertas=True,
                                   revision_montada=None, cambios_montaje=None, instrumento=None, video=None,
                                   nivel_agua_cad_mm=None, presion_exterior_puntas_pa=None,
                                   reparto_caudal_l_min={f'T{i}': None for i in range(1, 6)},
                                   llegada_niebla_s={f'T{i}': None for i in range(1, 6)},
                                   tiempo_util_s=None, agua_en_entrada=None, agua_en_tubos=None, observaciones=None))
        dump(record, dict(revision=c['revision'], estudio=c['estudio'], fuentes_plan=hydraulic['fuentes'], ensayos=trials))
    scene = trimesh.load(out / '3d/vitrina-ensamblada.glb', force='scene')
    meshes = {}
    for n in scene.graph.nodes_geometry:
        t, g = scene.graph[n]
        v = scene.geometry[g].copy()
        v.apply_transform(t)
        v.apply_scale(1000)
        meshes[n] = v
    for n in cat['boquillas_desmontables']:
        yp = n['punta_mm'][1]
        v = trimesh.boolean.intersection([meshes[n['id']], box((500, 500, 300), (-100, yp, 0))], engine='manifold')
        v.visual.vertex_colors = [41, 148, 164, 255]
        meshes['corte_N4_' + n['ramal']] = v
    hood = trimesh.boolean.intersection([meshes['campana_deposito'], box((500, 500, 300), (90, 0, 0))], engine='manifold')
    hood.visual.vertex_colors = [62, 137, 178, 255]
    meshes['corte_N4_campana'] = hood
    geometry = []
    for n, v in meshes.items():
        positions = v.triangles.reshape(-1, 3).astype('<f4')
        normals = np.repeat(v.face_normals, 3, axis=0).astype('<f4')
        geometry.append(dict(name=n, color=(v.visual.vertex_colors[0] / 255).round(4).tolist(), count=len(positions),
                             buf=base64.b64encode(np.column_stack((positions, normals)).astype('<f4').tobytes()).decode()))
    html = (ROOT / 'cad/visor_vitrina.html').read_text()
    html = html.replace('__GEOMETRY__', json.dumps(geometry, separators=(',', ':')))
    html = html.replace('C2-D1', 'C3-M12 · N4').replace('Vitrina completa', 'Entrada de aire y boquillas')
    html = html.replace('660 × 432 × 260', '400 × 240 × 210')
    a, b = html.index('<nav>'), html.index('</nav>') + 6
    options = ''.join(f'<option value="{n["ramal"]}">{n["ramal"]} · Ø{d:.2f} mm</option>' for n, d in zip(cat['boquillas_desmontables'], c['colas_mm']))
    html = html[:a] + '''<nav><label>Vista <select id="mode"><option value="inlet">Entrada de aire · corte</option><option value="nozzles">Boquillas · corte</option><option value="all">Vitrina completa</option><option value="routes">Tubos y depósito</option></select></label>
    <label>Boquilla <select id="nozzle"><option value="all">Las cinco</option>''' + options + '''</select></label>
    <label><input type="checkbox" id="context" checked>Mostrar contexto</label><label><input type="checkbox" id="glass">Mostrar vidrio</label><button id="reset">Vista inicial</button></nav>''' + html[b:]
    a, b = html.index('<p class="small">'), html.index('</main>')
    reference = next(s['objetivo'] for s in scenarios if s['perdidas'] == 'K2')
    rows = ''.join(f'<tr><td>{n["ramal"]}</td><td>{d:.2f}</td><td>13</td><td>2</td></tr>' for n, d in zip(cat['boquillas_desmontables'], c['colas_mm']))
    html = html[:a] + f'''<p class="small">Corte de las mallas exportadas. Entrada trasera Ø4 × 30 mm; cinco salidas simultáneas. 91 piezas conservadas de M11; seis piezas revisadas, sin añadir tornillos. Diámetros candidatos y nivel de agua pendientes de comprobar.</p>
    <p><a href="LEEME.md">Guía</a> · <a href="verificacion-montaje.json">Comprobaciones</a> · <a href="3d/vitrina-ensamblada.glb">Modelo 3D</a> · <a href="boquillas.csv">Boquillas</a> · <a href="inspeccion-condensado.json">Inspección de tubos</a></p>
    <div class="scroll"><table><thead><tr><th>Salida</th><th>Interior cola · mm</th><th>Longitud cola · mm</th><th>Codo/salida · mm</th></tr></thead><tbody>{rows}</tbody></table></div>
    <p>Aire seco, caso sintético K2: {reference['presion_fuente_pa']:.3f} Pa para una salida mínima supuesta de 0,30 m/s; reparto {reference['ratio_max_min']:.3f}×. La presión disponible y la visibilidad de la niebla siguen sin medir.</p>''' + html[b:]
    html = html.replace("let angle=-0.9", "const nozzlePositions=" + json.dumps({n['ramal']: n['punta_mm'] for n in cat['boquillas_desmontables']}) + ";let angle=-0.9")
    html = html.replace('s=zoom/450,aspect=canvas.width/canvas.height;', "aspect=canvas.width/canvas.height,modeNow=document.getElementById('mode').value,choice=document.getElementById('nozzle').value,s=zoom/(modeNow==='inlet'?95:modeNow==='nozzles'?(choice==='all'?115:32):235)*Math.min(1,aspect*.92);")
    html = html.replace('center=[330,216,125]', "center=modeNow==='inlet'?[88,192,45]:modeNow==='nozzles'?(choice==='all'?[43,120,138]:[43,nozzlePositions[choice][1],nozzlePositions[choice][2]-16]):[200,120,100]")
    a, b = html.index('const visible='), html.index('function draw', html.index('const visible='))
    html = html[:a] + '''const context=document.getElementById('context').checked;
    function focus(o){if(mode==='inlet')return o.name==='corte_N4_campana'||o.name==='ref_entrada_aire_N4';
    if(mode==='nozzles')return o.name.startsWith('corte_N4_T')&&(choice==='all'||o.name==='corte_N4_'+choice);
    if(mode==='routes')return /^(ref_recorrido_(T[1-5]|COMUN)|campana_deposito|ref_entrada_aire_N4|n2_|boquilla_)/.test(o.name);return true;}
    const visible=objects.filter(o=>{if(!glass&&o.name.startsWith('ref_panel'))return false;
    if(mode==='all')return !o.name.startsWith('corte_N4_');if(focus(o))return true;
    if(o.name.startsWith('corte_N4_'))return false;
    if(mode==='inlet')return context&&/^(base_1_2|bandeja_deposito|ref_deposito)$/.test(o.name);
    if(mode==='nozzles')return false;
    return context&&!/^(suelo_camara_|ref_panel|ref_coche|ref_recorrido_)/.test(o.name);});
    function ghost(o){return mode!=='all'&&!focus(o);}
    ''' + html[b:]
    a = html.index('gl.depthMask(true);visible.filter')
    b = html.index('\ncanvas.addEventListener', a)
    html = html[:a] + '''gl.depthMask(true);visible.filter(o=>!ghost(o)&&o.color[3]>.99).forEach(o=>draw(o,1));
    gl.depthMask(false);visible.filter(o=>ghost(o)||o.color[3]<=.99).forEach(o=>draw(o,ghost(o)?.14:o.color[3]));gl.depthMask(true);
    document.getElementById('status').textContent=mode==='inlet'?'Entrada trasera integrada en la campana. Corte geométrico; nivel y salpicaduras pendientes.':mode==='nozzles'?'Colas candidatas de 13 mm; exterior y soporte conservados. Arrastra para inspeccionar el interior.':'Arrastra para girar; usa la rueda para acercarte. Diseño digital sin ensayo físico.';}
    ''' + html[b:]
    html = html.replace("window.addEventListener('resize',view);view();", "for(const id of ['nozzle','context'])document.getElementById(id).addEventListener('change',view);window.addEventListener('resize',view);view();")
    html = html.replace('</style>', 'nav label,nav select{min-width:0;max-width:100%}.scroll{overflow:auto}table{border-collapse:collapse;width:100%}th,td{text-align:left;padding:10px;border-bottom:1px solid #d2dae1}th{font-size:14px}</style>')
    (out / 'visor-vitrina.html').write_text(html)
    print(json.dumps(dict(revision=c['revision'], presion_K2_pa=reference['presion_fuente_pa'], visor='visor-vitrina.html')))


if __name__ == '__main__':
    main()
