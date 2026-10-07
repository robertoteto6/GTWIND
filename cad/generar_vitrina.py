"""Complete modular C2 digital assembly. Millimetres in STL, metres in glTF.

All print pieces are independent solid meshes. Hardware, glass and component
envelopes are references. No CFD, slicing, manufacturing or flow test implied.
"""
import argparse
import json
import hashlib
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--config", type=Path, default=ROOT / "data/c2-vitrina-digital.json")
args = parser.parse_args()
C = json.loads(args.config.read_text())
OUT = ROOT / C["salida"]
(OUT / "3d").mkdir(parents=True, exist_ok=True)
L, W, H = C["exterior_mm"]
assert [L, W, H] == [660, 432, 260], "Review all interfaces before changing global dimensions"
GAP = C["impresion"]["holgura_juntas_mm"]
MAX = C["impresion"]["envolvente_maxima_mm"]
FX, FY = C["ventilador"]["centro_xy_mm"]
parts, instances, references = {}, [], []
scene = trimesh.Scene()
COLORS = {"base": [43, 47, 53, 255], "estructura": [60, 65, 73, 255],
          "aire": [52, 134, 143, 255], "humedo": [59, 117, 166, 255],
          "control": [90, 95, 126, 255], "coche": [135, 140, 146, 255]}


def box(size, start=(0, 0, 0)):
    m = trimesh.creation.box(extents=size)
    m.apply_translation(np.asarray(start) + np.asarray(size) / 2)
    return m


def cyl(d, length, start, axis="z"):
    m = trimesh.creation.cylinder(radius=d / 2, height=length, sections=40)
    direction = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis]
    m.apply_transform(trimesh.geometry.align_vectors((0, 0, 1), direction))
    m.apply_translation(np.asarray(start) + np.asarray(direction) * length / 2)
    return m


def cut(body, *voids):
    return trimesh.boolean.difference([body, *voids], engine="manifold") if voids else body


def union(*bodies):
    return trimesh.boolean.union(list(bodies), engine="manifold")


def move(mesh, origin):
    m = mesh.copy()
    m.apply_translation(origin)
    return m


RX = trimesh.transformations.rotation_matrix(np.pi / 2, (1, 0, 0))
RY = trimesh.transformations.rotation_matrix(np.pi / 2, (0, 1, 0))
RZ = trimesh.transformations.rotation_matrix(np.pi, (0, 0, 1))


def add(name, body, origin=(0, 0, 0), group="base", rotation=None, print_rotation=None, note=""):
    if name not in parts:
        assert body.is_watertight and body.is_volume, name
        assert len(body.split()) == 1, (name, "disconnected bodies")
        p = body.copy()
        transform = np.eye(4) if print_rotation is None else print_rotation.copy()
        p.apply_transform(transform)
        shift = -p.bounds[0]
        p.apply_translation(shift)
        transform[:3, 3] += shift
        assert max(p.extents) <= MAX + 1e-5, (name, p.extents)
        path = OUT / "3d" / (name + ".stl")
        p.export(path)
        reload = trimesh.load_mesh(path)
        assert reload.is_watertight and reload.is_volume and len(reload.split()) == 1, name
        assert np.allclose(reload.extents, p.extents, atol=1e-4)
        parts[name] = {"archivo": name + ".stl", "cantidad": 0,
            "envolvente_impresion_mm": p.extents.round(3).tolist(),
            "volumen_solido_mm3": round(p.volume, 2), "grupo": group,
            "malla_cerrada": True, "solidos": 1, "nota": note,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "transformacion_impresion": transform.tolist()}
    parts[name]["cantidad"] += 1
    world = np.eye(4) if rotation is None else rotation.copy()
    world[:3, 3] += origin
    inverse_print = np.linalg.inv(parts[name]["transformacion_impresion"])
    display = body.copy()
    display.apply_transform(world)
    display.visual.vertex_colors = COLORS[group]
    identity = name + "__" + str(parts[name]["cantidad"])
    scene.add_geometry(display, node_name=identity, geom_name=identity)
    instances.append({"id": identity, "pieza": name, "grupo": group,
                      "stl_a_mundo_mm": (world @ inverse_print).round(8).tolist()})


