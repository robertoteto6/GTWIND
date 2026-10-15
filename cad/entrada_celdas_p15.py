"""C3-P15: E1S1 inlet end with the A14 CELDA needles; world coordinates in mm.

The M12 catalogue, its GLB, the P9 floor configuration, A13/A14 and the N4 network are
immutable inputs fixed by hash. P15 designs the inlet end as analytic solids: a full-depth
honeycomb in two halves, two lids, three removable needle cartridges, and the two front
floor tiles rebuilt by the P9 code from a patched copy of its configuration. STEP holds
analytic solids only. Needles and tubes are purchased references, not printed parts.
No hardware, no measurements; fog stays OFF.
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

from proyecto import ROOT, read, dump, sha, check_sources
from boquillas_parametricas import cylinder
import campana_parametrica as p2
import extremos_parametricos_p8 as p8
import base_suelo_parametricos_p9 as p9
from analizar_niebla_n3 import area, coeficiente, perdida, flujo, resolver, describir, objetivo, red_actual
from analizar_reparto_c3 import resistencia

CONFIG = 'data/entrada-celdas-p15.json'
OUTPUT = 'outputs/entrada-celdas-p15-20261015'
ZIP = 'entrada-celdas-c3-p15.zip'
GUIDE = 'docs/60-entrada-celdas-c3-p15.md'
M12 = 'outputs/c3-entrada-boquillas-20261007/'
CATALOG = M12 + 'catalogo.json'
GLB = M12 + '3d/vitrina-ensamblada.glb'
A13 = 'data/revision-circuito-a13.json'
A14 = 'data/peine-trazas-a14.json'
N3 = 'data/c3-niebla-n3.json'
M12CAD = 'data/c3-niebla-cad.json'
ROUTES = 'outputs/c3-niebla-20261007/analisis-niebla.json'
SOURCES = {CATALOG, GLB, A13, A14, N3, M12CAD, ROUTES, p9.CONFIG, 'cad/extremos_parametricos_p8.py',
           'cad/base_suelo_parametricos_p9.py', 'cad/distribuidor_parametrico_p5.py',
           'cad/analizar_niebla_n3.py', 'cad/analizar_reparto_c3.py', 'cad/requirements-piloto.lock.txt'}
OWN = (CONFIG, GUIDE, 'cad/entrada_celdas_p15.py', 'tests/entrada_p15_test.py', 'cad/proyecto.py')
IDS = [f'T{i}' for i in range(1, 6)]
MU, RHO = 1.81e-05, 1.2  # SI; checked against the N3 configuration in resolve()
GASKET = 'ref_junta_extremo_entrada'
EDGE_ROOF_X = 25.5  # mm, front edge of the M12 glass roof (ref_panel_techo)
FOOT_Z = 95.0  # mm, axis of the jog in the cartridge foot (93 + half of the 4 mm foot)


def resolve():
    c = read(ROOT / CONFIG)
    expected = dict(revision='C3-P15', referencia='C3-M12', electronica='C3-E1', circuito_aire='A13-C3 E1S1',
        soporte_salidas='A14-C3 CELDA', unidades='mm', salida=OUTPUT, sustituye_montaje=False,
        fabricacion_liberada=False, niebla_habilitada=False, piezas_impresas=0)
    for k, v in expected.items():
        if c.get(k) != v or type(c.get(k)) is not type(v):
            raise ValueError('P15 referencias o permisos incompatibles: ' + k)
    if any(v is not None for v in c['medidas'].values()):
        raise ValueError('P15: lecturas en configuración sin registro')
    if {f['ruta'] for f in c['fuentes']} != SOURCES:
        raise ValueError('Cierre de fuentes P15 incompleto')
    check_sources(c['fuentes'])
    n3 = read(ROOT / N3)
    if n3['aire'] != dict(viscosidad_pa_s=MU, densidad_kg_m3=RHO):
        raise ValueError('P15: propiedades del aire distintas de N3')
    # The inlet window is the one A13 calculated for E1; P15 cannot widen it silently.
    e1 = next(v for v in read(ROOT / A13)['variantes'] if v['id'] == 'E1')
    window = next(x for x in e1['cortes_material_mm'] if x['id'] == 'ventana_frontal')
    e = c['extremo']
    if [window['minimo_mm'][1], window['maximo_mm'][1]] != e['ventana_y_mm'] or \
            [window['minimo_mm'][2], window['maximo_mm'][2]] != e['z_mm']:
        raise ValueError('P15: ventana distinta de E1 de A13')
    ramales = sorted(n['ramal'] for cart in c['cartuchos'] for n in cart['agujas'])
    if ramales != IDS or sorted(c['tubos']['rutas']) != IDS:
        raise ValueError('P15: se requieren cinco agujas y cinco tubos T1–T5')
    if any(c['criterios'][k] != v for k, v in dict(pared_minima_mm=.8, interferencia_mm3=.02, paso_barrido_mm=.25).items()):
        raise ValueError('P15 conserva los criterios digitales de P9/P10')
    return c


# ---------------------------------------------------------------- geometry

def column_y(c, k):
    return c['panal']['centro_y_mm'] + c['panal']['paso_y_mm'] * k


def row_z(c, j):
    return c['panal']['origen_z_mm'] + c['panal']['paso_z_mm'] * j


def needles(c):
    """Every needle with its derived axis: blade face, corner against blade and fin."""
    g, r = c['cartucho'], c['aguja']['exterior_mm'] / 2
    half = g['ranura_mm'] / 2 - g['holgura_mm']
    rows = []  # the needle butts on a step 0.2 mm past the side jog
    for cart in c['cartuchos']:
        s, cy = cart['lado_lamina'], column_y(c, cart['columna'])
        face = cy + s * (half - g['lamina_mm'])
        blade = cy + s * (half - g['lamina_mm'] / 2)
        for n in cart['agujas']:
            z = row_z(c, n['fila']) + r
            rows.append(dict(ramal=n['ramal'], cartucho=cart['id'], fila=n['fila'], x_mm=n['x_mm'], y_mm=round(face - s * r, 4),
                z_mm=round(z, 4), y_lamina_mm=round(blade, 4), y_columna_mm=round(cy, 4), lado=s,
                taladro_mm=round(z - FOOT_Z, 4), conducto_pie_mm=round(abs(blade - cy), 4),
                conducto_lateral_mm=round(abs(face - s * r - blade), 4),
                inicio_aguja_x_mm=round(n['x_mm'] + g['conducto_lateral_mm'] / 2 + .2, 4),
                camara_mm=round(g['conducto_lateral_mm'] + .2, 4),
                aguja_mm=round(c['aguja']['punta_x_mm'] - n['x_mm'] - g['conducto_lateral_mm'] / 2 - .2, 4)))
    return sorted(rows, key=lambda n: n['ramal'])


def route_points(points, radius, step=1.0):
    """Polyline with every corner replaced by a tangent arc; returns samples and length."""
    p = [np.array(q, float) for q in points]
    samples, length = [p[0]], 0.0
    start = p[0]
    for a, b, d in zip(p, p[1:], p[2:]):
        u, v = (b - a) / np.linalg.norm(b - a), (d - b) / np.linalg.norm(d - b)
        theta = math.acos(max(-1, min(1, float(u @ v))))
        t = radius * math.tan(theta / 2)
        if t > min(np.linalg.norm(b - a), np.linalg.norm(d - b)) / (1 if (a is p[0] or d is p[-1]) else 2) + 1e-9:
            raise ValueError('Tramo de tubo más corto que sus curvas')
        p0, p1 = b - u * t, b + v * t
        n = max(2, math.ceil(np.linalg.norm(p0 - start) / step))
        samples += [start + (p0 - start) * f for f in np.linspace(0, 1, n + 1)[1:]]
        length += float(np.linalg.norm(p0 - start)) + radius * theta
        normal = v - u
        centre = p0 + normal / np.linalg.norm(normal) * radius
        k = max(4, math.ceil(radius * theta / step))
        for f in np.linspace(0, 1, k + 1)[1:]:
            w = (1 - f) * (p0 - centre) / radius + f * (p1 - centre) / radius
            samples.append(centre + w / np.linalg.norm(w) * radius)
        start = p1
    n = max(2, math.ceil(np.linalg.norm(p[-1] - start) / step))
    samples += [start + (p[-1] - start) * f for f in np.linspace(0, 1, n + 1)[1:]]
    length += float(np.linalg.norm(p[-1] - start))
    return np.array(samples), length


def mf(mesh):
    return manifold3d.Manifold(manifold3d.Mesh(vert_properties=np.asarray(mesh.vertices, np.float32),
        tri_verts=np.asarray(mesh.faces, np.uint32)))


def tri(m):
    out = m.to_mesh()
    return trimesh.Trimesh(vertices=np.asarray(out.vert_properties)[:, :3], faces=np.asarray(out.tri_verts), process=True)


def tube_manifold(samples, radius):
    parts = [manifold3d.Manifold.sphere(radius, 24).translate(tuple(samples[0])),
             manifold3d.Manifold.sphere(radius, 24).translate(tuple(samples[-1]))]
    for a, b in zip(samples, samples[1:]):
        d = b - a
        length = float(np.linalg.norm(d))
        mesh = trimesh.creation.cylinder(radius=radius, segment=[a, b], sections=24)
        parts.append(mf(mesh))
        if length > 0:
            parts.append(manifold3d.Manifold.sphere(radius, 24).translate(tuple(b)))
    return manifold3d.Manifold.batch_boolean(parts, manifold3d.OpType.Add)


def tapa_fixings(c):
    t = c['tapa']
    rows = []
    for k in t['columnas_bloque']:
        y = column_y(c, k)
        half = 1 if y < c['extremo']['mitad_y_mm'] else 2
        rows.append(dict(id=f'tapa_frontal_{half}_{len([r for r in rows if r["mitad"] == half]) + 1}', mitad=half,
            grupo='tapas_extremos', cabeza='avellanado', longitud_mm=t['longitud_tornillo_mm'],
            origen_mm=[t['x_tornillo_mm'], round(y, 4), 210.0], direccion=[0.0, 0.0, -1.0],
            tuerca_inicio_mm=[t['x_tornillo_mm'], round(y, 4), t['z_tuerca_mm']], taladro_mm=3.6))
    return rows


def end_fixings(c, cat):
    """The four M4 floor fixings of M12, kept with their slot to the outer side."""
    return [dict(f, mitad=1 if f['origen_mm'][1] < 120 else 2) for f in cat['fijaciones'] if f['grupo'] == 'extremos_a_suelo'
            and f['id'].startswith('extremo_entrada')]


def front_solids(c, cat):
    """Two honeycomb halves and their lids."""
    e, p, g = c['extremo'], c['panal'], c['cartucho']
    carts = {cart['columna']: cart for cart in c['cartuchos']}
    blocks = set(c['tapa']['columnas_bloque'])
    n = p['columnas_por_lado']
    x0, x1 = e['x_mm']
    z0, z1 = e['z_mm']
    w0, w1 = e['ventana_y_mm']
    px0, px1 = e['panal_x_mm']
    solids = {}
    for half, (y0, y1) in ((1, (0, e['mitad_y_mm'])), (2, (e['mitad_y_mm'], 240))):
        body = p2.box((x1 - x0, w0, z1 - z0), (x0, 0, z0)).fuse(
            p2.box((x1 - x0, 240 - w1, z1 - z0), (x0, w1, z0)),
            p2.box((px1 - px0, w1 - w0, z1 - z0), (px0, w0, z0)))
        voids = []
        for k in range(-n, n + 1):
            cy = column_y(c, k)
            if k in carts:
                voids.append(p2.box((x1 - x0 + 2, g['ranura_mm'], z1 - row_z(c, 0) + 1), (x0 - 1, cy - g['ranura_mm'] / 2, row_z(c, 0))))
                xs = [a['x_mm'] for a in carts[k]['agujas']]
                d = g['paso_tubo_placa_mm']
                voids.append(p2.box((max(xs) - min(xs) + d, d, row_z(c, 0) - z0 + 1.5), (min(xs) - d / 2, cy - d / 2, z0 - 1)))
                continue
            for j in range(p['filas']):
                if j == p['filas'] - 1 and k in blocks:
                    continue
                voids.append(p2.box((x1 - x0 + 2, p['ancho_celda_mm'], p['alto_celda_mm']),
                                    (x0 - 1, cy - p['ancho_celda_mm'] / 2, row_z(c, j))))
        voids += [p2.box(*s) for s in e['ranuras_vidrio']]
        for f in end_fixings(c, cat):
            if f['mitad'] == half:
                voids += p8.joint_voids(dict(tipo='ranura', eje_ranura=1, borde_mm=0 if half == 1 else 240), f)[0]
        lid = p2.box((x1 - x0, y1 - y0, 10), (x0, y0, z1))
        lid_voids = [p2.box(*s) for s in e['ranuras_vidrio']]
        for f in tapa_fixings(c):
            if f['mitad'] != half:
                continue
            own, other = p8.joint_voids(dict(tipo='ranura', eje_ranura=0, borde_mm=0), f)
            voids += own
            lid_voids += other
            t = c['tapa']['pestana_mm']
            lid = lid.fuse(p2.box(t, (x0, f['origen_mm'][1] - t[1] / 2, z1 - t[2])))
        clip = p2.box((x1 - x0 + 2, y1 - y0, z1 - z0 + 2), (x0 - 1, y0, z0 - 1))
        solids[f'entrada_frontal_{half}'] = body.cut(*voids).intersect(clip).clean()
        solids[f'tapa_frontal_{half}'] = lid.cut(*lid_voids).clean()
    return solids


def cartridge_solids(c, bores):
    g, p, e = c['cartucho'], c['panal'], c['extremo']
    half = g['ranura_mm'] / 2 - g['holgura_mm']
    px0, px1 = e['panal_x_mm']
    top = e['z_mm'][1] - g['holgura_superior_mm']
    bottom = row_z(c, 0)
    solids, channels = {}, {}
    for cart in c['cartuchos']:
        s, cy = cart['lado_lamina'], column_y(c, cart['columna'])
        span = (px1 - px0, 2 * half)
        blade_y = cy + half - g['lamina_mm'] if s > 0 else cy - half
        parts = [p2.box((px1 - px0, g['lamina_mm'], top - bottom), (px0, blade_y, bottom)),
                 p2.box((*span, g['pie_alto_mm']), (px0, cy - half, bottom)),
                 p2.box((*span, top - row_z(c, p['filas'] - 1) - p['alto_celda_mm']),
                        (px0, cy - half, row_z(c, p['filas'] - 1) + p['alto_celda_mm']))]
        for j in range(p['filas'] - 1):
            parts.append(p2.box((*span, g['aleta_mm']), (px0, cy - half, row_z(c, j) + p['alto_celda_mm'])))
        cuts, paths = [], []
        own = [n for n in needles(c) if n['cartucho'] == cart['id']]
        for n in own:
            x, yn, zn, yb, d = n['x_mm'], n['y_mm'], n['z_mm'], n['y_lamina_mm'], bores[n['ramal']]
            sp = g['espiga']
            parts.append(cylinder(sp['exterior_mm'], sp['longitud_mm'], (x, cy, bottom - sp['longitud_mm']), (0, 0, 1)))
            # Boss around the small chamber where the side jog arrives and around the needle seat.
            start, seat = x - g['conducto_lateral_mm'] / 2 - .8, n['inicio_aguja_x_mm']
            parts.append(cylinder(g['casquillo']['exterior_mm'], seat + g['casquillo']['longitud_mm'] - start, (start, yn, zn), (1, 0, 0)))
            # Each channel overshoots its corner by the radius of the next one, so no corner keeps a sharp ledge.
            cuts += [cylinder(sp['interior_mm'], FOOT_Z + g['conducto_pie_mm'] / 4 - bottom + sp['longitud_mm'] + .1,
                              (x, cy, bottom - sp['longitud_mm'] - .1), (0, 0, 1)),
                     cylinder(g['conducto_pie_mm'], abs(yb - cy) + g['conducto_pie_mm'], (x, cy - s * g['conducto_pie_mm'] / 2, FOOT_Z), (0, s, 0)),
                     cylinder(d, zn - FOOT_Z + .5, (x, yb, FOOT_Z), (0, 0, 1)),
                     cylinder(g['conducto_lateral_mm'], abs(yn - yb), (x, yb, zn), (0, -s, 0)),
                     cylinder(c['aguja']['interior_mm'], seat - x + g['conducto_lateral_mm'] / 2 + .1, (x - g['conducto_lateral_mm'] / 2, yn, zn), (1, 0, 0)),
                     cylinder(c['aguja']['asiento_mm'], g['casquillo']['longitud_mm'] + .1, (seat, yn, zn), (1, 0, 0))]
            paths.append(dict(ramal=n['ramal'], puntos=[[x, cy, bottom - sp['longitud_mm'] - .5], [x, cy, FOOT_Z], [x, yb, FOOT_Z],
                [x, yb, zn], [x, yn, zn], [c['aguja']['punta_x_mm'] + .5, yn, zn]]))
        body = parts[0].fuse(*parts[1:])
        solids[cart['id']] = body.cut(*cuts).clean()
        channels[cart['id']] = paths
    return solids, channels


def needle_solids(c):
    a = c['aguja']
    out = {}
    for n in needles(c):
        length, x = n['aguja_mm'], n['inicio_aguja_x_mm']
        out['aguja_' + n['ramal']] = cylinder(a['exterior_mm'], length, (x, n['y_mm'], n['z_mm']), (1, 0, 0)).cut(
            cylinder(a['interior_mm'], length + .2, (x - .1, n['y_mm'], n['z_mm']), (1, 0, 0))).clean()
    return out


def hardware(c):
    """Nominal flat-head M3 screws and nuts of the relocated lid fixings; thread not modelled."""
    out = {}
    for f in tapa_fixings(c):
        o, d = np.array(f['origen_mm']), np.array(f['direccion'])
        screw = cq.Solid.makeCone(2.9, 1.5, 1.4, cq.Vector(*o), cq.Vector(*d)).fuse(
            cylinder(3.0, f['longitud_mm'] - 1.4, o + 1.4 * d, d))
        start = np.array(f['tuerca_inicio_mm'])
        nut = p8.p5.hexagon(5.5, 2.4, start, d).cut(cylinder(3.0, 2.6, start - .1 * d, d))
        out['tornillo_' + f['id']], out['tuerca_' + f['id']] = screw.clean(), nut.clean()
    return out


def patched_floor(c, cat):
    """The front floor tiles rebuilt by P9 from a patched copy; the other tiles must not change."""
    original = read(ROOT / p9.CONFIG)
    patched = copy.deepcopy(original)
    for patch in c['suelo']['parches']:
        node = patched
        for key in patch['ruta'][:-1]:
            node = node[locate(node, key)]
        last = locate(node, patch['ruta'][-1])
        if patch.get('borrar'):
            del node[last]
        else:
            if node[last] == patch['valor']:
                raise ValueError('Parche de suelo sin efecto: ' + patch['id'])
            node[last] = patch['valor']
    before, after = p9.base_floor_solids(original, cat), p9.base_floor_solids(patched, cat)
    changed = sorted(n for n in after if abs(after[n].Volume() - before[n].Volume()) > 1e-6
                     or not np.allclose(p2.bounds(after[n]), p2.bounds(before[n]), atol=1e-6))
    if changed != sorted(c['suelo']['piezas']):
        raise ValueError('Parches de suelo con efecto fuera de sus piezas: ' + ', '.join(changed))
    return {n: after[n] for n in changed}, {n: before[n] for n in changed}


def locate(node, key):
    if isinstance(key, dict):
        found = [i for i, item in enumerate(node) if all(item.get(k) == v for k, v in key.items())]
        if len(found) != 1:
            raise ValueError('Parche con ruta ambigua o ausente: ' + json.dumps(key, ensure_ascii=False))
        return found[0]
    if isinstance(node, list) and isinstance(key, int) and 0 <= key < len(node) or isinstance(node, dict) and key in node:
        return key
    raise ValueError('Parche con ruta ausente: ' + str(key))


# ---------------------------------------------------------------- network

def internal(c, n, d):
    """Resistance and local-loss coefficient of a cartridge branch, from spigot to needle tip."""
    g = c['cartucho']
    r = (resistencia(g['espiga']['longitud_mm'] + g['pie_alto_mm'] / 2, g['espiga']['interior_mm'], MU)
         + resistencia(n['conducto_pie_mm'], g['conducto_pie_mm'], MU) + resistencia(n['taladro_mm'], d, MU)
         + resistencia(n['conducto_lateral_mm'], g['conducto_lateral_mm'], MU) + resistencia(n['camara_mm'], c['aguja']['interior_mm'], MU)
         + resistencia(n['aguja_mm'], c['aguja']['interior_mm'], MU))
    return r


def network(c):
    """Dry-air network of N4 with the P15 branches; bores balance the five outlets."""
    n3, m12, study = read(ROOT / N3), read(ROOT / M12CAD), read(ROOT / ROUTES)
    n3['entrada_aire_candidata']['longitud_mm'] = m12['entrada']['longitud_recta_mm']
    rows = study['rutas']
    t = c['tubos']
    lengths, curves = {}, {}
    for name, pts in t['rutas'].items():
        _, lengths[name] = route_points(pts, t['radio_curva_mm'])
        curves[name] = len(pts) - 2
    nd = {n['ramal']: n for n in needles(c)}
    cart = resistencia(8, 3.2, MU) + resistencia(13, 4, MU)  # distributor cartridge, as N3
    q = n3['velocidad_comparacion_m_s'] * area(c['aguja']['interior_mm'])

    def branch(name, d, ks):
        r = resistencia(lengths[name], t['interior_mm'], MU) + cart + internal(c, nd[name], d)
        # Four right-angle turns inside the cartridge, charged at the needle bore.
        b = (coeficiente(ks['k_punta'], c['aguja']['interior_mm'], RHO) + coeficiente(curves[name] * ks['k_por_curva_tubo'], t['interior_mm'], RHO)
             + coeficiente(4 * ks['k_por_curva_tubo'], c['aguja']['interior_mm'], RHO))
        return r, b

    g = c['cartucho']
    k2 = next(k for k in n3['sensibilidades_locales'] if k['id'] == 'K2')
    target = max(perdida(q, *branch(n, g['taladro_maximo_mm'], k2)) for n in IDS)
    exact = {}
    for name in IDS:
        lo, hi = g['taladro_minimo_mm'], g['taladro_maximo_mm']
        if perdida(q, *branch(name, lo, k2)) < target:
            raise ValueError('Taladro de equilibrado menor que el mínimo imprimible: ' + name)
        for _ in range(80):
            mid = (lo + hi) / 2
            if perdida(q, *branch(name, mid, k2)) > target:
                lo = mid
            else:
                hi = mid
        exact[name] = (lo + hi) / 2
    step = g['redondeo_taladro_mm']
    bores = {n: round(round(d / step) * step, 4) for n, d in exact.items()}
    scenarios, reference = [], None
    for ks in n3['sensibilidades_locales']:
        base = red_actual(rows, n3, ks, m12['colas_mm'], m12['entrada']['interior_mm'])
        m12_target = objetivo(base, rows, n3)
        net = dict(base)
        net['rs'], net['bs'] = map(list, zip(*[branch(n, bores[n], ks) for n in IDS]))
        solved = objetivo(net, rows, n3)
        row = dict(perdidas=ks['id'], presion_fuente_pa=solved['presion_fuente_pa'], presion_fuente_m12_pa=m12_target['presion_fuente_pa'],
            ratio_max_min=solved['ratio_max_min'], ratio_max_min_m12=m12_target['ratio_max_min'],
            caudales_l_min={n: r['caudal_l_min'] for n, r in zip(IDS, solved['ramales'])},
            velocidades_salida_m_s={n: r['velocidad_m_s'] for n, r in zip(IDS, solved['ramales'])})
        scenarios.append(row)
        if ks['id'] == 'K2':
            reference = (net, solved['presion_fuente_pa'])
    net, dp = reference
    worst, slowest = None, None
    import itertools
    for errors in itertools.product((-.1, 0, .1), repeat=5):
        trial = dict(net)
        trial['rs'], trial['bs'] = map(list, zip(*[branch(n, bores[n] + e, k2) for n, e in zip(IDS, errors)]))
        s = describir(resolver(trial['rc'], trial['bc'], trial['rs'], trial['bs'], dp), trial, rows, n3)
        if worst is None or s['ratio_max_min'] > worst['ratio']:
            worst = dict(errores_mm=errors, ratio=s['ratio_max_min'])
        v = min(r['velocidad_m_s'] for r in s['ramales'])
        if slowest is None or v < slowest['velocidad_minima_m_s']:
            slowest = dict(errores_mm=errors, velocidad_minima_m_s=v)
    if worst['ratio'] > 1.25:
        raise ValueError('Reparto P15 demasiado sensible a ±0,1 mm en los taladros')
    return dict(revision='C3-P15', modelo='Red de aire seco de N3/N4: Δp = R·Q + B·Q·|Q|; K supuestos, nodo ideal',
        longitudes_tubo_mm={n: round(lengths[n], 3) for n in IDS}, curvas_tubo=curves,
        longitudes_tubo_m12_mm={r['id']: round(r['longitud_mm'], 3) for r in rows if r['id'] in IDS},
        taladros_exactos_mm={n: round(d, 4) for n, d in exact.items()}, taladros_mm=bores,
        tramos_internos_mm={n: {k: nd[n][k] for k in ('conducto_pie_mm', 'taladro_mm', 'conducto_lateral_mm', 'aguja_mm')} for n in IDS},
        caudal_objetivo_por_salida_l_min=q * 60000, escenarios=scenarios,
        sensibilidad_taladros=dict(casos=243, error_mm=[-.1, .1], peor_reparto=worst, menor_velocidad=slowest),
        k_calibrados=False, aerosol_simulado=False, presion_disponible_medida_pa=None, ensayos_fisicos=0,
        excluye=['Perfil en desarrollo y pérdidas reales de los conductos impresos', 'Rugosidad y redondeo del taladro impreso',
                 'Gotas, condensación, llegada y visibilidad', 'Punto de funcionamiento del ventilador'])


# ---------------------------------------------------------------- checks

def overlap(a, b):
    if np.any(a.bounds[1] <= b.bounds[0]) or np.any(b.bounds[1] <= a.bounds[0]):
        return 0.0
    return max(0.0, (mf(a) ^ mf(b)).volume())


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
    if not np.allclose(p2.bounds(loaded), p2.bounds(solid), atol=.005) or not np.allclose(mesh.bounds, p2.bounds(solid), atol=.005):
        raise ValueError('Exportación desplazada: ' + name)
    return mesh, dict(id=name, volumen_step_mm3=round(loaded.Volume(), 3), volumen_stl_mm3=round(mesh.volume, 3),
        limites_mm=np.round(p2.bounds(solid), 3).tolist(), solidos=1)


def world(c):
    """M12 GLB nodes near the inlet end, without the parts and references P15 retires."""
    scene = trimesh.load(ROOT / GLB, force='scene')
    keep, retired = {}, []
    prefixes = tuple(c['retiradas']['prefijos_referencias'])
    for name in scene.graph.nodes_geometry:
        if name in c['retiradas']['piezas'] or name.startswith(prefixes):
            retired.append(name)
            continue
        t, g = scene.graph[name]
        mesh = scene.geometry[g].copy().apply_transform(t).apply_scale(1000)
        if mesh.bounds[0][0] < 130 and not name.startswith('ref_recorrido_'):
            keep[name] = mesh
    missing = set(c['retiradas']['piezas']) - set(retired)
    if missing:
        raise ValueError('Piezas retiradas que no están en M12: ' + ', '.join(sorted(missing)))
    return keep, sorted(retired)


def electric(cat):
    """Electric routes of M12 as capsules of their declared diameter."""
    out = {}
    for r in cat['rutas_electricas']:
        pts = np.array(r['puntos_mm'], float)
        if pts[:, 0].min() > 130:
            continue
        out['cable_' + r['id']] = tri(tube_manifold(pts, r['diametro_mm'] / 2))
    return out


def fit(meshes, others, skip):
    hits, pairs = [], 0
    names = sorted(meshes)
    for i, a in enumerate(names):
        for b, mesh in list(others.items()) + [(n, meshes[n]) for n in names[i + 1:]]:
            if (a, b) in skip or (b, a) in skip:
                continue
            pairs += 1
            v = overlap(meshes[a], mesh)
            if v > .02:
                hits.append(dict(pieza=a, obstaculo=b, volumen_mm3=round(v, 4)))
    if hits:
        raise ValueError('Encaje P15 bloqueado: ' + json.dumps(hits[:12], ensure_ascii=False))
    return pairs


def clipped(mesh, lo, hi):
    box = manifold3d.Manifold.cube(tuple(np.subtract(hi, lo)), False).translate(tuple(lo))
    return mf(mesh) ^ box


def sweep(name, moving, targets, legs, state):
    """Rigid path of straight legs sampled every 0.25 mm; targets are clipped to the swept box once."""
    legs = [np.asarray(d, float) for d in (legs if np.ndim(legs) == 2 else [legs])]
    ends = np.cumsum([np.zeros(3)] + legs, axis=0)
    lo = np.min([m.bounds[0] for m in moving.values()], 0) + ends.min(0) - 1
    hi = np.max([m.bounds[1] for m in moving.values()], 0) + ends.max(0) + 1
    clips = {n: clipped(t, lo, hi) for n, t in targets.items()
             if not (np.any(t.bounds[1] <= lo) or np.any(t.bounds[0] >= hi))}
    clips = {n: m for n, m in clips.items() if m.volume() > 0}
    movers = {n: mf(m) for n, m in moving.items()}
    worst, positions = 0.0, 0
    for start, delta in zip(ends, legs):
        steps = max(2, math.ceil(np.linalg.norm(delta) / .25) + 1)
        positions += steps
        for f in np.linspace(0, 1, steps):
            for m in movers.values():
                moved = m.translate(tuple(start + delta * f))
                for t in clips.values():
                    worst = max(worst, (moved ^ t).volume())
    if worst > .02:
        raise ValueError('Mantenimiento P15 bloqueado: ' + name + ' ' + str(round(worst, 4)))
    return dict(id=name, tramos_mm=[d.tolist() for d in legs], posiciones=positions, paso_mm=.25, obstaculos=len(clips),
        interferencia_max_mm3=round(worst, 6), estado=state, barrido_continuo=False)


def wall_checks(c, solids, channels, bores):
    """Minimum walls: honeycomb around each slot, and the blade around each vertical bore."""
    g, p, crit = c['cartucho'], c['panal'], c['criterios']['pared_minima_mm']
    rows = []
    analytic = dict(entre_celdas=p['paso_y_mm'] - p['ancho_celda_mm'],
        ranura_a_celda=round(p['paso_y_mm'] - p['ancho_celda_mm'] / 2 - g['ranura_mm'] / 2, 4),
        entre_filas=p['paso_z_mm'] - p['alto_celda_mm'],
        espiga=(g['espiga']['exterior_mm'] - g['espiga']['interior_mm']) / 2,
        casquillo=round((g['casquillo']['exterior_mm'] - c['aguja']['asiento_mm']) / 2, 4),
        fondo_casquillo=.8,
        pie=(g['pie_alto_mm'] - g['conducto_pie_mm']) / 2,
        taladro_mayor=round((g['lamina_mm'] - max(bores.values())) / 2, 4))
    thin = {k: v for k, v in analytic.items() if v < crit - 1e-9}
    if thin:
        raise ValueError('Pared por debajo de 0,8 mm: ' + json.dumps(thin))
    # Material witnesses: a 0.8 mm plate beside every slot must be fully inside the honeycomb.
    for cart in c['cartuchos']:
        cy = column_y(c, cart['columna'])
        half = 'entrada_frontal_1' if cy < 120 else 'entrada_frontal_2'
        for side in (-1, 1):
            name = half if cart['columna'] else ('entrada_frontal_1' if side < 0 else 'entrada_frontal_2')
            y = cy + side * g['ranura_mm'] / 2 + (0 if side > 0 else -crit)
            for j in range(p['filas']):
                coupon = p2.box((22, crit, p['alto_celda_mm'] - .2), (2, y, row_z(c, j) + .1))
                if abs(solids[name].intersect(coupon).Volume() - coupon.Volume()) > 1e-4:
                    raise ValueError('Pared de ranura incompleta: ' + cart['id'])
        rows.append(dict(cartucho=cart['id'], testigos=2 * p['filas']))
    # Shell of the bore: a tube 0.8 mm thick around every vertical bore lies inside the cartridge.
    shells = []
    for n in needles(c):
        d, body = bores[n['ramal']], solids[n['cartucho']]
        z0, z1 = FOOT_Z + g['conducto_pie_mm'] / 2 + .3, n['z_mm'] - g['conducto_lateral_mm'] / 2 - .3
        shell = cylinder(d + 2 * crit, z1 - z0, (n['x_mm'], n['y_lamina_mm'], z0), (0, 0, 1)).cut(
            cylinder(d, z1 - z0 + .2, (n['x_mm'], n['y_lamina_mm'], z0 - .1), (0, 0, 1)))
        outside = shell.cut(body).Volume()
        if outside > 1e-3:
            raise ValueError('Pared del taladro por debajo de 0,8 mm: ' + n['ramal'])
        shells.append(dict(ramal=n['ramal'], taladro_mm=d, pared_mm=round((g['lamina_mm'] - d) / 2, 3),
            material_fuera_mm3=round(outside, 6)))
    return dict(paredes_analiticas_mm=analytic, ranuras=rows, taladros=shells)


def channel_checks(c, meshes, channels):
    """A 0.8 mm probe follows each channel from the spigot to beyond the needle tip without touching material."""
    rows = []
    for cart, paths in channels.items():
        for path in paths:
            probe = tri(tube_manifold(np.array(path['puntos']), .4))
            hit = overlap(probe, meshes[cart]) + overlap(probe, meshes['aguja_' + path['ramal']])
            if hit > 1e-3:
                raise ValueError('Conducto interrumpido: ' + path['ramal'] + ' ' + str(hit))
            rows.append(dict(ramal=path['ramal'], cartucho=cart, tramos=len(path['puntos']) - 1, interferencia_mm3=round(hit, 6)))
    return rows


def a14_checks(c):
    celda = next(v for v in read(ROOT / A14)['variantes'] if v['id'] == 'CELDA')
    ref = {s['ramal']: s for s in celda['salidas']}
    rows = []
    for n in needles(c):
        r = ref[n['ramal']]
        d = math.hypot(n['y_mm'] - r['y_mm'], n['z_mm'] - r['z_mm'])
        dx = c['aguja']['punta_x_mm'] - celda['punta_x_mm']
        if d > c['criterios']['desviacion_maxima_a14_mm'] or dx:
            raise ValueError('Salida alejada de A14: ' + n['ramal'])
        rows.append(dict(ramal=n['ramal'], punta_mm=[c['aguja']['punta_x_mm'], n['y_mm'], n['z_mm']],
            a14_mm=[celda['punta_x_mm'], r['y_mm'], r['z_mm']], desviacion_mm=round(d, 3)))
    return rows


def nut_checks(c, meshes, cat):
    """Nut insertion along its slot, and material around the hexagon (the seat cannot sit in a cell)."""
    rows = []
    fixes = [(f, 0, 0.0) for f in tapa_fixings(c)] + [(f, 1, 0.0 if f['mitad'] == 1 else 240.0) for f in end_fixings(c, cat)]
    for f, axis, edge in fixes:
        host = meshes[f'entrada_frontal_{f["mitad"]}']
        start, d = np.array(f['tuerca_inicio_mm']), np.array(f['direccion'])
        body = p8.p5.hexagon(5.5, 2.4, start, d).cut(cylinder(2.6, 2.6, start - .1 * d, d))
        v, fc = body.tessellate(.01)
        nut = trimesh.Trimesh(vertices=[x.toTuple() for x in v], faces=fc, process=True)
        travel = edge - start[axis] + (-5 if edge < start[axis] else 5)
        worst = 0.0
        for shift in np.linspace(0, travel, math.ceil(abs(travel) / .25) + 1):
            delta = np.zeros(3)
            delta[axis] = shift
            worst = max(worst, overlap(nut.copy().apply_translation(delta), host))
        if worst > .02:
            raise ValueError('Tuerca sin trayectoria: ' + f['id'])
        # Ring 1.6 mm wide around the pocket, over the nut height, away from the entry slot.
        ring = cylinder(9.5, 2.4, start, d).cut(cylinder(6.9, 2.6, start - .1 * d, d))
        side = np.zeros(3)
        side[axis] = -1 if edge < start[axis] else 1
        lo, hi = start - 6, start + 6
        lo[axis], hi[axis] = (start[axis], start[axis] + 6) if side[axis] > 0 else (start[axis] - 6, start[axis])
        ring = ring.cut(p2.box(hi - lo, lo))
        rv, rf = ring.tessellate(.01)
        ring_mesh = trimesh.Trimesh(vertices=[x.toTuple() for x in rv], faces=rf, process=True)
        share = overlap(ring_mesh, host) / ring_mesh.volume
        if share < .9:
            raise ValueError('Alojamiento de tuerca sin material: ' + f['id'] + ' ' + str(round(share, 3)))
        rows.append(dict(id=f['id'], recorrido_mm=round(abs(travel), 2), interferencia_max_mm3=round(worst, 6),
            material_alrededor=round(share, 4)))
    return rows


def open_area(c, meshes):
    """Open section of the inlet window at several depths, from slices of the assembled honeycomb."""
    e = c['extremo']
    names = [n for n in meshes if n.startswith(('entrada_frontal', 'cartucho', 'aguja'))]
    solid = manifold3d.Manifold.batch_boolean([mf(meshes[n]) for n in names], manifold3d.OpType.Add)
    # Rotate X onto Z: slice() cuts normal to Z.
    turned = solid.transform([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]])
    w0, w1 = e['ventana_y_mm']
    z0, z1 = e['z_mm']
    window = (w1 - w0) * (z1 - z0)
    clip = manifold3d.CrossSection.square((w1 - w0, z1 - z0)).translate((w0, z0))
    rows = []
    for x in (1.5, 8, 12, 16, 20.5, 24.5):
        section = turned.slice(x) ^ clip
        rows.append(dict(x_mm=x, abierta_mm2=round(window - section.area(), 1), fraccion_abierta=round(1 - section.area() / window, 4)))
    p = c['panal']
    e1 = 220 * p['ancho_celda_mm'] * p['alto_celda_mm']
    return dict(ventana_mm2=window, cortes=rows, abierta_minima_mm2=min(r['abierta_mm2'] for r in rows),
        e1_a13_analitica_mm2=round(e1, 1), relacion_minima_e1=round(min(r['abierta_mm2'] for r in rows) / e1, 4),
        celdas_regulares=sum(1 for k in range(-p['columnas_por_lado'], p['columnas_por_lado'] + 1)
                             if k not in {cart['columna'] for cart in c['cartuchos']}) * p['filas'] - len(c['tapa']['columnas_bloque']))


def cell_checks(c, meshes):
    """Every regular cell admits a gauge 0.1 mm smaller per side over the whole depth; 0.1 mm larger hits a wall."""
    p, e = c['panal'], c['extremo']
    carts = {cart['columna'] for cart in c['cartuchos']}
    blocks = set(c['tapa']['columnas_bloque'])
    n, count = p['columnas_por_lado'], 0
    for k in range(-n, n + 1):
        if k in carts:
            continue
        cy = column_y(c, k)
        host = meshes['entrada_frontal_1' if cy < 120 else 'entrada_frontal_2']
        for j in range(p['filas']):
            if j == p['filas'] - 1 and k in blocks:
                continue
            x0, x1 = e['panal_x_mm']
            for grow, must in ((-.1, False), (.1, True)):
                size = [x1 - x0, p['ancho_celda_mm'] + 2 * grow, p['alto_celda_mm'] + 2 * grow]
                probe = trimesh.creation.box(extents=size).apply_translation([(x0 + x1) / 2, cy, row_z(c, j) + p['alto_celda_mm'] / 2])
                v = overlap(probe, host)
                if (v > .002) != must:
                    raise ValueError(('Celda sin pared' if must else 'Celda obstruida') + f' k={k} j={j}')
            count += 1
    return count


def tube_checks(c, meshes, others, carts):
    t, rows, manifolds = c['tubos'], [], {}
    for name, pts in t['rutas'].items():
        samples, length = route_points(pts, t['radio_curva_mm'])
        outer = t['exterior_mm'] / 2
        manifolds[name] = tube_manifold(samples, outer + t['margen_mm'])
        meshes['tubo_' + name] = tri(tube_manifold(samples, outer))
        rows.append(dict(ramal=name, longitud_mm=round(length, 3), curvas=len(pts) - 2, radio_curva_mm=t['radio_curva_mm'],
            final_mm=pts[-1]))
    hits = []
    targets = {**others, **{n: m for n, m in meshes.items() if not n.startswith(('tubo_', 'cartucho', 'aguja'))}}
    for name, tube in manifolds.items():
        for other, mesh in targets.items():
            if other == 'n2_cartucho_' + name:
                continue  # the tube is pushed over the spigot of its own distributor cartridge, as in M12
            if np.any(np.array(tube.bounding_box()[3:]) <= mesh.bounds[0]) or np.any(np.array(tube.bounding_box()[:3]) >= mesh.bounds[1]):
                continue
            v = (tube ^ mf(mesh)).volume()
            if v > .02:
                hits.append(dict(tubo=name, obstaculo=other, volumen_mm3=round(v, 4)))
    names = sorted(manifolds)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            v = (mf(meshes['tubo_' + a]) ^ mf(meshes['tubo_' + b])).volume()
            if v > .02:
                hits.append(dict(tubo=a, obstaculo='tubo_' + b, volumen_mm3=round(v, 4)))
    if hits:
        raise ValueError('Tubo P15 bloqueado: ' + json.dumps(hits[:12], ensure_ascii=False))
    # The tube end slides over the whole spigot and stops below the cartridge.
    g = c['cartucho']
    spigot_top = row_z(c, 0)
    for r in rows:
        n = next(n for n in needles(c) if n['ramal'] == r['ramal'])
        end = r['final_mm']
        if not (np.allclose(end[:2], [n['x_mm'], n['y_columna_mm']], atol=1e-6) and spigot_top - 1 <= end[2] < spigot_top):
            raise ValueError('Tubo sin espiga al final: ' + r['ramal'])
        r['espiga_cubierta_mm'] = round(end[2] - (spigot_top - g['espiga']['longitud_mm']), 3)
    return rows


def corridor_checks(c, meshes, others):
    """Free path from the front intake to every spigot: printed parts and hardware only, tubes ignored."""
    rows = []
    targets = {n: m for n, m in {**others, **meshes}.items() if not n.startswith(('tubo_', 'aguja', 'cable_'))}
    (sx, sy, sz), (ox, oy, oz) = c['toma_servicio']['abertura_mm']
    for n in needles(c):
        lo = [ox + sx, n['y_columna_mm'] - 5, oz]
        hi = [22, n['y_columna_mm'] + 5, row_z(c, 0) - c['cartucho']['espiga']['longitud_mm'] - .5]
        if not (oy <= lo[1] and hi[1] <= oy + sy):
            raise ValueError('Espiga fuera del alcance de la toma: ' + n['ramal'])
        box = trimesh.creation.box(extents=np.subtract(hi, lo)).apply_translation((np.add(lo, hi)) / 2)
        hit = [k for k, m in targets.items() if overlap(box, m) > .02]
        if hit:
            raise ValueError('Pasillo de la toma ocupado: ' + n['ramal'] + ' ' + ', '.join(hit))
        rows.append(dict(ramal=n['ramal'], pasillo_mm=[lo, hi]))
    return rows


# ---------------------------------------------------------------- drawings

def polygons(mesh_list, axis, level, window):
    """Section polygons of a union of meshes on a plane normal to axis (0 = X, 1 = Y)."""
    solid = manifold3d.Manifold.batch_boolean([mf(m) for m in mesh_list], manifold3d.OpType.Add)
    if axis == 0:
        solid = solid.transform([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]])
    else:
        solid = solid.transform([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0]])
    (u0, v0), (u1, v1) = window
    clip = manifold3d.CrossSection.square((u1 - u0, v1 - v0)).translate((u0, v0))
    return (solid.slice(level) ^ clip).to_polygons()


def path_d(polys, f):
    return ' '.join('M' + ' L'.join(f'{a:.2f},{b:.2f}' for a, b in (f(u, v) for u, v in poly)) + ' Z' for poly in polys)


def drawing_front(c, meshes):
    s, ox, oy = 3.6, 40, 120
    f = lambda y, z: (ox + y * s, oy + (210 - z) * s)
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="950" height="640" viewBox="0 0 950 640">',
           '<rect width="950" height="640" fill="#f5f7fa"/><g font-family="Arial,sans-serif" fill="#182333">',
           '<text x="30" y="36" font-size="22" font-weight="bold">GTWIND · C3-P15 · Entrada E1S1 con agujas CELDA</text>',
           '<text x="30" y="62" font-size="14">Vista desde la cámara, corte a X = 24,5 mm · gris: panal y tapas · azul: cartuchos · rojo: agujas · aros: salidas de A14</text>',
           '<text x="30" y="82" font-size="14">Geometría calculada; sin impresión, sin medidas de la miniatura, niebla OFF</text>']
    window = ((0, 88), (240, 211))
    for names, fill in (([n for n in meshes if n.startswith(('entrada_frontal', 'tapa_frontal', 'suelo_camara'))], '#aeb8c4'),
                        ([n for n in meshes if n.startswith('cartucho')], '#4f8fc4'),
                        ([n for n in meshes if n.startswith('aguja')], '#c8392f')):
        polys = polygons([meshes[n] for n in names], 0, 24.5, window)
        out.append(f'<path d="{path_d(polys, f)}" fill="{fill}" fill-rule="evenodd" stroke="#2c3a48" stroke-width=".3"/>')
    celda = next(v for v in read(ROOT / A14)['variantes'] if v['id'] == 'CELDA')
    for sal in celda['salidas']:
        x, y = f(sal['y_mm'], sal['z_mm'])
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="none" stroke="#1d805c" stroke-width="1.6"/>')
    for n in needles(c):
        x, y = f(n['y_mm'], n['z_mm'])
        out.append(f'<text x="{x + 10:.1f}" y="{y - 8:.1f}" font-size="13" font-weight="bold" fill="#c8392f">{n["ramal"]}</text>')
    for t, label in ((0, '0'), (120, '120'), (240, '240 mm')):
        x, y = f(t, 86)
        out.append(f'<text x="{x - 8:.1f}" y="{y + 18:.1f}" font-size="12">{label}</text>')
    out.append('</g></svg>')
    return '\n'.join(out)


def drawing_cartridge(c, meshes, bores):
    cart = next(x for x in c['cartuchos'] if x['columna'] == 0)
    n0 = next(n for n in needles(c) if n['cartucho'] == cart['id'])
    s, ox, oy = 4.2, 60, 100
    f = lambda x, z: (ox + x * s, oy + (205 - z) * s)
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="560" height="640" viewBox="0 0 560 640">',
           '<rect width="560" height="640" fill="#f5f7fa"/><g font-family="Arial,sans-serif" fill="#182333">',
           '<text x="24" y="34" font-size="20" font-weight="bold">C3-P15 · Cartucho central</text>',
           f'<text x="24" y="58" font-size="13">Corte por el eje de la lámina (Y = {n0["y_lamina_mm"]:.2f} mm) · el aire va de izquierda a derecha</text>',
           '<text x="24" y="78" font-size="13">Taladros de equilibrado: ' + ' · '.join(f'{n["ramal"]} Ø{bores[n["ramal"]]:.2f}' for n in needles(c) if n['cartucho'] == cart['id']) + ' mm</text>']
    polys = polygons([meshes[cart['id']]], 1, n0['y_lamina_mm'], ((-2, 80), (30, 205)))
    out.append(f'<path d="{path_d(polys, f)}" fill="#4f8fc4" fill-rule="evenodd" stroke="#1d3c5a" stroke-width=".4"/>')
    for n in needles(c):
        if n['cartucho'] != cart['id']:
            continue
        x0, y0 = f(n['x_mm'], n['z_mm'])
        x1, _ = f(c['aguja']['punta_x_mm'], n['z_mm'])
        out.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y0:.1f}" stroke="#c8392f" stroke-width="{c["aguja"]["exterior_mm"] * s:.1f}" stroke-opacity=".55"/>')
        out.append(f'<text x="{x1 + 6:.1f}" y="{y0 + 4:.1f}" font-size="13" fill="#c8392f" font-weight="bold">{n["ramal"]}</text>')
    for xv, label in ((1, 'X = 1'), (25, '25 · cara de la cámara')):
        x, y = f(xv, 82)
        out.append(f'<text x="{x - 10:.1f}" y="{y + 16:.1f}" font-size="11">{label}</text>')
    out.append('</g></svg>')
    return '\n'.join(out)


def drawing_routes(c, meshes):
    s, ox, oy = 3.0, 40, 90
    f = lambda x, y: (ox + x * s, oy + (240 - y) * s)
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="460" height="840" viewBox="0 0 460 840">',
           '<rect width="460" height="840" fill="#f5f7fa"/><g font-family="Arial,sans-serif" fill="#182333">',
           '<text x="20" y="32" font-size="19" font-weight="bold">C3-P15 · Tubos T1–T5 en planta</text>',
           '<text x="20" y="54" font-size="12">Desde las salidas del distribuidor M12 hasta las espigas de los cartuchos</text>',
           '<text x="20" y="72" font-size="12">Gris: suelo delantero ampliado a 87 mm · rojo: tubos de Ø6</text>']
    solid = manifold3d.Manifold.batch_boolean([mf(meshes[n]) for n in ('suelo_camara_1_1', 'suelo_camara_1_2')], manifold3d.OpType.Add)
    clip = manifold3d.CrossSection.square((130, 240))
    polys = (solid.slice(88) ^ clip).to_polygons()
    out.append(f'<path d="{path_d(polys, f)}" fill="#c9d1da" fill-rule="evenodd" stroke="#6b7785" stroke-width=".4"/>')
    colours = dict(T1='#c8392f', T2='#d07b22', T3='#8a5bb5', T4='#2e7d6b', T5='#3d6fb0')
    for name, pts in c['tubos']['rutas'].items():
        samples, _ = route_points(pts, c['tubos']['radio_curva_mm'])
        d = 'M' + ' L'.join(f'{a:.1f},{b:.1f}' for a, b in (f(p[0], p[1]) for p in samples))
        out.append(f'<path d="{d}" fill="none" stroke="{colours[name]}" stroke-width="{6 * s:.1f}" stroke-opacity=".55" stroke-linejoin="round"/>')
        x, y = f(*pts[0][:2])
        out.append(f'<text x="{x + 8:.1f}" y="{y - 6:.1f}" font-size="13" font-weight="bold" fill="{colours[name]}">{name}</text>')
    out.append('</g></svg>')
    return '\n'.join(out)


# ---------------------------------------------------------------- flow

def generate(c, out):
    cat = read(ROOT / CATALOG)
    hydraulic = network(c)
    bores = hydraulic['taladros_mm']
    solids = front_solids(c, cat)
    carts, channels = cartridge_solids(c, bores)
    solids.update(carts)
    walls = wall_checks(c, solids, channels, bores)
    needles_ = needle_solids(c)
    screws = hardware(c)
    floor, floor_before = patched_floor(c, cat)
    meshes, exports = {}, []
    for name, body in {**solids, **floor}.items():
        meshes[name], check = export(body, out, name)
        exports.append(check)
    refs = {}
    for name, body in {**needles_, **screws}.items():
        refs[name], _ = export(body, out, name)
    meshes.update(refs)
    a14 = a14_checks(c)
    channel_rows = channel_checks(c, meshes, channels)
    cells = cell_checks(c, meshes)
    nuts = nut_checks(c, meshes, cat)
    others, retired = world(c)
    others.update(electric(cat))
    # Designed contacts: each needle sits in its socket, each screw and nut in its own fixing.
    skip = set()
    for n in needles(c):
        skip.add(('aguja_' + n['ramal'], n['cartucho']))
    for f in tapa_fixings(c):
        for part in (f'entrada_frontal_{f["mitad"]}', f'tapa_frontal_{f["mitad"]}'):
            skip |= {('tornillo_' + f['id'], part), ('tuerca_' + f['id'], part)}
    pairs = fit(meshes, others, skip)
    tubes = tube_checks(c, meshes, others, carts)
    corridor = corridor_checks(c, meshes, others)
    area_ = open_area(c, meshes)
    # Maintenance: lids lift away with their screws out; cartridges then rise out of their slots.
    static = {**others, **{n: m for n, m in meshes.items() if not n.startswith('tubo_')}}
    maintenance = []
    for half in (1, 2):
        lid = f'tapa_frontal_{half}'
        own = {n for f in tapa_fixings(c) if f['mitad'] == half for n in ('tornillo_' + f['id'], 'tuerca_' + f['id'])}
        targets = {n: m for n, m in static.items() if n != lid and n != GASKET and not (n in own and n.startswith('tornillo_'))}
        maintenance.append(sweep('retirada_' + lid, {lid: meshes[lid]}, targets, [0, 0, 130],
            'Montaje nominal con vidrio, cubierta y coche presentes; los dos tornillos de la tapa retirados y la junta del extremo despegada, como en P8.'))
    for cart in c['cartuchos']:
        moving = {cart['id']: meshes[cart['id']], **{'aguja_' + n['ramal']: meshes['aguja_' + n['ramal']]
                  for n in needles(c) if n['cartucho'] == cart['id']}}
        targets = {n: m for n, m in static.items() if n not in moving and n != GASKET and not n.startswith(('tapa_frontal', 'tornillo_'))}
        # Up until the spigots leave the bottom plate, forward until the needle tips clear the edge of
        # the glass roof, then up and out. The cartridge is free in front: the window is open air.
        g = c['cartucho']
        free = g['espiga']['longitud_mm'] + 1
        forward = c['aguja']['punta_x_mm'] - EDGE_ROOF_X + .5
        travel = c['extremo']['z_mm'][1] + 10 - (row_z(c, 0) - g['espiga']['longitud_mm']) - free
        maintenance.append(sweep('extraccion_' + cart['id'], moving, targets, [[0, 0, free], [-forward, 0, 0], [0, 0, travel]],
            'Tapas, sus tornillos y la junta del extremo retirados; tubos soltados de las espigas desde la toma frontal; vidrio y cubierta presentes.'))
    # Floor changes stay inside the declared areas: the front opening and the closed holes.
    floor_rows = []
    for name in c['suelo']['piezas']:
        old, new = floor_before[name], floor[name]
        floor_rows.append(dict(id=name, volumen_antes_mm3=round(old.Volume(), 2), volumen_despues_mm3=round(new.Volume(), 2),
            material_anadido_mm3=round(new.cut(old).Volume(), 2), material_retirado_mm3=round(old.cut(new).Volume(), 2)))
    exterior = np.array([m.bounds for n, m in meshes.items() if not n.startswith('tubo_')])
    if exterior[:, 0].min() < -1e-6 or np.any(exterior[:, 1] > np.array([400, 240, 210]) + 1e-6):
        raise ValueError('P15 sale del exterior de la vitrina')
    lo, hi = [c['extremo']['x_mm'][1] + 1e-3, 0, c['extremo']['z_mm'][0] + 1e-3], [375, 240, 210]
    in_chamber = sorted(n for n, m in meshes.items() if clipped(m, lo, hi).volume() > 1e-3)
    if [n for n in in_chamber if not n.startswith('aguja_')]:
        raise ValueError('Pieza P15 dentro de la cámara: ' + ', '.join(in_chamber))
    chamber = sum(math.pi * c['aguja']['exterior_mm'] ** 2 / 4 for _ in needles(c))
    # Exports for viewing: the inlet end with its context.
    scene = trimesh.Scene()
    colour = lambda n: ([200, 57, 47, 255] if n.startswith('aguja') else [79, 143, 196, 255] if n.startswith('cartucho')
        else [208, 123, 34, 255] if n.startswith('tubo') else [150, 158, 168, 255] if n.startswith(('tornillo', 'tuerca'))
        else [55, 62, 72, 255])
    for n, m in meshes.items():
        v = m.copy()
        v.visual.face_colors = colour(n)
        scene.add_geometry(v.apply_scale(.001), node_name=n, geom_name=n)
    for n in ('n2_distribuidor', 'cuna_distribuidor', 'base_1_1', 'base_1_2', 'ref_panel_lateral_1', 'ref_panel_lateral_2', 'ref_panel_techo'):
        if n in others:
            v = others[n].copy()
            v.visual.face_colors = [205, 214, 224, 90] if n.startswith('ref_panel') else [120, 128, 138, 160]
            scene.add_geometry(v.apply_scale(.001), node_name='contexto_' + n, geom_name='contexto_' + n)
    scene.export(out / 'entrada-celdas.glb')
    reload = trimesh.load(out / 'entrada-celdas.glb', force='scene')
    for n in meshes:
        t, gn = reload.graph[n]
        m = reload.geometry[gn].copy().apply_transform(t).apply_scale(1000)
        if not np.allclose(m.bounds, meshes[n].bounds, atol=.01) or abs(m.volume / meshes[n].volume - 1) > .002:
            raise ValueError('GLB desplazado: ' + n)
    (out / 'vista-frontal.svg').write_text(drawing_front(c, meshes))
    (out / 'cartucho-central.svg').write_text(drawing_cartridge(c, meshes, bores))
    (out / 'tubos-planta.svg').write_text(drawing_routes(c, meshes))
    dump(out / 'reparto-caudal.json', hydraulic)
    result = dict(revision='C3-P15', resultado='superado', piezas_impresas_candidatas=sorted([*solids, *floor]),
        referencias_compradas=sorted(refs), exportaciones=exports, agujas=needles(c), comparacion_a14=a14,
        conductos=channel_rows, paredes=walls, celdas_regulares_comprobadas=cells, seccion_abierta=area_,
        seccion_ocupada_en_camara_mm2=round(chamber, 3), piezas_en_camara=in_chamber, tuercas=nuts,
        encaje=dict(pares_comprobados=pairs, interferencias=[], contactos_de_diseno=sorted('/'.join(p) for p in skip)),
        tubos=tubes, pasillos_toma=corridor, mantenimiento=maintenance, suelo=floor_rows, retiradas_m12=retired,
        taladros_mm=bores, exterior_vitrina_mm=[400, 240, 210], ensayos_fisicos=0, sustituye_montaje=False,
        fabricacion_liberada=False, niebla='OFF')
    dump(out / 'verificacion-entrada.json', result)
    (out / 'INFORME.md').write_text(report(c, result, hydraulic))
    (out / 'LEEME.md').write_text((ROOT / GUIDE).read_text())
    return result


def fmt(v, d=1):
    return f'{v:.{d}f}'.replace('.', ',')


def report(c, r, h):
    k2 = next(s for s in h['escenarios'] if s['perdidas'] == 'K2')
    lines = ['# C3-P15 · Entrada E1S1 con agujas CELDA', '',
             'Informe generado por `cad/entrada_celdas_p15.py`. Candidato digital: M12/N4 y E1 siguen vigentes; fabricación sin liberar, niebla OFF.', '',
             '## Agujas', '', '| Ramal | Cartucho | Punta (mm) | A14 (mm) | Desviación | Aguja | Taladro |', '| --- | --- | --- | --- | ---: | ---: | ---: |']
    for n, a in zip(r['agujas'], r['comparacion_a14']):
        lines.append(f"| {n['ramal']} | {n['cartucho']} | {', '.join(fmt(v, 2) for v in a['punta_mm'])} | {', '.join(fmt(v, 2) for v in a['a14_mm'])} | "
                     f"{fmt(a['desviacion_mm'], 2)} mm | {fmt(n['aguja_mm'])} mm | Ø{fmt(r['taladros_mm'][n['ramal']], 2)} × {fmt(n['taladro_mm'])} mm |")
    s = r['seccion_abierta']
    lines += ['', '## Panal', '', f"- Celdas regulares abiertas: {s['celdas_regulares']}; mínima sección abierta {fmt(s['abierta_minima_mm2'], 0)} mm² "
              f"de {fmt(s['ventana_mm2'], 0)} mm² de ventana: el {fmt(100 * s['relacion_minima_e1'], 1)} % de la sección abierta de las 220 celdas de E1.",
              f"- Dentro de la cámara sólo asoman las cinco agujas: {fmt(r['seccion_ocupada_en_camara_mm2'], 1)} mm².",
              '', '| X (mm) | Abierta (mm²) | Fracción |', '| ---: | ---: | ---: |']
    lines += [f"| {fmt(x['x_mm'])} | {fmt(x['abierta_mm2'], 0)} | {fmt(100 * x['fraccion_abierta'], 1)} % |" for x in s['cortes']]
    lines += ['', '## Reparto de caudal seco', '', f"Caudal objetivo por salida: {fmt(h['caudal_objetivo_por_salida_l_min'], 4)} L/min (0,30 m/s en Ø2 mm).", '',
              '| Ramal | Tubo P15 (mm) | Tubo M12 (mm) | Taladro (mm) | Caudal K2 (L/min) |', '| --- | ---: | ---: | ---: | ---: |']
    for n in IDS:
        lines.append(f"| {n} | {fmt(h['longitudes_tubo_mm'][n])} | {fmt(h['longitudes_tubo_m12_mm'][n])} | {fmt(h['taladros_mm'][n], 2)} | {fmt(k2['caudales_l_min'][n], 4)} |")
    lines += ['', '| Pérdidas | Presión en la fuente P15 (Pa) | M12 (Pa) | Reparto máx/mín P15 | M12 |', '| --- | ---: | ---: | ---: | ---: |']
    for e in h['escenarios']:
        lines.append(f"| {e['perdidas']} | {fmt(e['presion_fuente_pa'], 2)} | {fmt(e['presion_fuente_m12_pa'], 2)} | {fmt(e['ratio_max_min'], 3)} | {fmt(e['ratio_max_min_m12'], 3)} |")
    w = h['sensibilidad_taladros']['peor_reparto']
    lines += ['', f"Con ±0,1 mm independientes en los cinco taladros (243 casos) el peor reparto es {fmt(w['ratio'], 3)}.", '',
              '## Comprobaciones', '',
              f"- {len(r['exportaciones'])} piezas impresas candidatas exportadas y recargadas; {len(r['referencias_compradas'])} referencias (agujas, tornillos y tuercas).",
              f"- Encaje: {r['encaje']['pares_comprobados']} pares sin interferencia con el montaje M12 restante, cables incluidos.",
              f"- {r['celdas_regulares_comprobadas']} celdas con sonda y testigo; {len(r['conductos'])} conductos continuos de espiga a punta.",
              f"- {len(r['tuercas'])} tuercas con trayectoria y alojamiento; {len(r['tubos'])} tubos sin choques, con curvas de {c['tubos']['radio_curva_mm']} mm.",
              f"- {len(r['mantenimiento'])} retiradas: dos tapas y tres cartuchos, con vidrio y cubierta presentes.",
              '- Suelo: ' + '; '.join(f"{x['id']} {fmt(x['material_retirado_mm3'], 0)} mm³ retirados y {fmt(x['material_anadido_mm3'], 0)} mm³ añadidos" for x in r['suelo']) + '.',
              '', 'Sin impresión, montaje, medidas ni ensayos. Las agujas, los tubos y los herrajes son referencias supuestas.', '']
    return '\n'.join(lines)


def invalidate(out):
    for path in out.iterdir():
        if path.is_file() and (path.suffix in ('.stl', '.step', '.glb', '.svg', '.zip') or path.name.startswith(('verificacion-', 'manifest'))
                or path.name in ('reparto-caudal.json', 'INFORME.md', 'LEEME.md')):
            path.unlink()


def package(c, out):
    code = {str(Path(m.__file__).resolve().relative_to(ROOT)) for m in list(sys.modules.values())
            if getattr(m, '__file__', None) and Path(m.__file__).resolve().is_relative_to(ROOT / 'cad')}
    names = set(OWN) | code | {f['ruta'] for f in c['fuentes']} | {'cad/requirements-piloto.txt'}
    names |= {str(p.relative_to(ROOT)) for p in out.iterdir() if p.is_file() and p.name not in (ZIP, 'manifest.json')}
    entries = [dict(ruta=n, sha256=sha(ROOT / n)) for n in sorted(names)]
    dump(out / 'manifest.json', dict(revision='C3-P15', archivos=entries))
    with zipfile.ZipFile(out / ZIP, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in sorted(names | {OUTPUT + '/manifest.json'}):
            z.write(ROOT / n, n)
    with zipfile.ZipFile(out / ZIP) as z:
        if z.testzip() or any(hashlib.sha256(z.read(e['ruta'])).hexdigest() != e['sha256'] for e in entries):
            raise ValueError('Paquete P15 inconsistente')


def run(rebuild=False):
    out = ROOT / OUTPUT
    if out.exists() and any(out.iterdir()) and (not (out / 'verificacion-flujo.json').exists()
            or read(out / 'verificacion-flujo.json').get('revision') != 'C3-P15'):
        raise ValueError('Salida P15 ocupada sin identidad')
    out.mkdir(parents=True, exist_ok=True)
    try:
        invalidate(out)
        c = resolve()
        protected = {f['ruta']: sha(ROOT / f['ruta']) for f in c['fuentes']}
        protected |= {n: sha(ROOT / n) for n in OWN}
        protected |= {str(p.relative_to(ROOT)): sha(p) for p in (ROOT / 'outputs').rglob('*')
                      if p.is_file() and 'registro' in p.name}
        result = generate(c, out)
        check = subprocess.run([sys.executable, 'tests/entrada_p15_test.py'], cwd=ROOT, capture_output=True, text=True)
        (out / 'pruebas.txt').write_text(check.stdout + check.stderr)
        if check.returncode:
            raise ValueError('Pruebas P15 fallidas: ' + (check.stdout + check.stderr)[-2000:])
        if any(sha(ROOT / n) != h for n, h in protected.items()):
            raise ValueError('Fuente o registro alterado durante P15')
        flow = dict(revision='C3-P15', resultado='superado', piezas_impresas_candidatas=len(result['piezas_impresas_candidatas']),
            agujas=5, ensayos_fisicos=0, fuentes_y_registros_preservados=True, reconstruccion_desde_zip=False,
            fabricacion_liberada=False, niebla='OFF')
        dump(out / 'verificacion-flujo.json', flow)
        package(c, out)
        if os.environ.get('GTWIND_P15_ANIDADO') != '1':
            check = subprocess.run([sys.executable, 'tests/entrada_p15_test.py', '--fallos'], cwd=ROOT,
                env=dict(os.environ, GTWIND_P15_ANIDADO='1'), capture_output=True, text=True)
            (out / 'pruebas-fallos.txt').write_text(check.stdout + check.stderr)
            if check.returncode:
                raise ValueError('Inyección de fallos P15 fallida: ' + (check.stdout + check.stderr)[-2000:])
            flow['inyeccion_de_fallos'] = True
            dump(out / 'verificacion-flujo.json', flow)
            package(c, out)
        if rebuild:
            with tempfile.TemporaryDirectory(prefix='gtwind-p15-reproduccion-') as d:
                work = Path(d)
                with zipfile.ZipFile(out / ZIP) as z:
                    z.extractall(work)
                shutil.rmtree(work / OUTPUT)
                check = subprocess.run([sys.executable, 'cad/entrada_celdas_p15.py'], cwd=work,
                    env=dict(os.environ, GTWIND_P15_ANIDADO='1'), capture_output=True, text=True)
                (out / 'reconstruccion.txt').write_text(check.stdout + check.stderr)
                if check.returncode:
                    raise ValueError('Reconstrucción P15 fallida: ' + (check.stdout + check.stderr)[-2000:])
                for n in ('verificacion-entrada.json', 'reparto-caudal.json', 'INFORME.md', 'vista-frontal.svg',
                          'cartucho-central.svg', 'tubos-planta.svg'):
                    if (out / n).read_bytes() != (work / OUTPUT / n).read_bytes():
                        raise ValueError('Reconstrucción divergente: ' + n)
            flow['reconstruccion_desde_zip'] = True
            dump(out / 'verificacion-flujo.json', flow)
            package(c, out)
        print(json.dumps(flow, ensure_ascii=False, indent=2))
    except Exception as error:
        invalidate(out)
        dump(out / 'verificacion-flujo.json', dict(revision='C3-P15', resultado='fallido', error=str(error)[-3000:],
            niebla='OFF', fabricacion_liberada=False))
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Entrada E1S1 con agujas CELDA, candidato C3-P15')
    parser.add_argument('--reproducir', action='store_true')
    args = parser.parse_args()
    run(args.reproducir)
