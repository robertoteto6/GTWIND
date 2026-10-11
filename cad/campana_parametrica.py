"""P2: reconstruct the M12 hood as analytic solids and check installed interfaces.

Sources are Python + pinned JSON; the assembly used for checks remains M12.
"""
import base64
import json

import cadquery as cq
import numpy as np
import trimesh
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib

from proyecto import ROOT, dump, read, sha
from boquillas_parametricas import cylinder
from recorridos_c3 import envelope, fillet_path, intersections


def box(size, start):
    return cq.Solid.makeBox(*size, cq.Vector(*start))


def cyl(spec):
    return cylinder(spec['diametro_mm'], spec['longitud_mm'], spec['origen_mm'], spec.get('direccion', (0, 0, 1)))


def hood(config):
    g = config['geometria']
    solid = box(g['cuerpo']['dimensiones_mm'], g['cuerpo']['origen_mm']).cut(
        box(g['camara']['dimensiones_mm'], g['camara']['origen_mm']))
    for spec in g['pasos_iniciales']:
        solid = solid.cut(cyl(spec))
    seat = g['fijacion']
    for f in config['fijaciones']:
        origin, direction = np.array(f['origen_mm']), np.array(f['direccion'])
        void = cylinder(seat['exterior_asiento_mm'], seat['extension_superior_mm'],
                        origin - seat['extension_superior_mm'] * direction, direction)
        void = void.fuse(cq.Solid.makeCone(seat['exterior_asiento_mm'] / 2, seat['interior_mm'] / 2,
            seat['profundidad_asiento_mm'], cq.Vector(*origin), cq.Vector(*direction)),
            cylinder(seat['interior_mm'], f['longitud_mm'] + 2,
                     origin + seat['profundidad_asiento_mm'] * direction, direction))
        solid = solid.cut(void)
    m9 = g['aporte_m9']
    solid = solid.fuse(*[cyl(s) for s in m9['cilindros']], box(m9['caja']['dimensiones_mm'], m9['caja']['origen_mm']))
    for spec in m9['cortes']:
        solid = solid.cut(cyl(spec))
    solid = solid.fuse(*[cyl(s) for s in g['aporte_m10']['cilindros']]).cut(cyl(g['aporte_m10']['corte']))
    solid = solid.cut(cyl(g['aporte_m11']['corte']))
    e = config['entrada']
    a, b = np.array(e['camara_mm']), np.array(e['ambiente_mm'])
    length = float(np.linalg.norm(b - a))
    if abs(length - e['longitud_recta_mm']) > 1e-8:
        raise ValueError('Entrada M12: extremos y longitud divergentes')
    axis = (b - a) / length
    solid = solid.fuse(cylinder(e['exterior_mm'], length, a, axis)).cut(
        cylinder(e['interior_mm'], length + 3.2, a - 3.1 * axis, axis)).clean()
    if not solid.isValid() or len(solid.Solids()) != 1:
        raise ValueError('Campana P2 no válida o desconectada')
    return solid


def bounds(solid):
    # Ignore cached triangulation: tessellation may pad the ordinary bounding
    # box differently before and after STEP reload, despite identical surfaces.
    b = Bnd_Box()
    BRepBndLib.AddOptimal_s(solid.wrapped, b, False, False)
    xmin, ymin, zmin, xmax, ymax, zmax = b.Get()
    return np.array([[xmin, ymin, zmin], [xmax, ymax, zmax]])


def generate(active, config):
    out = ROOT / config['salida']
    out.mkdir(parents=True, exist_ok=True)
    dump(out / 'parametros-resueltos.json', config)
    solid = hood(config)
    # World-coordinate solids in mm; placement is explicit in the catalog.
    cq.exporters.export(solid, str(out / 'campana_deposito.step'))
    p = config['parametros']
    solid.exportStl(str(out / 'campana_deposito.stl'), tolerance=p['tolerancia_exportacion_mm'],
                    angularTolerance=p['tolerancia_angular_rad'], relative=False, ascii=False)
    mesh = trimesh.load_mesh(out / 'campana_deposito.stl')
    mesh.visual.vertex_colors = [34, 147, 169, 255]
    scene = trimesh.Scene(mesh.copy().apply_scale(.001))
    scene.metadata['units'] = 'm'
    scene.export(out / 'campana.glb')
    dump(out / 'catalogo.json', dict(revision=config['revision'], referencia=config['referencia'],
        pieza='campana_deposito', step='campana_deposito.step', stl='campana_deposito.stl', glb='campana.glb',
        sha256_step=sha(out / 'campana_deposito.step'), sha256_stl=sha(out / 'campana_deposito.stl'),
        sha256_glb=sha(out / 'campana.glb'), volumen_mm3=solid.Volume(), limites_mundo_mm=bounds(solid).tolist(),
        dimensiones_mm=np.diff(bounds(solid), axis=0)[0].tolist(),
        unidades_step='mm', unidades_stl='mm', unidades_glb='m', coordenadas='Mundo M12',
        sustituye_montaje=False, fabricacion_liberada=False))


