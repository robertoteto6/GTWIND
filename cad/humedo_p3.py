"""Independent P3 geometric study. No water simulation or printable new parts."""
import base64
import copy
import html
import json
import math

import numpy as np
import trimesh

from proyecto import ROOT, dump, read, sha
from recorridos_c3 import fillet_path


def assembly(active):
    scene = trimesh.load(ROOT / active['mecanica']['salida'] / '3d/vitrina-ensamblada.glb', force='scene')
    meshes = {}
    for name in scene.graph.nodes_geometry:
        matrix, geometry = scene.graph[name]
        mesh = scene.geometry[geometry].copy()
        mesh.apply_transform(matrix)
        # glTF is metres; all computations and embedded viewer geometry use mm.
        mesh.apply_scale(1000)
        meshes[name] = mesh
    if not {'campana_deposito', 'bandeja_deposito', 'ref_deposito'} <= meshes.keys():
        raise ValueError('Referencias húmedas M12 ausentes')
    return meshes


def ports(config):
    g, e = config['geometria'], config['entrada']
    axis = np.asarray(e['ambiente_mm']) - e['camara_mm']
    length = np.linalg.norm(axis)
    if abs(length - e['longitud_recta_mm']) > 1e-8:
        raise ValueError('Longitud de entrada divergente')
    specs = [dict(id='entrada_aire', nombre='Entrada de aire Ø4', diametro_mm=e['interior_mm'],
                  longitud_mm=float(length), origen_mm=e['camara_mm'], direccion=(axis / length).tolist()),
             dict(id='salida_lateral', nombre='Salida común de aerosol', **g['aporte_m9']['cortes'][0]),
             dict(id='paso_seco', nombre='Paso seco T5', **g['aporte_m10']['corte']),
             dict(id='transductor', nombre='Paso de cable del transductor', **g['aporte_m11']['corte'])]
    for spec in specs:
        direction = np.asarray(spec.get('direccion', [0, 0, 1]), dtype=float)
        direction /= np.linalg.norm(direction)
        start = np.asarray(spec['origen_mm'], dtype=float)
        end = start + direction * spec['longitud_mm']
        radius_z = spec['diametro_mm'] / 2 * math.sqrt(max(0., 1 - direction[2] ** 2))
        spec.update(direccion=direction.tolist(), extremo_mm=end.tolist(),
                    intervalo_z_mm=[float(min(start[2], end[2]) - radius_z),
                                    float(max(start[2], end[2]) + radius_z)],
                    procedencia='Cota nominal M12; proyección del conducto o perforación, con prolongaciones de corte en los pasos verticales')
    return specs


def compare_level(z, port):
    if isinstance(z, bool) or not isinstance(z, (int, float)) or not math.isfinite(z):
        raise ValueError('Plano de estudio no finito')
    low, high = port['intervalo_z_mm']
    if math.isclose(z, low, abs_tol=1e-8, rel_tol=0):
        relation = 'en_borde_inferior'
    elif math.isclose(z, high, abs_tol=1e-8, rel_tol=0):
        relation = 'en_borde_superior'
    elif z < low:
        relation = 'por_debajo'
    elif z > high:
        relation = 'por_encima'
    else:
        relation = 'interseca_intervalo_z'
    return dict(puerto=port['id'], plano_z_mm=z, distancia_borde_inferior_mm=low - z,
                relacion=relation, contacto_agua_validado=False)


