"""A13-C3 comparative screening of air-circuit revisions on the registered M12.

Each variant is the A12 dry-air domain of M12 with declared passage envelopes,
material cuts and generated elements. CAD/STL in mm, calculation in SI. All
variants share car, mesh level, numerics and an imposed discharge flow, so the
study reports differences between variants: one coarse mesh, no mesh contrast,
no measured fan curve and no physical validation. M12/N4 and E1 are inputs,
never regeneration targets; no part is designed or released here.
"""
from concurrent.futures import ThreadPoolExecutor
import copy
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
CONFIG = 'data/revision-circuito-a13.json'
OUTPUT = 'outputs/revision-circuito-a13-20261011'
PACKAGE, FAILED = 'revision-circuito-a13.zip', 'cribado-fallido-a13.zip'
SOURCES = ('gtwind.py', 'cad/revision_circuito_a13.py', 'cad/circuito_aire_a12.py', 'cad/geometria_cfd_a12.py',
           'cad/openfoam_a12.py', 'cad/postproceso_cfd_a12.py', 'cad/visor_revision_a13.html',
           'tests/revision_a13_test.py', 'tests/revision_a13_visor_test.cjs',
           'docs/47-revision-circuito-aire-a13.md')
PORTS = ('entrada', 'salida', 'T1', 'T2', 'T3', 'T4', 'T5', 'paredes')
LISTS = ('envolventes_retiradas', 'envolventes_anadidas', 'cortes_material_mm', 'piezas_retiradas',
         'herrajes_retirados_mm', 'elementos')
FAN_THROAT = (112, [320, 120, 29.9], [320, 120, 62.1])  # same nominal throat as A12
EXTERIOR = ([-1, 0, 0], [400.5, 240, 210])
CHAMBER = (.225, .117)  # free section between glass panels, m
A12_GEOMETRY = 'outputs/circuito-aire-a12-20261010/geometria-registrada.json'  # control parity
BIG = 1e4

# Open-area audit of the air domain without car, mm: (id, axis, coordinates, window low,
# window high, nominal envelope the stretch belongs to). Several coordinates report the
# smallest area of that stretch; a variant without that envelope has no such stretch.
AREAS = (
    ('subida', 2, (30, 50, 70, 80, 86, 88), (-BIG, -BIG, -BIG), (26, BIG, BIG), 'subida_entrada'),
    ('colector_frontal', 2, (100, 150), (-BIG, -BIG, -BIG), (13, BIG, BIG), 'plenum_entrada'),
    ('panal', 0, (20,), (-BIG, -BIG, 88.5), (BIG, BIG, BIG), None),
    ('camara', 0, (200,), (-BIG, -BIG, 88.5), (BIG, BIG, BIG), 'camara'),
    ('rejilla', 0, (377,), (-BIG, -BIG, 88.5), (BIG, BIG, BIG), 'plenum_salida'),
    ('descenso', 2, (92, 90, 88, 86, 80, 70), (370, -BIG, -BIG), (BIG, BIG, BIG), 'descenso_salida'),
    ('colector', 0, (372,), (-BIG, -BIG, 60), (BIG, BIG, 88.4), 'colector_superior'),
    ('garganta', 2, (45,), (255, -BIG, -BIG), (385, BIG, BIG), None),
    ('descarga', 0, (390,), (-BIG, -BIG, -BIG), (BIG, BIG, 31), 'descarga_inferior'),
)

