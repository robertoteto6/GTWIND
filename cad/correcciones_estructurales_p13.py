"""P13: corrections of the structural weaknesses that P8, P9 and P10 declared on M12.

World coordinates in mm. The P8, P9 and P10 configurations stay immutable: each correction is a
list of declared patches applied to copies of them, plus the nuts it moves in a copy of the M12
catalogue. Every check of P8–P10 is then repeated on the corrected parts with the M12 declarations
withdrawn, so a weakness that survives a correction stops the delivery. Only the parts that a
correction names may change, and only inside the zones it declares.
"""
import argparse
import copy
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

sys.path.insert(0, str(Path(__file__).resolve().parent))
from proyecto import ROOT, read, dump, sha, check_sources
import boquillas_parametricas as p1
import campana_parametrica as p2
import conjunto_parametrico_p4 as p4
import distribuidor_parametrico_p5 as p5
import soportes_parametricos_p6 as p6
import mastiles_parametricos_p7 as p7
import extremos_parametricos_p8 as p8
import base_suelo_parametricos_p9 as p9
import estructura_parametrica_p10 as p10
from recorridos_c3 import intersections

CONFIG = 'data/correcciones-estructurales-p13.json'
OUTPUT = 'outputs/correcciones-estructurales-p13-20261014'
ZIP = 'correcciones-estructurales-c3-p13.zip'
GUIA = 'docs/58-correcciones-estructurales-c3-p13.md'
SOURCE_PATHS = p10.SOURCE_PATHS | {p10.CONFIG, 'cad/estructura_parametrica_p10.py'}
PROPIAS = (CONFIG, GUIA, 'cad/correcciones_estructurales_p13.py', 'cad/proyecto.py', 'tests/correcciones_p13_test.py')
APROBACIONES = (ZIP, 'manifest.json', 'verificacion-flujo.json', 'verificacion-conjunto.json', 'correcciones.json',
                'verificacion-fallos.json', 'verificacion-reproduccion.json')
COMPARADOS = ('correcciones.json', 'verificacion-conjunto.json', 'secciones-correcciones.svg')
WALL, GAUGE = p10.WALL, p8.GAUGE
NOISE = .05  # mm3: pieces of a symmetric difference below this are tessellation, not geometry
ZONE = .05  # mm allowed outside a declared zone, for the same reason
EXTERIOR = [[0, 0, 0], [400, 240, 210]]


def resolve(path=None):
    c = read(path or ROOT / CONFIG)
    for key, value in dict(revision='C3-P13', referencia='C3-M12', electronica='C3-E1', base='C3-P10',
            unidades='mm', salida=OUTPUT, sustituye_montaje=False, fabricacion_liberada=False,
            niebla_habilitada=False).items():
        if c.get(key) != value or (value is False and c.get(key) is not False):
            raise ValueError('P13: referencia, salida, unidades o permisos incompatibles: ' + key)
    if {e['ruta'] for e in c['fuentes']} != SOURCE_PATHS:
        raise ValueError('Cierre de fuentes P13 incompleto')
    check_sources(c['fuentes'])
    active, c10, base = p10.resolve_inputs()  # also resolves P9, P8 and P7 against their M12 references
    configs = dict(p8=read(ROOT / p8.CONFIG), p9=read(ROOT / p9.CONFIG), p10=c10)
    out = ROOT / OUTPUT
    if out.exists() and any(out.iterdir()) and (not (out / 'verificacion-flujo.json').exists()
            or read(out / 'verificacion-flujo.json').get('revision') != 'C3-P13'):
        raise ValueError('Salida P13 ocupada por otro estudio')
    return active, c, base, configs


def locate(node, key):
    """Index of a list item matched by its fields, or a key that must already exist."""
    if isinstance(key, dict):
        found = [i for i, item in enumerate(node) if all(item.get(k) == v for k, v in key.items())]
        if len(found) != 1:
            raise ValueError('Parche con ruta ambigua o ausente: ' + json.dumps(key, ensure_ascii=False))
        return found[0]
    if isinstance(node, list) and isinstance(key, int) and 0 <= key < len(node) or isinstance(node, dict) and key in node:
        return key
    raise ValueError('Parche con ruta ausente: ' + str(key))


def declarations(node, path=()):
    """Every M12 weakness still declared anywhere in a configuration."""
    found = []
    if isinstance(node, dict):
        for key, value in node.items():
            if (key.startswith('incidencia') or key == 'huecos_heredados') and value:
                found.append('/'.join(map(str, path + (key,))))
            found += declarations(value, path + (key,))
    elif isinstance(node, list):
        for i, value in enumerate(node):
            found += declarations(value, path + (i,))
    return found


def apply(c, configs, cat, physical):
    """Patched copies of P8–P10, of the catalogue and of the nut references. Nothing is edited in place."""
    configs, cat, physical = copy.deepcopy(configs), copy.deepcopy(cat), dict(physical)
    for fix in c['correcciones']:
        for patch in fix['parches']:
            node = configs[patch['config']]
            for key in patch['ruta'][:-1]:
                node = node[locate(node, key)]
            last = patch['ruta'][-1]
            if patch.get('borrar'):
                del node[locate(node, last)]
            elif patch.get('nuevo'):
                if last in node:
                    raise ValueError('Parche nuevo sobre una clave existente: ' + fix['id'])
                node[last] = patch['valor']
            else:
                last = locate(node, last)
                if node[last] == patch['valor']:
                    raise ValueError('Parche sin efecto: ' + fix['id'])
                node[last] = patch['valor']
        if 'tuercas' in fix:
            spec, moved = fix['tuercas'], 0
            for f in cat['fijaciones']:
                if f['grupo'] == spec['grupo']:
                    f['tuerca_inicio_mm'] = [round(a + b, 6) for a, b in zip(f['tuerca_inicio_mm'], spec['desplaza_mm'])]
                    physical[f['tuerca']] = physical[f['tuerca']].copy().apply_translation(spec['desplaza_mm'])
                    moved += 1
            if not moved:
                raise ValueError('Tuercas sin fijaciones: ' + spec['grupo'])
    left = [name + ':' + d for name, cfg in configs.items() for d in declarations(cfg['geometria'])]
    if left:
        raise ValueError('Incidencias M12 sin corregir: ' + ', '.join(left))
    return configs, cat, physical


