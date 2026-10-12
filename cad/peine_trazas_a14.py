"""A14-C3 comparative screening of smoke-outlet supports on the A13 E1S1 circuit.

Each variant is the E1S1 air domain of A13 with a different way of holding the
smoke outlets: the registered M12 masts (control), free-standing thin struts,
fairings born from the inlet honeycomb or needles running inside open honeycomb
cells. Five live outlets keep the N4 flows and
the A12/A13 numerics; added candidate outlets and free probes away from any
support are read as mean-flow paths without a jet. CAD/STL in mm, calculation
in SI. One coarse
mesh, an assumed car, modelled turbulence and no aerosol: the study ranks
variants and predicts no image. M12/N4 and E1 are inputs, never regeneration
targets; no part is designed or released here.
"""
from concurrent.futures import ThreadPoolExecutor
import copy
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
CONFIG = 'data/peine-trazas-a14.json'
OUTPUT = 'outputs/peine-trazas-a14-20261012'
PACKAGE, FAILED = 'peine-trazas-a14.zip', 'cribado-fallido-a14.zip'
SOURCES = ('gtwind.py', 'cad/peine_trazas_a14.py', 'cad/revision_circuito_a13.py', 'cad/circuito_aire_a12.py',
           'cad/geometria_cfd_a12.py', 'cad/openfoam_a12.py', 'cad/postproceso_cfd_a12.py',
           'cad/visor_peine_a14.html', 'tests/peine_a14_test.py', 'tests/peine_a14_visor_test.cjs',
           'docs/52-peine-de-trazas-a14.md')
BASE = 'E1S1'
BRANCHES = ('T1', 'T2', 'T3', 'T4', 'T5')
CHANGES = ('piezas_retiradas', 'herrajes_retirados_mm', 'soportes', 'salidas', 'salidas_anadidas',
           'raiz_x_mm', 'punta_x_mm', 'panal_abierto_mm')
AIR = ([25.5, 7.5, 90], [374.5, 232.5, 207])  # chamber between glass panels, mm
WINDOW = (26, 54)  # mm along X: from the honeycomb exit to the nose of the assumed car
# Sections of the stretch where the traces are born, m: read with the A13 section reader.
BIRTH = (('nacimiento_030', .030), ('nacimiento_040', .040), ('nacimiento_052', .052))


def a13():
    import revision_circuito_a13
    return revision_circuito_a13


def resolve(root=ROOT):
    """Validated A14 configuration, the pinned A13 and A12 configurations and the E1S1 declaration."""
    lib = a13()
    c = lib.read(root / CONFIG)
    if (c['revision'] != 'A14-C3' or c['mecanica'] != 'C3-M12' or c['electronica_referencia'] != 'C3-E1'
            or c['estudio_base'] != 'A13-C3' or c['configuracion_base'] != lib.CONFIG or c['variante_base'] != BASE
            or c['salida'] != OUTPUT
            or any(c[k] is not False for k in ('sustituye_montaje', 'fabricacion_liberada', 'niebla_habilitada',
                                               'validacion_fisica', 'cad_piezas_candidatas'))
            or c['diseno_seleccionado'] is not None):
        raise ValueError('A14: referencias o permisos incompatibles')
    if any(v is not None for v in c['medidas'].values()):
        raise ValueError('A14: las medidas reales requieren expediente de ensayo')
    listed = {e['ruta'] for e in c['fuentes']}
    if lib.CONFIG not in listed or len(listed) != len(c['fuentes']):
        raise ValueError('A14: cierre de fuentes incompleto')
    parity = c['paridad_control']
    if (not re.fullmatch(r'[0-9a-f]{64}', parity['sha256_dominio']) or not parity['volumen_m3'] > 0
            or set(parity['areas_m2']) != set(lib.PORTS)):
        raise ValueError('A14: paridad del control mal declarada')
    for e in c['fuentes']:
        path = (root / e['ruta']).resolve()
        if not path.is_relative_to(root.resolve()) or not path.is_file() or lib.sha(path) != e['sha256']:
            raise ValueError('Fuente A14 cambiada o ausente: ' + e['ruta'])
    c13, c12, variants13 = lib.resolve(root)
    if not {e['ruta'] for e in c13['fuentes']} <= listed:
        raise ValueError('A14 debe fijar también las fuentes de A13')
    base13 = next(v for v in variants13 if v['id'] == BASE)
    if set(c['refinamiento_mm']) != {'enderezador'}:
        raise ValueError('A14: sólo se declara la zona fina común')
    low, high = lib.checked_box(c['refinamiento_mm']['enderezador'], 'A14/refinamiento')
    inherited = base13['refinamiento_mm']['enderezador']
    if np.any(low > inherited['minimo_mm']) or np.any(high < inherited['maximo_mm']) or high[0] < WINDOW[1]:
        raise ValueError('A14: la zona fina debe cubrir el panal y el tramo donde nacen las trazas')
    t = c['trazas']
    numbers = [t['avance_semilla_mm'], t['tramo_inicial_mm'], t['distancia_carroceria_mm'], t['distancia_impacto_mm'],
               t['tolerancia_estabilidad_mm'], *t['estaciones_fraccion_coche'].values(), *t['clases_indice'].values()]
    if (any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0 for v in numbers)
            or list(t['estaciones_fraccion_coche']) != ['capo', 'techo', 'cola']
            or sorted(t['estaciones_fraccion_coche'].values()) != list(t['estaciones_fraccion_coche'].values())
            or max(t['estaciones_fraccion_coche'].values()) > 1
            or t['clases_indice']['limpia_hasta'] >= t['clases_indice']['revuelta_desde']):
        raise ValueError('A14: parámetros de lectura de trazas inválidos')
    probes = c['sondas_libres']['puntos']
    if (not probes or len({s['id'] for s in probes}) != len(probes)
            or any(not re.fullmatch(r'S[0-9]{2}', s['id']) for s in probes)):
        raise ValueError('A14: sondas libres duplicadas o mal identificadas')
    for s in probes:
        checked_point(s, 'A14/sondas_libres')
    variants = c['variantes']
    if (not variants or len({v['id'] for v in variants}) != len(variants) or variants[0]['control'] is not True
            or any(k in variants[0] for k in CHANGES) or sum(v['control'] is True for v in variants) != 1):
        raise ValueError('A14: la primera variante debe ser el control E1S1 sin cambios')
    for v in variants:
        if not re.fullmatch(r'[A-Z0-9]{2,8}', v['id']):
            raise ValueError('A14: identificador de variante inválido')
        if not v['control']:
            checked_variant(v)
    return c, c13, c12, base13, variants


def checked_point(s, label):
    y, z = s['y_mm'], s['z_mm']
    if (any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) for x in (y, z))
            or not AIR[0][1] + 3 <= y <= AIR[1][1] - 3 or not AIR[0][2] + 3 <= z <= AIR[1][2] - 3):
        raise ValueError(label + ': punto fuera de la cámara')