def condensate(config, active):
    routes = [r for r in read(ROOT / 'data/c3-integracion.json')['rutas'] if r['tipo'] == 'tubo']
    expected = {'COMUN', *[f'T{i}' for i in range(1, 6)]}
    if {r['id'] for r in routes} != expected or len(routes) != 6:
        raise ValueError('Se requieren seis rutas de niebla M12')
    old = read(ROOT / active['mecanica']['salida'] / 'inspeccion-condensado.json')
    if old['revision'] != active['mecanica']['revision']:
        raise ValueError('Inspección de condensado de otra revisión')
    old_by_id = {r['id']: r for r in old['rutas']}
    if set(old_by_id) != expected:
        raise ValueError('Inspección de condensado incompleta')
    result = []
    for r in sorted(routes, key=lambda r: (r['id'] == 'COMUN', r['id'])):
        points = np.asarray(r['puntos_mm'])
        samples, _, curve = fillet_path(points, r['radio_objetivo_mm'])
        low = float(samples[:, 2].min())
        old_route = old_by_id[r['id']]
        if (not np.allclose(points[0], old_route['punto_servicio_inicial_mm'])
                or not np.allclose(points[-1], old_route['punto_servicio_final_mm'])
                or not math.isclose(float(points[:, 2].min()), old_route['z_minimo_eje_mm'], abs_tol=1e-8)):
            raise ValueError('Inspección histórica divergente: ' + r['id'])
        dz = np.diff(samples[:, 2])
        result.append(dict(id=r['id'], tipo='Resultado geométrico nominal; no agua medida',
            z_minimo_eje_mm=low, puntos_bajos_eje_mm=samples[np.isclose(samples[:, 2], low, atol=1e-6)].tolist(),
            punto_servicio_inicial_mm=points[0].tolist(), punto_servicio_final_mm=points[-1].tolist(),
            desnivel_minimo_a_extremos_mm=[float(points[0, 2] - low), float(points[-1, 2] - low)],
            descenso_nominal_hacia_inicio=bool(np.all(dz >= -1e-8)),
            descenso_nominal_hacia_final=bool(np.all(dz <= 1e-8)),
            paso_muestreo_maximo_mm=curve['paso_maximo_muestreo_mm'],
            accesos=['Campana / conexión común', 'Cartucho de entrada del distribuidor'] if r['id'] == 'COMUN'
                else [f'Cartucho {r["id"]} del distribuidor', f'Boquilla {r["id"]} desmontable'],
            procedimiento='Sin tensión y con módulos accesibles; desconectar y vaciar/limpiar en banco. Secuencia inicial de desconexión pendiente.',
            comba_medida_mm=config['medidas']['comba_maxima_tubo_mm'],
            acumulacion_real_por_ruta_ml=None, drenaje_instalado=False,
            vaciado_instalado_validado=False, mantenimiento_fisico_validado=False))
    return result


def analyze(active, config):
    meshes = assembly(active)
    vessel = meshes['ref_deposito']
    bounds = vessel.bounds
    specs = ports(config)
    z = config['parametros']['plano_estudio_z_mm']
    if not bounds[0, 2] <= z <= bounds[1, 2]:
        raise ValueError('Plano fuera de la envolvente exterior nominal del vaso')
    measures = copy.deepcopy(config['medidas'])
    required = [dict(campo=n, valor=v, estado='pendiente' if v is None else 'aportado; sin validación física')
                for n, v in measures.items()]
    reference = read(ROOT / 'data/atomizador-seeed-p3.json')
    return dict(revision=config['revision'], referencia=config['referencia'],
        datos_nominales=dict(vaso_limites_mundo_mm=bounds.tolist(),
            vaso_dimensiones_mm=vessel.extents.tolist(), envolvente_glb_m=(bounds / 1000).tolist(),
            rango_planos_estudio_mm=bounds[:, 2].tolist(), rango_operativo_llenado_mm=None,
            puertos=specs, capacidad_util_ml=None,
            nota='Vaso exterior de reserva; no contiene dimensiones interiores, borde/pico reales ni nivel operativo.'),
        supuestos=dict(plano_estudio_z_mm=z, plano_representa_agua_real=False,
            orientacion='Gravedad paralela a -Z para comparar cotas; sin inclinación ni vuelco simulado',
            rutas='Recorridos nominales rígidos con curvas; no representan comba instalada'),
        medidas=measures, resultados_calculados=dict(comparacion_puertos=[compare_level(z, p) for p in specs],
            escenarios_umbral_entrada=[compare_level(v, specs[0]) for v in (74.9, 75., 75.1)],
            condensado=condensate(config, active)),
        interfaz_atomizador=dict(fabricante=reference, cotas_necesarias=required,
            soporte_definido=False, deflector_definido=False, sellado_validado=False,
            atajo_entrada_salida_evaluado=False,
            estado='Pendiente de dimensiones, posición y nivel operativo para definir soporte y deflector'),
        completitud_fisica='pendiente', aerosol_simulado=False,
        sustituye_montaje=False, fabricacion_liberada=False, niebla='OFF', ensayos_fisicos=0)