def structural_solids(configs, cat):
    """The 44 parts that P8, P9 and P10 rebuild, from the given configurations."""
    solids = {**p8.end_solids(configs['p8'], cat), **p9.base_floor_solids(configs['p9'], cat),
              **p10.structure_solids(configs['p10'], cat)}
    if len(solids) != 44:
        raise ValueError('Piezas estructurales incompletas')
    return solids


def fixed_parts(active, base, cat, folder):
    """The 31 parts that no correction touches, rebuilt as P10 does; meshes in world coordinates."""
    ncfg, hcfg = copy.deepcopy(base['boquillas']), copy.deepcopy(base['campana'])
    ncfg['salida'], hcfg['salida'] = str(folder.relative_to(ROOT) / 'boquillas'), str(folder.relative_to(ROOT) / 'campana')
    p1.generate(active, ncfg)
    p2.generate(active, hcfg)
    solids, pockets = p7.module_solids(read(ROOT / p7.CONFIG), cat)
    meshes = {name: p6.export_mesh(solid, folder / (name + '.stl')) for name, solid in solids.items()}
    for spec in ncfg['boquillas']:
        meshes[spec['id']] = trimesh.load_mesh(folder / 'boquillas' / (spec['id'] + '.stl')).apply_translation(spec['centro_entrada_mm'])
    meshes['campana_deposito'] = trimesh.load_mesh(folder / 'campana/campana_deposito.stl')
    if len(meshes) != 31:
        raise ValueError('Piezas sin corregir incompletas')
    return meshes, pockets, ncfg, hcfg


def manifold(mesh):
    return manifold3d.Manifold(manifold3d.Mesh(vert_properties=np.asarray(mesh.vertices, np.float32),
                                               tri_verts=np.asarray(mesh.faces, np.uint32)))


def change_checks(c, before, after, old, new):
    """Only the declared parts change, every one of them changes, and only inside the zones declared for it."""
    zones = {}
    for fix in c['correcciones']:
        if set(fix['zonas']) != set(fix['piezas']):
            raise ValueError('Corrección sin zona para cada pieza: ' + fix['id'])
        for name, boxes in fix['zonas'].items():
            zones.setdefault(name, []).extend((fix['id'], box) for box in boxes)
    rows = []
    for name in sorted(after):
        moved = abs(after[name].Volume() - before[name].Volume()) > 1e-6 or not np.allclose(
            p2.bounds(after[name]), p2.bounds(before[name]), atol=1e-6)
        if name not in zones:
            if moved:
                raise ValueError('Pieza cambiada sin corrección que la declare: ' + name)
            continue
        if not moved:
            raise ValueError('Corrección sin efecto en una pieza declarada: ' + name)
        a, b = manifold(old[name]), manifold(new[name])
        pieces = [p for p in ((b - a).decompose() + (a - b).decompose()) if p.volume() > NOISE]
        outside = []
        for piece in pieces:
            lo, hi = np.array(piece.bounding_box()[:3]), np.array(piece.bounding_box()[3:])
            if not any(np.all(lo >= np.array(o) - ZONE) and np.all(hi <= np.array(o) + s + ZONE) for _, (s, o) in zones[name]):
                outside.append(dict(desde_mm=np.round(lo, 3).tolist(), hasta_mm=np.round(hi, 3).tolist(),
                                    volumen_mm3=round(piece.volume(), 3)))
        if outside:
            raise ValueError('Cambio fuera de las zonas declaradas: ' + name + ' ' + json.dumps(outside[:4]))
        added, removed = (b - a).volume(), (a - b).volume()
        rows.append(dict(id=name, correcciones=sorted({fix for fix, _ in zones[name]}),
            volumen_antes_mm3=round(before[name].Volume(), 3), volumen_despues_mm3=round(after[name].Volume(), 3),
            material_anadido_mm3=round(added, 3), material_retirado_mm3=round(removed, 3),
            limites_antes_mm=np.round(p2.bounds(before[name]), 4).tolist(),
            limites_despues_mm=np.round(p2.bounds(after[name]), 4).tolist(), dentro_de_zonas=True))
    if {r['id'] for r in rows} != set(zones):
        raise ValueError('Pieza declarada sin reconstruir: ' + ', '.join(sorted(set(zones) - {r['id'] for r in rows})))
    return rows


def notch_ligament(section, centre, radius, direction, edge, gross, reach=10):
    """Widest ring of material around a passage that opens to an edge: the open side counts as outside."""
    sign, axis = direction
    half = radius + p10.EDGE
    lo, hi = list(centre), list(centre)
    lo[1 - axis], hi[1 - axis] = centre[1 - axis] - half, centre[1 - axis] + half
    far = edge + sign * (reach + 1)
    lo[axis], hi[axis] = min(centre[axis], far), max(centre[axis], far)
    shape = p10.circle(centre, half) + manifold3d.CrossSection([[(lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1])]])
    (g0, g1), (h0, h1) = gross
    world = manifold3d.CrossSection([[(g0 - 50, g1 - 50), (h0 + 50, g1 - 50), (h0 + 50, h1 + 50), (g0 - 50, h1 + 50)]])
    filled = section + (world - manifold3d.CrossSection([[(g0, g1), (h0, g1), (h0, h1), (g0, h1)]]))
    low, high = 0, reach
    for _ in range(40):
        mid = (low + high) / 2
        ring = shape.offset(mid, manifold3d.JoinType.Round, 2.0, 180) - shape
        if (ring - filled).area() < 1e-6:
            low = mid
        else:
            high = mid
    return low