def ref(name, mesh, color, note):
    mesh.visual.vertex_colors = color
    scene.add_geometry(mesh, node_name=name, geom_name=name)
    references.append({"id": name, "envolvente_mm": mesh.extents.round(3).tolist(),
                       "limites_mm": mesh.bounds.round(3).tolist(), "nota": note})


# Twelve open-top chassis modules form the base. Adjacent walls are bolted;
# corner nut carriers are integral and the upper floor is removable.
# This avoids a separate forest of posts, feet and joining plates.
case_top = [(FX + dx, FY + dy) for dx in (-45, 45) for dy in (-60, 60)]
case_bottom = [(FX + dx, FY + dy) for dx in (-59, 59) for dy in (-45, 45)]
fan_holes = [(FX + dx, FY + dy) for dx in (-52.5, 52.5) for dy in (-52.5, 52.5)]
joining = []
centers = []
top_joints = []
chassis_corner_solids = []
bracket = union(box((20, 20, 3)), box((20, 3, 20)))
bracket = cut(bracket, cyl(3.6, 5, (10, 12, -1)), cyl(3.6, 5, (10, -1, 12), 'y'))
short_bracket = union(box((20, 13, 3)), box((20, 3, 20)))
short_bracket = cut(short_bracket, cyl(3.6, 5, (10, 9, -1)), cyl(3.6, 5, (10, -1, 12), 'y'))
extractor_bracket = union(box((20, 20, 3)), box((20, 3, 20)))
extractor_bracket = cut(extractor_bracket, cyl(3.6, 5, (10, 6, -1)), cyl(3.6, 5, (10, -1, 12), 'y'))
wall_floor_holes = {100: []}
wall_face_holes = {100: {'front': [], 'rear': [], 'left': [], 'right': []}}

def wall_bracket(edge, along):
    short = edge in ('front', 'rear') and along < 90
    extractor = edge == 'right' and along in (165, 267)
    distance = 12 if short else 15
    if edge == 'front':
        origin, rotation, point = (along - 10, 3, 100), None, (along, distance)
    elif edge == 'rear':
        origin, rotation, point = (along + 10, W - 3, 100), RZ, (along, W - distance)
    elif edge == 'left':
        rotation = trimesh.transformations.rotation_matrix(-np.pi / 2, (0, 0, 1))
        origin, point = (3, along + 10, 100), (15, along)
    else:
        rotation = trimesh.transformations.rotation_matrix(np.pi / 2, (0, 0, 1))
        origin, point = (L - 3, along - 10, 100), (L - 9 if extractor else L - 15, along)
    add('escuadra_extractor' if extractor else ('escuadra_corta' if short else 'escuadra_pared'),
        extractor_bracket if extractor else (short_bracket if short else bracket), origin, 'estructura', rotation,
        note='M3 horizontal × 10 y vertical × 12; arandelas y tuercas')
    wall_floor_holes[100].append(point)
    wall_face_holes[100][edge].append(along)

for edge in ('front', 'rear'):
    for value in (17, 77, 555, 620): wall_bracket(edge, value)
for edge in ('left', 'right'):
    for i in range(3):
        for value in ((21, 123) if edge == 'right' and i == 1 else (45, 99)): wall_bracket(edge, i * 144 + value)
anchors = [120, 210, 270, 350, 410, 470]
frame_floor_holes = [(x, y) for x in anchors for y in (21, W - 21)]
guide_centers = [136, 206, 276]
guide_floor_holes = [(x, y) for y in guide_centers for x in (86, 102)]
grid_floor_holes = [(28.5, 16 + i * (400 / 3) + GAP / 2 + dy)
                    for i in range(3) for dy in (16, 400 / 3 - GAP - 16)]
