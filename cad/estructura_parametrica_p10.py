"""P10: 75 analytic parts, adding the seventeen structural parts under the floor to P9.

World coordinates in mm; all historical sources remain immutable. Six splice plates, four floor
bridges, six hidden plinths and the floor hatch are rebuilt stage by stage as M1–M11 left them.
No mesh is wrapped in STEP. The remaining 22 printed parts are explicitly mesh references.
"""
import copy
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

import cadquery as cq
import manifold3d
import numpy as np
import trimesh

from proyecto import ROOT, read, dump, sha, check_sources
from boquillas_parametricas import cylinder
import boquillas_parametricas as p1
import campana_parametrica as p2
import conjunto_parametrico_p4 as p4
import distribuidor_parametrico_p5 as p5
import soportes_parametricos_p6 as p6
import mastiles_parametricos_p7 as p7
import extremos_parametricos_p8 as p8
import base_suelo_parametricos_p9 as p9
from recorridos_c3 import intersections

CONFIG = 'data/estructura-parametrica-p10.json'
REFERENCE = 'data/estructura-m12-referencia.json'
OUTPUT = 'outputs/estructura-parametrica-p10-20261011'
ZIP = 'estructura-parametrica-c3-p10.zip'
APPROVALS = (ZIP,) + p6.APPROVALS[1:]
EDITABLE = ('cad/estructura_parametrica_p10.py', 'tests/estructura_p10_test.py',
            'tests/estructura_p10_visor_test.cjs', 'docs/51-estructura-parametrica-c3-p10.md')
SOURCE_PATHS = p9.SOURCE_PATHS | {p9.CONFIG, 'cad/base_suelo_parametricos_p9.py', REFERENCE}
GAUGE = p8.GAUGE
# Digital screening criterion of the three checks that P10 adds; fixed here so that JSON cannot relax it.
# Two 0.4 mm extrusion lines are assumed while no printer is chosen: not a manufacturing tolerance.
WALL = .8  # mm: lip over a captive nut, ligament around a passage and neck of a plinth flange
NUT_AF, BORE = 5.5, 3.7  # mm: nominal M3 nut across flats, and just over its Ø3.6 screw clearance
EDGE = .02  # mm kept clear of the nominal edge of a passage before its ligament is measured
export_mesh = p6.export_mesh
part_check = p9.part_check


def resolve_inputs(path=None):
    active, c9, base = p9.resolve_inputs()
    c = read(path or ROOT / CONFIG)
    for key, value in dict(revision='C3-P10', referencia='C3-M12', electronica='C3-E1',
            unidades='mm', salida=OUTPUT, sustituye_montaje=False,
            fabricacion_liberada=False, niebla_habilitada=False).items():
        if c.get(key) != value or (value is False and c.get(key) is not False):
            raise ValueError('P10: referencia, salida, unidades o permisos incompatibles: ' + key)
    if {e['ruta'] for e in c['fuentes']} != SOURCE_PATHS:
        raise ValueError('Cierre de fuentes P10 incompleto')
    check_sources(c['fuentes'])
    # Same digital criteria as P6–P9: thresholds cannot be relaxed by editing JSON.
    if c['parametros'] != c9['parametros']:
        raise ValueError('P10 conserva criterios digitales declarados')
    nominal = read(ROOT / REFERENCE)
    if nominal['revision'] != 'C3-M12' or c['geometria'] != nominal['geometria']:
        raise ValueError('Geometría de migración diferente de la referencia registrada')
    out = ROOT / OUTPUT
    if out.exists() and (not (out / 'parametros-resueltos.json').exists()
            or read(out / 'parametros-resueltos.json').get('revision') != 'C3-P10'):
        raise ValueError('Salida P10 ocupada por otro estudio')
    return active, c, base


def part_names(g):
    return [part['id'] for part in g['piezas']]


def union_rows(g, part=None, groups=None):
    """Every declared fixation with the pocket type and notes of its group."""
    rows = [dict(row, **{k: v for k, v in group.items() if k != 'fijaciones'})
            for group in g['uniones'] for row in group['fijaciones']]
    return [r for r in rows if (not part or r['pieza'] == part) and (not groups or r['grupo'] in groups)]


def union_voids(row, f):
    """What one fixation removes from the declared part."""
    origin, axis = np.array(f['origen_mm'], float), np.array(f['direccion'], float)
    if row['tipo'] == 'avellanado':
        return [p9.pilot(origin, axis, f['longitud_mm'])]
    if row['tipo'] == 'axial':  # M1 plates: hexagon open to the inner face, the nut enters along the screw
        depth = float((np.array(f['tuerca_inicio_mm']) - origin) @ axis)
        return [p9.pilot(origin, axis, f['longitud_mm']),
                p5.hexagon(5.9, row['fondo_tuerca_mm'], origin + (depth - .1) * axis, axis)]
    return p8.joint_voids(row, f)[0]  # 'receptor' of M1 and M3: side entry under a screw from the far side


def stage(body, step, name, g, fix):
    """One historical revision of one part: additions first, then every void it cut."""
    adds = [p2.box(*s) for s in step.get('suma', [])]
    if body is None:
        body, adds = adds[0], adds[1:]
    if adds:
        body = body.fuse(*adds)
    voids = [p2.box(*s) for s in step.get('resta', [])] + [cylinder(*s) for s in step.get('resta_cilindros', [])]
    for row in union_rows(g, name, set(step.get('uniones', []))):
        voids += union_voids(row, fix[row['id']])
    return body.cut(*voids) if voids else body


