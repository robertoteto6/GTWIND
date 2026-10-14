"""C3-P12: routes and lengths of the solderless Q8 harness in the two-level tray of C3-P11.

Coordinates are those of caja_control_seca.stl, in mm, as in P11. Every dry conductor of Q8 is routed on a
1 mm grid of each level of the tray, around module bodies, panel parts, splice zones and columns, and
changes level where the upper plate leaves room. Loads outside the box add the length of the M12 electric
routes from the wall. The result is the cut length of each AWG22 conductor and the least lead length each
purchased part must bring. Terminal positions are assumed; nothing is measured.
"""
import argparse
import csv
import hashlib
import heapq
import io
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

import numpy as np
import trimesh

from proyecto import ROOT, read, dump, sha, check_sources

CONFIG = 'data/arnes-modular-p12.json'
P11 = 'data/alojamiento-modular-p11.json'
Q8 = 'data/electronica-modular-q8.json'
FICHAS = 'data/fichas-modular-q8.json'
CATALOGO = 'outputs/c3-entrada-boquillas-20261007/catalogo.json'
M12 = 'outputs/c3-entrada-boquillas-20261007/3d/'
DIODO = 'data/fuentes/c3-q8/1n5819.pdf'
OUTPUT = 'outputs/arnes-modular-p12-20261014'
ZIP = 'arnes-modular-c3-p12.zip'
GUIA = 'docs/57-arnes-modular-c3-p12.md'
PIEZAS = ('caja_control_seca', 'tapa_control')
FUENTES = (P11, Q8, FICHAS, CATALOGO, DIODO) + tuple(M12 + n + '.stl' for n in PIEZAS)
PROPIAS = (CONFIG, GUIA, 'cad/arnes_modular_p12.py', 'cad/proyecto.py', 'tests/arnes_p12_test.py')
NIVELES = ('inferior', 'superior')
APROBACIONES = (ZIP, 'manifest.json', 'verificacion-flujo.json', 'verificacion-p12.json', 'verificacion-fallos.json',
                'verificacion-reproduccion.json', 'plano-recorridos.svg', 'lista-cortes.md', 'lista-cortes.csv')
COMPARADOS = ('analisis-arnes.json', 'lista-cortes.md', 'lista-cortes.csv', 'plano-recorridos.svg', 'verificacion-p12.json')
# Parts whose wires come with them: their least lead length goes to the Q8 shopping list.
LATIGUILLOS = ('JDC', 'F12', 'U5', 'POT', 'BUTTON', 'FAN', 'LED')
MODELOS = {'221-412': 2, '221-413': 3, '221-415': 5}


def resolve(path=None):
    c = read(path or ROOT / CONFIG)
    for key, value in dict(revision='C3-P12', referencia='C3-M12', electronica='C3-E1', electronica_candidata='C3-Q8',
                           alojamiento='C3-P11', unidades='mm', salida=OUTPUT, sustituye_montaje=False,
                           fabricacion_liberada=False, niebla_habilitada=False, piezas_impresas=0).items():
        if c.get(key) != value or type(c.get(key)) is not type(value):
            raise ValueError('P12 referencias o permisos incompatibles: ' + key)
    if {e['ruta'] for e in c['fuentes']} != set(FUENTES):
        raise ValueError('Cierre de fuentes P12 incompleto')
    check_sources(c['fuentes'])
    catalog = read(ROOT / CATALOGO)
    pinned = {p['archivo']: p['sha256'] for p in catalog['piezas']}
    for name in PIEZAS:
        if sha(ROOT / M12 / (name + '.stl')) != pinned[name + '.stl']:
            raise ValueError('Malla M12 distinta de su catálogo: ' + name)
    p11, q8 = read(ROOT / P11), read(ROOT / Q8)
    if catalog['revision'] != c['referencia'] or q8['revision'] != c['electronica_candidata'] or p11['revision'] != c['alojamiento']:
        raise ValueError('P12: revisiones de referencia incompatibles')
    if p11['electronica_candidata'] != c['electronica_candidata']:
        raise ValueError('P12: P11 aloja otra electrónica')
    if any(v is not None for v in c['medidas'].values()):
        raise ValueError('P12: lecturas en la configuración sin registro de ensayo')
    return c


def crossings(mesh, points, axis):
    """Sorted coordinates where the line through each point, parallel to an axis, crosses a closed mesh."""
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


def polyline(points):
    return float(sum(np.linalg.norm(np.subtract(points[k + 1], points[k])) for k in range(len(points) - 1)))


def p11_level(p11, zone):
    return next(z['nivel'] for z in p11['zonas_de_empalmes'] if z['id'] == zone)


def tray(p11, q8):
    """Heights of both levels of the P11 tray, the room wires have on each, and the slot of every module."""
    p, n = p11['placas'], p11['niveles']
    t = p['espesor_mm']
    lower = p['inferior_z_mm']
    upper = lower + t + p['columnas']['longitud_mm']
    lid = p11['caja']['cavidad_mm']['z'][1]
    plates = dict(inferior=(lower, lower + t), superior=(upper, upper + t))
    # Wires may use the full height between a plate and the next plate or the lid clearance.
    room = dict(inferior=(lower + t, upper), superior=(upper + t, lid - n['superior']['holgura_superior_mm']))
    limits = {m['id']: m['medidas_maximas_mm'] for m in q8['modulos'] if m.get('medidas_maximas_mm')}
    slots = {}
    for h in p11['huecos']:
        level = h['nivel']
        base = plates[level][1] + (n[level]['separador_mm'] if h['sobre_separadores'] else 0)
        slots[h['id']] = dict(nivel=level, cuerpo_mm=h['cuerpo_mm'], cables_mm=h['cables_mm'], base_z_mm=base, techo_z_mm=base + limits[h['id']][2])
    return plates, room, slots


def panel_exits(p11):
    """Where the wires of each panel part leave its body: on its axis, at the back of the room P11 reserves."""
    f = p11['frente_de_mandos']
    out = {}
    for m in f['mandos']:
        end = m['fondo_max_mm'] - f['espesor_pared_base_mm'] - f['juego_entre_paredes_mm']
        r = m['cuerpo_diametro_max_mm'] / 2
        out[m['id']] = dict(salida_mm=[m['eje_mm'][0], round(end, 3), m['eje_mm'][1]],
                            cuerpo_mm=[m['eje_mm'][0] - r - m['holgura_mm'], f['cara_interior_y_mm'], m['eje_mm'][0] + r + m['holgura_mm'], end],
                            z_mm=[m['eje_mm'][1] - r, m['eje_mm'][1] + r])
    return out


def splice_box(c, q8, name):
    """Box a splice takes from its entry face, its direction and its layer, with the Q8 envelope of its model."""
    s = c['empalmes'][name]
    model = next(e['modelo'] for e in q8['empalmes'] if e['id'] == name)
    width, depth, height = q8['alojamiento']['envolvente_empalmes_mm'][model]
    x, y, z = s['entrada_mm']
    axis, sign = {'+x': (0, 1), '-x': (0, -1), '+y': (1, 1), '-y': (1, -1)}[s['hacia']]
    lo, hi = [x, y], [x, y]
    lo[axis], hi[axis] = (x - depth, x) if axis == 0 and sign > 0 else (x, x + depth) if axis == 0 else (y - depth, y) if sign > 0 else (y, y + depth)
    lo[1 - axis], hi[1 - axis] = (y - width / 2, y + width / 2) if axis == 0 else (x - width / 2, x + width / 2)
    return [lo[0], lo[1], hi[0], hi[1], z - height / 2, z + height / 2], model


