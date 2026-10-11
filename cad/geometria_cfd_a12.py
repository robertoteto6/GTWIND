"""Independent M12 dry-air domain. CAD/STL in mm; calculated quantities in SI.

Nominal flow envelopes close assembly clearances explicitly. Material surfaces
are the registered M12 meshes, not bounding boxes. The wet branch ends at the
five actual nozzle mouths, whose imposed flows come from N4.
"""
import json
import math
from pathlib import Path

import numpy as np
import trimesh


def box(low, high):
    low, high = np.array(low, float), np.array(high, float)
    if np.any(high <= low):
        raise ValueError('Envolvente de paso degenerada')
    mesh = trimesh.creation.box(extents=high-low)
    mesh.apply_translation((low+high)/2)
    return mesh


def cylinder(diameter, low, high, sections=80):
    low, high = np.array(low, float), np.array(high, float)
    delta = high-low
    mesh = trimesh.creation.cylinder(radius=diameter/2, height=np.linalg.norm(delta), sections=sections)
    mesh.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], delta))
    mesh.apply_translation((low+high)/2)
    return mesh


def checked_transform(value):
    t = np.array(value, float)
    if t.shape != (4, 4) or not np.isfinite(t).all() or not np.allclose(t[3], [0, 0, 0, 1]):
        raise ValueError('Transformación CAD inválida')
    if not np.allclose(t[:3, :3].T@t[:3, :3], np.eye(3), atol=1e-7) or not np.isclose(np.linalg.det(t[:3, :3]), 1):
        raise ValueError('Instancia M12 debe conservar escala mm y orientación')
    return t


def load_registered(root, config, digest):
    folder = root/'outputs/c3-entrada-boquillas-20261007'
    cat = json.loads((folder/'catalogo.json').read_text())
    pieces = {p['archivo'][:-4]: p for p in cat['piezas']}
    if len(pieces) != 97 or cat['unidades_stl'] != 'mm' or cat['unidades_glb'] != 'm':
        raise ValueError('Catálogo M12 o unidades incompatibles')
    world, sources = {}, []
    for instance in cat['instancias']:
        part = pieces[instance['pieza']]
        path = folder/'3d'/part['archivo']
        if digest(path) != part['sha256']:
            raise ValueError('STL M12 alterado: '+part['archivo'])
        mesh = trimesh.load_mesh(path)
        if not mesh.is_watertight or not mesh.is_volume or not np.isfinite(mesh.vertices).all():
            raise ValueError('Sólido M12 inválido: '+instance['id'])
        mesh.apply_transform(checked_transform(instance['stl_a_mundo_mm']))
        if instance['id'] in world:
            raise ValueError('Instancia CAD duplicada')
        world[instance['id']] = mesh
        sources.append(dict(id=instance['id'], ruta=str(path.relative_to(root)), sha256=part['sha256'],
                            limites_cad_mm=mesh.bounds.tolist(), transformacion_mm=instance['stl_a_mundo_mm']))
    scene = trimesh.load(folder/'3d/vitrina-ensamblada.glb', force='scene')
    refs = {r['id']: r for r in cat['referencias_no_imprimir']}
    included = ['ref_panel_lateral_1', 'ref_panel_lateral_2', 'ref_panel_techo']
    included += [name for name in refs if name.startswith('ref_junta_extremo_')]
    included += [name for name in refs if name.startswith(('ref_fijacion_', 'ref_led_'))]
    # Glass, seals, smooth nominal hardware and LED strips are material.
    # Car/fan reserve boxes and route-clearance gauges are not obstacles.
    for name in included:
        if name not in scene.graph.nodes_geometry:
            raise ValueError('Referencia material ausente: '+name)
        t, key = scene.graph[name]
        mesh = scene.geometry[key].copy()
        mesh.apply_transform(t)
        mesh.apply_scale(1000)  # GLB world m -> CAD mm, exactly once.
        if not np.allclose(mesh.bounds, refs[name]['limites_mm'], atol=.002):
            raise ValueError('Paridad GLB/catálogo inválida: '+name)
        if not mesh.is_volume:
            raise ValueError('Referencia material no cerrada: '+name)
        world[name] = mesh
    return cat, world, sources, included