def structure_solids(c, cat):
    """Rebuild plates, bridges, plinths and hatch as M1–M11 left them."""
    g, fix, solids = c['geometria'], {f['id']: f for f in cat['fijaciones']}, {}
    for part in g['piezas']:
        cut = {group for step in part['etapas'] for group in step.get('uniones', [])}
        if cut != {row['grupo'] for row in union_rows(g, part['id'])}:
            raise ValueError('Uniones P10 declaradas sin etapa que las corte: ' + part['id'])
        body = None
        for step in part['etapas']:
            body = stage(body, step, part['id'], g, fix)
        solids[part['id']] = body.clean()
    if len(solids) != 17 or any(not s.isValid() or len(s.Solids()) != 1 for s in solids.values()):
        raise ValueError('Estructura P10 incompleta o sólidos no válidos')
    return solids


def module_solids(c, cat):
    solids, pockets = p9.module_solids(read(ROOT / p9.CONFIG), cat)
    solids.update(structure_solids(c, cat))
    return solids, pockets


def sweep(name, moving, targets, delta, state, reject=True):
    row = p8.sweep(name, moving, targets, delta, state, reject=False)
    if reject:
        p4.reject_hits([row], 'Mantenimiento P10 bloqueado')
    return row


def cross(mesh, axis, level):
    """Exact section of an exported mesh at one level; its two coordinates follow the axis cyclically."""
    order = [(axis + 1) % 3, (axis + 2) % 3, axis]
    solid = manifold3d.Manifold(manifold3d.Mesh(vert_properties=np.asarray(mesh.vertices[:, order], np.float32),
                                                tri_verts=np.asarray(mesh.faces, np.uint32)))
    return solid.slice(level)


def rectangle(lo, hi, axis):
    (a0, b0), (a1, b1) = (np.asarray(v, float)[[(axis + 1) % 3, (axis + 2) % 3]] for v in (lo, hi))
    return manifold3d.CrossSection([[(a0, b0), (a1, b0), (a1, b1), (a0, b1)]])


def circle(centre, radius, sides=180):
    return manifold3d.CrossSection([[(centre[0] + radius * math.cos(2 * math.pi * i / sides),
                                      centre[1] + radius * math.sin(2 * math.pi * i / sides)) for i in range(sides)]])


def ligament(section, centre, radius, reach=10):
    """Width of the widest ring of solid material that still surrounds a round passage, mm."""
    inner, lo, hi = circle(centre, radius + EDGE), 0, reach
    for _ in range(40):
        mid = (lo + hi) / 2
        if ((circle(centre, radius + EDGE + mid) - inner) - section).area() < 1e-6:
            lo = mid
        else:
            hi = mid
    return lo + EDGE if lo > 1e-6 else 0


def strip_width(section, reach=20):
    """Twice the largest inward offset that leaves any area: the widest strip inside a section, mm."""
    lo, hi = 0, reach / 2
    for _ in range(40):
        mid = (lo + hi) / 2
        if section.offset(-mid, manifold3d.JoinType.Miter).area() > 1e-9:
            lo = mid
        else:
            hi = mid
    return 2 * lo


def declared(found, note, identity):
    """A registered M12 weakness must still reproduce, and nothing else may fall below the criterion."""
    if found and not note:
        raise ValueError('Pared por debajo del criterio sin declarar: ' + identity)
    if note and not found:
        raise ValueError('Incidencia M12 declarada que ya no se reproduce: ' + identity)
    return {'incidencia_m12': note} if note else {}


def passage_checks(g, cat, world, out, only=None):
    """Five cable and tube passages that continue through a bridge: gauge free, wall found, ligament measured."""
    spec, rows = g['pasos_puentes'], []
    (z0, z1), zw = spec['z_mm'], spec['testigo_z_mm']
    for port in cat['pasos_servicios']:
        if not port.get('puente') or (only and port['id'] not in only):
            continue
        name, centre, d = port['puente'], port['centro_xy_mm'], port['paso_mm']
        bridge = world[name]
        probe = p9.disc(d - 2 * GAUGE, z1 - z0, (*centre, z0))
        probe.export(out / 'sonda-puente.stl')
        if intersections(probe, {name: bridge}):
            raise ValueError('Paso de puente bloqueado: ' + port['id'])
        if not intersections(p9.disc(d + 2 * GAUGE, 1, (*centre, zw)), {name: bridge}, threshold=.002):
            raise ValueError('Pared de paso de puente no detectada: ' + port['id'])
        levels = np.arange(bridge.bounds[0][2] + .25, bridge.bounds[1][2], .5)
        widths = [ligament(cross(bridge, 2, float(z)), centre, d / 2) for z in levels]
        least = min(widths)
        thinnest = [z for z, w in zip(levels, widths) if w - least < 1e-3]  # first and last level are reported
        note = declared(least < WALL, spec['incidencias_m12'].get(port['id']), port['id'])
        rows.append(dict(id=port['id'], tipo=port['tipo'], puente=name, diametro_sonda_mm=round(d - 2 * GAUGE, 3),
            margen_radial_mm=GAUGE, interferencias=[], pared_detectada=True,
            ligamento_minimo_mm=round(least, 3), ligamento_maximo_mm=round(max(widths), 3),
            cotas_del_minimo_mm=[round(float(z), 2) for z in thinnest[::len(thinnest) - 1 or 1]],
            resultado='abierto' if least == 0 else 'fino' if least < WALL else 'completo', **note))
    return rows