deck_mounts = []
chassis_specs = []
for ix in range(4):
    for iy in range(3):
        origin = np.array((165 * ix + GAP / 2, 144 * iy + GAP / 2, 0))
        sx, sy = 165 - GAP, 144 - GAP
        corner_points = [(xx, yy) for xx in (6.9, sx - 6.9) for yy in (6.9, sy - 6.9)]
        shell = cut(box((sx, sy, 96)), box((sx - 6, sy - 6, 94), (3, 3, 4)))
        carriers = [box((9, 9, 92), (xx - 4.5, yy - 4.5, 4)) for xx, yy in corner_points]
        shell = union(shell, *carriers)
        voids = []
        for xx, yy in corner_points:
            voids += [cyl(3.6, 16, (xx, yy, 81)),
                      box((6.4, 7, 3), (xx - 3.2, yy if yy < sy/2 else yy - 7, 89))]
            deck_mounts.append((origin[0] + xx, origin[1] + yy))
        # Two bolts per internal interface, plus a wiring passage between them.
        for zz in (35, 70):
            if ix: voids.append(cyl(3.6, 5, (-1, sy / 2, zz), 'x'))
            if ix < 3: voids.append(cyl(3.6, 5, (sx - 4, sy / 2, zz), 'x'))
            if iy: voids.append(cyl(3.6, 5, (sx / 2, -1, zz), 'y'))
            if iy < 2: voids.append(cyl(3.6, 5, (sx / 2, sy - 4, zz), 'y'))
        if ix: voids.append(cyl(10.3, 5, (-1, sy/2, 52), 'x'))
        if ix < 3: voids.append(cyl(10.3, 5, (sx - 4, sy/2, 52), 'x'))
        if iy: voids.append(cyl(10.3, 5, (sx/2, -1, 52), 'y'))
        if iy < 2: voids.append(cyl(10.3, 5, (sx/2, sy - 4, 52), 'y'))
        if iy == 0 and ix == 1:
            voids += [cyl(16.2, 5, (250 - origin[0], -1, 50), 'y')]
            voids += [cyl(8.3, 5, (298 - origin[0], -1, zz), 'y') for zz in (35, 55)]
        if ix == 3 and iy == 1:
            voids.append(box((5, 120, 42), (sx - 4, FY - origin[1] - 60, 13)))
        shell = cut(shell, *voids)
        add(f'base_{ix+1}_{iy+1}', shell, origin, 'base',
            note='Caja abierta al imprimir; 0,4 mm entre módulos; dos M3 × 12 por interfaz interna')
        chassis_specs.append((ix, iy, origin, sx, sy))
        chassis_corner_solids.extend(move(v, origin) for v in carriers)

deck_voids = [cyl(3.6, 6, (x, y, 95)) for x, y in deck_mounts + wall_floor_holes[100]
              + frame_floor_holes + guide_floor_holes + grid_floor_holes + case_top]
deck_voids += [cyl(112, 6, (FX, FY, 95)), cyl(8.3, 6, (88, 180, 95))]
for ix, iy, base_origin, sx, sy in chassis_specs:
    origin = base_origin + (0, 0, 96)
    full = box((sx, sy, 4), origin)
    nearby = [v for v in deck_voids if np.all(v.bounds[1] >= full.bounds[0]) and np.all(v.bounds[0] <= full.bounds[1])]
    body = cut(full, *nearby)
    body.apply_translation(-origin)
    add(f'suelo_camara_{ix+1}_{iy+1}', body, origin,
        note='Cuatro M3 × 16 por tapa; junta desmontable de superficie en las uniones')

outlet_grille = box((3, 119.6, 41.6))
grille_voids = [box((5, 18.5, 18.5), (-1, 1.8 + u * 19.5, 1.8 + v * 19.5))
               for u in range(6) for v in range(2)]
outlet_grille = cut(outlet_grille, *grille_voids)
add('rejilla_salida', outlet_grille, (L - 3 - GAP/2, FY - 59.8, 13.2), 'aire',
    print_rotation=RY, note='Extraíble desde fuera, retenida con cinta/junta exterior; no es un filtro de aerosol')


def wall_segment(name, axis, side, start, end, z, height, holes, intake=False, exhaust=False, button=False):
    if axis == "x":  # Long side at y = 0 or W-3.
        origin = (start, side, z)
        body = box((end - start, 3, height), origin)
        voids = [cyl(3.6, 5, (p, side - 1, z + 12), "y") for p in holes if start < p < end]
        if button:
            voids.append(cyl(C["pulsador"]["taladro_mm"], 5, (250, side - 1, 50), "y"))
            voids.extend(cyl(8.3, 5, (298, side - 1, zz), "y") for zz in (35, 55))
        print_rotation = RX
    else:
        origin = (side, start, z)
        body = box((3, end - start, height), origin)
        voids = [cyl(3.6, 5, (side - 1, p, z + 12), "x") for p in holes if start < p < end]
        if intake:
            cell_w = ((end - start) - 12) / 3
            for a in range(3):
                for b in range(4):
                    voids.append(box((5, cell_w, 32), (side - 1, start + 4 + a * (cell_w + 2), z + 16 + b * 34)))
        if exhaust:
            for a in range(6):
                for b in range(2):
                    voids.append(box((5, 18.5, 18.5), (side - 1, FY - 58 + a * 19.5, 15 + b * 19.5)))
        print_rotation = RY
    body = cut(body, *voids)
    body.apply_translation(-np.asarray(origin))
    add(name, body, origin, "base" if z == 10 else "estructura", print_rotation=print_rotation)