def notch_checks(c, cat, world, out):
    """A passage that a correction turns into an open notch: gauge free to the edge, side walls found and measured."""
    ports, rows = {p['id']: p for p in cat['pasos_servicios']}, []
    spec10 = read(ROOT / p10.CONFIG)['geometria']['pasos_puentes']
    (z0, z1), zw = spec10['z_mm'], spec10['testigo_z_mm']
    for spec in c['muescas']:
        port, part = ports[spec['paso']], world[spec['pieza']]
        if port['puente'] != spec['pieza']:
            raise ValueError('Muesca en una pieza distinta de su puente: ' + spec['paso'])
        (cx, cy), d, axis, sign = port['centro_xy_mm'], port['paso_mm'], spec['eje'], spec['sentido']
        span = abs(spec['canto_mm'] - port['centro_xy_mm'][axis]) + 2
        size, centre = np.array([d - 2 * GAUGE] * 2 + [z1 - z0], float), np.array([cx, cy, (z0 + z1) / 2])
        size[axis], centre[axis] = span, port['centro_xy_mm'][axis] + sign * span / 2
        probe = trimesh.util.concatenate([trimesh.creation.box(extents=size).apply_translation(centre),
                                          p9.disc(d - 2 * GAUGE, z1 - z0, (cx, cy, z0))])
        probe.export(out / 'sonda-muesca.stl')
        if intersections(probe, {spec['pieza']: part}):
            raise ValueError('Muesca bloqueada: ' + spec['paso'])
        for side in (-1, 1):
            witness = np.array([cx, cy, zw], float)
            witness[1 - axis] += side * (d / 2 + GAUGE)
            witness[axis] += sign * (span - 2) / 2
            box = trimesh.creation.box(extents=[.2 if k == 1 - axis else (span - 2 if k == axis else 1) for k in range(3)])
            if not intersections(box.apply_translation(witness), {spec['pieza']: part}, threshold=.002):
                raise ValueError('Pared de muesca no detectada: ' + spec['paso'])
        lo, hi = part.bounds
        levels = np.arange(lo[2] + .25, hi[2], .5)
        widths = [notch_ligament(p10.cross(part, 2, float(z)), (cx, cy), d / 2, (sign, axis), spec['canto_mm'],
                                 (lo[:2], hi[:2])) for z in levels]
        least = min(widths)
        if least < WALL:
            raise ValueError('Pared de muesca por debajo del criterio: ' + spec['paso'])
        rows.append(dict(id=spec['paso'], pieza=spec['pieza'], abierta_hacia='XY'[axis] + ('+' if sign > 0 else '-'),
            diametro_sonda_mm=round(d - 2 * GAUGE, 3), interferencias=[], paredes_detectadas=2,
            pared_minima_mm=round(least, 3), resultado='muesca', motivo=spec['motivo']))
    return rows


def closure_checks(holes, world, witnesses):
    """Each obsolete hole that P9 declared is now solid where only it removed material, and nothing reaches the chamber."""
    tiles, rows = {n: m for n, m in world.items() if n.startswith('suelo_camara_')}, []
    for spec in holes:
        centre, d, witness = spec['centro_xy_mm'], spec['diametro_mm'], witnesses.get(spec['id'], spec['testigo'])
        probe = p9.disc(witness['diametro_mm'], witness['altura_mm'], witness['centro_mm'])
        filled = sum(h['volumen_interseccion_mm3'] for h in intersections(probe, tiles, threshold=0)) / probe.volume * 100
        column = p9.disc(d, 4, (*centre, 86))
        void = column.volume - sum(h['volumen_interseccion_mm3'] for h in intersections(column, tiles, threshold=0))
        if filled < 99.5:  # a 96-sided witness inside solid material reads 99.8 %
            raise ValueError('Hueco heredado sin cerrar: ' + spec['id'])
        rows.append(dict(id=spec['id'], origen=spec['origen'], centro_xy_mm=centre, diametro_mm=d,
            testigo_lleno_porcentaje=round(filled, 2), vacio_restante_mm3=round(void, 3),
            vacio_restante_porcentaje=round(void / column.volume * 100, 2), resultado='cerrado'))
    return rows


def floor_checks(c, cat, world, physical, c9, holes, out):
    g, fix = c9['geometria'], {f['id']: f for f in cat['fijaciones']}
    passages, openings = p9.passage_checks(g, cat, world, out), p9.opening_checks(g, world, out)
    seats, bearings, nuts = p9.fastener_checks(g, cat, world, physical)
    joints, closed = p9.joint_checks(g, world), closure_checks(holes, world, c['testigos_de_cierre'])
    operations = [p9.service_check(spec, fix, world, physical) for spec in g['servicio']] + [p9.cover_check(g, world, physical)]
    counts = (len(passages), len(openings), len(seats), len(bearings), len(nuts), len(joints), len(closed), len(operations))
    if counts != (9, 12, 94, 88, 10, 12, 6, 2):
        raise ValueError('Comprobaciones de base y suelo incompletas: ' + str(counts))
    if {b['resultado'] for b in bearings} | {n['resultado'] for n in nuts} | {j['resultado'] for j in joints} != {'completo', 'libre', 'completa'}:
        raise ValueError('Base y suelo con apoyos, tuercas o resaltes sin corregir')
    return dict(pasos_servicio=passages, aberturas=openings, fijaciones=seats, apoyos_avellanado=bearings,
        inserciones_tuercas=nuts, uniones_resaltes=joints, huecos_cerrados=closed, mantenimiento=operations)