def section_checks(g, world):
    """Least cross-section left along each bridge, against its gross rectangle. A figure, without a criterion."""
    rows = []
    for name in sorted({s['id'] for s in g['empalmes'] if s['cuerpo'] == 'suelo_camara'}):
        bridge = world[name]
        lo, hi = bridge.bounds
        gross = float((hi[1] - lo[1]) * (hi[2] - lo[2]))
        stations = np.arange(lo[0] + .25, hi[0], .25)
        areas = [cross(bridge, 0, float(x)).area() for x in stations]
        least = int(np.argmin(areas))
        rows.append(dict(id=name, seccion_bruta_mm2=round(gross, 2), seccion_minima_mm2=round(areas[least], 2),
            x_mm=round(float(stations[least]), 2), porcentaje=round(areas[least] / gross * 100, 1),
            tramos=len(cross(bridge, 0, float(stations[least])).decompose())))
    return rows


def splice_checks(g, g9, cat, world):
    """Each plate or bridge ties the declared tiles: on every one a screw that bears and a face in contact."""
    fix, rows, links = {f['id']: f for f in cat['fijaciones']}, [], {}
    for spec in g['empalmes']:
        part, axis, level = world[spec['id']], spec['plano']['eje'], spec['plano']['cota_mm']
        side = 1 if part.bounds.mean(axis=0)[axis] > level else -1
        own = cross(part, axis, level + side * .01)
        tiles = {n: world[n] for n in p9.tile_names(g9) if n.startswith(spec['cuerpo'] + '_')}
        screws = {}
        for row in union_rows(g, spec['id'], {spec['grupo']}):
            band = p9.seat_band(fix[row['id']])
            share = {h['pieza']: h['volumen_interseccion_mm3'] / band.volume * 100
                     for h in intersections(band, tiles, threshold=0)}
            holder = max(share, key=share.get, default=None)
            if holder is None or share[holder] < p9.SEAT_OWN:
                raise ValueError('Tornillo de empalme sin apoyo en un módulo: ' + row['id'])
            screws.setdefault(holder, []).append(row['id'])
        tied = []
        for name, tile in tiles.items():
            contact = (own ^ cross(tile, axis, level - side * .01)).area()
            if contact > 1 and name in screws:
                tied.append(dict(id=name, contacto_mm2=round(contact, 2), tornillos=screws[name]))
        if [t['id'] for t in tied] != spec['modulos'] or set(screws) != set(spec['modulos']):
            raise ValueError('Empalme que no une los módulos declarados: ' + spec['id'])
        links.setdefault(spec['cuerpo'], []).append(spec['modulos'])
        rows.append(dict(id=spec['id'], cuerpo=spec['cuerpo'], plano='XYZ'[axis] + '=' + format(level, 'g'),
            cara_propia_mm2=round(own.area(), 2), modulos=tied))
    bodies = []
    for body, groups in links.items():
        tiles = [n for n in p9.tile_names(g9) if n.startswith(body + '_')]
        reached, frontier = {tiles[0]}, [tiles[0]]
        while frontier:
            tile = frontier.pop()
            for group in groups:
                if tile in group:
                    frontier += [n for n in group if n not in reached]
                    reached.update(group)
        if reached != set(tiles):
            raise ValueError('Módulos sin unir por sus empalmes: ' + body)
        bodies.append(dict(cuerpo=body, modulos=len(tiles), empalmes=len(groups), conexo=True))
    return rows, bodies


def fastener_checks(g, cat, world, physical, groups=None):
    """Installed seats of the 46 fixations, bearing of the six heads on these parts and bench loading of 34 nuts."""
    fix = {f['id']: f for f in cat['fijaciones']}
    parts = {n: world[n] for n in part_names(g)}
    rows, seats, bearings, nuts = union_rows(g, groups=groups), [], [], []
    for row in rows:
        f = fix[row['id']]
        seats.append(dict(id=f['id'], grupo=row['grupo'], pieza=row['pieza'], interferencias=sum(
            (intersections(physical[f[k]], parts) for k in ('tornillo', 'tuerca')), [])))
    p4.reject_hits(seats, 'Asiento de estructura bloqueado')
    for row in rows:
        if not row.get('apoyo'):
            continue
        f = fix[row['id']]
        band = p9.seat_band(f)
        share = {h['pieza']: round(h['volumen_interseccion_mm3'] / band.volume * 100, 2)
                 for h in intersections(band, world, threshold=0)}
        own, total = share.get(row['pieza'], 0), sum(share.values())
        if total < p9.SEAT_TOTAL or own < p9.SEAT_OWN:
            raise ValueError('Apoyo de avellanado insuficiente: ' + json.dumps(dict(id=f['id'], reparto=share), ensure_ascii=False))
        bearings.append(dict(id=f['id'], grupo=row['grupo'], pieza=row['pieza'], apoyo_propio_porcentaje=round(own, 2),
            apoyo_total_porcentaje=round(total, 2), reparto_porcentaje=share, resultado='completo'))
    for row in rows:
        if row['tipo'] == 'avellanado':
            continue
        f, delta = fix[row['id']], np.zeros(3)
        nut = physical[f['tuerca']]
        if row['tipo'] == 'axial':
            delta = np.array(f['direccion']) * (row['fondo_tuerca_mm'] + 5)
        else:
            a = row['eje_ranura']
            centre = nut.bounds.mean(axis=0)[a]
            delta[a] = row['borde_mm'] - centre + (-5 if row['borde_mm'] < centre else 5)
        check = sweep(f['id'], {f['tuerca']: nut}, {row['pieza']: world[row['pieza']]}, delta, row['estado'])
        nuts.append(dict(grupo=row['grupo'], pieza=row['pieza'], resultado='libre', **check))
    return seats, bearings, nuts