def checked_variant(v):
    lib = a13()
    label = 'A14/' + v['id']
    if [s['ramal'] for s in v['salidas']] != list(BRANCHES):
        raise ValueError(label + ': las cinco salidas activas deben ser T1–T5 en orden')
    added = [s['id'] for s in v.get('salidas_anadidas', [])]
    if len(set(added)) != len(added) or any(not re.fullmatch(r'[A-Z][0-9]{2}', name) for name in added):
        raise ValueError(label + ': salida añadida duplicada o mal identificada')
    root_x, tip_x = v['raiz_x_mm'], v['punta_x_mm']
    if (any(isinstance(x, bool) or not isinstance(x, (int, float)) for x in (root_x, tip_x))
            or not AIR[0][0] + 1 <= tip_x <= WINDOW[1] - 1 or not 0 < root_x <= tip_x - 2):
        raise ValueError(label + ': las salidas deben quedar entre el panal y el coche supuesto')
    for s in v['salidas'] + v.get('salidas_anadidas', []):
        checked_point(s, label)
    for key in ('herrajes_retirados_mm', 'panal_abierto_mm'):
        for entry in v.get(key, []):
            lib.checked_box(entry, label + '/' + key)
    names = [e['id'] for e in v.get('soportes', [])]
    if len(set(names)) != len(names):
        raise ValueError(label + ': soporte duplicado')
    for e in v.get('soportes', []):
        support(e)


# --- Geometry -------------------------------------------------------------

def prism(e):
    """Vertical solid over a convex X–Y outline, mm."""
    try:
        points, (z0, z1) = np.array(e['contorno_xy_mm'], float), e['z_mm']
    except (TypeError, ValueError, KeyError):
        raise ValueError('Prisma mal declarado: ' + str(e.get('id')))
    n = len(points)
    if points.ndim != 2 or points.shape[1] != 2 or n < 3 or not np.isfinite(points).all() or not z1 > z0:
        raise ValueError('Prisma mal declarado: ' + e['id'])
    edges = np.roll(points, -1, axis=0) - points
    turn = edges[:, 0] * np.roll(edges[:, 1], -1) - edges[:, 1] * np.roll(edges[:, 0], -1)
    if not (np.all(turn > 1e-9) or np.all(turn < -1e-9)):
        raise ValueError('Contorno no convexo: ' + e['id'])
    vertices = [[x, y, z] for z in (z0, z1) for x, y in points]
    faces = [[0, i + 1, i] for i in range(1, n - 1)] + [[n, n + i, n + i + 1] for i in range(1, n - 1)]
    for i in range(n):
        j = (i + 1) % n
        faces += [[i, j, n + j], [i, n + j, n + i]]
    mesh = trimesh.Trimesh(vertices=vertices, faces=faces)
    mesh.fix_normals()
    if not mesh.is_volume:
        raise ValueError('Prisma no cerrado: ' + e['id'])
    return mesh


def support(e):
    """Candidate support as a volume: it only occupies air, no part is designed."""
    from geometria_cfd_a12 import box
    lib = a13()
    if e.get('tipo') == 'caja':
        mesh = box(*lib.checked_box(e, 'soporte ' + str(e.get('id'))))
    elif e.get('tipo') == 'prisma':
        mesh = prism(e)
    else:
        raise ValueError('Soporte candidato desconocido: ' + str(e.get('tipo')))
    low, high = mesh.bounds
    if np.any(low < lib.EXTERIOR[0]) or np.any(high > lib.EXTERIOR[1]):
        raise ValueError('Soporte fuera del exterior 400 × 240 × 210 mm: ' + e['id'])
    return mesh


def live_tips(variant, registered):
    """The five outlets that carry the N4 flows, as A12 declares its nozzles."""
    if variant['control']:
        return copy.deepcopy(registered['boquillas'])
    return [dict(ramal=s['ramal'], punta_cad_mm=[variant['punta_x_mm'], s['y_mm'], s['z_mm']])
            for s in variant['salidas']]


def opened_honeycomb(base13, variant, world):
    """The E1 straightener of A13 with declared cells opened through it, in place of the generated one."""
    from geometria_cfd_a12 import box
    lib = a13()
    element = next(e for e in base13['elementos'] if e['tipo'] == 'panal_prolongado')
    mesh, note = lib.stretched_honeycomb(element, world)
    opened = lib.difference([mesh] + [box(k['minimo_mm'], k['maximo_mm']) for k in variant['panal_abierto_mm']])
    removed = float(mesh.volume - opened.volume)
    if not opened.is_volume or removed <= 0:
        raise ValueError('Panal abierto no válido en ' + variant['id'])
    return opened, dict(id=element['id'], tipo='panal_abierto', celdas_abiertas=len(variant['panal_abierto_mm']),
                        volumen_retirado_mm3=removed, porosidad_de_origen=note['porosidad'],
                        clasificacion='geometria_candidata')


def variant_base(base, variant, reserve, base13=None):
    """Registered inputs with the outlets and supports of one variant in place of the M12 nozzle fills."""
    from geometria_cfd_a12 import cylinder
    if variant['control']:
        return base, [], None
    own = dict(base)
    own['boquillas'] = [dict(ramal=s['ramal'], punta_mm=[variant['punta_x_mm'], s['y_mm'], s['z_mm']])
                        for s in variant['salidas']]
    needles = [cylinder(2, [variant['raiz_x_mm'], *n['punta_mm'][1:]], n['punta_mm'], 40) for n in own['boquillas']]
    supports, notes = [], []
    for e in variant.get('soportes', []):
        mesh = support(e)
        if a13().overlap(mesh.bounds, np.array(reserve, float)):
            raise ValueError('Soporte dentro de la reserva del coche: ' + e['id'])
        supports.append(mesh)
        notes.append(dict(id=e['id'], tipo=e['tipo'], limites_mm=mesh.bounds.tolist(), volumen_mm3=float(mesh.volume),
                          clasificacion='geometria_candidata'))
    own['rellenos'] = needles + supports
    honeycomb = None
    if variant.get('panal_abierto_mm'):
        mesh, honeycomb = opened_honeycomb(base13, variant, base['world'])
        own['rellenos'].append(mesh)
    return own, notes, honeycomb


def registered_posts(base):
    """The three M12 posts as boxes, read from the registered meshes: reference for the report and viewer."""
    rows = []
    for name in sorted(n for n in base['world'] if n.startswith('mastil_boquillas_')):
        mesh = base['world'][name]
        top = mesh.vertices[mesh.vertices[:, 2] > mesh.bounds[1][2] - .5]
        low, high = top.min(axis=0), top.max(axis=0)
        rows.append(dict(id=name, tipo='poste_m12', limites_mm=[[float(low[0]), float(low[1]), float(mesh.bounds[0][2])],
                                                               [float(high[0]), float(high[1]), float(high[2])]],
                         volumen_mm3=float(mesh.volume), clasificacion='referencia_m12'))
    return rows


