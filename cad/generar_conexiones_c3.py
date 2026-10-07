"""N2: removable cartridge manifold, tested as an interface candidate in M9.

The five wide routes, mounting feet, reservoir ventilation and terminal nozzles
are not implemented by this module. It never replaces the M9 assembly.
"""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

import generar_montaje_c3 as m
from generar_extremos_c3 import joint, insertions

ROOT = Path(__file__).resolve().parents[1]
C = json.loads((ROOT / 'data/c3-conexiones.json').read_text())
OUT = ROOT / C['salida']


def ring(outer, inner, length, p, direction):
    return m.cut(m.cylinder(outer, length, p, direction),
                 m.cylinder(inner, length + .2, np.asarray(p) - .1 * np.asarray(direction), direction))


def cartridge(x):
    # Rigid shoulder, socket insertion, and a hose barb. The 3.2 mm lumen
    # in the 8 mm barb is explicit: a 4 mm tube ID does not imply 4 mm here.
    solid = m.union(m.cylinder(6.4, 13, (x, 83, 64), (0, 1, 0)),
                    m.cylinder(10, 2, (x, 87, 64), (0, 1, 0)),
                    m.cylinder(4.4, 8, (x, 75, 64), (0, 1, 0)))
    # Two nominal barbs, not a validated flexible-hose interference fit.
    for y in (77, 80):
        profile = np.array([[0, 0], [2.2, 0], [2.4, .8], [2.2, 1.2], [0, 1.2]])
        solid = m.union(solid, m.transform(trimesh.creation.revolve(profile, sections=40),
                                         (x, y, 64), (0, 1, 0)))
    return m.cut(solid, m.cylinder(3.2, 8.2, (x, 74.9, 64), (0, 1, 0)),
                 m.cylinder(4, 13.2, (x, 83, 64), (0, 1, 0)))


def reflection(mesh):
    # 180 degrees about Z, mapping the cartridge to the back face at X=100.
    v = mesh.copy()
    mat = np.diag([-1., -1., 1., 1.]); mat[0, 3] = 100 + C['centro_entrada_x_mm']; mat[1, 3] = 222
    v.apply_transform(mat)
    return v