def nut_ring(f, sign, reach=12):
    """Footprint of the nut around its screw clearance, extruded from one face along the screw axis."""
    axis, start = np.array(f['direccion'], float), np.array(f['tuerca_inicio_mm'], float)
    hexagon = trimesh.creation.cylinder(radius=NUT_AF / math.sqrt(3), height=reach, sections=6)
    hexagon.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 6, (0, 0, 1)))
    ring = trimesh.boolean.difference([hexagon, trimesh.creation.cylinder(radius=BORE / 2, height=reach + 1, sections=64)],
                                      engine='manifold')
    ring.apply_translation((0, 0, reach / 2))
    ring.apply_transform(trimesh.geometry.align_vectors((0, 0, 1), sign * axis))
    return ring.apply_translation(start if sign < 0 else start + 2.4 * axis)


def wall_checks(g, cat, world, only=None):
    """Mean thickness of its own part over each captive nut: towards the screw head, which bears the clamp, and behind."""
    fix, rows = {f['id']: f for f in cat['fijaciones']}, []
    for row in union_rows(g):
        if row['tipo'] == 'avellanado' or (only and row['id'] not in only):
            continue
        f, own = fix[row['id']], {row['pieza']: world[row['pieza']]}
        thickness = []
        for sign in (-1, 1):
            ring = nut_ring(f, sign)
            hits = intersections(ring, own, threshold=0)
            thickness.append(hits[0]['volumen_interseccion_mm3'] / ring.volume * 12 if hits else 0)
        note = declared(thickness[0] < WALL, row.get('incidencia_pared_m12'), f['id'])
        rows.append(dict(id=f['id'], grupo=row['grupo'], pieza=row['pieza'], pared_cabeza_mm=round(thickness[0], 3),
            pared_opuesta_mm=round(thickness[1], 3), abierto_por_detras=bool(thickness[1] < 1e-3),
            resultado='fino' if thickness[0] < WALL else 'completo', **note))
    return rows


def neck_checks(g, world, only=None):
    """Section that joins each plinth flange to its rail, and the widest strip that fits inside it."""
    rows = []
    for spec in g['cuellos']:
        if only and spec['id'] not in only:
            continue
        axis, level, mesh = spec['plano']['eje'], spec['plano']['cota_mm'], world[spec['pieza']]
        lo = np.array(spec['caja'][1], float)
        shared = cross(mesh, axis, level - .01) ^ cross(mesh, axis, level + .01) ^ rectangle(lo, lo + spec['caja'][0], axis)
        width = strip_width(shared)
        if width < WALL:
            raise ValueError('Cuello de pestaña insuficiente: ' + spec['id'])
        rows.append(dict(id=spec['id'], pieza=spec['pieza'], plano='XYZ'[axis] + '=' + format(level, 'g'),
            seccion_union_mm2=round(shared.area(), 3), ancho_mm=round(width, 3), resultado='completo'))
    return rows


def glass_checks(g, cat, world, physical, out, only=None):
    """Each side pane enters its three plinths with the declared clearance and rests on their rail."""
    rows = []
    for spec in g['vidrio']:
        if only and spec['id'] not in only:
            continue
        pane = physical[spec['panel']]
        lo, hi = pane.bounds
        if abs(lo[2] - cat['cubierta_transparente']['asiento_z_mm']) > 1e-6:
            raise ValueError('Vidrio fuera de su cota de asiento: ' + spec['id'])
        rails = {n: world[n] for n in spec['zocalos']}
        seats = {**rails, **{n: world[n] for n in spec['suelo']}}
        clearance = spec['holgura_lateral_mm']
        probe = trimesh.creation.box(extents=(hi - lo) + (0, 2 * (clearance - GAUGE), 0)).apply_translation((lo + hi) / 2)
        probe.export(out / 'sonda-vidrio.stl')
        if intersections(probe, seats):
            raise ValueError('Ranura del vidrio bloqueada: ' + spec['id'])
        for name, rail in rails.items():
            for side in (-1, 1):
                witness = pane.copy().apply_translation((0, side * (clearance + GAUGE), 0))
                if not intersections(witness, {name: rail}, threshold=.002):
                    raise ValueError('Pared de ranura del vidrio no detectada: ' + name)
        foot = rectangle(lo, hi, 2)
        support = {n: round((cross(m, 2, float(lo[2]) - .01) ^ foot).area() / foot.area() * 100, 2) for n, m in seats.items()}
        total = sum(support.values())
        if total < p9.SEAT_TOTAL:
            raise ValueError('Asiento del vidrio insuficiente: ' + spec['id'])
        rows.append(dict(id=spec['id'], panel=spec['panel'], holgura_lateral_mm=clearance, margen_sonda_mm=GAUGE,
            interferencias=[], paredes_detectadas=2 * len(rails), canto_mm2=round(foot.area(), 2),
            apoyo_total_porcentaje=round(total, 2), reparto_porcentaje=support))
    return rows