for edge, y in [('front', 0), ('rear', W - 3)]:
    for suffix, a, b in [('entrada', .2, 90), ('salida', 530, L - .2)]:
        wall_segment(f'pared_superior_{edge}_{suffix}', 'x', y, a, b, 100, 157, wall_face_holes[100][edge])
for edge, x in [('left', 0), ('right', L - 3)]:
    for i in range(3):
        a, b = max(3.2, i * 144 + .2), min(W - 3.2, (i + 1) * 144 - .2)
        wall_segment(f'pared_superior_{edge}_{i+1}', 'y', x, a, b, 100, 157,
                     wall_face_holes[100][edge], intake=(edge == 'left'))

# Side frame sections laid on the outside face for printing. Continuous panel
# groove, replaceable glass, inward bottom feet, captured nuts for upper splices.
frame_stations = [(90, 239.8), (240.2, 379.8), (380.2, 530)]
for i, (a, b) in enumerate(frame_stations):
    length = b - a
    col_left, col_right = (16 if i == 0 else 5), (16 if i == 2 else 5)
    body = cut(box((length, 16, 158)), box((length - col_left - col_right, 18, 140), (col_left, -1, 8)))
    body = union(body, box((length, 10, 3), (0, 16, 0)))
    voids = [box((424, 3.8, 152), (98 - a, 6.1, 2)), box((424, 14, 2), (98 - a, 4, 157))]
    for seam in (240, 380):
        voids.append(box((40, 6, 3), (seam - 20 - a, 0, 145)))
    local_anchors = [x - a for x in anchors if a < x < b]
    voids += [cyl(3.6, 5, (x, 21, -1)) for x in local_anchors]
    for gx in (230, 250, 370, 390):
        if a < gx < b:
            xx = gx - a
            voids += [cyl(3.6, 12, (xx, 3, 147)), box((6.4, 5.5, 3), (xx - 3.2, -1, 153))]
    if i in (0, 2):
        xx = (94 if i == 0 else 526) - a
        voids += [cyl(3.6, 18, (xx, -1, 154), "y")]
    body = cut(body, *voids)
    add(f"marco_lateral_{i+1}", body, (a, 0, 100), "estructura", print_rotation=RX)
    mirror_y = np.diag([1, -1, 1, 1])
    rear_body = body.copy()
    rear_body.apply_transform(mirror_y)
    add(f"marco_trasero_{i+1}", rear_body, (a, W, 100), "estructura", print_rotation=np.linalg.inv(RX))

splice = cut(box((40, 6, 3)), cyl(3.6, 5, (10, 3, -1)), cyl(3.6, 5, (30, 3, -1)))
for x in (240, 380):
    add("union_marcos", splice, (x - 20, 0, 245), "estructura")
    add("union_marcos", splice, (x + 20, W, 245), "estructura", rotation=RZ)