def car_mesh(dimensions, position, profile, wing=True):
    """Same assumed sections as A6/A9, rebuilt as solids, never a measured car."""
    length, width, height = dimensions
    vertices = []
    for x, halfwidth, bottom, top in profile:
        vertices.extend([[x*length, -halfwidth*width, bottom*height],
                         [x*length, halfwidth*width, bottom*height],
                         [x*length, halfwidth*width, top*height],
                         [x*length, -halfwidth*width, top*height]])
    faces = [[0, 2, 1], [0, 3, 2]]
    last = 4*(len(profile)-1)
    faces += [[last, last+1, last+2], [last, last+2, last+3]]
    for i in range(len(profile)-1):
        for j in range(4):
            a, b, c, d = 4*i+j, 4*i+(j+1)%4, 4*(i+1)+(j+1)%4, 4*(i+1)+j
            faces.extend([[a, b, c], [a, c, d]])
    body = trimesh.Trimesh(vertices=vertices, faces=faces)
    body.fix_normals()
    parts = [body]
    for xx in (.20, .78):
        for side in (-1, 1):
            parts.append(cylinder(.44*height, [xx*length, side*.34*width, .22*height],
                                  [xx*length, side*.49*width, .22*height], 40))
    for side in (-1, 1):
        ys = sorted([side*.42*width, side*.50*width])
        parts.append(box([.35*length, ys[0], .59*height], [.40*length, ys[1], .69*height]))
    if wing:
        parts.append(box([.88*length, -.47*width, .93*height], [.96*length, .47*width, height]))
        for side in (-1, 1):
            ys = sorted([side*.25*width, side*.29*width])
            parts.append(box([.90*length, ys[0], .50*height], [.92*length, ys[1], .94*height]))
    mesh = trimesh.boolean.union(parts, engine='manifold')
    mesh.apply_translation(position)
    if not mesh.is_volume:
        raise ValueError('Carrocería supuesta no cerrada')
    return mesh


def nozzle_fill(nozzle):
    """Close the upstream N4 subdomain at its true mouth, without moving it."""
    x, y, z = nozzle['punta_mm']
    parts = [cylinder(max(2, nozzle['paso_espiga_mm']), [38, y, z-35.1], [38, y, z-21.9])]
    points = [[38, y, z-22], [38, y, z-8]]
    points += [[46-8*math.cos(t), y, z-8+8*math.sin(t)] for t in np.linspace(0, math.pi/2, 65)[1:]]
    points.append([x, y, z])
    for a, b in zip(points, points[1:]):
        parts.append(cylinder(2, a, b, 40))
    # Spheres bridge chord junctions entirely within the excluded internal flow.
    for point in points[1:-1]:
        sphere = trimesh.creation.icosphere(subdivisions=2, radius=1)
        sphere.apply_translation(point)
        parts.append(sphere)
    return trimesh.boolean.union(parts, engine='manifold')


def nominal_envelopes():
    # Nominal cavities from generar_compacta and the registered M12 placement.
    # These restrict CFD to the intended dry circuit, closing assembly leaks.
    declarations = [
        ('boca_entrada', [0, 19, 26], [4, 221, 75]),
        ('subida_entrada', [3, 19, 26], [22, 221, 90]),
        ('plenum_entrada', [3, 16, 89], [25.5, 224, 200]),
        ('camara', [25.5, 7.5, 90], [374.5, 232.5, 207]),
        ('plenum_salida', [374.5, 56, 89], [398, 184, 200]),
        ('descenso_salida', [375, 56, 62], [398, 184, 90]),
        ('colector_superior', [256, 56, 62], [390, 184, 86]),
        ('descarga_inferior', [260, 60, 6], [400, 180, 30]),
    ]
    volumes = [box(a, b) for _, a, b in declarations]
    volumes.append(cylinder(112, [320, 120, 29.9], [320, 120, 62.1]))
    return declarations, trimesh.boolean.union(volumes, engine='manifold')


def partition_boundary(fluid, nozzles):
    triangles, centres, normals = fluid.triangles, fluid.triangles_center, fluid.face_normals
    labels = np.full(len(triangles), 'paredes', dtype='<U20')
    for name, axis, coordinate in [('entrada', 0, 0), ('salida', 0, 400)]:
        mask = np.max(np.abs(triangles[:, :, axis]-coordinate), axis=1) < .001
        mask &= np.abs(normals[:, axis]) > .999
        labels[mask] = name
    for n in nozzles:
        point = np.asarray(n['punta_mm'])
        mask = np.max(np.abs(triangles[:, :, 0]-point[0]), axis=1) < .001
        mask &= np.linalg.norm(centres[:, 1:]-point[1:], axis=1) < 1.001
        mask &= normals[:, 0] < -.999
        labels[mask] = n['ramal']
    patches = {}
    for name in ['paredes', 'entrada', 'salida', 'T1', 'T2', 'T3', 'T4', 'T5']:
        indices = np.flatnonzero(labels == name)
        if not len(indices):
            raise ValueError('Puerto de aire ausente del dominio: '+name)
        mesh = trimesh.Trimesh(vertices=fluid.vertices.copy(), faces=fluid.faces[indices], process=False)
        mesh.remove_unreferenced_vertices()
        area = float(mesh.area)
        if name.startswith('T') and not math.isclose(area, math.pi, rel_tol=.015):
            raise ValueError('Boca Ø2 alterada o tapada: '+name+f' ({area:.6f} mm²)')
        patches[name] = mesh
    if sum(len(p.faces) for p in patches.values()) != len(fluid.faces):
        raise ValueError('Partición de superficies incompleta')
    return patches