def verify_report(report):
    nominal = report['datos_nominales']
    if not np.allclose(np.array(nominal['envolvente_glb_m']) * 1000,
                       nominal['vaso_limites_mundo_mm'], atol=1e-8):
        raise ValueError('Conversión GLB m → mm divergente')
    specs = nominal['puertos']
    if len(specs) != 4 or specs[0]['intervalo_z_mm'] != [75., 79.]:
        raise ValueError('Puertos o umbral de entrada M12 divergentes')
    scenarios = report['resultados_calculados']['escenarios_umbral_entrada']
    if [s['relacion'] for s in scenarios] != ['por_debajo', 'en_borde_inferior', 'interseca_intervalo_z']:
        raise ValueError('Comparación de planos divergente')
    if len(report['resultados_calculados']['condensado']) != 6:
        raise ValueError('Condensado incompleto')
    if nominal['capacidad_util_ml'] is not None or nominal['rango_operativo_llenado_mm'] is not None:
        raise ValueError('P3 no determina capacidad ni rango operativo')
    return dict(revision=report['revision'], comprobaciones_superadas=True, puertos=4, rutas=6,
        conversion_mm_m=True, escenarios_umbral_entrada=3, completitud_fisica='pendiente',
        encaje_fisico_validado=False, fabricacion_liberada=False, niebla='OFF')


def generate(active, config):
    out = ROOT / config['salida']
    out.mkdir(parents=True, exist_ok=True)
    dump(out / 'parametros-resueltos.json', config)
    report = analyze(active, config)
    checked = verify_report(report)
    dump(out / 'analisis-humedo.json', report)
    dump(out / 'verificacion-estudio.json', checked)
    write_guide(out, report)
    prepare(active, config, report)
    return checked


def write_guide(out, report):
    body = (ROOT / 'docs/33-modulo-humedo-c3-p3.md').read_text()
    body += '\n## Resultados de esta ejecución\n\n'
    for p in report['datos_nominales']['puertos']:
        body += f'- {p["nombre"]}: proyección Z={p["intervalo_z_mm"][0]:g}–{p["intervalo_z_mm"][1]:g} mm.\n'
    body += '\n| Ruta | Mínimo del eje · mm | Desnivel a inicio/final · mm |\n| --- | ---: | --- |\n'
    for r in report['resultados_calculados']['condensado']:
        a, b = r['desnivel_minimo_a_extremos_mm']
        body += f'| {r["id"]} | {r["z_minimo_eje_mm"]:g} | {a:g} / {b:g} |\n'
    body += '\nEstas cotas nominales no predicen volumen de agua, salpicaduras ni vaciado real.\n'
    (out / 'LEEME.md').write_text(body)