def declaration(c, base13, variant):
    """E1S1 of A13 plus what the variant retires; outlets and supports travel in the base."""
    full = copy.deepcopy(base13)
    full.update(id=variant['id'], nombre=variant['nombre'], control=variant['control'])
    full.pop('combina', None)
    for key in ('piezas_retiradas', 'herrajes_retirados_mm'):
        full[key] = full.get(key, []) + copy.deepcopy(variant.get(key, []))
    full['refinamiento_mm'] = {**full.get('refinamiento_mm', {}), **copy.deepcopy(c['refinamiento_mm'])}
    if variant.get('panal_abierto_mm'):
        # The opened straightener travels with the supports instead of being generated by A13.
        full['elementos'] = [e for e in full['elementos'] if e['tipo'] != 'panal_prolongado']
    return full


def free_section(empty):
    """Smallest open chamber section, without car, in the stretch where the traces are born."""
    lib = a13()
    solid = lib.manifold(empty)
    low, high = (-lib.BIG, AIR[0][1], AIR[0][2]), (lib.BIG, AIR[1][1], AIR[1][2])
    rows = [(x, lib.open_area(solid, 0, x, low, high)) for x in range(WINDOW[0], WINDOW[1] + 1, 2)]
    x, area = min(rows, key=lambda row: row[1])
    full = (AIR[1][1] - AIR[0][1]) * (AIR[1][2] - AIR[0][2])
    return dict(x_mm=x, area_mm2=float(area), fraccion_ocupada=float(1 - area / full),
                tramo_x_mm=list(WINDOW), clasificacion='resultado_calculado_cad')


def prepare_geometry(root, c, c12, base13, variants, out):
    """Variant domains as multi-patch surfaces plus the geometric report; no CFD involved."""
    import circuito_aire_a12 as a12
    lib = a13()
    base = lib.load_base(root, c12)
    registered = a12.derive(root, c12)
    reserve = next(r['limites_mm'] for r in base['catalogo']['referencias_no_imprimir'] if r['id'] == 'ref_coche_reserva')
    parity, kept = c['paridad_control'], None
    report = dict(revision='A14-C3', mecanica='C3-M12', base='A13-C3 ' + BASE, unidades_superficies='mm',
                  unidades_calculo='SI', factor_stl_a_si=.001,
                  coche=dict(variante='HISTORICA', dimensiones_mm=base['dimensiones_coche'],
                             posicion_cad_mm=base['posicion_coche'], clasificacion='supuesto'),
                  variantes=[], validacion_fisica=False, cad_piezas_candidatas=False)
    declared = []
    for variant in variants:
        full = declaration(c, base13, variant)
        own, notes, honeycomb = variant_base(base, variant, reserve, base13)
        result = lib.domain(full, own)
        folder = out / 'geometria' / variant['id']
        folder.mkdir(parents=True, exist_ok=True)
        ports = []
        for key, mesh in result['parches'].items():
            mesh.export(folder / (key + '.stl'), file_type='stl_ascii')
            ports.append(dict(id=key, area_m2=float(mesh.area) * 1e-6, limites_m=(mesh.bounds * .001).tolist(),
                              caras=len(mesh.faces), sha256=lib.sha(folder / (key + '.stl'))))
        result['fluido'].export(folder / 'dominio.stl', file_type='stl_ascii')
        reloaded = lib.manifold(trimesh.load_mesh(folder / 'dominio.stl', process=False))
        if not math.isclose(reloaded.volume(), result['fluido'].volume, rel_tol=1e-6):
            raise ValueError('Paridad de superficie exportada fallida: ' + variant['id'])
        own_parts = set(variant.get('piezas_retiradas', []))
        if variant['control']:
            kept = set(result['herrajes_a_reubicar'])  # hardware E1S1 already retires, not this study
        entry = dict(id=variant['id'], nombre=variant['nombre'], control=variant['control'],
                     volumen_m3=float(result['fluido'].volume) * 1e-9, superficies=ports,
                     sha256=lib.sha(folder / 'dominio.stl'),
                     seccion_libre_minima=free_section(result['vacio']),
                     piezas_retiradas=[p for p in result['piezas_afectadas'] if p['id'] in own_parts],
                     herrajes_retirados=[h for h in result['herrajes_a_reubicar'] if h not in kept],
                     soportes=notes if not variant['control'] else registered_posts(base), panal=honeycomb,
                     salidas_activas=live_tips(variant, registered),
                     salidas_anadidas=copy.deepcopy(variant.get('salidas_anadidas', [])),
                     vacios_aislados_excluidos_mm3=result['vacios_excluidos_mm3'], aperturas_esperadas=7)
        if len(entry['piezas_retiradas']) != len(own_parts):
            raise ValueError('Pieza retirada sin efecto en ' + variant['id'])
        if variant['control']:
            # The control must be the very E1S1 domain A13 registered, not a lookalike.
            if (entry['sha256'] != parity['sha256_dominio']
                    or not math.isclose(entry['volumen_m3'], parity['volumen_m3'], rel_tol=1e-9)
                    or any(not math.isclose(p['area_m2'], parity['areas_m2'][p['id']], rel_tol=1e-9) for p in ports)):
                raise ValueError('El control A14 no reproduce el dominio E1S1 registrado por A13')
            entry['paridad_con_a13'] = True
        report['variantes'].append(entry)
        declared.append(full)
    lib.dump(out / 'geometria-comparada.json', report)
    return report, declared, base, registered


# --- Cases ----------------------------------------------------------------

def prepare(root, c, c13, c12, base13, variants, out):
    lib = a13()
    geometry, declared, base, registered = prepare_geometry(root, c, c12, base13, variants, out)
    cfg = lib.numerics_config(c13, c12)
    settings = []
    for variant, full in zip(variants, declared):
        sett = lib.setting(c13, c12, registered, variant)
        sett['id'] = 'A14-' + variant['id']
        own = copy.deepcopy(registered)
        own['boquillas'] = live_tips(variant, registered)  # the tip refinement follows the live outlets
        lib.prepare_case(out / 'casos' / sett['id'], cfg, sett, geometry, own, full)
        settings.append(sett)
    lib.dump(out / 'campana.json', settings)
    return geometry, cfg, settings, base, registered


# --- Traces ---------------------------------------------------------------

def outlets(c, variant, registered):
    """Points read in one variant: the five live outlets, added candidates without a jet and free probes."""
    rows = [dict(id=n['ramal'], tipo='activa', punta_mm=[float(v) for v in n['punta_cad_mm']])
            for n in live_tips(variant, registered)]
    x = rows[0]['punta_mm'][0]  # outlet plane of the variant
    for kind, points in (('anadida', variant.get('salidas_anadidas', [])), ('sonda', c['sondas_libres']['puntos'])):
        rows += [dict(id=s['id'], tipo=kind, punta_mm=[x, float(s['y_mm']), float(s['z_mm'])]) for s in points]
    return rows


