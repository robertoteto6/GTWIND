"""C3-P11: housing of the solderless Q8 harness in the dry control box of M12.

Coordinates are those of caja_control_seca.stl, in mm. The M12 meshes stay immutable: the candidate box
is that mesh with its C3-E1 internals removed, and the only new solid is one perforated plate used twice.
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
CATALOGO = 'outputs/c3-entrada-boquillas-20261007/catalogo.json'
M12 = 'outputs/c3-entrada-boquillas-20261007/3d/'
OUTPUT = 'outputs/alojamiento-modular-p11-20261014'
ZIP = 'alojamiento-modular-c3-p11.zip'
GUIA = 'docs/56-alojamiento-modular-c3-p11.md'
PIEZAS = ('caja_control_seca', 'tapa_control', 'registro_caja')
FUENTES = (Q8, CATALOGO) + tuple(M12 + n + '.stl' for n in PIEZAS)
PROPIAS = (CONFIG, GUIA, 'cad/alojamiento_modular_p11.py', 'cad/proyecto.py', 'tests/alojamiento_p11_test.py')
APROBACIONES = (ZIP, 'manifest.json', 'verificacion-flujo.json', 'verificacion-p11.json', 'verificacion-fallos.json',
                'verificacion-reproduccion.json', 'caja_control_modular.stl', 'placa_bandeja.step', 'placa_bandeja.stl',
                'plano-alojamiento.svg')
COMPARADOS = ('analisis-alojamiento.json', 'plano-alojamiento.svg', 'verificacion-p11.json')
NX, NY, NZ, DZ = 130, 122, 350, .2  # 1 mm cells over the box plan, 0.2 mm layers up to z = 70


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
    for j in range(NY):
        dx, dy = xs[None, :] - a[:, 0:1], (j + .5 + 2e-4) - a[:, 1:2]
        u = (dx * v1[:, 1:2] - v1[:, 0:1] * dy) / dn
        w = (v0[:, 0:1] * dy - dx * v0[:, 1:2]) / dn
        hit = ok[:, None] & (u >= 0) & (w >= 0) & (u + w <= 1)
        z = a[:, 2:3] + u * (b[:, 2:3] - a[:, 2:3]) + w * (c[:, 2:3] - a[:, 2:3])
        for i in np.nonzero(hit.any(0))[0]:
            zi = np.sort(z[hit[:, i], i])
            for k in range(0, len(zi) - 1, 2):
                out[j, i] |= (levels > zi[k]) & (levels < zi[k + 1])
    return out


def block(x0, y0, x1, y1, z0=0, z1=NZ * DZ):
    """Index slices of the cells whose centres fall in a box."""
    cells = lambda lo, hi: slice(max(int(np.ceil(lo - .5)), 0), int(np.floor(hi - .5)) + 1)
    return cells(y0, y1), cells(x0, x1), slice(max(int(np.ceil(z0 / DZ - .5)), 0), int(np.floor(z1 / DZ - .5)) + 1)


def plate(c):
    """The one new solid: a perforated plate, identical for both levels."""
    p = c['placas']
    (x0, x1), (y0, y1), t, grid = p['contorno_mm']['x'], p['contorno_mm']['y'], p['espesor_mm'], p['rejilla']
    solid = cq.Workplane('XY').box(x1 - x0, y1 - y0, t, centered=False).translate((x0, y0, 0))
    for a, b, d, e in p['muescas_mm']:
        solid = solid.cut(cq.Workplane('XY').box(d - a, e - b, t, centered=False).translate((a, b, 0)))
    columns = [tuple(q) for q in p['columnas']['posiciones_mm']]
    radius, land = grid['taladro_mm'] / 2, 2.0
    holes = []
    for x in np.arange(x0 + grid['margen_mm'], x1 - grid['margen_mm'] + 1e-9, grid['paso_mm']):
        for y in np.arange(y0 + grid['margen_mm'], y1 - grid['margen_mm'] + 1e-9, grid['paso_mm']):
            near_notch = any(a - radius - land < x < d + radius + land and b - radius - land < y < e + radius + land
                             for a, b, d, e in p['muescas_mm'])
            near_column = any(np.hypot(x - q[0], y - q[1]) < 2 * radius + land for q in columns)
            if not near_notch and not near_column:
                holes.append((float(x), float(y)))
    solid = solid.cut(cq.Workplane('XY').pushPoints(holes + columns).circle(radius).extrude(t))
    return solid, holes


def geometry(c, out):
    """Derived box mesh and plate solid, exported; returns everything the analysis needs."""
    box = c['caja']
    case = trimesh.load(ROOT / M12 / (box['pieza'] + '.stl'))
    cut = box['vaciado_mm']
    void = trimesh.creation.box(extents=[cut[k][1] - cut[k][0] for k in 'xyz'])
    void.apply_translation([(cut[k][0] + cut[k][1]) / 2 for k in 'xyz'])
    clean = trimesh.boolean.difference([case, void], engine='manifold')
    clean.export(out / 'caja_control_modular.stl')
    solid, holes = plate(c)
    cq.exporters.export(solid, str(out / 'placa_bandeja.step'))
    cq.exporters.export(solid, str(out / 'placa_bandeja.stl'), tolerance=.01, angularTolerance=.05)
    lid = trimesh.load(ROOT / M12 / (box['tapa'] + '.stl'))
    lid.apply_translation(box['tapa_a_local_mm'])
    hatch = trimesh.load(ROOT / M12 / (box['registro'] + '.stl'))
    hatch.apply_translation(box['registro_a_local_mm'])
    return dict(case=case, clean=clean, lid=lid, hatch=hatch, solid=solid, holes=holes,
                reloaded=cq.importers.importStep(str(out / 'placa_bandeja.step')),
                plate_mesh=trimesh.load(out / 'placa_bandeja.stl'))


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
    return plates, slots


def analyze(c, q8, catalog, g):
    """Every check of the housing on the 1 mm / 0.2 mm occupancy of box, lid, plates and slots."""
    fails, findings = [], []

    def need(ok, key):
        if not ok and key not in fails:
            fails.append(key)

    box, p = c['caja'], c['placas']
    need(c['resolucion']['planta_mm'] == 1.0 and c['resolucion']['altura_mm'] == DZ and c['resolucion']['holgura_de_huecos_mm'] >= 1.0, 'resolucion.declarada')
    original, clean = voxels(g['case']), voxels(g['clean'])
    cover = voxels(g['lid']) | voxels(g['hatch'])
    cut, cavity = box['vaciado_mm'], box['cavidad_mm']
    inside = block(cut['x'][0], cut['y'][0], cut['x'][1], cut['y'][1], cut['z'][0], cut['z'][1])

    # Derived box: empty where it was cut, the same mesh everywhere else, still closed.
    kept = np.ones(original.shape, bool)
    kept[inside] = False
    need(not clean[inside].any(), 'caja.vaciado_completo')
    need(np.array_equal(original[kept], clean[kept]), 'caja.exterior_y_resaltes_de_tapa_intactos')
    need(g['clean'].is_watertight and np.allclose(g['clean'].bounds, g['case'].bounds), 'caja.malla_cerrada_con_la_misma_envolvente')
    removed = g['case'].volume - g['clean'].volume
    need(removed > 0 and abs(removed - original[inside].sum() * DZ) < .03 * removed, 'caja.volumen_retirado_coherente')
    anchors = [f for f in catalog['fijaciones'] if f['grupo'] in ('caja_a_base', 'tapa_a_caja')]
    world = np.array([112, 3.2, 3])
    for f in anchors:
        x, y, z = np.array(f['tuerca_inicio_mm']) - world
        need(not (cut['x'][0] < x < cut['x'][1] and cut['y'][0] < y < cut['y'][1] and cut['z'][0] < z < cut['z'][1]),
             'caja.fijacion_fuera_del_vaciado.' + f['id'])
    need(len(anchors) == 8 and all(n + '.stl' in {q['archivo'] for q in catalog['piezas']} for n in box['piezas_m12_que_no_se_montan']),
         'caja.fijaciones_y_piezas_en_el_catalogo')
    under = block(cavity['x'][0] + 2, cavity['y'][0] + 2, cavity['x'][1] - 2, cavity['y'][1] - 2)
    covered = cover[under[0], under[1], int(cavity['z'][1] / DZ):].any(2)
    # Lid and hatch close the cavity at its nominal ceiling, apart from the fit gap around the hatch.
    need(covered.mean() > .97 and not cover[under[0], under[1], :int(cut['z'][1] / DZ)].any(), 'caja.techo_de_la_cavidad_medido')
    hanging = cover[under[0], under[1], :int(cavity['z'][1] / DZ)].any(2)
    lowest = float((np.argmax(cover[under[0], under[1]], 2)[hanging].min() + 0) * DZ) if hanging.any() else float(cavity['z'][1])

    # Plate: valid solid, the same after STEP, and it goes down from the top to its seat on both levels.
    (x0, x1), (y0, y1), t = p['contorno_mm']['x'], p['contorno_mm']['y'], p['espesor_mm']
    area = (x1 - x0) * (y1 - y0) - sum((d - a) * (e - b) for a, b, d, e in p['muescas_mm'])
    bores = len(g['holes']) + len(p['columnas']['posiciones_mm'])
    volume = (area - bores * np.pi * (p['rejilla']['taladro_mm'] / 2) ** 2) * t
    solid = g['solid'].val()
    need(solid.isValid() and abs(solid.Volume() - volume) < 1e-6 * volume, 'placa.solido_valido_con_su_volumen')
    need(abs(g['reloaded'].val().Volume() - volume) < 1e-6 * volume, 'placa.step_recargado')
    need(g['plate_mesh'].is_watertight and abs(g['plate_mesh'].volume - volume) < .002 * volume, 'placa.stl_cerrado')
    plates, slots = levels(c, q8)
    gap = p['holgura_paredes_mm']
    footprint = np.zeros((NY, NX), bool)
    fy, fx, _ = block(x0, y0, x1, y1)
    footprint[fy, fx] = True
    for a, b, d, e in p['muescas_mm']:
        ny, nx, _ = block(a, b, d, e)
        footprint[ny, nx] = False
    grown = footprint.copy()
    reach = int(round(gap))
    for sy in range(-reach, reach + 1):
        for sx in range(-reach, reach + 1):
            grown |= np.roll(np.roll(footprint, sy, 0), sx, 1)
    seat = {}
    for level, (z0, z1) in plates.items():
        k0 = block(0, 0, 1, 1, z0, z1)[2].start
        # Nothing of the box above the seat within the plate outline grown by the wall clearance.
        need(not clean[grown, k0:].any(), 'placa.%s.baja_desde_arriba_con_holgura' % level)
        seat[level] = k0
    need(abs(plates['inferior'][0] - cavity['z'][0]) < 1e-9, 'placa.inferior.apoya_en_el_suelo')
    need(original[footprint, seat['inferior'] - 1].mean() > .95, 'placa.inferior.suelo_bajo_la_placa')
    for x, y in p['columnas']['posiciones_mm']:
        ring = [(x + 3.2 * np.cos(v), y + 3.2 * np.sin(v)) for v in np.linspace(0, 2 * np.pi, 12, endpoint=False)]
        need(all(x0 < u < x1 and y0 < v < y1 and footprint[int(v), int(u)] for u, v in ring), 'placa.columna_con_material_alrededor.%s_%s' % (x, y))

    # Slots: on the plate, apart from each other and from the columns, under the next plate or the lid.
    occupied = clean.copy()
    plate_cells = voxels(g['plate_mesh'])
    for level, (z0, z1) in plates.items():
        shift = int(round(z0 / DZ))
        seated = np.zeros_like(plate_cells)
        seated[:, :, shift:] = plate_cells[:, :, :NZ - shift]
        need(not (seated & clean).any(), 'placa.%s.sin_interferencia' % level)
        # The same plate in the box as M12 leaves it: what its C3-E1 internals would take from it.
        clash = (seated & original).sum() * DZ
        if clash > 0:
            findings.append(dict(placa=level, choca_con_la_caja_sin_vaciar_mm3=round(float(clash), 1)))
        occupied |= seated
    limits = {m['id']: m for m in q8['modulos'] if m.get('medidas_maximas_mm')}
    need(set(slots) == set(limits), 'huecos.uno_por_modulo_con_medida_maxima')
    need(set(c['sin_hueco']) | set(slots) == {m['id'] for m in q8['modulos']}, 'huecos.todos_los_modulos_de_q8_situados')
    bodies = {h['id']: h for h in c['huecos']}
    for name, h in bodies.items():
        s, (a, b, d, e) = slots[name], h['cuerpo_mm']
        limit = s['medida_maxima_q8_mm']
        if not limit:
            continue
        top = s['base_z_mm'] + limit[2]
        need(s['planta_mm'] == limit[:2], 'hueco.%s.planta_igual_a_la_medida_maxima' % name)
        need(limit[2] <= s['altura_disponible_mm'] + 1e-9, 'hueco.%s.altura' % name)
        need(x0 <= a and d <= x1 and y0 <= b and e <= y1 and footprint[block(a, b, d, e)[:2]].all(), 'hueco.%s.sobre_la_placa' % name)
        # Grown by the clearance plus half a cell: cells are sampled at their centres, so anything
        # closer than the clearance is then seen whatever its position within a cell.
        grow = c['resolucion']['holgura_de_huecos_mm'] + c['resolucion']['planta_mm'] / 2
        cells = block(a - grow, b - grow, d + grow, e + grow, s['base_z_mm'], top)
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

    # Cable way out: the service window M12 already has in the +x wall, and the aisle beside the plates.
    exit_ = c['salida_de_cables']
    window = block(cavity['x'][1], exit_['ventana_mm']['y'][0], cavity['x'][1] + 3, exit_['ventana_mm']['y'][1], *exit_['ventana_mm']['z'])
    aisle = block(exit_['pasillo_mm']['x'][0], cavity['y'][0] + 14, exit_['pasillo_mm']['x'][1], cavity['y'][1] - 14, cavity['z'][0], cut['z'][1])
    need(clean[window].mean() < .02, 'cables.ventana_de_servicio_abierta')
    need(not occupied[aisle].any() and exit_['pasillo_mm']['x'][0] >= x1, 'cables.pasillo_libre_junto_a_las_placas')
    for zone in c['zonas_de_empalmes']:
        a, b, d, e = zone['zona_mm']
        need(not any(o['nivel'] == zone['nivel'] and a < o['cuerpo_mm'][2] and o['cuerpo_mm'][0] < d and b < o['cuerpo_mm'][3] and o['cuerpo_mm'][1] < e
                     for o in bodies.values()), 'zona.%s.sin_huecos_dentro' % zone['id'])

    def r(x):
        return round(float(x), 2)

    return dict(
        revision='C3-P11', resultado='superado' if not fails else 'fallido', criterios_no_cumplidos=fails,
        alcance='Ocupación de mallas M12 y de un sólido nuevo en celdas de 1 mm y capas de 0,2 mm; medidas de módulos supuestas, sin piezas reales',
        cavidad_mm=dict(x=cavity['x'], y=cavity['y'], z=cavity['z'], planta=[cavity['x'][1] - cavity['x'][0], cavity['y'][1] - cavity['y'][0]],
                        altura=cavity['z'][1] - cavity['z'][0], resaltes_bajo_la_tapa_hasta_z=r(lowest), celdas_bajo_resaltes=int(hanging.sum())),
        caja=dict(volumen_retirado_cm3=r(removed / 1000), volumen_original_cm3=r(g['case'].volume / 1000), exterior_identico=not fails or 'caja.exterior_y_resaltes_de_tapa_intactos' not in fails,
                  piezas_m12_que_no_se_montan=box['piezas_m12_que_no_se_montan'], malla_derivada=True, solido_parametrico=False),
        placa=dict(cantidad=2, contorno_mm=[x1 - x0, y1 - y0, t], taladros_de_rejilla=len(g['holes']), taladros_de_columna=len(p['columnas']['posiciones_mm']),
                   volumen_cm3=r(volume / 1000), holgura_a_paredes_mm=gap),
        niveles_z_mm={k: [r(v[0]), r(v[1])] for k, v in plates.items()},
        huecos={k: dict(nivel=s['nivel'], planta_mm=s['planta_mm'], base_z_mm=r(s['base_z_mm']), altura_disponible_mm=r(s['altura_disponible_mm']),
                        altura_maxima_q8_mm=s['medida_maxima_q8_mm'][2] if s['medida_maxima_q8_mm'] else None,
                        margen_de_altura_mm=r(s['altura_disponible_mm'] - s['medida_maxima_q8_mm'][2]) if s['medida_maxima_q8_mm'] else None)
                for k, s in slots.items()},
        hallazgo_caja_sin_vaciar=findings,
        sin_hueco=c['sin_hueco'], zonas={z['id']: z['zona_mm'] for z in c['zonas_de_empalmes']},
        pendientes=['Medidas reales de cada módulo, sobre todo la altura del adaptador con el Nano y la del módulo de relés',
                    'Posición de los taladros de cada módulo: la rejilla es genérica',
                    'Entrada de 12 V y potenciómetro sin sitio en la base, como en C3-E1',
                    'La caja derivada es una malla; su sólido paramétrico queda para la migración de la caja',
                    'Recorridos de cables fuera de la caja y mantenimiento con el arnés puesto'],
        sustituye_montaje=False, fabricacion_liberada=False, niebla='OFF', ensayos_fisicos=0)


def drawing(c, a, g):
    """Plan of both levels at 4 px/mm, from the same numbers the analysis used."""
    s, pad, p, cav = 4, 30, c['placas'], c['caja']['cavidad_mm']
    width = cav['x'][1] - cav['x'][0] + 14
    top = voxels(g['clean'])[:, :, int(50 / DZ):].any(2)
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" font-family="Helvetica, Arial, sans-serif">' % (2 * (width * s + pad) + pad, 122 * s + 110),
           '<rect width="100%" height="100%" fill="#ffffff"/>',
           '<text x="30" y="30" font-size="18" font-weight="bold" fill="#111">GTWIND · C3-P11 · alojamiento del arnés Q8 en la caja seca (planta, mm locales de la caja)</text>']
    for n, level in enumerate(('inferior', 'superior')):
        ox = pad + n * (width * s + pad)

        def X(x):
            return ox + (x - cav['x'][0] + 2) * s

        def Y(y):
            return 60 + (122 - y) * s

        def rect(a, b, d, e, style):
            return '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" %s/>' % (X(a), Y(e), (d - a) * s, (e - b) * s, style)

        z = a['niveles_z_mm'][level]
        out.append('<text x="%d" y="54" font-size="14" font-weight="bold" fill="#111">Nivel %s · placa de z %s a %s</text>' % (ox, level, z[0], z[1]))
        out.append(rect(cav['x'][0] - 3, 0, cav['x'][1] + 3, 122, 'fill="#cfd8dc"'))
        out.append(rect(cav['x'][0], cav['y'][0], cav['x'][1], cav['y'][1], 'fill="#ffffff"'))
        for j, i in zip(*np.nonzero(top[cav['y'][0]:cav['y'][1], cav['x'][0]:cav['x'][1]])):
            out.append(rect(cav['x'][0] + i, cav['y'][0] + j, cav['x'][0] + i + 1, cav['y'][0] + j + 1, 'fill="#90a4ae"'))
        w = c['salida_de_cables']['ventana_mm']
        out.append(rect(cav['x'][1], w['y'][0], cav['x'][1] + 3, w['y'][1], 'fill="#ffffff" stroke="#e67e00" stroke-dasharray="4 3"'))
        (x0, x1), (y0, y1) = p['contorno_mm']['x'], p['contorno_mm']['y']
        out.append(rect(x0, y0, x1, y1, 'fill="#f1f8e9" stroke="#558b2f" stroke-width="1.5"'))
        for q in p['muescas_mm']:
            out.append(rect(*q, 'fill="#ffffff" stroke="#558b2f" stroke-width="1"'))
        out += ['<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#c5e1a5"/>' % (X(x), Y(y), p['rejilla']['taladro_mm'] / 2 * s) for x, y in g['holes']]
        for zone in c['zonas_de_empalmes']:
            if zone['nivel'] == level:
                out.append(rect(*zone['zona_mm'], 'fill="#fff3e0" fill-opacity="0.8" stroke="#e67e00" stroke-dasharray="5 3"'))
                out.append('<text x="%.1f" y="%.1f" font-size="11" fill="#e65100">%s</text>'
                           % (X(zone['zona_mm'][0]) + 6, Y(zone['zona_mm'][3]) + 16, 'USB' if zone['id'] == 'usb' else 'Empalmes'))
        for h in c['huecos']:
            if h['nivel'] != level:
                continue
            for q in h['cables_mm']:
                out.append(rect(*q, 'fill="#e3f2fd" stroke="#1565c0" stroke-dasharray="3 3" stroke-width="0.8"'))
            aa, b, d, e = h['cuerpo_mm']
            slot = a['huecos'][h['id']]
            out.append(rect(aa, b, d, e, 'fill="#bbdefb" stroke="#0d47a1" stroke-width="1.5"'))
            vertical = (d - aa) < 30
            cx, cy = (X(aa) + X(d)) / 2, (Y(b) + Y(e)) / 2
            turn = ' transform="rotate(-90 %.1f %.1f)"' % (cx, cy) if vertical else ''
            out.append('<text x="%.1f" y="%.1f" font-size="13" font-weight="bold" text-anchor="middle" fill="#0d47a1"%s>%s</text>' % (cx, cy - 2, turn, h['id']))
            out.append('<text x="%.1f" y="%.1f" font-size="10.5" text-anchor="middle" fill="#0d47a1"%s>máx. %g × %g × %g</text>'
                       % (cx, cy + 12, turn, slot['planta_mm'][0], slot['planta_mm'][1], slot['altura_maxima_q8_mm']))
        out += ['<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#6d4c41"/>' % (X(x), Y(y), p['columnas']['exterior_mm'] / 2 * s) for x, y in p['columnas']['posiciones_mm']]
    y = 60 + 122 * s + 22
    legend = [('#bbdefb', 'Hueco reservado a un módulo (medida máxima de compra)'), ('#e3f2fd', 'Margen para cables'), ('#fff3e0', 'Zona de empalmes o del USB'),
              ('#6d4c41', 'Columna de separadores M3'), ('#90a4ae', 'Resaltes de la tapa'), ('#f1f8e9', 'Placa perforada')]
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
        if not all((work / OUTPUT / n).is_file() for n in ('caja_control_modular.stl', 'placa_bandeja.step', 'placa_bandeja.stl')):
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
        print('P11: vaciando la caja de M12, generando la placa y midiendo la ocupación…', flush=True)
        g = geometry(c, out)
        a = analyze(c, read(ROOT / Q8), read(ROOT / CATALOGO), g)
        dump(out / 'analisis-alojamiento.json', a)
        if a['criterios_no_cumplidos']:
            raise ValueError('analisis fallido: ' + ', '.join(a['criterios_no_cumplidos'][:6]))
        (out / 'plano-alojamiento.svg').write_text(drawing(c, a, g))
        (out / 'LEEME.md').write_text((ROOT / GUIA).read_text())
        execute([sys.executable, 'tests/alojamiento_p11_test.py'], out, 'pruebas')
        result = dict(revision='C3-P11', resultado='superado',
                      alcance='Caja derivada de la malla M12, una placa paramétrica y huecos comprobados por ocupación; sin piezas reales',
                      huecos=len(a['huecos']), margen_minimo_de_altura_mm=min(h['margen_de_altura_mm'] for h in a['huecos'].values()),
                      placas=2, taladros_por_placa=a['placa']['taladros_de_rejilla'] + a['placa']['taladros_de_columna'],
                      piezas_m12_modificadas=1, piezas_m12_que_no_se_montan=2, fuentes_y_registros_preservados=True,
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