def structure_checks(c, cat, world, physical, c10, out):
    g, g9 = c10['geometria'], read(ROOT / p9.CONFIG)['geometria']
    notched = {spec['paso'] for spec in c['muescas']}
    ports = {p['id'] for p in cat['pasos_servicios'] if p.get('puente')} - notched
    passages, notches = p10.passage_checks(g, cat, world, out, only=ports), notch_checks(c, cat, world, out)
    splices, bodies = p10.splice_checks(g, g9, cat, world)
    seats, bearings, nuts = p10.fastener_checks(g, cat, world, physical)
    walls, necks = p10.wall_checks(g, cat, world), p10.neck_checks(g, world)
    glass, sections = p10.glass_checks(g, cat, world, physical, out), p10.section_checks(g, world)
    counts = (len(passages) + len(notches), len(sections), len(splices), len(bodies), len(seats), len(bearings),
              len(nuts), len(walls), len(necks), len(glass))
    if counts != (5, 4, 10, 2, 46, 6, 34, 34, 12, 2):
        raise ValueError('Comprobaciones de estructura incompletas: ' + str(counts))
    if {p['resultado'] for p in passages} != {'completo'} or {w['resultado'] for w in walls} != {'completo'}:
        raise ValueError('Estructura con pasos o labios sin corregir')
    return dict(pasos_puentes=passages, muescas=notches, secciones_puentes=sections, empalmes=splices,
        cuerpos_unidos=bodies, fijaciones=seats, apoyos_avellanado=bearings, inserciones_tuercas=nuts,
        paredes_tuercas=walls, cuellos_zocalos=necks, asientos_vidrio=glass)


def before_state(configs, cat, world, physical, out):
    """The same measurements on P10 as registered, with its declarations: what each correction starts from."""
    g8, g9, g10 = (configs[k]['geometria'] for k in ('p8', 'p9', 'p10'))
    fix = {f['id']: f for f in cat['fijaciones']}
    _, nuts8 = p8.fastener_checks(g8, fix, world, physical, groups={'caja_fan_a_base', 'descarga_a_base'})
    _, bearings, nuts9 = p9.fastener_checks(g9, cat, world, physical, groups={'suelo_a_base', 'registro_suelo'})
    return dict(tuercas_extremos=nuts8, apoyos_suelo=bearings, tuercas_registro=nuts9,
        resaltes=p9.joint_checks(g9, world), huecos=p9.leftover_checks(g9, world, physical),
        pasos=p10.passage_checks(g10, cat, world, out), secciones=p10.section_checks(g10, world),
        paredes=p10.wall_checks(g10, cat, world))


def number(value, digits=1):
    return ('%.*f' % (digits, value)).replace('.', ',')


def evidence(c, before, ends, floor, frame):
    """Before and after of every correction, on the measurement that declared it."""
    pick = lambda rows, ids: [r for r in rows if r['id'] in ids]
    after = lambda rows, name, key: next(r[key] for r in rows if r['id'] == name)
    hatch = {f'm11_registro_suelo_{k}' for k in (1, 2, 3, 4)}
    bosses = {f'resalte_registro_{k}' for k in (1, 2, 3, 4)}
    screws = {'suelo_base_2_1', 'suelo_base_2_2'}
    bridge, sides = {'ref_paso_tubo_2_25', 'ref_paso_tubo_2_55', 'ref_paso_tubo_2_80'}, {'ref_paso_cable_1_2', 'ref_paso_cable_2_2'}
    lips = {w['id'] for w in before['paredes'] if w['grupo'] == 'zocalos_a_suelo'}
    section = lambda rows: next(s for s in rows if s['id'] == 'puente_suelo_central_1')['seccion_minima_mm2']
    passages = {p['id']: p for p in frame['pasos_puentes'] + frame['muescas']}
    wall = lambda p: ('muesca abierta, pared de %s mm' % number(p['pared_minima_mm'])) if p['resultado'] == 'muesca' \
        else 'pared de %s mm' % number(p['ligamento_minimo_mm'])
    blocked = lambda n: 'bloqueada a %s mm de entrar' % number(n['bloqueo_desde_mm'], 2)
    nuts = lambda rows: 'entra libre' if rows == 'libre' else rows
    rows = dict(
        tuercas_descarga=[dict(id=n['id'], antes=blocked(n), despues=nuts(after(ends['inserciones_tuercas'], n['id'], 'resultado')))
                          for n in before['tuercas_extremos']],
        registro_suelo=[dict(id=j['id'], antes='%s %% de unión' % number(j['union_porcentaje']),
            despues='%s %% de unión' % number(after(floor['uniones_resaltes'], j['id'], 'union_porcentaje')))
            for j in pick(before['resaltes'], bosses)] + [dict(id=n['id'], antes=blocked(n),
            despues=nuts(after(floor['inserciones_tuercas'], n['id'], 'resultado'))) for n in pick(before['tuercas_registro'], hatch)],
        huecos_d1=[dict(id=h['id'], antes='%s %% abierto' % number(h['vacio_porcentaje'], 0),
            despues='cerrado: testigo lleno al %s %%' % number(after(floor['huecos_cerrados'], h['id'], 'testigo_lleno_porcentaje')))
            for h in before['huecos']] + [dict(id=b['id'], antes='apoyo de la cabeza al %s %%' % number(b['apoyo_total_porcentaje'], 0),
            despues='apoyo de la cabeza al %s %%' % number(after(floor['apoyos_avellanado'], b['id'], 'apoyo_total_porcentaje'), 0))
            for b in pick(before['apoyos_suelo'], screws)],
        puente_central=[dict(id=p['id'], antes='pared de %s mm' % number(p['ligamento_minimo_mm']), despues=wall(passages[p['id']]))
            for p in pick(before['pasos'], bridge)] + [dict(id='sección mínima del puente',
            antes='%s mm²' % number(section(before['secciones']), 0), despues='%s mm²' % number(section(frame['secciones_puentes']), 0))],
        puentes_laterales=[dict(id=p['id'], antes='pared de %s mm' % number(p['ligamento_minimo_mm']), despues=wall(passages[p['id']]))
            for p in pick(before['pasos'], sides)],
        labios_zocalos=[dict(id='doce labios sobre tuerca',
            antes=' / '.join(sorted({number(w['pared_cabeza_mm']) + ' mm' for w in pick(before['paredes'], lips)})),
            despues=' / '.join(sorted({number(w['pared_cabeza_mm']) + ' mm' for w in pick(frame['paredes_tuercas'], lips)})))])
    return [dict(id=fix['id'], titulo=fix['titulo'], origen=fix['origen'], defecto=fix['defecto'], correccion=fix['correccion'],
                 piezas=fix['piezas'], medidas=rows[fix['id']]) for fix in c['correcciones']]