def car_distance(car):
    """Distance in mm from a point in m to the assumed car surface."""
    import vtk
    from vtk.util.numpy_support import numpy_to_vtk
    points = vtk.vtkPoints()
    points.SetData(numpy_to_vtk(np.ascontiguousarray(car.vertices * .001, dtype=float), deep=True))
    cells = vtk.vtkCellArray()
    for face in car.faces:
        cells.InsertNextCell(3, [int(i) for i in face])
    surface = vtk.vtkPolyData()
    surface.SetPoints(points)
    surface.SetPolys(cells)
    implicit = vtk.vtkImplicitPolyDataDistance()
    implicit.SetInput(surface)
    return lambda point: abs(implicit.EvaluateFunction([float(v) for v in point])) * 1000


def path(grid, seed_m):
    """Mean-flow path from one point: positions in m and the fields carried along it."""
    import vtk
    from vtk.util.numpy_support import vtk_to_numpy
    points = vtk.vtkPoints()
    points.InsertNextPoint(*[float(v) for v in seed_m])
    source = vtk.vtkPolyData()
    source.SetPoints(points)
    tracer = vtk.vtkStreamTracer()
    tracer.SetInputData(grid)
    tracer.SetSourceData(source)
    tracer.SetInputArrayToProcess(0, 0, 0, vtk.vtkDataObject.FIELD_ASSOCIATION_POINTS, 'U')
    tracer.SetIntegrationDirectionToForward()
    tracer.SetIntegratorTypeToRungeKutta45()
    tracer.SetIntegrationStepUnit(vtk.vtkStreamTracer.LENGTH_UNIT)
    tracer.SetInitialIntegrationStep(.0005)
    tracer.SetMinimumIntegrationStep(.00005)
    tracer.SetMaximumIntegrationStep(.002)
    tracer.SetMaximumError(1e-6)
    tracer.SetMaximumPropagation(1.5)
    tracer.SetMaximumNumberOfSteps(20000)
    tracer.SetTerminalSpeed(1e-4)
    tracer.Update()
    line = tracer.GetOutput()
    if line.GetNumberOfPoints() < 2:
        raise ValueError('Salida fuera del aire calculado: ' + str([round(float(v) * 1000, 2) for v in seed_m]))
    fields = {}
    for name in ('U', 'nut'):
        values = line.GetPointData().GetArray(name)
        if values is not None:
            fields[name] = vtk_to_numpy(values).astype(float)
    return vtk_to_numpy(line.GetPoints().GetData()).astype(float), fields


def crossing(x, station):
    hit = np.flatnonzero(x >= station)
    return int(hit[0]) if len(hit) else None


def trace(grid, outlet, t, stations, distance, u_ref, nut_inlet):
    """What the calculated mean flow does with a trace born at one outlet. Not an image of smoke."""
    seed = np.array(outlet['punta_mm'], float) + [t['avance_semilla_mm'], 0, 0]
    points, fields = path(grid, seed * .001)
    x = points[:, 0] * 1000
    step = np.linalg.norm(np.diff(points, axis=0), axis=1)
    length = np.concatenate([[0.], np.cumsum(step)])
    speed = np.linalg.norm(fields['U'], axis=1)
    between = np.maximum((speed[1:] + speed[:-1]) / 2, 1e-6)
    seconds = np.concatenate([[0.], np.cumsum(step / between)])
    first = length <= t['tramo_inicial_mm'] * .001
    marks = {name: crossing(x, value) for name, value in stations.items()}
    # Going back only counts up to the tail of the car: behind it the exit circuit itself turns back.
    ahead = x if marks['cola'] is None else x[:marks['cola'] + 1]
    result = dict(id=outlet['id'], tipo=outlet['tipo'], punta_mm=outlet['punta_mm'],
                  alcance_x_mm=float(x.max()), llega_a_cola=marks['cola'] is not None,
                  retrocede=bool(np.any(np.maximum.accumulate(ahead) - ahead > t['tolerancia_estabilidad_mm'])),
                  velocidad_inicial_relativa=float(fields['U'][first, 0].mean() / u_ref),
                  final_mm=[float(v) * 1000 for v in points[-1]], clasificacion='resultado_calculado')
    result['paso_mm'] = {name: None if i is None else [float(v) * 1000 for v in points[i, 1:]] for name, i in marks.items()}
    if distance is not None:
        gap = np.array([distance(p) for p in points])
        near = gap <= t['distancia_carroceria_mm']
        result['distancia_minima_coche_mm'] = float(gap.min())
        result['distancia_final_coche_mm'] = float(gap[-1])
        result['longitud_junto_al_coche_mm'] = float(step[near[1:] & near[:-1]].sum() * 1000)
    if 'nut' in fields:
        exposure = np.concatenate([[0.], np.cumsum((fields['nut'][1:] + fields['nut'][:-1]) / 2 * np.diff(seconds))])
        index = {}
        for name, i in marks.items():
            straight = nut_inlet * (stations[name] - seed[0]) * .001 / u_ref
            index[name] = None if i is None else float(exposure[i] / straight)
        result['indice_dispersion'] = index
    # Drawn path: only while it stays in the chamber, thinned for the viewer.
    outside = np.flatnonzero(np.any((points * 1000 < AIR[0]) | (points * 1000 > AIR[1]), axis=1))
    last = int(outside[0]) if len(outside) else len(points)
    keep = np.unique(np.concatenate([np.linspace(0, last - 1, min(last, 70)).astype(int),
                                     [i for i in marks.values() if i is not None and i < last]])).astype(int)
    result['camino_mm'] = np.round(points[keep] * 1000, 1).tolist()
    return result


def classify(row, t):
    """Reading aid with declared, assumed thresholds: never an approval criterion."""
    limits, index = t['clases_indice'], row['indice_dispersion']
    if index['techo'] is None:
        # A path that ends on the body is a stagnation line, not a trace lost in a wake.
        return 'impacta' if row['distancia_final_coche_mm'] <= t['distancia_impacto_mm'] else 'no_llega'
    worst = max(v for v in index.values() if v is not None)
    if worst >= limits['revuelta_desde']:
        return 'revuelta'
    if worst <= limits['limpia_hasta'] and not row['retrocede'] and row['recorrido_estable']:
        return 'limpia'
    return 'agitada'


def inlet_viscosity(case):
    """Turbulent viscosity k/omega that the generated dictionaries impose at the inlet."""
    values = []
    for name in ('k', 'omega'):
        found = re.findall(r'\bentrada \{ type fixedValue; value uniform ([0-9.eE+-]+); \}', (case / '0' / name).read_text())
        if len(found) != 1 or not float(found[0]) > 0:
            raise ValueError('Turbulencia de entrada inesperada en ' + name)
        values.append(float(found[0]))
    return values[0] / values[1]


def stations(geometry, t):
    nose, length = geometry['coche']['posicion_cad_mm'][0], geometry['coche']['dimensiones_mm'][0]
    return {name: nose + fraction * length for name, fraction in t['estaciones_fraccion_coche'].items()}


