"""C3-P1: exact circular elbow, native solids, common CAD/hydraulic tail parameters."""
import math
from pathlib import Path

import cadquery as cq
import numpy as np
import trimesh

from proyecto import ROOT, dump, read, sha
from analizar_niebla_n3 import red_actual, objetivo


def cylinder(diameter, length, start, direction=(0, 0, 1)):
    return cq.Solid.makeCylinder(diameter / 2, length, cq.Vector(*start), cq.Vector(*direction))


def path(params):
    r, z = params['radio_codo_mm'], params['altura_eje_salida_mm']
    start = params['longitud_cola_mm']
    return (cq.Workplane('XZ').moveTo(0, start).lineTo(0, z - r)
            .threePointArc((r - r / math.sqrt(2), z - r + r / math.sqrt(2)), (r, z))
            .lineTo(params['distancia_salida_mm'], z))


def sweep(params, diameter):
    return (cq.Workplane('XY', origin=(0, 0, params['longitud_cola_mm']))
            .circle(diameter / 2).sweep(path(params)).val())


def lumen_probe(params, tail, clearance=.08):
    return sweep(params, params['interior_codo_mm'] - 2 * clearance).fuse(
        cylinder(tail - 2 * clearance, params['longitud_cola_mm'] + .05, (0, 0, -.05)))


def nozzle(params, tail):
    outer = sweep(params, params['exterior_codo_mm']).fuse(
        cylinder(params['exterior_espiga_mm'], params['longitud_espiga_mm'], (0, 0, 0)),
        cylinder(params['exterior_collar_mm'], params['longitud_collar_mm'], (0, 0, params['longitud_espiga_mm'])),
        cylinder(params['exterior_brida_mm'], params['longitud_brida_mm'],
                 (params['inicio_brida_x_mm'], 0, params['altura_eje_salida_mm']), (1, 0, 0)))
    # Same two barb profiles as M12, now analytic cones rather than revolved polygons.
    for dz in (2, 5):
        outer = outer.fuse(cq.Solid.makeCone(2.2, 2.4, .8, cq.Vector(0, 0, dz)),
                           cq.Solid.makeCone(2.4, 2.2, .4, cq.Vector(0, 0, dz + .8)))
    inner = sweep(params, params['interior_codo_mm']).fuse(
        cylinder(tail, params['longitud_cola_mm'] + .1, (0, 0, -.1)),
        cylinder(params['interior_codo_mm'], .3,
                 (params['distancia_salida_mm'] - .1, 0, params['altura_eje_salida_mm']), (1, 0, 0)))
    return outer.cut(inner).clean()


def hydraulic(active, config):
    c = read(ROOT / active['calculo_aire']['configuracion'])
    study = read(ROOT / active['calculo_aire']['rutas'])
    c['entrada_aire_candidata']['longitud_mm'] = config['entrada']['longitud_recta_mm']
    scenarios = []
    for losses in c['sensibilidades_locales']:
        net = red_actual(study['rutas'], c, losses, config['parametros']['colas_mm'], config['entrada']['interior_mm'])
        scenarios.append(dict(perdidas=losses['id'], objetivo=objetivo(net, study['rutas'], c)))
    return dict(revision=config['revision'], geometria=config['revision'],
                referencia=config['referencia'], colas_mm=config['parametros']['colas_mm'],
                longitud_cola_mm=config['parametros']['longitud_cola_mm'],
                interior_entrada_mm=config['entrada']['interior_mm'],
                longitud_entrada_mm=config['entrada']['longitud_recta_mm'], escenarios=scenarios,
                presion_disponible_medida_pa=None, aerosol_simulado=False, perdidas_calibradas=False,
                nota='Red de aire seco con rutas M12 conservadas y longitudes nominales. Codo analítico; pérdidas locales sintéticas.',
                fabricacion_liberada=False)