PLANE = {0: (1, 2), 1: (0, 2), 2: (0, 1)}  # cut axis -> (horizontal, vertical) world axes of the drawing


def polygons(mesh, axis, level, window):
    """Section of a mesh inside a window, as polygons in the drawing's (horizontal, vertical) coordinates."""
    lo, hi = window
    cyclic = [(axis + 1) % 3, (axis + 2) % 3]  # coordinates that p10.cross returns
    swap = cyclic != list(PLANE[axis])
    corners = [(lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1])]
    box = manifold3d.CrossSection([[(b, a) for a, b in corners[::-1]] if swap else corners])  # kept counter-clockwise
    found = (p10.cross(mesh, axis, level) ^ box).to_polygons()
    return [[(b, a) for a, b in poly] for poly in found] if swap else found


VIEWS = (  # correction, title, parts drawn (first one dark), cut axis, level, window in drawing coordinates
    ('tuercas_descarga', 'Caja de descarga, corte X = 261 mm (Y horizontal, Z vertical)',
     ('caja_descarga_ventilador', 'base_2_1'), 0, 261, ((52, -1), (72, 32))),
    ('registro_suelo', 'Registro del suelo, corte Y = 101 mm (X horizontal, Z vertical)',
     ('suelo_camara_2_1', 'registro_suelo', 'suelo_camara_1_1'), 1, 101, ((124, 74), (156, 92))),
    ('huecos_d1', 'Losa del suelo en X = 200 mm, planta Z = 88 mm',
     ('suelo_camara_2_1', 'zocalo_oculto_1_2'), 2, 88, ((188, 0), (212, 24))),
    ('puente_central', 'Puente central 1, planta Z = 81 mm', ('puente_suelo_central_1',), 2, 81, ((22, 102), (62, 136))),
    ('puentes_laterales', 'Puente lateral 2, planta Z = 80,2 mm', ('puente_suelo_lateral_2',), 2, 80.2, ((246, 204), (288, 226))),
    ('labios_zocalos', 'Zócalo 1-1, corte X = 45 mm (Y horizontal, Z vertical)',
     ('zocalo_oculto_1_1', 'suelo_camara_1_1'), 0, 45, ((0, 79), (28, 91))))


def drawing(old, new, physical_old, physical_new, fixes):
    """Two sections per correction, P10 left and P13 right, with the M3 nuts in amber."""
    gap, width, tall, head = 24, 330, 210, 40
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" font-family="Helvetica,Arial,sans-serif">'
             % (2 * width + 3 * gap, 70 + len(VIEWS) * (tall + head + 30)),
             '<rect width="100%" height="100%" fill="#ffffff"/>',
             '<text x="%d" y="30" font-size="17" font-weight="bold">C3-P13 · correcciones estructurales de M12</text>' % gap,
             '<text x="%d" y="50" font-size="12" fill="#555">Izquierda: P10, igual que M12. Derecha: P13. '
             'Gris oscuro: pieza corregida; gris claro: piezas vecinas; ámbar: tuercas M3. Cotas en mm.</text>' % gap]
    y = 70
    for fix_id, title, names, axis, level, window in VIEWS:
        (a0, b0), (a1, b1) = window
        scale = min((width - 20) / (a1 - a0), (tall - 20) / (b1 - b0))
        origin = next(f for f in fixes if f['id'] == fix_id)['origen']
        parts.append('<text x="%d" y="%d" font-size="13" font-weight="bold">%s · %s</text>' % (gap, y + 16, title, origin))
        for col, (meshes, nuts, label) in enumerate(((old, physical_old, 'antes (P10)'), (new, physical_new, 'después (P13)'))):
            x0 = gap + col * (width + gap)
            ox, oy = x0 + 10, y + head + 10 + (b1 - b0) * scale
            to = lambda p: '%.2f,%.2f' % (ox + (p[0] - a0) * scale, oy - (p[1] - b0) * scale)
            parts.append('<rect x="%d" y="%d" width="%d" height="%.1f" fill="#f4f6f8" stroke="#d0d4da"/>'
                         % (x0, y + head, width, (b1 - b0) * scale + 20))
            parts.append('<text x="%d" y="%d" font-size="11" fill="#555">%s</text>' % (x0 + 4, y + head - 6, label))
            path = lambda mesh: ' '.join('M' + ' L'.join(map(to, poly)) + ' Z' for poly in polygons(mesh, axis, level, window))
            for k, name in enumerate(names[::-1]):  # neighbours first, the corrected part on top
                parts.append('<path d="%s" fill="%s" fill-rule="evenodd"/>' % (path(meshes[name]), '#4a525c' if k == len(names) - 1 else '#b9c0c8'))
            for name in sorted(nuts):
                mesh = nuts[name]
                if name.endswith('_tuerca') and mesh.bounds[0][axis] < level < mesh.bounds[1][axis] and polygons(mesh, axis, level, window):
                    parts.append('<path d="%s" fill="#e3a21a" fill-opacity=".9" fill-rule="evenodd"/>' % path(mesh))
            for value, horizontal in ((a0, True), (a1, True), (b0, False), (b1, False)):
                px, py = (ox + (value - a0) * scale, oy + 14) if horizontal else (ox - 8, oy - (value - b0) * scale + 4)
                parts.append('<text x="%.1f" y="%.1f" font-size="9" fill="#777" text-anchor="%s">%g</text>'
                             % (px, py, 'middle' if horizontal else 'end', value))
        y += tall + head + 30
    parts.append('</svg>')
    return '\n'.join(parts) + '\n'


