"""P9: 58 analytic parts, adding the six base and the six floor tiles to P8.

World coordinates in mm; all historical sources remain immutable. Each body is rebuilt whole,
stage by stage as D1–M12 left it, and split into tiles at the end. No mesh is wrapped in STEP.
The remaining 39 printed parts are explicitly mesh references.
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
from recorridos_c3 import intersections

CONFIG = 'data/base-suelo-parametricos-p9.json'
REFERENCE = 'data/base-suelo-m12-referencia.json'
OUTPUT = 'outputs/base-suelo-parametricos-p9-20261011'
ZIP = 'base-suelo-parametricos-c3-p9.zip'
APPROVALS = (ZIP,) + p6.APPROVALS[1:]
EDITABLE = ('cad/base_suelo_parametricos_p9.py', 'tests/base_suelo_p9_test.py',
            'tests/base_suelo_p9_visor_test.cjs', 'docs/50-base-y-suelo-parametricos-c3-p9.md')
SOURCE_PATHS = p8.SOURCE_PATHS | {p8.CONFIG, 'cad/extremos_parametricos_p8.py', REFERENCE,
    'cad/generar_minimal_c3.py', 'cad/generar_modulos_c3.py', 'cad/generar_retencion_c3.py',
    'cad/generar_organizacion_c3.py', 'cad/generar_distribucion_c3.py', 'cad/generar_electromontaje_c3.py',
    'cad/generar_niebla_m12.py'}
GAUGE = p8.GAUGE
# Digital criteria of the two checks that P9 adds; fixed here so that JSON cannot relax them.
SEAT_TOTAL, SEAT_OWN = 90, 50  # % of the conical band under a countersunk head: supported, and by its own part
JOINT = 50  # % of the section of a boss that must continue into its host
STEP_ROUNDING = 1e-9  # relative volume allowance of a reloaded tile, see part_check
export_mesh = p6.export_mesh


def resolve_inputs(path=None):
    active, c8, base = p8.resolve_inputs()
    c = read(path or ROOT / CONFIG)
    for key, value in dict(revision='C3-P9', referencia='C3-M12', electronica='C3-E1',
            unidades='mm', salida=OUTPUT, sustituye_montaje=False,
            fabricacion_liberada=False, niebla_habilitada=False).items():
        if c.get(key) != value or (value is False and c.get(key) is not False):
            raise ValueError('P9: referencia, salida, unidades o permisos incompatibles: ' + key)
    if {e['ruta'] for e in c['fuentes']} != SOURCE_PATHS:
        raise ValueError('Cierre de fuentes P9 incompleto')
    check_sources(c['fuentes'])
    # Same digital criteria as P6–P8: thresholds cannot be relaxed by editing JSON.
    if c['parametros'] != c8['parametros']:
        raise ValueError('P9 conserva criterios digitales declarados')
    nominal = read(ROOT / REFERENCE)
    if nominal['revision'] != 'C3-M12' or c['geometria'] != nominal['geometria']:
        raise ValueError('Geometría de migración diferente de la referencia registrada')
    out = ROOT / OUTPUT
    if out.exists() and (not (out / 'parametros-resueltos.json').exists()
            or read(out / 'parametros-resueltos.json').get('revision') != 'C3-P9'):
        raise ValueError('Salida P9 ocupada por otro estudio')
    return active, c, base


def tile_names(g):
    nx, ny = g['despiece']['modulos']
    return [f"{body['id']}_{i}_{j}" for body in g['cuerpos'] for i in range(1, nx + 1) for j in range(1, ny + 1)]


def pilot(origin, axis, length):
    """Countersunk M3 clearance, as every historical fixation cut it: lead-in, cone and Ø3.6 shaft."""
    origin, axis = np.array(origin, float), np.array(axis, float)
    return cylinder(6.5, .15, origin - .15 * axis, axis).fuse(
        cq.Solid.makeCone(3.25, 1.8, 1.7, cq.Vector(*origin), cq.Vector(*axis)),
        cylinder(3.6, length + .3, origin + 1.7 * axis, axis))


def union_rows(g, cat, body=None):
    """Every fixation of the declared groups, with the declaration of its group and its own row."""
    rows = []
    for u in g['uniones']:
        if body and u['cuerpo'] != body:
            continue
        own = {row['id']: row for row in u.get('fijaciones', [])}
        group = {k: v for k, v in u.items() if k != 'fijaciones'}
        found = [f for f in cat['fijaciones'] if f['grupo'] == u['grupo']]
        if not found or (own and set(own) != {f['id'] for f in found}):
            raise ValueError('Unión P9 sin fijaciones registradas: ' + u['grupo'])
        rows += [dict(group, fijacion=f, **own.get(f['id'], {})) for f in found]
    return rows


def union_voids(row):
    f = row['fijacion']
    if row['tipo'] == 'avellanado':
        return [pilot(f['origen_mm'], f['direccion'], f['longitud_mm'])]
    return p8.joint_voids(row, f)[0]  # 'receptor' under the floor screw, 'ranura' under the hatch


def stage(body, step, name, g, cat):
    """One historical revision: additions first, then every void it cut."""
    adds = [p2.box(*s) for s in step.get('suma', [])] + [cylinder(*s) for s in step.get('suma_cilindros', [])]
    if body is None:
        body, adds = adds[0], adds[1:]
    if adds:
        body = body.fuse(*adds)
    voids = [p2.box(*s) for s in step.get('resta', [])] + [cylinder(*s) for s in step.get('resta_cilindros', [])]
    voids += [pilot(h['origen_mm'], h['direccion'], h['longitud_mm']) for h in step.get('avellanados_heredados', [])]
    for row in union_rows(g, cat, name):
        if row['grupo'] in step.get('uniones', []):
            voids += union_voids(row)
    return body.cut(*voids) if voids else body


def split(body, d):
    """Six tiles with the 0.4 mm seam that M1 introduced."""
    (lx, ly), (nx, ny), gap = d['exterior_mm'], d['modulos'], d['holgura_mm'] / 2
    tiles = {}
    for i in range(nx):
        for j in range(ny):
            x0, x1 = lx * i / nx + (gap if i else 0), lx * (i + 1) / nx - (gap if i < nx - 1 else 0)
            y0, y1 = ly * j / ny + (gap if j else 0), ly * (j + 1) / ny - (gap if j < ny - 1 else 0)
            tiles[i + 1, j + 1] = body.intersect(p2.box((x1 - x0, y1 - y0, d['altura_recorte_mm']), (x0, y0, 0)))
    return tiles


def base_floor_solids(c, cat):
    """Rebuild chassis and floor as D1–M12 left them, then the hatch that M11 cut in one tile."""
    g, solids = c['geometria'], {}
    declared = {s for body in g['cuerpos'] + g['locales'] for step in body['etapas'] for s in step.get('uniones', [])}
    if declared != {u['grupo'] for u in g['uniones']}:
        raise ValueError('Uniones P9 declaradas sin etapa que las corte')
    for spec in g['cuerpos']:
        body = None
        for step in spec['etapas']:
            body = stage(body, step, spec['id'], g, cat)
        solids.update({f"{spec['id']}_{i}_{j}": tile for (i, j), tile in split(body.clean(), g['despiece']).items()})
    for spec in g['locales']:
        for step in spec['etapas']:
            solids[spec['pieza']] = stage(solids[spec['pieza']], step, spec['pieza'], g, cat)
    solids = {name: solid.clean() for name, solid in solids.items()}
    if set(solids) != set(tile_names(g)) or len(solids) != 12 or any(
            not s.isValid() or len(s.Solids()) != 1 for s in solids.values()):
        raise ValueError('Base y suelo P9 incompletos o sólidos no válidos')
    return solids


def step_allowance(volume):
    return max(1e-5, STEP_ROUNDING * volume)


def part_check(name, solid, loaded, mesh, reference):
    """P6 criteria for one tile; only the 1e-5 mm3 STEP volume allowance grows with parts above 10 cm3.

    Where a later hole trims the cone left by an older countersink the edge is a spline, which a
    STEP reload evaluates again: suelo_camara_1_1, 51 cm3, comes back 2.3e-5 mm3 away.
    """
    if (not loaded.isValid() or len(loaded.Solids()) != 1
            or abs(loaded.Volume() - solid.Volume()) > step_allowance(solid.Volume())):
        raise ValueError('STEP divergente: ' + name)
    if not np.allclose(p2.bounds(loaded), p2.bounds(solid), atol=1e-6):
        raise ValueError('STEP desplazado: ' + name)
    return p6.part_check(name, solid, solid, mesh, reference)  # mesh and M12 criteria unchanged


def native_placement(loaded, replacements, expected_volumes, tiles):
    """p4.check_native_placement with the allowance of part_check for the twelve tiles."""
    remaining, checks = list(loaded.Solids()), []
    for name, mesh in replacements.items():
        found = next((s for s in remaining if np.allclose(p2.bounds(s), mesh.bounds, atol=.01)), None)
        allowance = step_allowance(expected_volumes[name]) if name in tiles else 1e-5
        if found is None or abs(found.Volume() - expected_volumes[name]) > allowance:
            raise ValueError('Posición o volumen STEP divergente: ' + name)
        remaining.remove(found)
        checks.append(dict(id=name, limites_mundo_mm=p2.bounds(found).tolist(), volumen_mm3=found.Volume()))
    if remaining:
        raise ValueError('STEP del subconjunto contiene sólidos extra')
    return checks


def module_solids(c, cat):
    solids, pockets = p8.module_solids(read(ROOT / p8.CONFIG), cat)
    solids.update(base_floor_solids(c, cat))
    return solids, pockets


def sweep(name, moving, targets, delta, state, reject=True):
    row = p8.sweep(name, moving, targets, delta, state, reject=False)
    if reject:
        p4.reject_hits([row], 'Mantenimiento P9 bloqueado')
    return row


def service_check(spec, fix, world, physical):
    """One declared removal in the installed assembly: only its screws and the listed references are absent."""
    removed = {fix[i]['tornillo'] for i in spec['tornillos_retirados']} | set(spec['referencias_excluidas'])
    objects = {**world, **physical}
    targets = {n: m for n, m in objects.items() if n != spec['pieza'] and n not in removed}
    operation = sweep(spec['id'], {spec['pieza']: world[spec['pieza']]}, targets, spec['desplazamiento_mm'], spec['estado'])
    operation.update(componentes_retirados=sorted(removed), obstaculos_comprobados=len(targets))
    return operation


def disc(diameter, length, start):
    body = trimesh.creation.cylinder(radius=diameter / 2, height=length, sections=96)
    return body.apply_translation(np.array(start, float) + (0, 0, length / 2))


def passage_checks(g, cat, world, out, only=None):
    """Nine registered cable and tube passages through the floor: gauge free, witness finds the wall."""
    tiles = {n: world[n] for n in tile_names(g) if n.startswith('suelo_camara_')}
    (z0, z1), zw, rows = g['pasos_servicio']['z_mm'], g['pasos_servicio']['testigo_z_mm'], []
    for port in cat['pasos_servicios']:
        if only and port['id'] not in only:
            continue
        centre, d = port['centro_xy_mm'], port['paso_mm']
        probe = disc(d - 2 * GAUGE, z1 - z0, (*centre, z0))
        probe.export(out / 'sonda-suelo.stl')
        if intersections(probe, tiles):
            raise ValueError('Paso de suelo bloqueado: ' + port['id'])
        hits = intersections(disc(d + 2 * GAUGE, 1, (*centre, zw)), tiles, threshold=.002)
        if not hits:
            raise ValueError('Pared de paso de suelo no detectada: ' + port['id'])
        rows.append(dict(id=port['id'], tipo=port['tipo'], diametro_sonda_mm=round(d - 2 * GAUGE, 3),
            margen_radial_mm=GAUGE, interferencias=[], pared_detectada=True, piezas=[h['pieza'] for h in hits]))
    return rows


def opening_checks(g, world, out, only=None):
    """Air, wall, hatch and glass openings: a gauge 0.1 mm smaller per side passes and a larger witness finds a wall."""
    rows = []
    for spec in g['aberturas']:
        if only and spec['id'] not in only:
            continue
        targets = {n: world[n] for n in spec['piezas']}
        probe = trimesh.util.concatenate(p8.gauge_mesh(spec, -GAUGE))
        probe.export(out / 'sonda-abertura.stl')
        if intersections(probe, targets):
            raise ValueError('Abertura bloqueada: ' + spec['id'])
        if any(not intersections(witness, targets, threshold=.002) for witness in p8.gauge_mesh(spec, GAUGE)):
            raise ValueError('Pared de abertura no detectada: ' + spec['id'])
        section = (math.pi * spec['diametro_mm'] ** 2 / 4 if 'diametro_mm' in spec
                   else float(np.prod(np.delete(spec['abertura'][0], spec['eje']))))
        rows.append(dict(id=spec['id'], piezas=spec['piezas'], eje='XYZ'[spec['eje']],
            seccion_nominal_mm2=round(section, 3), margen_sonda_mm=GAUGE, interferencias=[], pared_detectada=True))
    return rows


def seat_band(f, grow=.3):
    """Conical shell just outside the countersink of one screw: the material its head would bear on."""
    outer = trimesh.creation.revolve(np.array([[0, 0], [3.25 + grow, 0], [1.8 + grow, 1.7], [0, 1.7]]), sections=96)
    inner = trimesh.creation.revolve(np.array([[0, -.1], [3.25, -.1], [3.25, 0], [1.8, 1.7], [1.8, 1.8], [0, 1.8]]), sections=96)
    band = trimesh.boolean.difference([outer, inner], engine='manifold')
    band.apply_transform(trimesh.geometry.align_vectors((0, 0, 1), f['direccion']))
    return band.apply_translation(f['origen_mm'])


def fastener_checks(g, cat, world, physical, groups=None):
    """Installed seats of the 94 fixations, bearing of the 88 heads and bench insertion of the ten nuts.

    A registered M12 defect must still reproduce, so a declaration cannot outlive its
    correction or hide a different result.
    """
    tiles = {n: world[n] for n in tile_names(g)}
    rows = [r for r in union_rows(g, cat) if not groups or r['grupo'] in groups]
    seats, bearings, nuts = [], [], []
    for f in {row['fijacion']['id']: row['fijacion'] for row in rows}.values():  # the floor screws join both bodies
        seats.append(dict(id=f['id'], grupo=f['grupo'], interferencias=sum(
            (intersections(physical[f[k]], tiles) for k in ('tornillo', 'tuerca')), [])))
    p4.reject_hits(seats, 'Asiento de base o suelo bloqueado')
    for row in rows:
        f = row['fijacion']
        if row['tipo'] != 'avellanado' or f['id'] in row.get('sin_asiento', []):
            continue
        band = seat_band(f)
        share = {h['pieza']: round(h['volumen_interseccion_mm3'] / band.volume * 100, 2)
                 for h in intersections(band, world, threshold=0)}
        own, total = sum(v for n, v in share.items() if n in tiles), sum(share.values())
        declared = row.get('incidencias_apoyo_m12', {}).get(f['id'])
        sound = total >= SEAT_TOTAL and own >= SEAT_OWN
        if sound and declared:
            raise ValueError('Incidencia M12 declarada que ya no se reproduce: ' + f['id'])
        if not sound and not declared:
            raise ValueError('Apoyo de avellanado insuficiente: ' + json.dumps(dict(id=f['id'], reparto=share), ensure_ascii=False))
        bearings.append(dict(id=f['id'], grupo=row['grupo'], apoyo_propio_porcentaje=round(own, 2),
            apoyo_total_porcentaje=round(total, 2), reparto_porcentaje=share,
            resultado='reducido' if declared else 'completo', **({'incidencia_m12': declared} if declared else {})))
    for row in rows:
        if row['tipo'] == 'avellanado':
            continue
        f, a, delta = row['fijacion'], row['eje_ranura'], np.zeros(3)
        nut = physical[f['tuerca']]
        centre = nut.bounds.mean(axis=0)[a]
        delta[a] = row['borde_mm'] - centre + (-5 if row['borde_mm'] < centre else 5)
        declared = row.get('incidencia_m12')
        check = sweep(f['id'], {f['tuerca']: nut}, {row['pieza']: world[row['pieza']]}, delta, row['estado'],
                      reject=not declared)
        if declared:
            hits = check.pop('interferencias')
            if not hits:
                raise ValueError('Incidencia M12 declarada que ya no se reproduce: ' + f['id'])
            check.update(interferencias=[], incidencia_m12=declared, bloqueo_desde_mm=hits[0]['posicion_mm'],
                interferencia_maxima_mm3=max(h['volumen_interseccion_mm3'] for h in hits))
        nuts.append(dict(grupo=row['grupo'], pieza=row['pieza'], resultado='bloqueada' if declared else 'libre', **check))
    return seats, bearings, nuts


def sections(mesh, axis, level, lo, hi, offset=.01):
    """Exact sections just below and above a plane inside a rectangle, and the part they share, in mm2."""
    order = [(axis + 1) % 3, (axis + 2) % 3, axis]  # cyclic, so triangles keep their orientation
    solid = manifold3d.Manifold(manifold3d.Mesh(vert_properties=np.asarray(mesh.vertices[:, order], np.float32),
                                                tri_verts=np.asarray(mesh.faces, np.uint32)))
    (a0, b0), (a1, b1) = lo[order[:2]], hi[order[:2]]
    window = manifold3d.CrossSection([[(a0, b0), (a1, b0), (a1, b1), (a0, b1)]])
    below, above = (solid.slice(level + side * offset) ^ window for side in (-1, 1))
    return below.area(), above.area(), (below ^ above).area()


def joint_checks(g, world, only=None):
    """Section that each added boss shares with its host across the declared plane, from the exported mesh."""
    rows = []
    for spec in g['resaltes']:
        if only and spec['id'] not in only:
            continue
        axis, level = spec['plano']['eje'], spec['plano']['cota_mm']
        lo = np.array(spec['caja'][1], float)
        below, above, shared = sections(world[spec['pieza']], axis, level, lo, lo + spec['caja'][0])
        larger = max(below, above)
        ratio = shared / larger * 100 if larger else 0
        declared = spec.get('incidencia_m12')
        if ratio >= JOINT and declared:
            raise ValueError('Incidencia M12 declarada que ya no se reproduce: ' + spec['id'])
        if ratio < JOINT and not declared:
            raise ValueError('Resalte sin unión suficiente: ' + spec['id'])
        rows.append(dict(id=spec['id'], pieza=spec['pieza'], plano='XYZ'[axis] + '=' + format(level, 'g'),
            seccion_union_mm2=round(shared, 3), seccion_resalte_mm2=round(larger, 3), union_porcentaje=round(ratio, 2),
            resultado='insuficiente' if declared else 'completa', **({'incidencia_m12': declared} if declared else {})))
    return rows


def leftover_checks(g, world, physical):
    """Obsolete voids that M12 still carries in the floor: what remains open and what covers each side."""
    tiles = {n: world[n] for n in tile_names(g) if n.startswith('suelo_camara_')}
    objects, rows = {**world, **physical}, []
    for spec in g['huecos_heredados']:
        centre, d = spec['centro_xy_mm'], spec['diametro_mm']
        column = disc(d, 4, (*centre, 86))
        void = column.volume - sum(h['volumen_interseccion_mm3'] for h in intersections(column, tiles, threshold=0))
        witness = spec['testigo']  # placed where only this leftover removes material
        if intersections(disc(witness['diametro_mm'], witness['altura_mm'], witness['centro_mm']), tiles, threshold=0):
            raise ValueError('Hueco heredado declarado que ya no existe: ' + spec['id'])
        cover = {}
        for side, z in (('encima', 90), ('debajo', 85.5)):
            probe = disc(d, .5, (*centre, z))
            cover[side] = {h['pieza']: round(h['volumen_interseccion_mm3'] / probe.volume * 100, 1)
                           for h in intersections(probe, objects, threshold=0)}
        rows.append(dict(id=spec['id'], origen=spec['origen'], centro_xy_mm=centre, diametro_mm=d,
            vacio_mm3=round(void, 2), vacio_porcentaje=round(void / column.volume * 100, 1),
            cubierto_encima_porcentaje=cover['encima'], cubierto_debajo_porcentaje=cover['debajo'],
            abierto_a_la_camara=bool(sum(cover['encima'].values()) < 50)))
    return rows


def cover_check(g, world, physical):
    """The bonded glass U leaves its floor slots while everything else stays installed."""
    spec = g['cubierta']
    objects = {**world, **physical}
    targets = {n: m for n, m in objects.items() if n not in spec['componentes']}
    operation = sweep(spec['id'], {n: objects[n] for n in spec['componentes']}, targets,
                      spec['desplazamiento_mm'], spec['estado'])
    operation.update(componentes_moviles=spec['componentes'], obstaculos_comprobados=len(targets))
    return operation


def floor_checks(cat, world, physical, c, out):
    g, fix = c['geometria'], {f['id']: f for f in cat['fijaciones']}
    passages, openings = passage_checks(g, cat, world, out), opening_checks(g, world, out)
    seats, bearings, nuts = fastener_checks(g, cat, world, physical)
    joints, leftovers = joint_checks(g, world), leftover_checks(g, world, physical)
    operations = [service_check(spec, fix, world, physical) for spec in g['servicio']] + [cover_check(g, world, physical)]
    counts = (len(passages), len(openings), len(seats), len(bearings), len(nuts), len(joints), len(leftovers), len(operations))
    if counts != (9, 12, 94, 88, 10, 12, 6, 2):
        raise ValueError('Comprobaciones de base y suelo incompletas: ' + str(counts))
    return dict(pasos_servicio=passages, aberturas=openings, fijaciones=seats, apoyos_avellanado=bearings,
        inserciones_tuercas=nuts, uniones_resaltes=joints, huecos_heredados=leftovers, mantenimiento=operations,
        apoyos_reducidos_m12=[b['id'] for b in bearings if b['resultado'] == 'reducido'],
        tuercas_sin_trayectoria_m12=[n['id'] for n in nuts if n['resultado'] == 'bloqueada'],
        resaltes_sin_union_m12=[j['id'] for j in joints if j['resultado'] == 'insuficiente'],
        criterios=dict(apoyo_total_minimo_porcentaje=SEAT_TOTAL, apoyo_propio_minimo_porcentaje=SEAT_OWN,
            union_resalte_minima_porcentaje=JOINT),
        retirada_del_suelo_completo_validada=False, sellado_validado=False, acceso_herramienta_validado=False,
        rigidez_validada=False)


def generate(active, c, base):
    out = ROOT / OUTPUT
    out.mkdir(parents=True, exist_ok=True)
    dump(out / 'parametros-resueltos.json', c)
    ncfg, hcfg = copy.deepcopy(base['boquillas']), copy.deepcopy(base['campana'])
    ncfg['salida'], hcfg['salida'] = OUTPUT + '/boquillas', OUTPUT + '/campana'
    print('Reconstruyendo 58 piezas analíticas: boquillas, campana, distribuidor, soportes, mástiles, '
          'extremos de aire, base y suelo…', flush=True)
    p1.generate(active, ncfg)
    nr = p1.verify(active, ncfg)
    p2.generate(active, hcfg)
    hr = p2.verify(active, hcfg)
    cat, world, refs = p2.reference_assembly(active)
    solids, pockets = module_solids(c, cat)
    c7, c8 = read(ROOT / p7.CONFIG), read(ROOT / p8.CONFIG)
    folders = {**{row['id']: 'mastiles/' for row in c7['geometria']['mastiles']},
               **{part['id']: 'extremos/' for part in c8['geometria']['piezas']},
               **{name: name.split('_')[0] + '/' for name in tile_names(c['geometria'])}}
    analytic, checks, tiles = {}, [], set(tile_names(c['geometria']))
    entries = []
    for folder in ('distribuidor', 'mastiles', 'extremos', 'base', 'suelo'):
        (out / folder).mkdir(exist_ok=True)
    for name, solid in solids.items():
        folder = folders.get(name, 'distribuidor/')
        step, stl = folder + name + '.step', folder + name + '.stl'
        cq.exporters.export(solid, str(out / step))
        mesh = export_mesh(solid, out / stl)
        loaded = cq.importers.importStep(str(out / step)).val()
        checks.append((part_check if name in tiles else p6.part_check)(name, solid, loaded, mesh, world[name]))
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
    native = cq.Assembly(name='GTWIND_C3_P9_subconjunto_58_solidos')
    for name, (solid, _) in analytic.items():
        native.add(solid, name=name)
    native.export(str(out / 'subconjunto-58-piezas.step'))
    loaded = cq.importers.importStep(str(out / 'subconjunto-58-piezas.step')).val()
    positions = native_placement(loaded, {n: m for n, (_, m) in analytic.items()},
                                 {n: s.Volume() for n, (s, _) in analytic.items()}, tiles)
    if len(loaded.Solids()) != 58 or not loaded.isValid():
        raise ValueError('STEP integrado P9 incompleto')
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
        raise ValueError('Catálogo P9 incompleto')
    print('Comprobando montaje de 97 piezas, 18 servicios, seis conexiones, mástiles, pasos de aire, base y suelo…', flush=True)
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
    floor = floor_checks(cat, world, physical, c, out)
    scene = trimesh.load(ROOT / active['mecanica']['salida'] / '3d/vitrina-ensamblada.glb', force='scene')
    for name, (_, mesh) in analytic.items():
        _, geometry = scene.graph[name]
        scene.delete_geometry(geometry)
        new = mesh.copy().apply_scale(.001)
        new.visual.vertex_colors = [34, 147, 169, 255]
        scene.add_geometry(new, node_name=name, geom_name=name)
    scene.metadata.update(revision='C3-P9', units='m', fabricacion_liberada=False)
    scene.export(out / 'conjunto-p9.glb')
    exported = trimesh.load(out / 'conjunto-p9.glb', force='scene')
    if set(exported.graph.nodes_geometry) != set(world) | set(refs) or not np.allclose(
            exported.bounds, [[0, 0, 0], [.4, .24, .21]], atol=1e-6):
        raise ValueError('GLB incompleto o dimensiones exteriores distintas')
    for name, mesh in {**world, **refs}.items():
        transform, geometry = exported.graph[name]
        restored = exported.geometry[geometry].copy().apply_transform(transform).apply_scale(1000)
        # Same float32 allowance as P8: the base and floor tiles are the largest parts of the assembly.
        if (not np.allclose(mesh.bounds, restored.bounds, atol=.0004)
                or abs(mesh.volume - restored.volume) > max(.15, p8.GLB_ROUNDING * mesh.area)):
            raise ValueError('Paridad GLB divergente: ' + name)
    air = p1.hydraulic(active, ncfg)
    air.update(revision='C3-P9', geometria='C3-P9', cinco_boquillas_simultaneas=True)
    if air['colas_mm'] != [r['cola_mm'] for r in nozzle_lumens]:
        raise ValueError('Lista T1–T5 divergente entre cálculo y CAD')
    dump(out / 'comparacion-aire.json', air)
    dump(out / 'catalogo.json', dict(revision='C3-P9', piezas=entries, piezas_parametricas=58,
        piezas_malla_referencia=39, fijaciones=cat['fijaciones'], cubierta_transparente=cat['cubierta_transparente'],
        step_subconjunto='subconjunto-58-piezas.step', glb='conjunto-p9.glb',
        unidades_step='mm', unidades_stl='mm', unidades_glb='m', sustituye_montaje=False))
    report = dict(revision='C3-P9', comprobaciones_superadas=True, piezas=97, piezas_parametricas=58,
        referencias_impresas_preservadas=39, solidos_step_recargados=58, posiciones_step=positions,
        fijaciones=len(cat['fijaciones']), colisiones=installed, servicios=services,
        sondas_boquillas=nozzle_lumens, captura_boquillas=capture, mantenimiento=maintenance,
        modulo=module, soportes=supports, mastiles=masts, extremos=ends, base_suelo=floor,
        piezas_reconstruidas=checks, boquillas=nr, campana={**hr, **hood_checks},
        paridad_glb_nodos=sorted(exported.graph.nodes_geometry), encaje_fisico_validado=False,
        tolerancias_fabricacion_validadas=False, desconexion_inicial_validada=False,
        sustituye_montaje=False, fabricacion_liberada=False, niebla='OFF', ensayos_fisicos=0)
    dump(out / 'verificacion-conjunto.json', report)
    # Reuse the established offline renderer, adjusting all labels and links.
    p4.prepare_viewer(out, world, refs, analytic, report)
    html = (out / 'visor-conjunto.html').read_text().replace('C3-P4', 'C3-P9')
    html = html.replace('Cinco boquillas y campana candidatas en M12',
                        '58 piezas editables en M12, con la base y el suelo')
    html = html.replace('Seis piezas nuevas', '58 piezas editables')
    html = html.replace('cinco boquillas y campana paramétricas. Negro: 91 piezas',
                        '58 piezas paramétricas. Negro: 39 piezas')
    html = html.replace('Seis sólidos STEP recargados', '58 sólidos STEP recargados')
    html = html.replace('seis operaciones de mantenimiento', '27 operaciones de mantenimiento')
    html = html.replace('subconjunto-seis-piezas.step', 'subconjunto-58-piezas.step')
    html = html.replace('STEP de seis piezas', 'STEP de 58 piezas').replace('conjunto-p4.glb', 'conjunto-p9.glb')
    html = html.replace('<option value="candidate">', '<option value="candidate" selected>')
    ends_pattern = '|'.join(sorted(p['id'] for p in c8['geometria']['piezas']))
    html = html.replace('</select>', '<option value="floor">Base y suelo</option>'
        '<option value="air">Entrada y salida de aire</option>'
        '<option value="masts">Mástiles y sus salidas</option>'
        '<option value="supports">Doce soportes</option>'
        '<option value="module">Distribuidor y cuna</option></select>')
    html = html.replace("if(mode==='candidate')", "if(mode==='floor')return /^(base_|suelo_camara_)/.test(o.name);"
        "if(mode==='air')return /^(" + ends_pattern + ")$/.test(o.name);"
        "if(mode==='masts')return /^(mastil_boquillas_|guia_tubo_|tapa_guia_|boquilla_)/.test(o.name);"
        "if(mode==='supports')return /^(cuna_distribuidor|marco_distribuidor|guia_tubo_|tapa_guia_)/.test(o.name);"
        "if(mode==='module')return /^(n2_|cuna_distribuidor|marco_distribuidor)/.test(o.name);if(mode==='candidate')")
    # The chassis hides everything from the side: the views that include it start from above.
    html = html.replace('const ca=Math.cos(angle),sa=Math.sin(angle),',
        "const turn=['candidate','services','floor'].includes(document.getElementById('mode').value)?1.25:0,"
        "ca=Math.cos(angle+turn),sa=Math.sin(angle+turn),")
    html = html.replace('center=[200,120,105]', "center=document.getElementById('mode').value==='module'?[78,115,64]:"
        "document.getElementById('mode').value==='masts'?[41,120,139]:"
        "document.getElementById('mode').value==='supports'?[78,120,115]:"
        "document.getElementById('mode').value==='floor'?[200,120,45]:[200,120,105]")
    html = html.replace('s=zoom/250*', "s=zoom*(document.getElementById('mode').value==='module'?3.5:"
        "document.getElementById('mode').value==='masts'?2.8:"
        "document.getElementById('mode').value==='supports'?1.5:1)/250*")
    html = html.replace('comprobadas en los estados declarados.',
        'comprobadas en los estados declarados; 49 trayectorias nominales de tuerca libres en banco, nueve pasos '
        'de aire, nueve pasos de servicio del suelo y doce aberturas con sonda y testigo de pared. Diez tuercas, '
        'cuatro resaltes del registro del suelo y dos apoyos de tornillo quedan declarados como incidencias de M12.')
    (out / 'visor-conjunto.html').write_text(html)
    (out / 'LEEME.md').write_text((ROOT / EDITABLE[-1]).read_text())
    return report


def input_names(active, c):
    return p4.input_names(active, c) | SOURCE_PATHS


def package(active, c):
    out = ROOT / OUTPUT
    names = input_names(active, c) | set(EDITABLE) | set(p4.EDITABLE) | set(p5.EDITABLE) | set(p6.EDITABLE) | set(
        p7.EDITABLE) | set(p8.EDITABLE) | {
        CONFIG, 'AGENTS.md', 'gtwind.py', 'cad/proyecto.py', 'data/proyecto-activo.json',
        'cad/requirements-piloto.lock.txt', 'cad/requirements-piloto.txt'}
    names.update(str(p.relative_to(ROOT)) for p in out.rglob('*') if p.is_file()
                 and p.name not in (ZIP, 'manifest.json'))
    entries = [dict(ruta=n, sha256=sha(ROOT / n)) for n in sorted(names)]
    dump(out / 'manifest.json', dict(revision='C3-P9', archivos=entries,
        entorno='cad/requirements-piloto.lock.txt', fuentes_editables=True, fabricacion_liberada=False))
    with zipfile.ZipFile(out / ZIP, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in sorted(names | {OUTPUT + '/manifest.json'}):
            z.write(ROOT / n, n)
    import hashlib
    with zipfile.ZipFile(out / ZIP) as z:
        if z.testzip() is not None or any(hashlib.sha256(z.read(e['ruta'])).hexdigest() != e['sha256'] for e in entries):
            raise ValueError('Paquete P9 inconsistente')


def reproduce():
    out = ROOT / OUTPUT
    expected = read(out / 'verificacion-conjunto.json')
    air = read(out / 'comparacion-aire.json')
    with tempfile.TemporaryDirectory(prefix='gtwind-p9-repro-') as directory:
        work = Path(directory)
        with zipfile.ZipFile(out / ZIP) as z:
            z.extractall(work)
        shutil.rmtree(work / OUTPUT)
        fixture = work / 'outputs/registro-fixture.json'
        fixture.write_text('{"presion_pa":null,"caudal_l_min":0}\n')
        prior = fixture.read_bytes()
        command = [sys.executable, 'gtwind.py', 'base-suelo-parametricos']
        result = subprocess.run(command, cwd=work, capture_output=True, text=True)
        if result.returncode:
            raise RuntimeError(result.stdout + result.stderr)
        if expected != read(work / OUTPUT / 'verificacion-conjunto.json') or air != read(work / OUTPUT / 'comparacion-aire.json'):
            raise ValueError('Geometría, interfaces o cálculo P9 no reproducibles')
        saved = sha(work / OUTPUT / ZIP)
        with (work / 'cad/base_suelo_parametricos_p9.py').open('a') as f:
            f.write('\ndef floor_checks(*args):\n    raise ValueError("FALLO_INYECTADO_P9")\n')
        failed = subprocess.run(command, cwd=work, capture_output=True, text=True)
        if failed.returncode == 0 or 'FALLO_INYECTADO_P9' not in failed.stderr:
            raise ValueError('Fallo de comprobación no rechazado')
        if read(work / OUTPUT / 'verificacion-flujo.json')['resultado'] != 'fallido' or any(
                (work / OUTPUT / n).exists() for n in APPROVALS if n != 'verificacion-flujo.json'):
            raise ValueError('Fallo conserva aprobaciones antiguas')
        if fixture.read_bytes() != prior or not any(sha(p) == saved for p in (work / 'outputs/historico').glob('*.zip')):
            raise ValueError('Registro o entrega anterior no preservados')
    dump(out / 'verificacion-reproduccion.json', dict(revision='C3-P9', reconstruccion_desde_zip=True,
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
        floor, ends = report['base_suelo'], report['extremos']
        blocked = ends['tuercas_sin_trayectoria_m12'] + floor['tuercas_sin_trayectoria_m12']
        subprocess.run([sys.executable, 'tests/base_suelo_p9_test.py'], cwd=ROOT, check=True)
        if browser:
            subprocess.run([os.environ.get('GTWIND_NODE', 'node'), 'tests/base_suelo_p9_visor_test.cjs'], cwd=ROOT, check=True)
        result = dict(revision='C3-P9', resultado='superado', piezas=97, piezas_parametricas=58,
            piezas_m12_preservadas=39, servicios=18, puertos=6, pasos_aire=9, pasos_suelo=9, aberturas=12,
            operaciones_mantenimiento=27, inserciones_tuercas=59 - len(blocked), tuercas_sin_trayectoria_m12=blocked,
            resaltes_sin_union_m12=floor['resaltes_sin_union_m12'], apoyos_reducidos_m12=floor['apoyos_reducidos_m12'],
            huecos_heredados_m12=len(floor['huecos_heredados']),
            fuentes_preservadas=True, registros_preservados=len(preserved),
            navegador_verificado=browser, reconstruccion_desde_zip=False,
            fabricacion_liberada=False, niebla='OFF', ensayos_fisicos=0)
        if records() != preserved or any(sha(ROOT / n) != h for n, h in before.items()):
            raise ValueError('Referencias o registros alterados durante P9')
        dump(out / 'verificacion-flujo.json', result)
        package(active, c)
        if reconstruction:
            reproduce()
            result['reconstruccion_desde_zip'] = True
        if records() != preserved or any(sha(ROOT / n) != h for n, h in before.items()):
            raise ValueError('Referencias o registros alterados durante el empaquetado P9')
        result['segundos'] = round(time.monotonic() - started, 2)
        dump(out / 'verificacion-flujo.json', result)
        package(active, c)
        print(json.dumps({**result, 'paquete': OUTPUT + '/' + ZIP}, ensure_ascii=False, indent=2))
    except Exception as error:
        for n in APPROVALS:
            (out / n).unlink(missing_ok=True)
        for sub in ('boquillas', 'campana'):
            (out / sub / 'verificacion-cad.json').unlink(missing_ok=True)
        dump(out / 'verificacion-flujo.json', dict(revision='C3-P9', resultado='fallido',
            error=str(error), fabricacion_liberada=False, niebla='OFF'))
        raise
