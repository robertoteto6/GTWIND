"""A15-C3 the same E1S1 air and traces with the assumed car and with the Huracán rebuilt from the supplied mesh.

Each variant is an A14 support variant on the E1S1 domain of A13 with one of
two cars in the reserve: the assumed sections of A6 that A12–A14 used, or the
closed solid of `carroceria_huracan_malla`. Supports, outlets, N4 flows,
numerics and trace reading are those of A13/A14; the only addition is a fine
zone around the car, common to every case. CAD/STL in mm, calculation in SI.
One mesh, modelled turbulence, no aerosol, a third-party mesh of the real car
and an unmeasured miniature: the study tells which conclusions depend on the
car, it predicts no image. M12/N4 and E1 are inputs; nothing is released here.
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
CONFIG = 'data/coche-real-a15.json'
OUTPUT = 'outputs/coche-real-a15-20261012'
PACKAGE, FAILED = 'coche-real-a15.zip', 'cribado-fallido-a15.zip'
SOURCES = ('gtwind.py', 'cad/coche_real_a15.py', 'cad/carroceria_huracan_malla.py', 'cad/peine_trazas_a14.py',
           'cad/revision_circuito_a13.py', 'cad/circuito_aire_a12.py', 'cad/geometria_cfd_a12.py', 'cad/openfoam_a12.py',
           'cad/postproceso_cfd_a12.py', 'cad/visor_coche_a15.html', 'tests/coche_real_a15_test.py',
           'tests/coche_real_a15_visor_test.cjs', 'tests/carroceria_huracan_malla_test.py',
           'docs/53-coche-real-a15.md')
CARS = ('SUPUESTO', 'MALLA')
CLASSES = ('limpia', 'agitada', 'revuelta', 'impacta', 'no_llega')


def a13():
    import revision_circuito_a13
    return revision_circuito_a13


def a14():
    import peine_trazas_a14
    return peine_trazas_a14


def bodywork():
    import carroceria_huracan_malla
    return carroceria_huracan_malla


def resolve(root=ROOT):
    """Validated A15 configuration, the pinned A14 chain, the body declaration and the expanded variants."""
    lib, comb = a13(), a14()
    c = lib.read(root / CONFIG)
    if (c['revision'] != 'A15-C3' or c['mecanica'] != 'C3-M12' or c['electronica_referencia'] != 'C3-E1'
            or c['estudio_base'] != 'A14-C3' or c['configuracion_base'] != comb.CONFIG or c['variante_base'] != comb.BASE
            or c['carroceria'] != bodywork().CONFIG or c['salida'] != OUTPUT
            or any(c[k] is not False for k in ('sustituye_montaje', 'fabricacion_liberada', 'niebla_habilitada',
                                               'validacion_fisica', 'cad_piezas_candidatas'))
            or c['diseno_seleccionado'] is not None):
        raise ValueError('A15: referencias o permisos incompatibles')
    if any(v is not None for v in c['medidas'].values()):
        raise ValueError('A15: las medidas reales requieren expediente de ensayo')
    listed = {e['ruta'] for e in c['fuentes']}
    if not {comb.CONFIG, c['carroceria']} <= listed or len(listed) != len(c['fuentes']):
        raise ValueError('A15: cierre de fuentes incompleto')
    for e in c['fuentes']:
        path = (root / e['ruta']).resolve()
        if not path.is_relative_to(root.resolve()) or not path.is_file() or lib.sha(path) != e['sha256']:
            raise ValueError('Fuente A15 cambiada o ausente: ' + e['ruta'])
    c14, c13, c12, base13, variants14 = comb.resolve(root)
    body = bodywork().resolve(root)
    pinned = {e['ruta'] for e in c14['fuentes']} | {body['malla']['ruta'], body['malla']['materiales'],
                                                    body['dimensiones_publicadas_mm']['fuente']['ruta'], body['miniatura']}
    if not pinned <= listed:
        raise ValueError('A15 debe fijar también las fuentes de A14 y de la carrocería')
    low, high = lib.checked_box(c['refinamiento_coche'], 'A15/refinamiento_coche')
    level = c['refinamiento_coche']['nivel']
    if isinstance(level, bool) or not isinstance(level, int) or not 1 < level <= c12['mallas']['nivel_puntas']:
        raise ValueError('A15: nivel de la zona fina del coche inválido')
    move = c['comparacion']['desplazamiento_apreciable_mm']
    if isinstance(move, bool) or not isinstance(move, (int, float)) or not move > 0:
        raise ValueError('A15: umbral de desplazamiento inválido')
    supports = {v['id']: v for v in variants14}
    parity = c['paridad_supuesto']['sha256_dominio']
    declared = c['variantes']
    if (not declared or len({v['id'] for v in declared}) != len(declared)
            or [v['control'] for v in declared] != [True] + [False] * (len(declared) - 1)
            or declared[0]['coche'] != 'SUPUESTO' or supports.get(declared[0]['soporte'], {}).get('control') is not True):
        raise ValueError('A15: la primera variante debe ser el control E1S1 con el coche supuesto')
    pairs = {}
    for v in declared:
        if not re.fullmatch(r'[A-Z0-9]{2,8}', v['id']) or v['soporte'] not in supports or v['coche'] not in CARS:
            raise ValueError('A15: variante mal declarada: ' + str(v.get('id')))
        if v['coche'] in pairs.setdefault(v['soporte'], {}):
            raise ValueError('A15: soporte y coche repetidos')
        pairs[v['soporte']][v['coche']] = v['id']
    if any(set(p) != set(CARS) for p in pairs.values()) or set(parity) != set(pairs):
        raise ValueError('A15: cada soporte se calcula con los dos coches y declara la paridad de su dominio supuesto')
    if any(not re.fullmatch(r'[0-9a-f]{64}', value) for value in parity.values()):
        raise ValueError('A15: paridad mal declarada')
    variants = []
    for v in declared:
        # The support keeps its own A14 `control` flag (registered masts or candidate); `referencia` is the A15 control.
        variants.append({**copy.deepcopy(supports[v['soporte']]), 'id': v['id'], 'nombre': v['nombre'],
                         'descripcion': v['descripcion'], 'soporte': v['soporte'], 'coche': v['coche'],
                         'referencia': v['control']})
    return dict(c=c, c14=c14, c13=c13, c12=c12, base13=base13, carroceria=body, variantes=variants, parejas=pairs)


# --- Geometry -------------------------------------------------------------

def cars(r, base, root=ROOT):
    """Both obstacles in CAD mm on the reserve position of A12, with what each one is."""
    body, lib = bodywork(), a13()
    cfg = r['carroceria']
    aligned = body.aligned(cfg, root)
    rows = body.comparison(cfg, aligned)
    solid, voxels = body.solid(cfg, aligned)
    check = body.checked_solid(cfg, aligned, solid)
    position = np.array(base['posicion_coche'], float)
    solid.apply_translation(position - [solid.bounds[0][0], 0, 0])
    reserve = np.array(next(e['limites_mm'] for e in base['catalogo']['referencias_no_imprimir']
                            if e['id'] == 'ref_coche_reserva'), float)
    low, high = lib.checked_box(r['c']['refinamiento_coche'], 'A15/refinamiento_coche')
    meshes = dict(SUPUESTO=base['coche'], MALLA=solid)
    for name, mesh in meshes.items():
        if np.any(mesh.bounds[0] < reserve[0] - .001) or np.any(mesh.bounds[1] > reserve[1] + .001):
            raise ValueError('Coche fuera de la reserva: ' + name)
        if np.any(mesh.bounds[0][:2] < low[:2] + 5) or np.any(mesh.bounds[1] > high - 5):
            raise ValueError('La zona fina no envuelve el coche: ' + name)
    notes = dict(
        SUPUESTO=dict(clasificacion='supuesto', origen='Secciones de A6 sobre cotas del coche real divididas entre 18',
                      limites_mm=base['coche'].bounds.tolist(), volumen_mm3=float(base['coche'].volume),
                      caras=len(base['coche'].faces)),
        MALLA=dict(clasificacion=cfg['clasificacion'], origen=cfg['malla']['ruta'], sha256_malla=cfg['malla']['sha256'],
                   limites_mm=solid.bounds.tolist(), volumen_mm3=float(solid.volume), caras=len(solid.faces),
                   comparacion_con_lo_publicado=rows, solido=dict(**voxels, **check)))
    silhouettes = dict(SUPUESTO=assumed_outline(base, root), MALLA=mesh_outline(cfg, aligned, position))
    return meshes, notes, silhouettes


def assumed_outline(base, root):
    profile = np.array(a13().read(root / 'data/simulacion-humo-a6.json')['settings']['profile'], float)
    (x0, y0, z0), (length, width, height) = base['posicion_coche'], base['dimensiones_coche']
    x = x0 + profile[:, 0] * length
    return dict(perfil=np.round(np.r_[np.c_[x, z0 + profile[:, 3] * height], np.c_[x, z0 + profile[:, 2] * height][::-1]], 2).tolist(),
                planta=np.round(np.r_[np.c_[x, y0 - profile[:, 1] * width], np.c_[x, y0 + profile[:, 1] * width][::-1]], 2).tolist())


def mesh_outline(cfg, aligned, position):
    rows = np.array(bodywork().outline(cfg, aligned, stations=120)['filas'])
    x = position[0] + rows[:, 0]
    return dict(perfil=np.round(np.r_[np.c_[x, position[2] + rows[:, 1]], np.c_[x, position[2] + rows[:, 2]][::-1]], 2).tolist(),
                planta=np.round(np.r_[np.c_[x, position[1] - rows[:, 3]], np.c_[x, position[1] + rows[:, 3]][::-1]], 2).tolist())


def prepare_geometry(root, r, out):
    """Variant domains as multi-patch surfaces plus the geometric report; no CFD involved."""
    import circuito_aire_a12 as a12
    lib, comb = a13(), a14()
    c, c14 = r['c'], r['c14']
    base = lib.load_base(root, r['c12'])
    registered = a12.derive(root, r['c12'])
    reserve = next(e['limites_mm'] for e in base['catalogo']['referencias_no_imprimir'] if e['id'] == 'ref_coche_reserva')
    meshes, notes, silhouettes = cars(r, base, root)
    report = dict(revision='A15-C3', mecanica='C3-M12', base='A13-C3 ' + comb.BASE, unidades_superficies='mm',
                  unidades_calculo='SI', factor_stl_a_si=.001,
                  # Trace stations follow the nose and the published length, the same for both cars.
                  coche=dict(variante='HISTORICA', dimensiones_mm=base['dimensiones_coche'],
                             posicion_cad_mm=base['posicion_coche'], clasificacion='supuesto'),
                  coches=notes, siluetas=silhouettes, zona_fina_coche=c['refinamiento_coche'],
                  variantes=[], validacion_fisica=False, cad_piezas_candidatas=False)
    declared, kept = [], None
    for variant in r['variantes']:
        full = comb.declaration(c14, r['base13'], variant)
        own, supports, honeycomb = comb.variant_base(base, variant, reserve, r['base13'])
        result = lib.domain(full, dict(own, coche=meshes[variant['coche']]))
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
        if variant['control'] and kept is None:
            kept = set(result['herrajes_a_reubicar'])  # hardware E1S1 already retires, not the support variant
        own_parts = set(variant.get('piezas_retiradas', []))
        entry = dict(id=variant['id'], nombre=variant['nombre'], control=variant['referencia'], soporte=variant['soporte'],
                     coche=variant['coche'], volumen_m3=float(result['fluido'].volume) * 1e-9, superficies=ports,
                     sha256=lib.sha(folder / 'dominio.stl'),
                     volumen_coche_restado_mm3=float(result['vacio'].volume - result['fluido'].volume),
                     seccion_libre_minima=comb.free_section(result['vacio']),
                     piezas_retiradas=[p for p in result['piezas_afectadas'] if p['id'] in own_parts],
                     herrajes_retirados=[h for h in result['herrajes_a_reubicar'] if h not in (kept or ())],
                     soportes=supports if not variant['control'] else comb.registered_posts(base), panal=honeycomb,
                     salidas_activas=comb.live_tips(variant, registered),
                     salidas_anadidas=copy.deepcopy(variant.get('salidas_anadidas', [])),
                     vacios_aislados_excluidos_mm3=result['vacios_excluidos_mm3'], aperturas_esperadas=7)
        if not math.isclose(entry['volumen_coche_restado_mm3'], notes[variant['coche']]['volumen_mm3'], rel_tol=1e-4):
            raise ValueError('El coche no queda entero dentro del aire: ' + variant['id'])
        if variant['coche'] == 'SUPUESTO':
            # With the assumed car the domain must be the very one A14 (and A13 for M12) registered.
            if entry['sha256'] != c['paridad_supuesto']['sha256_dominio'][variant['soporte']]:
                raise ValueError('A15 no reproduce el dominio registrado con el coche supuesto: ' + variant['id'])
            entry['paridad_con_a14'] = True
        report['variantes'].append(entry)
        declared.append(full)
    lib.dump(out / 'geometria-comparada.json', report)
    return report, declared, base, registered, meshes


# --- Cases ----------------------------------------------------------------

def refine_car(case, zone):
    """Fine zone around the car, added to the dictionary A13 generates."""
    from openfoam_a12 import vector
    path = case / 'system/snappyHexMeshDict'
    text = path.read_text()
    box = ('coche { type searchableBox; min ' + vector([v / 1000 for v in zone['minimo_mm']]) + '; max '
           + vector([v / 1000 for v in zone['maximo_mm']]) + '; }\n')
    for old, new in (('rejilla { type searchableBox;', box + 'rejilla { type searchableBox;'),
                     ('rejilla { mode inside;', 'coche { mode inside; level ' + str(zone['nivel']) + '; }\nrejilla { mode inside;')):
        if text.count(old) != 1:
            raise ValueError('Diccionario de malla inesperado al añadir la zona del coche')
        text = text.replace(old, new)
    path.write_text(text)


def prepare(root, r, out):
    lib, comb = a13(), a14()
    geometry, declared, base, registered, meshes = prepare_geometry(root, r, out)
    cfg = lib.numerics_config(r['c13'], r['c12'])
    settings = []
    for variant, full in zip(r['variantes'], declared):
        sett = lib.setting(r['c13'], r['c12'], registered, variant)
        sett['id'] = 'A15-' + variant['id']
        own = copy.deepcopy(registered)
        own['boquillas'] = comb.live_tips(variant, registered)  # the tip refinement follows the live outlets
        case = out / 'casos' / sett['id']
        lib.prepare_case(case, cfg, sett, geometry, own, full)
        refine_car(case, r['c']['refinamiento_coche'])
        lib.dump(case / 'entrada-generada-huellas.json', lib.input_stamp(case))
        settings.append(sett)
    lib.dump(out / 'campana.json', settings)
    return geometry, cfg, settings, base, registered, meshes


# --- Comparison -----------------------------------------------------------

def pair(c, assumed, real):
    """What changes for one support when the assumed car gives way to the mesh one. Same outlets, same reading."""
    def pressure(r):
        return -r['integrales']['presion_estatica_descarga_pa']['media_ventana']

    def spread(r):
        p = r['integrales']['presion_estatica_descarga_pa']
        return p['maximo_ventana'] - p['minimo_ventana']

    limit = c['desplazamiento_apreciable_mm']
    before = {s['id']: s for s in assumed['trazas']['salidas']}
    outlets = []
    for now in real['trazas']['salidas']:
        old = before[now['id']]
        moved = {}
        for station in ('capo', 'techo', 'cola'):
            a, b = old['paso_mm'][station], now['paso_mm'][station]
            moved[station] = None if None in (a, b) else float(np.linalg.norm(np.subtract(a, b)))
        outlets.append(dict(id=now['id'], tipo=now['tipo'], clase_supuesto=old['clase'], clase_malla=now['clase'],
                            cambia_de_clase=old['clase'] != now['clase'], desplazamiento_mm=moved,
                            distancia_minima_coche_mm=[old['distancia_minima_coche_mm'], now['distancia_minima_coche_mm']],
                            longitud_junto_al_coche_mm=[old['longitud_junto_al_coche_mm'], now['longitud_junto_al_coche_mm']],
                            indice_techo=[old['indice_dispersion']['techo'], now['indice_dispersion']['techo']]))
    roof = [o['desplazamiento_mm']['techo'] for o in outlets if o['desplazamiento_mm']['techo'] is not None]
    zone = [x['diagnostico']['camara']['retroceso_medio_zona_coche'] for x in (assumed, real)]
    drift = [[s['retroceso_medio_zona_coche'] for s in x['estabilidad_camara']] for x in (assumed, real)]
    noise = max(max(d) - min(d) for d in drift)
    factor = c['factor_diferencia_minima']
    return dict(supuesto=assumed['variante'], malla=real['variante'],
                presion_necesaria_pa=[pressure(assumed), pressure(real)],
                diferencia_presion_declarable=bool(abs(pressure(real) - pressure(assumed)) > factor * max(spread(assumed), spread(real))),
                retroceso_medio_zona_coche=zone,
                diferencia_retroceso_declarable=bool(abs(zone[1] - zone[0]) > factor * noise),
                clases={car: {k: sum(s['clase'] == k for s in x['trazas']['salidas']) for k in CLASSES}
                        for car, x in (('SUPUESTO', assumed), ('MALLA', real))},
                puntos=len(outlets), cambian_de_clase=sum(o['cambia_de_clase'] for o in outlets),
                desplazamiento_techo_mm=dict(mediana=float(np.median(roof)) if roof else None,
                                             maximo=float(max(roof)) if roof else None,
                                             apreciables=sum(v > limit for v in roof), comparables=len(roof)),
                salidas=outlets, clasificacion='resultado_calculado')


def compare(r, root, results, geometry):
    """A13 circuit figures and A14 trace digests per variant, then car against car for each support."""
    comb = a14()
    c, c13 = r['c'], r['c13']
    inherited = comb.compare(r['c14'], c13, root, results, geometry)
    shapes = {v['id']: v for v in geometry['variantes']}
    rows = [dict(row, soporte=shapes[row['id']]['soporte'], coche=shapes[row['id']]['coche']) for row in inherited['variantes']]
    by_id = {x['variante']: x for x in results}
    reading = dict(c['comparacion'], factor_diferencia_minima=c13['criterios']['factor_diferencia_minima'])
    pairs = {support: pair(reading, by_id[ids['SUPUESTO']], by_id[ids['MALLA']]) for support, ids in r['parejas'].items()}
    # Does the order of the supports that A14 read with the assumed car survive the change of car?
    order = {}
    for car in CARS:
        scores = {support: next(x for x in rows if x['id'] == ids[car])['trazas_activas'] for support, ids in r['parejas'].items()}
        order[car] = sorted(scores, key=lambda s: (-scores[s]['limpias'], scores[s]['indice_dispersion_techo_mediana'] or 0))
    condition = dict(c13['condicion'], coche='SUPUESTO y MALLA', malla=c13['condicion']['malla'] + ' con zona fina de nivel '
                     + str(c['refinamiento_coche']['nivel']) + ' alrededor del coche')
    return dict(revision='A15-C3', base=inherited['base'], condicion=condition, lectura_trazas=inherited['lectura_trazas'],
                lectura_comparacion=reading, variantes=rows, parejas=pairs, orden_soportes=order,
                orden_soportes_se_mantiene=order['SUPUESTO'] == order['MALLA'], coches=geometry['coches'],
                diseno_seleccionado=None,
                clasificacion='cribado comparativo; sin contraste de mallas, aerosol ni validación física')


# --- Delivery -------------------------------------------------------------

def closure(root, r):
    names = set(a14().closure(root, r['c14'], r['c13'], r['c12'])) | set(SOURCES) | {CONFIG}
    names.update(e['ruta'] for e in r['c']['fuentes'])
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
    text = '# A15-C3 · Coche real sobre E1S1\n\nEstado: **' + state['resultado'].upper() + '**.\n\n'
    text += ('M12/N4 y E1 siguen vigentes. Fabricación sin liberar; niebla OFF. Diseño seleccionado: ninguno. '
             'La carrocería es una malla de terceros del coche real escalada al largo publicado: no es una medición '
             'de la miniatura.\n\n')
    if not approved:
        text += 'El cribado no tiene aprobación: ' + state.get('error', 'comprobaciones pendientes') + '\n\n'
        text += 'No se publican trazas ni presiones como resultado. Corregir el fallo registrado y repetir.\n'
        (out / 'INFORME.md').write_text(text)
        return
    comparison = state['comparacion']
    condition, rows, pairs = comparison['condicion'], comparison['variantes'], comparison['parejas']
    names = {r['id']: r['nombre'] for r in rows}
    text += ('Cribado comparativo sobre el circuito E1S1 de A13 a ' + number(condition['velocidad_equivalente_m_s'])
             + ' m/s equivalentes, ' + condition['modelo'] + ', malla ' + condition['malla'] + ' y '
             + str(condition['iteraciones']) + ' iteraciones. Dos soportes de A14, cada uno con el coche supuesto y con el '
             'Huracán de malla; mismas salidas, caudales N4 y lectura de trazas. Sólo se interpretan diferencias.\n\n')
    text += '## Los dos coches\n\n| Coche | Qué es | Largo × ancho × alto (mm) | Volumen (cm³) | Caras |\n|---|---|---:|---:|---:|\n'
    for name, note in comparison['coches'].items():
        size = np.subtract(note['limites_mm'][1], note['limites_mm'][0])
        text += ('| ' + name + ' | ' + note['clasificacion'].split('.')[0] + ' | ' + ' × '.join(number(v, 4) for v in size) + ' | '
                 + number(note['volumen_mm3'], 3, .001) + ' | ' + str(note['caras']) + ' |\n')
    text += '\nMalla frente a la ficha del fabricante, sin forzar: '
    text += '; '.join(r['cota'].replace('_', ' ') + ' ' + format(r['diferencia_pct'], '+.1f').replace('.', ',') + ' %'
                      for r in comparison['coches']['MALLA']['comparacion_con_lo_publicado'] if r['cota'] != 'largo') + '.\n\n'
    text += ('## Aire de la cámara\n\n| Variante | Presión necesaria (Pa) | Retroceso a 30 / 40 / 52 mm | '
             'Retroceso junto al coche | Caudal por el tercio inferior |\n|---|---:|---:|---:|---:|\n')
    for r in rows:
        text += ('| ' + r['id'] + ' · ' + r['nombre'] + ' | ' + number(r['presion_necesaria_pa']) + ' ± '
                 + number(r['oscilacion_ventana_pa'] / 2, 2) + ' | '
                 + ' / '.join(percent(s['fraccion_area_retroceso']) for s in r['nacimiento']) + ' | '
                 + percent(r['camara']['retroceso_medio_zona_coche']) + ' | '
                 + percent(r['camara']['tercio_inferior_medio_zona_coche']) + ' |\n')
    text += '\n'
    for label, key in (('Trazas de las cinco salidas activas', 'trazas_activas'),
                       ('Trazas de las salidas añadidas, sin chorro', 'trazas_anadidas'),
                       ('Sondas de aire libre', 'sondas_libres')):
        text += ('## ' + label + '\n\n| Variante | Puntos | Llegan a la cola | Retroceden | Limpias | Agitadas | '
                 'Revueltas | Impactan | No llegan | Recorrido estable | Índice en el techo |\n'
                 '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|\n')
        for r in rows:
            d = r[key]
            if d is None:
                text += '| ' + r['id'] + ' | — | — | — | — | — | — | — | — | — | — |\n'
                continue
            text += ('| ' + r['id'] + ' | ' + ' | '.join(str(d[k]) for k in (
                'salidas', 'llegan_a_cola', 'retroceden', 'limpias', 'agitadas', 'revueltas', 'impactan', 'no_llegan',
                'recorrido_estable')) + ' | ' + number(d['indice_dispersion_techo_mediana'], 2) + ' |\n')
        text += '\n'
    limit = comparison['lectura_comparacion']['desplazamiento_apreciable_mm']
    text += ('## Qué cambia al cambiar de coche\n\n| Soporte | Presión (Pa): supuesto → malla | Retroceso junto al coche | '
             'Puntos que cambian de clase | Desplazamiento en el techo (mm): mediana / máximo | Más de '
             + number(limit) + ' mm |\n|---|---:|---:|---:|---:|---:|\n')
    for support, p in pairs.items():
        m = p['desplazamiento_techo_mm']
        text += ('| ' + support + ' | ' + ' → '.join(number(v) for v in p['presion_necesaria_pa'])
                 + ('' if p['diferencia_presion_declarable'] else ' (dentro de la oscilación)') + ' | '
                 + ' → '.join(percent(v) for v in p['retroceso_medio_zona_coche'])
                 + ('' if p['diferencia_retroceso_declarable'] else ' (dentro de la oscilación)') + ' | '
                 + str(p['cambian_de_clase']) + ' de ' + str(p['puntos']) + ' | ' + number(m['mediana'], 2) + ' / '
                 + number(m['maximo'], 2) + ' | ' + str(m['apreciables']) + ' de ' + str(m['comparables']) + ' |\n')
    text += ('\nOrden de los soportes por trazas activas limpias: con el coche supuesto '
             + ' > '.join(comparison['orden_soportes']['SUPUESTO']) + '; con el de malla '
             + ' > '.join(comparison['orden_soportes']['MALLA']) + '. '
             + ('El orden se mantiene.' if comparison['orden_soportes_se_mantiene'] else 'El orden cambia.') + '\n\n')
    text += '## Punto por punto\n\n'
    for support, p in pairs.items():
        text += ('### ' + support + ' · ' + names[p['supuesto']] + ' frente a ' + names[p['malla']] + '\n\n'
                 '| Punto | Tipo | Clase: supuesto → malla | Desplazamiento capó / techo / cola (mm) | '
                 'Distancia mínima al coche (mm) | Junto al coche (mm) |\n|---|---|---|---:|---:|---:|\n')
        for o in p['salidas']:
            text += ('| ' + o['id'] + ' | ' + o['tipo'] + ' | ' + o['clase_supuesto'].replace('_', ' ') + ' → '
                     + o['clase_malla'].replace('_', ' ') + ' | '
                     + ' / '.join(number(o['desplazamiento_mm'][k], 2) for k in ('capo', 'techo', 'cola')) + ' | '
                     + ' → '.join(number(v, 2) for v in o['distancia_minima_coche_mm']) + ' | '
                     + ' → '.join(number(v) for v in o['longitud_junto_al_coche_mm']) + ' |\n')
        text += '\n'
    text += ('Desplazamiento: distancia entre los puntos por los que pasa la misma traza con uno y otro coche, a la altura '
             'del capó, del techo y de la cola. Clases e índice, como en A14: ayudas de lectura con umbrales supuestos.\n\n')
    text += ('## Alcance\n\nUna sola malla, sin contraste, con celdas de 1,4 mm junto al coche: alerón, espejos, radios y '
             'los 4–5 mm de bajos quedan resueltos con muy pocas celdas. Flujo con oscilación residual; turbulencia '
             'modelada por RANS a un Reynolds bajo. La carrocería procede de una malla de terceros de autor y licencia '
             'desconocidos, 45 mm reales más baja que la ficha y con neumáticos delanteros tan anchos como los traseros; '
             'la miniatura Maisto sigue sin medir. Sin aerosol, gotas ni visibilidad: el estudio dice qué conclusiones '
             'dependen de la forma del coche, no predice la imagen. No sustituye a A12–A14 ni a un ensayo.\n')
    (out / 'INFORME.md').write_text(text)


def viewer_payload(state):
    payload = dict(revision='A15-C3', resultado=state['resultado'], error=state.get('error'),
                   comprobadas=len(state['variantes']), exigidas=len(state.get('campana', [])) or None)
    if state['resultado'] != 'aprobado':
        return payload
    geometry = state['geometria']
    payload.update(comparacion={k: v for k, v in state['comparacion'].items() if k != 'coches'}, cortes=state['cortes'],
                   dibujo=state['dibujo'], siluetas=geometry['siluetas'],
                   coche_de={v['id']: v['coche'] for v in geometry['variantes']},
                   publicado=geometry['coches']['MALLA']['comparacion_con_lo_publicado'],
                   trazas={r['variante']: r['trazas']['salidas'] for r in state['variantes']},
                   estaciones_x_mm=state['variantes'][0]['trazas']['estaciones_x_mm'],
                   descripciones=state['descripciones'])
    return payload


def render_viewer(out, state):
    template = (ROOT / 'cad/visor_coche_a15.html').read_text()
    # Embedded payload: the viewer works from file:// with no server or CDN.
    payload = json.dumps(viewer_payload(state), ensure_ascii=False, allow_nan=False).replace('</', '<\\/')
    if template.count('__DATOS_A15__') != 1:
        raise ValueError('Plantilla del visor A15 inesperada')
    (out / 'visor-coche-a15.html').write_text(template.replace('__DATOS_A15__', payload))


def browser(out):
    subprocess.run(['node', str(ROOT / 'tests/coche_real_a15_visor_test.cjs'), str(out / 'visor-coche-a15.html')], check=True)
    a13().dump(out / 'verificacion-visor.json', dict(aprobado=True, visor_local=True))


def evidence(out, state):
    lib = a13()
    saved = {k: v for k, v in state.items() if k not in ('cortes', 'dibujo')}  # drawn data live in cases and viewer
    lib.dump(out / 'estado-ejecucion.json', saved)
    lib.dump(out / 'verificacion-cribado.json', dict(
        revision='A15-C3', resultado=state['resultado'], aprobado=state['resultado'] == 'aprobado',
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


def package(root, r, out, state):
    lib = a13()
    sources = closure(root, r)
    files = {str(p.relative_to(out)): p for p in sorted(out.rglob('*')) if p.is_file()
             and p.name not in ('manifest.json', PACKAGE, FAILED, '.gtwind-cfd.pid')}
    manifest = dict(revision='A15-C3', resultado=state['resultado'], aprobado=state['resultado'] == 'aprobado',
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


def readings(case, r, cfg, sett, variant, geometry, registered, car, saved=None):
    """Sections and traces of one solved case: the same reading for the run and for the reconstruction."""
    lib, comb = a13(), a14()
    saved = saved or [int(p.name) for p in lib.time_folders(case)]
    diagnostic, grid = lib.diagnose(case, cfg, sett, saved[-1])
    return dict(diagnostico=diagnostic, nacimiento=comb.birth(grid, cfg['fisica']['rho_kg_m3']),
                trazas=comb.read_traces(case, r['c14'], geometry, variant, registered, car, saved, grid)), grid, saved


REBUILD = '''import sys
from pathlib import Path
root = Path.cwd(); saved = Path(sys.argv[1])
sys.path.insert(0, str(root / "cad"))
import coche_real_a15 as a
import revision_circuito_a13 as a13
r = a.resolve(root)
geometry, cfg, settings, base, registered, meshes = a.prepare(root, r, root / a.OUTPUT)
a13.vtk_warnings()
again = {}
for sett, variant in zip(settings, r["variantes"]):
    case = saved / "casos" / sett["id"]
    if (case / "resultado-caso.json").is_file():
        again[sett["id"]] = a.readings(case, r, cfg, sett, variant, geometry, registered, meshes[variant["coche"]])[0]
a13.dump(root / a.OUTPUT / "lecturas-recalculadas.json", again)
'''


def reproduce(package_path, navegador):
    """Rebuild car, surfaces and dictionaries from the packaged sources and re-read the packaged fields."""
    lib = a13()
    with tempfile.TemporaryDirectory(prefix='gtwind-a15-repro-') as temp:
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
            subprocess.run(['node', str(root / 'tests/coche_real_a15_visor_test.cjs'),
                            str(saved / 'visor-coche-a15.html')], check=True)
        return dict(aprobado=True, fuentes=len(manifest['fuentes']), archivos=len(manifest['archivos']),
                    superficies_reconstruidas=len(manifest['superficies_regenerables']),
                    diccionarios_reconstruidos=len(cases), lecturas_recalculadas=len(again),
                    visor_verificado=bool(navegador), resultado_cribado=manifest['resultado'],
                    alcance='Carrocería, superficies y diccionarios reconstruidos desde las fuentes del ZIP; secciones y trazas releídas de los campos empaquetados. Mallas y soluciones se recalculan con el comando del estudio.')


def run(navegador=False, reproducir=False):
    import openfoam_a12 as of
    lib, comb = a13(), a14()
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
    state = dict(revision='A15-C3', resultado='pendiente', variantes=[], cortes={}, dibujo={}, diseno_seleccionado=None,
                 validacion_fisica=False, fabricacion_liberada=False, niebla_habilitada=False,
                 cad_piezas_candidatas=False)
    failure = r = None
    executed = {}
    try:
        r = resolve(root)
        variants = r['variantes']
        executed = {name: lib.sha(root / name) for name in closure(root, r)}
        state['fuentes_ejecucion'] = executed
        state['descripciones'] = {v['id']: v['descripcion'] for v in variants}
        print('A15: reconstruyendo la carrocería y ' + str(len(variants)) + ' dominios sobre E1S1 de A13.', flush=True)
        geometry, cfg, settings, base, registered, meshes = prepare(root, r, out)
        state['geometria'], state['campana'] = geometry, settings
        engine = of.runtime(cfg, out)
        state['etapa'] = 'malla'
        lib.dump(out / 'estado-ejecucion.json', state)
        print('A15: mallas y continuidad (dos a la vez).', flush=True)
        with ThreadPoolExecutor(max_workers=2) as pool:
            grids = list(pool.map(lambda sett: lib.mesh_stage(engine, out, cfg, sett), settings))
        lib.vtk_warnings(out / 'registro-vtk.log')
        for sett, variant, mesh in zip(settings, variants, grids):
            case = out / 'casos' / sett['id']
            state['etapa'], state['caso_en_curso'] = 'solucion', sett['id']
            lib.dump(out / 'estado-ejecucion.json', state)
            print('A15: ' + sett['id'] + ' — solución con caudal impuesto en la descarga.', flush=True)
            reused = lib.solve_stage(engine, out, cfg, r['c13'], sett, mesh)
            integrals = lib.acceptance(case, r['c13'], cfg, sett)
            read, grid, saved = readings(case, r, cfg, sett, variant, geometry, registered, meshes[variant['coche']])
            stability = [dict(iteracion=t, **lib.diagnose(case, cfg, sett, t)[0]['camara']) for t in saved]
            cuts = dict(medio=lib.plane(grid, [.2, .12, .1]), planta=comb.plane_xy(grid, .135))
            (case / 'cortes-visor.json').write_text(json.dumps(cuts, allow_nan=False) + '\n')
            result = dict(variante=variant['id'], nombre=variant['nombre'], control=variant['referencia'],
                          soporte=variant['soporte'], coche=variant['coche'], caso=sett['id'],
                          caudal_fan_m3_s=sett['caudal_fan_m3_s'], malla=mesh, solucion_reutilizada_por_huellas=reused,
                          integrales=integrals, estabilidad_camara=stability, **read)
            lib.dump(case / 'resultado-caso.json', result)
            state['variantes'].append(result)
            state['cortes'][variant['id']] = cuts
            state['dibujo'][variant['id']] = comb.outline(geometry, variant)
        state['comparacion'] = compare(r, root, state['variantes'], geometry)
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
    if r is not None:
        target = package(root, r, out, state)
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
            package(root, r, out, state)
    if failure:
        raise RuntimeError('A15 FALLIDO; conservar casos y registros: ' + str(failure)) from failure
    print('A15 aprobado como cribado: ' + str(out), flush=True)
