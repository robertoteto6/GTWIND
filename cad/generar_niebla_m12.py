"""M12: N3 candidate tails and a straight ambient inlet on immutable M11.

STL in mm, scene in m. No commercial fit, sealing or aerosol validation.
"""
import copy
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
import trimesh
from recorridos_c3 import fillet_path, envelope

ROOT = Path(__file__).resolve().parents[1]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def dump(p, value):
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')


def union(*meshes):
    return trimesh.boolean.union(list(meshes), engine='manifold')


def cut(mesh, *voids):
    return trimesh.boolean.difference([mesh, *voids], engine='manifold')


def box(size, start):
    v = trimesh.creation.box(extents=size)
    v.apply_translation(np.asarray(start) + np.asarray(size) / 2)
    return v


def cylinder(d, length, start, direction=(0, 0, 1)):
    v = trimesh.creation.cylinder(radius=d / 2, height=length, sections=40)
    v.apply_translation((0, 0, length / 2))
    v.apply_transform(trimesh.geometry.align_vectors((0, 0, 1), direction))
    v.apply_translation(start)
    return v


def inputs(c):
    for entry in c['fuentes']:
        if sha(ROOT / entry['ruta']) != entry['sha256']:
            raise ValueError('Fuente cambiada: ' + entry['ruta'])
    source = ROOT / c['fuente_geometria']
    cat = json.loads((source / 'catalogo.json').read_text())
    assert cat['revision'] == 'C3-M11'
    old_report = json.loads((source / 'verificacion-montaje.json').read_text())
    assert old_report['pruebas_digitales_superadas']
    study = json.loads((ROOT / 'outputs/c3-niebla-20261007/analisis-niebla.json').read_text())
    tails = next(v['colas_mm'] for v in study['variantes'] if v['id'] == 'redondeado')
    assert c['colas_mm'] == tails and c['longitud_cola_mm'] == 13
    assert len(tails) == 5 and all(0 < d <= 3.2 for d in tails)
    world = {}
    for i in cat['instancias']:
        p = next(p for p in cat['piezas'] if p['archivo'] == i['pieza'] + '.stl')
        path = source / '3d' / p['archivo']
        if sha(path) != p['sha256']:
            raise ValueError('STL cambiado: ' + p['archivo'])
        v = trimesh.load_mesh(path)
        v.apply_transform(i['stl_a_mundo_mm'])
        world[i['id']] = v
    scene = trimesh.load(source / '3d/vitrina-ensamblada.glb', force='scene')
    refs = {}
    for n in scene.graph.nodes_geometry:
        if n.startswith('ref_'):
            t, g = scene.graph[n]
            v = scene.geometry[g].copy()
            v.apply_transform(t)
            v.apply_scale(1000)
            refs[n] = v
    return cat, world, refs


def nozzle(y, z, tail):
    # Preserve M10/M11 exterior, barb, flange and elbow. Only the 13 mm
    # tail changes; its sharp transition is a candidate, not a calibrated K.
    p, t, info = fillet_path([[38, y, z - 22], [38, y, z], [53, y, z]], 8)
    v = union(envelope(p, t, 4), cylinder(6.4, 5.5, (38, y, z - 27)),
              cylinder(4.4, 8, (38, y, z - 35)), cylinder(6, 2, (47, y, z), (1, 0, 0)))
    profile = np.array([[0, 0], [2.2, 0], [2.4, .8], [2.2, 1.2], [0, 1.2]])
    for dz in (z - 33, z - 30):
        barb = trimesh.creation.revolve(profile, sections=40)
        barb.apply_translation((38, y, dz))
        v = union(v, barb)
    return cut(v, envelope(p, t, 2), cylinder(tail, 13.1, (38, y, z - 35.1)),
               cylinder(2, .3, (52.9, y, z), (1, 0, 0)))


