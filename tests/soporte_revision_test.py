"""Check delivered geometry and preservation of the original C1-E1 generator."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
old_out = ROOT / "outputs/c1-ensayo-20261003/3d"
new_out = ROOT / "outputs/c1-impresion-20261003/3d"


def same_geometry(first, second):
    assert np.allclose(first.extents, second.extents, atol=1e-4)
    assert np.allclose(first.bounds, second.bounds, atol=1e-4)
    assert abs(first.volume - second.volume) < 0.05
    # Compare complete vertex/triangle coordinates, independent of face order.
    def canonical(mesh):
        faces = []
        for triangle in mesh.triangles:
            faces.append(tuple(sorted(tuple(np.round(point, 4)) for point in triangle)))
        return sorted(faces)
    assert canonical(first) == canonical(second)


report = json.loads((new_out / "verificacion.json").read_text())
assert report["revision"] == "C1-E1b"
assert len(report["piezas"]) == 5
for row in report["piezas"]:
    mesh = trimesh.load_mesh(new_out / row["archivo"])
    assert mesh.is_watertight and mesh.is_volume
    assert len(mesh.split()) == 1
    assert np.allclose(mesh.extents, row["envolvente_mm"], atol=1e-4)
    assert max(mesh.extents) <= 180

scene = trimesh.load(new_out / "soporte-ensamblado.glb", force="scene")
assert len(scene.geometry) == 6  # Three printed bodies and three hardware references.
assert abs(scene.extents[2] - 0.128) < 1e-6  # Standard glTF metres.
assert report["ensamble"]["extremos_sin_interferencia_mm"] == [29, 123]
assert report["ensamble"]["paso_tornillo_3_mm_libre"]
assert all(value < 1e-6 for value in report["ensamble"]["intersecciones_mm3"].values())
for name in ("carro", "calibracion"):
    same_geometry(trimesh.load_mesh(old_out / (name + ".stl")),
                  trimesh.load_mesh(new_out / (name + ".stl")))

with tempfile.TemporaryDirectory(prefix="gtwind-cad-regresion-") as folder:
    cfg = json.loads((ROOT / "data/c1-huracan.json").read_text())
    cfg["salida"] = folder
    config_file = Path(folder) / "config.json"
    config_file.write_text(json.dumps(cfg))
    subprocess.run([sys.executable, str(ROOT / "cad/generar_soporte.py"),
                    "--config", str(config_file)], check=True, capture_output=True, text=True)
    for name in ("base", "mastil", "carro", "calibracion"):
        same_geometry(trimesh.load_mesh(old_out / (name + ".stl")),
                      trimesh.load_mesh(Path(folder) / "3d" / (name + ".stl")))
print("PASS: cinco STL, GLB en metros, compatibilidad y cuatro geometrías originales conservadas")