# Front and rear roof beams. Bolts lie outside the acrylic pane, with accessible
# captive nuts. All six beam segments remain under the 180 mm print limit.
roof_beam_joints = []
for edge, x, bolt_x in [("entrada", 90, 4), ("salida", 514, 12)]:
    for i in range(3):
        yy = 16 + i * (400 / 3) + (GAP / 2 if i else 0)
        size_y = 400 / 3 - (GAP / 2 if i in (0, 2) else GAP)
        body = box((16, size_y, 8))
        notch_x = 10 if edge == "entrada" else 0
        voids = [box((6, size_y + 2, 2), (notch_x, -1, 7))]
        seams = (16 + 400 / 3, 16 + 800 / 3)
        target_y = ([seams[0] - 10] if i == 0 else ([seams[1] + 10] if i == 2 else [seams[0] + 10, seams[1] - 10]))
        for local_y in [value - yy for value in target_y]:
            voids += [cyl(3.6, 10, (8, local_y, -1)),
                      box((12, 6.4, 3), ((-1 if edge == "entrada" else 5), local_y - 3.2, 3.5))]
        if i == 0:
            voids += [cyl(3.6, 14, (bolt_x, -1, 4), "y"), box((8, 3, 6.4), (0 if edge == "entrada" else 8, 6, .8))]
        if i == 2:
            voids += [cyl(3.6, 14, (bolt_x, size_y - 13, 4), "y"), box((8, 3, 6.4), (0 if edge == "entrada" else 8, size_y - 9, .8))]
        body = cut(body, *voids)
        add(f"travesano_{edge}_{i+1}", body, (x, yy, 250), "estructura")
    for seam in (16 + 400 / 3, 16 + 800 / 3):
        joint_body = cut(box((16, 36, 3)), cyl(3.6, 5, (8, 8, -1)), cyl(3.6, 5, (8, 28, -1)))
        add("union_travesano", joint_body, (x, seam - 18, 247), "estructura")

# Opaque roof over intake and collector; each panel individually printable.
for prefix, x, length in [("entrada", 3, 87), ("salida", 530, 127)]:
    for i in range(3):
        yy = 3.2 + i * ((W - 6.4) / 3)
        add(f"tapa_superior_{prefix}_{i+1}", box((length, (W - 6.4) / 3 - GAP, 3)), (x, yy, 257),
            "estructura", note="Tapa desmontable: retenida con cinta de junta/velcro; sin pegar permanentemente")

# Honeycomb in three modules. Flow-direction print orientation opens all cells.
for i in range(3):
    width = 400 / 3 - GAP
    grid = box((58, width, 150))
    voids = []
    cw = (width - 8 - 10 * 1.2) / 11
    ch = (150 - 8 - 11 * 1.2) / 12
    for a in range(11):
        for b in range(12):
            voids.append(box((62, cw, ch), (-1, 4 + a * (cw + 1.2), 4 + b * (ch + 1.2))))
    for yy in (16, width - 16):
        voids.append(cyl(3.6, 6, (5, yy, -1)))
    grid = cut(grid, *voids)
    add("enderezador", grid, (23.5, 16 + i * (400 / 3) + GAP / 2, 100), "aire", print_rotation=RY,
        note="Celdas con paredes de 1,2 mm; no verifica uniformidad real de velocidad")

# Integrated extractor: lower housing, short discharge duct, fan mount, riser.
housing = cut(box((126, 126, 54)), box((120, 120, 53), (3, 3, 3)), box((5, 120, 51), (122, 3, 3)))
# Lower housing sits on the base with a gasket; upper module anchors to deck.
add("caja_descarga_ventilador", housing, (FX - 63, FY - 63, 4), "aire")
duct_length = (L - 3 - GAP / 2) - (FX + 63)
duct = cut(box((duct_length, 126, 54)), box((duct_length + 2, 120, 48), (-1, 3, 3)))
duct_origin = np.array((FX + 63, FY - 63, 4))
duct_world = move(duct, duct_origin)
for corner in chassis_corner_solids:
    if np.all(corner.bounds[1] >= duct_world.bounds[0]) and np.all(corner.bounds[0] <= duct_world.bounds[1]):
        duct_world = cut(duct_world, corner)
duct = move(duct_world, -duct_origin)
add("conducto_descarga", duct, duct_origin, "aire", print_rotation=RY,
    note="Sellar encuentros; la pieza no certifica captura de aerosol")
mount = cut(box((126, 126, 4)), cyl(112, 6, (63, 63, -1)),
            *[cyl(4.3, 6, (x - FX + 63, y - FY + 63, -1)) for x, y in fan_holes],
            *[cyl(3.6, 6, (x - FX + 63, y - FY + 63, -1)) for x, y in case_bottom])
for x, y in case_bottom:
    countersink = trimesh.creation.cone(radius=3.3, height=3.3, sections=40)
    countersink.apply_translation((x - FX + 63, y - FY + 63, -.1))
    mount = cut(mount, countersink)