# Flow sections read from computed fields, m: (id, point, normal along the intended
# flow, window on x, y, z). A section without net flow in a variant is reported as null.
EVERY = (-1, 1)
SECTIONS = (
    ('subida', [.01, .12, .086], [0, 0, 1], ((-1, .026), EVERY, EVERY)),
    ('colector_frontal', [.008, .12, .15], [0, 0, 1], ((-1, .013), EVERY, EVERY)),
    ('tras_panal', [.0265, .12, .15], [1, 0, 0], (EVERY, EVERY, (.09, 1))),
    ('camara_065', [.065, .12, .15], [1, 0, 0], (EVERY, EVERY, (.09, 1))),
    ('camara_100', [.10, .12, .15], [1, 0, 0], (EVERY, EVERY, (.09, 1))),
    ('camara_150', [.15, .12, .15], [1, 0, 0], (EVERY, EVERY, (.09, 1))),
    ('camara_200', [.20, .12, .15], [1, 0, 0], (EVERY, EVERY, (.09, 1))),
    ('camara_250', [.25, .12, .15], [1, 0, 0], (EVERY, EVERY, (.09, 1))),
    ('camara_300', [.30, .12, .15], [1, 0, 0], (EVERY, EVERY, (.09, 1))),
    ('antes_rejilla', [.372, .12, .15], [1, 0, 0], (EVERY, EVERY, (.09, 1))),
    ('tras_rejilla', [.382, .12, .15], [1, 0, 0], (EVERY, EVERY, (.09, 1))),
    ('descenso', [.386, .12, .088], [0, 0, -1], ((.370, 1), EVERY, EVERY)),
    ('colector', [.372, .12, .075], [-1, 0, 0], (EVERY, EVERY, (.06, .0885))),
    ('garganta_superior', [.32, .12, .060], [0, 0, -1], ((.256, .384), (.06, .18), EVERY)),
    ('garganta_inferior', [.32, .12, .032], [0, 0, -1], ((.256, .384), (.06, .18), EVERY)),
    ('descarga', [.385, .12, .016], [1, 0, 0], (EVERY, EVERY, (-1, .031))),
)
CAR_ZONE = ('camara_065', 'camara_100', 'camara_150', 'camara_200', 'camara_250', 'camara_300')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def dump(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n')


def union(meshes):
    return trimesh.boolean.union(list(meshes), engine='manifold')


def difference(meshes):
    return trimesh.boolean.difference(list(meshes), engine='manifold')


def checked_box(entry, label):
    low, high = np.array(entry['minimo_mm'], float), np.array(entry['maximo_mm'], float)
    if (low.shape != (3,) or high.shape != (3,) or not np.isfinite([low, high]).all() or np.any(high <= low)
            or np.any(low < EXTERIOR[0]) or np.any(high > EXTERIOR[1])):
        raise ValueError(label + ': caja inválida o fuera del exterior 400 × 240 × 210 mm')
    return low, high


def expand(config):
    """Resolve `combina` so that every variant carries its own complete declaration."""
    declared = {v['id']: v for v in config['variantes']}
    if len(declared) != len(config['variantes']):
        raise ValueError('A13: variantes duplicadas')
    result = []
    for variant in config['variantes']:
        full = copy.deepcopy(variant)
        for name in variant.get('combina', []):
            if name not in declared or 'combina' in declared[name] or declared[name]['control']:
                raise ValueError('A13: combinación inválida en ' + variant['id'])
            for key in LISTS:
                full[key] = full.get(key, []) + copy.deepcopy(declared[name].get(key, []))
            shared = set(full.get('refinamiento_mm', {})) & set(declared[name].get('refinamiento_mm', {}))
            if shared:
                raise ValueError('A13: refinamiento repetido al combinar: ' + ', '.join(sorted(shared)))
            full.setdefault('refinamiento_mm', {}).update(copy.deepcopy(declared[name].get('refinamiento_mm', {})))
        result.append(full)
    return result


def resolve(root=ROOT):
    """Validated A13 configuration and the pinned A12 configuration it inherits from."""
    import circuito_aire_a12 as a12
    c = read(root / CONFIG)
    if (c['revision'] != 'A13-C3' or c['mecanica'] != 'C3-M12' or c['electronica_referencia'] != 'C3-E1'
            or c['estudio_base'] != 'A12-C3' or c['configuracion_base'] != a12.CONFIG or c['salida'] != OUTPUT
            or any(c[k] is not False for k in ('sustituye_montaje', 'fabricacion_liberada', 'niebla_habilitada',
                                               'validacion_fisica', 'cad_piezas_candidatas'))
            or c['diseno_seleccionado'] is not None):
        raise ValueError('A13: referencias o permisos incompatibles')
    if any(v is not None for v in c['medidas'].values()):
        raise ValueError('A13: las medidas reales requieren expediente de ensayo')
    listed = {e['ruta'] for e in c['fuentes']}
    required = {a12.CONFIG, c['ventilador_nominal']['fuente_proyecto'], A12_GEOMETRY}
    if not required <= listed or len(listed) != len(c['fuentes']):
        raise ValueError('A13: cierre de fuentes incompleto')
    for e in c['fuentes']:
        path = (root / e['ruta']).resolve()
        if not path.is_relative_to(root.resolve()) or not path.is_file() or sha(path) != e['sha256']:
            raise ValueError('Fuente A13 cambiada o ausente: ' + e['ruta'])
    c12 = a12.resolve(root)
    if not {e['ruta'] for e in c12['fuentes']} <= listed:
        raise ValueError('A13 debe fijar también las fuentes de A12')
    condition = c['condicion']
    if (condition['velocidad_equivalente_m_s'] not in c12['fisica']['velocidades_equivalentes_m_s']
            or condition['malla'] not in c12['mallas']['nombres'] or condition['coche'] != 'HISTORICA'
            or condition['modelo'] != c12['fisica']['modelo_principal']
            or not isinstance(condition['iteraciones'], int) or isinstance(condition['iteraciones'], bool)
            or condition['iteraciones'] < 2 * c['criterios']['ventana_estabilizacion']):
        raise ValueError('A13: condición de cribado fuera del plan A12')
    for key, value in c['criterios'].items():
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
            raise ValueError('A13: criterio numérico inválido: ' + key)
    if (c['criterios']['error_balance_max'] > c12['criterios']['error_balance_max']
            or c['criterios']['error_caudal_individual_max'] > c12['criterios']['error_caudal_individual_max']
            or c['criterios']['deriva_presion_max'] > .05 or c['criterios']['factor_diferencia_minima'] < 5):
        raise ValueError('A13: no relajar los criterios de cribado declarados')
    variants = expand(c)
    if (not variants or variants[0]['id'] != 'REF' or variants[0]['control'] is not True
            or any(variants[0].get(k) for k in LISTS + ('refinamiento_mm',))
            or sum(v['control'] is True for v in variants) != 1):
        raise ValueError('A13: la primera variante debe ser el control M12 sin cambios')
    for v in variants:
        if not re.fullmatch(r'[A-Z0-9]{2,8}', v['id']):
            raise ValueError('A13: identificador de variante inválido')
        for key in ('envolventes_anadidas', 'cortes_material_mm', 'herrajes_retirados_mm'):
            for entry in v.get(key, []):
                checked_box(entry, v['id'] + '/' + key)
        if set(v.get('refinamiento_mm', {})) - {'enderezador', 'rejilla'}:
            raise ValueError('A13: zona de refinamiento desconocida en ' + v['id'])
        for entry in v.get('refinamiento_mm', {}).values():
            checked_box(entry, v['id'] + '/refinamiento')
    fan = read(root / c['ventilador_nominal']['fuente_proyecto'])[c['ventilador_nominal']['clave']]
    for key in ('caudal_libre_m3_h', 'presion_estatica_maxima_mm_h2o'):
        if not isinstance(fan[key], (int, float)) or not math.isfinite(fan[key]) or fan[key] <= 0:
            raise ValueError('A13: dato nominal del ventilador inválido')
    return c, c12, variants


def numerics_config(c, c12):
    """A12 physics, mesh and schemes; only the screening length differs."""
    cfg = copy.deepcopy(c12)
    cfg['criterios']['iteraciones_max'] = c['condicion']['iteraciones']
    return cfg


def setting(c, c12, registered, variant):
    u = c['condicion']['velocidad_equivalente_m_s']
    main = CHAMBER[0] * CHAMBER[1] * u
    flows = registered['caudales_boquillas_m3_s']
    return dict(id='A13-' + variant['id'], u=u, modelo=c['condicion']['modelo'],
                malla=c12['mallas']['nombres'].index(c['condicion']['malla']), variante=variant['id'],
                caudal_principal_m3_s=main, caudales_boquillas_m3_s=flows,
                caudal_fan_m3_s=main + sum(flows), medidas=None)


# --- Geometry -------------------------------------------------------------

def manifold(mesh):
    import manifold3d
    raw = manifold3d.Mesh(np.asarray(mesh.vertices, dtype=np.float32), np.asarray(mesh.faces, dtype=np.uint32))
    raw.merge()
    solid = manifold3d.Manifold(raw)
    if solid.status() != manifold3d.Error.NoError:
        raise ValueError('Sólido no válido para medir secciones')
    return solid


def open_area(solid, axis, coordinate, low=(-BIG,) * 3, high=(BIG,) * 3, thickness=.2):
    """Area in mm² of a plane through a solid: volume of a thin slab divided by its thickness."""
    import manifold3d
    low, high = list(low), list(high)
    low[axis], high[axis] = coordinate - thickness / 2, coordinate + thickness / 2
    slab = manifold3d.Manifold.cube([b - a for a, b in zip(low, high)]).translate(low)
    return (solid ^ slab).volume() / thickness


def envelope(variant):
    from geometria_cfd_a12 import box, cylinder, nominal_envelopes
    declared, _ = nominal_envelopes()
    removed = set(variant.get('envolventes_retiradas', []))
    if removed - {name for name, _, _ in declared}:
        raise ValueError('Envolvente nominal desconocida en ' + variant['id'])
    boxes = [(name, a, b) for name, a, b in declared if name not in removed]
    boxes += [(e['id'], e['minimo_mm'], e['maximo_mm']) for e in variant.get('envolventes_anadidas', [])]
    if len({name for name, _, _ in boxes}) != len(boxes):
        raise ValueError('Envolvente duplicada en ' + variant['id'])
    return boxes, union([box(a, b) for _, a, b in boxes] + [cylinder(*FAN_THROAT)])


def slatted_grille(e):
    """Plate with horizontal slots between vertical ribs, as the registered M12 grille."""
    from geometria_cfd_a12 import box
    (x0, y0, z0), (x1, y1, z1) = e['minimo_mm'], e['maximo_mm']
    edges = [y0 + e['margen_y_mm']]
    for y in sorted(e['nervios_y_mm']):
        edges += [y - e['espesor_nervio_mm'] / 2, y + e['espesor_nervio_mm'] / 2]
    edges.append(y1 - e['margen_y_mm'])
    if any(b <= a for a, b in zip(edges, edges[1:])) or e['hueco_mm'] >= e['paso_mm']:
        raise ValueError('Rejilla: nervios o lamas incompatibles')
    slots = []
    for i in range(e['huecos']):
        low = e['primer_hueco_z_mm'] + i * e['paso_mm']
        if low <= z0 or low + e['hueco_mm'] >= z1:
            raise ValueError('Rejilla: hueco fuera de la placa')
        slots += [box([x0 - 1, a, low], [x1 + 1, b, low + e['hueco_mm']]) for a, b in zip(edges[::2], edges[1::2])]
    open_mm2 = sum(b - a for a, b in zip(edges[::2], edges[1::2])) * e['hueco_mm'] * e['huecos']
    return difference([box(e['minimo_mm'], e['maximo_mm'])] + slots), dict(
        id=e['id'], tipo=e['tipo'], area_abierta_nominal_mm2=open_mm2, clasificacion='geometria_candidata')


def stretched_honeycomb(e, world):
    """Registered straightener section, extruded over a new depth. Fails if it is not prismatic."""
    from geometria_cfd_a12 import box
    a, b = e['tramo_origen_x_mm']
    low, high = e['ventana_min_yz_mm'], e['ventana_max_yz_mm']
    source = union([world[name] for name in e['piezas_origen']])
    slab = trimesh.boolean.intersection([source, box([a, *low], [b, *high])], engine='manifold')
    solid = manifold(slab)
    areas = [open_area(solid, 0, x) for x in (a + .3, (a + b) / 2, b - .3)]
    if (min(areas) <= 0 or max(areas) - min(areas) > 1e-3 * max(areas)
            or not math.isclose(slab.volume, areas[1] * (b - a), rel_tol=2e-3)):
        raise ValueError('Tramo de panal registrado no prismático')
    x0, x1 = e['destino_x_mm']
    scale = (x1 - x0) / (b - a)
    transform = np.eye(4)
    transform[0, 0], transform[0, 3] = scale, x0 - a * scale
    slab.apply_transform(transform)
    window = (high[0] - low[0]) * (high[1] - low[1])
    return slab, dict(id=e['id'], tipo=e['tipo'], longitud_mm=x1 - x0,
                      area_abierta_nominal_mm2=window - areas[1], porosidad=1 - areas[1] / window,
                      clasificacion='geometria_candidata')


def load_base(root, c12):
    """Registered M12 inputs shared by every variant, loaded once."""
    from geometria_cfd_a12 import car_mesh, load_registered, nozzle_fill
    cat, world, sources, material_refs = load_registered(root, c12, sha)
    mini = read(root / c12['miniatura'])
    old = read(root / 'data/simulacion-humo-a6.json')
    reserve = next(r['limites_mm'] for r in cat['referencias_no_imprimir'] if r['id'] == 'ref_coche_reserva')
    position = [reserve[0][0], (reserve[0][1] + reserve[1][1]) / 2, reserve[0][2]]
    car = car_mesh(mini['estimacion_historica']['dimensiones_mm'], position, old['settings']['profile'])
    # Route, connector and module reserves are not obstacles to air, but a new
    # passage must not run through them: keep them for the interference report.
    folder = root / 'outputs/c3-entrada-boquillas-20261007'
    scene = trimesh.load(folder / '3d/vitrina-ensamblada.glb', force='scene')
    reserves = {}
    for ref in cat['referencias_no_imprimir']:
        name = ref['id']
        if name in world or name in ('ref_coche_reserva', 'ref_ventilador') or name not in scene.graph.nodes_geometry:
            continue
        transform, key = scene.graph[name]
        mesh = scene.geometry[key].copy()
        mesh.apply_transform(transform)
        mesh.apply_scale(1000)  # GLB world m -> CAD mm, exactly once.
        reserves[name] = mesh
    return dict(catalogo=cat, world=world, fuentes=sources, referencias_materiales=material_refs,
                impresas=[i['id'] for i in cat['instancias']], coche=car, posicion_coche=position,
                dimensiones_coche=mini['estimacion_historica']['dimensiones_mm'],
                rellenos=[nozzle_fill(n) for n in cat['boquillas_desmontables']],
                boquillas=cat['boquillas_desmontables'], reservas=reserves)


def overlap(a, b):
    return bool(np.all(a[0] < b[1]) and np.all(b[0] < a[1]))


def domain(variant, base):
    """Air domain of one variant, its boundary patches and what it changes in the registered assembly."""
    from geometria_cfd_a12 import box, partition_boundary
    boxes, flow = envelope(variant)
    cuts = [box(k['minimo_mm'], k['maximo_mm']) for k in variant.get('cortes_material_mm', [])]
    retired = set(variant.get('piezas_retiradas', []))
    if retired - set(base['impresas']):
        raise ValueError('Pieza retirada desconocida en ' + variant['id'])
    hardware = [checked_box(k, 'herrajes') for k in variant.get('herrajes_retirados_mm', [])]
    material, changed, moved, inside = [], [], [], []
    for name, mesh in base['world'].items():
        if name in retired:
            changed.append(dict(id=name, accion='retirada', volumen_original_mm3=float(mesh.volume),
                                volumen_retirado_mm3=float(mesh.volume)))
            continue
        if name in base['impresas']:
            hit = [k for k in cuts if overlap(mesh.bounds, k.bounds)]
            if hit:
                trimmed = difference([mesh] + hit)
                left = float(trimmed.volume) if len(trimmed.faces) else 0.
                if mesh.volume - left > 1e-3:
                    changed.append(dict(id=name, accion='recortada', volumen_original_mm3=float(mesh.volume),
                                        volumen_retirado_mm3=float(mesh.volume - left)))
                    if not left:
                        continue
                    mesh = trimmed
        elif name.startswith('ref_fijacion_'):
            centre = mesh.bounds.mean(axis=0)
            if any(np.all(centre >= a) and np.all(centre <= b) for a, b in hardware):
                moved.append(name)
                continue
            # Hardware whose host material is cut stays as an obstacle and is reported.
            hit = [k for k in cuts if overlap(mesh.bounds, k.bounds)]
            if hit and mesh.is_volume:
                common = trimesh.boolean.intersection([mesh, union(hit) if len(hit) > 1 else hit[0]], engine='manifold')
                if len(common.faces) and common.volume > 1:
                    inside.append(name)
        material.append(mesh)
    elements = []
    for e in variant.get('elementos', []):
        if e['tipo'] == 'rejilla_lamas':
            mesh, note = slatted_grille(e)
        elif e['tipo'] == 'panal_prolongado':
            mesh, note = stretched_honeycomb(e, base['world'])
        else:
            raise ValueError('Elemento candidato desconocido: ' + str(e['tipo']))
        if not mesh.is_volume:
            raise ValueError('Elemento candidato no cerrado: ' + e['id'])
        material.append(mesh)
        elements.append(note)
    solid = union(material + base['rellenos'])
    empty = difference([flow, solid])
    components = empty.split(only_watertight=False, repair=False)
    exterior = max((m for m in components if m.volume > 0), key=lambda m: m.volume)
    # As in A12: every port must belong to the connected circuit; detached
    # material shells stay, closed voids and Boolean slivers are excluded.
    partition_boundary(exterior, base['boquillas'])
    retained = [exterior] + [m for m in components if m.volume < -1e-6]
    excluded = float(sum(abs(m.volume) for m in components if all(m is not r for r in retained)))
    empty = trimesh.util.concatenate(retained)
    fluid = difference([empty, base['coche']])
    if not fluid.is_watertight or not fluid.is_volume:
        raise ValueError('Dominio fluido no cerrado: ' + variant['id'])
    # Reserves crossed by a passage that M12 does not have there.
    added = [box(e['minimo_mm'], e['maximo_mm']) for e in variant.get('envolventes_anadidas', [])]
    conflicts = []
    if added:
        zone = union(added) if len(added) > 1 else added[0]
        for name, mesh in base['reservas'].items():
            if overlap(mesh.bounds, zone.bounds) and mesh.is_volume:
                common = trimesh.boolean.intersection([mesh, zone], engine='manifold')
                if len(common.faces) and common.volume > 1e-3:
                    conflicts.append(dict(id=name, volumen_comun_mm3=float(common.volume)))
    return dict(fluido=fluid, vacio=empty, parches=partition_boundary(fluid, base['boquillas']),
                envolventes=[dict(id=n, minimo_mm=list(a), maximo_mm=list(b)) for n, a, b in boxes],
                piezas_afectadas=changed, herrajes_a_reubicar=sorted(moved), herrajes_en_el_paso=sorted(inside),
                reservas_atravesadas=conflicts, elementos=elements, vacios_excluidos_mm3=excluded)


def audit(empty, envelopes):
    """Smallest open areas along the dry circuit, in mm²; null where the variant has no such stretch."""
    solid = manifold(empty)
    rows = []
    for name, axis, coordinates, low, high, required in AREAS:
        values = [open_area(solid, axis, x, low, high) for x in coordinates]
        best = int(np.argmin(values))
        exists = (required is None or required in envelopes) and values[best] > 1e-6
        rows.append(dict(id=name, eje='xyz'[axis], coordenada_mm=coordinates[best] if exists else None,
                         area_mm2=float(values[best]) if exists else None,
                         clasificacion='resultado_calculado_cad'))
    return rows


def prepare_geometry(root, c12, variants, out):
    """Variant domains as multi-patch surfaces plus the geometric report; no CFD involved."""
    base = load_base(root, c12)
    reference = read(root / A12_GEOMETRY)
    report = dict(revision='A13-C3', mecanica='C3-M12', unidades_superficies='mm', unidades_calculo='SI',
                  factor_stl_a_si=.001, coche=dict(variante='HISTORICA', dimensiones_mm=base['dimensiones_coche'],
                  posicion_cad_mm=base['posicion_coche'], clasificacion='supuesto'), variantes=[],
                  validacion_fisica=False, cad_piezas_candidatas=False)
    for variant in variants:
        result = domain(variant, base)
        folder = out / 'geometria' / variant['id']
        folder.mkdir(parents=True, exist_ok=True)
        ports = []
        for key, mesh in result['parches'].items():
            mesh.export(folder / (key + '.stl'), file_type='stl_ascii')
            ports.append(dict(id=key, area_m2=float(mesh.area) * 1e-6, limites_m=(mesh.bounds * .001).tolist(),
                              caras=len(mesh.faces), sha256=sha(folder / (key + '.stl'))))
        result['fluido'].export(folder / 'dominio.stl', file_type='stl_ascii')
        reloaded = manifold(trimesh.load_mesh(folder / 'dominio.stl', process=False))
        if not math.isclose(reloaded.volume(), result['fluido'].volume, rel_tol=1e-6):
            raise ValueError('Paridad de superficie exportada fallida: ' + variant['id'])
        entry = dict(id=variant['id'], nombre=variant['nombre'], control=variant['control'],
                     volumen_m3=float(result['fluido'].volume) * 1e-9, superficies=ports,
                     sha256=sha(folder / 'dominio.stl'), envolventes=result['envolventes'],
                     secciones_abiertas=audit(result['vacio'], {e['id'] for e in result['envolventes']}), piezas_afectadas=result['piezas_afectadas'],
                     herrajes_a_reubicar=result['herrajes_a_reubicar'],
                     herrajes_en_el_paso=result['herrajes_en_el_paso'],
                     reservas_atravesadas=result['reservas_atravesadas'], elementos=result['elementos'],
                     vacios_aislados_excluidos_mm3=result['vacios_excluidos_mm3'], aperturas_esperadas=7)
        if variant['control']:
            # The control must be the very domain A12 registered, not a lookalike.
            registered = next(v for v in reference['variantes'] if v['id'] == 'HISTORICA')
            areas = {p['id']: p['area_m2'] for p in registered['superficies']}
            if (not math.isclose(entry['volumen_m3'], registered['volumen_m3'], rel_tol=1e-9)
                    or any(not math.isclose(p['area_m2'], areas[p['id']], rel_tol=1e-9) for p in ports)):
                raise ValueError('El control A13 no reproduce el dominio registrado por A12')
            entry['paridad_con_a12'] = True
        report['variantes'].append(entry)
    dump(out / 'geometria-comparada.json', report)
    return report


# --- Cases ----------------------------------------------------------------

def apply_discharge(case, sett, patches):
    """A13 pumping on top of the A12 dictionaries: imposed discharge flow, no body force."""
    from openfoam_a12 import foam_file
    out = patches['salida']
    replacements = (
        ('0/U', out + ' { type pressureInletOutletVelocity; value uniform (0 0 0); }',
         out + ' { type flowRateOutletVelocity; volumetricFlowRate constant ' + str(sett['caudal_fan_m3_s'])
         + '; value uniform (0 0 0); }'),
        ('0/p', out + ' { type totalPressure; p0 uniform 0; value uniform 0; }', out + ' { type zeroGradient; }'),
        ('system/controlDict', 'functions { ',
         'functions { p_salida { type surfaceFieldValue; libs ("libfieldFunctionObjects.so");\n'
         '        writeControl timeStep; writeInterval 10; log false; patch ' + out
         + '; operation areaAverage; fields (p); writeFields false; }\n        '))
    for name, old, new in replacements:
        text = (case / name).read_text()
        if text.count(old) != 1:
            raise ValueError('Diccionario A12 inesperado al imponer el caudal: ' + name)
        (case / name).write_text(text.replace(old, new))
    foam_file(case / 'system/fvConstraints', '')


def refine(case, variant):
    from openfoam_a12 import vector
    path = case / 'system/snappyHexMeshDict'
    text = path.read_text()
    for name, entry in variant.get('refinamiento_mm', {}).items():
        new = (name + ' { type searchableBox; min ' + vector([v / 1000 for v in entry['minimo_mm']])
               + '; max ' + vector([v / 1000 for v in entry['maximo_mm']]) + '; }')
        text, count = re.subn(r'\b' + name + r' \{ type searchableBox; min \([^)]*\); max \([^)]*\); \}', new, text)
        if count != 1:
            raise ValueError('Zona de refinamiento no encontrada: ' + name)
    path.write_text(text)


def input_stamp(case):
    files = [case / 'caso.json', case / 'constant/physicalProperties', case / 'constant/momentumTransport']
    for folder in ('0', 'system', 'constant/triSurface'):
        files += [p for p in (case / folder).rglob('*') if p.is_file()]
    return {str(p.relative_to(case)): sha(p) for p in sorted(set(files))}


def prepare_case(case, cfg, sett, geometry, registered, variant):
    import openfoam_a12 as of
    for folder in ('0', 'system'):  # dictionaries are always regenerated from sources
        shutil.rmtree(case / folder, ignore_errors=True)
    of.prepare_case(case, cfg, sett, geometry, registered)
    refine(case, variant)
    apply_discharge(case, sett, {name: name for name in PORTS})
    dump(case / 'entrada-generada-huellas.json', input_stamp(case))


def prepare(root, c, c12, variants, out):
    import circuito_aire_a12 as a12
    geometry = prepare_geometry(root, c12, variants, out)
    registered = a12.derive(root, c12)
    cfg = numerics_config(c, c12)
    settings = [setting(c, c12, registered, v) for v in variants]
    for sett, variant in zip(settings, variants):
        prepare_case(out / 'casos' / sett['id'], cfg, sett, geometry, registered, variant)
    dump(out / 'campana.json', settings)
    return geometry, registered, cfg, settings


def fresh_push(engine, relative, case):
    """The VM copy of a case is always exactly the local one: no stale meshes or fields."""
    from openfoam_a12 import push_case
    multipass, name, mount = engine
    subprocess.run([multipass, 'exec', name, '--', 'rm', '-rf', mount + '/' + relative], check=True)
    push_case(engine, relative, case)


def compress(folder, minimum=65536):
    """Deterministic gzip of large OpenFOAM files; OpenFOAM and the VTK reader open both forms."""
    import gzip
    for path in sorted(p for p in folder.iterdir() if p.is_file() and p.suffix != '.gz'):
        if path.stat().st_size < minimum:
            continue
        with path.open('rb') as source, open(str(path) + '.gz', 'wb') as raw:
            with gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0, compresslevel=6) as target:
                shutil.copyfileobj(source, target)
        path.unlink()