def generate(active, config):
    out = ROOT / config['salida']
    out.mkdir(parents=True, exist_ok=True)
    dump(out / 'parametros-resueltos.json', config)
    dump(out / 'comparacion-aire.json', hydraulic(active, config))
    parts = []
    scene = trimesh.Scene()
    p = config['parametros']
    for n, d in zip(config['boquillas'], p['colas_mm']):
        solid = nozzle(p, d)
        if not solid.isValid() or len(solid.Solids()) != 1:
            raise ValueError('Boquilla no válida: ' + n['ramal'])
        name = n['id']
        cq.exporters.export(solid, str(out / (name + '.step')))
        solid.exportStl(str(out / (name + '.stl')), tolerance=p['tolerancia_exportacion_mm'],
                        angularTolerance=p['tolerancia_angular_rad'], relative=False, ascii=False)
        mesh = trimesh.load_mesh(out / (name + '.stl'))
        mesh.visual.vertex_colors = [34, 147, 169, 255]
        scene.add_geometry(mesh.copy().apply_scale(.001), node_name=n['ramal'])
        bbox = solid.BoundingBox()
        parts.append(dict(id=name, ramal=n['ramal'], interior_cola_mm=d,
                          volumen_mm3=solid.Volume(), dimensiones_mm=[bbox.xlen, bbox.ylen, bbox.zlen],
                          origen_local_a_mundo_mm=n['centro_entrada_mm'],
                          step=name + '.step', stl=name + '.stl',
                          sha256_step=sha(out / (name + '.step')), sha256_stl=sha(out / (name + '.stl'))))
    # Separate nodes; not a complete vitrina assembly.
    scene.export(out / 'boquillas.glb')
    dump(out / 'catalogo.json', dict(revision=config['revision'], piezas=parts, unidades_stl='mm',
                                   unidades_step='mm', unidades_glb='m', montaje_integrado=False))
    return out


def verify(active, config):
    out = ROOT / config['salida']
    p = config['parametros']
    catalog = read(out / 'catalogo.json')
    source_catalog = read(ROOT / active['mecanica']['catalogo'])
    results = []
    for n, entry, d in zip(config['boquillas'], catalog['piezas'], p['colas_mm']):
        if sha(out / entry['step']) != entry['sha256_step'] or sha(out / entry['stl']) != entry['sha256_stl']:
            raise ValueError('Exportación modificada: ' + n['ramal'])
        step = cq.importers.importStep(str(out / entry['step'])).val()
        if not step.isValid() or len(step.Solids()) != 1:
            raise ValueError('STEP exportado inválido: ' + n['ramal'])
        if abs(step.Volume() - entry['volumen_mm3']) > 1e-6:
            raise ValueError('Volumen STEP divergente')
        probe = lumen_probe(p, d)
        intersection = step.intersect(probe).Volume()
        if intersection > 1e-6:
            raise ValueError('Paso interior bloqueado: ' + n['ramal'])
        # Probe just larger than the tail, within its straight section.
        oversized = step.intersect(cylinder(d + .1, 6, (0, 0, 1))).Volume()
        if oversized < .01:
            raise ValueError('Diámetro de cola incorrecto: ' + n['ramal'])
        exported = trimesh.load_mesh(out / entry['stl'])
        if not exported.is_volume or abs(exported.volume / step.Volume() - 1) > .005:
            raise ValueError('STL y STEP divergentes')
        inst = next(i for i in source_catalog['instancias'] if i['id'] == n['id'])
        reference = trimesh.load_mesh(ROOT / active['mecanica']['salida'] / '3d' / (n['id'] + '.stl'))
        reference.apply_transform(inst['stl_a_mundo_mm'])
        reference.apply_translation(-np.array(n['centro_entrada_mm']))
        bbox_error = float(np.max(np.abs(exported.bounds - reference.bounds)))
        if bbox_error > .025:
            raise ValueError('Envolvente exterior divergente')
        difference = trimesh.boolean.difference([exported, reference], engine='manifold')
        missing = trimesh.boolean.difference([reference, exported], engine='manifold')
        symmetric = abs(difference.volume) + abs(missing.volume)
        ratio = float(symmetric / reference.volume)
        same_bore = config['colas_referencia_mm'][int(n['ramal'][1:]) - 1] == d
        if same_bore and ratio > .025:
            raise ValueError('Diferencia geométrica excesiva: ' + n['ramal'])
        results.append(dict(ramal=n['ramal'], step_valido=True, solidos=1, stl_cerrado=True,
                            hueco_libre=True, exceso_sonda_mm3=intersection, sonda_mayor_detecta_pared=True,
                            error_envolvente_mm=bbox_error, diferencia_simetrica_porcentaje=ratio * 100,
                            comparacion_mismo_interior=same_bore, volumen_step_mm3=step.Volume()))
    report = dict(revision=config['revision'], comprobaciones_superadas=True, boquillas=results,
                  equivalencia_exacta_mallas=False, encaje_montaje_validado=False,
                  limite_diferencia_simetrica_porcentaje=2.5, fabricacion_liberada=False, ensayos_fisicos=0)
    dump(out / 'verificacion-cad.json', report)
    return report