def structure_checks(cat, world, physical, c, out):
    g, g9 = c['geometria'], read(ROOT / p9.CONFIG)['geometria']
    passages, sections = passage_checks(g, cat, world, out), section_checks(g, world)
    splices, bodies = splice_checks(g, g9, cat, world)
    seats, bearings, nuts = fastener_checks(g, cat, world, physical)
    walls, necks = wall_checks(g, cat, world), neck_checks(g, world)
    glass = glass_checks(g, cat, world, physical, out)
    counts = (len(passages), len(sections), len(splices), len(bodies), len(seats), len(bearings), len(nuts),
              len(walls), len(necks), len(glass))
    if counts != (5, 4, 10, 2, 46, 6, 34, 34, 12, 2):
        raise ValueError('Comprobaciones de estructura incompletas: ' + str(counts))
    return dict(pasos_puentes=passages, secciones_puentes=sections, empalmes=splices, cuerpos_unidos=bodies,
        fijaciones=seats, apoyos_avellanado=bearings, inserciones_tuercas=nuts, paredes_tuercas=walls,
        cuellos_zocalos=necks, asientos_vidrio=glass,
        pasos_abiertos_m12=[p['id'] for p in passages if p['resultado'] == 'abierto'],
        pasos_finos_m12=[p['id'] for p in passages if p['resultado'] == 'fino'],
        labios_finos_m12=[w['id'] for w in walls if w['resultado'] == 'fino'],
        criterios=dict(pared_minima_mm=WALL, apoyo_total_minimo_porcentaje=p9.SEAT_TOTAL,
            apoyo_propio_minimo_porcentaje=p9.SEAT_OWN, lineas_de_extrusion_supuestas_mm=.4),
        retirada_del_suelo_completo_validada=False, acceso_herramienta_validado=False, rigidez_validada=False,
        union_del_vidrio_validada=False, impresion_validada=False)