def report_markdown(c, fixes, changes):
    lines = ['# C3-P13 · correcciones estructurales de M12', '',
             'Generado por `python3 gtwind.py correcciones-estructurales`; no se edita a mano. M12/N4 y C3-E1 siguen vigentes; fabricación no liberada; niebla OFF.', '']
    for fix in fixes:
        lines += ['## ' + fix['titulo'] + ' (' + fix['origen'] + ')', '',
                  '**Defecto.** ' + fix['defecto'], '', '**Corrección.** ' + fix['correccion'], '',
                  '| Elemento | Antes (P10) | Después (P13) |', '| --- | --- | --- |']
        lines += ['| %s | %s | %s |' % (m['id'], m['antes'], m['despues']) for m in fix['medidas']]
        lines.append('')
    lines += ['## Piezas que cambian', '', '| Pieza | Añadido mm³ | Retirado mm³ | Corrección |', '| --- | ---: | ---: | --- |']
    lines += ['| %s | %s | %s | %s |' % (r['id'], number(r['material_anadido_mm3']), number(r['material_retirado_mm3']),
                                         ', '.join(r['correcciones'])) for r in changes]
    lines += ['', 'Fuera de alcance:', ''] + ['- ' + n for n in c['fuera_de_alcance']] + ['']
    return '\n'.join(lines)


