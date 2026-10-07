"""A7/A8: register the flow study against a mechanical CAD snapshot (no CAD dependencies)."""
import argparse
import copy
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REVISION = 'A7-C3'


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def derive(mechanical, catalog, sections, base, *, expected_revision='C3-M5', study_revision=REVISION):
    if mechanical['revision'] != expected_revision:
        raise ValueError(f'El adaptador espera {expected_revision}; revisa el registro antes de enlazar otra revisión.')
    if catalog['revision'] != mechanical['revision'] or sections['revision'] != mechanical['revision']:
        raise ValueError('Las revisiones de mecánica, catálogo y secciones no coinciden.')
    refs = {r['id']: r['limites_mm'] for r in catalog['referencias_no_imprimir']}
    left, right, roof = [refs[k] for k in ['ref_panel_lateral_1', 'ref_panel_lateral_2', 'ref_panel_techo']]
    floor = mechanical['origen_camara_mm'][2]
    origin = [max(left[0][0], right[0][0], roof[0][0]), left[1][1], floor]
    upper = [min(left[1][0], right[1][0], roof[1][0]), right[0][1], roof[0][2]]
    size = [b-a for a, b in zip(origin, upper)]
    if any(abs(a-b) > 1e-6 for a, b in zip(size, mechanical['camara_libre_entre_cristales_mm'])):
        raise ValueError('La cámara declarada no coincide con las caras interiores del catálogo.')
    if any(abs(a-b) > 1e-6 for a, b in zip(size[1:], sections['seccion_visible_mm'])):
        raise ValueError('La sección visible no coincide con el catálogo.')
    domains = [
        dict(id=mechanical['revision'].lower().removeprefix('c3-')+'-visible', name=f"{mechanical['revision']} · entre cristales", chamber=size, originCAD=origin),
        dict(id='nominal-c3', name='C3 nominal · antecedente A4–A6', chamber=mechanical['camara_nominal_mm'], originCAD=mechanical['origen_camara_mm'])]
    nozzles = []
    for r in catalog['referencias_no_imprimir']:
        if not r['id'].startswith('ref_tubo_'):
            continue
        low, high = r['limites_mm']
        point = [high[0], (low[1]+high[1])/2, (low[2]+high[2])/2]
        if abs(point[0]-mechanical['boquillas']['punta_x_mm']) > 1e-6:
            raise ValueError('La punta declarada no coincide con la referencia de tubo.')
        if abs((high[1]-low[1])-mechanical['boquillas']['tubo_exterior_mm']) > 1e-6:
            raise ValueError('La referencia de tubo tiene otro diámetro exterior.')
        identity = r['id'].removeprefix('ref_tubo_')
        nozzles.append(dict(id=r['id'], name=('Central' if identity.startswith('2_') else 'Lateral '+('izquierdo' if identity.startswith('1_') else 'derecho'))+' · '+identity.split('_')[1]+' mm', pointCAD=point, guide='guia_tubo_'+identity))
    if len(nozzles) != 5 or 'ref_tubo_2_55' not in {n['id'] for n in nozzles}:
        raise ValueError('Se esperaban cinco salidas nominales y la guía central de 55 mm.')
    reserve = refs['ref_coche_reserva']
    cfg = copy.deepcopy(base)
    cfg['metadata'].update(revision=study_revision, fecha='2026-10-05', salida='outputs/simulacion-humo-'+study_revision.split('-')[0].lower()+'-20261005')
    s = cfg['settings']
    s['car'] = mechanical['dimensiones_coche_medidas_mm'] or mechanical['dimensiones_coche_estimadas_mm']
    s.update(chamber=size, front=reserve[0][0]-origin[0], base=reserve[0][2]-origin[2],
             offset=(reserve[0][1]+reserve[1][1])/2-origin[1]-size[1]/2,
             nozzle=[v-o for v, o in zip(next(n['pointCAD'] for n in nozzles if n['id']=='ref_tubo_2_55'), origin)])
    cfg['integracion'] = dict(exteriorMM=mechanical['exterior_mm'],revision_mecanica=mechanical['revision'], domains=domains, nozzles=nozzles,
        carReserveCAD=reserve, nozzleDiameterMM=mechanical['boquillas']['tubo_interior_mm'], entrySectionMM=sections['seccion_entrada_mm'], targetSpeeds=mechanical['velocidades_objetivo_m_s'],
        modelScope='Caja rectangular registrada entre cristales + coche. Sin plenums, rejilla, mástiles, luces, soportes ni pérdidas del ventilador.',
        carLocationRule='Frente y apoyo en el mínimo de la reserva CAD; centro y en el centro de la reserva. Carrocería supuesta, sin medir.',
        sources=[], validatedPhysically=False)
    cfg['limitaciones'].append(cfg['integracion']['modelScope'])
    plans = []
    for u in mechanical['velocidades_objetivo_m_s']:
        speed_id = f'U{round(u*100):03d}'
        for nozzle in [next(n for n in nozzles if n['id']=='ref_tubo_2_55')] + nozzles:
            control = len(plans) % 6 == 0
            case = copy.deepcopy(s)
            case.update(u=u, v=u, withCar=not control, nozzle=[v-o for v, o in zip(nozzle['pointCAD'], origin)])
            identity = f'{study_revision.split("-")[0]}-{mechanical["revision"].split("-")[1]}-{speed_id}-'+('VACIA' if control else nozzle['id'].removeprefix('ref_tubo_'))
            plans.append(dict(id=identity, name=('Control cámara vacía' if control else nozzle['name'])+f' · U={u:.2f} m/s',
                nozzleId=nozzle['id'], controlId=f'{study_revision.split("-")[0]}-{mechanical["revision"].split("-")[1]}-{speed_id}-VACIA', settings=case,
                objetivo='Comparar el recorrido con el control a igual U/V y una salida activa.',
                estado='Propuesto; sin ensayo físico', physicalMeasurements=None))
    cfg['integracion']['plans'] = plans
    return cfg