class Grid:
    """Plan of each level in cells of one millimetre over the cavity of the box: what blocks a wire, how high it
    has to run over the low modules it may cross, and where it can change level."""

    def __init__(self, c, p11, q8, plates, room, slots, exits):
        cav = p11['caja']['cavidad_mm']
        t = c['trazado']
        self.x0, self.y0 = cav['x'][0], cav['y'][0]
        self.nx, self.ny = cav['x'][1] - cav['x'][0], cav['y'][1] - cav['y'][0]
        self.cell = t['celda_mm']
        grow, over = t['holgura_a_obstaculos_mm'], set(t['por_encima_de'])
        self.room, self.height = room, t['altura_de_recorrido_mm']
        # (name, x0, y0, x1, y1, top or None): None blocks the whole height of the level.
        self.rects = {level: [] for level in NIVELES}
        for name, s in slots.items():
            self.rects[s['nivel']].append(('hueco ' + name, *s['cuerpo_mm'], s['techo_z_mm'] if name in over else None))
        for zone in p11['zonas_de_empalmes'] + p11['zonas_libres']:
            self.rects[zone['nivel']].append(('zona ' + zone['id'], *zone['zona_mm'], None))
        for name, m in exits.items():
            for level in NIVELES:
                if m['z_mm'][0] < room[level][1] and m['z_mm'][1] > room[level][0]:
                    self.rects[level].append(('mando ' + name, *m['cuerpo_mm'], None))
        half = p11['placas']['columnas']['exterior_mm'] / 2
        for x, y in p11['placas']['columnas']['posiciones_mm']:
            self.rects['inferior'].append(('columna', x - half, y - half, x + half, y + half, None))
        cx = self.x0 + (np.arange(self.nx) + .5) * self.cell
        cy = self.y0 + (np.arange(self.ny) + .5) * self.cell
        self.cx, self.cy = cx, cy
        inside = lambda a, b, d, e, g=0: (cx[None, :] > a - g) & (cx[None, :] < d + g) & (cy[:, None] > b - g) & (cy[:, None] < e + g)
        walls = ~inside(cav['x'][0] + grow, cav['y'][0] + grow, cav['x'][1] - grow, cav['y'][1] - grow)
        self.blocked, self.solid, self.floor, self.profile = {}, {}, {}, {}
        for level in NIVELES:
            lo, hi = room[level]
            solid_ = np.zeros((self.ny, self.nx), bool)
            near = walls.copy()
            floor = np.full((self.ny, self.nx), float(lo))
            for _, a, b, d, e, top in self.rects[level]:
                if top is None or hi - top < t['alto_libre_min_mm']:
                    solid_ |= inside(a, b, d, e)
                    near |= inside(a, b, d, e, grow)
                else:
                    floor = np.where(inside(a, b, d, e), np.maximum(floor, top), floor)
            self.solid[level], self.blocked[level], self.floor[level] = solid_, near, floor
            # Wires run at the declared height, or just over a low module they cross.
            self.profile[level] = np.maximum(self.height[level], floor + t['holgura_sobre_cuerpos_mm'])
        # Level changes: wherever the upper plate leaves an opening at least as wide as declared.
        p = p11['placas']
        (px0, px1), (py0, py1) = p['contorno_mm']['x'], p['contorno_mm']['y']
        plate = inside(px0, py0, px1, py1)
        for a, b, d, e in p['muescas_mm'] + p['superior']['muescas_mm']:
            plate &= ~inside(a, b, d, e)
        open_ = ~plate
        k = int(round((t['paso_entre_niveles_min_mm'] / self.cell - 1) / 2))
        eroded = open_.copy()
        for sy in range(-k, k + 1):
            for sx in range(-k, k + 1):
                eroded &= np.roll(np.roll(open_, sy, 0), sx, 1)
        self.plate = plate
        self.riser = eroded & ~walls & ~self.blocked['inferior'] & ~self.blocked['superior']

    def level_of(self, z):
        return 'inferior' if z < self.room['inferior'][1] else 'superior'

    def starts(self, level, point, reach):
        """Free cells of a level within an axial distance of a point, with that distance and the climb to the
        height wires run at there: a route may leave a terminal by whichever side is open."""
        d = np.abs(self.cx[None, :] - point[0]) + np.abs(self.cy[:, None] - point[1])
        d = np.where(self.blocked[level], np.inf, d)
        near = d <= max(reach, float(d.min()))
        n = NIVELES.index(level)
        return {(n, int(j), int(i)): float(d[j, i]) + abs(point[2] - self.profile[level][j, i]) for j, i in zip(*np.nonzero(near))}

    def route(self, a, b, reach=15.0):
        """Shortest orthogonal route between two points through the free cells of both levels, counting the climbs."""
        la, lb = self.level_of(a[2]), self.level_of(b[2])
        sources, targets = self.starts(la, a, reach), self.starts(lb, b, reach)
        prof = [self.profile[level] for level in NIVELES]
        cost, back = dict(sources), {}
        heap = [(g, node) for node, g in sources.items()]
        heapq.heapify(heap)
        best, end = np.inf, None
        while heap:
            g, node = heapq.heappop(heap)
            if g >= best:
                break
            if g > cost.get(node, np.inf):
                continue
            if node in targets and g + targets[node] < best:
                best, end = g + targets[node], node
            n, j, i = node
            moves = [(n, j + dj, i + di) for dj, di in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            if self.riser[j, i]:
                moves.append((1 - n, j, i))
            for m, jj, ii in moves:
                if not (0 <= jj < self.ny and 0 <= ii < self.nx) or self.blocked[NIVELES[m]][jj, ii]:
                    continue
                ng = g + (self.cell if m == n else 0) + abs(prof[m][jj, ii] - prof[n][j, i])
                if ng < cost.get((m, jj, ii), np.inf) - 1e-9:
                    cost[(m, jj, ii)] = ng
                    back[(m, jj, ii)] = node
                    heapq.heappush(heap, (ng, (m, jj, ii)))
        if end is None:
            return None
        path = [end]
        while path[-1] in back:
            path.append(back[path[-1]])
        path.reverse()
        switches = sum(p[0] != q[0] for p, q in zip(path, path[1:]))
        return dict(longitud_mm=float(best), celdas=path, cambios_de_nivel=switches, niveles=[la, lb])

    def points(self, a, b, path):
        """Polyline of a route in box coordinates: end, the cells where it turns or changes level, end."""
        first, last = path[0], path[-1]
        # The short way out of each end is drawn square too: along x first, then along y.
        out = [[a[0], a[1], first[0]], [float(self.cx[first[2]]), a[1], first[0]]]
        for n, j, i in path:
            out.append([float(self.cx[i]), float(self.cy[j]), n])
        out += [[float(self.cx[last[2]]), b[1], last[0]], [b[0], b[1], last[0]]]
        keep = [out[0]]
        for k in range(1, len(out) - 1):
            p, q, r = keep[-1], out[k], out[k + 1]
            straight = (p[2] == q[2] == r[2]) and ((p[0] == q[0] == r[0]) or (p[1] == q[1] == r[1]))
            if not straight and q[:2] != p[:2] or q[2] != p[2]:
                keep.append(q)
        keep.append(out[-1])
        return [[round(x, 2), round(y, 2), int(n)] for x, y, n in keep]


def ends(c, q8, exits, external):
    """Point and terminal type of every conductor end the harness has inside the box or at its wall."""
    terms = {}
    for m in q8['modulos']:
        for t, (kind, _) in m['terminales'].items():
            terms[m['id'] + ':' + t] = kind
    points = {}
    for module, table in c['bornas'].items():
        if module == 'clasificacion':
            continue
        for t, q in table.items():
            points[module + ':' + t] = q
    for name, e in exits.items():
        for t in next(m for m in q8['modulos'] if m['id'] == name)['terminales']:
            points[name + ':' + t] = e['salida_mm']
    for key, e in external.items():
        for t in terms:
            if t.split(':')[0] == key.split(':')[0] and (':' not in key or t.split(':')[1].startswith(key.split(':')[1])):
                points.setdefault(t, e['pared_mm'])
    for name, s in c['empalmes'].items():
        if isinstance(s, dict):
            points['@' + name] = s['entrada_mm']
            terms['@' + name] = 'palanca'
    return points, terms


def exterior(c, catalog):
    """Length of the M12 electric routes from the inner face of the box wall to each load outside it."""
    routes = {r['id']: r for r in catalog['rutas_electricas']}
    origin = np.array(c['origen_mundo_mm'])
    hole = c['salidas']['taladro_ventilador']
    out = {}
    for key, e in c['exteriores'].items():
        if key == 'clasificacion':
            continue
        r = routes[e['ruta_m12']]
        if 'tramo' in e:
            pts = [list(map(float, q)) for q in r['tramos'][e['tramo']]['puntos_mm']]
        else:
            pts = [list(map(float, q)) for q in r['puntos_mm'][e['desde_punto']:]]
        local = np.subtract(pts[0], origin)
        if e['salida'] == 'taladro_ventilador':
            wall = list(hole['eje_mm'])
        else:
            wall = [c['salidas']['ventana']['cara_interior_x_mm'], float(local[1]), float(local[2])]
        start = list(np.add(wall, origin))
        out[key] = dict(ruta_m12=e['ruta_m12'], salida=e['salida'], extremo=e['extremo'], pared_mm=[round(v, 3) for v in wall],
                        primer_punto_m12_local_mm=[round(float(v), 3) for v in local], puntos_mundo_mm=[start] + pts,
                        longitud_mm=polyline([start] + pts), diametro_ruta_m12_mm=r['diametro_mm'])
    return out


def bend_room(c, q8, fichas, slots, grid, level, name, point, direction):
    """Straight room in front of a terminal or a splice entry, from the face of the part, before the wire meets
    another body, a column or the wall: it is where the wire leaves the part and bends."""
    axis, sign = {'+x': (0, 1), '-x': (0, -1), '+y': (1, 1), '-y': (1, -1)}[direction]
    module = name.split(':')[0]
    spare = 0.0
    if module in slots:
        a, b, d, e = slots[module]['cuerpo_mm']
        size = fichas['adaptador']['contorno_mm'] if module == 'ADP' else next(m for m in q8['modulos'] if m['id'] == module)['envolvente_mm']
        long_, short = sorted(size[:2], reverse=True)
        along = [d - a, e - b]
        body = [long_, short] if along[0] >= along[1] else [short, long_]
        spare = (along[axis] - body[axis]) / 2
    own = 'hueco ' + module if module in slots else 'zona ' + name
    cav = (grid.x0, grid.y0, grid.x0 + grid.nx * grid.cell, grid.y0 + grid.ny * grid.cell)
    free = (cav[2 + axis] - point[axis]) if sign > 0 else (point[axis] - cav[axis])
    for rect in grid.rects[level]:
        label, q = rect[0], rect[1:5]
        if label == own or (label.startswith('zona') and name.startswith('@') and q[0] - 1e-6 <= point[0] <= q[2] + 1e-6 and q[1] - 1e-6 <= point[1] <= q[3] + 1e-6):
            continue
        other = 1 - axis
        if not (q[other] < point[other] < q[2 + other]):
            continue
        gap = (q[axis] - point[axis]) if sign > 0 else (point[axis] - q[2 + axis])
        if gap >= -1e-6:
            free = min(free, gap)
    return free + spare


def analyze(c, p11, q8, fichas, catalog, meshes):
    fails = []

    def need(ok, key):
        if not ok and key not in fails:
            fails.append(key)

    def r(x, n=1):
        return round(float(x), n)

    rules, wire = c['reglas'], c['diametro_hilo_mm']
    plates, room, slots = tray(p11, q8)
    exits = panel_exits(p11)
    external = exterior(c, catalog)
    grid = Grid(c, p11, q8, plates, room, slots, exits)
    points, terms = ends(c, q8, exits, external)
    origin = np.array(c['origen_mundo_mm'])
    need(grid.cell == 1.0 and c['trazado']['holgura_a_obstaculos_mm'] >= 1.0, 'trazado.declarado')

    # Box walls of M12: the service window and the hole for the fan cable are open where the routes leave.
    box, lid = meshes['caja_control_seca'], meshes['tapa_control']
    window = p11['salida_de_cables']['ventana_mm']
    face = c['salidas']['ventana']['cara_interior_x_mm']
    need(face == p11['caja']['cavidad_mm']['x'][1] == p11['salida_de_cables']['pasillo_mm']['x'][1], 'salida.ventana_en_la_pared_de_p11')
    probe = [(y, z) for y in np.linspace(window['y'][0] + 1, window['y'][1] - 1, 9) for z in np.linspace(window['z'][0] + 1, window['z'][1] - 1, 5)]
    need(not any(solid(s, face, face + 3) for s in crossings(box, probe, 0)), 'salida.ventana_abierta_en_m12')
    hole = c['salidas']['taladro_ventilador']
    hy, hz, hd = hole['eje_mm'][1], hole['eje_mm'][2], hole['diametro_mm']
    ring = lambda rr: [(hy + rr * np.cos(v), hz + rr * np.sin(v)) for v in np.linspace(0, 2 * np.pi, 16, endpoint=False)]
    inside_hole = [solid(s, face, face + hole['espesor_pared_mm']) for s in crossings(box, [(hy, hz)] + ring(hd / 2 - .3), 0)]
    around_hole = [solid(s, face, face + hole['espesor_pared_mm']) for s in crossings(box, ring(hd / 2 + .6), 0)]
    need(not any(inside_hole) and all(around_hole), 'salida.taladro_del_ventilador_en_m12')
    need(hole['eje_mm'][0] == face, 'salida.taladro_en_la_cara_interior')

    # Outside the box: the M12 routes start where the harness leaves it.
    for key, e in external.items():
        first = e['primer_punto_m12_local_mm']
        if e['salida'] == 'ventana':
            need(window['y'][0] < first[1] < window['y'][1] and window['z'][0] < first[2] < window['z'][1] and first[0] > face, 'exterior.%s.sale_por_la_ventana' % key)
        else:
            need(abs(first[1] - hy) < 1e-6 and abs(first[2] - hz) < 1e-6 and first[0] > face, 'exterior.%s.sale_por_el_taladro' % key)
            need(e['diametro_ruta_m12_mm'] <= hd - 1.0, 'exterior.%s.cable_cabe_en_el_taladro' % key)
        need(e['longitud_mm'] > 0, 'exterior.%s.longitud' % key)
    fan = external.get('FAN')
    need(bool(fan) and np.allclose(fan['puntos_mundo_mm'][-1], next(r_ for r_ in catalog['rutas_electricas'] if r_['id'] == 'FAN')['puntos_mm'][-1]), 'exterior.FAN.llega_a_la_reserva_del_conector')
    need(c['cable_del_ventilador_mm'] == fichas['ventilador']['cable_mm'], 'exterior.FAN.cable_de_ficha')

    # Terminals: each assumed point lies on the edge of its P11 slot, within the height the slot gives the module.
    for module, table in c['bornas'].items():
        if module == 'clasificacion':
            continue
        need(module in slots and module in c['orientacion_de_los_modulos'], 'bornas.%s.con_hueco_y_orientacion' % module)
        if module not in slots:
            continue
        s = slots[module]
        a, b, d, e = s['cuerpo_mm']
        declared = next(m for m in q8['modulos'] if m['id'] == module)['terminales']
        for t, (x, y, z) in table.items():
            name = module + ':' + t
            edge = min(abs(x - a), abs(x - d), abs(y - b), abs(y - e))
            vertical = c['conexion_vertical'].get(name)
            top = s['techo_z_mm'] + (vertical['altura_sobre_el_modulo_mm'] if vertical else 0)
            need(t in declared, 'borna.%s.declarada_en_q8' % name)
            need(a - .01 <= x <= d + .01 and b - .01 <= y <= e + .01 and edge <= .01, 'borna.%s.en_el_borde_de_su_hueco' % name)
            need(s['base_z_mm'] < z <= top + 1e-9, 'borna.%s.dentro_de_la_altura_del_hueco' % name)
    # The adapter terminals follow the order of its data sheet, read from the USB end: J17 1–15 on the analogue
    # side and 30 down to 16 on the digital one.
    order = c['adaptador']['orden_desde_el_usb']
    adp = slots['ADP']['cuerpo_mm']
    label = lambda k: fichas['adaptador']['j17'][str(k)].split('/')[0].lstrip('+')
    need(order['analogica'] == [label(k) for k in range(1, 16)] and order['digital'] == [label(k) for k in range(30, 15, -1)], 'adaptador.orden_de_la_ficha')
    rows = {'digital': ('fila digital', adp[0]), 'analogica': ('fila analógica', adp[2])}
    for side, (text, x) in rows.items():
        for k, name in enumerate(order[side]):
            for t, q in c['bornas']['ADP'].items():
                if t == name or (name == 'GND' and c['adaptador']['masas'].get(t, '').endswith(text)):
                    need(abs(q[0] - x) < 1e-9 and abs(q[1] - (c['adaptador']['primera_borna_y_mm'] + k * c['adaptador']['paso_mm'])) < 1e-6, 'borna.ADP:%s.orden_de_la_ficha' % t)
    need(len(order['digital']) + len(order['analogica']) == fichas['adaptador']['bornas_de_pines'], 'adaptador.treinta_bornas_de_pines')
    need(sum(t.startswith('GND') for t in c['bornas']['ADP']) == 2 + fichas['adaptador']['bornas_de_masa_adicionales'], 'adaptador.cuatro_masas')

    # Splices: each dry one of Q8 placed in its P11 zone, on a layer, apart from the others.
    dry = {e['id'] for e in q8['empalmes'] if e.get('fase', 'seca') == 'seca'}
    placed = {k for k, v in c['empalmes'].items() if isinstance(v, dict)}
    need(placed == dry, 'empalmes.todos_los_secos_situados')
    zones = {z['id']: z for z in p11['zonas_de_empalmes']}
    boxes = {}
    for name in sorted(placed & dry):
        s = c['empalmes'][name]
        zone = zones.get(s['zona'])
        need(bool(zone) and name in zone['empalmes'], 'empalme.%s.en_su_zona_de_p11' % name)
        if not zone:
            continue
        q, model = splice_box(c, q8, name)
        boxes[name] = q
        za, zb, zc, zd = zone['zona_mm']
        level = zone['nivel']
        need(za - 1e-6 <= q[0] and q[2] <= zc + 1e-6 and zb - 1e-6 <= q[1] and q[3] <= zd + 1e-6, 'empalme.%s.dentro_de_la_zona' % name)
        floor = plates[level][1]
        need(abs(s['entrada_mm'][2] - (floor + (s['capa'] - .5) * c['empalmes']['capa_mm'])) < 1e-6, 'empalme.%s.en_su_capa' % name)
        need(q[5] <= room[level][1] + 1e-6 and q[4] >= floor - 1e-6, 'empalme.%s.dentro_de_la_altura' % name)
        need(c['empalmes']['capa_mm'] >= q8['alojamiento']['envolvente_empalmes_mm'][model][2], 'empalme.%s.capa_suficiente' % name)
        # The face the wires enter by looks out of the zone.
        x, y, _ = s['entrada_mm']
        need((s['hacia'] == '+x' and abs(x - zc) < 1e-6) or (s['hacia'] == '-x' and abs(x - za) < 1e-6)
             or (s['hacia'] == '+y' and abs(y - zd) < 1e-6) or (s['hacia'] == '-y' and abs(y - zb) < 1e-6), 'empalme.%s.entrada_en_el_borde_de_la_zona' % name)
    for a_ in boxes:
        for b_ in boxes:
            if a_ < b_:
                p, q = boxes[a_], boxes[b_]
                need(not (p[0] < q[2] - 1e-6 and q[0] < p[2] - 1e-6 and p[1] < q[3] - 1e-6 and q[1] < p[3] - 1e-6 and p[4] < q[5] - 1e-6 and q[4] < p[5] - 1e-6),
                     'empalme.%s.separado_de.%s' % (a_, b_))

    # The diode joins two splices with its own legs: they must reach with the stripped length in both.
    diode = c['diodo']
    pa, pb = (c['empalmes'][k]['entrada_mm'] for k in diode['entre'])
    span = sum(abs(u - v) for u, v in zip(pa, pb))
    reach = 2 * diode['patilla_min_mm']
    needed = span + 2 * rules['pelado_mm']['palanca'] + 2 * diode['doblado_por_extremo_mm']
    need(needed <= reach, 'diodo.alcanza_entre_sus_empalmes')
    diode_wires = {w['id'] for w in q8['conductores'] if diode['id'] + ':' in w['de'] + w['a']}
    need({w['de'].split(':')[0] for w in q8['conductores'] if w['id'] in diode_wires} | {w['a'] for w in q8['conductores'] if w['id'] in diode_wires}
         >= {diode['id'], '@' + diode['entre'][0], '@' + diode['entre'][1]}, 'diodo.entre_los_empalmes_de_q8')

    # Vertical plug on the divider: under the lid, and not where the bosses of the hatch hang.
    for name, v in c['conexion_vertical'].items():
        module = name.split(':')[0]
        s = slots[module]
        top = s['techo_z_mm'] + v['altura_sobre_el_modulo_mm'] + v['radio_de_curva_mm']
        need(top <= room[s['nivel']][1] + 1e-9, 'conexion_vertical.%s.bajo_la_tapa' % name)
        a, b, d, e = s['cuerpo_mm']
        lines = crossings(lid, [(x, y) for x in np.linspace(a + .5, d - .5, 6) for y in np.linspace(b + .5, e - .5, 10)], 2)
        need(not any(solid(line, 0, top) for line in lines), 'conexion_vertical.%s.libre_de_la_tapa' % name)

    # Every dry conductor: routed through the tray, plus its outside length; the diode legs apart.
    hard = {level: grid.solid[level] for level in NIVELES}
    wires, use = {}, {level: {} for level in NIVELES}
    risers_used, window_wires = {}, []
    dry_wires = [w for w in q8['conductores'] if w.get('fase', 'seca') == 'seca']
    awg20 = set(wire['piezas_AWG20'])
    for w in dry_wires:
        if w['id'] in diode_wires:
            continue
        a, b = w['de'], w['a']
        need(a in points and b in points, 'conductor.%s.extremos_situados' % w['id'])
        if a not in points or b not in points:
            continue
        outside = [k for k in external if any(t.startswith(k.split(':')[0] + ':' + (k.split(':')[1] if ':' in k else '')) for t in (a, b))]
        res = grid.route(points[a], points[b], c['trazado']['alcance_de_salida_mm'])
        need(res is not None, 'conductor.%s.tiene_recorrido' % w['id'])
        if res is None:
            continue
        out_len = external[outside[0]]['longitud_mm'] if outside else 0.0
        extra = sum(c['recorrido_sobre_modulo_mm'].get(t, 0) for t in (a, b))
        length = res['longitud_mm'] + out_len + extra
        strip = rules['pelado_mm'][terms[a]] + rules['pelado_mm'][terms[b]]
        required = length * (1 + rules['holgura_de_recorrido']) + 2 * rules['incertidumbre_por_extremo_mm'] + rules['reserva_para_conectar_mm'] + strip
        part = next((t.split(':')[0] for t in (a, b) if t.split(':')[0] in LATIGUILLOS), None) if w['tipo'] == 'propio' else None
        diameter = wire['propio_AWG20'] if part in awg20 else wire[w['tipo']]
        wires[w['id']] = dict(red=w['red'], tipo=w['tipo'], color=w.get('color'), de=a, a=b, pieza=part, niveles=res['niveles'],
                              dentro_mm=r(res['longitud_mm'] + extra), fuera_mm=r(out_len), recorrido_mm=r(length),
                              pelado_mm=strip, necesario_mm=r(required), cambios_de_nivel=res['cambios_de_nivel'],
                              exterior=outside[0] if outside else None, diametro_supuesto_mm=diameter,
                              puntos=grid.points(points[a], points[b], res['celdas']))
        if w['tipo'] == 'AWG22':
            wires[w['id']]['corte_mm'] = int(math.ceil(required / rules['redondeo_de_corte_mm']) * rules['redondeo_de_corte_mm'])
        if w['tipo'] == 'dupont':
            need(required - strip <= q8['cables']['dupont']['longitud_mm'], 'conductor.%s.puente_alcanza' % w['id'])
        area = math.pi / 4 * diameter ** 2
        cells = res['celdas']
        for k, (n, j, i) in enumerate(cells):
            nxt = cells[k + 1] if k + 1 < len(cells) else None
            prv = cells[k - 1] if k else None
            axes = {('x' if q[2] != i else 'y') for q in (prv, nxt) if q is not None and q[0] == n and (q[1], q[2]) != (j, i)}
            for ax in axes or {'x'}:
                use[NIVELES[n]].setdefault((j, i, ax), {})[w['id']] = area
            if nxt is not None and nxt[0] != n:
                risers_used.setdefault((j, i), {})[w['id']] = area
        if outside and external[outside[0]]['salida'] == 'ventana':
            window_wires.append(w['id'])
    need(set(wires) | diode_wires == {w['id'] for w in dry_wires}, 'conductores.todos_trazados')

    # Room to bend: every wire leaves a terminal or enters a splice straight, and needs space before it turns.
    rooms = {}
    for k, v in wires.items():
        for t in (v['de'], v['a']):
            module = t.split(':')[0]
            if t in c['conexion_vertical'] or (module not in slots and not t.startswith('@')):
                continue
            if t.startswith('@'):
                s_ = c['empalmes'][t[1:]]
                direction, level, q = s_['hacia'], p11_level(p11, s_['zona']), s_['entrada_mm']
            else:
                q = points[t]
                a_, b_, d_, e_ = slots[module]['cuerpo_mm']
                direction = '-x' if abs(q[0] - a_) < 1e-6 else '+x' if abs(q[0] - d_) < 1e-6 else '-y' if abs(q[1] - b_) < 1e-6 else '+y'
                level = slots[module]['nivel']
            room_ = bend_room(c, q8, fichas, slots, grid, level, t, q, direction)
            needed_ = (c['reglas']['radio_de_curva_en_diametros'] + 1) * v['diametro_supuesto_mm']
            if t not in rooms or needed_ > rooms[t]['necesario_mm']:
                rooms[t] = dict(hacia=direction, libre_mm=r(room_), necesario_mm=r(needed_))
            need(room_ + 1e-6 >= needed_, 'salida.%s.sitio_para_doblar' % t)

    # Fill: across every cell a route uses, the wires that cross the free section of the passage there:
    # its free width times the height left above the plate or the low module under it.
    worst = {}
    for level in NIVELES:
        h, free = hard[level], (room[level][1] - grid.floor[level]) * grid.cell
        best = (0, None)
        for (j, i, ax), mine in use[level].items():
            line = ~h[:, i] if ax == 'x' else ~h[j, :]
            k, size = (j, grid.ny) if ax == 'x' else (i, grid.nx)
            lo = hi = k
            while lo > 0 and line[lo - 1]:
                lo -= 1
            while hi < size - 1 and line[hi + 1]:
                hi += 1
            crossing, area = {}, 0.0
            for kk in range(lo, hi + 1):
                cell = (kk, i, 'x') if ax == 'x' else (j, kk, 'y')
                crossing.update(use[level].get(cell, {}))
                area += free[cell[0], cell[1]]
            ratio = sum(crossing.values()) / area
            if ratio > best[0]:
                best = (ratio, dict(celda_mm=[r(grid.cx[i]), r(grid.cy[j])], sentido=ax, ancho_libre_mm=r((hi - lo + 1) * grid.cell),
                                    seccion_libre_mm2=r(area), hilos=len(crossing), conductores=sorted(crossing)))
        worst[level] = dict(ocupacion=round(best[0], 3), **(best[1] or {}))
        need(best[0] <= rules['ocupacion_maxima'], 'ocupacion.%s.pasos_de_la_bandeja' % level)
    # Level changes, grouped by opening of the upper plate.
    labels = np.zeros(grid.riser.shape, int)
    count = 0
    for (j, i) in zip(*np.nonzero(grid.riser)):
        if labels[j, i]:
            continue
        count += 1
        stack = [(j, i)]
        labels[j, i] = count
        while stack:
            u, v = stack.pop()
            for du, dv in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                uu, vv = u + du, v + dv
                if 0 <= uu < grid.ny and 0 <= vv < grid.nx and grid.riser[uu, vv] and not labels[uu, vv]:
                    labels[uu, vv] = count
                    stack.append((uu, vv))
    openings = {}
    for (j, i), mine in risers_used.items():
        k = int(labels[j, i])
        o = openings.setdefault(k, dict(area_mm2=float((labels == k).sum() * grid.cell ** 2), conductores={}))
        o['conductores'].update(mine)
    passages = []
    for k, o in sorted(openings.items()):
        js, is_ = np.nonzero(labels == k)
        ratio = sum(o['conductores'].values()) / o['area_mm2']
        passages.append(dict(planta_mm=[r(grid.cx[is_.min()] - .5), r(grid.cy[js.min()] - .5), r(grid.cx[is_.max()] + .5), r(grid.cy[js.max()] + .5)],
                             area_libre_mm2=r(o['area_mm2']), hilos=len(o['conductores']), conductores=sorted(o['conductores']), ocupacion=round(ratio, 3)))
        need(ratio <= rules['ocupacion_maxima'], 'ocupacion.paso_entre_niveles.%d' % k)
    win_area = (window['y'][1] - window['y'][0]) * (window['z'][1] - window['z'][0])
    win_ratio = sum(math.pi / 4 * wires[k]['diametro_supuesto_mm'] ** 2 for k in window_wires) / win_area
    need(win_ratio <= rules['ocupacion_maxima'], 'ocupacion.ventana')

    # What each purchased part must bring: its longest wire, rounded up to what is sold.
    leads = {}
    modules = {m['id']: m for m in q8['modulos']}
    for part in LATIGUILLOS:
        mine = [k for k, v in wires.items() if v['pieza'] == part]
        need(bool(mine), 'latiguillo.%s.con_conductores' % part)
        if not mine:
            continue
        longest = max(mine, key=lambda k: wires[k]['necesario_mm'])
        value = wires[longest]['necesario_mm']
        buy = int(math.ceil(value / rules['redondeo_de_compra_mm']) * rules['redondeo_de_compra_mm'])
        declared = modules[part].get('longitud_cables_min_mm')
        leads[part] = dict(conductores=sorted(mine), mas_largo=longest, recorrido_mm=wires[longest]['recorrido_mm'],
                           fuera_de_la_caja_mm=wires[longest]['fuera_mm'], necesario_mm=value, pedir_min_mm=buy,
                           q8_mm=declared, requisito_anterior_mm=c['requisitos_previos_q8'].get(part))
        need(declared == buy, 'latiguillo.%s.igual_a_la_lista_de_compra' % part)
        previous = c['requisitos_previos_q8'].get(part)
        leads[part]['requisito_anterior_suficiente'] = None if previous is None else previous >= value
    # Wires outside must fit the diameter M12 drew for its routes.
    for key, e in external.items():
        part = key.split(':')[0]
        need(modules[part].get('paso_de_cable_max_mm') == e['diametro_ruta_m12_mm'], 'exterior.%s.diametro_en_la_lista_de_compra' % key)

    # Cable to buy, by colour, with the declared spare.
    colours = {}
    for k, v in wires.items():
        if v['tipo'] != 'AWG22':
            continue
        q = colours.setdefault(v['color'], dict(conductores=[], total_mm=0))
        q['conductores'].append(k)
        q['total_mm'] += v['corte_mm']
    for q in colours.values():
        q['comprar_m'] = math.ceil(q['total_mm'] * (1 + rules['repuesto_de_cable']) / 1000 * 2) / 2

    return dict(
        revision='C3-P12', resultado='superado' if not fails else 'fallido', criterios_no_cumplidos=fails,
        alcance='Recorridos ortogonales en celdas de 1 mm sobre la bandeja de C3-P11, con bornas supuestas, y rutas exteriores de M12; longitudes estimadas, no medidas',
        niveles=dict(placas_z_mm={k: [r(v[0]), r(v[1])] for k, v in plates.items()}, alto_para_cables_mm={k: [r(v[0]), r(v[1])] for k, v in room.items()},
                     altura_de_recorrido_mm=c['trazado']['altura_de_recorrido_mm']),
        exteriores={k: dict(ruta_m12=e['ruta_m12'], salida=e['salida'], extremo=e['extremo'], longitud_mm=r(e['longitud_mm']),
                            diametro_ruta_m12_mm=e['diametro_ruta_m12_mm'], pared_mm=e['pared_mm']) for k, e in external.items()},
        conductores=wires, latiguillos=leads, cable_awg22=colours,
        diodo=dict(entre=diode['entre'], separacion_mm=r(span), necesario_mm=r(needed), alcance_mm=r(reach)),
        ocupacion=dict(bandeja=worst, pasos_entre_niveles=passages, ventana=dict(hilos=len(window_wires), area_mm2=r(win_area), ocupacion=round(win_ratio, 3)),
                       maxima=rules['ocupacion_maxima']),
        sitio_para_doblar=dict(sorted(rooms.items())),
        empalmes={k: dict(zona=c['empalmes'][k]['zona'], capa=c['empalmes'][k]['capa'], caja_mm=[r(v) for v in boxes[k]]) for k in sorted(boxes)},
        sin_trazar=dict(diodo=sorted(diode_wires), niebla=sorted(w['id'] for w in q8['conductores'] if w.get('fase') == 'niebla')),
        pendientes=['Posición real de las bornas de cada módulo y del adaptador',
                    'Longitud y diámetro reales de los latiguillos que traiga cada pieza',
                    'Dónde queda el sobrante del cable del ventilador y su conector: M12 sólo reserva su posición',
                    'Bridas y sujeción de los mazos; acceso con el suelo de la cámara puesto'],
        sustituye_montaje=False, fabricacion_liberada=False, niebla='OFF', ensayos_fisicos=0)


def cut_list(c, q8, a):
    """Cut list for the builder: leads to ask for, AWG22 by colour, every cut, orientation and splice places."""
    names = {m['id']: m['nombre'] for m in q8['modulos']}
    cm = lambda mm: ('%g' % round(mm / 10, 1)).replace('.', ',')
    label = lambda t: 'Empalme ' + t[1:] if t.startswith('@') else t.replace(':', ' · ')
    out = ['# Lista de cortes y latiguillos · C3-P12', '',
           'Generada desde `data/arnes-modular-p12.json` sobre la bandeja de C3-P11. **Son longitudes estimadas, no medidas:** las bornas de los módulos están supuestas y los recorridos '
           'son los más cortos por la planta de cada nivel. Cada longitud es el recorrido × %s, más %d mm de incertidumbre por extremo, %d mm de reserva para conectar y el pelado de los dos extremos '
           '(%d mm en un empalme de palanca y %d mm en una borna).'
           % (('%g' % (1 + c['reglas']['holgura_de_recorrido'])).replace('.', ','), c['reglas']['incertidumbre_por_extremo_mm'], c['reglas']['reserva_para_conectar_mm'],
              c['reglas']['pelado_mm']['palanca'], c['reglas']['pelado_mm']['borna']), '',
           '## Cables que deben traer las piezas', '',
           'Medidos desde el cuerpo de la pieza hasta la punta. Si el anuncio no dice la longitud, preguntar o elegir otro.', '',
           '| Pieza | Hilo más largo | Recorrido | Fuera de la caja | Necesario | Pedir |', '| --- | --- | --- | --- | --- | --- |']
    for part, v in a['latiguillos'].items():
        w = a['conductores'][v['mas_largo']]
        out.append('| %s · %s | %s: %s → %s | %s cm | %s | %s cm | **%s cm o más** |' % (
            part, names[part], v['mas_largo'], label(w['de']), label(w['a']), cm(v['recorrido_mm']),
            cm(v['fuera_de_la_caja_mm']) + ' cm' if v['fuera_de_la_caja_mm'] else '—', cm(v['necesario_mm']), cm(v['pedir_min_mm'])))
    out += ['', '## Cable AWG22 por colores', '', '| Color | Conductores | Suma de cortes | Comprar, con un 50 % de repuesto |', '| --- | --- | --- | --- |']
    for colour, v in sorted(a['cable_awg22'].items()):
        out.append('| %s | %d | %s cm | %s m |' % (colour, len(v['conductores']), cm(v['total_mm']), ('%g' % v['comprar_m']).replace('.', ',')))
    out += ['', '## Cortes de cable AWG22 y puente', '', '| Cable | Color | De | A | Recorrido | Cortar a |', '| --- | --- | --- | --- | --- | --- |']
    for k, w in sorted(a['conductores'].items()):
        if w['tipo'] == 'propio':
            continue
        cut = '%s cm' % cm(w['corte_mm']) if 'corte_mm' in w else 'puente de %s cm' % cm(q8['cables']['dupont']['longitud_mm'])
        out.append('| %s | %s | %s | %s | %s cm | %s |' % (k, w['color'] or '—', label(w['de']), label(w['a']), cm(w['recorrido_mm']), cut))
    out += ['', 'Las patillas del diodo DCTRL unen %s y %s: entre sus entradas hay %s mm y la ficha garantiza 25,4 mm por patilla.' % (
        a['diodo']['entre'][0], a['diodo']['entre'][1], ('%g' % a['diodo']['separacion_mm']).replace('.', ',')), '',
        '## Cómo se colocan los módulos', ''] + ['- **%s:** %s.' % (k, v) for k, v in c['orientacion_de_los_modulos'].items()]
    out += ['', '## Dónde va cada empalme', '', '| Empalme | Zona de P11 | Capa | Los hilos entran por |', '| --- | --- | --- | --- |']
    for k, v in a['empalmes'].items():
        s = c['empalmes'][k]
        out.append('| %s | %s | %d | la cara %s |' % (k, v['zona'].replace('_', ' '), v['capa'], {'+x': 'que mira a la derecha, hacia el adaptador', '-y': 'que mira al frente', '+y': 'que mira al fondo, a la pared trasera'}[s['hacia']]))
    out += ['', 'La rama del atomizador (%s) no se instala y no tiene recorrido.' % ', '.join(a['sin_trazar']['niebla']), '']
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator='\n')
    writer.writerow(['cable', 'tipo', 'color', 'de', 'a', 'pieza', 'dentro_mm', 'fuera_mm', 'necesario_mm', 'cortar_mm'])
    for k, w in sorted(a['conductores'].items()):
        writer.writerow([k, w['tipo'], w['color'] or '', w['de'], w['a'], w['pieza'] or '', w['dentro_mm'], w['fuera_mm'], w['necesario_mm'], w.get('corte_mm', '')])
    return '\n'.join(out), buf.getvalue()


