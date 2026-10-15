"""C3-P14: analytic dry case for Q8, lid and service hatch; local coordinates in mm.

The P11 plates and Q8/P12 definitions are immutable inputs. P14 redesigns the shell,
keeps its interfaces and extends the four hatch bosses under the lid. STEP contains
analytic solids, never a tessellated wrapper. No hardware or physical measurements.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

import cadquery as cq
import manifold3d
import numpy as np
import trimesh

from proyecto import ROOT, read, dump, sha, check_sources
import alojamiento_modular_p11 as p11
import arnes_modular_p12 as p12

CONFIG = 'data/caja-modular-p14.json'
OUTPUT = 'outputs/caja-modular-p14-20261014'
ZIP = 'caja-modular-c3-p14.zip'
GUIDE = 'docs/59-caja-modular-c3-p14.md'
PARTS = ('caja_control_seca', 'tapa_control', 'registro_caja')
OWN = (CONFIG, GUIDE, 'cad/caja_modular_p14.py', 'tests/caja_p14_test.py', 'cad/proyecto.py')
# P11 lifecycle assertions describe removal from a mesh. They are recorded separately
# from fit checks: an analytic redesign cannot claim that the mesh stayed unchanged.
MESH_ONLY = {'caja.exterior_y_resaltes_de_tapa_intactos', 'caja.volumen_retirado_coherente'}


def resolve():
    c = read(ROOT / CONFIG)
    expected = dict(revision='C3-P14', referencia='C3-M12', electronica='C3-E1',
        electronica_candidata='C3-Q8', alojamiento='C3-P11', arnes='C3-P12', unidades='mm',
        salida=OUTPUT, sustituye_montaje=False, fabricacion_liberada=False,
        niebla_habilitada=False, piezas_impresas=0)
    for k, v in expected.items():
        if c.get(k) != v or type(c.get(k)) is not type(v):
            raise ValueError('P14 referencias o permisos incompatibles: ' + k)
    if any(v is not None for v in c['medidas'].values()):
        raise ValueError('P14: lecturas en configuración sin registro')
    paths = set(p11.FUENTES) | set(p12.FUENTES) | {p11.CONFIG, p12.CONFIG,
        'cad/alojamiento_modular_p11.py', 'cad/arnes_modular_p12.py'}
    cat = read(ROOT / p11.CATALOGO)
    paths |= {p11.M12 + p['archivo'] for p in cat['piezas']}
    if {f['ruta'] for f in c['fuentes']} != paths:
        raise ValueError('Cierre de fuentes P14 incompleto')
    check_sources(c['fuentes'])
    p11.resolve()
    p12.resolve()
    if c['origen_mundo_mm'] != [112, 3.2, 3]:
        raise ValueError('P14: origen incompatible con P11/P12')
    return c


def box(size, start):
    return cq.Solid.makeBox(*size, cq.Vector(*start))


def cyl(d, length, start, axis=(0, 0, 1)):
    return cq.Solid.makeCylinder(d / 2, length, cq.Vector(*start), cq.Vector(*axis))


def bounds(s):
    b = s.BoundingBox()
    return np.array([[b.xmin, b.ymin, b.zmin], [b.xmax, b.ymax, b.zmax]])


def hexagon(af, length, start, axis):
    pl = cq.Plane(origin=tuple(start), normal=tuple(axis))
    radius = af / math.sqrt(3)
    return cq.Workplane(pl).polyline([(radius * math.cos(a), radius * math.sin(a))
        for a in np.arange(6) * math.pi / 3 + math.pi / 6]).close().extrude(length).val()


def pilot(f, origin):
    p, d = np.array(f['origen_mm']) - origin, np.array(f['direccion'])
    return cyl(6.5, .15, p - .15 * d, d).fuse(
        cq.Solid.makeCone(3.25, 1.8, 1.7, cq.Vector(*p), cq.Vector(*d)),
        cyl(3.6, f['longitud_mm'] + .3, p + 1.7 * d, d))


def pocket(f, edge, origin):
    p, d = np.array(f['tuerca_inicio_mm']) - origin, np.array(f['direccion'])
    h = hexagon(5.9, 2.6, p - .1 * d, d)
    lo, hi = bounds(h)
    lo[1], hi[1] = min(p[1], edge) - .1, max(p[1], edge) + .1
    return h.fuse(box(hi - lo, lo))


def solids(c, housing, cat):
    g, origin = c['geometria'], np.array(c['origen_mundo_mm'])
    s = g['caja']
    case = box(*s['exterior']).cut(box(*s['cavidad']))
    case = case.fuse(*[box(*r) for r in s['orejas'] + s['postes']])
    for m in housing['frente_de_mandos']['mandos']:
        case = case.cut(cyl(m['paso_en_caja_mm'] or m['taladro_mm'], 5,
            [m['eje_mm'][0], -1, m['eje_mm'][1]], [0, 1, 0]))
    case = case.cut(box(*s['ventana']), cyl(*s['taladro_fan']))
    s = g['tapa']
    lid = box(*s['losa']).cut(box(*s['abertura']))
    lid = lid.fuse(*[box(*r['caja']) for r in s['resaltes']])
    hatch = box(*g['registro']['caja'])
    joints = []
    bosses = {r['id']: r for r in s['resaltes']}
    for f in cat['fijaciones']:
        group = f['grupo']
        if group not in ('caja_a_base', 'tapa_a_caja', 'registro_caja'):
            continue
        p = np.array(f['origen_mm']) - origin
        edge = (p[1] - 6 if p[1] < 60 else p[1] + 6) if group == 'caja_a_base' else (
            p[1] + 4 if p[1] < 60 else p[1] - 4) if group == 'tapa_a_caja' else bosses[f['id']]['borde_mm']
        screw, nut = pilot(f, origin), pocket(f, edge, origin)
        if group == 'caja_a_base':
            case = case.cut(screw, nut)
        elif group == 'tapa_a_caja':
            case, lid = case.cut(screw, nut), lid.cut(screw)
        else:
            lid, hatch = lid.cut(screw, nut), hatch.cut(screw)
        joints.append(dict(fijacion=f, borde_mm=float(edge), receptor='tapa_control' if group == 'registro_caja' else 'caja_control_seca'))
    return dict(caja_control_seca=case.clean(), tapa_control=lid.clean(), registro_caja=hatch.clean()), joints


def mf(mesh):
    return manifold3d.Manifold(manifold3d.Mesh(vert_properties=np.asarray(mesh.vertices, np.float32),
        tri_verts=np.asarray(mesh.faces, np.uint32)))


def overlap(a, b):
    if np.any(a.bounds[1] <= b.bounds[0]) or np.any(b.bounds[1] <= a.bounds[0]):
        return 0.0
    return max(0.0, (mf(a) ^ mf(b)).volume())


def harness_envelopes(c, h, q8, cat, harness, meshes):
    """Round envelopes of actual 3D grid paths, checked against new solids.

    P12's drawing points store a level index, not a z coordinate. Rebuild its cells
    and height profile explicitly; endpoint positions retain their assumed z.
    Modules and wire bending remain under the P11/P12 checks.
    """
    plates, room, slots = p12.tray(h, q8)
    exits = p12.panel_exits(h)
    grid = p12.Grid(c, h, q8, plates, room, slots, exits)
    ends, _ = p12.ends(c, q8, exits, p12.exterior(c, cat))
    rows = []
    for name, wire in harness['conductores'].items():
        a, b = ends[wire['de']], ends[wire['a']]
        route = grid.route(a, b, c['trazado']['alcance_de_salida_mm'])
        if route is None:
            raise ValueError('Recorrido 3D ausente: ' + name)
        points = [a] + [[float(grid.cx[i]), float(grid.cy[j]), float(grid.profile[p12.NIVELES[n]][j, i])]
            for n, j, i in route['celdas']] + [b]
        maximum = 0.0
        r = wire['diametro_supuesto_mm'] / 2
        for first, last in zip(points, points[1:]):
            # A bounding box encloses the tube on the short terminal transitions
            # too, without inventing a bend radius at their assumed locations.
            lo, hi = np.minimum(first, last) - r, np.maximum(first, last) + r
            probe = trimesh.creation.box(extents=hi - lo).apply_translation((hi + lo) / 2)
            capsule = None
            for mesh in meshes.values():
                if overlap(probe, mesh) <= .02:
                    continue
                # Refine a bounding-box hit: diagonal transitions near the fan
                # hole otherwise claim material the wire never occupies.
                if capsule is None:
                    ends_ = [trimesh.creation.icosphere(subdivisions=2, radius=r).apply_translation(p) for p in (first, last)]
                    capsule = mf(ends_[0]) + mf(ends_[1])
                    if np.linalg.norm(np.subtract(first, last)) > 1e-6:
                        capsule += mf(trimesh.creation.cylinder(radius=r, segment=[first, last], sections=48))
                maximum = max(maximum, max(0, (capsule ^ mf(mesh)).volume()))
        if maximum > .02:
            raise ValueError('Cable contra caja o tapa: ' + name + ' ' + str(maximum))
        rows.append(dict(id=name, tramos=len(points) - 1, interferencia_max_mm3=round(maximum, 6)))
    return rows


def support_drawing(c, old, new):
    """Sections either side of the boss/lid junction, from the exported meshes."""
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="1060" height="510" viewBox="0 0 1060 510">',
        '<rect width="1060" height="510" fill="#f5f7fa"/>',
        '<g font-family="Arial,sans-serif" fill="#182333">',
        '<text x="30" y="35" font-size="23" font-weight="bold">GTWIND · C3-P14 · Unión del registro a la tapa</text>',
        '<text x="30" y="61" font-size="15">Secciones a z = 63,99 y 64,01 mm · geometría calculada · ensayo físico pendiente</text>']
    window = manifold3d.CrossSection([[(25, 55), (115, 55), (115, 115), (25, 115)]])
    for offset, title, mesh in ((30, 'M12 · apoyo original', old), (550, 'P14 · apoyo ampliado', new)):
        below, above = mf(mesh).slice(63.99) ^ window, mf(mesh).slice(64.01) ^ window
        lines.append(f'<text x="{offset}" y="101" font-size="19" font-weight="bold">{title}</text>')
        for section, fill in ((above, '#c8d0da'), (below, '#82b5d7'), (below ^ above, '#1d805c')):
            paths = []
            for poly in section.to_polygons():
                points = [(offset + (x - 25) * 5, 420 - (y - 55) * 5) for x, y in poly]
                paths.append('M' + ' L'.join(f'{x:.2f},{y:.2f}' for x, y in points) + ' Z')
            lines.append(f'<path d="{" ".join(paths)}" fill="{fill}" fill-rule="evenodd" stroke="#344250" stroke-width=".5"/>')
    lines.extend(['<rect x="30" y="455" width="16" height="16" fill="#1d805c"/>',
        '<text x="55" y="468" font-size="15">Verde: material que une resalte y losa. Azul: resalte bajo la abertura. Gris: losa.</text>',
        '</g></svg>'])
    return '\n'.join(lines)


def export(solid, out, name):
    if not solid.isValid() or len(solid.Solids()) != 1:
        raise ValueError('Sólido inválido o separado: ' + name)
    cq.exporters.export(solid, str(out / (name + '.step')))
    cq.exporters.export(solid, str(out / (name + '.stl')), tolerance=.01, angularTolerance=.05)
    loaded = cq.importers.importStep(str(out / (name + '.step'))).val()
    mesh = trimesh.load(out / (name + '.stl'))
    if not loaded.isValid() or len(loaded.Solids()) != 1 or abs(loaded.Volume() - solid.Volume()) > max(1e-5, solid.Volume() * 1e-8):
        raise ValueError('STEP divergente: ' + name)
    if not mesh.is_volume or len(mesh.split()) != 1 or abs(mesh.volume / solid.Volume() - 1) > .002:
        raise ValueError('STL divergente: ' + name)
    # OCC adds up to 0.001 mm to bounding boxes of trimmed spline edges after
    # booleans; reload computes them again. The fixed 0.005 mm gate covers that.
    if not np.allclose(bounds(loaded), bounds(solid), atol=.005) or not np.allclose(mesh.bounds, bounds(solid), atol=.005):
        raise ValueError('Exportación desplazada: ' + name)
    return mesh, dict(id=name, volumen_step_mm3=round(loaded.Volume(), 4),
        volumen_stl_mm3=round(mesh.volume, 4), limites_locales_mm=np.round(bounds(solid), 4).tolist(), solidos=1)


def attachments(c, meshes, joints, original):
    rows = []
    for r in c['geometria']['tapa']['resaltes']:
        size, start = np.array(r['caja'][0]), np.array(r['caja'][1])
        patch = trimesh.creation.box(extents=[size[0], size[1], .02]).apply_translation(
            [start[0] + size[0] / 2, start[1] + size[1] / 2, 64.01])
        share = overlap(patch, meshes['tapa_control']) / patch.volume * 100
        if share < 30:
            raise ValueError('Unión del resalte insuficiente: ' + r['id'])
        f = next(j['fijacion'] for j in joints if j['fijacion']['id'] == r['id'])
        centre = np.array(f['origen_mm']) - c['origen_mundo_mm']
        old_patch = trimesh.creation.box(extents=[8.4, 8.4, .02]).apply_translation([centre[0], centre[1], 64.01])
        previous = overlap(old_patch, original) / old_patch.volume * 100
        rows.append(dict(id=r['id'], union_m12_porcentaje=round(previous, 2), union_porcentaje=round(share, 2)))
    nuts = []
    origin = np.array(c['origen_mundo_mm'])
    for j in joints:
        f = j['fijacion']
        start = np.array(f['tuerca_inicio_mm']) - origin
        # Nominal solid nut, including its bore (thread is not simulated).
        body = hexagon(5.5, 2.4, start, f['direccion']).cut(cyl(2.6, 2.4, start, f['direccion']))
        vertices, faces = body.tessellate(.01)
        nut = trimesh.Trimesh(vertices=[v.toTuple() for v in vertices], faces=faces, process=True)
        end = j['borde_mm'] - start[1] + (-5 if j['borde_mm'] < start[1] else 5)
        worst = 0
        for shift in np.linspace(0, end, math.ceil(abs(end) / .25) + 1):
            worst = max(worst, overlap(nut.copy().apply_translation([0, shift, 0]), meshes[j['receptor']]))
        if worst > .02:
            raise ValueError('Tuerca sin trayectoria: ' + f['id'] + ' ' + str(worst))
        nuts.append(dict(id=f['id'], recorrido_mm=round(abs(end), 2), interferencia_max_mm3=round(worst, 6)))
    return rows, nuts


def fit(c, meshes, cat):
    origin = np.array(c['origen_mundo_mm'])
    others = {}
    for i in cat['instancias']:
        if i['id'] in PARTS or i['id'] in ('bandeja_fusibles', 'soporte_nano_desmontable'):
            continue
        mesh = trimesh.load(ROOT / p11.M12 / (i['pieza'] + '.stl'))
        mesh.apply_transform(i['stl_a_mundo_mm'])
        mesh.apply_translation(-origin)
        others[i['id']] = mesh
    hits, checks = [], 0
    for name in PARTS:
        for other, mesh in {**others, **{n: m for n, m in meshes.items() if n in PARTS and n != name}}.items():
            checks += 1
            v = overlap(meshes[name], mesh)
            if v > .02:
                hits.append(dict(pieza=name, obstaculo=other, volumen_mm3=round(v, 4)))
    if hits:
        raise ValueError('Encaje bloqueado: ' + json.dumps(hits[:10]))
    # Moving lid and hatch, with upper structure removed as required by M12.
    maintenance = []
    for name, targets, travel in [('registro_caja', {n: meshes[n] for n in ('caja_control_seca', 'tapa_control')}, 12),
                                  ('tapa_control', {'caja_control_seca': meshes['caja_control_seca']}, 15)]:
        maximum = 0.0
        for shift in np.arange(0, travel + .25, .25):
            for mesh in targets.values():
                maximum = max(maximum, overlap(meshes[name].copy().apply_translation([0, 0, shift]), mesh))
        if maximum > .02:
            raise ValueError('Retirada bloqueada: ' + name)
        maintenance.append(dict(pieza=name, direccion=[0, 0, 1], recorrido_mm=travel, interferencia_max_mm3=round(maximum, 6),
            estado='Suelo de cámara, cubierta y tornillos de la pieza retirados; mandos y bandeja permanecen'))
    return dict(pares_comprobados=checks, interferencias=hits, mantenimiento=maintenance)


def generate(c, out):
    h, wires, q8, sheets, cat = [read(ROOT / n) for n in (p11.CONFIG, p12.CONFIG, p11.Q8, p11.FICHAS, p11.CATALOGO)]
    bodies, joints = solids(c, h, cat)
    meshes, exports = {}, []
    for name, body in bodies.items():
        meshes[name], check = export(body, out, name)
        exports.append(check)
    plates = {}
    for level in p11.NIVELES:
        p = p11.plate(h, sheets, level)
        mesh, check = export(p['solid'].val(), out, 'placa_' + level)
        p.update(mesh=mesh, reloaded=cq.Workplane(obj=cq.importers.importStep(str(out / ('placa_' + level + '.step'))).val()))
        plates[level] = p
        meshes['placa_' + level] = mesh.copy().apply_translation([0, 0, p11.levels(h, q8)[0][level][0]])
        exports.append(check)
    original = {n: trimesh.load(ROOT / p11.M12 / (n + '.stl')) for n in PARTS}
    for n in ('tapa_control', 'registro_caja'):
        original[n].apply_translation(h['caja']['tapa_a_local_mm'] if n == 'tapa_control' else h['caja']['registro_a_local_mm'])
    origin = np.array(c['origen_mundo_mm'])
    wall = trimesh.load(ROOT / p11.M12 / 'base_2_1.stl')
    place = next(i['stl_a_mundo_mm'] for i in cat['instancias'] if i['id'] == 'base_2_1')
    wall.apply_transform(place).apply_translation(-origin)
    g = dict(case=original['caja_control_seca'], clean=meshes['caja_control_seca'], lid=meshes['tapa_control'],
        hatch=meshes['registro_caja'], wall=wall, plates=plates, origin=origin)
    housing = p11.analyze(h, q8, sheets, cat, g)
    retired = [k for k in housing['criterios_no_cumplidos'] if k in MESH_ONLY]
    failed = [k for k in housing['criterios_no_cumplidos'] if k not in MESH_ONLY]
    if failed:
        raise ValueError('Alojamiento P14 fallido: ' + ', '.join(failed))
    harness = p12.analyze(wires, h, q8, sheets, cat, {n: meshes[n] for n in ('caja_control_seca', 'tapa_control')})
    if harness['resultado'] != 'superado':
        raise ValueError('Arnés P14 fallido: ' + ', '.join(harness['criterios_no_cumplidos']))
    wire_rows = harness_envelopes(wires, h, q8, cat, harness, {n: meshes[n] for n in PARTS})
    boss_rows, nut_rows = attachments(c, meshes, joints, original['tapa_control'])
    assembly = fit(c, meshes, cat)
    difference = []
    for name in PARTS:
        old, new = mf(original[name]), mf(meshes[name])
        difference.append(dict(id=name, material_anadido_mm3=round((new - old).volume(), 2),
            material_retirado_mm3=round((old - new).volume(), 2),
            limites_antes_mm=np.round(original[name].bounds, 3).tolist(), limites_despues_mm=np.round(meshes[name].bounds, 3).tolist()))
    scene = trimesh.Scene()
    for n, m in meshes.items():
        v = m.copy()
        v.visual.face_colors = [55, 62, 72, 255] if n in PARTS else [62, 146, 182, 255]
        v.apply_translation(origin).apply_scale(.001)
        scene.add_geometry(v, node_name=n, geom_name=n)
    scene.export(out / 'caja-modular.glb')
    reload = trimesh.load(out / 'caja-modular.glb', force='scene')
    if set(reload.graph.nodes_geometry) != set(meshes):
        raise ValueError('GLB sin las mismas piezas')
    for n in meshes:
        t, gn = reload.graph[n]
        m = reload.geometry[gn].copy().apply_transform(t).apply_scale(1000).apply_translation(-origin)
        if not np.allclose(m.bounds, meshes[n].bounds, atol=.01) or abs(m.volume / meshes[n].volume - 1) > .002:
            raise ValueError('GLB desplazado: ' + n)
    housing.update(revision='C3-P14', resultado='superado', criterios_no_cumplidos=failed,
        alcance='Criterios de encaje de P11 recalculados sobre los sólidos P14 exportados; módulos y mandos supuestos')
    housing['caja'].update(malla_derivada=False, solido_parametrico=True)
    housing['pendientes'] = [n for n in housing['pendientes'] if not n.startswith('La caja derivada es una malla')]
    dump(out / 'alojamiento-recalculado.json', dict(revision='C3-P14', resultado='superado',
        criterios_de_encaje_no_cumplidos=failed, criterios_de_malla_sustituidos=retired,
        comprobacion_p11=housing, nota='Los dos criterios de retirada desde malla se reemplazan por comparación explícita de sólidos; todas las comprobaciones de encaje se conservan.'))
    dump(out / 'arnes-recalculado.json', dict(revision='C3-P14', resultado='superado', comprobacion_p12=harness))
    (out / 'plano-alojamiento.svg').write_text(p11.drawing(h, housing, g).replace('C3-P11 · alojamiento', 'C3-P14 · alojamiento'))
    (out / 'secciones-registro.svg').write_text(support_drawing(c, original['tapa_control'], meshes['tapa_control']))
    result = dict(revision='C3-P14', resultado='superado', exportaciones=exports, resaltes=boss_rows,
        inserciones_tuercas=nut_rows, encaje=assembly, diferencias_m12=difference,
        conductores_secos=len(harness['conductores']), envolventes_cables=wire_rows, medidas_modulos='supuestas', ensayos_fisicos=0,
        exterior_vitrina_mm=[400, 240, 210], sustituye_montaje=False, fabricacion_liberada=False, niebla='OFF')
    dump(out / 'verificacion-caja.json', result)
    (out / 'LEEME.md').write_text((ROOT / GUIDE).read_text())
    return result


def invalidate(out):
    for path in out.iterdir():
        if path.is_file() and (path.suffix in ('.stl', '.step', '.glb', '.svg', '.zip') or path.name.startswith(('verificacion-', 'manifest'))
                or path.name in ('alojamiento-recalculado.json', 'arnes-recalculado.json', 'LEEME.md')):
            path.unlink()


def package(c, out):
    names = set(OWN) | {f['ruta'] for f in c['fuentes']} | {'cad/requirements-piloto.lock.txt', 'cad/requirements-piloto.txt'}
    names |= {str(p.relative_to(ROOT)) for p in out.iterdir() if p.is_file() and p.name not in (ZIP, 'manifest.json')}
    entries = [dict(ruta=n, sha256=sha(ROOT / n)) for n in sorted(names)]
    dump(out / 'manifest.json', dict(revision='C3-P14', archivos=entries))
    with zipfile.ZipFile(out / ZIP, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in sorted(names | {OUTPUT + '/manifest.json'}):
            z.write(ROOT / n, n)
    with zipfile.ZipFile(out / ZIP) as z:
        if z.testzip() or any(hashlib.sha256(z.read(e['ruta'])).hexdigest() != e['sha256'] for e in entries):
            raise ValueError('Paquete P14 inconsistente')


def run(rebuild=False):
    out = ROOT / OUTPUT
    if out.exists() and any(out.iterdir()) and (not (out / 'verificacion-flujo.json').exists()
            or read(out / 'verificacion-flujo.json').get('revision') != 'C3-P14'):
        raise ValueError('Salida P14 ocupada sin identidad')
    out.mkdir(parents=True, exist_ok=True)
    try:
        invalidate(out)
        c = resolve()
        protected = {f['ruta']: sha(ROOT / f['ruta']) for f in c['fuentes']}
        protected |= {n: sha(ROOT / n) for n in OWN}
        protected |= {str(p.relative_to(ROOT)): sha(p) for p in (ROOT / 'outputs').rglob('*')
                      if p.is_file() and 'registro' in p.name}
        result = generate(c, out)
        check = subprocess.run([sys.executable, 'tests/caja_p14_test.py'], cwd=ROOT, capture_output=True, text=True)
        (out / 'pruebas.txt').write_text(check.stdout + check.stderr)
        if check.returncode:
            raise ValueError('Pruebas P14 fallidas: ' + (check.stdout + check.stderr)[-2000:])
        if any(sha(ROOT / n) != h for n, h in protected.items()):
            raise ValueError('Fuente o registro alterado durante P14')
        flow = dict(revision='C3-P14', resultado='superado', piezas_parametricas=5,
            conductores_secos=result['conductores_secos'], ensayos_fisicos=0, fuentes_y_registros_preservados=True,
            reconstruccion_desde_zip=False, fabricacion_liberada=False, niebla='OFF')
        dump(out / 'verificacion-flujo.json', flow)
        package(c, out)
        if os.environ.get('GTWIND_P14_ANIDADO') != '1':
            check = subprocess.run([sys.executable, 'tests/caja_p14_test.py', '--fallos'], cwd=ROOT,
                env=dict(os.environ, GTWIND_P14_ANIDADO='1'), capture_output=True, text=True)
            (out / 'pruebas-fallos.txt').write_text(check.stdout + check.stderr)
            if check.returncode:
                raise ValueError('Inyección de fallos P14 fallida: ' + (check.stdout + check.stderr)[-2000:])
            flow['inyeccion_de_fallos'] = True
            dump(out / 'verificacion-flujo.json', flow)
            package(c, out)
        if rebuild:
            with tempfile.TemporaryDirectory(prefix='gtwind-p14-reproduccion-') as d:
                work = Path(d)
                with zipfile.ZipFile(out / ZIP) as z:
                    z.extractall(work)
                shutil.rmtree(work / OUTPUT)
                check = subprocess.run([sys.executable, 'cad/caja_modular_p14.py'], cwd=work,
                    env=dict(os.environ, GTWIND_P14_ANIDADO='1'), capture_output=True, text=True)
                (out / 'reconstruccion.txt').write_text(check.stdout + check.stderr)
                if check.returncode:
                    raise ValueError('Reconstrucción P14 fallida: ' + (check.stdout + check.stderr)[-2000:])
                for n in ('verificacion-caja.json', 'alojamiento-recalculado.json', 'arnes-recalculado.json', 'plano-alojamiento.svg', 'secciones-registro.svg'):
                    if (out / n).read_bytes() != (work / OUTPUT / n).read_bytes():
                        raise ValueError('Reconstrucción divergente: ' + n)
            flow['reconstruccion_desde_zip'] = True
            dump(out / 'verificacion-flujo.json', flow)
            package(c, out)
        print(json.dumps(flow, ensure_ascii=False, indent=2))
    except Exception as error:
        invalidate(out)
        dump(out / 'verificacion-flujo.json', dict(revision='C3-P14', resultado='fallido', error=str(error)[-3000:],
            niebla='OFF', fabricacion_liberada=False))
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Caja modular paramétrica candidata C3-P14')
    parser.add_argument('--reproducir', action='store_true')
    args = parser.parse_args()
    run(args.reproducir)