def time_folders(case):
    found = [p for p in case.iterdir() if p.is_dir() and re.fullmatch(r'[0-9]+', p.name) and int(p.name) > 0]
    return sorted(found, key=lambda p: int(p.name))


def mesh_stage(engine, out, cfg, sett):
    import openfoam_a12 as of
    case, relative = out / 'casos' / sett['id'], 'casos/' + sett['id']
    cached = of.cached_mesh(case, engine)
    if not cached:
        for stale in [case / 'constant/polyMesh', case / 'postProcessing', *time_folders(case)]:
            shutil.rmtree(stale, ignore_errors=True)
        for stale in ('malla-huellas.json', 'solucion-huellas.json', 'verificacion-malla.json'):
            (case / stale).unlink(missing_ok=True)
    fresh_push(engine, relative, case)
    commands = [] if cached else [(['blockMesh'], 'blockMesh'), (['snappyHexMesh'], 'snappy')]
    # Quality is checked on every run, also for a mesh reused by identical hashes.
    for command, name in commands + [(['checkMesh', '-allTopology', '-allGeometry'], 'checkMesh')]:
        of.execute(engine, relative, command, case / 'logs' / (name + '.log'))
    if not cached:
        of.pull_case(engine, relative, case)
        compress(case / 'constant/polyMesh')
        of.save_mesh_stamp(case, engine)
    return of.mesh_acceptance(case, cfg)