def generate(active, c, base):
    out = ROOT / OUTPUT
    out.mkdir(parents=True, exist_ok=True)
    dump(out / 'parametros-resueltos.json', c)
    ncfg, hcfg = copy.deepcopy(base['boquillas']), copy.deepcopy(base['campana'])
    ncfg['salida'], hcfg['salida'] = OUTPUT + '/boquillas', OUTPUT + '/campana'
    print('Reconstruyendo 75 piezas analíticas: boquillas, campana, distribuidor, soportes, mástiles, '
          'extremos de aire, base, suelo y estructura bajo el suelo…', flush=True)
    p1.generate(active, ncfg)
    nr = p1.verify(active, ncfg)
    p2.generate(active, hcfg)
    hr = p2.verify(active, hcfg)
    cat, world, refs = p2.reference_assembly(active)
    solids, pockets = module_solids(c, cat)
    c7, c8, c9 = read(ROOT / p7.CONFIG), read(ROOT / p8.CONFIG), read(ROOT / p9.CONFIG)
    tiles = set(p9.tile_names(c9['geometria']))
    folders = {**{row['id']: 'mastiles/' for row in c7['geometria']['mastiles']},
               **{part['id']: 'extremos/' for part in c8['geometria']['piezas']},
               **{name: name.split('_')[0] + '/' for name in tiles},
               **{name: 'estructura/' for name in part_names(c['geometria'])}}
    analytic, checks = {}, []
    entries = []
    for folder in ('distribuidor', 'mastiles', 'extremos', 'base', 'suelo', 'estructura'):
        (out / folder).mkdir(exist_ok=True)
    for name, solid in solids.items():
        folder = folders.get(name, 'distribuidor/')
        step, stl = folder + name + '.step', folder + name + '.stl'
        cq.exporters.export(solid, str(out / step))
        mesh = export_mesh(solid, out / stl)
        loaded = cq.importers.importStep(str(out / step)).val()
        checks.append((p6.part_check if folder in ('distribuidor/', 'mastiles/', 'extremos/') else part_check)(
            name, solid, loaded, mesh, world[name]))
        analytic[name] = (solid, mesh)
        entries.append(dict(id=name, tipo='solido_parametrico', step=step, stl=stl,
            local_a_mundo_mm=np.eye(4).tolist()))
    for spec in ncfg['boquillas']:
        name = spec['id']
        solid = cq.importers.importStep(str(out / 'boquillas' / (name + '.step'))).val()
        mesh = trimesh.load_mesh(out / 'boquillas' / (name + '.stl')).apply_translation(spec['centro_entrada_mm'])
        solid = solid.translate(tuple(spec['centro_entrada_mm']))
        analytic[name] = (solid, mesh)
        entries.append(dict(id=name, tipo='solido_parametrico', step='boquillas/' + name + '.step',
            stl='boquillas/' + name + '.stl', local_a_mundo_mm=trimesh.transformations.translation_matrix(
                spec['centro_entrada_mm']).tolist()))
    solid = cq.importers.importStep(str(out / 'campana/campana_deposito.step')).val()
    mesh = trimesh.load_mesh(out / 'campana/campana_deposito.stl')
    analytic['campana_deposito'] = (solid, mesh)
    entries.append(dict(id='campana_deposito', tipo='solido_parametrico', step='campana/campana_deposito.step',
        stl='campana/campana_deposito.stl', local_a_mundo_mm=np.eye(4).tolist()))
    native = cq.Assembly(name='GTWIND_C3_P10_subconjunto_75_solidos')
    for name, (solid, _) in analytic.items():
        native.add(solid, name=name)
    native.export(str(out / 'subconjunto-75-piezas.step'))
    loaded = cq.importers.importStep(str(out / 'subconjunto-75-piezas.step')).val()
    # The six plates share one volume and the plinths two: placement is told apart by bounds, as in P9.
    positions = p9.native_placement(loaded, {n: m for n, (_, m) in analytic.items()},
                                    {n: s.Volume() for n, (s, _) in analytic.items()},
                                    tiles | set(part_names(c['geometria'])))
    if len(loaded.Solids()) != 75 or not loaded.isValid():
        raise ValueError('STEP integrado P10 incompleto')
    world.update({n: m for n, (_, m) in analytic.items()})
    for inst in cat['instancias']:
        if inst['id'] in analytic:
            continue
        src = ROOT / active['mecanica']['salida'] / '3d' / (inst['pieza'] + '.stl')
        dst = out / 'referencias-m12' / src.name
        dst.parent.mkdir(exist_ok=True)
        shutil.copyfile(src, dst)
        if sha(src) != sha(dst):
            raise ValueError('Malla histórica alterada')
        entries.append(dict(id=inst['id'], tipo='malla_referencia_m12', stl='referencias-m12/' + src.name,
            sha256=sha(src), local_a_mundo_mm=inst['stl_a_mundo_mm']))
    if len(entries) != 97:
        raise ValueError('Catálogo P10 incompleto')
    print('Comprobando montaje de 97 piezas, 18 servicios, seis conexiones, mástiles, pasos de aire, base, suelo, '
          'empalmes, puentes y zócalos…', flush=True)
    physical = p4.physical_refs(refs)
    installed = p4.installed_checks(world, physical)
    services = p4.service_checks(world, physical)
    capture, maintenance = p4.guide_checks(cat, world)
    hood_reference = p2.reference_assembly(active)[1]['campana_deposito']
    hood_checks = p2.digital_checks(active, hcfg, analytic['campana_deposito'][0],
        world['campana_deposito'], assembly=(cat, {**world, 'campana_deposito': hood_reference}, refs))
    maintenance.append(dict(id='campana_deposito', **hood_checks['mantenimiento']))
    nozzle_lumens = []
    for spec, d in zip(ncfg['boquillas'], ncfg['parametros']['colas_mm']):
        probe = export_mesh(p1.lumen_probe(ncfg['parametros'], d), out / 'sonda-boquilla.stl')
        probe.apply_translation(spec['centro_entrada_mm'])
        nozzle_lumens.append(dict(id=spec['ramal'], cola_mm=d,
            interferencias=intersections(probe, {**world, **physical})))
    p4.reject_hits(nozzle_lumens, 'Boquilla instalada bloqueada')
    module = p6.module_checks(world, physical, c, pockets, out)
    supports = p6.support_checks(cat, world, physical, read(ROOT / p6.CONFIG), out)
    masts = p7.mast_checks(cat, world, physical, c7, out)
    ends = p8.end_checks(cat, world, physical, c8, out)
    floor = p9.floor_checks(cat, world, physical, c9, out)
    structure = structure_checks(cat, world, physical, c, out)
    scene = trimesh.load(ROOT / active['mecanica']['salida'] / '3d/vitrina-ensamblada.glb', force='scene')
    for name, (_, mesh) in analytic.items():
        _, geometry = scene.graph[name]
        scene.delete_geometry(geometry)
        new = mesh.copy().apply_scale(.001)
        new.visual.vertex_colors = [34, 147, 169, 255]
        scene.add_geometry(new, node_name=name, geom_name=name)
    scene.metadata.update(revision='C3-P10', units='m', fabricacion_liberada=False)
    scene.export(out / 'conjunto-p10.glb')
    exported = trimesh.load(out / 'conjunto-p10.glb', force='scene')
    if set(exported.graph.nodes_geometry) != set(world) | set(refs) or not np.allclose(
            exported.bounds, [[0, 0, 0], [.4, .24, .21]], atol=1e-6):
        raise ValueError('GLB incompleto o dimensiones exteriores distintas')
    for name, mesh in {**world, **refs}.items():
        transform, geometry = exported.graph[name]
        restored = exported.geometry[geometry].copy().apply_transform(transform).apply_scale(1000)
        # Same float32 allowance as P8 and P9.
        if (not np.allclose(mesh.bounds, restored.bounds, atol=.0004)
                or abs(mesh.volume - restored.volume) > max(.15, p8.GLB_ROUNDING * mesh.area)):
            raise ValueError('Paridad GLB divergente: ' + name)
    air = p1.hydraulic(active, ncfg)
    air.update(revision='C3-P10', geometria='C3-P10', cinco_boquillas_simultaneas=True)
    if air['colas_mm'] != [r['cola_mm'] for r in nozzle_lumens]:
        raise ValueError('Lista T1–T5 divergente entre cálculo y CAD')
    dump(out / 'comparacion-aire.json', air)
    dump(out / 'catalogo.json', dict(revision='C3-P10', piezas=entries, piezas_parametricas=75,
        piezas_malla_referencia=22, fijaciones=cat['fijaciones'], cubierta_transparente=cat['cubierta_transparente'],
        step_subconjunto='subconjunto-75-piezas.step', glb='conjunto-p10.glb',
        unidades_step='mm', unidades_stl='mm', unidades_glb='m', sustituye_montaje=False))
    report = dict(revision='C3-P10', comprobaciones_superadas=True, piezas=97, piezas_parametricas=75,
        referencias_impresas_preservadas=22, solidos_step_recargados=75, posiciones_step=positions,
        fijaciones=len(cat['fijaciones']), colisiones=installed, servicios=services,
        sondas_boquillas=nozzle_lumens, captura_boquillas=capture, mantenimiento=maintenance,
        modulo=module, soportes=supports, mastiles=masts, extremos=ends, base_suelo=floor, estructura=structure,
        piezas_reconstruidas=checks, boquillas=nr, campana={**hr, **hood_checks},
        paridad_glb_nodos=sorted(exported.graph.nodes_geometry), encaje_fisico_validado=False,
        tolerancias_fabricacion_validadas=False, desconexion_inicial_validada=False,
        sustituye_montaje=False, fabricacion_liberada=False, niebla='OFF', ensayos_fisicos=0)
    dump(out / 'verificacion-conjunto.json', report)
    # Reuse the established offline renderer, adjusting all labels and links.
    p4.prepare_viewer(out, world, refs, analytic, report)
    html = (out / 'visor-conjunto.html').read_text().replace('C3-P4', 'C3-P10')
    html = html.replace('Cinco boquillas y campana candidatas en M12',
                        '75 piezas editables en M12, con la estructura bajo el suelo')
    html = html.replace('Seis piezas nuevas', '75 piezas editables')
    html = html.replace('cinco boquillas y campana paramétricas. Negro: 91 piezas',
                        '75 piezas paramétricas. Negro: 22 piezas')
    html = html.replace('Seis sólidos STEP recargados', '75 sólidos STEP recargados')
    html = html.replace('seis operaciones de mantenimiento', '27 operaciones de mantenimiento')
    html = html.replace('subconjunto-seis-piezas.step', 'subconjunto-75-piezas.step')
    html = html.replace('STEP de seis piezas', 'STEP de 75 piezas').replace('conjunto-p4.glb', 'conjunto-p10.glb')
    html = html.replace('<option value="candidate">', '<option value="candidate" selected>')
    ends_pattern = '|'.join(sorted(p['id'] for p in c8['geometria']['piezas']))
    frame_pattern = '|'.join(sorted(part_names(c['geometria'])))
    html = html.replace('</select>', '<option value="frame">Estructura bajo el suelo</option>'
        '<option value="floor">Base y suelo</option>'
        '<option value="air">Entrada y salida de aire</option>'
        '<option value="masts">Mástiles y sus salidas</option>'
        '<option value="supports">Doce soportes</option>'
        '<option value="module">Distribuidor y cuna</option></select>')
    html = html.replace("if(mode==='candidate')", "if(mode==='frame')return /^(" + frame_pattern + ")$/.test(o.name);"
        "if(mode==='floor')return /^(base_|suelo_camara_)/.test(o.name);"
        "if(mode==='air')return /^(" + ends_pattern + ")$/.test(o.name);"
        "if(mode==='masts')return /^(mastil_boquillas_|guia_tubo_|tapa_guia_|boquilla_)/.test(o.name);"
        "if(mode==='supports')return /^(cuna_distribuidor|marco_distribuidor|guia_tubo_|tapa_guia_)/.test(o.name);"
        "if(mode==='module')return /^(n2_|cuna_distribuidor|marco_distribuidor)/.test(o.name);if(mode==='candidate')")
    # The chassis hides everything from the side: the views that include it, and the frame, start from above.
    html = html.replace('const ca=Math.cos(angle),sa=Math.sin(angle),',
        "const turn=['candidate','services','floor','frame'].includes(document.getElementById('mode').value)?1.25:0,"
        "ca=Math.cos(angle+turn),sa=Math.sin(angle+turn),")
    html = html.replace('center=[200,120,105]', "center=document.getElementById('mode').value==='module'?[78,115,64]:"
        "document.getElementById('mode').value==='masts'?[41,120,139]:"
        "document.getElementById('mode').value==='supports'?[78,120,115]:"
        "document.getElementById('mode').value==='frame'?[200,120,60]:"
        "document.getElementById('mode').value==='floor'?[200,120,45]:[200,120,105]")
    html = html.replace('s=zoom/250*', "s=zoom*(document.getElementById('mode').value==='module'?3.5:"
        "document.getElementById('mode').value==='masts'?2.8:"
        "document.getElementById('mode').value==='supports'?1.5:"
        "document.getElementById('mode').value==='frame'?1.3:1)/250*")
    html = html.replace('comprobadas en los estados declarados.',
        'comprobadas en los estados declarados; 83 trayectorias nominales de tuerca libres en banco, nueve pasos '
        'de aire, catorce pasos de servicio de suelo y puentes, doce aberturas, diez empalmes y los dos asientos del '
        'vidrio. Diez tuercas, cuatro resaltes y dos apoyos de tornillo siguen declarados como incidencias de M12; '
        'P10 añade dos pasos que rompen pared, dos tabiques finos y doce labios de tuerca de 0,4 mm.')
    (out / 'visor-conjunto.html').write_text(html)
    (out / 'LEEME.md').write_text((ROOT / EDITABLE[-1]).read_text())
    return report