def prepare(mechanical_path=None, config_path=None, output=None, *, study_revision=REVISION):
    mechanical_path = Path(mechanical_path or ROOT/'data/c3-servicios.json')
    mechanical = read(mechanical_path)
    source_output = ROOT/mechanical['salida']
    catalog_path, sections_path = source_output/'catalogo.json', source_output/'secciones-y-caudales.json'
    base_path = ROOT/'data/simulacion-humo-a6.json'
    expected = 'C3-M6' if study_revision == 'A8-C3' else 'C3-M5'
    cfg = derive(mechanical, read(catalog_path), read(sections_path), read(base_path), expected_revision=expected, study_revision=study_revision)
    for p in [mechanical_path, catalog_path, sections_path, base_path]:
        cfg['integracion']['sources'].append(dict(path=str(p.relative_to(ROOT)), sha256=sha(p)))
    config_path = Path(config_path or ROOT/('data/simulacion-humo-'+study_revision.split('-')[0].lower()+'.json'))
    out = Path(output or ROOT/cfg['metadata']['salida'])
    if study_revision == 'A8-C3':
        legacy_path = ROOT/'data/simulacion-humo-a7.json'
        legacy = read(legacy_path)['integracion']
        cfg['cuaderno'] = dict(schema=1, registros_previos=[legacy], storageKey='gtwind-cuaderno-ensayos-v1')
        cfg['integracion']['sources'].append(dict(path=str(legacy_path.relative_to(ROOT)), sha256=sha(legacy_path)))
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2)+'\n')
    out.mkdir(parents=True, exist_ok=True)
    (out/'enlace-proyecto.json').write_text(json.dumps(cfg['integracion'], ensure_ascii=False, indent=2)+'\n')
    (out/'matriz-ensayos.json').write_text(json.dumps(cfg['integracion']['plans'], ensure_ascii=False, indent=2)+'\n')
    fields = ['id', 'estado', 'revision_mecanica', 'salida_cad', 'control_id', 'con_coche', 'U_objetivo_m_s', 'V_supuesta_m_s',
              'punta_x_cad_mm', 'punta_y_cad_mm', 'punta_z_cad_mm', 'caudal_ideal_visible_m3_h']
    rows = []
    for plan in cfg['integracion']['plans']:
        case = plan['settings']
        point = [a+b for a, b in zip(case['nozzle'], cfg['integracion']['domains'][0]['originCAD'])]
        rows.append(dict(zip(fields, [plan['id'], plan['estado'], mechanical['revision'], plan['nozzleId'], plan['controlId'],
            case['withCar'], case['u'], case['v'], *point, case['u']*size_area(case['chamber'])*3600])))
    with (out/'matriz-ensayos.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fields);writer.writeheader();writer.writerows(rows)
    # Physical evidence belongs to the user: never replace existing observations.
    register = out/'registro-ensayos.csv'
    if not register.exists():
        measurement_fields = ['fecha_ensayo', 'U_medida_m_s', 'V_medida_m_s', 'gota_medida_um', 'video_referencia',
            'visibilidad_antes_sobre_detras', 'tiempo_llegada_s', 'tiempo_despejado_s', 'condensacion_observada', 'ruido_observado', 'observaciones']
        with register.open('w', newline='') as f:
            writer = csv.DictWriter(f, fields+measurement_fields);writer.writeheader();writer.writerows(rows)
    return cfg, out


def size_area(chamber):
    return chamber[1]*chamber[2]/1e6


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revision', choices=['A7-C3', 'A8-C3'], default='A8-C3')
    parser.add_argument('--mechanical', type=Path)
    parser.add_argument('--config-output', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    mechanical_path = args.mechanical or (ROOT/'data/c3-modulos.json' if args.revision == 'A8-C3' else None)
    cfg, out = prepare(mechanical_path, args.config_output, args.output, study_revision=args.revision)
    from generar_simulacion_humo import generar
    print(json.dumps(generar(args.config_output or ROOT/('data/simulacion-humo-'+args.revision.split('-')[0].lower()+'.json'), out), ensure_ascii=False))