def reference_assembly(active):
    source = ROOT / active['mecanica']['salida']
    catalog = read(ROOT / active['mecanica']['catalogo'])
    world = {}
    for inst in catalog['instancias']:
        mesh = trimesh.load_mesh(source / '3d' / (inst['pieza'] + '.stl'))
        mesh.apply_transform(inst['stl_a_mundo_mm'])
        world[inst['id']] = mesh
    scene = trimesh.load(source / '3d/vitrina-ensamblada.glb', force='scene')
    refs = {}
    for name in scene.graph.nodes_geometry:
        if name.startswith('ref_'):
            matrix, geometry = scene.graph[name]
            mesh = scene.geometry[geometry].copy()
            mesh.apply_transform(matrix)
            mesh.apply_scale(1000)
            refs[name] = mesh
    return catalog, world, refs


def digital_checks(active, config, step, exported, assembly=None):
    cat, context, refs = reference_assembly(active) if assembly is None else assembly
    world = dict(context)
    reference = world.pop('campana_deposito')
    bbox_error = float(np.max(np.abs(exported.bounds - reference.bounds)))
    if bbox_error > .025:
        raise ValueError('Envolvente P2 divergente de M12')
    added = trimesh.boolean.difference([exported, reference], engine='manifold')
    removed = trimesh.boolean.difference([reference, exported], engine='manifold')
    difference = float((abs(float(added.volume)) + abs(float(removed.volume))) / reference.volume * 100)
    if difference > .5:
        raise ValueError('Diferencia de campana mayor que el límite digital de 0,5 %')
    physical = {n: m for n, m in refs.items() if not n.startswith(
        ('ref_recorrido_', 'ref_organizacion_', 'ref_paso_', 'ref_entrada_aire_'))}
    collisions = intersections(exported, {**world, **physical})
    route_checks, gauges = [], {}
    for r in read(ROOT / 'data/c3-electromontaje.json')['rutas_electricas']:
        segments = []
        for s in r['tramos']:
            p, t, _ = fillet_path(s['puntos_mm'], s['radio_mm'])
            segments.append(envelope(p, t, r['diametro_mm'] + .4))
        gauges[r['id']] = trimesh.boolean.union(segments, engine='manifold')
    for r in read(ROOT / 'data/c3-integracion.json')['rutas']:
        if r['tipo'] == 'tubo':
            p, t, _ = fillet_path(r['puntos_mm'], r['radio_objetivo_mm'])
            gauges[r['id']] = envelope(p, t, r['diametro_mm'] + .4)
    for name, gauge in gauges.items():
        route_checks.append(dict(id=name, interferencias=intersections(exported, {name: gauge})))
    if len(route_checks) != 18:
        raise ValueError('Servicios M12 incompletos')
    probes = []
    specifications = [dict(id='salida_lateral', diametro_mm=6.8, longitud_mm=14,
                           origen_mm=[102, 173, 77], direccion=[1, 0, 0]),
                      dict(id='paso_seco', **config['geometria']['aporte_m10']['corte']),
                      dict(id='transductor', **config['geometria']['aporte_m11']['corte'])]
    e = config['entrada']
    inlet_axis = np.asarray(e['ambiente_mm'], dtype=float) - e['camara_mm']
    inlet_axis /= np.linalg.norm(inlet_axis)
    inlet_start = np.asarray(e['camara_mm']) - 3 * inlet_axis
    specifications.append(dict(id='entrada_aire', diametro_mm=e['interior_mm'],
                               longitud_mm=e['longitud_recta_mm'] + 3.5,
                               origen_mm=inlet_start.tolist(), direccion=inlet_axis.tolist()))
    for s in specifications:
        probe = cylinder(s['diametro_mm'] - .4, s['longitud_mm'], s['origen_mm'], s.get('direccion', (0, 0, 1)))
        volume = step.intersect(probe).Volume()
        if volume > 1e-6:
            raise ValueError('Paso interior bloqueado: ' + s['id'])
        witness = cylinder(s['diametro_mm'] + .2, s['longitud_mm'], s['origen_mm'], s.get('direccion', (0, 0, 1)))
        wall = step.intersect(witness).Volume()
        if wall < .01:
            raise ValueError('Paso sobredimensionado o pared ausente: ' + s['id'])
        probes.append(dict(id=s['id'], interior_mm=s['diametro_mm'], margen_radial_mm=.2,
                           interseccion_sonda_mm3=volume, testigo_pared_mm3=wall))
    # Central chamber excludes the intentional dry-crossing boss at X=38.
    cavity = step.intersect(box([45, 58, 6.7], [50, 145, 72.1])).Volume()
    if cavity > 1e-6:
        raise ValueError('Cámara nominal interna bloqueada')
    # Same installed service state as M12. Disconnected links and upper floor
    # are absent; lower printed parts, vessel, electronics and other hardware stay.
    targets = {n: m for n, m in {**world, **physical}.items() if m.bounds[1, 2] <= 90.0001
               and not n.startswith(('suelo_camara_', 'puente_suelo_', 'zocalo_oculto_'))}
    removed_hardware = []
    for f in cat['fijaciones']:
        if f['grupo'] in {'campana_a_deposito', 'zocalos_a_suelo', 'puentes_a_suelo'}:
            for key in ('tornillo', 'tuerca'):
                targets.pop(f[key], None)
                removed_hardware.append(f[key])
    service_hits = []
    for dz in np.linspace(0, 20, 81):
        moving = exported.copy()
        moving.apply_translation([0, 0, dz])
        service_hits += [dict(desplazamiento_z_mm=float(dz), **h) for h in intersections(moving, targets)]
    inlet_length = e['longitud_recta_mm'] + 3.5
    inlet_probe = trimesh.creation.cylinder(radius=e['interior_mm'] / 2 - .2, height=inlet_length, sections=40)
    inlet_probe.apply_translation([0, 0, inlet_length / 2])
    inlet_probe.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], inlet_axis))
    inlet_probe.apply_translation(inlet_start)
    inlet_hits = intersections(inlet_probe, {**world, 'campana_P2': exported, **physical, **gauges})
    if collisions or inlet_hits or service_hits or any(r['interferencias'] for r in route_checks):
        raise ValueError('Interfaces P2 con interferencias: ' + json.dumps(dict(
            piezas=collisions, entrada=inlet_hits, mantenimiento=service_hits,
            rutas=[r for r in route_checks if r['interferencias']]), ensure_ascii=False))
    return dict(error_envolvente_mm=bbox_error, diferencia_simetrica_porcentaje=difference,
        limite_diferencia_simetrica_porcentaje=.5, comparacion_exacta=False,
        volumen_anadido_mm3=abs(float(added.volume)), volumen_retirado_mm3=abs(float(removed.volume)),
        piezas_m12_comprobadas=len(world), referencias_fisicas_comprobadas=len(physical),
        interferencias_piezas=collisions, rutas_galga_radial_02mm=route_checks, pasos=probes,
        camara_interna_libre=True, interseccion_camara_mm3=cavity,
        entrada_aire_interferencias=inlet_hits,
        fijaciones_nominales_comprobadas=[f['id'] for f in config['fijaciones']],
        mantenimiento=dict(desplazamiento_mm=[0, 0, 20], posiciones=81, paso_mm=.25,
            interferencias=service_hits, obstaculos=sorted(targets), tornilleria_retirada=removed_hardware,
            estado='Sin tensión; suelo completo, puentes, zócalos y enlaces retirados; cuatro pares propios fuera. Vaso, bandeja, base y electrónica permanecen.',
            barrido_continuo=False, retirada_inicial_enlaces_validada=False))