def solution_stamp(case):
    inputs = {n: d for n, d in input_stamp(case).items()
              if not n.endswith(('blockMeshDict', 'snappyHexMeshDict')) and not n.startswith('constant/triSurface')}
    inputs['malla-huellas.json'] = sha(case / 'malla-huellas.json')
    results = {}
    # Mesh logs are rewritten by the quality check of every run; they are not solve results.
    files = [case / 'logs' / (name + '.log') for name in ('decomposePar', 'solver', 'reconstructPar')]
    for folder in time_folders(case) + [case / 'postProcessing']:
        files += [p for p in sorted(folder.rglob('*')) if p.is_file()]
    results.update({str(p.relative_to(case)): sha(p) for p in files})
    return dict(entradas=inputs, resultados=results, resultado_no_inferido=True,
                nota='Reutiliza la solución sólo con malla, diccionarios y campos idénticos; los criterios se evalúan siempre de nuevo.')


def solve_stage(engine, out, cfg, c, sett, mesh):
    import openfoam_a12 as of
    case, relative = out / 'casos' / sett['id'], 'casos/' + sett['id']
    areas = read(case / 'caso.json')['areas_m2']
    of.write_fields(case, cfg, sett, mesh['puertos'], areas)
    of.numerics(case, cfg, mesh['puertos'])
    apply_discharge(case, sett, mesh['puertos'])
    stamp = case / 'solucion-huellas.json'
    last = case / str(c['condicion']['iteraciones'])
    try:
        cached = stamp.is_file() and last.is_dir() and read(stamp) == solution_stamp(case)
    except (ValueError, OSError):
        cached = False
    if cached:
        return True
    stamp.unlink(missing_ok=True)
    for stale in [case / 'postProcessing', *time_folders(case)]:
        shutil.rmtree(stale, ignore_errors=True)
    fresh_push(engine, relative, case)
    of.solve(engine, relative, case, cfg)
    of.pull_case(engine, relative, case)
    # Decomposition by-products are not part of the stamped mesh.
    meshed = read(case / 'malla-huellas.json')['archivos']
    for path in (case / 'constant/polyMesh').rglob('*'):
        if path.is_file() and str(path.relative_to(case)) not in meshed:
            path.unlink()
    # Retention: complete last field; U and p of the two previous saved fields.
    kept = time_folders(case)[-3:]
    if not kept or kept[-1] != last:
        raise ValueError('Falta el campo final calculado: ' + sett['id'])
    for folder in time_folders(case):
        if folder not in kept:
            shutil.rmtree(folder)
    for folder in kept[:-1]:
        for path in folder.iterdir():
            if path.name not in ('U', 'p'):
                shutil.rmtree(path) if path.is_dir() else path.unlink()
    for folder in kept:
        compress(folder)
    dump(stamp, solution_stamp(case))
    return False