add("placa_ventilador", mount, (FX - 63, FY - 63, 83), "aire")
riser_origin = np.array((FX - 63, FY - 63, 87))
riser_world = cut(box((126, 126, 9), riser_origin), cyl(112, 11, (FX, FY, 86)))
for x, y in case_top + case_bottom:
    riser_world = cut(riser_world, cyl(3.6, 11, (x, y, 86)))
    z = 89 if (x, y) in case_top else 91
    # Nut windows accessible from the nearest outer side.
    if abs(x - FX) > abs(y - FY):
        xx = FX - 64 if x < FX else x - 3.2
        length = x - xx + 3.2 if x < FX else FX + 64 - xx
        window = box((length, 6.4, 3), (xx, y - 3.2, z))
    else:
        yy = FY - 64 if y < FY else y - 3.2
        length = y - yy + 3.2 if y < FY else FY + 64 - yy
        window = box((6.4, length, 3), (x - 3.2, yy, z))
    riser_world = cut(riser_world, window)
for x, y in fan_holes:
    riser_world = cut(riser_world, cyl(7.4, 5, (x, y, 86)))
# Accommodate the structural floor plates in the outer corners, preserving
# the circular throat; these notches sit entirely outside its 56 mm radius.
for joint_world in top_joints:
    if np.all(joint_world.bounds[1] >= riser_world.bounds[0]) and np.all(joint_world.bounds[0] <= riser_world.bounds[1]):
        riser_world = cut(riser_world, joint_world)
add("cuello_ventilador", move(riser_world, -riser_origin), riser_origin, "aire")

# Separate dry control box with lid. Universal internal adhesive fastening.
dry_origin = np.array((205, 3.2, 4))
dry = cut(box((113, 122, 63)), box((107, 116, 62), (3, 3, 3)))
dry = cut(dry, cyl(16.2, 5, (45, -1, 46), "y"),
          cyl(8.3, 5, (93, -1, 31), "y"), cyl(8.3, 5, (93, -1, 51), "y"),
          cyl(8.3, 5, (109, 61, 41), "x"))
add("caja_control_seca", dry, dry_origin, "control",
    note="Caja y tapa separan salpicaduras; no son protección IP certificada. Pasacables comerciales sellados.")
add("tapa_control", box((113, 122, 3)), (205, 3.2, 67), "control", note="Retención desmontable con cinta/velcro exterior")

# Commercial water vessel kept in a drip tray, with generous hood clearance.
tray = cut(box((110, 120, 15)), box((104, 114, 14), (3, 3, 3)))
add("bandeja_deposito", tray, (40, 155, 4), "humedo", note="Recoge goteo; estanqueidad de impresión sin comprobar")
holder = cut(box((70, 70, 8)), cyl(54, 10, (35, 35, -1)))
add("cuna_deposito", holder, (60, 180, 7), "humedo", note="Junta/espuma adaptable para cuerpo nominal Ø50")
hood = cut(box((70, 70, 10)), box((64, 64, 8), (3, 3, -1)))
hood = cut(hood, cyl(6.3, 12, (50, 35, -1)), cyl(5.3, 12, (22, 35, -1)), cyl(3.2, 12, (35, 18, -1)))
add("campana_deposito", hood, (60, 180, 72), "humedo",
    note="Capota con junta adaptable; confirmar pico, borde, mecha y montaje del transductor antes de dar por cerrada esta interfaz")

# Three narrow slotted posts, five identical tube carriages. All behind x=100.
tower = union(box((24, 16, 4)), box((6, 10, 145), (8, 3, 0)))
slot = union(box((8, 3.6, 114), (7, 8 - 1.8, 18)),
             cyl(3.6, 8, (7, 8, 18), "x"), cyl(3.6, 8, (7, 8, 132), "x"))
tower = cut(tower, slot, cyl(3.6, 6, (4, 8, -1)), cyl(3.6, 6, (20, 8, -1)))
carriage = cut(box((16, 28, 16)), cyl(3.6, 18, (-1, 14, 4), "x"), cyl(4.3, 18, (-1, 24, 11), "x"))
for yc in guide_centers:
    add("mastil_boquillas", tower, (82, yc - 8, 100), "aire",
        note="Imprimir vertical con base apoyada y brim de partida de 5 mm; no tumbar sobre un pie que deja el mástil en voladizo")
    heights = [25, 55, 80] if yc == 206 else [45]
    for height in heights:
        add("guia_tubo", carriage, (96, yc - 14, 100 + height - 11), "aire", print_rotation=RY)
        tube = cut(cyl(4, 44, (86, yc + 10, 100 + height), "x"), cyl(2, 46, (85, yc + 10, 100 + height), "x"))
        ref(f"ref_tubo_{yc}_{height}", tube, [183, 190, 196, 255], "Tubo comercial 4/2; conexión de alimentación fuera del soporte")