def prepare_geometry(root, config, out, digest):
    cat, world, sources, refs = load_registered(root, config, digest)
    old = json.loads((root/'data/simulacion-humo-a6.json').read_text())
    mini = json.loads((root/config['miniatura']).read_text())
    declarations, envelope = nominal_envelopes()
    material = list(world.values()) + [nozzle_fill(n) for n in cat['boquillas_desmontables']]
    # Exclude the fan box and use its nominal plate throat as a flow region.
    solid = trimesh.boolean.union(material, engine='manifold')
    fluid_empty = trimesh.boolean.difference([envelope, solid], engine='manifold')
    components = fluid_empty.split(only_watertight=False, repair=False)
    exterior = max((m for m in components if m.volume > 0), key=lambda m: m.volume)
    # Closed voids upstream of the N4 mouth and Boolean slivers do not belong
    # to the connected dry-air circuit. Retain detached material boundaries
    # with negative volume. Every intended external port must belong to the
    # retained exterior, otherwise this is a blocked circuit and must fail.
    partition_boundary(exterior, cat['boquillas_desmontables'])
    retained = [exterior] + [m for m in components if m.volume < -1e-6]
    discarded = [m for m in components if all(m is not r for r in retained)]
    fluid_empty = trimesh.util.concatenate(retained)
    reserve = next(r['limites_mm'] for r in cat['referencias_no_imprimir'] if r['id'] == 'ref_coche_reserva')
    car_position = [reserve[0][0], (reserve[0][1]+reserve[1][1])/2, reserve[0][2]]
    variants = [('HISTORICA', mini['estimacion_historica']['dimensiones_mm'], 'supuesto')]
    variants += [(r['id'], r['dimensiones_mm'], r['clasificacion']) for r in mini['dimensiones_publicadas']]
    variants.append(('VACIA', None, 'control_sin_coche'))
    report = dict(revision='A12-C3', mecanica='C3-M12', unidades_superficies='mm',
                  unidades_calculo='SI', factor_stl_a_si=.001,
                  transformaciones_verificadas=True, referencias_materiales=refs, instancias=sources,
                  dominio_nominal_mm=[dict(id=n, minimo_mm=a, maximo_mm=b) for n, a, b in declarations],
                  cierres_ideales=config['cierres_ideales'], validacion_fisica=False,
                  ensamblaje_material_cerrado=bool(solid.is_watertight), variantes=[])
    report['vacios_aislados_excluidos'] = dict(componentes=len(discarded),
        volumen_absoluto_mm3=float(sum(abs(m.volume) for m in discarded)),
        motivo='Cavidades cerradas sin puerto de aire; restos numéricos y volumen interior N4 excluido. No se eliminan pasos conectados.')
    directory = out/'geometria'
    directory.mkdir(parents=True, exist_ok=True)
    for name, dimensions, classification in variants:
        folder = directory/name
        folder.mkdir(exist_ok=True)
        fluid = fluid_empty.copy()
        if dimensions is not None:
            car = car_mesh(dimensions, car_position, old['settings']['profile'])
            if any(car.bounds[0][a] < reserve[0][a]-.001 or car.bounds[1][a] > reserve[1][a]+.001 for a in range(3)):
                raise ValueError('Coche supuesto fuera de reserva: '+name)
            fluid = trimesh.boolean.difference([fluid, car], engine='manifold')
        if not fluid.is_watertight or not fluid.is_volume:
            raise ValueError('Dominio fluido no cerrado: '+name)
        patches = partition_boundary(fluid, cat['boquillas_desmontables'])
        ports = []
        for key, mesh in patches.items():
            mesh.export(folder/(key+'.stl'), file_type='stl_ascii')
            ports.append(dict(id=key, area_m2=float(mesh.area)*1e-6, limites_m=(mesh.bounds*.001).tolist(),
                              caras=len(mesh.faces), sha256=digest(folder/(key+'.stl'))))
        fluid.export(folder/'dominio.stl', file_type='stl_ascii')
        reloaded = trimesh.load_mesh(folder/'dominio.stl', process=False)
        # STL has no vertex identities. Use the Boolean engine's explicit
        # merge map on re-import; coordinate rounding in a generic STL loader
        # collapses nearly coplanar CAD vertices and changes its edge graph.
        import manifold3d
        raw = manifold3d.Mesh(np.asarray(reloaded.vertices, dtype=np.float32),
                              np.asarray(reloaded.faces, dtype=np.uint32))
        raw.merge()
        reloaded_solid = manifold3d.Manifold(raw)
        if (reloaded_solid.status() != manifold3d.Error.NoError
                or not math.isclose(reloaded_solid.volume(),fluid.volume,rel_tol=1e-6)
                or not np.allclose(reloaded.bounds,fluid.bounds,atol=1e-6)):
            raise ValueError('Paridad de superficie exportada fallida: '+name)
        # SI section locations deliberately exclude the technical plenums.
        report['variantes'].append(dict(id=name, dimensiones_mm=dimensions, clasificacion=classification,
            volumen_m3=float(fluid.volume)*1e-9, superficies=ports, sha256=digest(folder/'dominio.stl'),
            posicion_coche_cad_mm=car_position if dimensions else None,
            componentes_superficie=len(fluid.split(only_watertight=False, repair=False)),
            superficie_exportada_reconstruida=True, motor_paridad='Manifold3D merge de identidades STL',
            continuidad_volumen_validada=False, aperturas_esperadas=7))
    (out/'geometria-registrada.json').write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+'\n')
    return report