def read_traces(case, c, geometry, variant, registered, car, saved, grid=None):
    """Traces on the last saved field and the stability of their paths on the earlier ones."""
    from postproceso_cfd_a12 import internal_mesh
    lib = a13()
    t, marks = c['trazas'], stations(geometry, c['trazas'])
    u_ref = lib.read(case / 'caso.json')['setting']['u']
    distance = car_distance(car)
    nut_inlet = inlet_viscosity(case)
    if grid is None:
        grid, _ = internal_mesh(case, time=saved[-1])
    rows = [trace(grid, o, t, marks, distance, u_ref, nut_inlet) for o in outlets(c, variant, registered)]
    for time in saved[:-1]:
        earlier, _ = internal_mesh(case, time=time)
        for row in rows:
            old = trace(earlier, row, t, marks, None, u_ref, nut_inlet)
            now, before = row['paso_mm']['techo'], old['paso_mm']['techo']
            moved = (None if None in (now, before) else float(np.linalg.norm(np.subtract(now, before))))
            same = (old['llega_a_cola'] == row['llega_a_cola'] and (now is None) == (before is None)
                    and (moved is None or moved <= t['tolerancia_estabilidad_mm']))
            row.setdefault('campos_anteriores', []).append(dict(
                iteracion=time, llega_a_cola=old['llega_a_cola'], desplazamiento_en_techo_mm=moved, coincide=same))
    for row in rows:
        row['recorrido_estable'] = all(e['coincide'] for e in row.get('campos_anteriores', []))
        row['clase'] = classify(row, t)
    return dict(id=read_id(case), iteracion=saved[-1], viscosidad_turbulenta_entrada_m2_s=nut_inlet,
                estaciones_x_mm=marks, salidas=rows, clasificacion='resultado_calculado', validacion_fisica=False)


def read_id(case):
    return a13().read(case / 'caso.json')['setting']['id']


def birth(grid, rho):
    """Backflow and speed where the traces are born, with the A13 section reader."""
    lib = a13()
    rows = []
    for name, x in BIRTH:
        found = lib.section(grid, rho, name, [x, .12, .15], [1, 0, 0], (lib.EVERY, lib.EVERY, (.09, 1)))
        if isinstance(found, dict):
            raise ValueError('Sección de nacimiento sin aire: ' + name)
        rows.append(found[0])
    return rows


def plane_xy(grid, z, cell=6.):
    """Horizontal cut averaged on a regular X–Y grid for the offline viewer."""
    from postproceso_cfd_a12 import cut
    centres, areas, fields = cut(grid, [.2, .12, z], [0, 0, 1])
    inside = (centres[:, 0] >= AIR[0][0] * .001) & (centres[:, 0] <= AIR[1][0] * .001)
    centres, areas, velocity = centres[inside], areas[inside], fields['U'][inside]
    column = np.floor(centres[:, 0] * 1000 / cell).astype(int)
    row = np.floor(centres[:, 1] * 1000 / cell).astype(int)
    cells, index = np.unique(np.stack([column, row], axis=1), axis=0, return_inverse=True)
    index = index.ravel()
    weight = np.bincount(index, areas)
    mean = np.bincount(index, areas * velocity[:, 0]) / weight
    return dict(z_m=z, celda_mm=cell, x_mm=((cells[:, 0] + .5) * cell).tolist(), y_mm=((cells[:, 1] + .5) * cell).tolist(),
                ux_m_s=np.round(mean, 3).tolist(), clasificacion='resultado_calculado, media por celda del corte')


def digest(rows, kind=None):
    """Counts and medians over the outlets of one kind; never a single score."""
    rows = [r for r in rows if kind is None or r['tipo'] == kind]
    if not rows:
        return None
    roof = [r['indice_dispersion']['techo'] for r in rows if r['indice_dispersion']['techo'] is not None]
    return dict(salidas=len(rows), llegan_a_cola=sum(r['llega_a_cola'] for r in rows),
                retroceden=sum(r['retrocede'] for r in rows),
                limpias=sum(r['clase'] == 'limpia' for r in rows), agitadas=sum(r['clase'] == 'agitada' for r in rows),
                revueltas=sum(r['clase'] == 'revuelta' for r in rows), impactan=sum(r['clase'] == 'impacta' for r in rows),
                no_llegan=sum(r['clase'] == 'no_llega' for r in rows),
                recorrido_estable=sum(r['recorrido_estable'] for r in rows),
                velocidad_inicial_relativa_mediana=float(np.median([r['velocidad_inicial_relativa'] for r in rows])),
                indice_dispersion_techo_mediana=float(np.median(roof)) if roof else None)


def compare(c, c13, root, results, geometry):
    """A13 circuit figures plus the reading of the traces. No variant is selected here."""
    rows = []
    for inherited, r in zip(a13().compare(c13, root, results)['variantes'], results):
        shape = next(v for v in geometry['variantes'] if v['id'] == r['variante'])
        traces = r['trazas']['salidas']
        row = {k: inherited[k] for k in ('id', 'nombre', 'control', 'presion_necesaria_pa', 'oscilacion_ventana_pa',
                                         'camara', 'ventilador', 'clasificacion')}
        row.update(seccion_ocupada_en_nacimiento=shape['seccion_libre_minima']['fraccion_ocupada'],
                   nacimiento=[dict(id=s['id'], x_m=s['punto_m'][0], fraccion_area_retroceso=s['fraccion_area_retroceso'],
                                    velocidad_media_m_s=s['velocidad_media_m_s']) for s in r['nacimiento']],
                   trazas_activas=digest(traces, 'activa'), trazas_anadidas=digest(traces, 'anadida'),
                   sondas_libres=digest(traces, 'sonda'))
        if not r['control']:
            row['presion_respecto_control'] = inherited['presion_respecto_control']
        rows.append(row)
    return dict(revision='A14-C3', base='A13-C3 ' + BASE, condicion=c13['condicion'], lectura_trazas=c['trazas'],
                variantes=rows, diseno_seleccionado=None,
                clasificacion='cribado comparativo; sin contraste de mallas, aerosol ni validación física')


# --- Delivery -------------------------------------------------------------

def closure(root, c, c13, c12):
    names = set(a13().closure(root, c13, c12)) | set(SOURCES) | {CONFIG}
    names.update(e['ruta'] for e in c['fuentes'])
    return sorted(names)


def preserve(root):
    # Historical deliveries and every existing trial record remain byte-identical.
    lib = a13()
    files = {}
    for folder in ('outputs', 'electronica', 'firmware', 'GTWIND'):
        if (root / folder).exists():
            for p in (root / folder).rglob('*'):
                if p.is_file() and '.git' not in p.relative_to(root).parts and not p.is_relative_to(root / OUTPUT):
                    files[str(p.relative_to(root))] = lib.sha(p)
    return files