# --- Results --------------------------------------------------------------

def series(case, name, file='surfaceFieldValue.dat'):
    rows = {}
    for path in sorted((case / 'postProcessing' / name).glob('*/' + file)):
        for line in path.read_text().splitlines():
            if line.strip() and not line.lstrip().startswith('#'):
                values = [float(v) for v in line.split()]
                if len(values) != 2 or not all(math.isfinite(v) for v in values):
                    raise ValueError('Serie calculada inválida: ' + name)
                rows[values[0]] = values[1]
    if not rows:
        raise ValueError('Falta serie calculada: ' + name)
    return sorted(rows.items())


def acceptance(case, c, cfg, sett):
    """Screening criteria on computed integrals. Residuals are recorded, not a criterion."""
    limits, rho = c['criterios'], cfg['fisica']['rho_kg_m3']
    fluxes = {n: series(case, 'flux_' + n) for n in PORTS[:-1]}
    pressure = [(t, v * rho) for t, v in series(case, 'p_salida')]
    times = set(t for t, _ in pressure)
    if any(set(t for t, _ in rows) != times for rows in fluxes.values()):
        raise ValueError('Series de caudal y presión no sincronizadas')
    latest, window = max(times), limits['ventana_estabilizacion']
    if latest != c['condicion']['iteraciones'] or len([t for t in times if t >= latest - window]) < 20:
        raise ValueError('Falta la ventana de estabilización calculada')
    q = {n: dict(rows)[latest] for n, rows in fluxes.items()}
    target = sett['caudal_fan_m3_s']
    selected = [v for t, v in pressure if t >= latest - window]
    mean = sum(selected) / len(selected)
    log = (case / 'logs/solver.log').read_text(errors='replace')
    residuals = {}
    for part in re.split(r'\nTime = ', log)[-window:]:
        for field, value in re.findall(r'Solving for (\w+), Initial residual = ([0-9.eE+-]+)', part):
            residuals[field] = max(residuals.get(field, 0.), float(value))
    if not residuals or not all(math.isfinite(v) for v in residuals.values()):
        raise ValueError('Residuos calculados ausentes o inválidos')
    metrics = dict(
        iteracion_final=latest, tiempo_fisico_s=None, caudales_frontera_m3_s=q,
        error_balance=abs(sum(q.values())) / target,
        errores_caudal_boquilla=[abs(-q['T' + str(i + 1)] / flow - 1)
                                 for i, flow in enumerate(sett['caudales_boquillas_m3_s'])],
        error_caudal_descarga=abs(q['salida'] / target - 1),
        presion_estatica_descarga_pa=dict(media_ventana=mean, minimo_ventana=min(selected),
                                          maximo_ventana=max(selected), final=selected[-1]),
        deriva_presion=(max(selected) - min(selected)) / abs(mean),
        residuos_iniciales_max_ventana=residuals,
        incidencia_declarada='Residuos registrados sin criterio: flujo con retroceso; se aprueba por estabilidad de integrales',
        clasificacion='resultado_calculado')
    failed = []
    if metrics['error_balance'] >= limits['error_balance_max']:
        failed.append('balance global')
    if max(metrics['errores_caudal_boquilla'] + [metrics['error_caudal_descarga']]) >= limits['error_caudal_individual_max']:
        failed.append('caudales impuestos')
    if metrics['deriva_presion'] >= limits['deriva_presion_max']:
        failed.append('estabilidad de la presión en la ventana')
    metrics['aprobado'] = not failed
    dump(case / 'verificacion-integrales.json', metrics)
    if failed:
        raise ValueError(sett['id'] + ' fuera de criterio: ' + ', '.join(failed))
    return metrics


def vtk_warnings(path=None):
    """Keep VTK contouring warnings off the console; with a path, record them as evidence."""
    import vtk
    vtk.vtkLogger.SetStderrVerbosity(vtk.vtkLogger.VERBOSITY_ERROR)
    if path is not None:
        vtk.vtkLogger.LogToFile(str(path), vtk.vtkLogger.TRUNCATE, vtk.vtkLogger.VERBOSITY_WARNING)


def section(grid, rho, name, point, normal, window):
    from postproceso_cfd_a12 import cut
    centres, areas, fields = cut(grid, point, normal)
    mask = np.ones(len(areas), bool)
    for axis, (low, high) in enumerate(window):
        mask &= (centres[:, axis] >= low) & (centres[:, axis] <= high)
    if not mask.any():
        return dict(id=name, area_m2=None, clasificacion='sin_tramo_en_esta_variante')
    centres, areas, velocity = centres[mask], areas[mask], fields['U'][mask]
    static = fields['p'][mask] * rho
    axial = velocity @ np.array(normal, float)
    signed = areas * axial
    area, q = float(areas.sum()), float(signed.sum())
    total = static + .5 * rho * (velocity ** 2).sum(axis=1)
    result = dict(id=name, punto_m=point, normal=normal, area_m2=area, caudal_m3_s=q,
                  velocidad_media_m_s=q / area, presion_estatica_media_pa=float((areas * static).sum() / area),
                  fraccion_area_retroceso=float(areas[axial < 0].sum() / area), clasificacion='resultado_calculado')
    return result, centres, signed, total


def diagnose(case, cfg, sett, time):
    """Section integrals of one saved field. Cut fluxes are interpolated: their deviation is reported."""
    from postproceso_cfd_a12 import internal_mesh
    rho, target = cfg['fisica']['rho_kg_m3'], sett['caudal_fan_m3_s']
    grid, time = internal_mesh(case, time=time)
    rows = []
    for name, point, normal, window in SECTIONS:
        found = section(grid, rho, name, point, normal, window)
        if isinstance(found, dict):
            rows.append(found)
            continue
        row, centres, signed, total = found
        # A section carrying less than half the imposed flow is not on the main path.
        carries = row['caudal_m3_s'] > .5 * target
        row['presion_total_ponderada_pa'] = float((signed * total).sum() / row['caudal_m3_s']) if carries else None
        row['desviacion_caudal_corte'] = row['caudal_m3_s'] / target - 1 if carries else None
        if name.startswith('camara') or name == 'tras_panal':
            z = centres[:, 2]
            edges = [.09 + CHAMBER[1] * i / 3 for i in range(4)]
            row['reparto_tercios_altura'] = [float(signed[(z >= a) & (z < b)].sum() / row['caudal_m3_s'])
                                             for a, b in zip(edges, edges[1:])]
        rows.append(row)
    zone = [r for r in rows if r['id'] in CAR_ZONE]
    summary = dict(
        retroceso_medio_zona_coche=float(np.mean([r['fraccion_area_retroceso'] for r in zone])),
        retroceso_maximo_zona_coche=float(max(r['fraccion_area_retroceso'] for r in zone)),
        tercio_inferior_medio_zona_coche=float(np.mean([r['reparto_tercios_altura'][0] for r in zone])),
        tercio_superior_medio_zona_coche=float(np.mean([r['reparto_tercios_altura'][2] for r in zone])))
    return dict(id=sett['id'], iteracion=time, secciones=rows, camara=summary,
                clasificacion='resultado_calculado', validacion_fisica=False), grid


def plane(grid, point, cell=6.):
    """Longitudinal cut averaged on a regular X–Z grid for the offline viewer; full fields stay in the case.

    The cell is no smaller than the base mesh step, so no cell inside the air is left empty."""
    from postproceso_cfd_a12 import cut
    centres, areas, fields = cut(grid, point, [0, 1, 0])
    column = np.floor(centres[:, 0] * 1000 / cell).astype(int)
    row = np.floor(centres[:, 2] * 1000 / cell).astype(int)
    cells, index = np.unique(np.stack([column, row], axis=1), axis=0, return_inverse=True)
    index = index.ravel()
    weight = np.bincount(index, areas)
    mean = [np.bincount(index, areas * fields['U'][:, axis]) / weight for axis in (0, 2)]
    return dict(y_m=point[1], celda_mm=cell, x_mm=((cells[:, 0] + .5) * cell).tolist(),
                z_mm=((cells[:, 1] + .5) * cell).tolist(),
                ux_m_s=np.round(mean[0], 3).tolist(), uz_m_s=np.round(mean[1], 3).tolist(),
                clasificacion='resultado_calculado, media por celda del corte')


