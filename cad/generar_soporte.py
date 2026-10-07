"""Generate the C1-E1 adjustable nozzle test fixture; dimensions in mm.

Run from any directory with: python cad/generar_soporte.py
STLs use print orientation. The assembly GLB retains working orientation.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--config", type=Path, default=ROOT / "data/c1-huracan.json")
args = parser.parse_args()
CFG = json.loads(args.config.read_text())
P = CFG["soporte_boquilla"]
OUT = ROOT / CFG.get("salida", "outputs/c1-ensayo-20261003") / "3d"
OUT.mkdir(parents=True, exist_ok=True)


def box(size, pos=(0, 0, 0)):
    m = trimesh.creation.box(extents=size)
    m.apply_translation(np.array(pos) + np.array(size) / 2)
    return m


def hole(d, length, start, axis="z"):
    m = trimesh.creation.cylinder(radius=d / 2, height=length, sections=64)
    direction = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis]
    m.apply_transform(trimesh.geometry.align_vectors((0, 0, 1), direction))
    m.apply_translation(np.array(start) + np.array(direction) * length / 2)
    return m


def cut(body, *voids):
    return trimesh.boolean.difference([body, *voids], engine="manifold")


base_size = P["base_mm"]
mast_size = P["mastil_mm"]
car_size = P["carro_mm"]
retention = P.get("retencion_mastil")
assert base_size == [90, 36, 12 if retention else 8], "Revise socket positioning if base dimensions change"
assert mast_size[:2] == [14, 8], "Revise mating geometry if mast cross-section changes"
assert car_size == [28, 20, 18], "Revise carriage hole positions if dimensions change"
fit = P["holgura_total_encaje_mm"]
bolt = P["taladro_m3_mm"]
base = cut(box(base_size),
           box((14 + fit, 8 + fit, base_size[2]), (25 - fit / 2, 14 - fit / 2, 3)),
           hole(bolt, 10, (12, 8, -1)), hole(bolt, 10, (78, 28, -1)))

# Capsule slot through Y: bolt center adjusts from z=18 to z=112.
slot = trimesh.boolean.union([
    box((bolt, 10, 94), (7 - bolt / 2, -1, 18)),
    hole(bolt, 10, (7, -1, 18), "y"),
    hole(bolt, 10, (7, -1, 112), "y")], engine="manifold")
mast = cut(box(mast_size), slot)
if retention:
    assert retention["altura_eje_mm"] == 7.5
    base = cut(base, hole(bolt, 38, (32, -1, 7.5), "y"))
    mast = cut(mast, hole(bolt, 10, (7, -1, 4.5), "y"))

# Tube and fastening axes are separated by 8 mm vertically.
carriage = cut(box(car_size),
               hole(P["tubo_exterior_mm"] + P["holgura_diametral_mm"], 30,
                    (-1, 12, P["altura_tubo_carro_mm"]), "x"),
               hole(bolt, 22, (7, -1, P["altura_tornillo_carro_mm"]), "y"))
coupon = cut(box((60, 20, 4)), *[
    hole(d, 6, (5 + i * 10, 10, -1))
    for i, d in enumerate((3.1, 3.3, 3.5, 4.1, 4.3, 4.5))])

parts = {"base": base, "mastil": mast, "carro": carriage, "calibracion": coupon}
if retention:
    # Same pocket and bottom thickness as the base, with a shorter screw grip.
    parts["calibracion_encaje"] = cut(
        box((44, 28, 12)),
        box((14 + fit, 8 + fit, 12), (15 - fit / 2, 10 - fit / 2, 3)),
        hole(bolt, 30, (22, -1, 7.5), "y"))
report = {"revision": CFG["revision"], "unidades": "mm", "piezas": [],
          "alcance": "Geometría digital; no verifica impresión, ajuste ni flujo"}
for name, original in parts.items():
    assert original.is_watertight and original.is_volume, name
    assert len(original.split()) == 1, name
    m = original.copy()
    if name == "mastil":
        m.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, (1, 0, 0)))
    m.apply_translation(-m.bounds[0])
    assert max(m.extents) <= CFG["impresion"]["envolvente_maxima_mm"], name
    m.export(OUT / (name + ".stl"))
    reloaded = trimesh.load_mesh(OUT / (name + ".stl"))
    assert reloaded.is_watertight and reloaded.is_volume
    assert len(reloaded.split()) == 1, name
    assert np.allclose(reloaded.extents, m.extents, atol=1e-4), name
    report["piezas"].append({"archivo": name + ".stl", "envolvente_mm": m.extents.round(3).tolist(),
                             "volumen_mm3": round(m.volume, 2), "triangulos": len(m.faces),
                             "malla_cerrada": True, "solidos": 1})

scene = trimesh.Scene()
assembled = {}
for name, original, shift in [
    ("base", base, (0, 0, 0)), ("mastil", mast, (25, 14, 3)),
    ("carro", carriage, (25, 22, P["altura_tubo_ensamble_mm"] - P["altura_tubo_carro_mm"]))]:
    m = original.copy()
    m.apply_translation(shift)
    assembled[name] = m.copy()
    m.visual.vertex_colors = (50, 63, 77, 255) if name != "carro" else (51, 177, 160, 255)
    scene.add_geometry(m, node_name=name)
if retention:
    for name, reference in [
        ("referencia_M3x45_base", hole(3, 45, (32, -4.5, 7.5), "y")),
        ("referencia_M3x35_carro", hole(3, 35, (32, 12.5, P["altura_tubo_ensamble_mm"] - 8), "y")),
        ("referencia_tubo_4x2", cut(
            hole(4, 90, (-15, 34, P["altura_tubo_ensamble_mm"]), "x"),
            hole(2, 92, (-16, 34, P["altura_tubo_ensamble_mm"]), "x")))]:
        reference.visual.vertex_colors = (170, 177, 186, 255)
        scene.add_geometry(reference, node_name=name)
    # glTF uses metres; STL coordinates remain in millimetres.
    scene.apply_scale(0.001)
    scene.metadata["units"] = "m"
scene.export(OUT / "soporte-ensamblado.glb")
car_bolt = P["altura_tubo_ensamble_mm"] - P["altura_tubo_carro_mm"] + P["altura_tornillo_carro_mm"] - 3
assert 18 <= car_bolt <= 112, "Carriage outside mast slot"
report["ensamble"] = {"altura_tubo_mm": P["altura_tubo_ensamble_mm"],
                       "centro_tornillo_en_mastil_mm": car_bolt,
                       "altura_total_mm": 128,
                       "rango_altura_tubo_mm": [29, 123]}
if retention:
    # Test the actual mating solids and both ends of the slot, not only bounds.
    overlaps = {}
    for first, second in [("base", "mastil"), ("base", "carro"), ("mastil", "carro")]:
        overlap = trimesh.boolean.intersection([assembled[first], assembled[second]], engine="manifold")
        volume = float(abs(overlap.volume)) if len(overlap.faces) else 0.0
        assert volume < 1e-6, (first, second, volume)
        overlaps[first + "/" + second] = volume
    endpoints = []
    for height in (29, 123):
        moved = carriage.copy()
        moved.apply_translation((25, 22, height - P["altura_tubo_carro_mm"]))
        for fixed in (assembled["base"], assembled["mastil"]):
            overlap = trimesh.boolean.intersection([moved, fixed], engine="manifold")
            assert not len(overlap.faces) or abs(overlap.volume) < 1e-6
        endpoints.append(height)
    screw_path = hole(3.0, 38, (32, -1, 7.5), "y")
    for fixed in (assembled["base"], assembled["mastil"]):
        overlap = trimesh.boolean.intersection([screw_path, fixed], engine="manifold")
        assert not len(overlap.faces) or abs(overlap.volume) < 1e-6, "Retention screw obstructed"
    report["ensamble"].update({"retencion_mastil": "M3 × 45 mm transversal, eje z=7,5 mm",
        "intersecciones_mm3": overlaps, "extremos_sin_interferencia_mm": endpoints,
        "paso_tornillo_3_mm_libre": True, "unidades_glb": "m"})
report["geometria_camara"] = {
    "estela_estimada_mm": round(CFG["camara_mm"][0] - CFG["margen_previo_mm"] - CFG["coche"]["dimensiones_estimadas_mm"][0], 3),
    "caudal_objetivo_m3_h": [round(CFG["camara_mm"][1] * CFG["camara_mm"][2] / 1e6 * v * 3600, 3) for v in CFG["velocidades_objetivo_m_s"]]}
(OUT / "verificacion.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
print(json.dumps(report, ensure_ascii=False, indent=2))