def report(out, state):
    lib = a13()
    number, percent = lib.number, lib.percent
    approved = state['resultado'] == 'aprobado'
    text = '# A14-C3 · Peine de trazas sobre E1S1\n\nEstado: **' + state['resultado'].upper() + '**.\n\n'
    text += ('M12/N4 y E1 siguen vigentes. Fabricación sin liberar; niebla OFF. Diseño seleccionado: ninguno. '
             'Los soportes son volúmenes candidatos: no hay piezas diseñadas, tubos ni encaje comprobado.\n\n')
    if not approved:
        text += 'El cribado no tiene aprobación: ' + state.get('error', 'comprobaciones pendientes') + '\n\n'
        text += 'No se publican trazas ni presiones como resultado. Corregir el fallo registrado y repetir.\n'
        (out / 'INFORME.md').write_text(text)
        return
    comparison = state['comparacion']
    condition, rows, reading = comparison['condicion'], comparison['variantes'], comparison['lectura_trazas']
    text += ('Cribado comparativo sobre el circuito E1S1 de A13 a ' + number(condition['velocidad_equivalente_m_s'])
             + ' m/s equivalentes, coche supuesto ' + condition['coche'] + ', ' + condition['modelo'] + ', malla '
             + condition['malla'] + ' con zona fina común hasta el coche y ' + str(condition['iteraciones'])
             + ' iteraciones. Cinco salidas activas con los caudales N4; las añadidas se leen sin chorro. '
             'Sólo se interpretan diferencias entre variantes.\n\n')
    text += ('## Aire donde nacen las trazas\n\n| Variante | Sección ocupada | Retroceso a 30 / 40 / 52 mm | '
             'Retroceso junto al coche | Presión necesaria (Pa) |\n|---|---:|---:|---:|---:|\n')
    for r in rows:
        text += ('| ' + r['id'] + ' · ' + r['nombre'] + ' | ' + percent(r['seccion_ocupada_en_nacimiento']) + ' | '
                 + ' / '.join(percent(s['fraccion_area_retroceso']) for s in r['nacimiento']) + ' | '
                 + percent(r['camara']['retroceso_medio_zona_coche']) + ' | ' + number(r['presion_necesaria_pa'])
                 + ' ± ' + number(r['oscilacion_ventana_pa'] / 2, 2) + ' |\n')
    text += ('\nSección ocupada: parte de la sección de cámara que tapan soportes y salidas en su tramo más cerrado '
             'entre el panal y el coche, medida en CAD sin coche. Retroceso: fracción del área con velocidad contraria.\n\n')
    limits = reading['clases_indice']
    for label, key in (('Trazas de las cinco salidas activas', 'trazas_activas'),
                       ('Trazas de las salidas añadidas, sin chorro', 'trazas_anadidas'),
                       ('Sondas de aire libre, lejos de cualquier soporte', 'sondas_libres')):
        text += ('## ' + label + '\n\n| Variante | Puntos | Llegan a la cola | Retroceden | Limpias | Agitadas | '
                 'Revueltas | Impactan | No llegan | Recorrido estable | Velocidad inicial | Índice en el techo |\n'
                 '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|\n')
        for r in rows:
            d = r[key]
            if d is None:
                text += '| ' + r['id'] + ' | — | — | — | — | — | — | — | — | — | — | — |\n'
                continue
            text += ('| ' + r['id'] + ' | ' + ' | '.join(str(d[k]) for k in (
                'salidas', 'llegan_a_cola', 'retroceden', 'limpias', 'agitadas', 'revueltas', 'impactan', 'no_llegan',
                'recorrido_estable')) + ' | ' + percent(d['velocidad_inicial_relativa_mediana']) + ' | '
                + number(d['indice_dispersion_techo_mediana'], 2) + ' |\n')
        text += '\n'
    text += ('Cada traza es el recorrido del campo medio calculado desde 1 mm por delante de su salida. Velocidad inicial: '
             'media en los primeros ' + number(reading['tramo_inicial_mm']) + ' mm respecto a la equivalente. Índice de '
             'dispersión: viscosidad turbulenta modelada acumulada sobre el tiempo de recorrido, dividida por la de un '
             'recorrido recto a la velocidad equivalente en aire sin perturbar: vale 1 ahí y baja en aire más rápido. '
             'Recorrido estable: coincide en los tres campos guardados dentro de '
             + number(reading['tolerancia_estabilidad_mm']) + ' mm a la altura del techo. Limpia: índice hasta '
             + number(limits['limpia_hasta']) + ', sin retroceso y con recorrido estable. Revuelta: índice desde '
             + number(limits['revuelta_desde']) + '. Agitada: el resto de las que llegan al techo. Impacta: termina sobre '
             'la carrocería, como una línea de remanso. Son ayudas de lectura con umbrales supuestos, no criterios.\n\n')
    text += '## Salida por salida\n\n'
    for r in state['variantes']:
        text += ('### ' + r['variante'] + ' · ' + r['nombre'] + '\n\n| Punto | Tipo | Y; Z (mm) | Velocidad inicial | '
                 'Alcance X (mm) | Índice capó / techo / cola | Junto al coche (mm) | Clase | Estable |\n'
                 '|---|---|---:|---:|---:|---:|---:|---|---|\n')
        for s in r['trazas']['salidas']:
            i = s['indice_dispersion']
            text += ('| ' + s['id'] + ' | ' + s['tipo'] + ' | ' + number(s['punta_mm'][1], 4) + '; ' + number(s['punta_mm'][2], 4)
                     + ' | ' + percent(s['velocidad_inicial_relativa']) + ' | ' + number(s['alcance_x_mm']) + ' | '
                     + ' / '.join(number(i[k], 2) for k in ('capo', 'techo', 'cola')) + ' | '
                     + number(s['longitud_junto_al_coche_mm']) + ' | ' + s['clase'].replace('_', ' ') + ' | '
                     + ('sí' if s['recorrido_estable'] else 'no') + ' |\n')
        text += '\n'
    text += '## Qué cambiaría en el montaje\n\n'
    for v in state['geometria']['variantes']:
        if v['control']:
            continue
        text += ('- **' + v['id'] + ' · ' + v['nombre'] + ':** retira ' + str(len(v['piezas_retiradas'])) + ' piezas M12 y '
                 + str(len(v['herrajes_retirados'])) + ' herrajes; añade ' + str(len(v['soportes']))
                 + ' volúmenes de soporte'
                 + (' y abre ' + str(v['panal']['celdas_abiertas']) + ' celdas en el panal' if v['panal'] else '') + '; ' + str(len(v['salidas_activas']) + len(v['salidas_anadidas']))
                 + ' salidas evaluadas, ' + str(len(v['salidas_anadidas'])) + ' de ellas añadidas.\n')
    text += ('\nRetirar una pieza en el cálculo no es rediseñarla: tubos, distribuidor, reparto de caudal entre salidas, '
             'impresión y mantenimiento siguen sin resolver. Las piezas de E1S1 que A13 listó se mantienen.\n\n')
    text += ('## Alcance\n\nUna sola malla, sin contraste; flujo con oscilación residual; turbulencia modelada por RANS a un '
             'Reynolds bajo, con intensidad de entrada supuesta; coche de forma supuesta y miniatura sin medir; ventilador '
             'sin palas ni curva. Las salidas añadidas no inyectan caudal y el caudal de niebla disponible es desconocido. '
             'Sin aerosol, gotas, evaporación ni visibilidad: el estudio ordena variantes, no predice la imagen. '
             'No sustituye a A12/A13 ni a un ensayo.\n\n')
    text += ('## Siguiente paso propuesto\n\nElegir soporte y reparto de salidas. Después: CAD de las piezas de E1S1 y del '
             'peine con encaje, servicios y mantenimiento, recálculo del reparto de caudal con el número de salidas elegido '
             'y repetición del cálculo con contraste de mallas antes de proponer una revisión de montaje.\n')
    (out / 'INFORME.md').write_text(text)