def fan_estimate(c, root, pressure, flow):
    """Operating point against the two nominal fan figures. An assumption, never a prediction."""
    fan = read(root / c['ventilador_nominal']['fuente_proyecto'])[c['ventilador_nominal']['clave']]
    q_free = fan['caudal_libre_m3_h'] / 3600
    p_max = fan['presion_estatica_maxima_mm_h2o'] * 9.80665
    k = pressure / flow ** 2  # quadratic circuit through the calculated point
    slope = p_max / q_free
    q_full = (-slope + math.sqrt(slope ** 2 + 4 * k * p_max)) / (2 * k)
    # Affinity laws on the straight nominal curve: p = n²·p_max − n·slope·q.
    speed = (slope * flow + math.sqrt((slope * flow) ** 2 + 4 * p_max * pressure)) / (2 * p_max)
    section_area = CHAMBER[0] * CHAMBER[1]
    return dict(clasificacion='estimacion_supuesta', curva=c['ventilador_nominal']['curva_supuesta'],
                presion_maxima_nominal_pa=p_max, caudal_libre_nominal_m3_s=q_free,
                fraccion_regimen_para_objetivo=speed, objetivo_alcanzable_a_regimen_nominal=speed <= 1,
                velocidad_camara_a_regimen_nominal_m_s=q_full / section_area)


def compare(c, root, results):
    """Differences against the control. A difference is declared only above the declared multiple of the drift."""
    reference = results[0]
    factor = c['criterios']['factor_diferencia_minima']

    def pressure(r):
        return -r['integrales']['presion_estatica_descarga_pa']['media_ventana']

    def spread(r):
        p = r['integrales']['presion_estatica_descarga_pa']
        return p['maximo_ventana'] - p['minimo_ventana']

    def total(r, name):
        row = next(s for s in r['diagnostico']['secciones'] if s['id'] == name)
        return row.get('presion_total_ponderada_pa')

    rows = []
    for r in results:
        need = pressure(r)
        before, after = total(r, 'tras_panal'), total(r, 'antes_rejilla')
        row = dict(id=r['variante'], nombre=r['nombre'], control=r['control'], presion_necesaria_pa=need,
                   oscilacion_ventana_pa=spread(r),
                   perdida_hasta_camara_pa=-before if before is not None else None,
                   perdida_camara_pa=before - after if None not in (before, after) else None,
                   perdida_desde_rejilla_pa=need + after if after is not None else None,
                   camara=r['diagnostico']['camara'], camara_campos_guardados=r['estabilidad_camara'],
                   ventilador=fan_estimate(c, root, need, r['caudal_fan_m3_s']),
                   clasificacion='resultado_calculado')
        if not r['control']:
            base = pressure(reference)
            row['presion_respecto_control'] = need / base
            row['diferencia_presion_declarable'] = abs(need - base) > factor * max(spread(r), spread(reference))
            limits = [x['retroceso_medio_zona_coche'] for x in reference['estabilidad_camara']]
            own = [x['retroceso_medio_zona_coche'] for x in r['estabilidad_camara']]
            noise = max(max(limits) - min(limits), max(own) - min(own))
            row['diferencia_retroceso_declarable'] = abs(
                r['diagnostico']['camara']['retroceso_medio_zona_coche']
                - reference['diagnostico']['camara']['retroceso_medio_zona_coche']) > factor * noise
        rows.append(row)
    return dict(revision='A13-C3', condicion=c['condicion'], variantes=rows, diseno_seleccionado=None,
                criterio_diferencia='mayor que ' + str(factor) + ' veces la oscilación observada en los campos guardados',
                clasificacion='cribado comparativo; sin contraste de mallas ni validación física')


# --- Delivery -------------------------------------------------------------

def closure(root, c, c12):
    import circuito_aire_a12 as a12
    names = set(a12.source_closure(root, c12)) | set(SOURCES) | {CONFIG}
    names.update(e['ruta'] for e in c['fuentes'])
    return sorted(names)


def preserve(root):
    # Historical deliveries and every existing trial record remain byte-identical.
    files = {}
    for folder in ('outputs', 'electronica', 'firmware', 'GTWIND'):
        if (root / folder).exists():
            for p in (root / folder).rglob('*'):
                if p.is_file() and '.git' not in p.relative_to(root).parts and not p.is_relative_to(root / OUTPUT):
                    files[str(p.relative_to(root))] = sha(p)
    return files


def check_preserved(root, before):
    changed = [name for name, digest in before.items() if not (root / name).is_file() or sha(root / name) != digest]
    if changed:
        raise ValueError('Histórico modificado: ' + ', '.join(changed[:10]))
    return dict(archivos_verificados=len(before), alterados=0)


def number(value, digits=3, scale=1., suffix=''):
    """Significant digits without exponent, with decimal comma."""
    if value is None:
        return '—'
    rounded = float(format(value * scale, '.' + str(digits) + 'g'))
    text = format(rounded, '.6f').rstrip('0').rstrip('.')
    return ('0' if text in ('-0', '') else text).replace('.', ',') + suffix


def percent(value):
    """Whole percent from 10 % up, one decimal below: 114 %, not a two-digit 110 %."""
    if value is None:
        return '—'
    return format(value * 100, '.0f' if abs(value) >= .1 else '.1f').replace('.', ',') + ' %'