def generate(active, c, base, configs, out):
    active_cat, world, refs = p2.reference_assembly(active)
    physical = p4.physical_refs(refs)
    fixed_configs, cat, physical_new = apply(c, configs, active_cat, physical)
    with tempfile.TemporaryDirectory(prefix='gtwind-p13-mallas-', dir=ROOT / 'outputs') as directory:
        work = Path(directory)
        print('P13: reconstruyendo las 31 piezas sin cambios y las 44 de P8–P10, antes y después…', flush=True)
        fixed, pockets, ncfg, hcfg = fixed_parts(active, base, active_cat, work)
        before, after = structural_solids(configs, active_cat), structural_solids(fixed_configs, cat)
        (work / 'antes').mkdir()
        (work / 'despues').mkdir()
        old = {n: p6.export_mesh(s, work / 'antes' / (n + '.stl')) for n, s in before.items()}
        new = {n: p6.export_mesh(s, work / 'despues' / (n + '.stl')) for n, s in after.items()}
        changes = change_checks(c, before, after, old, new)
        world_old, world_new = {**world, **fixed, **old}, {**world, **fixed, **new}
        print('P13: midiendo P10 tal como está registrado…', flush=True)
        prior = before_state(configs, active_cat, world_old, physical, work)
        print('P13: repitiendo sobre las piezas corregidas el montaje, 18 servicios, mantenimiento y las '
              'comprobaciones de P8, P9 y P10…', flush=True)
        installed, services = p4.installed_checks(world_new, physical_new), p4.service_checks(world_new, physical_new)
        capture, maintenance = p4.guide_checks(cat, world_new)
        hood = p2.digital_checks(active, hcfg, cq.importers.importStep(str(work / 'campana/campana_deposito.step')).val(),
            world_new['campana_deposito'], assembly=(cat, {**world_new, 'campana_deposito': world['campana_deposito']}, refs))
        module = p6.module_checks(world_new, physical_new, None, pockets, work)
        supports = p6.support_checks(cat, world_new, physical_new, read(ROOT / p6.CONFIG), work)
        masts = p7.mast_checks(cat, world_new, physical_new, read(ROOT / p7.CONFIG), work)
        ends = p8.end_checks(cat, world_new, physical_new, fixed_configs['p8'], work)
        if ends['tuercas_sin_trayectoria_m12']:
            raise ValueError('Tuercas de extremos sin corregir: ' + ', '.join(ends['tuercas_sin_trayectoria_m12']))
        floor = floor_checks(c, cat, world_new, physical_new, fixed_configs['p9'], configs['p9']['geometria']['huecos_heredados'], work)
        frame = structure_checks(c, cat, world_new, physical_new, fixed_configs['p10'], work)
        everything = [m.bounds for m in {**world_new, **physical_new}.values()]
        exterior = [np.min([b[0] for b in everything], axis=0), np.max([b[1] for b in everything], axis=0)]
        if not np.allclose(exterior, EXTERIOR, atol=1e-3):
            raise ValueError('Exterior distinto de 400 × 240 × 210 mm: ' + str(np.round(exterior, 3).tolist()))
        nozzles = []
        for spec, d in zip(ncfg['boquillas'], ncfg['parametros']['colas_mm']):
            probe = p6.export_mesh(p1.lumen_probe(ncfg['parametros'], d), work / 'sonda-boquilla.stl')
            probe.apply_translation(spec['centro_entrada_mm'])
            nozzles.append(dict(id=spec['ramal'], cola_mm=d, interferencias=intersections(probe, {**world_new, **physical_new})))
        p4.reject_hits(nozzles, 'Boquilla instalada bloqueada')
        print('P13: exportando las piezas corregidas y las secciones…', flush=True)
        (out / 'piezas').mkdir(parents=True, exist_ok=True)
        exported = []
        for row in changes:
            name, solid = row['id'], after[row['id']]
            step, stl = out / 'piezas' / (name + '.step'), out / 'piezas' / (name + '.stl')
            cq.exporters.export(solid, str(step))
            mesh = p6.export_mesh(solid, stl)
            loaded = cq.importers.importStep(str(step)).val()
            if (not loaded.isValid() or len(loaded.Solids()) != 1
                    or abs(loaded.Volume() - solid.Volume()) > p9.step_allowance(solid.Volume())
                    or not np.allclose(p2.bounds(loaded), p2.bounds(solid), atol=1e-6)
                    or not np.allclose(mesh.bounds, p2.bounds(solid), atol=.025)
                    or abs(mesh.volume - solid.Volume()) / solid.Volume() * 100 > .5):
                raise ValueError('Exportación divergente: ' + name)
            exported.append(dict(id=name, step='piezas/' + name + '.step', stl='piezas/' + name + '.stl',
                                 volumen_mm3=round(solid.Volume(), 3), step_recargado=True, stl_cerrado=True))
        fixes = evidence(c, prior, ends, floor, frame)
        (out / 'secciones-correcciones.svg').write_text(drawing(world_old, world_new, physical, physical_new, fixes))
    corrected = {f['id'] for f in cat['fijaciones'] if f != next(g for g in active_cat['fijaciones'] if g['id'] == f['id'])}
    dump(out / 'configuraciones-corregidas.json', dict(revision='C3-P13', nota='Copias de P8, P9 y P10 con los parches aplicados; '
         'se regeneran desde ' + CONFIG + ', no se editan.', **{k: v['geometria'] for k, v in fixed_configs.items()},
         fijaciones_movidas=[f for f in cat['fijaciones'] if f['id'] in corrected]))
    report = dict(revision='C3-P13', comprobaciones_superadas=True, piezas=97, piezas_corregidas=len(changes),
        piezas_parametricas_sin_cambios=75 - len(changes), piezas_malla_m12=22, exterior_mm=EXTERIOR,
        cambios=changes, exportaciones=exported, colisiones=installed, servicios=services, captura_boquillas=capture,
        mantenimiento=maintenance, campana=hood, sondas_boquillas=nozzles, modulo=module, soportes=supports, mastiles=masts,
        extremos=ends, base_suelo=floor, estructura=frame,
        criterios=dict(pared_minima_mm=WALL, union_resalte_minima_porcentaje=p9.JOINT, apoyo_total_minimo_porcentaje=p9.SEAT_TOTAL,
                       apoyo_propio_minimo_porcentaje=p9.SEAT_OWN, margen_sonda_mm=GAUGE),
        rigidez_validada=False, impresion_validada=False, acceso_herramienta_validado=False,
        sustituye_montaje=False, fabricacion_liberada=False, niebla='OFF', ensayos_fisicos=0)
    dump(out / 'verificacion-conjunto.json', report)
    dump(out / 'correcciones.json', dict(revision='C3-P13', referencia='C3-M12', base='C3-P10', correcciones=fixes,
         piezas_cambiadas=[dict(id=r['id'], correcciones=r['correcciones'], material_anadido_mm3=r['material_anadido_mm3'],
                                material_retirado_mm3=r['material_retirado_mm3']) for r in changes],
         incidencias_m12_restantes=[], fuera_de_alcance=c['fuera_de_alcance']))
    (out / 'correcciones.md').write_text(report_markdown(c, fixes, changes))
    (out / 'LEEME.md').write_text((ROOT / GUIA).read_text())
    return report, fixes


def execute(args, out, name, env=None):
    result = subprocess.run(args, cwd=ROOT, env=env, capture_output=True, text=True)
    (out / (name + '.txt')).write_text(result.stdout + result.stderr)
    if result.returncode:
        raise RuntimeError(name + ' P13 fallidas: ' + (result.stdout + result.stderr)[-3000:])


def protected(c):
    names = {e['ruta'] for e in c['fuentes']}
    return {n: sha(ROOT / n) for n in names} | {n: sha(ROOT / n) for n in ('data/proyecto-activo.json',)}


def archive(out):
    if str(ROOT) not in sys.path:  # run as cad/correcciones_estructurales_p13.py, gtwind.py is one level up
        sys.path.insert(0, str(ROOT))
    from gtwind import archive_delivery
    archive_delivery(out, ZIP)