def prepare(active, config, report):
    meshes = assembly(active)
    hood = meshes['campana_deposito']
    clip = trimesh.creation.box(extents=[140, 150, 120])
    clip.apply_translation([120, 200, 60])  # X >= 50, keeps port side and opens hood.
    cut = trimesh.boolean.intersection([hood, clip], engine='manifold')
    geometries = []
    def add(name, mesh, color):
        positions = mesh.triangles.reshape(-1, 3).astype('<f4')
        normals = np.repeat(mesh.face_normals, 3, axis=0).astype('<f4')
        geometries.append(dict(name=name, color=color, count=len(positions),
            buf=base64.b64encode(np.column_stack((positions, normals)).astype('<f4').tobytes()).decode()))
    add('hood', hood, [.12, .57, .66, 1])
    add('cut', cut, [.12, .57, .66, 1])
    add('tray', meshes['bandeja_deposito'], [.3, .34, .38, 1])
    add('vessel', meshes['ref_deposito'], [.82, .55, .16, .2])
    specs = report['datos_nominales']['puertos']
    for p in specs:
        mesh = trimesh.creation.cylinder(radius=p['diametro_mm'] / 2, height=p['longitud_mm'], sections=32)
        mesh.apply_translation([0, 0, p['longitud_mm'] / 2])
        mesh.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], p['direccion']))
        mesh.apply_translation(p['origen_mm'])
        add('port_' + p['id'], mesh, [.86, .19, .27, 1])
    plane = trimesh.Trimesh(vertices=[[30,133,0],[114,133,0],[114,240,0],[30,240,0]],
                            faces=[[0,1,2],[0,2,3]], process=False)
    add('level', plane, [.16, .35, .94, .5])
    for r in report['resultados_calculados']['condensado']:
        name = 'ref_recorrido_' + r['id']
        if name not in meshes:
            raise ValueError('Referencia de ruta ausente: ' + r['id'])
        add('route_' + r['id'], meshes[name], [.25, .47, .66, .5])
        # Sparse markers at low locations; these are axis markers, not liquid.
        points = r['puntos_bajos_eje_mm']
        for i in sorted({0, len(points)//2, len(points)-1}):
            marker = trimesh.creation.icosphere(subdivisions=1, radius=2)
            marker.apply_translation(points[i])
            add('low_' + r['id'], marker, [.86, .19, .27, 1])
    data = dict(puertos=specs, medidas=report['medidas'],
                nivel_inicial_mm=config['parametros']['plano_estudio_z_mm'],
                rango_planos_mm=report['datos_nominales']['rango_planos_estudio_mm'])
    page = (ROOT / 'cad/visor_humedo_p3.html').read_text()
    renderer = (ROOT / 'cad/visor_vitrina.html').read_text().split('<script>')[1].split('</script>')[0]
    renderer = renderer.replace('__GEOMETRY__', json.dumps(geometries, separators=(',', ':')))
    renderer = renderer.replace('uniform mat4 m;', 'uniform mat4 m;uniform float dz;')
    renderer = renderer.replace('m*vec4(p,1.0)', 'm*vec4(p+vec3(0.0,0.0,dz),1.0)')
    renderer = renderer.replace("const p=gl.getAttribLocation", "const shift=gl.getUniformLocation(program,'dz');const p=gl.getAttribLocation")
    renderer = renderer.replace('s=zoom/450,aspect=canvas.width/canvas.height;',
        "aspect=canvas.width/canvas.height,routeMode=document.getElementById('mode').value==='routes',s=zoom/(routeMode?130:100)*Math.min(1,aspect*.92);")
    renderer = renderer.replace('center=[330,216,125]', 'center=routeMode?[90,125,65]:[75,187,47]')
    a, b = renderer.index('const visible='), renderer.index('function draw(')
    renderer = renderer[:a] + """const port=document.getElementById('port').value;
const visible=objects.filter(o=>{
 if(o.name.startsWith('port_'))return port==='all'||o.name==='port_'+port;
 if(mode==='routes')return /^(route_|low_|hood|tray|vessel)/.test(o.name);
 return ['tray','vessel','level',mode==='cut'?'cut':'hood'].includes(o.name);
});
""" + renderer[b:]
    renderer = renderer.replace('function draw(o,alpha){', "function draw(o,alpha){gl.uniform1f(shift,o.name==='level'?Number(document.getElementById('level').value):0);")
    a = renderer.index("document.getElementById('status').textContent=mode===")
    b = renderer.index(';}', a)
    renderer = renderer[:a] + 'updateLevel()' + renderer[b:]
    renderer = renderer.replace("window.addEventListener('resize',view);view();",
        "document.getElementById('level').addEventListener('input',view);document.getElementById('port').addEventListener('change',view);window.addEventListener('resize',view);view();")
    low, high = data['rango_planos_mm']
    # Round only the UI limits; compute and report the full nominal values.
    page = page.replace('__MIN__', f'{low:.6f}').replace('__MAX__', f'{high:.6f}')
    page = page.replace('__INITIAL__', str(data['nivel_inicial_mm']))
    page = page.replace('__DATA__', json.dumps(data, ensure_ascii=False))
    page = page.replace('__RENDERER__', renderer)
    route_rows = ''.join(f'<tr><td>{r["id"]}</td><td>{r["z_minimo_eje_mm"]:g}</td><td>{html.escape(" · ".join(r["accesos"]))}</td></tr>'
                         for r in report['resultados_calculados']['condensado'])
    page = page.replace('__ROUTES__', route_rows)
    measures = ''.join(f'<li>{html.escape(n.replace("_", " "))}: {"pendiente" if v is None else html.escape(str(v))}</li>'
                       for n, v in report['medidas'].items())
    page = page.replace('__MEASURES__', measures)
    (ROOT / config['salida'] / 'visor-humedo.html').write_text(page)
    dump(ROOT / config['salida'] / 'catalogo.json', dict(revision=config['revision'],
        tipo='Visualización de referencias nominales; sin nuevas piezas',
        fuentes=config['fuentes'], artefactos=[dict(ruta=n, sha256=sha(ROOT / config['salida'] / n))
        for n in ('analisis-humedo.json', 'visor-humedo.html', 'LEEME.md')], fabricacion_liberada=False))