def input_names(active, c):
    return p4.input_names(active, c) | SOURCE_PATHS


def package(active, c):
    out = ROOT / OUTPUT
    names = input_names(active, c) | set(EDITABLE) | set(p4.EDITABLE) | set(p5.EDITABLE) | set(p6.EDITABLE) | set(
        p7.EDITABLE) | set(p8.EDITABLE) | set(p9.EDITABLE) | {
        CONFIG, 'AGENTS.md', 'gtwind.py', 'cad/proyecto.py', 'data/proyecto-activo.json',
        'cad/requirements-piloto.lock.txt', 'cad/requirements-piloto.txt'}
    names.update(str(p.relative_to(ROOT)) for p in out.rglob('*') if p.is_file()
                 and p.name not in (ZIP, 'manifest.json'))
    entries = [dict(ruta=n, sha256=sha(ROOT / n)) for n in sorted(names)]
    dump(out / 'manifest.json', dict(revision='C3-P10', archivos=entries,
        entorno='cad/requirements-piloto.lock.txt', fuentes_editables=True, fabricacion_liberada=False))
    with zipfile.ZipFile(out / ZIP, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in sorted(names | {OUTPUT + '/manifest.json'}):
            z.write(ROOT / n, n)
    import hashlib
    with zipfile.ZipFile(out / ZIP) as z:
        if z.testzip() is not None or any(hashlib.sha256(z.read(e['ruta'])).hexdigest() != e['sha256'] for e in entries):
            raise ValueError('Paquete P10 inconsistente')


def reproduce():
    out = ROOT / OUTPUT
    expected = read(out / 'verificacion-conjunto.json')
    air = read(out / 'comparacion-aire.json')
    with tempfile.TemporaryDirectory(prefix='gtwind-p10-repro-') as directory:
        work = Path(directory)
        with zipfile.ZipFile(out / ZIP) as z:
            z.extractall(work)
        shutil.rmtree(work / OUTPUT)
        fixture = work / 'outputs/registro-fixture.json'
        fixture.write_text('{"presion_pa":null,"caudal_l_min":0}\n')
        prior = fixture.read_bytes()
        command = [sys.executable, 'gtwind.py', 'estructura-parametrica']
        result = subprocess.run(command, cwd=work, capture_output=True, text=True)
        if result.returncode:
            raise RuntimeError(result.stdout + result.stderr)
        if expected != read(work / OUTPUT / 'verificacion-conjunto.json') or air != read(work / OUTPUT / 'comparacion-aire.json'):
            raise ValueError('Geometría, interfaces o cálculo P10 no reproducibles')
        saved = sha(work / OUTPUT / ZIP)
        with (work / 'cad/estructura_parametrica_p10.py').open('a') as f:
            f.write('\ndef structure_checks(*args):\n    raise ValueError("FALLO_INYECTADO_P10")\n')
        failed = subprocess.run(command, cwd=work, capture_output=True, text=True)
        if failed.returncode == 0 or 'FALLO_INYECTADO_P10' not in failed.stderr:
            raise ValueError('Fallo de comprobación no rechazado')
        if read(work / OUTPUT / 'verificacion-flujo.json')['resultado'] != 'fallido' or any(
                (work / OUTPUT / n).exists() for n in APPROVALS if n != 'verificacion-flujo.json'):
            raise ValueError('Fallo conserva aprobaciones antiguas')
        if fixture.read_bytes() != prior or not any(sha(p) == saved for p in (work / 'outputs/historico').glob('*.zip')):
            raise ValueError('Registro o entrega anterior no preservados')
    dump(out / 'verificacion-reproduccion.json', dict(revision='C3-P10', reconstruccion_desde_zip=True,
        geometria_e_interfaces_recalculadas=True, calculo_identico=True,
        registro_cero_y_null_preservado=True, fallo_inyectado_sin_aprobaciones=True,
        entrega_anterior_archivada=True, fabricacion_liberada=False))


def run(browser=False, reconstruction=False):
    from gtwind import records, archive_delivery
    active, c, base = resolve_inputs()
    out = ROOT / OUTPUT
    inputs = input_names(active, c) | set(EDITABLE) | {CONFIG, 'data/proyecto-activo.json', 'gtwind.py', 'cad/proyecto.py'}
    before = {n: sha(ROOT / n) for n in inputs}
    preserved = records()
    started = time.monotonic()
    archive_delivery(out, ZIP)
    out.mkdir(parents=True, exist_ok=True)
    for n in APPROVALS:
        (out / n).unlink(missing_ok=True)
    try:
        report = generate(active, c, base)
        floor, ends, structure = report['base_suelo'], report['extremos'], report['estructura']
        blocked = ends['tuercas_sin_trayectoria_m12'] + floor['tuercas_sin_trayectoria_m12']
        subprocess.run([sys.executable, 'tests/estructura_p10_test.py'], cwd=ROOT, check=True)
        if browser:
            subprocess.run([os.environ.get('GTWIND_NODE', 'node'), 'tests/estructura_p10_visor_test.cjs'], cwd=ROOT, check=True)
        result = dict(revision='C3-P10', resultado='superado', piezas=97, piezas_parametricas=75,
            piezas_m12_preservadas=22, servicios=18, puertos=6, pasos_aire=9, pasos_suelo=9, pasos_puentes=5,
            aberturas=12, empalmes=10, asientos_vidrio=2,
            operaciones_mantenimiento=27, inserciones_tuercas=93 - len(blocked), tuercas_sin_trayectoria_m12=blocked,
            resaltes_sin_union_m12=floor['resaltes_sin_union_m12'], apoyos_reducidos_m12=floor['apoyos_reducidos_m12'],
            huecos_heredados_m12=len(floor['huecos_heredados']),
            pasos_abiertos_m12=structure['pasos_abiertos_m12'], pasos_finos_m12=structure['pasos_finos_m12'],
            labios_finos_m12=len(structure['labios_finos_m12']),
            fuentes_preservadas=True, registros_preservados=len(preserved),
            navegador_verificado=browser, reconstruccion_desde_zip=False,
            fabricacion_liberada=False, niebla='OFF', ensayos_fisicos=0)
        if records() != preserved or any(sha(ROOT / n) != h for n, h in before.items()):
            raise ValueError('Referencias o registros alterados durante P10')
        dump(out / 'verificacion-flujo.json', result)
        package(active, c)
        if reconstruction:
            reproduce()
            result['reconstruccion_desde_zip'] = True
        if records() != preserved or any(sha(ROOT / n) != h for n, h in before.items()):
            raise ValueError('Referencias o registros alterados durante el empaquetado P10')
        result['segundos'] = round(time.monotonic() - started, 2)
        dump(out / 'verificacion-flujo.json', result)
        package(active, c)
        print(json.dumps({**result, 'paquete': OUTPUT + '/' + ZIP}, ensure_ascii=False, indent=2))
    except Exception as error:
        for n in APPROVALS:
            (out / n).unlink(missing_ok=True)
        for sub in ('boquillas', 'campana'):
            (out / sub / 'verificacion-cad.json').unlink(missing_ok=True)
        dump(out / 'verificacion-flujo.json', dict(revision='C3-P10', resultado='fallido',
            error=str(error), fabricacion_liberada=False, niebla='OFF'))
        raise
