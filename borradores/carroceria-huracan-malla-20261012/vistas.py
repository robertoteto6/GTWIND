"""Shaded views of the 1:18 solid with the assumed A6 car of A12–A14 drawn over it. Drawing only, miniature mm."""
import json
import sys
from pathlib import Path

import matplotlib
import numpy as np
import trimesh

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PIXELS_PER_MM = 5
SAMPLES = 12_000_000


def view(points, normals, rotation):
    """Orthographic depth-buffered image: screen x right, y up, viewer on +z."""
    p, n = points @ rotation.T, normals @ rotation.T
    light = np.array([.35, .5, .8]) / np.linalg.norm([.35, .5, .8])
    low = p[:, :2].min(axis=0)
    pixel = np.floor((p[:, :2] - low) * PIXELS_PER_MM).astype(int)
    image = np.ones(pixel.max(axis=0)[::-1] + 1)
    order = np.argsort(p[:, 2])  # nearest written last
    image[pixel[order, 1], pixel[order, 0]] = .15 + .8 * np.clip(n[order] @ light, 0, 1)
    high = low + np.array(image.shape[::-1]) / PIXELS_PER_MM
    return image, [low[0], high[0], low[1], high[1]]


def main():
    mesh = trimesh.load_mesh(HERE / 'huracan-performante-1-18.stl')
    report = json.loads((HERE / 'informe.json').read_text())
    points, face = trimesh.sample.sample_surface(mesh, SAMPLES, seed=1)
    normals = mesh.face_normals[face]
    profile = np.array(json.loads((ROOT / 'data/simulacion-humo-a6.json').read_text())['settings']['profile'])
    length, width, height = json.loads(
        (ROOT / 'data/miniatura-maisto-31391.json').read_text())['estimacion_historica']['dimensiones_mm']
    side = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]])  # viewer on -Y
    plan = np.eye(3)
    front = np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]]) @ np.diag([-1, -1, 1])  # viewer ahead of the nose
    a, e = np.radians(-35), np.radians(-62)
    quarter = (np.array([[1, 0, 0], [0, np.cos(e), -np.sin(e)], [0, np.sin(e), np.cos(e)]])
               @ np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]))
    fig, ax = plt.subplots(2, 2, figsize=(19, 11), gridspec_kw=dict(height_ratios=[1, 1.5]))
    for axis, rotation, title in ((ax[0, 0], side, 'Perfil'), (ax[1, 0], plan, 'Planta'), (ax[0, 1], front, 'Frente'),
                                  (ax[1, 1], quarter, 'Tres cuartos')):
        image, extent = view(points, normals, rotation)
        axis.imshow(image, cmap='gray', vmin=0, vmax=1, origin='lower', extent=extent)
        axis.set_title(title)
        axis.set_aspect('equal')
        if rotation is quarter:
            axis.axis('off')
        else:
            axis.set_xlabel('mm de miniatura')
    x = profile[:, 0] * length
    ax[0, 0].plot(np.r_[x, x[::-1], x[0]], np.r_[profile[:, 3], profile[::-1, 2], profile[0, 3]] * height, 'r--', lw=1.2,
                  label='coche supuesto A6 (A12–A14)')
    ax[1, 0].plot(np.r_[x, x[::-1], x[0]], np.r_[profile[:, 1], -profile[::-1, 1], profile[0, 1]] * width, 'r--', lw=1.2)
    ax[0, 0].legend(loc='upper left', fontsize=9)
    rows = {r['cota']: r for r in report['comparacion_con_lo_publicado']}
    fig.suptitle('Huracán Performante 1:18 — sólido reconstruido de la malla aportada, escalada al largo publicado. '
                 'No es una medición de la miniatura.\nMalla frente a ficha del fabricante: '
                 + ', '.join(f"{k.replace('_', ' ')} {rows[k]['diferencia_pct']:+.1f} %" for k in
                             ('batalla', 'ancho_con_espejos', 'ancho_sin_espejos', 'alto', 'via_delantera', 'via_trasera')),
                 fontsize=12)
    fig.tight_layout()
    fig.savefig(HERE / 'vistas.png', dpi=70)


if __name__ == '__main__':
    sys.exit(main())
