"""Huracán Performante body from the third-party mesh the user supplied. Game units in, CAD mm out.

The OBJ is a set of open surfaces of the real car in undeclared units and
slightly rotated. It is aligned on its own tyres, scaled once to the length
the manufacturer publishes and rebuilt as one closed solid by voxels. Width,
height, wheelbase and tracks are then compared with the published figures,
never forced to them. Obstacle for new studies only: A12–A14 keep theirs.
Never a measured car or miniature.
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
CONFIG = 'data/huracan-performante-malla.json'
TYRES = ['delantero_derecho', 'delantero_izquierdo', 'trasero_derecho', 'trasero_izquierdo']
CHUNK = 2_000_000  # surface samples rasterised at a time
SEPARATION = .002  # mm between sheets that touched on a point


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def resolve(root=ROOT):
    """Validated declaration: sources unaltered, published figures present, unknowns still null."""
    c = json.loads((root / CONFIG).read_text())
    m, d, s = c['malla'], c['dimensiones_publicadas_mm'], c['solido']
    for path, expected in ((m['ruta'], m['sha256']), (m['materiales'], m['sha256_materiales']),
                           (d['fuente']['ruta'], d['fuente']['sha256'])):
        if digest(root / path) != expected:
            raise ValueError('Carrocería: fuente alterada: ' + path)
    if any(v is not None for v in c['medidas'].values()):
        raise ValueError('Carrocería: las medidas reales requieren expediente de ensayo')
    if list(m['neumaticos']) != TYRES or len(set(m['neumaticos'].values())) != 4 or set(m['espejos']) & set(m['neumaticos'].values()):
        raise ValueError('Carrocería: ruedas o espejos mal declarados')
    limits = c['escalado']['limites_pct']
    numbers = [c['escala_nominal'], *(d[k] for k in ('largo', 'ancho_sin_espejos', 'ancho_con_espejos', 'alto', 'batalla',
                                                     'via_delantera', 'via_trasera')), *c['derivadas_mm'].values(),
               *(v for k, v in limits.items() if k != 'clasificacion' and v is not None),
               s['paso_mm'], s['arista_mm'], s['suavizado_pasos'], s['simplificacion_mm'], s['tolerancia_envolvente_mm'],
               s['descarte_maximo_fraccion'], s['aplastamiento_neumatico_real_mm']['valor'], m['opacidad_minima']]
    numbers = [n for n in numbers if not isinstance(n, str)]
    if not all(isinstance(n, (int, float)) and math.isfinite(n) and n > 0 for n in numbers):
        raise ValueError('Carrocería: parámetro no positivo o ausente')
    if not d['ancho_sin_espejos'] < d['ancho_con_espejos'] or not d['batalla'] < d['largo'] or s['arista_mm'] < s['paso_mm']:
        raise ValueError('Carrocería: cotas o pasos incoherentes')
    return c


def read_obj(root, m):
    """Vertices in game units and triangles per group, without the surfaces the materials declare invisible."""
    opacity, name = {}, None
    for line in (root / m['materiales']).read_text(errors='replace').splitlines():
        word = line.split()
        if word[:1] == ['newmtl']:
            name = word[1]
        elif word[:1] == ['d']:
            opacity[name] = float(word[1])
    vertices, groups, material, current = [], {}, {}, None
    prefix = m['prefijo_grupos']
    for line in (root / m['ruta']).read_text(errors='replace').splitlines():
        if line.startswith('v '):
            vertices.append([float(t) for t in line.split()[1:4]])
        elif line.startswith('g '):
            current = int(line.split()[1].removeprefix(prefix))
            if current in groups:
                raise ValueError('Carrocería: grupo repetido en la malla')
            groups[current] = []
        elif line.startswith('usemtl '):
            material[current] = line.split()[1]
        elif line.startswith('f '):
            index = [int(t.split('/')[0]) - 1 for t in line.split()[1:]]
            groups[current] += [[index[0], index[i], index[i + 1]] for i in range(1, len(index) - 1)]
    vertices = np.array(vertices)
    hidden = sorted(g for g in groups if opacity[material[g]] < m['opacidad_minima'])
    groups = {g: np.array(f) for g, f in groups.items() if f and g not in hidden}
    if not np.isfinite(vertices).all() or any(f.min() < 0 or f.max() >= len(vertices) for f in groups.values()):
        raise ValueError('Carrocería: malla ilegible')
    if set(m['neumaticos'].values()) - set(groups) or set(m['espejos']) - set(groups):
        raise ValueError('Carrocería: faltan en la malla las ruedas o los espejos declarados')
    return vertices, groups, hidden


def aligned(c, root=ROOT):
    """Mesh in real-car mm: nose at X = 0, axle midplane at Y = 0, tyres on Z = 0. Returns it with its own dimensions."""
    m, d = c['malla'], c['dimensiones_publicadas_mm']
    vertices, groups, hidden = read_obj(root, m)
    tyre = {k: groups[g] for k, g in m['neumaticos'].items()}

    def points(faces, v):
        return v[np.unique(faces)]

    def centre(faces, v):
        p = points(faces, v)
        return (p.min(axis=0) + p.max(axis=0)) / 2

    c0 = {k: centre(f, vertices) for k, f in tyre.items()}
    lateral = c0['delantero_derecho'] - c0['delantero_izquierdo'] + c0['trasero_derecho'] - c0['trasero_izquierdo']
    lateral /= np.linalg.norm(lateral)
    forward = (c0['trasero_derecho'] + c0['trasero_izquierdo'] - c0['delantero_derecho'] - c0['delantero_izquierdo']) / 2
    forward -= lateral * (forward @ lateral)
    forward /= np.linalg.norm(forward)
    up = np.cross(forward, lateral)
    v = vertices @ np.stack([forward, lateral, up]).T  # X nose to tail, Y to the right-hand tyres, Z up
    # Axle centres are not level because the rear tyres are larger: level the ground on the tyre bottoms instead.
    low = {k: points(f, v)[:, 2].min() for k, f in tyre.items()}
    x = {k: centre(f, v)[0] for k, f in tyre.items()}
    angle = math.atan2(low['trasero_derecho'] + low['trasero_izquierdo'] - low['delantero_derecho'] - low['delantero_izquierdo'],
                       x['trasero_derecho'] + x['trasero_izquierdo'] - x['delantero_derecho'] - x['delantero_izquierdo'])
    cos, sin = math.cos(angle), math.sin(angle)
    v = v @ np.array([[cos, 0, sin], [0, 1, 0], [-sin, 0, cos]]).T
    used = np.unique(np.concatenate(list(groups.values())))
    factor = d['largo'] / np.ptp(v[used, 0])
    origin = [v[used, 0].min(), np.mean([centre(f, v)[1] for f in tyre.values()]), min(points(f, v)[:, 2].min() for f in tyre.values())]
    v = (v - origin) * factor  # game units -> real mm, exactly once

    cc = {k: centre(f, v) for k, f in tyre.items()}
    size = {k: np.ptp(points(f, v), axis=0) for k, f in tyre.items()}
    body = np.unique(np.concatenate([f for g, f in groups.items() if g not in m['espejos']]))
    unsprung = set(range(m['grupos_de_ruedas'][0], m['grupos_de_ruedas'][1] + 1))
    sprung = np.unique(np.concatenate([f for g, f in groups.items() if g not in unsprung]))
    measured = dict(
        largo=float(np.ptp(v[used, 0])), ancho_con_espejos=float(np.ptp(v[used, 1])), ancho_sin_espejos=float(np.ptp(v[body, 1])),
        alto=float(v[used, 2].max()),
        batalla=float((cc['trasero_derecho'][0] + cc['trasero_izquierdo'][0] - cc['delantero_derecho'][0] - cc['delantero_izquierdo'][0]) / 2),
        via_delantera=float(cc['delantero_derecho'][1] - cc['delantero_izquierdo'][1]),
        via_trasera=float(cc['trasero_derecho'][1] - cc['trasero_izquierdo'][1]),
        diametro_rueda_delantera=float(np.mean([size[k][[0, 2]] for k in TYRES[:2]])),
        diametro_rueda_trasera=float(np.mean([size[k][[0, 2]] for k in TYRES[2:]])),
        ancho_rueda_delantera=float(np.mean([size[k][1] for k in TYRES[:2]])),
        ancho_rueda_trasera=float(np.mean([size[k][1] for k in TYRES[2:]])))
    extra = dict(voladizo_delantero=float((cc['delantero_derecho'][0] + cc['delantero_izquierdo'][0]) / 2),
                 altura_libre=float(v[sprung, 2].min()), asimetria_lateral=float(v[used, 1].max() + v[used, 1].min()),
                 desnivel_neumaticos=float(max(points(f, v)[:, 2].min() for f in tyre.values())))
    faces = np.concatenate(list(groups.values()))
    return dict(vertices=v, faces=faces, grupos=groups, medidas=measured, otras=extra, mm_por_unidad=float(factor),
                grupos_invisibles=hidden, giro_grados=dict(guinada=math.degrees(math.atan2(lateral[2], lateral[0])),
                                                          cabeceo=math.degrees(math.asin(forward[1])) + math.degrees(angle)))


def comparison(c, a):
    """Mesh dimension against published figure, row by row. A row over its declared limit fails the body."""
    published = {**c['dimensiones_publicadas_mm'], **c['derivadas_mm']}
    limits = c['escalado']['limites_pct']
    rows = []
    for key, value in a['medidas'].items():
        percent = 100 * (value / published[key] - 1)
        limit = None if key == 'largo' else limits[key]
        rows.append(dict(cota=key, publicada_mm=published[key], malla_mm=round(value, 1), diferencia_pct=round(percent, 2),
                         limite_pct=limit, conforme=None if limit is None else bool(abs(percent) <= limit)))
    failed = [r['cota'] for r in rows if r['conforme'] is False]
    if failed:
        raise ValueError('Carrocería: la malla se aparta de lo publicado más de lo admitido: ' + ', '.join(failed))
    return rows


def surface_voxels(vertices, faces, origin, pitch, shape):
    """Voxels the surface touches and the centroid of the samples in each: triangles sampled no coarser than half a voxel."""
    t = vertices[faces]
    edge = np.linalg.norm(t - np.roll(t, 1, axis=1), axis=2).max(axis=1)
    steps = np.maximum(1, np.ceil(2 * edge / pitch).astype(int))
    index, samples = [], []
    for k in np.unique(steps):
        i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1), indexing='ij')
        keep = i + j <= k
        weights = np.stack([i[keep], j[keep], k - i[keep] - j[keep]], axis=1) / k
        chosen = t[steps == k]
        block = max(1, CHUNK // len(weights))
        for start in range(0, len(chosen), block):
            p = np.einsum('mc,tcd->tmd', weights, chosen[start:start + block]).reshape(-1, 3)
            index.append(np.ravel_multi_index(tuple(np.floor((p - origin) / pitch).astype(int).T), shape))
            samples.append(p)
    index, samples = np.concatenate(index), np.concatenate(samples)
    order = np.argsort(index, kind='stable')
    voxel, start, count = np.unique(index[order], return_index=True, return_counts=True)
    grid = np.zeros(shape, bool)
    grid.ravel()[voxel] = True
    return grid, voxel, np.add.reduceat(samples[order], start) / count[:, None]


def enclosed(surface):
    """Voxels the surface hides from outside along the six axis directions: cabin, engine bay, wheels. Not the air under the wing."""
    inside = np.ones_like(surface)
    for axis in range(3):
        inside &= np.logical_or.accumulate(surface, axis=axis)
        inside &= np.flip(np.logical_or.accumulate(np.flip(surface, axis), axis=axis), axis)
    return inside


def solid(c, a, scale=None, pitch=None):
    """One closed solid in miniature mm from the aligned mesh, in its own frame, with flat tyre patches on Z = 0."""
    import manifold3d
    from scipy import ndimage
    s = c['solido']
    factor = 1 / (scale or c['escala_nominal'])
    pitch = pitch or s['paso_mm']
    edge = s['arista_mm'] * pitch / s['paso_mm']
    v = a['vertices'] * factor  # real mm -> miniature mm, exactly once
    margin = 4
    origin = np.floor(v.min(axis=0) / pitch) * pitch - margin * pitch  # Z = 0 stays on a voxel face
    shape = tuple(np.ceil((v.max(axis=0) - origin) / pitch).astype(int) + margin)
    surface, voxel, centroid = surface_voxels(v, a['faces'], origin, pitch, shape)
    cross, cube = ndimage.generate_binary_structure(3, 1), ndimage.generate_binary_structure(3, 3)
    # Close panel gaps of up to two voxels and one-voxel tunnels left by rays through seams, then inner voids.
    full = ndimage.binary_fill_holes(ndimage.binary_closing(enclosed(surface), cube))
    labels, count = ndimage.label(full)
    volume = np.bincount(labels.ravel())[1:]
    discarded = float(1 - volume.max() / volume.sum())
    full = labels == 1 + volume.argmax()
    # Sheets one or two voxels thick would tear at the surface extraction: thicken those, and only those.
    thin = ndimage.binary_dilation(full & ~ndimage.binary_opening(full, cross), cross)
    full |= thin
    # A voxel holds the surface anywhere inside it, so whole voxels are half a voxel fat and terraced. Give each
    # skin voxel the fraction the surface leaves inside: plane through its samples, normal from the blurred solid.
    skin = voxel[(full & ~thin & ndimage.binary_dilation(~full, cross)).ravel()[voxel]]
    centroid = centroid[np.searchsorted(voxel, skin)]
    blurred = ndimage.gaussian_filter(full.astype(np.float32), 1.5)
    i, j, k = np.unravel_index(skin, shape)
    normal = -np.stack([blurred[i + 1, j, k] - blurred[i - 1, j, k], blurred[i, j + 1, k] - blurred[i, j - 1, k],
                        blurred[i, j, k + 1] - blurred[i, j, k - 1]], axis=1)
    normal /= np.maximum(np.linalg.norm(normal, axis=1), 1e-9)[:, None]
    depth = np.einsum('nd,nd->n', origin + (np.stack([i, j, k], axis=1) + .5) * pitch - centroid, normal)
    occupancy = full.astype(np.float32)
    occupancy.ravel()[skin] = np.clip(.5 - depth / pitch, 0, 1)
    field = ndimage.gaussian_filter(occupancy, s['suavizado_pasos']) - .5  # positive inside
    flat, (nx, ny, nz) = memoryview(np.ascontiguousarray(field).ravel()), shape
    ox, oy, oz = origin + pitch / 2
    limit = (nx - 1.001, ny - 1.001, nz - 1.001)

    def sample(x, y, z):
        x, y, z = (x - ox) / pitch, (y - oy) / pitch, (z - oz) / pitch
        x, y, z = min(max(x, 0), limit[0]), min(max(y, 0), limit[1]), min(max(z, 0), limit[2])
        i, j, k = int(x), int(y), int(z)
        x, y, z = x - i, y - j, z - k
        n = (i * ny + j) * nz + k
        low = (flat[n] * (1 - z) + flat[n + 1] * z) * (1 - y) + (flat[n + nz] * (1 - z) + flat[n + nz + 1] * z) * y
        n += ny * nz
        high = (flat[n] * (1 - z) + flat[n + 1] * z) * (1 - y) + (flat[n + nz] * (1 - z) + flat[n + nz + 1] * z) * y
        return low * (1 - x) + high * x

    bounds = [*(origin + pitch), *(origin + (np.array(shape) - 1) * pitch)]
    body = manifold3d.Manifold.level_set(sample, bounds, edge).simplify(s['simplificacion_mm'])
    body = body.translate([0, 0, -s['aplastamiento_neumatico_real_mm']['valor'] * factor]).trim_by_plane([0, 0, 1], 0)
    pieces = sorted(body.decompose(), key=lambda piece: piece.volume())
    discarded += (1 - discarded) * (1 - pieces[-1].volume() / body.volume())
    if discarded > s['descarte_maximo_fraccion']:
        raise ValueError('Carrocería: el sólido pierde más material suelto de lo admitido')
    raw = pieces[-1].to_mesh()
    vertices, faces = np.array(raw.vert_properties, float)[:, :3], np.array(raw.tri_verts)
    # Where two sheets meet on one point the solid is manifold by index only. Pull each copy of such a point a hair
    # into its own sheet, so the solid is still closed once an STL has merged equal positions.
    _, inverse, copies = np.unique(vertices, axis=0, return_inverse=True, return_counts=True)
    pinched = copies[inverse.ravel()] > 1
    ring, uses = np.zeros_like(vertices), np.zeros(len(vertices))
    for here, there in ((0, 1), (1, 2), (2, 0)):
        touching = pinched[faces[:, here]]
        np.add.at(ring, faces[touching, here], vertices[faces[touching, there]])
        np.add.at(uses, faces[touching, here], 1)
    pull = ring[pinched] / uses[pinched, None] - vertices[pinched]
    vertices[pinched] += SEPARATION * pull / np.maximum(np.linalg.norm(pull, axis=1), 1e-12)[:, None]
    mesh = trimesh.Trimesh(vertices=vertices.astype(np.float32).astype(float), faces=faces)  # as an STL will hold it
    if not mesh.is_volume or len(mesh.split(only_watertight=False)) != 1:
        raise ValueError('Carrocería de malla no cerrada o en varias piezas')
    return mesh, dict(paso_mm=pitch, voxeles=list(map(int, shape)), fraccion_descartada=discarded,
                      piezas_sueltas_descartadas=int(count) - 1 + len(pieces) - 1, puntos_de_contacto_separados=int(pinched.sum()))


def checked_solid(c, a, mesh, scale=None, pitch=None):
    """Envelope of the solid against the aligned mesh it came from, in miniature mm."""
    s = c['solido']
    factor = 1 / (scale or c['escala_nominal'])
    tolerance = s['tolerancia_envolvente_mm'] * (pitch or s['paso_mm']) / s['paso_mm']
    v = a['vertices'][np.unique(a['faces'])] * factor
    target = np.array([v.min(axis=0), v.max(axis=0)])
    target[:, 2] -= s['aplastamiento_neumatico_real_mm']['valor'] * factor
    target[0, 2] = 0
    error = mesh.bounds - target
    if np.abs(error).max() > tolerance:
        raise ValueError('Carrocería: el sólido no reproduce la envolvente de la malla')
    return dict(limites_malla_mm=target.round(3).tolist(), limites_solido_mm=mesh.bounds.round(3).tolist(),
                error_maximo_mm=float(np.abs(error).max()), tolerancia_mm=tolerance, caras=len(mesh.faces),
                volumen_mm3=float(mesh.volume))


def car_mesh(c, position, scale=None, root=ROOT, pitch=None):
    """One closed solid in CAD mm: nose at position X, axle midplane on position Y, tyre patches on position Z."""
    a = aligned(c, root)
    comparison(c, a)
    mesh, _ = solid(c, a, scale, pitch)
    checked_solid(c, a, mesh, scale, pitch)
    mesh.apply_translation(np.array(position, float) - [mesh.bounds[0][0], 0, 0])
    return mesh


def outline(c, a, scale=None, stations=240):
    """Side and plan silhouettes of the aligned mesh in miniature mm, for drawings."""
    factor = 1 / (scale or c['escala_nominal'])
    body = np.unique(np.concatenate([f for g, f in a['grupos'].items() if g not in c['malla']['espejos']]))
    v = a['vertices'][body] * factor
    edges = np.linspace(0, v[:, 0].max(), stations + 1)
    slot = np.clip(np.digitize(v[:, 0], edges) - 1, 0, stations - 1)
    rows = [[float((edges[i] + edges[i + 1]) / 2), float(v[slot == i, 2].max()), float(v[slot == i, 2].min()),
             float(np.abs(v[slot == i, 1]).max())] for i in range(stations) if np.any(slot == i)]
    return dict(unidades='mm de miniatura', escala=scale or c['escala_nominal'], columnas=['x', 'techo_z', 'bajos_z', 'semiancho'],
                filas=np.round(rows, 2).tolist(), clasificacion=c['clasificacion'])


def report(c, a, mesh, voxels, scale=None):
    return dict(id=c['id'], clasificacion=c['clasificacion'], malla=dict(ruta=c['malla']['ruta'], sha256=c['malla']['sha256']),
                mm_reales_por_unidad_de_malla=a['mm_por_unidad'], giro_corregido_grados=a['giro_grados'],
                grupos_invisibles_excluidos=a['grupos_invisibles'], grupos_usados=len(a['grupos']), triangulos=len(a['faces']),
                comparacion_con_lo_publicado=comparison(c, a),
                otras_cotas_de_la_malla_mm=dict(clasificacion='resultado_calculado sobre la malla; ninguna fuente las publica',
                                                **{k: round(v, 1) for k, v in a['otras'].items()}),
                solido=dict(**voxels, **checked_solid(c, a, mesh, scale, voxels['paso_mm'])),
                validacion_fisica=False, miniatura_medida=False)


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    c = resolve()
    a = aligned(c)
    mesh, voxels = solid(c, a)
    (out / 'informe.json').write_text(json.dumps(report(c, a, mesh, voxels), ensure_ascii=False, indent=2) + '\n')
    (out / 'silueta.json').write_text(json.dumps(outline(c, a), ensure_ascii=False) + '\n')
    mesh.export(out / 'huracan-performante-1-18.stl')


if __name__ == '__main__':
    main(sys.argv[1])