wheel = cut(box((40, 30, 6)), box((16, 32, 4), (12, -1, 3)))
for xx in (195, 395):
    for yy in (166, 266):
        add("apoyo_rueda", wheel, (xx - 20, yy - 15, 100), "coche",
            note="Posición libre; retener con cinta desmontable/velcro. No presiona carrocería.")

led_holder = cut(box((110, 15.5, 5.5)), box((102, 11.5, 4.5), (4, 2, 2)))
for xx in (110, 250, 390):
    add('canal_luz', led_holder, (xx, 16, 246), 'estructura',
        note='Tira blanca 12 V de 87,5 × 6 × 1,8 mm; fijación adhesiva al marco; cableado separado de paneles')
    add('canal_luz', led_holder, (xx + 110, W - 16, 246), 'estructura', rotation=RZ)

# Transparent sheets and commercial components: do not export as print STLs.
ref("ref_panel_lateral_1", box((419, 3, 150.5), (100.5, 6.5, 102.5)), [153, 205, 223, 55], "Metacrilato cortado 419 × 150,5 × 3 mm")
ref("ref_panel_lateral_2", box((419, 3, 150.5), (100.5, W - 9.5, 102.5)), [153, 205, 223, 55], "Metacrilato cortado 419 × 150,5 × 3 mm")
ref("ref_panel_techo", box((419, 422, 3), (100.5, 5, 257)), [153, 205, 223, 55], "Techo desmontable 419 × 422 × 3 mm")
ref("ref_ventilador", box((120, 120, 25), (FX - 60, FY - 60, 58)), [125, 139, 147, 130], "Envolvente ARCTIC; no modelo de sus palas")
ref("ref_uno", box((68.6, 53.4, 24), (220, 45, 13)), [69, 174, 148, 170], "Reserva para placa; altura y accesorios son margen propio, fijación universal")
ref("ref_driver_atomizador", box((40, 20, 12), (255, 99, 13)), [69, 174, 148, 100], "Reserva propia, no medidas verificadas del driver")
ref("ref_deposito", cyl(50, 70, (95, 215, 7)), [116, 191, 216, 70], "Cuerpo nominal del vaso; pico no modelado")
ref("ref_coche_reserva", box(C["envolvente_coche_reservada_mm"], C["origen_envolvente_coche_mm"]),
    [222, 156, 62, 65], "Envolvente de reserva. No es geometría del Huracán ni una medición")

scene_mm = scene.copy()
scene.apply_scale(.001)
scene.metadata["units"] = "m"
scene.export(OUT / "3d/vitrina-ensamblada.glb")
catalog = {"revision": C["revision"], "unidades_stl": "mm", "unidades_glb": "m",
           "exterior_objetivo_mm": C["exterior_mm"], "piezas": list(parts.values()),
           "instancias": instances, "referencias_no_imprimir": references,
           "alcance": "Geometría y disposición; no verifica impresión ni flujo", "ensayos_fisicos": 0}
catalog['interfaces'] = {'tapas_base_centros_xy_mm': deck_mounts,
    'soportes_pared_xy_mm': wall_floor_holes[100],
    'marcos_xy_mm': frame_floor_holes, 'boquillas_xy_mm': guide_floor_holes,
    'enderezador_xy_mm': grid_floor_holes, 'cuello_arriba_xy_mm': case_top,
    'cuello_abajo_xy_mm': case_bottom,
    'diametro_taladro_m3_mm': 3.6,
    'diametro_ranura_panel_mm': 3.8}
(OUT / "catalogo.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n")
# Save lightweight true assembly geometry for offline inspection/rendering.
# The assembly GLB is the shared 3D reference.
print(json.dumps({"revision": C["revision"], "stl_distintos": len(parts), "piezas_a_imprimir": len(instances),
                  "glb": str(OUT / "3d/vitrina-ensamblada.glb")}, ensure_ascii=False))