def verify(active, config):
    out = ROOT / config['salida']
    catalog = read(out / 'catalogo.json')
    for kind in ('step', 'stl', 'glb'):
        if sha(out / catalog[kind]) != catalog['sha256_' + kind]:
            raise ValueError('Exportación P2 modificada: ' + kind)
    step = cq.importers.importStep(str(out / catalog['step'])).val()
    if not step.isValid() or len(step.Solids()) != 1 or abs(step.Volume() - catalog['volumen_mm3']) > 1e-6:
        raise ValueError('STEP P2 inválido o divergente')
    mesh = trimesh.load_mesh(out / catalog['stl'])
    if not mesh.is_volume or len(mesh.split()) != 1 or abs(mesh.volume / step.Volume() - 1) > .005:
        raise ValueError('STL P2 inválido o divergente')
    if not np.allclose(bounds(step), catalog['limites_mundo_mm'], atol=1e-7) or not np.allclose(
            mesh.bounds, bounds(step), atol=.01):
        raise ValueError('Dimensiones exportadas P2 divergentes')
    glb = trimesh.load(out / catalog['glb'], force='scene').to_geometry()
    glb.apply_scale(1000)
    if not np.allclose(glb.bounds, mesh.bounds, atol=.0003) or abs(glb.volume - mesh.volume) > .1:
        raise ValueError('GLB P2 divergente; revisar conversión mm → m')
    report = dict(revision=config['revision'], comprobaciones_superadas=True, solidos=1,
                  step_recargado_valido=True, stl_cerrado=True, paridad_glb=True,
                  volumen_step_mm3=step.Volume(), error_volumen_stl_porcentaje=abs(mesh.volume / step.Volume() - 1) * 100,
                  dimensiones_mm=catalog['dimensiones_mm'], **digital_checks(active, config, step, mesh),
                  encaje_nominal_comprobado=True, encaje_fisico_validado=False, sustituye_montaje=False,
                  sellado_validado=False, nivel_agua_maximo_medido_mm=None, proteccion_salpicaduras_validada=False,
                  fabricacion_liberada=False, ensayos_fisicos=0)
    dump(out / 'verificacion-cad.json', report)
    return report