def report(out, state):
    approved = state['resultado'] == 'aprobado'
    text = '# A13-C3 · Revisión candidata del circuito de aire\n\nEstado: **' + state['resultado'].upper() + '**.\n\n'
    text += ('M12/N4 y E1 siguen vigentes. Fabricación sin liberar; niebla OFF. Diseño seleccionado: ninguno. '
             'Las variantes son volúmenes de paso candidatos: no hay piezas diseñadas ni encaje comprobado.\n\n')
    if not approved:
        text += 'El cribado no tiene aprobación: ' + state.get('error', 'comprobaciones pendientes') + '\n\n'
        text += 'No se publican presiones ni repartos como resultado. Corregir el fallo registrado y repetir.\n'
        (out / 'INFORME.md').write_text(text)
        return
    condition, rows = state['comparacion']['condicion'], state['comparacion']['variantes']
    text += ('Cribado comparativo a ' + number(condition['velocidad_equivalente_m_s']) + ' m/s equivalentes, coche supuesto '
             + condition['coche'] + ', ' + condition['modelo'] + ', malla ' + condition['malla'] + ' y '
             + str(condition['iteraciones']) + ' iteraciones. ' + condition['impulsion'] + '. Todas las variantes '
             'comparten malla, numérica y caudales N4; sólo se interpretan diferencias.\n\n')
    text += '## Resultado\n\n| Variante | Presión necesaria (Pa) | Respecto a M12 | Retroceso medio junto al coche | Caudal por el tercio inferior | Régimen estimado para 0,30 m/s |\n|---|---:|---:|---:|---:|---:|\n'
    for r in rows:
        text += ('| ' + r['id'] + ' · ' + r['nombre'] + ' | ' + number(r['presion_necesaria_pa']) + ' ± '
                 + number(r['oscilacion_ventana_pa'] / 2, 2) + ' | '
                 + ('control' if r['control'] else percent(r['presion_respecto_control'])) + ' | '
                 + percent(r['camara']['retroceso_medio_zona_coche']) + ' | '
                 + percent(r['camara']['tercio_inferior_medio_zona_coche']) + ' | '
                 + percent(r['ventilador']['fraccion_regimen_para_objetivo']) + ' |\n')
    text += ('\nPresión necesaria: presión estática media en la descarga con caudal impuesto, media de la ventana final; '
             '± es media oscilación. Retroceso: fracción del área de seis secciones de cámara con velocidad contraria. '
             'Tercio inferior: parte del caudal neto que pasa por el tercio bajo de la cámara, donde está el coche; '
             'un valor negativo indica corriente invertida. El régimen del ventilador es una estimación supuesta sobre '
             'dos cifras nominales del fabricante, sin curva instalada: por encima del 100 % el objetivo no se alcanza.\n\n')
    text += '## Dónde se pierde la presión\n\n| Variante | Hasta la cámara (Pa) | En la cámara (Pa) | Desde la rejilla (Pa) |\n|---|---:|---:|---:|\n'
    for r in rows:
        text += ('| ' + r['id'] + ' | ' + number(r['perdida_hasta_camara_pa']) + ' | ' + number(r['perdida_camara_pa'])
                 + ' | ' + number(r['perdida_desde_rejilla_pa']) + ' |\n')
    worst = max(abs(s['desviacion_caudal_corte']) for r in state['variantes'] for s in r['diagnostico']['secciones']
                if s.get('desviacion_caudal_corte') is not None)
    text += ('\nDescensos de presión total ponderada por caudal entre cortes interpolados; la suma coincide con la presión '
             'necesaria por construcción del último tramo. El caudal de esos cortes se aparta hasta un '
             + percent(worst) + ' del impuesto, así que el reparto por tramos es orientativo; la presión '
             'necesaria se lee en la frontera de descarga y no depende de ellos. El corte no pudo triangular '
             + str(state['avisos_celdas_sin_cortar']) + ' celdas poliédricas entre todas las lecturas (registro-vtk.log), '
             'de unas 700 000 por malla.\n\n')
    names = [s['id'] for s in state['geometria']['variantes'][0]['secciones_abiertas']]
    text += '## Secciones de paso mínimas (CAD, cm²)\n\n| Variante | ' + ' | '.join(names) + ' |\n|---|' + '---:|' * len(names) + '\n'
    for v in state['geometria']['variantes']:
        text += '| ' + v['id'] + ' | ' + ' | '.join(number(s['area_mm2'], 3, .01) for s in v['secciones_abiertas']) + ' |\n'
    text += '\nLa cámara libre mide 263 cm². Un guion indica que la variante no tiene ese tramo.\n\n## Qué cambiaría en el montaje\n\n'
    for v in state['geometria']['variantes']:
        if v['control']:
            continue
        parts = ', '.join(p['id'] for p in v['piezas_afectadas']) or 'ninguna'
        text += ('- **' + v['id'] + ' · ' + v['nombre'] + ':** ' + str(len(v['piezas_afectadas'])) + ' piezas M12 afectadas ('
                 + parts + '); ' + str(len(v['herrajes_a_reubicar'])) + ' herrajes retirados del paso y '
                 + str(len(v['herrajes_en_el_paso'])) + ' que quedarían dentro; '
                 + str(len(v['reservas_atravesadas'])) + ' reservas de recorridos, conectores o módulos atravesadas.\n')
    text += ('\nLos herrajes que quedan dentro del paso se conservan como obstáculos en el cálculo. Recortar una pieza '
             'en el cálculo no es rediseñarla: uniones, juntas, impresión y mantenimiento siguen sin resolver.\n\n')
    declared = [r['id'] for r in rows if not r['control'] and r['diferencia_presion_declarable']]
    text += ('## Alcance\n\nDiferencia de presión declarable frente a M12 (' + state['comparacion']['criterio_diferencia']
             + '): ' + (', '.join(declared) or 'ninguna') + '. Una sola malla gruesa, sin contraste de mallas; residuos '
             'registrados sin criterio; juntas cerradas idealmente; ventilador sin palas ni curva; coche de forma supuesta; '
             'sin aerosol, gotas ni visibilidad. No sustituye la campaña A12 ni un ensayo.\n\n')
    text += ('## Siguiente paso propuesto\n\nElegir qué variante desarrollar. Después: CAD de las piezas afectadas con '
             'comprobación de encaje, servicios y mantenimiento, y repetición del cálculo con contraste de mallas '
             'antes de proponer una revisión de montaje.\n')
    (out / 'INFORME.md').write_text(text)


def viewer_payload(state):
    payload = dict(revision='A13-C3', resultado=state['resultado'], error=state.get('error'),
                   comprobadas=len(state['variantes']), exigidas=len(state.get('campana', [])) or None)
    if state['resultado'] != 'aprobado':
        return payload
    payload.update(comparacion=state['comparacion'], cortes=state['cortes'],
        secciones={r['variante']: [dict(id=s['id'], presion_total_pa=s.get('presion_total_ponderada_pa'))
                                   for s in r['diagnostico']['secciones']] for r in state['variantes']},
        geometria=[dict(id=v['id'], nombre=v['nombre'], control=v['control'], secciones_abiertas=v['secciones_abiertas'],
                        piezas_afectadas=[p['id'] for p in v['piezas_afectadas']],
                        herrajes_a_reubicar=len(v['herrajes_a_reubicar']), herrajes_en_el_paso=len(v['herrajes_en_el_paso']),
                        reservas_atravesadas=len(v['reservas_atravesadas'])) for v in state['geometria']['variantes']],
        descripciones=state['descripciones'])
    return payload


def render_viewer(out, state):
    template = (ROOT / 'cad/visor_revision_a13.html').read_text()
    # Embedded payload: the viewer works from file:// with no server or CDN.
    payload = json.dumps(viewer_payload(state), ensure_ascii=False, allow_nan=False).replace('</', '<\\/')
    if template.count('__DATOS_A13__') != 1:
        raise ValueError('Plantilla del visor A13 inesperada')
    (out / 'visor-revision-a13.html').write_text(template.replace('__DATOS_A13__', payload))


def browser(out):
    subprocess.run(['node', str(ROOT / 'tests/revision_a13_visor_test.cjs'), str(out / 'visor-revision-a13.html')], check=True)
    dump(out / 'verificacion-visor.json', dict(aprobado=True, visor_local=True))


def evidence(out, state):
    saved = {k: v for k, v in state.items() if k != 'cortes'}  # the cuts live in each case and in the viewer
    dump(out / 'estado-ejecucion.json', saved)
    dump(out / 'verificacion-cribado.json', dict(
        revision='A13-C3', resultado=state['resultado'], aprobado=state['resultado'] == 'aprobado',
        error=state.get('error'), variantes_aprobadas=len(state['variantes']),
        variantes_exigidas=len(state.get('campana', [])) or None,
        integrales={r['variante']: r['integrales'] for r in state['variantes']},
        mallas={r['variante']: dict(celdas=r['malla']['celdas'], incidencias_declaradas=r['malla']['incidencias_declaradas'])
                for r in state['variantes']},
        validacion_fisica=False, diseno_seleccionado=None, cad_piezas_candidatas=False))
    if state['resultado'] == 'aprobado':
        dump(out / 'comparacion.json', state['comparacion'])
    else:
        (out / 'comparacion.json').unlink(missing_ok=True)
    render_viewer(out, state)
    report(out, state)


def regenerable(out, relative):
    """Surfaces rebuilt bit-identically from sources: listed with hashes, kept out of the ZIP."""
    parts = Path(relative).parts
    return relative.endswith('.stl') and (parts[0] == 'geometria' or 'triSurface' in parts)


