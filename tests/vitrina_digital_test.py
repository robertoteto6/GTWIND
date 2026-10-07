"""Digital assembly verification; does not establish manufacturing or airflow."""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
C = json.loads((ROOT / "data/c2-vitrina-digital.json").read_text())
OUT = ROOT / C["salida"]
catalog = json.loads((OUT / "catalogo.json").read_text())
meshes = {}
for part in catalog["piezas"]:
    path = OUT / "3d" / part["archivo"]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == part["sha256"]
    mesh = trimesh.load_mesh(path)
    assert mesh.is_watertight and mesh.is_volume and len(mesh.split()) == 1
    assert max(mesh.extents) <= 180 + 1e-4
    assert np.allclose(mesh.extents, part["envolvente_impresion_mm"], atol=1e-4)
    meshes[path.stem] = mesh

world = []
for item in catalog["instancias"]:
    mesh = meshes[item["pieza"]].copy()
    mesh.apply_transform(item["stl_a_mundo_mm"])
    world.append((item["id"], mesh))
    assert np.all(mesh.bounds[0] >= -1e-4), item["id"]
    assert np.all(mesh.bounds[1] <= np.array(C["exterior_mm"]) + 1e-4), item["id"]

# Broad phase first, then actual mesh Boolean intersections. Coplanar contacts
# are deliberate; only positive overlapping solid volume is a collision.
collisions = []
checked = 0
for i, (name, first) in enumerate(world):
    for other_name, second in world[i + 1:]:
        overlap = np.minimum(first.bounds[1], second.bounds[1]) - np.maximum(first.bounds[0], second.bounds[0])
        if np.min(overlap) <= 1e-4:
            continue
        checked += 1
        result = trimesh.boolean.intersection([first, second], engine="manifold")
        volume = abs(float(result.volume)) if len(result.faces) else 0
        if volume > 0.01:
            collisions.append({"primera": name, "segunda": other_name, "volumen_mm3": round(volume, 3)})

glb = trimesh.load(OUT / "3d/vitrina-ensamblada.glb", force="scene")
assert np.allclose(glb.bounds[0], [0, 0, 0], atol=1e-6)
assert np.allclose(glb.bounds[1], np.asarray(C["exterior_mm"]) / 1000, atol=1e-6)
reference_collisions = []
for reference in catalog["referencias_no_imprimir"]:
    if reference["id"] not in {"ref_panel_lateral_1", "ref_panel_lateral_2", "ref_panel_techo", "ref_ventilador", "ref_uno", "ref_deposito"}:
        continue
    ref_mesh = glb.geometry[reference["id"]].copy()
    ref_mesh.apply_scale(1000)
    for name, solid in world:
        overlap = np.minimum(ref_mesh.bounds[1], solid.bounds[1]) - np.maximum(ref_mesh.bounds[0], solid.bounds[0])
        if np.min(overlap) <= 1e-3:
            continue
        result = trimesh.boolean.intersection([solid, ref_mesh], engine="manifold")
        vol = abs(float(result.volume)) if len(result.faces) else 0
        if vol > .02:
            reference_collisions.append({"referencia": reference["id"], "pieza": name, "volumen_mm3": round(vol, 3)})

reserve_min = np.asarray(C["origen_envolvente_coche_mm"])
reserve_max = reserve_min + C["envolvente_coche_reservada_mm"]
chamber_min = np.asarray(C["origen_camara_mm"])
chamber_max = chamber_min + C["camara_nominal_mm"]
assert np.all(reserve_min >= chamber_min) and np.all(reserve_max <= chamber_max)
assert chamber_max[0] - reserve_max[0] == 80
assert C["dimensiones_coche_medidas_mm"] is None
assert sum(p["cantidad"] for p in catalog["piezas"]) == len(world)
shaft_checks = 0
shaft_collisions = []
def shaft(start, length, axis, label):
    global shaft_checks
    probe = trimesh.creation.cylinder(radius=1.5, height=length, sections=24)
    direction = np.array({'x': (1,0,0), 'y': (0,1,0), 'z': (0,0,1)}[axis])
    probe.apply_transform(trimesh.geometry.align_vectors((0,0,1), direction))
    probe.apply_translation(np.asarray(start) + direction * length / 2)
    for name, solid in world:
        overlap = np.minimum(probe.bounds[1], solid.bounds[1]) - np.maximum(probe.bounds[0], solid.bounds[0])
        if np.min(overlap) <= 1e-4: continue
        result = trimesh.boolean.intersection([probe, solid], engine='manifold')
        vol = abs(float(result.volume)) if len(result.faces) else 0
        if vol > .01: shaft_collisions.append({'fijacion': label, 'pieza': name, 'mm3': round(vol,3)})
    shaft_checks += 1

for ix in range(3):
    for iy in range(3):
        for z in (35,70): shaft((165*(ix+1)-6,144*iy+72,z),12,'x','union_cajas_x')
for ix in range(4):
    for iy in range(2):
        for z in (35,70): shaft((165*ix+82.5,144*(iy+1)-6,z),12,'y','union_cajas_y')
I = catalog['interfaces']
for x,y in I['tapas_base_centros_xy_mm']: shaft((x,y,84),16,'z','tapa_base')
for key in ('soportes_pared_xy_mm','marcos_xy_mm'):
    for x,y in I[key]: shaft((x,y,91),12,'z',key)
for x,y in I['boquillas_xy_mm']+I['enderezador_xy_mm']: shaft((x,y,92),12,'z','soporte_boquilla_grid')
for x,y in I['cuello_arriba_xy_mm']: shaft((x,y,88),12,'z','cuello_superior')
for x,y in I['cuello_abajo_xy_mm']: shaft((x,y,83),12,'z','cuello_inferior_avellanado')
report = {"revision": C["revision"], "stl_distintos": len(meshes), "piezas_a_imprimir": len(world),
          "mallas_verificadas": True, "envolvente_impresion_por_eje_mm": 180,
          "intersecciones_evaluadas": checked, "colisiones_impresos": collisions,
          "colisiones_componentes_verificados": reference_collisions,
          "pasos_tornillo_evaluados": shaft_checks, "pasos_tornillo_obstruidos": shaft_collisions,
          "reserva_coche_mm": C["envolvente_coche_reservada_mm"], "estela_con_reserva_mm": 80,
          "glb_metros": True, "impresion_realizada": False, "cfd_realizado": False,
          "flujo_validado": False, "ensayos_fisicos_realizados": 0}
(OUT / "verificacion-digital.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
print(json.dumps(report, ensure_ascii=False, indent=2))
assert not collisions and not reference_collisions and not shaft_collisions, "See verificacion-digital.json for interfering solids"
