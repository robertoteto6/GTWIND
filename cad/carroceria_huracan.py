"""Estimated Huracán Performante body for the air studies. Real-car mm in, scaled CAD mm out.

Overall length, width, height, wheelbase, tracks and tyre sizes are published
figures; overhang, ride height and every intermediate section are declared
assumptions. It replaces the eight-box body of A6 as the obstacle of new
studies only: A12–A14 keep theirs. Never a measured car or miniature.
"""
import json
import math
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
CONFIG = 'data/huracan-performante-carroceria.json'
COLUMNS = ['x', 'suelo_z', 'semiancho_bajo', 'semiancho_cintura', 'cintura_z', 'semiancho_techo', 'techo_z']
SILL = .35  # height of the lower flank corner, as a fraction from floor to waist


def resolve(root=ROOT):
    """Validated body declaration: published figures present, unknowns still null, sections consistent."""
    c = json.loads((root / CONFIG).read_text())
    d, s, rows = c['dimensiones_publicadas_mm'], c['supuestos_mm'], c['secciones']['filas']
    if c['secciones']['columnas'] != COLUMNS or len(rows) < 4:
        raise ValueError('Carrocería: secciones mal declaradas')
    if any(v is not None for v in c['medidas'].values()):
        raise ValueError('Carrocería: las medidas reales requieren expediente de ensayo')
    table = np.array(rows, float)
    if table.shape[1] != len(COLUMNS) or not np.isfinite(table).all():
        raise ValueError('Carrocería: sección incompleta')
    x, floor, low, waist, waist_z, top, top_z = table.T
    if (x[0] != 0 or np.any(np.diff(x) <= 0) or not math.isclose(x[-1], d['largo'])
            or not math.isclose(2 * waist.max(), d['ancho_sin_espejos']) or not math.isclose(top_z.max(), d['alto'])
            or np.any(low > waist) or np.any(top > waist) or np.any(floor >= waist_z) or np.any(waist_z > top_z)
            or np.any(floor <= 0)):
        raise ValueError('Carrocería: las secciones no reproducen largo, ancho y alto publicados')
    rear = s['voladizo_delantero'] + d['batalla']
    if not 0 < s['voladizo_delantero'] < rear < d['largo']:
        raise ValueError('Carrocería: ejes fuera del coche')
    if not s['espejo']['raiz_semiancho'] < d['ancho_con_espejos'] / 2 or s['ala']['z'][1] > d['alto']:
        raise ValueError('Carrocería: espejo o ala fuera de las cotas publicadas')
    return c


def ring(row):
    """Symmetric octagon of one station, counter-clockwise seen from the front, real mm."""
    x, floor, low, waist, waist_z, top, top_z = row
    sill = floor + SILL * (waist_z - floor)
    half = [(low, floor), (waist, sill), (waist, waist_z), (top, top_z)]
    return [[x, y, z] for y, z in half] + [[x, -y, z] for y, z in reversed(half)]


def loft(rows):
    vertices = [p for row in rows for p in ring(row)]
    n, faces = 8, []
    for i in range(1, n - 1):
        faces.append([0, i, i + 1])
        last = n * (len(rows) - 1)
        faces.append([last, last + i + 1, last + i])
    for k in range(len(rows) - 1):
        for j in range(n):
            a, b = n * k + j, n * k + (j + 1) % n
            faces += [[a, a + n, b + n], [a, b + n, b]]
    mesh = trimesh.Trimesh(vertices=vertices, faces=faces)
    mesh.fix_normals()
    return mesh