def main():
    c = json.loads((ROOT / 'data/c3-niebla-cad.json').read_text())
    old, world, refs = inputs(c)
    out = ROOT / c['salida']
    (out / '3d').mkdir(parents=True, exist_ok=True)
    changed = {'campana_deposito', 'base_1_2'}
    nozzles = copy.deepcopy(old['boquillas_desmontables'])
    for n, d in zip(nozzles, c['colas_mm']):
        if d != n['paso_cuerpo_mm']:
            world[n['id']] = nozzle(*n['punta_mm'][1:], d)
            changed.add(n['id'])
        n.update(paso_espiga_mm=d, paso_cuerpo_mm=d, longitud_cola_total_mm=13,
                 diametro_candidato=True, ensayo_fisico=False)
    e = c['entrada']
    a, b = np.asarray(e['camara_mm']), np.asarray(e['ambiente_mm'])
    delta = b - a
    length = float(np.linalg.norm(delta))
    axis = delta / length
    assert length == e['longitud_recta_mm'] == 30
    tube = cylinder(e['exterior_mm'], length, a, axis)
    void = cylinder(e['interior_mm'], length + 3.2, a - 3.1 * axis, axis)
    world['campana_deposito'] = cut(union(world['campana_deposito'], tube), void)
    slot = e['ranura_base']
    world['base_1_2'] = cut(world['base_1_2'], box(slot['dimensiones_mm'], slot['origen_mm']))
    inlet_probe = cylinder(3.6, length, a, axis)
    inlet_probe.visual.vertex_colors = [224, 159, 48, 255]
    refs['ref_entrada_aire_N4'] = inlet_probe
    cat = copy.deepcopy(old)
    source = ROOT / c['fuente_geometria']
    parts, instances, same = [], [], []
    oldparts = {p['archivo']: p for p in old['piezas']}
    oldinstances = {i['id']: i for i in old['instancias']}
    src = trimesh.load(source / '3d/vitrina-ensamblada.glb', force='scene')
    scene = trimesh.Scene()
    for n, v in world.items():
        assert v.is_volume and len(v.split()) == 1, n
        path = out / '3d' / (n + '.stl')
        if n not in changed:
            shutil.copyfile(source / '3d' / path.name, path)
            part = copy.deepcopy(oldparts[path.name])
            inst = copy.deepcopy(oldinstances[n])
            same.append(path.name)
        else:
            origin = v.bounds[0]
            local = v.copy()
            local.apply_translation(-origin)
            local.export(path)
            matrix = np.eye(4)
            matrix[:3, 3] = origin
            group = oldinstances[n]['grupo']
            part = dict(archivo=path.name, cantidad=1, grupo=group,
                        envolvente_impresion_mm=v.extents.round(4).tolist(),
                        volumen_solido_mm3=round(float(v.volume), 3), sha256=sha(path))
            inst = dict(id=n, pieza=n, grupo=group, stl_a_mundo_mm=matrix.tolist())
            v.visual.vertex_colors = [44, 156, 174, 255] if n.startswith('boquilla') else [68, 135, 176, 255]
        parts.append(part)
        instances.append(inst)
        if n not in changed:
            # Match the existing scene's colors rather than STL default gray.
            _, g = src.graph[n]
            v.visual.vertex_colors = src.geometry[g].visual.vertex_colors[0]
        scene.add_geometry(v, node_name=n, geom_name=n)
    for n, v in refs.items():
        scene.add_geometry(v, node_name=n, geom_name=n)
    scene.apply_scale(.001)
    scene.metadata['units'] = 'm'
    scene.export(out / '3d/vitrina-ensamblada.glb')
    cat.update(revision=c['revision'], estudio=c['estudio'], geometria_fuente=c['fuente_geometria'],
               sha256_catalogo_fuente=sha(source / 'catalogo.json'), piezas=parts, instancias=instances,
               piezas_m11_identicas=same, piezas_m12_cambiadas=sorted(changed),
               boquillas_desmontables=nozzles, entrada_aire=e, ventilacion_deposito_modelada=True,
               ventilacion_deposito_validada=False, fabricacion_liberada=False, sellado_validado=False,
               alcance='Candidato N4 integrado sobre M11: colas y entrada recta. Solo geometría digital.')
    cat['piezas_m10_identicas'] = [n for n in old['piezas_m10_identicas'] if n in same]
    cat['referencias_no_imprimir'].append(dict(id='ref_entrada_aire_N4', limites_mm=inlet_probe.bounds.round(4).tolist(),
                                              nota='Sonda interior de aire; no imprimir'))
    coupon = old['cupon_fuera_del_montaje']['archivo']
    shutil.copyfile(source / '3d' / coupon, out / '3d' / coupon)
    dump(out / 'catalogo.json', cat)
    print(json.dumps(dict(revision=c['revision'], piezas=len(parts), conservadas=len(same), cambiadas=sorted(changed))))


if __name__ == '__main__':
    main()
