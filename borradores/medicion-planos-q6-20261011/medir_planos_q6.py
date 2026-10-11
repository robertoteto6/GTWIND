#!/usr/bin/env python3
"""Measure the narrowest copper neck that each terminal of the two Q6 inner planes depends on.

Read-only on electronica/c3-q6. Raster measurement of the fill that KiCad saved after the
native DRC; it is not a fabrication check. Run with .venv-cad (numpy, scipy).
"""
import hashlib
import json
from pathlib import Path
import re

import numpy as np
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
BOARD, PADS = 'electronica/c3-q6/gtwind-c3-q6.kicad_pcb', 'electronica/c3-q6/pads-redes.json'
PIXEL, CAP, LAND = .02, 2., .3  # mm: raster step, widest neck searched, via land radius
ORIGIN, SIZE = (100., 100.), (85., 30.)  # board corner in KiCad coordinates and outline, mm


def raster(points, width, height):
    """Even-odd scanline fill at pixel centres; the keyhole edges of a fractured fill cancel out."""
    mask, a, b = np.zeros((height, width), bool), points, np.roll(points, -1, axis=0)
    for row in range(height):
        y = ORIGIN[1] + (row + .5) * PIXEL
        hit = (a[:, 1] <= y) != (b[:, 1] <= y)
        xs = np.sort(a[hit, 0] + (y - a[hit, 1]) * (b[hit, 0] - a[hit, 0]) / (b[hit, 1] - a[hit, 1]))
        cols = np.clip(np.round((xs - ORIGIN[0]) / PIXEL - .5).astype(int), 0, width)
        for start, end in zip(cols[::2], cols[1::2]):
            mask[row, start:end] = True
    return mask


def neck(clearance, cell):
    """Widest corridor, twice the erosion radius, that still joins a cell to the main copper body."""
    low, high = 0., CAP / 2
    for _ in range(14):
        radius = (low + high) / 2
        labels, count = ndimage.label(clearance > radius)
        main = np.bincount(labels.ravel())[1:].argmax() + 1 if count else 0
        low, high = (radius, high) if main and labels[cell] == main else (low, radius)
    return 2 * low


def main():
    text = (ROOT / BOARD).read_text()
    pads = json.loads((ROOT / PADS).read_text())
    vias = [(float(x), float(y), net.lstrip('/')) for x, y, net in
            re.findall(r'\(via\s+\(at ([\d.]+) ([\d.]+)\).*?\(net "([^"]*)"\)', text, re.S)]
    plane_net = {layer: net.lstrip('/') for net, layer in
                 re.findall(r'\(zone\s+\(net "([^"]*)"\)\s+\(layer "([^"]+)"\)', text)}
    fills = re.findall(r'\(filled_polygon\s+\(layer "([^"]+)"\)\s+\(pts(.*?)\)\s*\)\s*\)', text, re.S)
    if len(fills) != 2 or set(plane_net) != {layer for layer, _ in fills}:
        raise SystemExit('Se esperaban dos planos rellenos, uno por capa interior')
    width, height, k = round(SIZE[0] / PIXEL), round(SIZE[1] / PIXEL), round(LAND / PIXEL)
    planes = []
    for layer, body in fills:
        net = plane_net[layer]
        points = np.array(re.findall(r'\(xy ([\d.-]+) ([\d.-]+)\)', body), float)
        mask = raster(points, width, height)
        clearance = ndimage.distance_transform_edt(mask) * PIXEL
        terminals = [('vía', x - ORIGIN[0], y - ORIGIN[1]) for x, y, n in vias if n == net]
        terminals += [(p['terminal'], *p['xy_mm']) for p in pads if p['through'] and p['net'] == net]
        rows = []
        for name, x, y in terminals:
            col, row = int(x / PIXEL), int(y / PIXEL)
            window = clearance[max(0, row - k):row + k + 1, max(0, col - k):col + k + 1]
            dr, dc = np.unravel_index(np.argmax(window), window.shape)  # best point inside its own land
            rows.append(dict(terminal=name, xy_mm=[round(x, 3), round(y, 3)],
                             cuello_mm=round(neck(clearance, (max(0, row - k) + dr, max(0, col - k) + dc)), 3)))
        rows.sort(key=lambda r: (r['cuello_mm'], r['xy_mm']))
        planes.append(dict(capa=layer, red=net, cobre_mm2=round(float(mask.sum()) * PIXEL ** 2, 1),
            vias=sum(r['terminal'] == 'vía' for r in rows),
            pads_pasantes_union_maciza=sorted(r['terminal'] for r in rows if r['terminal'] != 'vía'),
            cuello_minimo_mm=rows[0]['cuello_mm'], terminales_en_el_tope=sum(r['cuello_mm'] >= CAP - 2 * PIXEL for r in rows),
            mas_estrechos=rows[:5]))
    result = dict(revision='C3-Q6', naturaleza='Medición digital del relleno guardado; no acredita fabricabilidad',
        fuentes={name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in (BOARD, PADS)},
        metodo=dict(pixel_mm=PIXEL, tope_mm=CAP, radio_isla_via_mm=LAND,
            definicion='Corredor de cobre más ancho que aún une cada terminal con el cuerpo principal del plano'),
        placa_mm=list(SIZE), planos=planes, fabricacion_liberada=False)
    target = Path(__file__).with_name('resultado.json')
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    for plane in planes:
        print(plane['capa'], plane['red'], 'cuello mínimo', plane['cuello_minimo_mm'], 'mm;',
              plane['vias'], 'vías;', 'pasantes macizos', plane['pads_pasantes_union_maciza'])


if __name__ == '__main__':
    main()