def package(root, c, c12, out, state):
    sources = closure(root, c, c12)
    files = {str(p.relative_to(out)): p for p in sorted(out.rglob('*')) if p.is_file()
             and p.name not in ('manifest.json', PACKAGE, FAILED, '.gtwind-cfd.pid')}
    manifest = dict(revision='A13-C3', resultado=state['resultado'], aprobado=state['resultado'] == 'aprobado',
                    fuentes={name: sha(root / name) for name in sources},
                    archivos={name: sha(p) for name, p in files.items() if not regenerable(out, name)},
                    superficies_regenerables={name: sha(p) for name, p in files.items() if regenerable(out, name)},
                    validacion_fisica=False, diseno_seleccionado=None, cad_piezas_candidatas=False)
    dump(out / 'manifest.json', manifest)
    target = out / (PACKAGE if manifest['aprobado'] else FAILED)
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED, compresslevel=4) as z:
        for name in sources:
            z.write(root / name, 'fuentes/' + name)
        z.write(out / 'manifest.json', 'resultados/manifest.json')
        for name in manifest['archivos']:
            z.write(files[name], 'resultados/' + name,
                    compress_type=zipfile.ZIP_STORED if name.endswith('.gz') else zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(target) as z:
        if z.testzip() is not None:
            raise ValueError('Paquete dañado')
    return target


REBUILD = '''import json, sys
from pathlib import Path
root = Path.cwd(); saved = Path(sys.argv[1])
sys.path.insert(0, str(root / "cad"))
import revision_circuito_a13 as a
c, c12, variants = a.resolve(root)
geometry, registered, cfg, settings = a.prepare(root, c, c12, variants, root / a.OUTPUT)
a.vtk_warnings()
diagnostics = {}
for sett in settings:
    case = saved / "casos" / sett["id"]
    if (case / "resultado-caso.json").is_file():
        diagnostics[sett["id"]] = a.diagnose(case, cfg, sett, c["condicion"]["iteraciones"])[0]
a.dump(root / a.OUTPUT / "diagnosticos-recalculados.json", diagnostics)
'''


def close(a, b, tolerance=1e-9):
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(close(a[k], b[k], tolerance) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(close(x, y, tolerance) for x, y in zip(a, b))
    if isinstance(a, float) or isinstance(b, float):
        return (isinstance(a, (int, float)) and isinstance(b, (int, float))
                and math.isclose(a, b, rel_tol=tolerance, abs_tol=1e-12))
    return a == b


def reproduce(package_path, navegador):
    """Rebuild surfaces and dictionaries from the packaged sources and re-read the packaged fields."""
    with tempfile.TemporaryDirectory(prefix='gtwind-a13-repro-') as temp:
        directory = Path(temp)
        with zipfile.ZipFile(package_path) as z:
            for name in z.namelist():
                if not (directory / name).resolve().is_relative_to(directory.resolve()):
                    raise ValueError('Ruta insegura en ZIP')
            z.extractall(directory)
        root, saved = directory / 'fuentes', directory / 'resultados'
        manifest = read(saved / 'manifest.json')
        for name, digest in manifest['fuentes'].items():
            if sha(root / name) != digest:
                raise ValueError('Fuente empaquetada divergente: ' + name)
        for name, digest in manifest['archivos'].items():
            if sha(saved / name) != digest:
                raise ValueError('Resultado empaquetado divergente: ' + name)
        rebuilt = root / OUTPUT
        rebuilt.mkdir(parents=True)
        subprocess.run([sys.executable, '-c', REBUILD, str(saved)], cwd=root, check=True)
        for name in ('geometria-comparada.json', 'campana.json'):
            if read(rebuilt / name) != read(saved / name):
                raise ValueError('Reconstrucción divergente: ' + name)
        for name, digest in manifest['superficies_regenerables'].items():
            if sha(rebuilt / name) != digest:
                raise ValueError('Superficie reconstruida divergente: ' + name)
        cases = [sett['id'] for sett in read(saved / 'campana.json')]
        for case in cases:
            name = 'casos/' + case + '/entrada-generada-huellas.json'
            if read(rebuilt / name) != read(saved / name):
                raise ValueError('Diccionarios reconstruidos divergentes: ' + case)
        recomputed = read(rebuilt / 'diagnosticos-recalculados.json')
        approved = manifest['aprobado']
        if approved and set(recomputed) != set(cases):
            raise ValueError('Faltan campos empaquetados para recalcular el diagnóstico')
        for case, diagnostic in recomputed.items():
            if not close(diagnostic, read(saved / 'casos' / case / 'resultado-caso.json')['diagnostico']):
                raise ValueError('Diagnóstico recalculado divergente: ' + case)
        if navegador:
            subprocess.run(['node', str(root / 'tests/revision_a13_visor_test.cjs'),
                            str(saved / 'visor-revision-a13.html')], check=True)
        return dict(aprobado=True, fuentes=len(manifest['fuentes']), archivos=len(manifest['archivos']),
                    superficies_reconstruidas=len(manifest['superficies_regenerables']),
                    diccionarios_reconstruidos=len(cases), diagnosticos_recalculados=len(recomputed),
                    visor_verificado=bool(navegador), resultado_cribado=manifest['resultado'],
                    alcance='Superficies y diccionarios reconstruidos desde las fuentes del ZIP; diagnóstico releído de los campos empaquetados. Mallas y soluciones se recalculan con el comando del estudio.')


def run(navegador=False, reproducir=False):
    import circuito_aire_a12 as a12
    import openfoam_a12 as of
    root, out = ROOT, ROOT / OUTPUT
    out.mkdir(parents=True, exist_ok=True)
    before = preserve(root)
    # Keep previous packages with hashes before replacing current evidence.
    for name in (PACKAGE, FAILED):
        old = out / name
        if old.exists():
            history = root / 'outputs/historico'
            history.mkdir(exist_ok=True)
            destination = history / (out.name + '-' + sha(old) + '.zip')
            if not destination.exists():
                shutil.copy2(old, destination)
            old.unlink()
    for name in ('verificacion-cribado.json', 'verificacion-reproduccion.json', 'verificacion-visor.json',
                 'manifest.json', 'comparacion.json'):
        (out / name).unlink(missing_ok=True)
    state = dict(revision='A13-C3', resultado='pendiente', variantes=[], cortes={}, diseno_seleccionado=None,
                 validacion_fisica=False, fabricacion_liberada=False, niebla_habilitada=False,
                 cad_piezas_candidatas=False)
    failure = c = c12 = None
    executed = {}
    try:
        c, c12, variants = resolve(root)
        executed = {name: sha(root / name) for name in closure(root, c, c12)}
        state['fuentes_ejecucion'] = executed
        state['descripciones'] = {v['id']: v['descripcion'] for v in variants}
        print('A13: reconstruyendo ' + str(len(variants)) + ' dominios sobre M12 registrado.', flush=True)
        geometry, registered, cfg, settings = prepare(root, c, c12, variants, out)
        state['geometria'], state['campana'] = geometry, settings
        engine = of.runtime(cfg, out)
        state['etapa'] = 'malla'
        dump(out / 'estado-ejecucion.json', state)
        print('A13: mallas y continuidad (dos a la vez).', flush=True)
        with ThreadPoolExecutor(max_workers=2) as pool:
            meshes = list(pool.map(lambda sett: mesh_stage(engine, out, cfg, sett), settings))
        vtk_warnings(out / 'registro-vtk.log')
        for sett, variant, mesh in zip(settings, variants, meshes):
            case = out / 'casos' / sett['id']
            state['etapa'], state['caso_en_curso'] = 'solucion', sett['id']
            dump(out / 'estado-ejecucion.json', state)
            print('A13: ' + sett['id'] + ' — solución con caudal impuesto en la descarga.', flush=True)
            reused = solve_stage(engine, out, cfg, c, sett, mesh)
            integrals = acceptance(case, c, cfg, sett)
            saved = [int(p.name) for p in time_folders(case)]
            diagnostic, grid = diagnose(case, cfg, sett, saved[-1])
            stability = [dict(iteracion=t, **diagnose(case, cfg, sett, t)[0]['camara']) for t in saved]
            cuts = dict(medio=plane(grid, [.2, .12, .1]), lateral=plane(grid, [.2, .04, .1]))
            (case / 'cortes-visor.json').write_text(json.dumps(cuts, allow_nan=False) + '\n')
            result = dict(variante=variant['id'], nombre=variant['nombre'], control=variant['control'],
                          caso=sett['id'], caudal_fan_m3_s=sett['caudal_fan_m3_s'], malla=mesh,
                          solucion_reutilizada_por_huellas=reused, integrales=integrals,
                          diagnostico=diagnostic, estabilidad_camara=stability)
            dump(case / 'resultado-caso.json', result)
            state['variantes'].append(result)
            state['cortes'][variant['id']] = cuts
        state['comparacion'] = compare(c, root, state['variantes'])
        # Polyhedral cells the cutter could not triangulate are left out of the cuts.
        state['avisos_celdas_sin_cortar'] = (out / 'registro-vtk.log').read_text(errors='replace').count('cannot be contoured')
        state['resultado'], state['etapa'] = 'aprobado', 'completado'
        state.pop('caso_en_curso', None)
    except Exception as error:
        failure = error
        state['resultado'], state['error'] = 'fallido', str(error)
    try:
        state['historicos'] = check_preserved(root, before)
        changed = [name for name, digest in executed.items() if sha(root / name) != digest]
        if changed:
            raise ValueError('Fuentes modificadas durante la ejecución: ' + ', '.join(changed))
    except Exception as error:
        failure = failure or error
        state['resultado'], state['error'] = 'fallido', str(error)
    evidence(out, state)
    if navegador:
        try:
            browser(out)
        except Exception as error:
            failure = failure or error
            state['resultado'], state['error'] = 'fallido', str(error)
            evidence(out, state)
    if c is not None and c12 is not None:
        target = package(root, c, c12, out, state)
        if reproducir:
            try:
                verification = reproduce(target, navegador)
            except Exception as error:
                verification = dict(aprobado=False, error=str(error))
                failure = failure or error
                state['resultado'], state['error'] = 'fallido', str(error)
                # No approved package may survive a failed reconstruction.
                approved = out / PACKAGE
                if approved.exists():
                    history = root / 'outputs/historico'
                    history.mkdir(exist_ok=True)
                    shutil.copy2(approved, history / (out.name + '-' + sha(approved) + '.zip'))
                    approved.unlink()
            dump(out / 'verificacion-reproduccion.json', verification)
            evidence(out, state)
            package(root, c, c12, out, state)
    if failure:
        raise RuntimeError('A13 FALLIDO; conservar casos y registros: ' + str(failure)) from failure
    print('A13 aprobado como cribado: ' + str(out), flush=True)