def package(active, c, configs, out):
    # The P10 closure (M12 meshes and assembly, every registered study) plus the P4–P10 code and tests it runs.
    names = p10.input_names(active, configs['p10']) | set(PROPIAS) | {e['ruta'] for e in c['fuentes']} | {
        'gtwind.py', 'AGENTS.md', 'data/proyecto-activo.json', 'cad/requirements-piloto.lock.txt', 'cad/requirements-piloto.txt'}
    for module in (p4, p5, p6, p7, p8, p9, p10):
        names.update(module.EDITABLE)
    names.update(str(p.relative_to(ROOT)) for p in out.rglob('*') if p.is_file() and p.name not in (ZIP, 'manifest.json'))
    entries = [dict(ruta=n, sha256=sha(ROOT / n)) for n in sorted(names)]
    dump(out / 'manifest.json', dict(revision='C3-P13', archivos=entries, entorno='cad/requirements-piloto.lock.txt',
                                     niebla='OFF', fabricacion_liberada=False))
    with zipfile.ZipFile(out / ZIP, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in sorted(names | {OUTPUT + '/manifest.json'}):
            z.write(ROOT / n, n)
    with zipfile.ZipFile(out / ZIP) as z:
        if z.testzip() or any(hashlib.sha256(z.read(e['ruta'])).hexdigest() != e['sha256'] for e in entries):
            raise ValueError('Paquete P13 inconsistente')


def reproduce(out, env):
    with tempfile.TemporaryDirectory(prefix='gtwind-p13-reconstruccion-') as d:
        work = Path(d)
        with zipfile.ZipFile(out / ZIP) as z:
            z.extractall(work)
        shutil.rmtree(work / OUTPUT)
        result = subprocess.run([sys.executable, 'cad/correcciones_estructurales_p13.py'], cwd=work, env=env,
                                capture_output=True, text=True)
        (out / 'reconstruccion.txt').write_text(result.stdout + result.stderr)
        if result.returncode:
            raise RuntimeError('Reconstrucción P13 fallida: ' + (result.stdout + result.stderr)[-4000:])
        for n in COMPARADOS:
            if (work / OUTPUT / n).read_bytes() != (out / n).read_bytes():
                raise ValueError('Divergencia P13: ' + n)
        if sorted(p.name for p in (work / OUTPUT / 'piezas').iterdir()) != sorted(p.name for p in (out / 'piezas').iterdir()):
            raise ValueError('Reconstrucción P13 sin las mismas piezas')
    dump(out / 'verificacion-reproduccion.json', dict(revision='C3-P13', resultado='superado', generados_borrados=True,
                                                      artefactos_comparados=len(COMPARADOS), piezas_regeneradas=True))


def run(rebuild=False):
    out = ROOT / OUTPUT
    if out.exists() and any(out.iterdir()) and not (out / 'verificacion-flujo.json').exists():
        raise ValueError('Salida P13 ocupada sin identidad')
    out.mkdir(parents=True, exist_ok=True)
    nested = os.environ.get('GTWIND_P13_ANIDADO') == '1'
    try:
        active, c, base, configs = resolve()
        archive(out)
        for n in APROBACIONES:
            (out / n).unlink(missing_ok=True)
        before = protected(c)
        inputs = {n: sha(ROOT / n) for n in PROPIAS}
        report, fixes = generate(active, c, base, configs, out)
        execute([sys.executable, 'tests/correcciones_p13_test.py'], out, 'pruebas')
        frame = report['estructura']
        result = dict(revision='C3-P13', resultado='superado',
            alcance='Seis correcciones sobre las piezas paramétricas de P8, P9 y P10; montaje y comprobaciones de P8–P10 repetidos sin incidencias M12',
            correcciones=len(fixes), piezas_corregidas=report['piezas_corregidas'], incidencias_m12_restantes=0,
            inserciones_tuercas=len(report['extremos']['inserciones_tuercas']) + len(report['base_suelo']['inserciones_tuercas'])
                + len(frame['inserciones_tuercas']),
            huecos_cerrados=len(report['base_suelo']['huecos_cerrados']), muescas_declaradas=len(frame['muescas']),
            pared_minima_mm=round(min([p['ligamento_minimo_mm'] for p in frame['pasos_puentes']] + [m['pared_minima_mm'] for m in frame['muescas']]
                                      + [w['pared_cabeza_mm'] for w in frame['paredes_tuercas']]), 3),
            union_minima_resaltes_porcentaje=min(j['union_porcentaje'] for j in report['base_suelo']['uniones_resaltes']),
            servicios=len(report['servicios']), exterior_mm=EXTERIOR, fuentes_y_registros_preservados=True,
            sustituye_montaje=False, fabricacion_liberada=False, niebla='OFF', ensayos_fisicos=0,
            inyeccion_de_fallos=False, reconstruccion_desde_zip=False)

        def unchanged():
            if protected(c) != before or any(sha(ROOT / n) != h for n, h in inputs.items()):
                raise ValueError('Referencias o fuentes P13 alteradas durante el flujo')

        unchanged()
        dump(out / 'verificacion-flujo.json', result)
        package(active, c, configs, out)
        if not nested:
            env = dict(os.environ, GTWIND_P13_ANIDADO='1')
            execute([sys.executable, 'tests/correcciones_p13_test.py', '--fallos'], out, 'pruebas-fallos', env)
            result['inyeccion_de_fallos'] = True
            if rebuild:
                reproduce(out, env)
                result['reconstruccion_desde_zip'] = True
            unchanged()
            dump(out / 'verificacion-flujo.json', result)
            package(active, c, configs, out)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except Exception as error:
        for n in APROBACIONES:
            (out / n).unlink(missing_ok=True)
        dump(out / 'verificacion-flujo.json', dict(revision='C3-P13', resultado='fallido', error=str(error)[-3000:],
                                                   niebla='OFF', fabricacion_liberada=False))
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Candidato C3-P13 de correcciones estructurales de M12; sin fabricación')
    parser.add_argument('--reproducir', action='store_true')
    args = parser.parse_args()
    try:
        run(args.reproducir)
    except (RuntimeError, ValueError, OSError, AssertionError, KeyError, subprocess.CalledProcessError) as error:
        print('GTWIND P13: ' + str(error)[-3000:], file=sys.stderr)
        sys.exit(1)