def main():
    for e in C['fuentes']:
        assert hashlib.sha256((ROOT / e['ruta']).read_bytes()).hexdigest() == e['sha256'], e['ruta']
    # All mechanical globals are scoped to this new output, never to M9.
    m.C = C; m.OUT = OUT; m.world.clear(); m.groups.clear(); m.refs.clear(); m.fixations.clear()
    insertions.clear()
    xs = C['centros_puertos_frontales_x_mm']; inlet_x = C['centro_entrada_x_mm']
    body = m.box((70, 42, 17.5), (44, 90, 51.5))
    lid = m.box((70, 42, 3), (44, 90, 69))
    body = m.cut(body, m.box((54, 22, 10), (50, 104, 60)))
    for x in xs:
        body = m.cut(body, m.cylinder(6.8, 7, (x, 89, 64), (0, 1, 0)),
                     m.cylinder(4.4, 10, (x, 96, 64), (0, 1, 0)))
    body = m.cut(body, m.cylinder(6.8, 7, (inlet_x, 133, 64), (0, -1, 0)),
                 m.cylinder(4.4, 8, (inlet_x, 126, 64), (0, -1, 0)))
    front = m.box((64, 3, 18.5), (46, 84, 52))
    for x in xs:
        front = m.cut(front, m.cylinder(6.8, 3.2, (x, 83.9, 64), (0, 1, 0)))
    back = m.box((12, 3, 18.5), (inlet_x - 6, 135, 52))
    back = m.cut(back, m.cylinder(6.8, 3.2, (inlet_x, 134.9, 64), (0, 1, 0)))
    for i, (x, edge) in enumerate(((52, 44), (100, 114)), 1):
        body, front = joint(body, front, f'n2_reten_frontal_{i}', 'retencion_cartuchos',
                            (x, 84, 55.5), (0, 1, 0), 16, 11.1, 0, edge,
                            ['módulo fuera de la vitrina y tubos retirados'])
    body, back = joint(body, back, 'n2_reten_entrada', 'retencion_cartuchos',
                       (inlet_x, 138, 55.5), (0, -1, 0), 16, 11.1, 0, 114,
                       ['módulo fuera de la vitrina y tubo común retirado'])
    for i, (x, y, edge) in enumerate(((46, 102, 132), (110, 122, 132)), 1):
        body, lid = joint(body, lid, f'n2_tapa_{i}', 'tapa_distribuidor',
                         (x, y, 72), (0, 0, -1), 10, 6.1, 1, edge,
                         ['módulo fuera de la vitrina, tapa retirada para cargar tuercas'])
    gasket = m.cut(m.box((58, 26, 1), (48, 102, 68.5)),
                   m.box((54, 22, 1.2), (50, 104, 68.4)))
    body = m.cut(body, gasket); lid = m.cut(lid, gasket)
    m.world.update(n2_distribuidor=body, n2_tapa=lid, n2_reten_frontal=front, n2_reten_entrada=back)
    m.refs['ref_n2_junta_tapa'] = gasket
    for i, x in enumerate(xs, 1):
        m.world[f'n2_cartucho_T{i}'] = cartridge(x)
        m.refs[f'ref_n2_junta_T{i}'] = ring(10, 6.8, 1, (x, 89, 64), (0, 1, 0))
    m.world['n2_cartucho_COMUN'] = reflection(cartridge(100))
    m.refs['ref_n2_junta_COMUN'] = reflection(ring(10, 6.8, 1, (100, 89, 64), (0, 1, 0)))
    (OUT / '3d').mkdir(parents=True, exist_ok=True)
    scene = trimesh.Scene(); parts = []; instances = []
    for n, v in m.world.items():
        assert v.is_volume and len(v.split()) == 1, n
        offset = v.bounds[0].copy(); stl = v.copy(); stl.apply_translation(-offset)
        path = OUT / '3d' / (n + '.stl'); stl.export(path)
        mat = np.eye(4); mat[:3, 3] = offset
        parts.append(dict(archivo=path.name, cantidad=1, sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                          envolvente_mm=v.extents.tolist(), volumen_mm3=float(v.volume)))
        instances.append(dict(id=n, pieza=n, stl_a_mundo_mm=mat.tolist()))
        v.visual.vertex_colors = [32, 132, 145, 255] if 'cartucho' in n else [56, 64, 74, 255]
        scene.add_geometry(v, node_name=n, geom_name=n)
    for n, v in m.refs.items():
        v.visual.vertex_colors = [177, 187, 198, 255] if 'fijacion' in n else [192, 139, 68, 255]
        scene.add_geometry(v, node_name=n, geom_name=n)
    scene.apply_scale(.001); scene.export(OUT / '3d' / 'modulo-conexiones.glb')
    cat = dict(revision=C['revision'], unidades_stl='mm', unidades_glb='m', piezas=parts, instancias=instances,
               fijaciones=m.fixations, inserciones_tuercas=insertions, fuentes=C['fuentes'],
               referencia_contexto='C3-M9', modifica_m9=False, rutas_anchas_integradas=False,
               anclajes_vitrina_modelados=False, ventilacion_deposito_modelada=False,
               sellado_validado=False, retencion_tubo_flexible_validada=False, ensayos_fisicos=0,
               interfaces={f'T{i}': dict(cara_mm=[x, 90, 64], entrada_tubo_mm=[x, 75, 64],
                                        direccion_hacia_cuerpo=[0, 1, 0]) for i, x in enumerate(xs, 1)})
    cat['interfaces']['COMUN'] = dict(cara_mm=[inlet_x, 132, 64], entrada_tubo_mm=[inlet_x, 147, 64],
                                     direccion_hacia_cuerpo=[0, -1, 0])
    cat['pasos'] = dict(socket_mm=6.8, cuerpo_mm=4.4, cartucho_mm=4, espiga_mm=3.2,
                        longitud_espiga_mm=8, espiga_exterior_maximo_mm=4.8,
                        tubo_nominal_mm=[6, 4], ajuste_elastico_ensayado=False)
    (OUT / 'catalogo.json').write_text(json.dumps(cat, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'revision': C['revision'], 'piezas_candidatas': len(parts), 'pares_m3': len(m.fixations),
                      'modifica_m9': False, 'salida': str(OUT)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
