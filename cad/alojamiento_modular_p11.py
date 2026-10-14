"""C3-P11: housing of the solderless Q8 harness in the dry control box of M12.

Coordinates are those of caja_control_seca.stl, in mm. The M12 meshes stay immutable: the candidate box
is that mesh with its C3-E1 internals removed and two clearance bores in its front wall, and the new
solids are the two perforated plates of the tray. Pushbutton, potentiometer and jack go in the holes
M12 already has in the front wall of the base; the room their bodies take behind it is reserved.
Module sizes are the maxima Q8 gives its shopping list; none is measured.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

import cadquery as cq
import numpy as np
import trimesh

from proyecto import ROOT, read, dump, sha, check_sources

CONFIG = 'data/alojamiento-modular-p11.json'
Q8 = 'data/electronica-modular-q8.json'
FICHAS = 'data/fichas-modular-q8.json'
CATALOGO = 'outputs/c3-entrada-boquillas-20261007/catalogo.json'
M12 = 'outputs/c3-entrada-boquillas-20261007/3d/'
OUTPUT = 'outputs/alojamiento-modular-p11-20261014'
ZIP = 'alojamiento-modular-c3-p11.zip'
GUIA = 'docs/56-alojamiento-modular-c3-p11.md'
PIEZAS = ('caja_control_seca', 'tapa_control', 'registro_caja', 'base_2_1')
FUENTES = (Q8, FICHAS, CATALOGO) + tuple(M12 + n + '.stl' for n in PIEZAS)
PROPIAS = (CONFIG, GUIA, 'cad/alojamiento_modular_p11.py', 'cad/proyecto.py', 'tests/alojamiento_p11_test.py')
NIVELES = ('inferior', 'superior')
GEOMETRIA = ('caja_control_modular.stl',) + tuple('placa_%s.%s' % (n, e) for n in NIVELES for e in ('step', 'stl'))
APROBACIONES = (ZIP, 'manifest.json', 'verificacion-flujo.json', 'verificacion-p11.json', 'verificacion-fallos.json',
                'verificacion-reproduccion.json', 'plano-alojamiento.svg') + GEOMETRIA
COMPARADOS = ('analisis-alojamiento.json', 'plano-alojamiento.svg', 'verificacion-p11.json')
NX, NY, NZ, DZ = 130, 122, 350, .2  # 1 mm cells over the box plan, 0.2 mm layers up to z = 70
LAND = 2.0  # least material kept between two holes of a plate, or between a hole and an edge


def resolve(path=None):
    c = read(path or ROOT / CONFIG)
    for key, value in dict(revision='C3-P11', referencia='C3-M12', electronica='C3-E1', electronica_candidata='C3-Q8',
                           unidades='mm', salida=OUTPUT, sustituye_montaje=False, fabricacion_liberada=False,
                           niebla_habilitada=False, piezas_impresas=0).items():
        if c.get(key) != value or type(c.get(key)) is not type(value):
            raise ValueError('P11 referencias o permisos incompatibles: ' + key)
    if {e['ruta'] for e in c['fuentes']} != set(FUENTES):
        raise ValueError('Cierre de fuentes P11 incompleto')
    check_sources(c['fuentes'])
    catalog = read(ROOT / CATALOGO)
    pinned = {p['archivo']: p['sha256'] for p in catalog['piezas']}
    for name in PIEZAS:
        if sha(ROOT / M12 / (name + '.stl')) != pinned[name + '.stl']:
            raise ValueError('Malla M12 distinta de su catálogo: ' + name)
    if catalog['revision'] != c['referencia'] or read(ROOT / Q8)['revision'] != c['electronica_candidata']:
        raise ValueError('P11: revisiones de referencia incompatibles')
    if any(v is not None for v in c['medidas'].values()):
        raise ValueError('P11: lecturas en la configuración sin registro de ensayo')
    return c


def voxels(mesh):
    """Occupancy of a watertight mesh on the box grid, by casting one vertical line through each cell centre."""
    t = mesh.triangles
    a, b, c = t[:, 0], t[:, 1], t[:, 2]
    v0, v1 = b[:, :2] - a[:, :2], c[:, :2] - a[:, :2]
    den = v0[:, 0] * v1[:, 1] - v1[:, 0] * v0[:, 1]
    ok = np.abs(den) > 1e-12
    dn = np.where(ok, den, 1)[:, None]
    # Centres nudged off the half-millimetre lines where most edges of these meshes lie.
    xs = np.arange(NX) + .5 + 1e-4
    levels = (np.arange(NZ) + .5) * DZ
    out = np.zeros((NY, NX, NZ), bool)
    low, high = t[:, :, 1].min(1), t[:, :, 1].max(1)
    for j in range(NY):
        # Only the triangles this row of cell centres can cross: the result is the same and finely meshed plates stay quick.
        y = j + .5 + 2e-4
        s = ok & (low <= y) & (high >= y)
        if not s.any():
            continue
        dx, dy = xs[None, :] - a[s, 0:1], y - a[s, 1:2]
        u = (dx * v1[s, 1:2] - v1[s, 0:1] * dy) / dn[s]
        w = (v0[s, 0:1] * dy - dx * v0[s, 1:2]) / dn[s]
        hit = (u >= 0) & (w >= 0) & (u + w <= 1)
        z = a[s, 2:3] + u * (b[s, 2:3] - a[s, 2:3]) + w * (c[s, 2:3] - a[s, 2:3])
        for i in np.nonzero(hit.any(0))[0]:
            zi = np.sort(z[hit[:, i], i])
            for k in range(0, len(zi) - 1, 2):
                out[j, i] |= (levels > zi[k]) & (levels < zi[k + 1])
    return out


def crossings(mesh, points, axis):
    """Sorted coordinates where the line through each point, parallel to an axis, crosses a closed mesh.

    The grid of voxels() does not see anything finer than a cell: wall holes and the clearance of the
    panel parts are measured with these lines instead.
    """
    other = [i for i in range(3) if i != axis]
    t = mesh.triangles
    a, edge0, edge1 = t[:, 0], t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    v0, v1 = edge0[:, other], edge1[:, other]
    den = v0[:, 0] * v1[:, 1] - v1[:, 0] * v0[:, 1]
    ok = np.abs(den) > 1e-12
    dn = np.where(ok, den, 1)
    out = []
    for q in points:
        # Nudged off the round coordinates where most edges of these meshes lie.
        d0, d1 = q[0] + 1.3e-4 - a[:, other[0]], q[1] + 2.1e-4 - a[:, other[1]]
        u = (d0 * v1[:, 1] - v1[:, 0] * d1) / dn
        w = (v0[:, 0] * d1 - d0 * v0[:, 1]) / dn
        hit = ok & (u >= 0) & (w >= 0) & (u + w <= 1)
        out.append(np.sort(a[hit, axis] + u[hit] * edge0[hit, axis] + w[hit] * edge1[hit, axis]))
    return out


def solid(line, lo, hi):
    """Whether a closed mesh has material between two coordinates of a line, from its sorted crossings."""
    return any(line[k] < hi and line[k + 1] > lo for k in range(0, len(line) - 1, 2))


def block(x0, y0, x1, y1, z0=0, z1=NZ * DZ):
    """Index slices of the cells whose centres fall in a box."""
    cells = lambda lo, hi: slice(max(int(np.ceil(lo - .5)), 0), int(np.floor(hi - .5)) + 1)
    return cells(y0, y1), cells(x0, x1), slice(max(int(np.ceil(z0 / DZ - .5)), 0), int(np.floor(z1 / DZ - .5)) + 1)


def module_holes(c, fichas, names):
    """Fixing holes, in box coordinates, of the modules whose pattern is published: only the Arduino adapter."""
    holes = []
    for name in names:
        if name != 'ADP':
            raise ValueError('P11: sin patrón de taladros publicado para ' + name)
        a, b, d, e = next(h for h in c['huecos'] if h['id'] == name)['cuerpo_mm']
        length, width = fichas['adaptador']['contorno_mm']
        if e - b < d - a:
            raise ValueError('P11: el adaptador va con el lado largo en y')
        # Board centred in its slot, long side along y and the USB end towards the front wall.
        x0, y0 = (a + d - width) / 2, (b + e - length) / 2
        holes += [(round(x0 + v, 3), round(y0 + u, 3)) for u, v in fichas['adaptador']['taladros_fijacion_posiciones_mm']]
    return holes


def plate(c, fichas, level):
    """One perforated plate of the tray: shared outline, grid and columns, plus what its own level needs."""
    p = c['placas']
    (x0, x1), (y0, y1), t, grid = p['contorno_mm']['x'], p['contorno_mm']['y'], p['espesor_mm'], p['rejilla']
    notches = p['muescas_mm'] + p[level]['muescas_mm']
    solid_ = cq.Workplane('XY').box(x1 - x0, y1 - y0, t, centered=False).translate((x0, y0, 0))
    for a, b, d, e in notches:
        solid_ = solid_.cut(cq.Workplane('XY').box(d - a, e - b, t, centered=False).translate((a, b, 0)))
    columns = [tuple(q) for q in p['columnas']['posiciones_mm']]
    own = module_holes(c, fichas, p[level]['taladros_de_modulo'])
    radius = grid['taladro_mm'] / 2
    holes = []
    for x in np.arange(x0 + grid['margen_mm'], x1 - grid['margen_mm'] + 1e-9, grid['paso_mm']):
        for y in np.arange(y0 + grid['margen_mm'], y1 - grid['margen_mm'] + 1e-9, grid['paso_mm']):
            near_notch = any(a - radius - LAND < x < d + radius + LAND and b - radius - LAND < y < e + radius + LAND for a, b, d, e in notches)
            near_hole = any(np.hypot(x - q[0], y - q[1]) < 2 * radius + LAND for q in columns + own)
            if not near_notch and not near_hole:
                holes.append((float(x), float(y)))
    solid_ = solid_.cut(cq.Workplane('XY').pushPoints(holes + columns + own).circle(radius).extrude(t))
    return dict(solid=solid_, holes=holes, own=own, notches=notches)


def geometry(c, fichas, catalog, out):
    """Derived box mesh and both plate solids, exported; returns everything the analysis needs."""
    box, front = c['caja'], c['frente_de_mandos']
    case = trimesh.load(ROOT / M12 / (box['pieza'] + '.stl'))
    cut = box['vaciado_mm']
    void = trimesh.creation.box(extents=[cut[k][1] - cut[k][0] for k in 'xyz'])
    void.apply_translation([(cut[k][0] + cut[k][1]) / 2 for k in 'xyz'])
    tools = [void]
    face = front['cara_interior_y_mm']
    for m in front['mandos']:
        if m['paso_en_caja_mm']:
            # Through the front wall of the box only, a little proud of both faces so that no skin is left.
            bore = trimesh.creation.cylinder(radius=m['paso_en_caja_mm'] / 2, height=face + 1, sections=96)
            bore.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
            bore.apply_translation([m['eje_mm'][0], face / 2, m['eje_mm'][1]])
            tools.append(bore)
    clean = trimesh.boolean.difference([case] + tools, engine='manifold')
    clean.export(out / 'caja_control_modular.stl')
    plates = {}
    for level in NIVELES:
        plates[level] = plate(c, fichas, level)
        cq.exporters.export(plates[level]['solid'], str(out / ('placa_%s.step' % level)))
        cq.exporters.export(plates[level]['solid'], str(out / ('placa_%s.stl' % level)), tolerance=.01, angularTolerance=.05)
        plates[level].update(reloaded=cq.importers.importStep(str(out / ('placa_%s.step' % level))),
                             mesh=trimesh.load(out / ('placa_%s.stl' % level)))
    lid = trimesh.load(ROOT / M12 / (box['tapa'] + '.stl'))
    lid.apply_translation(box['tapa_a_local_mm'])
    hatch = trimesh.load(ROOT / M12 / (box['registro'] + '.stl'))
    hatch.apply_translation(box['registro_a_local_mm'])
    # Front wall of the base brought to box coordinates with the placements of the M12 catalogue.
    placed = {i['id']: np.array(i['stl_a_mundo_mm']) for i in catalog['instancias']}
    wall = trimesh.load(ROOT / M12 / (front['pared_base'] + '.stl'))
    wall.apply_transform(np.linalg.inv(placed[box['pieza']]) @ placed[front['pared_base']])
    return dict(case=case, clean=clean, lid=lid, hatch=hatch, wall=wall, plates=plates, origin=placed[box['pieza']][:3, 3])


def levels(c, q8):
    """Heights of both levels and the height each slot can take, from plates, spacers and clearances."""
    p, n = c['placas'], c['niveles']
    t = p['espesor_mm']
    lower = p['inferior_z_mm']
    upper = lower + t + p['columnas']['longitud_mm']
    lid = c['caja']['cavidad_mm']['z'][1]
    plates = dict(inferior=[lower, lower + t], superior=[upper, upper + t])
    ceiling = dict(inferior=upper - n['inferior']['holgura_superior_mm'], superior=lid - n['superior']['holgura_superior_mm'])
    limits = {m['id']: m['medidas_maximas_mm'] for m in q8['modulos'] if m.get('medidas_maximas_mm')}
    slots = {}
    for h in c['huecos']:
        level = h['nivel']
        base = plates[level][1] + (n[level]['separador_mm'] if h['sobre_separadores'] else 0)
        x0, y0, x1, y1 = h['cuerpo_mm']
        slots[h['id']] = dict(nivel=level, base_z_mm=base, techo_z_mm=ceiling[level], altura_disponible_mm=ceiling[level] - base,
                              planta_mm=sorted([x1 - x0, y1 - y0], reverse=True), medida_maxima_q8_mm=limits.get(h['id']))
    return plates, ceiling, slots


def stacked(lengths, room, bins):
    """First-fit decreasing of splice lengths into equal lanes; returns the lanes used or None if one is left out."""
    free = [room] * bins
    for length in sorted(lengths, reverse=True):
        k = next((i for i, v in enumerate(free) if v >= length - 1e-9), None)
        if k is None:
            return None
        free[k] -= length
    return sum(v < room for v in free)


def analyze(c, q8, fichas, catalog, g):
    """Every check of the housing: occupancy of box, lid and plates in 1 mm / 0.2 mm cells, and lines through the meshes for the panel parts."""
    fails, findings = [], []

    def need(ok, key):
        if not ok and key not in fails:
            fails.append(key)

    def r(x):
        return round(float(x), 2)

    box, p, front = c['caja'], c['placas'], c['frente_de_mandos']
    need(c['resolucion']['planta_mm'] == 1.0 and c['resolucion']['altura_mm'] == DZ and c['resolucion']['holgura_de_huecos_mm'] >= 1.0, 'resolucion.declarada')
    grow = c['resolucion']['holgura_de_huecos_mm'] + c['resolucion']['planta_mm'] / 2
    original, clean = voxels(g['case']), voxels(g['clean'])
    cover = voxels(g['lid']) | voxels(g['hatch'])
    g['cells'] = dict(clean=clean, cover=cover)  # the drawing shows posts and bosses from the same occupancy
    cut, cavity, face = box['vaciado_mm'], box['cavidad_mm'], front['cara_interior_y_mm']
    inside = block(cut['x'][0], cut['y'][0], cut['x'][1], cut['y'][1], cut['z'][0], cut['z'][1])
    parts = front['mandos']
    bored = [m for m in parts if m['paso_en_caja_mm']]

    def disc(m, radius):
        """Cells of the x–z plane within a radius of the axis of a panel part."""
        x, z = np.arange(NX)[:, None] + .5, (np.arange(NZ)[None, :] + .5) * DZ
        return (x - m['eje_mm'][0]) ** 2 + (z - m['eje_mm'][1]) ** 2 < radius ** 2

    def ring(m, radius, n=24):
        return [(m['eje_mm'][0] + radius * np.cos(v), m['eje_mm'][1] + radius * np.sin(v)) for v in np.linspace(0, 2 * np.pi, n, endpoint=False)]

    # Derived box: empty where it was cut and bored, the same mesh everywhere else, still closed.
    wall_rows = block(0, 0, 1, face)[0]
    kept = np.ones(original.shape, bool)
    kept[inside] = False
    drilled = np.zeros(original.shape, bool)
    for m in bored:
        kept[wall_rows] &= ~disc(m, m['paso_en_caja_mm'] / 2 + 1)[None]
        drilled[wall_rows] |= disc(m, m['paso_en_caja_mm'] / 2)[None]
    drilled[inside] = False
    need(not clean[inside].any(), 'caja.vaciado_completo')
    need(np.array_equal(original[kept], clean[kept]), 'caja.exterior_y_resaltes_de_tapa_intactos')
    need(g['clean'].is_watertight and np.allclose(g['clean'].bounds, g['case'].bounds), 'caja.malla_cerrada_con_la_misma_envolvente')
    removed = g['case'].volume - g['clean'].volume
    need(removed > 0 and abs(removed - (original[inside].sum() + original[drilled].sum()) * DZ) < .03 * removed, 'caja.volumen_retirado_coherente')
    anchors = [f for f in catalog['fijaciones'] if f['grupo'] in ('caja_a_base', 'tapa_a_caja')]
    for f in anchors:
        x, y, z = np.array(f['tuerca_inicio_mm']) - g['origin']
        need(not (cut['x'][0] < x < cut['x'][1] and cut['y'][0] < y < cut['y'][1] and cut['z'][0] < z < cut['z'][1]),
             'caja.fijacion_fuera_del_vaciado.' + f['id'])
        need(not any(y < face + 2 and np.hypot(x - m['eje_mm'][0], z - m['eje_mm'][1]) < m['paso_en_caja_mm'] / 2 + 3 for m in bored),
             'caja.fijacion_fuera_de_los_pasos.' + f['id'])
    need(len(anchors) == 8 and all(n + '.stl' in {q['archivo'] for q in catalog['piezas']} for n in box['piezas_m12_que_no_se_montan']),
         'caja.fijaciones_y_piezas_en_el_catalogo')
    under = block(cavity['x'][0] + 2, cavity['y'][0] + 2, cavity['x'][1] - 2, cavity['y'][1] - 2)
    covered = cover[under[0], under[1], int(cavity['z'][1] / DZ):].any(2)
    # Lid and hatch close the cavity at its nominal ceiling, apart from the fit gap around the hatch.
    need(covered.mean() > .97 and not cover[under[0], under[1], :int(cut['z'][1] / DZ)].any(), 'caja.techo_de_la_cavidad_medido')
    hanging = cover[under[0], under[1], :int(cavity['z'][1] / DZ)].any(2)
    lowest = float((np.argmax(cover[under[0], under[1]], 2)[hanging].min() + 0) * DZ) if hanging.any() else float(cavity['z'][1])
    for i, m in enumerate(bored):
        top = g['case'].bounds[1][2] - (m['eje_mm'][1] + m['paso_en_caja_mm'] / 2)
        between = min([np.hypot(*np.subtract(m['eje_mm'], o['eje_mm'])) - (m['paso_en_caja_mm'] + o['paso_en_caja_mm']) / 2 for o in bored[:i]], default=top)
        need(min(top, between) >= LAND, 'caja.pared_entre_pasos.' + m['id'])

    # Plates: valid solids, the same after STEP, and each goes down from the top to its seat.
    (x0, x1), (y0, y1), t = p['contorno_mm']['x'], p['contorno_mm']['y'], p['espesor_mm']
    plates, ceiling, slots = levels(c, q8)
    gap = p['holgura_paredes_mm']
    reach = int(round(gap))
    footprint, seated, report = {}, {}, {}
    occupied = clean.copy()
    for level, (z0, z1) in plates.items():
        q = g['plates'][level]
        area = (x1 - x0) * (y1 - y0) - sum((d - a) * (e - b) for a, b, d, e in q['notches'])
        bores = len(q['holes']) + len(p['columnas']['posiciones_mm']) + len(q['own'])
        volume = (area - bores * np.pi * (p['rejilla']['taladro_mm'] / 2) ** 2) * t
        body = q['solid'].val()
        need(body.isValid() and abs(body.Volume() - volume) < 1e-6 * volume, 'placa.%s.solido_valido_con_su_volumen' % level)
        need(abs(q['reloaded'].val().Volume() - volume) < 1e-6 * volume, 'placa.%s.step_recargado' % level)
        need(q['mesh'].is_watertight and abs(q['mesh'].volume - volume) < .002 * volume, 'placa.%s.stl_cerrado' % level)
        plan = np.zeros((NY, NX), bool)
        fy, fx, _ = block(x0, y0, x1, y1)
        plan[fy, fx] = True
        for a, b, d, e in q['notches']:
            ny, nx, _ = block(a, b, d, e)
            plan[ny, nx] = False
        grown = plan.copy()
        for sy in range(-reach, reach + 1):
            for sx in range(-reach, reach + 1):
                grown |= np.roll(np.roll(plan, sy, 0), sx, 1)
        k0 = block(0, 0, 1, 1, z0, z1)[2].start
        # Nothing of the box above the seat within the plate outline grown by the wall clearance.
        need(not clean[grown, k0:].any(), 'placa.%s.baja_desde_arriba_con_holgura' % level)
        cells = voxels(q['mesh'])
        shift = int(round(z0 / DZ))
        seated[level] = np.zeros_like(cells)
        seated[level][:, :, shift:] = cells[:, :, :NZ - shift]
        need(not (seated[level] & clean).any(), 'placa.%s.sin_interferencia' % level)
        # The same plate in the box as M12 leaves it: what its C3-E1 internals would take from it.
        clash = (seated[level] & original).sum() * DZ
        if clash > 0:
            findings.append(dict(placa=level, choca_con_la_caja_sin_vaciar_mm3=round(float(clash), 1)))
        occupied |= seated[level]
        footprint[level] = plan
        for name, points in (('columna', p['columnas']['posiciones_mm']), ('taladro_de_modulo', q['own'])):
            for x, y in points:
                around = [(x + (grid_r + LAND - .5) * np.cos(v), y + (grid_r + LAND - .5) * np.sin(v)) for v in np.linspace(0, 2 * np.pi, 12, endpoint=False)
                          for grid_r in [p['rejilla']['taladro_mm'] / 2]]
                need(all(x0 < u < x1 and y0 < v < y1 and plan[int(v), int(u)] for u, v in around), 'placa.%s.%s_con_material_alrededor.%s_%s' % (level, name, x, y))
        report[level] = dict(z_mm=[r(z0), r(z1)], taladros_de_rejilla=len(q['holes']), taladros_de_columna=len(p['columnas']['posiciones_mm']),
                             taladros_de_modulo=[list(h) for h in q['own']], muescas=len(q['notches']), volumen_cm3=r(volume / 1000))
    need(abs(plates['inferior'][0] - cavity['z'][0]) < 1e-9, 'placa.inferior.apoya_en_el_suelo')
    need(original[footprint['inferior'], block(0, 0, 1, 1, *plates['inferior'])[2].start - 1].mean() > .95, 'placa.inferior.suelo_bajo_la_placa')
    column_span = (plates['inferior'][1], plates['superior'][0])

    # Slots: on their plate, apart from each other and from the columns, under the next plate or the lid.
    limits = {m['id']: m for m in q8['modulos'] if m.get('medidas_maximas_mm')}
    need(set(slots) == set(limits), 'huecos.uno_por_modulo_con_medida_maxima')
    need(set(c['sin_hueco']) | set(slots) == {m['id'] for m in q8['modulos']} and not set(c['sin_hueco']) & set(slots), 'huecos.todos_los_modulos_de_q8_situados')
    bodies = {h['id']: h for h in c['huecos']}
    volumes = {}  # name -> boxes (x0, y0, x1, y1, z0, z1) its module may fill
    for name, h in bodies.items():
        s, (a, b, d, e) = slots[name], h['cuerpo_mm']
        limit = s['medida_maxima_q8_mm']
        if not limit:
            continue
        top = s['base_z_mm'] + limit[2]
        need(s['planta_mm'] == limit[:2], 'hueco.%s.planta_igual_a_la_medida_maxima' % name)
        need(limit[2] <= s['altura_disponible_mm'] + 1e-9, 'hueco.%s.altura' % name)
        need(x0 <= a and d <= x1 and y0 <= b and e <= y1 and footprint[s['nivel']][block(a, b, d, e)[:2]].all(), 'hueco.%s.sobre_la_placa' % name)
        profile = h.get('perfil')
        if profile:
            # A tall band between two low sides: only the band reaches the full height of the slot.
            u, v = profile['banda_alta_x_mm']
            low = s['base_z_mm'] + profile['altura_lateral_max_mm']
            need(a < u < v < d and low < top, 'hueco.%s.perfil_dentro_del_cuerpo' % name)
            need(limits[name].get('altura_lateral_max_mm') == profile['altura_lateral_max_mm'], 'hueco.%s.perfil_igual_a_la_lista_de_compra' % name)
            volumes[name] = [(u, b, v, e, s['base_z_mm'], top), (a, b, u, e, s['base_z_mm'], low), (v, b, d, e, s['base_z_mm'], low)]
        else:
            volumes[name] = [(a, b, d, e, s['base_z_mm'], top)]
        for a2, b2, d2, e2, z2, top2 in volumes[name]:
            # Grown by the clearance plus half a cell: cells are sampled at their centres, so anything
            # closer than the clearance is then seen whatever its position within a cell.
            cells = block(a2 - grow, b2 - grow, d2 + grow, e2 + grow, z2, top2)
            need(not occupied[cells].any(), 'hueco.%s.libre_de_caja_y_placas' % name)
            need(not clean[cells[0], cells[1], cells[2].start:].any(), 'hueco.%s.baja_con_la_bandeja' % name)
            if s['nivel'] == 'superior':
                need(not cover[cells].any(), 'hueco.%s.bajo_la_tapa' % name)
        cells = block(a, b, d, e, s['base_z_mm'], top)
        for other, o in bodies.items():
            if other != name and o['nivel'] == h['nivel']:
                for a2, b2, d2, e2 in [o['cuerpo_mm']] + o['cables_mm']:
                    need(not (a < d2 and a2 < d and b < e2 and b2 < e), 'hueco.%s.separado_de.%s' % (name, other))
        for x, y in p['columnas']['posiciones_mm']:
            need(np.hypot(x - min(max(x, a), d), y - min(max(y, b), e)) >= p['columnas']['exterior_mm'] / 2 + .5, 'hueco.%s.libre_de_columnas' % name)
        for a2, b2, d2, e2 in h['cables_mm']:
            need(cavity['x'][0] <= a2 and d2 <= cavity['x'][1] and not clean[block(a2, b2, d2, e2, s['base_z_mm'], top)].any(), 'hueco.%s.margen_de_cables_libre' % name)
        # The same slot in the box as M12 leaves it: what its C3-E1 internals would take from it.
        clash = original[cells].sum() * DZ
        if clash > 0:
            findings.append(dict(hueco=name, choca_con_la_caja_sin_vaciar_mm3=round(float(clash), 1)))
        size = limits[name].get('envolvente_mm')
        need(bool(size) and all(u <= v for u, v in zip(sorted(size[:2], reverse=True) + size[2:], limit)), 'hueco.%s.admite_la_envolvente_supuesta' % name)
    # Without the cut the harness does not fit: otherwise the derived box would be an unneeded change.
    need(bool(findings), 'caja.el_vaciado_es_necesario')
    own = g['plates']['superior']['own']
    board = bodies.get('ADP', {}).get('cuerpo_mm')
    need(len(own) == 4 and bool(board) and all(board[0] < x < board[2] and board[1] < y < board[3] for x, y in own), 'placa.superior.taladros_del_adaptador_bajo_su_hueco')

    # Splice zones: every dry splice of Q8 in one, stacked flat within the height of its level.
    sizes = q8['alojamiento']['envolvente_empalmes_mm']
    splices = {e['id']: e for e in q8['empalmes']}
    dry = sorted(k for k, e in splices.items() if e.get('fase', 'seca') == 'seca')
    need(sorted(s for z in c['zonas_de_empalmes'] for s in z['empalmes']) == dry, 'zonas.cada_empalme_seco_en_una_zona')
    need(set(c['empalmes_fuera']) == set(splices) - set(dry), 'zonas.empalmes_de_niebla_declarados_fuera')
    depth, thick = max(v[1] for v in sizes.values()), max(v[2] for v in sizes.values())
    zones = {}
    for zone in c['zonas_de_empalmes'] + c['zonas_libres']:
        a, b, d, e = zone['zona_mm']
        level, name = zone['nivel'], zone['id']
        z0, z1 = plates[level][1], ceiling[level]
        need(not any(o['nivel'] == level and a < q[2] and q[0] < d and b < q[3] and q[1] < e for o in bodies.values() for q in [o['cuerpo_mm']] + o['cables_mm']),
             'zona.%s.sin_huecos_ni_margenes_dentro' % name)
        need(footprint[level][block(a, b, d, e)[:2]].all() and not occupied[block(a, b, d, e, z0, z1)].any(), 'zona.%s.sobre_la_placa_y_libre' % name)
        need(level != 'superior' or not cover[block(a, b, d, e, z0, z1)].any(), 'zona.%s.bajo_la_tapa' % name)
        need(level != 'inferior' or all(np.hypot(x - min(max(x, a), d), y - min(max(y, b), e)) >= p['columnas']['exterior_mm'] / 2 for x, y in p['columnas']['posiciones_mm']),
             'zona.%s.libre_de_columnas' % name)
        zones[name] = dict(nivel=level, zona_mm=zone['zona_mm'], altura_mm=r(z1 - z0))
        if 'empalmes' not in zone:
            continue
        along_, across = (d - a, e - b) if zone['eje_largo'] == 'x' else (e - b, d - a)
        lanes, layers = int(across // (depth + .4)), int((z1 - z0) // (thick + .1))
        known = [s for s in zone['empalmes'] if s in splices]
        # One millimetre more than each connector for the next one in its lane.
        used = stacked([sizes[splices[s]['modelo']][0] + 1 for s in known], along_, lanes * layers)
        need(used is not None and len(known) == len(zone['empalmes']), 'zona.%s.empalmes_caben_apilados' % name)
        zones[name].update(empalmes=zone['empalmes'], carriles=lanes, capas=layers, pilas_usadas=used, pilas_disponibles=lanes * layers,
                           largo_ocupado_mm=r(sum(sizes[splices[s]['modelo']][0] + 1 for s in known)), largo_disponible_mm=r(along_ * lanes * layers))

    # Panel parts: the holes M12 already has, measured on its meshes, and the room behind them.
    base_t, play, box_t = front['espesor_pared_base_mm'], front['juego_entre_paredes_mm'], front['espesor_pared_caja_mm']
    panel = {m['id']: m['montaje_en_panel'] for m in q8['modulos'] if 'montaje_en_panel' in m}
    need(set(panel) == {m['id'] for m in parts} and set(panel) <= set(c['sin_hueco']), 'mandos.los_de_la_lista_de_compra')
    need(abs(face - box_t) < 1e-9, 'mandos.cara_interior_de_la_pared')
    lower_plan = np.argwhere(footprint['inferior'])
    blocked, panel_report = False, {}
    solids = [(n, v) for n, boxes in volumes.items() for v in boxes]
    margins = [(n, (*q, slots[n]['base_z_mm'], slots[n]['base_z_mm'] + slots[n]['medida_maxima_q8_mm'][2])) for n, h in bodies.items() if n in volumes for q in h['cables_mm']]
    reserved = [(z['id'], (*z['zona_mm'], plates[z['nivel']][1], ceiling[z['nivel']])) for z in c['zonas_de_empalmes'] + c['zonas_libres']]
    posts = [('columna', (x - 3, y - 3, x + 3, y + 3, *column_span)) for x, y in p['columnas']['posiciones_mm']]
    for m in parts:
        name, (ex, ez), hole = m['id'], m['eje_mm'], m['taladro_mm']
        # Wall thicknesses read on a line through solid wall beside the hole.
        beside = [(ex - hole / 2 - 2.5, ez)]
        line_base, line_box = crossings(g['wall'], beside, 1)[0], crossings(g['case'], beside, 1)[0]
        first = lambda line: (line[0], line[1]) if len(line) >= 2 else (np.nan, np.nan)
        (b0, b1), (c0, c1) = first(line_base), first(line_box)
        need(abs(b1 - b0 - base_t) < .05 and abs(c0 - b1 - play) < .05 and abs(c1 - c0 - box_t) < .05 and abs(c0) < .05, 'mando.%s.paredes_medidas' % name)
        for label, mesh, lo, hi in (('base', g['wall'], -play - base_t, -play), ('caja', g['case'], 0, box_t)):
            through = [solid(s, lo, hi) for s in crossings(mesh, [(ex, ez)] + ring(m, hole / 2 - .3), 1)]
            edge = [solid(s, lo, hi) for s in crossings(mesh, ring(m, hole / 2 + .5), 1)]
            need(not any(through) and all(edge), 'mando.%s.taladro_de_m12_en_la_%s' % (name, label))
        clamp = base_t + (0 if m['paso_en_caja_mm'] else play + box_t)
        need(abs(m['panel_mm'] - clamp) < .05, 'mando.%s.espesor_de_panel' % name)
        need(name in panel and all(panel[name][k] == m[k] for k in ('taladro_mm', 'cuerpo_diametro_max_mm', 'fondo_max_mm', 'panel_mm')), 'mando.%s.igual_a_la_lista_de_compra' % name)
        if m['paso_en_caja_mm']:
            bore = m['paso_en_caja_mm']
            need(bore >= m['cuerpo_diametro_max_mm'] + 2, 'mando.%s.paso_mayor_que_el_cuerpo' % name)
            through = [solid(s, 0, box_t) for s in crossings(g['clean'], [(ex, ez)] + ring(m, bore / 2 - .3), 1)]
            edge = [solid(s, 0, box_t) for s in crossings(g['clean'], ring(m, bore / 2 + .6), 1)]
            need(not any(through) and all(edge), 'mando.%s.paso_abierto_en_la_caja' % name)
        # Body: a cylinder behind the inner face, as deep as the purchase limit allows from the outer face.
        end = m['fondo_max_mm'] - base_t - play
        radius = m['cuerpo_diametro_max_mm'] / 2
        need(end > face, 'mando.%s.fondo' % name)
        tight = radius + m['holgura_mm']
        columns_ = [(x, y, np.sqrt(tight ** 2 - (x - ex) ** 2)) for x in np.arange(ex - tight + .25, ex + tight, .5) for y in np.arange(face + .25, end, .5)]
        for mesh in (g['clean'], g['lid'], g['hatch']):
            lines = crossings(mesh, [(x, y) for x, y, _ in columns_], 2)
            need(not any(solid(line, ez - h, ez + h) for line, (_, _, h) in zip(lines, columns_)), 'mando.%s.cuerpo_libre_de_caja_y_tapa' % name)
        wide = radius + grow
        rows = block(0, face, 1, end + grow)[0]
        need(not any((seated[level][rows] & disc(m, wide)[None]).any() for level in NIVELES), 'mando.%s.libre_de_placas' % name)

        def near(q):
            a, b, d, e, z0, z1 = q
            return b < end + grow and e > face and np.hypot(ex - min(max(ex, a), d), ez - min(max(ez, z0), z1)) < wide

        for kind, items in (('huecos', solids), ('margenes_de_cables', margins), ('zonas', reserved), ('columnas', posts)):
            for other, q in items:
                need(not near(q), 'mando.%s.libre_de_%s.%s' % (name, kind, other))
        # Whether the lower plate, going down, would have to pass where this body will be.
        crosses = bool(((np.abs(lower_plan[:, 1] + .5 - ex) < radius) & (lower_plan[:, 0] + .5 > face) & (lower_plan[:, 0] + .5 < end)).any())
        blocked |= crosses
        panel_report[name] = dict(eje_mm=m['eje_mm'], taladro_mm=hole, sujecion=m['sujecion'], panel_mm=m['panel_mm'], paso_en_caja_mm=m['paso_en_caja_mm'],
                                  cuerpo_diametro_max_mm=m['cuerpo_diametro_max_mm'], fondo_max_mm=m['fondo_max_mm'], reserva_y_mm=[r(face), r(end)],
                                  reserva_z_mm=[r(ez - radius), r(ez + radius)], holgura_comprobada_mm=m['holgura_mm'], cruza_el_paso_de_la_placa_inferior=crosses)
    need(c['montaje']['orden'] == (['bandeja', 'mandos'] if blocked else c['montaje']['orden']), 'montaje.bandeja_antes_que_los_mandos')

    # Cable way out: the service window M12 already has in the +x wall, and the aisle beside the plates.
    exit_ = c['salida_de_cables']
    window = block(cavity['x'][1], exit_['ventana_mm']['y'][0], cavity['x'][1] + 3, exit_['ventana_mm']['y'][1], *exit_['ventana_mm']['z'])
    aisle = block(exit_['pasillo_mm']['x'][0], cavity['y'][0] + 14, exit_['pasillo_mm']['x'][1], cavity['y'][1] - 14, cavity['z'][0], cut['z'][1])
    need(clean[window].mean() < .02, 'cables.ventana_de_servicio_abierta')
    need(not occupied[aisle].any() and exit_['pasillo_mm']['x'][0] >= x1, 'cables.pasillo_libre_junto_a_las_placas')

    return dict(
        revision='C3-P11', resultado='superado' if not fails else 'fallido', criterios_no_cumplidos=fails,
        alcance='Ocupación de mallas M12 y de dos sólidos nuevos en celdas de 1 mm y capas de 0,2 mm, y rectas a través de las mallas para los mandos; medidas de módulos y de mandos supuestas, sin piezas reales',
        cavidad_mm=dict(x=cavity['x'], y=cavity['y'], z=cavity['z'], planta=[cavity['x'][1] - cavity['x'][0], cavity['y'][1] - cavity['y'][0]],
                        altura=cavity['z'][1] - cavity['z'][0], resaltes_bajo_la_tapa_hasta_z=r(lowest), celdas_bajo_resaltes=int(hanging.sum())),
        caja=dict(volumen_retirado_cm3=r(removed / 1000), volumen_original_cm3=r(g['case'].volume / 1000), exterior_identico='caja.exterior_y_resaltes_de_tapa_intactos' not in fails,
                  pasos_en_la_pared_frontal={m['id']: m['paso_en_caja_mm'] for m in bored},
                  piezas_m12_que_no_se_montan=box['piezas_m12_que_no_se_montan'], malla_derivada=True, solido_parametrico=False),
        placas=dict(contorno_mm=[x1 - x0, y1 - y0, t], holgura_a_paredes_mm=gap, **report),
        niveles_z_mm={k: [r(v[0]), r(v[1])] for k, v in plates.items()},
        huecos={k: dict(nivel=s['nivel'], planta_mm=s['planta_mm'], base_z_mm=r(s['base_z_mm']), altura_disponible_mm=r(s['altura_disponible_mm']),
                        altura_maxima_q8_mm=s['medida_maxima_q8_mm'][2] if s['medida_maxima_q8_mm'] else None,
                        margen_de_altura_mm=r(s['altura_disponible_mm'] - s['medida_maxima_q8_mm'][2]) if s['medida_maxima_q8_mm'] else None,
                        **({'perfil': bodies[k]['perfil']} if 'perfil' in bodies[k] else {}))
                for k, s in slots.items()},
        frente_de_mandos=dict(pared_base_mm=base_t, juego_mm=play, pared_caja_mm=box_t, dos_paredes_mm=r(base_t + play + box_t), mandos=panel_report),
        montaje=dict(orden=c['montaje']['orden'], la_bandeja_pasa_con_los_mandos_montados=not blocked),
        hallazgo_caja_sin_vaciar=findings,
        sin_hueco=c['sin_hueco'], zonas=zones, empalmes_fuera=c['empalmes_fuera'],
        pendientes=['Medidas reales de cada módulo, sobre todo la altura del adaptador con el Nano, la de sus bornas y la del módulo de relés',
                    'Fondo real de pulsador, potenciómetro y jack con sus cables doblados',
                    'Posición de los taladros de relés, convertidor y divisor: la rejilla es genérica',
                    'La caja derivada es una malla; su sólido paramétrico queda para la migración de la caja',
                    'Portafusibles y empalme de la rama del atomizador: sin sitio hasta definir esa rama',
                    'Recorridos de cables fuera de la caja y mantenimiento con el arnés puesto'],
        sustituye_montaje=False, fabricacion_liberada=False, niebla='OFF', ensayos_fisicos=0)


def drawing(c, a, g):
    """Plan of both levels at 4 px/mm, from the same numbers the analysis used."""
    s, pad, p, cav = 4, 30, c['placas'], c['caja']['cavidad_mm']
    width = cav['x'][1] - cav['x'][0] + 14
    posts = g['cells']['clean'][:, :, int(50 / DZ):].any(2)
    bosses = g['cells']['cover'][:, :, :int(cav['z'][1] / DZ)].any(2)
    face = c['frente_de_mandos']['cara_interior_y_mm']
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" font-family="Helvetica, Arial, sans-serif">' % (2 * (width * s + pad) + pad, 122 * s + 150),
           '<rect width="100%" height="100%" fill="#ffffff"/>',
           '<text x="30" y="30" font-size="18" font-weight="bold" fill="#111">GTWIND · C3-P11 · alojamiento del arnés Q8 en la caja seca (planta, mm locales de la caja)</text>']
    for n, level in enumerate(NIVELES):
        ox = pad + n * (width * s + pad)

        def X(x):
            return ox + (x - cav['x'][0] + 2) * s

        def Y(y):
            return 60 + (122 - y) * s

        def rect(a, b, d, e, style):
            return '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" %s/>' % (X(a), Y(e), (d - a) * s, (e - b) * s, style)

        z = a['niveles_z_mm'][level]
        roof = a['niveles_z_mm']['superior'][0] if level == 'inferior' else cav['z'][1]
        plate_ = g['plates'][level]
        out.append('<text x="%d" y="54" font-size="14" font-weight="bold" fill="#111">Nivel %s · placa de z %s a %s</text>' % (ox, level, z[0], z[1]))
        out.append(rect(cav['x'][0] - 3, 0, cav['x'][1] + 3, 122, 'fill="#cfd8dc"'))
        out.append(rect(cav['x'][0], cav['y'][0], cav['x'][1], cav['y'][1], 'fill="#ffffff"'))
        w = c['salida_de_cables']['ventana_mm']
        out.append(rect(cav['x'][1], w['y'][0], cav['x'][1] + 3, w['y'][1], 'fill="#ffffff" stroke="#e67e00" stroke-dasharray="4 3"'))
        (x0, x1), (y0, y1) = p['contorno_mm']['x'], p['contorno_mm']['y']
        out.append(rect(x0, y0, x1, y1, 'fill="#f1f8e9" stroke="#558b2f" stroke-width="1.5"'))
        for q in plate_['notches']:
            out.append(rect(*q, 'fill="#ffffff" stroke="#558b2f" stroke-width="1"'))
        out += ['<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#c5e1a5"/>' % (X(x), Y(y), p['rejilla']['taladro_mm'] / 2 * s) for x, y in plate_['holes']]
        def cells(mask, color):
            return [rect(cav['x'][0] + i, cav['y'][0] + j, cav['x'][0] + i + 1, cav['y'][0] + j + 1, 'fill="%s" fill-opacity="0.85"' % color)
                    for j, i in zip(*np.nonzero(mask[cav['y'][0]:cav['y'][1], cav['x'][0]:cav['x'][1]]))]

        out += cells(posts, '#90a4ae')
        for zone in c['zonas_de_empalmes'] + c['zonas_libres']:
            if zone['nivel'] != level:
                continue
            out.append(rect(*zone['zona_mm'], 'fill="#fff3e0" fill-opacity="0.8" stroke="#e67e00" stroke-dasharray="5 3"'))
            lines = ['USB'] if 'empalmes' not in zone else ['Empalmes'] + zone['empalmes']
            tall = zone['zona_mm'][3] - zone['zona_mm'][1] > 40
            for k, text in enumerate(lines if tall else [lines[0], ' '.join(lines[1:])] if lines[1:] else lines):
                out.append('<text x="%.1f" y="%.1f" font-size="%s" fill="#e65100"%s>%s</text>'
                           % (X(zone['zona_mm'][0]) + 5, Y(zone['zona_mm'][3]) + 15 + 13 * k, 11 if k == 0 else 10, ' font-weight="bold"' if k == 0 else '', text))
        for h in c['huecos']:
            if h['nivel'] != level:
                continue
            for q in h['cables_mm']:
                out.append(rect(*q, 'fill="#e3f2fd" stroke="#1565c0" stroke-dasharray="3 3" stroke-width="0.8"'))
            aa, b, d, e = h['cuerpo_mm']
            slot = a['huecos'][h['id']]
            out.append(rect(aa, b, d, e, 'fill="#bbdefb" stroke="#0d47a1" stroke-width="1.5"'))
            if 'perfil' in h:
                u, v = h['perfil']['banda_alta_x_mm']
                out.append(rect(u, b, v, e, 'fill="#90caf9" stroke="#0d47a1" stroke-width="0.8" stroke-dasharray="6 3"'))
                out.append('<text x="%.1f" y="%.1f" font-size="10.5" text-anchor="middle" fill="#0d47a1">Nano · USB al frente</text>' % ((X(u) + X(v)) / 2, Y(b) - 6))
                for side in ((aa + u) / 2, (v + d) / 2):
                    out.append('<text x="%.1f" y="%.1f" font-size="10" text-anchor="middle" fill="#0d47a1" transform="rotate(-90 %.1f %.1f)">bornas ≤ %g de alto</text>'
                               % (X(side), (Y(b) + Y(e)) / 2, X(side), (Y(b) + Y(e)) / 2, h['perfil']['altura_lateral_max_mm']))
            vertical = (d - aa) < 30
            cx, cy = (X(aa) + X(d)) / 2, (Y(b) + Y(e)) / 2
            turn = ' transform="rotate(-90 %.1f %.1f)"' % (cx, cy) if vertical else ''
            out.append('<text x="%.1f" y="%.1f" font-size="13" font-weight="bold" text-anchor="middle" fill="#0d47a1"%s>%s</text>' % (cx, cy - 2, turn, h['id']))
            out.append('<text x="%.1f" y="%.1f" font-size="10.5" text-anchor="middle" fill="#0d47a1"%s>máx. %g × %g × %g</text>'
                       % (cx, cy + 12, turn, slot['planta_mm'][0], slot['planta_mm'][1], slot['altura_maxima_q8_mm']))
        out += ['<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="#0d47a1" stroke-width="1.5"/>' % (X(x), Y(y), p['rejilla']['taladro_mm'] / 2 * s) for x, y in plate_['own']]
        out += ['<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#6d4c41"/>' % (X(x), Y(y), p['columnas']['exterior_mm'] / 2 * s) for x, y in p['columnas']['posiciones_mm']]
        if level == 'superior':
            out += cells(bosses, '#ef9a9a')
        # Panel parts whose body is within the heights of this level; those on one axis share their labels.
        here = [(name, m) for name, m in a['frente_de_mandos']['mandos'].items() if m['reserva_z_mm'][1] > z[0] and m['reserva_z_mm'][0] < roof]
        for name, m in here:
            ex, half = m['eje_mm'][0], m['cuerpo_diametro_max_mm'] / 2
            out.append(rect(ex - half, face, ex + half, m['reserva_y_mm'][1], 'fill="#e1bee7" fill-opacity="0.75" stroke="#6a1b9a" stroke-width="1.2" stroke-dasharray="5 3"'))
            out.append(rect(ex - m['taladro_mm'] / 2, 0, ex + m['taladro_mm'] / 2, face, 'fill="#6a1b9a"'))
        for k, (name, m) in enumerate(here):
            ex = m['eje_mm'][0]
            row = sum(o['eje_mm'][0] == ex for _, o in here[:k])
            out.append('<text x="%.1f" y="%.1f" font-size="11" font-weight="bold" text-anchor="middle" fill="#4a148c">%s</text>' % (X(ex), Y(face) - 22 - 26 * row, name))
            out.append('<text x="%.1f" y="%.1f" font-size="9.5" text-anchor="middle" fill="#4a148c">z %g–%g</text>' % (X(ex), Y(face) - 10 - 26 * row, m['reserva_z_mm'][0], m['reserva_z_mm'][1]))
        out.append('<text x="%.1f" y="%.1f" font-size="11" text-anchor="middle" fill="#455a64">Frente de la base: pulsador, potenciómetro y jack</text>' % ((X(cav['x'][0]) + X(cav['x'][1])) / 2, Y(0) + 14))
    y = 60 + 122 * s + 40
    legend = [('#bbdefb', 'Hueco reservado a un módulo (medida máxima de compra)'), ('#e3f2fd', 'Margen para cables'), ('#fff3e0', 'Zona de empalmes o del USB'),
              ('#e1bee7', 'Cuerpo reservado a un mando de panel'), ('#6d4c41', 'Columna de separadores M3'), ('#f1f8e9', 'Placa perforada'),
              ('#90a4ae', 'Postes de la caja'), ('#ef9a9a', 'Resaltes de la tapa bajo el registro'), ('#90caf9', 'Banda alta del adaptador: el Nano')]
    for n, (color, text) in enumerate(legend):
        lx, ly = 30 + 330 * (n % 3), y + 18 * (n // 3)
        out.append('<rect x="%d" y="%d" width="14" height="10" fill="%s" stroke="#555" stroke-width="0.5"/>' % (lx, ly - 9, color))
        out.append('<text x="%d" y="%d" font-size="11" fill="#111">%s</text>' % (lx + 20, ly, text))
    out.append('</svg>')
    return '\n'.join(out) + '\n'


def execute(args, out, name, env=None):
    result = subprocess.run(args, cwd=ROOT, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (out / (name + '.txt')).write_text(result.stdout)
    if result.returncode:
        raise RuntimeError(name + ' fallido: ' + result.stdout[-4000:])


def protected(c):
    names = {e['ruta'] for e in c['fuentes']}
    names.update(str(p.relative_to(ROOT)) for p in (ROOT / 'outputs').rglob('*')
                 if p.is_file() and 'registro' in p.name.lower() and p.suffix in ('.json', '.csv'))
    return {n: sha(ROOT / n) for n in sorted(names)}


def archive(out):
    if not (out / ZIP).exists():
        return
    with zipfile.ZipFile(out / ZIP) as z:
        if z.testzip():
            raise ValueError('Entrega anterior P11 dañada')
    digest = sha(out / ZIP)
    saved = ROOT / 'outputs/historico' / (out.name + '-' + digest + '.zip')
    saved.parent.mkdir(parents=True, exist_ok=True)
    if not saved.exists():
        shutil.copyfile(out / ZIP, saved)
    dump(saved.with_suffix('.json'), dict(origen=OUTPUT + '/' + ZIP, sha256=digest, fuentes_incluidas=True))


def package(c, out):
    names = set(PROPIAS) | {e['ruta'] for e in c['fuentes']}
    names.update(str(p.relative_to(ROOT)) for p in out.rglob('*') if p.is_file() and p.name not in (ZIP, 'manifest.json'))
    entries = [dict(ruta=n, sha256=sha(ROOT / n)) for n in sorted(names)]
    dump(out / 'manifest.json', dict(revision='C3-P11', archivos=entries, niebla='OFF', fabricacion_liberada=False))
    with zipfile.ZipFile(out / ZIP, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in sorted(names | {OUTPUT + '/manifest.json'}):
            z.write(ROOT / n, n)
    with zipfile.ZipFile(out / ZIP) as z:
        if z.testzip() or any(hashlib.sha256(z.read(e['ruta'])).hexdigest() != e['sha256'] for e in entries):
            raise ValueError('Paquete P11 inconsistente')


def reproduce(out, env):
    with tempfile.TemporaryDirectory(prefix='gtwind-p11-reconstruccion-') as d:
        work = Path(d)
        with zipfile.ZipFile(out / ZIP) as z:
            z.extractall(work)
        shutil.rmtree(work / OUTPUT)
        result = subprocess.run([sys.executable, 'cad/alojamiento_modular_p11.py'], cwd=work, env=env, capture_output=True, text=True)
        (out / 'reconstruccion.txt').write_text(result.stdout + result.stderr)
        if result.returncode:
            raise RuntimeError('Reconstrucción P11 fallida: ' + (result.stdout + result.stderr)[-4000:])
        for n in COMPARADOS:
            if (work / OUTPUT / n).read_bytes() != (out / n).read_bytes():
                raise ValueError('Divergencia P11: ' + n)
        if not all((work / OUTPUT / n).is_file() for n in GEOMETRIA):
            raise ValueError('Reconstrucción P11 sin geometría')
    dump(out / 'verificacion-reproduccion.json', dict(revision='C3-P11', resultado='superado', generados_borrados=True,
                                                      artefactos_comparados=len(COMPARADOS), geometria_regenerada=True))


def run(rebuild=False):
    out = ROOT / OUTPUT
    if out.exists() and any(out.iterdir()) and not (out / 'verificacion-flujo.json').exists():
        raise ValueError('Salida P11 ocupada sin identidad')
    out.mkdir(parents=True, exist_ok=True)
    archive(out)
    for n in APROBACIONES:
        (out / n).unlink(missing_ok=True)
    nested = os.environ.get('GTWIND_P11_ANIDADO') == '1'
    try:
        c = resolve()
        before = protected(c)
        inputs = {n: sha(ROOT / n) for n in PROPIAS}
        print('P11: vaciando la caja de M12, generando las placas y midiendo ocupación y mandos…', flush=True)
        fichas, catalog = read(ROOT / FICHAS), read(ROOT / CATALOGO)
        g = geometry(c, fichas, catalog, out)
        a = analyze(c, read(ROOT / Q8), fichas, catalog, g)
        dump(out / 'analisis-alojamiento.json', a)
        if a['criterios_no_cumplidos']:
            raise ValueError('analisis fallido: ' + ', '.join(a['criterios_no_cumplidos'][:6]))
        (out / 'plano-alojamiento.svg').write_text(drawing(c, a, g))
        (out / 'LEEME.md').write_text((ROOT / GUIA).read_text())
        execute([sys.executable, 'tests/alojamiento_p11_test.py'], out, 'pruebas')
        holes = lambda q: q['taladros_de_rejilla'] + q['taladros_de_columna'] + len(q['taladros_de_modulo'])
        result = dict(revision='C3-P11', resultado='superado',
                      alcance='Caja derivada de la malla M12, dos placas paramétricas, huecos comprobados por ocupación y mandos de panel medidos sobre las mallas; sin piezas reales',
                      huecos=len(a['huecos']), margen_minimo_de_altura_mm=min(h['margen_de_altura_mm'] for h in a['huecos'].values()),
                      placas=2, taladros_por_placa={n: holes(a['placas'][n]) for n in NIVELES},
                      mandos_de_panel=len(a['frente_de_mandos']['mandos']), empalmes_situados=sum(len(z.get('empalmes', [])) for z in a['zonas'].values()),
                      piezas_nuevas=2, piezas_m12_modificadas=1, piezas_m12_que_no_se_montan=2, fuentes_y_registros_preservados=True,
                      sustituye_montaje=False, fabricacion_liberada=False, niebla='OFF', ensayos_fisicos=0,
                      inyeccion_de_fallos=False, reconstruccion_desde_zip=False)

        def unchanged():
            if protected(c) != before or any(sha(ROOT / n) != h for n, h in inputs.items()):
                raise ValueError('Referencias o fuentes P11 alteradas durante el flujo')

        unchanged()
        dump(out / 'verificacion-flujo.json', result)
        package(c, out)
        if not nested:
            env = dict(os.environ, GTWIND_P11_ANIDADO='1')
            execute([sys.executable, 'tests/alojamiento_p11_test.py', '--fallos'], out, 'pruebas-fallos', env)
            result['inyeccion_de_fallos'] = True
            if rebuild:
                reproduce(out, env)
                result['reconstruccion_desde_zip'] = True
            unchanged()
            dump(out / 'verificacion-flujo.json', result)
            package(c, out)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except Exception as error:
        for n in APROBACIONES:
            (out / n).unlink(missing_ok=True)
        dump(out / 'verificacion-flujo.json', dict(revision='C3-P11', resultado='fallido', error=str(error), niebla='OFF', fabricacion_liberada=False))
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Candidato C3-P11 de alojamiento del arnés modular; sin fabricación')
    parser.add_argument('--reproducir', action='store_true')
    args = parser.parse_args()
    try:
        run(args.reproducir)
    except (RuntimeError, ValueError, OSError, AssertionError, KeyError, subprocess.CalledProcessError) as error:
        print('GTWIND P11: ' + str(error)[-3000:], file=sys.stderr)
        sys.exit(1)