def outline(geometry, variant):
    """Supports and outlets as plain boxes and outlines for the viewer, mm."""
    shape = next(v for v in geometry['variantes'] if v['id'] == variant['id'])
    outlines = {e['id']: e.get('contorno_xy_mm') for e in variant.get('soportes', [])}
    # The control draws its three registered posts; a candidate, its declared supports.
    drawn = [dict(id=s['id'], limites_mm=s['limites_mm'], contorno_xy_mm=outlines.get(s['id'])) for s in shape['soportes']]
    return dict(soportes=drawn, registrado_m12=variant['control'])


def viewer_payload(state):
    payload = dict(revision='A14-C3', resultado=state['resultado'], error=state.get('error'),
                   comprobadas=len(state['variantes']), exigidas=len(state.get('campana', [])) or None)
    if state['resultado'] != 'aprobado':
        return payload
    payload.update(comparacion=state['comparacion'], cortes=state['cortes'], dibujo=state['dibujo'],
                   coche=state['geometria']['coche'], perfil_coche=state['perfil_coche'],
                   trazas={r['variante']: r['trazas']['salidas'] for r in state['variantes']},
                   estaciones_x_mm=state['variantes'][0]['trazas']['estaciones_x_mm'],
                   descripciones=state['descripciones'])
    return payload


def render_viewer(out, state):
    template = (ROOT / 'cad/visor_peine_a14.html').read_text()
    # Embedded payload: the viewer works from file:// with no server or CDN.
    payload = json.dumps(viewer_payload(state), ensure_ascii=False, allow_nan=False).replace('</', '<\\/')
    if template.count('__DATOS_A14__') != 1:
        raise ValueError('Plantilla del visor A14 inesperada')
    (out / 'visor-peine-a14.html').write_text(template.replace('__DATOS_A14__', payload))


def browser(out):
    subprocess.run(['node', str(ROOT / 'tests/peine_a14_visor_test.cjs'), str(out / 'visor-peine-a14.html')], check=True)
    a13().dump(out / 'verificacion-visor.json', dict(aprobado=True, visor_local=True))


def evidence(out, state):
    lib = a13()
    saved = {k: v for k, v in state.items() if k not in ('cortes', 'dibujo')}  # drawn data live in cases and viewer
    lib.dump(out / 'estado-ejecucion.json', saved)
    lib.dump(out / 'verificacion-cribado.json', dict(
        revision='A14-C3', resultado=state['resultado'], aprobado=state['resultado'] == 'aprobado',
        error=state.get('error'), variantes_aprobadas=len(state['variantes']),
        variantes_exigidas=len(state.get('campana', [])) or None,
        integrales={r['variante']: r['integrales'] for r in state['variantes']},
        mallas={r['variante']: dict(celdas=r['malla']['celdas'], incidencias_declaradas=r['malla']['incidencias_declaradas'])
                for r in state['variantes']},
        validacion_fisica=False, diseno_seleccionado=None, cad_piezas_candidatas=False))
    if state['resultado'] == 'aprobado':
        lib.dump(out / 'comparacion.json', state['comparacion'])
    else:
        (out / 'comparacion.json').unlink(missing_ok=True)
    render_viewer(out, state)
    report(out, state)


def package(root, c, c13, c12, out, state):
    lib = a13()
    sources = closure(root, c, c13, c12)
    files = {str(p.relative_to(out)): p for p in sorted(out.rglob('*')) if p.is_file()
             and p.name not in ('manifest.json', PACKAGE, FAILED, '.gtwind-cfd.pid')}
    manifest = dict(revision='A14-C3', resultado=state['resultado'], aprobado=state['resultado'] == 'aprobado',
                    fuentes={name: lib.sha(root / name) for name in sources},
                    archivos={name: lib.sha(p) for name, p in files.items() if not lib.regenerable(out, name)},
                    superficies_regenerables={name: lib.sha(p) for name, p in files.items() if lib.regenerable(out, name)},
                    validacion_fisica=False, diseno_seleccionado=None, cad_piezas_candidatas=False)
    lib.dump(out / 'manifest.json', manifest)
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
import peine_trazas_a14 as a
import revision_circuito_a13 as a13
c, c13, c12, base13, variants = a.resolve(root)
geometry, cfg, settings, base, registered = a.prepare(root, c, c13, c12, base13, variants, root / a.OUTPUT)
a13.vtk_warnings()
again = {}
for sett, variant in zip(settings, variants):
    case = saved / "casos" / sett["id"]
    if (case / "resultado-caso.json").is_file():
        times = [int(p.name) for p in a13.time_folders(case)]
        diagnostic, grid = a13.diagnose(case, cfg, sett, times[-1])
        again[sett["id"]] = dict(diagnostico=diagnostic, nacimiento=a.birth(grid, cfg["fisica"]["rho_kg_m3"]),
                                 trazas=a.read_traces(case, c, geometry, variant, registered, base["coche"], times, grid))