def prepare(active, config):
    out = ROOT / config['salida']
    candidate = trimesh.load_mesh(out / 'campana_deposito.stl')
    cat, world, refs = reference_assembly(active)
    reference = world['campana_deposito']
    clip = trimesh.creation.box(extents=[120, 60, 50])
    clip.apply_translation([75, 163, 77])
    cut = trimesh.boolean.intersection([candidate, clip], engine='manifold')
    geometries = []
    for name, mesh, color in [('candidate', candidate, [.12, .57, .66, 1]),
                              ('reference', reference, [.85, .53, .13, .3]),
                              ('cut', cut, [.12, .57, .66, 1]),
                              ('tray', world['bandeja_deposito'], [.22, .28, .32, 1]),
                              ('vessel', refs['ref_deposito'], [.85, .53, .13, .3])]:
        positions = mesh.triangles.reshape(-1, 3).astype('<f4')
        normals = np.repeat(mesh.face_normals, 3, axis=0).astype('<f4')
        geometries.append(dict(name=name, color=color, count=len(positions),
            buf=base64.b64encode(np.column_stack((positions, normals)).astype('<f4').tobytes()).decode()))
    html = (ROOT / 'cad/visor_vitrina.html').read_text().replace('__GEOMETRY__', json.dumps(geometries, separators=(',', ':')))
    html = html.replace('C2-D1', 'C3-P2').replace('Vitrina completa', 'Campana paramétrica')
    html = html.replace('660 × 432 × 260 mm · Diseño digital para el Huracán Performante 1:18',
                        'Referencia M12 · Entrada Ø4 × 30 mm · Cuatro fijaciones conservadas')
    start, end = html.index('<nav>'), html.index('</nav>') + len('</nav>')
    html = html[:start] + ('<nav><label>Vista <select id="mode"><option value="candidate">Sólido nuevo</option>'
        '<option value="cut">Corte interior</option><option value="compare">Comparar con M12</option>'
        '<option value="reference">Referencia M12</option><option value="interfaces">Bandeja y vaso nominal</option>'
        '</select></label><button id="reset" type="button">Vista inicial</button>'
        '<input id="glass" type="checkbox" hidden></nav>') + html[end:]
    html = html.replace('s=zoom/450,aspect=canvas.width/canvas.height;',
                        'aspect=canvas.width/canvas.height,s=zoom/85*Math.min(1,aspect*.92);')
    html = html.replace('center=[330,216,125]', 'center=[72,182,49]')
    start, end = html.index('const visible='), html.index('function draw(')
    html = html[:start] + "const visible=objects.filter(o=>mode==='compare'?['candidate','reference'].includes(o.name):mode==='interfaces'?['candidate','tray','vessel'].includes(o.name):o.name===mode);\n" + html[end:]
    start = html.index("document.getElementById('status').textContent=mode===")
    end = html.index(';}', start)
    html = html[:start] + "document.getElementById('status').textContent=mode==='compare'?'Azul: sólido P2. Ámbar: malla M12. Arrastra para girar.':'Candidato digital. Encaje nominal comprobado; sellado y pruebas físicas pendientes.'" + html[end:]
    start, end = html.index('<p class="small">'), html.index('</main>')
    report = read(out / 'verificacion-cad.json')
    html = html[:start] + (f'<p>Diferencia de volumen añadido y retirado frente a M12: {report["diferencia_simetrica_porcentaje"]:.3f} %.'
        ' Sólido STEP recargado, cuatro pasos interiores, dieciocho servicios y extracción en 81 posiciones comprobados.</p>'
        '<p>La bandeja y el vaso se muestran como referencias nominales. Esta entrega no sustituye M12 ni libera fabricación.</p>'
        '<p><a href="campana_deposito.step">Sólido STEP</a> · <a href="campana_deposito.stl">STL</a> · '
        '<a href="campana.glb">GLB</a> · <a href="verificacion-cad.json">Comprobaciones</a> · <a href="LEEME.md">Guía</a></p>') + html[end:]
    html = html.replace('</style>', 'select{max-width:100%}</style>')
    (out / 'visor-campana.html').write_text(html)
    (out / 'LEEME.md').write_text((ROOT / 'docs/32-campana-parametrica-c3-p2.md').read_text())