def drawing(c, p11, a, grid):
    """Plan of both levels with every route, from the same grid and numbers the analysis used."""
    s, pad = 4, 30
    cav = p11['caja']['cavidad_mm']
    width = cav['x'][1] - cav['x'][0] + 34
    colour = lambda w: ('#f9a825' if w['pieza'] == 'LED' else '#c62828' if w['red'].startswith(('+12V', 'VIN')) else '#ef6c00' if w['red'].startswith('+5V')
                        else '#212121' if w['red'] == 'GND' else '#1565c0')
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" font-family="Helvetica, Arial, sans-serif">' % (2 * (width * s + pad) + pad, 122 * s + 170),
           '<rect width="100%" height="100%" fill="#ffffff"/>',
           '<text x="30" y="30" font-size="18" font-weight="bold" fill="#111">GTWIND · C3-P12 · recorridos del arnés Q8 en la bandeja de C3-P11 (planta, mm locales de la caja)</text>']
    for n, level in enumerate(NIVELES):
        ox = pad + n * (width * s + pad)

        def X(x):
            return ox + (x - cav['x'][0] + 2) * s

        def Y(y):
            return 60 + (122 - y) * s

        def rect(q, style):
            return '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" %s/>' % (X(q[0]), Y(q[3]), (q[2] - q[0]) * s, (q[3] - q[1]) * s, style)

        out.append('<text x="%d" y="54" font-size="14" font-weight="bold" fill="#111">Nivel %s · cables de z %s a %s</text>'
                   % (ox, level, *a['niveles']['alto_para_cables_mm'][level]))
        out.append(rect((cav['x'][0] - 3, 0, cav['x'][1] + 3, 122), 'fill="#cfd8dc"'))
        out.append(rect((cav['x'][0], cav['y'][0], cav['x'][1], cav['y'][1]), 'fill="#ffffff"'))
        w = p11['salida_de_cables']['ventana_mm']
        out.append(rect((cav['x'][1], w['y'][0], cav['x'][1] + 3, w['y'][1]), 'fill="#ffffff" stroke="#e67e00" stroke-dasharray="4 3"'))
        if level == 'superior':
            for j, i in zip(*np.nonzero(grid.riser)):
                out.append(rect((grid.cx[i] - .5, grid.cy[j] - .5, grid.cx[i] + .5, grid.cy[j] + .5), 'fill="#e8f5e9"'))
        for name, *q in grid.rects[level]:
            kind = name.split(' ')[0]
            style = {'hueco': 'fill="#e3f2fd" stroke="#0d47a1" stroke-width="1"', 'zona': 'fill="#fff3e0" stroke="#e67e00" stroke-dasharray="5 3"',
                     'mando': 'fill="#f3e5f5" stroke="#6a1b9a" stroke-dasharray="5 3"', 'columna': 'fill="#6d4c41"'}[kind]
            out.append(rect(q, style))
            if kind in ('hueco', 'mando'):
                vertical = q[2] - q[0] < 24
                cx_, cy_ = (X(q[0]) + X(q[2])) / 2, (Y(q[1]) + Y(q[3])) / 2
                turn = ' transform="rotate(-90 %.1f %.1f)"' % (cx_, cy_) if vertical else ''
                out.append('<text x="%.1f" y="%.1f" font-size="12" font-weight="bold" text-anchor="middle" fill="#90a4ae"%s>%s</text>' % (cx_, cy_ + 4, turn, name.split(' ', 1)[1]))
        # Splices stacked in layers share a place in plan: one label lists them from the plate up.
        places = {}
        for k, v in a['empalmes'].items():
            if c['empalmes'][k]['zona'] == 'empalmes_' + level:
                out.append(rect(v['caja_mm'], 'fill="none" stroke="#bf360c" stroke-width="0.8"'))
                q = v['caja_mm']
                places.setdefault(((q[0] + q[2]) / 2, (q[1] + q[3]) / 2), []).append((c['empalmes'][k]['capa'], k))
        for (x, y), names in sorted(places.items()):
            out.append('<text x="%.1f" y="%.1f" font-size="9" text-anchor="middle" fill="#bf360c">%s</text>'
                       % (X(x), Y(y) + 3 + 11 * (min(names)[0] - 1), ' / '.join('%s·%d' % (k, n) for n, k in sorted(names))))
        # Routes: each drawn on the level it runs on; a dot where it changes level.
        for k, wv in sorted(a['conductores'].items()):
            pts = wv['puntos']
            for p, q in zip(pts, pts[1:]):
                if p[2] == q[2] == n:
                    out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.3" stroke-opacity="0.75"/>'
                               % (X(p[0]), Y(p[1]), X(q[0]), Y(q[1]), colour(wv)))
                elif p[2] != q[2] and n in (p[2], q[2]):
                    out.append('<circle cx="%.1f" cy="%.1f" r="2.2" fill="%s"/>' % (X(q[0]), Y(q[1]), colour(wv)))
        here = [(key, e) for key, e in sorted(a['exteriores'].items())
                if NIVELES.index('inferior' if e['pared_mm'][2] < a['niveles']['alto_para_cables_mm']['inferior'][1] else 'superior') == n]
        base = sum(Y(e['pared_mm'][1]) for _, e in here) / max(len(here), 1)
        for k, (key, e) in enumerate(here):
            out.append('<text x="%.1f" y="%.1f" font-size="9" fill="#37474f">%s · %s cm fuera →</text>'
                       % (X(cav['x'][1] + 4), base + 3 + 12 * (k - (len(here) - 1) / 2), key, ('%g' % round(e['longitud_mm'] / 10, 1)).replace('.', ',')))
    y = 60 + 122 * s + 40
    legend = [('#c62828', '12 V y VIN'), ('#ef6c00', '5 V'), ('#212121', 'GND'), ('#f9a825', 'Luces'), ('#1565c0', 'Señales'),
              ('#e3f2fd', 'Hueco de un módulo'), ('#fff3e0', 'Zona de empalmes o del USB'), ('#f3e5f5', 'Cuerpo de un mando'), ('#e8f5e9', 'Paso entre niveles (planta superior)')]
    for k, (col, text) in enumerate(legend):
        lx, ly = 30 + 250 * (k % 4), y + 18 * (k // 4)
        out.append('<rect x="%d" y="%d" width="14" height="10" fill="%s" stroke="#555" stroke-width="0.5"/>' % (lx, ly - 9, col))
        out.append('<text x="%d" y="%d" font-size="11" fill="#111">%s</text>' % (lx + 20, ly, text))
    out.append('<text x="30" y="%d" font-size="11" fill="#455a64">Recorridos más cortos por la planta, con bornas supuestas; un punto marca el cambio de nivel. Las cifras de la derecha son el tramo exterior de M12 hasta cada carga.</text>' % (y + 62))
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
            raise ValueError('Entrega anterior P12 dañada')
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
    dump(out / 'manifest.json', dict(revision='C3-P12', archivos=entries, niebla='OFF', fabricacion_liberada=False))
    with zipfile.ZipFile(out / ZIP, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in sorted(names | {OUTPUT + '/manifest.json'}):
            z.write(ROOT / n, n)
    with zipfile.ZipFile(out / ZIP) as z:
        if z.testzip() or any(hashlib.sha256(z.read(e['ruta'])).hexdigest() != e['sha256'] for e in entries):
            raise ValueError('Paquete P12 inconsistente')


def reproduce(out, env):
    with tempfile.TemporaryDirectory(prefix='gtwind-p12-reconstruccion-') as d:
        work = Path(d)
        with zipfile.ZipFile(out / ZIP) as z:
            z.extractall(work)
        shutil.rmtree(work / OUTPUT)
        result = subprocess.run([sys.executable, 'cad/arnes_modular_p12.py'], cwd=work, env=env, capture_output=True, text=True)
        (out / 'reconstruccion.txt').write_text(result.stdout + result.stderr)
        if result.returncode:
            raise RuntimeError('Reconstrucción P12 fallida: ' + (result.stdout + result.stderr)[-4000:])
        for n in COMPARADOS:
            if (work / OUTPUT / n).read_bytes() != (out / n).read_bytes():
                raise ValueError('Divergencia P12: ' + n)
    dump(out / 'verificacion-reproduccion.json', dict(revision='C3-P12', resultado='superado', generados_borrados=True,
                                                      artefactos_comparados=len(COMPARADOS)))


def load_meshes(c, p11):
    meshes = {n: trimesh.load(ROOT / M12 / (n + '.stl')) for n in PIEZAS}
    meshes['tapa_control'].apply_translation(p11['caja']['tapa_a_local_mm'])
    return meshes


def run(rebuild=False):
    out = ROOT / OUTPUT
    if out.exists() and any(out.iterdir()) and not (out / 'verificacion-flujo.json').exists():
        raise ValueError('Salida P12 ocupada sin identidad')
    out.mkdir(parents=True, exist_ok=True)
    archive(out)
    for n in APROBACIONES:
        (out / n).unlink(missing_ok=True)
    nested = os.environ.get('GTWIND_P12_ANIDADO') == '1'
    try:
        c = resolve()
        before = protected(c)
        inputs = {n: sha(ROOT / n) for n in PROPIAS}
        print('P12: trazando cada conductor de Q8 por la bandeja de P11 y midiendo latiguillos y pasos…', flush=True)
        p11, q8, fichas, catalog = read(ROOT / P11), read(ROOT / Q8), read(ROOT / FICHAS), read(ROOT / CATALOGO)
        a = analyze(c, p11, q8, fichas, catalog, load_meshes(c, p11))
        dump(out / 'analisis-arnes.json', a)
        if a['criterios_no_cumplidos']:
            raise ValueError('analisis fallido: ' + ', '.join(a['criterios_no_cumplidos'][:6]))
        plates, room, slots = tray(p11, q8)
        grid = Grid(c, p11, q8, plates, room, slots, panel_exits(p11))
        (out / 'plano-recorridos.svg').write_text(drawing(c, p11, a, grid))
        md, table = cut_list(c, q8, a)
        (out / 'lista-cortes.md').write_text(md)
        (out / 'lista-cortes.csv').write_text(table)
        (out / 'LEEME.md').write_text((ROOT / GUIA).read_text())
        execute([sys.executable, 'tests/arnes_p12_test.py'], out, 'pruebas')
        result = dict(revision='C3-P12', resultado='superado',
                      alcance='Recorridos y longitudes del arnés Q8 sobre la bandeja de C3-P11 y las rutas exteriores de M12; bornas supuestas, sin piezas reales',
                      conductores_trazados=len(a['conductores']), latiguillos=len(a['latiguillos']),
                      latiguillos_con_requisito_anterior_insuficiente=sorted(k for k, v in a['latiguillos'].items() if v['requisito_anterior_suficiente'] is False),
                      ocupacion_maxima={k: v['ocupacion'] for k, v in a['ocupacion']['bandeja'].items()},
                      piezas_nuevas=0, piezas_m12_modificadas=0, fuentes_y_registros_preservados=True,
                      sustituye_montaje=False, fabricacion_liberada=False, niebla='OFF', ensayos_fisicos=0,
                      inyeccion_de_fallos=False, reconstruccion_desde_zip=False)

        def unchanged():
            if protected(c) != before or any(sha(ROOT / n) != h for n, h in inputs.items()):
                raise ValueError('Referencias o fuentes P12 alteradas durante el flujo')

        unchanged()
        dump(out / 'verificacion-flujo.json', result)
        package(c, out)
        if not nested:
            env = dict(os.environ, GTWIND_P12_ANIDADO='1')
            execute([sys.executable, 'tests/arnes_p12_test.py', '--fallos'], out, 'pruebas-fallos', env)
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
        dump(out / 'verificacion-flujo.json', dict(revision='C3-P12', resultado='fallido', error=str(error), niebla='OFF', fabricacion_liberada=False))
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Candidato C3-P12 de recorridos y longitudes del arnés modular; sin fabricación')
    parser.add_argument('--reproducir', action='store_true')
    args = parser.parse_args()
    try:
        run(args.reproducir)
    except (RuntimeError, ValueError, OSError, AssertionError, KeyError, subprocess.CalledProcessError) as error:
        print('GTWIND P12: ' + str(error)[-3000:], file=sys.stderr)
        sys.exit(1)
