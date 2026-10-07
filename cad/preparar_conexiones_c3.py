"""Prepare a self-contained offline viewer and a bounded hydraulic comparison."""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from preparar_recorridos_c3 import viewer
from analizar_reparto_c3 import resistencia, red

ROOT = Path(__file__).resolve().parents[1]


def meshes(path):
    scene = trimesh.load(path, force='scene'); world = {}
    for n in scene.graph.nodes_geometry:
        t, g = scene.graph[n]; v = scene.geometry[g].copy(); v.apply_transform(t); v.apply_scale(1000)
        world[n] = v
    return world


def main():
    c = json.loads((ROOT / 'data/c3-conexiones.json').read_text()); out = ROOT / c['salida']
    check = json.loads((out / 'verificacion-conexiones.json').read_text())
    assert check['pruebas_superadas']
    module = meshes(out / '3d/modulo-conexiones.glb')
    context = meshes(ROOT / c['fuente_geometria'] / '3d/vitrina-ensamblada.glb')
    context = {n: v for n, v in context.items() if not n.startswith(tuple(check['contexto_excluido']))}
    viewer(out, {'rutas': []}, {**context, **module}, [])
    html = (out / 'visor-recorridos.html').read_text()
    html = html.replace('C3-R1 sobre M8', 'C3-N2 · Interfaces desmontables')
    html = html.replace('Recorridos de cables y tubos', 'Distribuidor con cartuchos extraíbles')
    html = html.replace('GTWIND · Distribuidor con cartuchos extraíbles C3-N2 · Interfaces desmontables',
                        'GTWIND · C3-N2 · Distribuidor desmontable')
    html = html.replace('400 × 240 × 210 mm · Diseño digital para el Huracán Performante 1:18',
                        'Módulo: 70 × 72 × 20,5 mm · Vitrina de referencia: 40 × 24 × 21 cm · Huracán Performante 1:18')
    a = html.index('<nav>'); b = html.index('</nav>', a) + 6
    html = html[:a] + '''<nav><label>Vista <select id="mode"><option value="module">Módulo candidato</option><option value="context">Espacio en la vitrina</option></select></label>
    <button id="reset" type="button">Vista inicial</button>
    <label><input type="checkbox" id="lid">Mostrar tapa</label>
    <label><input type="checkbox" id="retainers" checked>Mostrar retenedores</label>
    <label><input type="checkbox" id="cartridges" checked>Mostrar cartuchos</label>
    <label><input type="checkbox" id="gaskets" checked>Mostrar juntas</label>
    <input type="checkbox" id="glass" hidden><select id="route" hidden><option value="all">Todos</option></select></nav>''' + html[b:]
    a = html.index('<p class="small">'); b = html.index('<div id="details"></div>', a) + len('<div id="details"></div>')
    html = html[:a] + '''<p class="small">Candidato independiente sobre M9: seis conexiones extraíbles para tubos nominales 6/4 mm. La placa captura las bridas rígidas; el agarre del tubo flexible y el sellado siguen pendientes. La vista de la vitrina comprueba espacio retirando el distribuidor y los seis tubos M9 anteriores; conserva los recorridos LED. Faltan anclajes y recorridos nuevos.</p>
    <p><a href="LEEME.md">Guía y alcance</a> · <a href="verificacion-conexiones.json">Comprobaciones</a> · <a href="3d/modulo-conexiones.glb">Modelo 3D</a></p><div id="details"></div>''' + html[b:]
    a = html.index("const selected=document.getElementById('route').value;")
    b = html.index('function draw', a)
    html = html[:a] + '''const selected=document.getElementById('route').value;
    function isModule(o){return /^(n2_|ref_n2_|ref_fijacion_n2_)/.test(o.name);}
    const visible=objects.filter(o=>{
      if(!isModule(o))return mode==='context'&&!o.name.startsWith('ref_panel')&&o.name!=='ref_coche_reserva';
      if(!document.getElementById('lid').checked&&/^(n2_tapa|ref_fijacion_n2_tapa_)/.test(o.name))return false;
      if(!document.getElementById('retainers').checked&&/^(n2_reten_|ref_fijacion_n2_reten_)/.test(o.name))return false;
      if(!document.getElementById('cartridges').checked&&o.name.startsWith('n2_cartucho_'))return false;
      if(!document.getElementById('gaskets').checked&&o.name.startsWith('ref_n2_junta'))return false;
      return true;
    });
    function ghost(o){return !isModule(o);}
    ''' + html[b:]
    html = html.replace('center=[200,120,100]', "center=mode==='context'?[200,120,100]:[79,111,64]")
    html = html.replace('s=zoom/235*Math.min(1,aspect*.92)', "s=zoom/(mode==='context'?235:55)*Math.min(1,aspect*.92)")
    html = html.replace("const mode=document.getElementById('mode').value,glass=document.getElementById('glass').checked;",
                        "const glass=document.getElementById('glass').checked;")
    html = html.replace('function view(){', "function view(){const mode=document.getElementById('mode').value;")
    html = html.replace('Arrastra para girar; usa la rueda para acercarte. Rojo: interferencias detectadas; verde: envolvente nominal libre.',
                        'Arrastra para girar y usa la rueda para acercarte. Cartuchos azules; juntas doradas. Diseño candidato, sin pruebas físicas.')
    a = html.index('const routeResults='); b = html.index('\nconst geometry=', a)
    functions = '''function routeDetails(){return '<p><strong>Primera versión: cinco boquillas juntas.</strong> Cada salida tiene una conexión sustituible. El paso del cartucho es 4 mm y se reduce a 3,2 mm en los 8 mm de la espiga.</p><div style="overflow:auto"><table><thead><tr><th>Componente</th><th>Cantidad</th><th>Función</th></tr></thead><tbody><tr><td>Cuerpo y tapa</td><td>2</td><td>Cámara compartida accesible para inspección</td></tr><tr><td>Cartuchos</td><td>6</td><td>Una alimentación y cinco salidas con brida</td></tr><tr><td>Retenedores</td><td>2</td><td>Capturan las bridas; desmontables con tornillos</td></tr><tr><td>Juntas nominales</td><td>7</td><td>Seis caras de puerto y una tapa; material y sellado pendientes</td></tr></tbody></table></div>';}
    '''
    html = html[:a] + functions + html[b:]
    html = html.replace("window.addEventListener('resize',view);view();", "for(const id of ['lid','retainers','cartridges','gaskets'])document.getElementById(id).addEventListener('change',view);window.addEventListener('resize',view);view();")
    html = html.replace('table{min-width:720px}', 'table{min-width:520px}')
    (out / 'visor-conexiones.html').write_text(html); (out / 'visor-recorridos.html').unlink()

    # Bounds only: retain M9 route lengths to isolate bore/connector effects.
    # New paths are required; these numbers are not a prediction of N2 installed.
    n1 = json.loads((ROOT / 'outputs/c3-reparto-20261006/analisis-reparto.json').read_text())
    for e in n1['fuentes_locales']:
        assert hashlib.sha256((ROOT / e['ruta']).read_bytes()).hexdigest() == e['sha256']
    mu = n1['aire_supuesto']['viscosidad_pa_s']; rho = n1['aire_supuesto']['densidad_kg_m3']
    lengths = {r['id']: r['longitud_mm'] for r in n1['rutas']}
    barbr = resistencia(8, 3.2, mu) + resistencia(13, 4, mu)
    # Five paths from the insertion end to the shared cavity. The inlet
    # bore is 8 mm rather than 10 mm; the open chamber has no loss model.
    rc = resistencia(lengths['COMUN'], 4, mu) + barbr + resistencia(8, 4.4, mu)
    scenarios = []
    for tip_length in (20, 33.56637061435917, 45):
        rs = [resistencia(lengths[f'T{i}']-tip_length, 4, mu) + resistencia(tip_length, 2, mu)
              + barbr + resistencia(10, 4.4, mu) for i in range(1, 6)]
        unit = red(rc, rs, 1); qmin = .3 * np.pi * (.002 ** 2)/4
        dp = qmin / min(unit['caudales_m3_s']); solved = red(rc, rs, dp)
        scenarios.append(dict(longitud_punta_supuesta_mm=tip_length, presion_tubos_y_cartuchos_pa=dp,
                              ratio_max_min=max(rs)/min(rs), aire_total_l_min=solved['caudal_comun_m3_s']*60000,
                              velocidades_punta_m_s=[q/(np.pi*(.002**2)/4) for q in solved['caudales_m3_s']]))
    hydraulic = dict(revision=c['revision'], referencia_longitudes='M9, no son rutas N2',
                     geometria_n2_integrada=False, velocidad_minima_supuesta_m_s=.3,
                     pasos_cartucho_mm=[4, 3.2], escenarios=scenarios,
                     fuente_n1_sha256=hashlib.sha256((ROOT / 'outputs/c3-reparto-20261006/analisis-reparto.json').read_bytes()).hexdigest(),
                     radio_curva_nozzle_certificado=False, aerosol_simulado=False,
                     presion_disponible_medida_pa=None, ensayos_fisicos=0,
                     excluye=['Entrada de aire al depósito', 'Pérdida de cámara común', 'Codos y expansiones/contracciones',
                              'Adaptador de punta', 'Rutas nuevas y longitudes de servicio', 'Gotas y fugas'])
    (out / 'comparacion-pasos.json').write_text(json.dumps(hydraulic, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'revision':c['revision'],'visor':'visor-conexiones.html','presion_comparacion_20mm_pa':scenarios[0]['presion_tubos_y_cartuchos_pa']},ensure_ascii=False))


if __name__ == '__main__':
    main()