a13.dump(root / a.OUTPUT / "lecturas-recalculadas.json", again)
'''


def reproduce(package_path, navegador):
    """Rebuild surfaces and dictionaries from the packaged sources and re-read the packaged fields."""
    lib = a13()
    with tempfile.TemporaryDirectory(prefix='gtwind-a14-repro-') as temp:
        directory = Path(temp)
        with zipfile.ZipFile(package_path) as z:
            for name in z.namelist():
                if not (directory / name).resolve().is_relative_to(directory.resolve()):
                    raise ValueError('Ruta insegura en ZIP')
            z.extractall(directory)
        root, saved = directory / 'fuentes', directory / 'resultados'
        manifest = lib.read(saved / 'manifest.json')
        for name, digest_ in manifest['fuentes'].items():
            if lib.sha(root / name) != digest_:
                raise ValueError('Fuente empaquetada divergente: ' + name)
        for name, digest_ in manifest['archivos'].items():
            if lib.sha(saved / name) != digest_:
                raise ValueError('Resultado empaquetado divergente: ' + name)
        rebuilt = root / OUTPUT
        rebuilt.mkdir(parents=True)
        subprocess.run([sys.executable, '-c', REBUILD, str(saved)], cwd=root, check=True)
        for name in ('geometria-comparada.json', 'campana.json'):
            if lib.read(rebuilt / name) != lib.read(saved / name):
                raise ValueError('Reconstrucción divergente: ' + name)
        for name, digest_ in manifest['superficies_regenerables'].items():
            if lib.sha(rebuilt / name) != digest_:
                raise ValueError('Superficie reconstruida divergente: ' + name)
        cases = [sett['id'] for sett in lib.read(saved / 'campana.json')]
        for case in cases:
            name = 'casos/' + case + '/entrada-generada-huellas.json'
            if lib.read(rebuilt / name) != lib.read(saved / name):
                raise ValueError('Diccionarios reconstruidos divergentes: ' + case)
        again = lib.read(rebuilt / 'lecturas-recalculadas.json')
        if manifest['aprobado'] and set(again) != set(cases):
            raise ValueError('Faltan campos empaquetados para recalcular las lecturas')
        for case, reading in again.items():
            stored = lib.read(saved / 'casos' / case / 'resultado-caso.json')
            if not all(lib.close(reading[k], stored[k], 1e-6) for k in ('diagnostico', 'nacimiento', 'trazas')):
                raise ValueError('Lectura recalculada divergente: ' + case)
        if navegador:
            subprocess.run(['node', str(root / 'tests/peine_a14_visor_test.cjs'),
                            str(saved / 'visor-peine-a14.html')], check=True)
        return dict(aprobado=True, fuentes=len(manifest['fuentes']), archivos=len(manifest['archivos']),
                    superficies_reconstruidas=len(manifest['superficies_regenerables']),
                    diccionarios_reconstruidos=len(cases), lecturas_recalculadas=len(again),
                    visor_verificado=bool(navegador), resultado_cribado=manifest['resultado'],
                    alcance='Superficies y diccionarios reconstruidos desde las fuentes del ZIP; secciones y trazas releídas de los campos empaquetados. Mallas y soluciones se recalculan con el comando del estudio.')


def run(navegador=False, reproducir=False):
    import openfoam_a12 as of
    lib = a13()
    root, out = ROOT, ROOT / OUTPUT
    out.mkdir(parents=True, exist_ok=True)
    before = preserve(root)
    # Keep previous packages with hashes before replacing current evidence.
    for name in (PACKAGE, FAILED):
        old = out / name
        if old.exists():
            history = root / 'outputs/historico'
            history.mkdir(exist_ok=True)
            destination = history / (out.name + '-' + lib.sha(old) + '.zip')
            if not destination.exists():
                shutil.copy2(old, destination)
            old.unlink()
    for name in ('verificacion-cribado.json', 'verificacion-reproduccion.json', 'verificacion-visor.json',
                 'manifest.json', 'comparacion.json'):
        (out / name).unlink(missing_ok=True)
    state = dict(revision='A14-C3', resultado='pendiente', variantes=[], cortes={}, dibujo={}, diseno_seleccionado=None,
                 validacion_fisica=False, fabricacion_liberada=False, niebla_habilitada=False,
                 cad_piezas_candidatas=False)
    failure = c = c13 = c12 = None
    executed = {}
    try:
        c, c13, c12, base13, variants = resolve(root)
        executed = {name: lib.sha(root / name) for name in closure(root, c, c13, c12)}
        state['fuentes_ejecucion'] = executed
        state['descripciones'] = {v['id']: v['descripcion'] for v in variants}
        print('A14: reconstruyendo ' + str(len(variants)) + ' dominios sobre E1S1 de A13.', flush=True)
        geometry, cfg, settings, base, registered = prepare(root, c, c13, c12, base13, variants, out)
        state['geometria'], state['campana'] = geometry, settings
        state['perfil_coche'] = lib.read(root / 'data/simulacion-humo-a6.json')['settings']['profile']
        engine = of.runtime(cfg, out)
        state['etapa'] = 'malla'
        lib.dump(out / 'estado-ejecucion.json', state)
        print('A14: mallas y continuidad (dos a la vez).', flush=True)
        with ThreadPoolExecutor(max_workers=2) as pool:
            meshes = list(pool.map(lambda sett: lib.mesh_stage(engine, out, cfg, sett), settings))
        lib.vtk_warnings(out / 'registro-vtk.log')
        rho = cfg['fisica']['rho_kg_m3']
        for sett, variant, mesh in zip(settings, variants, meshes):
            case = out / 'casos' / sett['id']
            state['etapa'], state['caso_en_curso'] = 'solucion', sett['id']
            lib.dump(out / 'estado-ejecucion.json', state)
            print('A14: ' + sett['id'] + ' — solución con caudal impuesto en la descarga.', flush=True)
            reused = lib.solve_stage(engine, out, cfg, c13, sett, mesh)
            integrals = lib.acceptance(case, c13, cfg, sett)
            saved = [int(p.name) for p in lib.time_folders(case)]
            diagnostic, grid = lib.diagnose(case, cfg, sett, saved[-1])
            stability = [dict(iteracion=t, **lib.diagnose(case, cfg, sett, t)[0]['camara']) for t in saved]
            traces = read_traces(case, c, geometry, variant, registered, base['coche'], saved, grid)
            cuts = dict(medio=lib.plane(grid, [.2, .12, .1]), planta=plane_xy(grid, .135))
            (case / 'cortes-visor.json').write_text(json.dumps(cuts, allow_nan=False) + '\n')
            result = dict(variante=variant['id'], nombre=variant['nombre'], control=variant['control'],
                          caso=sett['id'], caudal_fan_m3_s=sett['caudal_fan_m3_s'], malla=mesh,
                          solucion_reutilizada_por_huellas=reused, integrales=integrals,
                          diagnostico=diagnostic, estabilidad_camara=stability, nacimiento=birth(grid, rho),
                          trazas=traces)
            lib.dump(case / 'resultado-caso.json', result)
            state['variantes'].append(result)
            state['cortes'][variant['id']] = cuts
            state['dibujo'][variant['id']] = outline(geometry, variant)
        state['comparacion'] = compare(c, c13, root, state['variantes'], geometry)
        state['avisos_celdas_sin_cortar'] = (out / 'registro-vtk.log').read_text(errors='replace').count('cannot be contoured')
        state['resultado'], state['etapa'] = 'aprobado', 'completado'
        state.pop('caso_en_curso', None)
    except Exception as error:
        failure = error
        state['resultado'], state['error'] = 'fallido', str(error)
    try:
        state['historicos'] = lib.check_preserved(root, before)
        changed = [name for name, digest_ in executed.items() if lib.sha(root / name) != digest_]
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
    if None not in (c, c13, c12):
        target = package(root, c, c13, c12, out, state)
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
                    shutil.copy2(approved, history / (out.name + '-' + lib.sha(approved) + '.zip'))
                    approved.unlink()
            lib.dump(out / 'verificacion-reproduccion.json', verification)
            evidence(out, state)
            package(root, c, c13, c12, out, state)
    if failure:
        raise RuntimeError('A14 FALLIDO; conservar casos y registros: ' + str(failure)) from failure
    print('A14 aprobado como cribado: ' + str(out), flush=True)