def parts(c):
    """Body, wheels, mirrors and fixed wing as separate solids in real mm, nose at X = 0, on the ground."""
    from geometria_cfd_a12 import box, cylinder
    d, w, s = c['dimensiones_publicadas_mm'], c['derivadas_mm'], c['supuestos_mm']
    solids = dict(carroceria=loft(c['secciones']['filas']))
    axles = (('delantera', s['voladizo_delantero'], d['via_delantera']),
             ('trasera', s['voladizo_delantero'] + d['batalla'], d['via_trasera']))
    for name, x, track in axles:
        diameter, width = w['diametro_rueda_' + name], w['ancho_rueda_' + name]
        for side in (-1, 1):
            ys = sorted([side * (track - width) / 2, side * (track + width) / 2])
            solids['rueda_' + name + ('_1' if side < 0 else '_2')] = cylinder(
                diameter, [x, ys[0], diameter / 2], [x, ys[1], diameter / 2], 48)
    m, a = s['espejo'], s['ala']
    for side in (-1, 1):
        tag = '_1' if side < 0 else '_2'
        ys = sorted([side * m['raiz_semiancho'], side * d['ancho_con_espejos'] / 2])
        solids['espejo' + tag] = box([m['x'][0], ys[0], m['z'][0]], [m['x'][1], ys[1], m['z'][1]])
        ys = sorted([side * a['soportes_semiancho'][0], side * a['soportes_semiancho'][1]])
        # Pylons start inside the tail so the union is one solid.
        solids['soporte_ala' + tag] = box([a['soportes_x'][0], ys[0], a['z'][0] - 220], [a['soportes_x'][1], ys[1], a['z'][0] + 5])
    solids['ala'] = box([a['x'][0], -a['semiancho'], a['z'][0]], [a['x'][1], a['semiancho'], a['z'][1]])
    return solids


def car_mesh(c, position, scale=None):
    """One closed solid in CAD mm: nose at position X, centred on position Y, wheels on position Z."""
    factor = 1 / (scale or c['escala_nominal'])
    mesh = trimesh.boolean.union(list(parts(c).values()), engine='manifold')
    mesh.apply_scale(factor)  # real mm -> miniature mm, exactly once
    mesh.apply_translation(position)
    if not mesh.is_volume or len(mesh.split(only_watertight=False)) != 1:
        raise ValueError('Carrocería estimada no cerrada o en varias piezas')
    return mesh


def outline(c, scale=None):
    """Side, plan and front outlines in miniature mm for drawings and viewers."""
    factor = 1 / (scale or c['escala_nominal'])
    x, floor, low, waist, waist_z, top, top_z = np.array(c['secciones']['filas'], float).T * factor
    d, w, s = c['dimensiones_publicadas_mm'], c['derivadas_mm'], c['supuestos_mm']
    widest = int(np.argmax(top_z))  # front view: the station of the roof apex
    wheels = [dict(x=axle * factor, radio=w['diametro_rueda_' + name] / 2 * factor,
                   semivia=d['via_' + name] / 2 * factor, ancho=w['ancho_rueda_' + name] * factor)
              for name, axle in (('delantera', s['voladizo_delantero']),
                                 ('trasera', s['voladizo_delantero'] + d['batalla']))]
    return dict(unidades='mm de miniatura', escala=scale or c['escala_nominal'],
                perfil_superior=np.round(np.stack([x, top_z], axis=1), 2).tolist(),
                perfil_cintura=np.round(np.stack([x, waist_z], axis=1), 2).tolist(),
                perfil_inferior=np.round(np.stack([x, floor], axis=1), 2).tolist(),
                planta_cintura=np.round(np.stack([x, waist], axis=1), 2).tolist(),
                planta_techo=np.round(np.stack([x, top], axis=1), 2).tolist(),
                frente=np.round(np.array(ring(c['secciones']['filas'][widest]))[:, 1:] * factor, 2).tolist(),
                ruedas=wheels,
                espejo={k: (np.array(v) * factor).tolist() if isinstance(v, list) else v * factor
                        for k, v in s['espejo'].items()},
                semiancho_con_espejos=d['ancho_con_espejos'] / 2 * factor,
                ala={k: (np.array(v) * factor).tolist() if isinstance(v, list) else v * factor
                     for k, v in s['ala'].items()},
                clasificacion=c['clasificacion'])
