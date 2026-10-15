#!/usr/bin/env python3
"""Single entry point for project status, the parametric pilot and isolated M12 checks."""
import argparse
import importlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import zipfile

ROOT = Path(__file__).resolve().parent
# Entradas de proyecto-activo.json que describen la referencia vigente, no un estudio registrado.
REFERENCES = ('mecanica', 'electronica', 'calculo_aire', 'simulador_exploratorio')
sys.path.insert(0, str(ROOT / 'cad'))
from proyecto import checked_path, check_sources, dump, read, resolve, resolve_campana, resolve_humedo, sha, status


def current_status():
    result = status()
    active = read(ROOT / 'data/proyecto-activo.json')
    for key, revision, parts in (('mastiles_parametricos_candidato', 'C3-P7', 31),
                                 ('extremos_parametricos_candidato', 'C3-P8', 46),
                                 ('base_suelo_parametricos_candidato', 'C3-P9', 58),
                                 ('estructura_parametrica_candidato', 'C3-P10', 75)):
        if key not in active:
            continue
        candidate = read(checked_path(active[key]['configuracion']))
        check_sources(candidate['fuentes'])
        if (candidate['revision'] != revision or candidate['referencia'] != result['mecanica']
                or candidate['electronica'] != result['electronica']
                or any(candidate[k] is not False for k in ('sustituye_montaje', 'fabricacion_liberada', 'niebla_habilitada'))):
            raise ValueError(revision + ' debe conservar M12/E1 y permisos OFF')
        result[key] = dict(revision=revision, fuentes_verificadas=True, piezas_parametricas=parts,
            piezas_referencia_m12=97 - parts, sustituye_montaje=False, niebla='OFF')
        # The CAD migration that A10 recorded as postponed has been resumed.
        result['estudio_mejora_trazas']['parametrizacion_adicional_aplazada'] = False
        geometry = candidate['geometria']
        if revision == 'C3-P8':
            result[key]['incidencias_m12_declaradas'] = [g['grupo'] for g in geometry['uniones'] if 'incidencia_m12' in g]
        elif revision == 'C3-P9':
            result[key]['incidencias_m12_declaradas'] = dict(
                tuercas_sin_trayectoria=[g['grupo'] for g in geometry['uniones'] if 'incidencia_m12' in g],
                resaltes_sin_union=[r['id'] for r in geometry['resaltes'] if 'incidencia_m12' in r],
                apoyos_reducidos=sorted(k for g in geometry['uniones'] for k in g.get('incidencias_apoyo_m12', {})),
                huecos_heredados=[h['id'] for h in geometry['huecos_heredados']])
        elif revision == 'C3-P10':
            result[key]['incidencias_m12_declaradas'] = dict(
                pasos_abiertos_o_finos=sorted(geometry['pasos_puentes']['incidencias_m12']),
                labios_de_tuerca_finos=[g['grupo'] for g in geometry['uniones'] if 'incidencia_pared_m12' in g])
    for key, revision, mechanical_key in (
            ('estudio_orientacion_trazas', 'A11-C3', 'mecanica_referencia'),
            ('estudio_circuito_aire', 'A12-C3', 'mecanica'),
            ('estudio_revision_circuito', 'A13-C3', 'mecanica'),
            ('estudio_peine_trazas', 'A14-C3', 'mecanica'),
            ('estudio_coche_real', 'A15-C3', 'mecanica'),
            ('control_coordinado_candidato', 'C3-Q5', 'mecanica'),
            ('circuito_corte_candidato', 'C3-Q6', 'mecanica'),
            ('proteccion_potencia_candidata', 'C3-Q7', 'mecanica'),
            ('electronica_modular_candidata', 'C3-Q8', 'mecanica')):
        if key not in active:
            continue
        candidate = read(checked_path(active[key]['configuracion']))
        check_sources(candidate['fuentes'])
        if (candidate['revision'] != revision or candidate[mechanical_key] != result['mecanica']
                or candidate['electronica_referencia'] != result['electronica']
                or candidate['fabricacion_liberada'] is not False
                or candidate['niebla_habilitada'] is not False):
            raise ValueError(revision + ': referencias o permisos incompatibles')
        if revision in ('C3-Q6', 'C3-Q7'):
            if any(candidate[k] is not False for k in ('sustituye_referencia', 'habilitar_banco_seco', 'habilitar_wdi')):
                raise ValueError(revision[3:] + ': referencia y permisos deben permanecer OFF')
            proof = ROOT / candidate['salida'] / 'verificacion-flujo.json'
            result[key] = dict(revision=revision, fuentes_verificadas=True,
                sustituye_referencia=False, niebla='OFF', banco_seco_habilitado=False,
                wdi_habilitado=False, hardware_construido=False,
                placa_ruteada=bool(read(proof).get('placa_ruteada')) if proof.exists() else False,
                estado_verificacion=read(proof)['resultado'] if proof.exists() else 'pendiente')
        elif revision == 'C3-Q8':
            # Chosen build path for the electronics, still a candidate: nothing bought, built or flashed.
            if (candidate['sustituye_referencia'] is not False or candidate['compras_realizadas'] != 0
                    or any(candidate[k] is not False for k in ('hardware_construido', 'programa_cargado'))):
                raise ValueError('Q8: referencia y permisos deben permanecer OFF')
            proof = ROOT / candidate['salida'] / 'verificacion-flujo.json'
            result[key] = dict(revision=revision, fuentes_verificadas=True, sustituye_referencia=False,
                camino_de_construccion_elegido=True, sin_soldadura=True, placa_propia=False, niebla='OFF',
                compras_realizadas=0, hardware_construido=False, encaje_en_m12_comprobado=False,
                estado_verificacion=read(proof)['resultado'] if proof.exists() else 'pendiente')
        elif revision == 'C3-Q5':
            if (candidate['sustituye_referencia'] is not False
                    or candidate['habilitar_banco_seco'] is not False
                    or candidate['latido']['habilitar_salida'] is not False):
                raise ValueError('Q5: referencia y permisos deben permanecer OFF')
            result[key] = dict(revision=revision, fuentes_verificadas=True,
                sustituye_referencia=False, niebla='OFF', banco_seco_habilitado=False,
                wdi_habilitado=False, circuito_q4_implementado=False)
        else:
            if candidate['sustituye_montaje'] is not False:
                raise ValueError(revision + ' no sustituye M12')
            result[key] = dict(revision=revision, fuentes_verificadas=True,
                cinco_boquillas_simultaneas=True, encaje_cad_validado=False,
                diseno_seleccionado=None, validacion_fisica=False, niebla='OFF')
    if 'alojamiento_modular_candidato' in active:
        # Housing of the Q8 harness: two new plates and the M12 dry box with its E1 internals removed.
        candidate = read(checked_path(active['alojamiento_modular_candidato']['configuracion']))
        check_sources(candidate['fuentes'])
        if (candidate['revision'] != 'C3-P11' or candidate['referencia'] != result['mecanica']
                or candidate['electronica'] != result['electronica']
                or any(candidate[k] is not False for k in ('sustituye_montaje', 'fabricacion_liberada', 'niebla_habilitada'))):
            raise ValueError('C3-P11 debe conservar M12/E1 y permisos OFF')
        proof = ROOT / candidate['salida'] / 'verificacion-flujo.json'
        result['alojamiento_modular_candidato'] = dict(revision='C3-P11', fuentes_verificadas=True,
            electronica_candidata=candidate['electronica_candidata'], piezas_nuevas=2, piezas_m12_modificadas=1,
            medidas_de_modulos='supuestas', sustituye_montaje=False, niebla='OFF',
            estado_verificacion=read(proof)['resultado'] if proof.exists() else 'pendiente')
    if 'arnes_modular_candidato' in active:
        # Routes and lengths of the Q8 harness in the P11 tray: no new part, only what to cut and to ask for.
        candidate = read(checked_path(active['arnes_modular_candidato']['configuracion']))
        check_sources(candidate['fuentes'])
        if (candidate['revision'] != 'C3-P12' or candidate['referencia'] != result['mecanica']
                or candidate['electronica'] != result['electronica'] or candidate['alojamiento'] != 'C3-P11'
                or any(candidate[k] is not False for k in ('sustituye_montaje', 'fabricacion_liberada', 'niebla_habilitada'))):
            raise ValueError('C3-P12 debe conservar M12/E1 y permisos OFF')
        proof = ROOT / candidate['salida'] / 'verificacion-flujo.json'
        result['arnes_modular_candidato'] = dict(revision='C3-P12', fuentes_verificadas=True,
            electronica_candidata=candidate['electronica_candidata'], alojamiento=candidate['alojamiento'], piezas_nuevas=0,
            bornas_de_modulos='supuestas', sustituye_montaje=False, niebla='OFF',
            estado_verificacion=read(proof)['resultado'] if proof.exists() else 'pendiente')
    if 'correcciones_estructurales_candidato' in active:
        # Corrections of the M12 weaknesses that P8–P10 declared, applied as patches to copies of their configurations.
        candidate = read(checked_path(active['correcciones_estructurales_candidato']['configuracion']))
        check_sources(candidate['fuentes'])
        if (candidate['revision'] != 'C3-P13' or candidate['referencia'] != result['mecanica']
                or candidate['electronica'] != result['electronica'] or candidate['base'] != 'C3-P10'
                or any(candidate[k] is not False for k in ('sustituye_montaje', 'fabricacion_liberada', 'niebla_habilitada'))):
            raise ValueError('C3-P13 debe conservar M12/E1 y permisos OFF')
        proof = ROOT / candidate['salida'] / 'verificacion-flujo.json'
        result['correcciones_estructurales_candidato'] = dict(revision='C3-P13', fuentes_verificadas=True, base='C3-P10',
            correcciones=[f['id'] for f in candidate['correcciones']], muescas_declaradas=[m['paso'] for m in candidate['muescas']],
            sustituye_montaje=False, niebla='OFF',
            estado_verificacion=read(proof)['resultado'] if proof.exists() else 'pendiente')
    if 'caja_modular_parametrica_candidata' in active:
        candidate = read(checked_path(active['caja_modular_parametrica_candidata']['configuracion']))
        check_sources(candidate['fuentes'])
        if (candidate['revision'] != 'C3-P14' or candidate['referencia'] != result['mecanica']
                or candidate['electronica'] != result['electronica'] or candidate['electronica_candidata'] != 'C3-Q8'
                or any(candidate[k] is not False for k in ('sustituye_montaje', 'fabricacion_liberada', 'niebla_habilitada'))):
            raise ValueError('C3-P14 debe conservar M12/E1 y permisos OFF')
        proof = ROOT / candidate['salida'] / 'verificacion-flujo.json'
        result['caja_modular_parametrica_candidata'] = dict(revision='C3-P14', fuentes_verificadas=True,
            electronica_candidata='C3-Q8', piezas_parametricas=5, medidas_de_modulos='supuestas',
            sustituye_montaje=False, niebla='OFF',
            estado_verificacion=read(proof)['resultado'] if proof.exists() else 'pendiente')
    if 'entrada_celdas_candidata' in active:
        # E1S1 inlet end with the A14 CELDA needles in removable cartridges.
        candidate = read(checked_path(active['entrada_celdas_candidata']['configuracion']))
        check_sources(candidate['fuentes'])
        if (candidate['revision'] != 'C3-P15' or candidate['referencia'] != result['mecanica']
                or candidate['electronica'] != result['electronica'] or candidate['soporte_salidas'] != 'A14-C3 CELDA'
                or any(candidate[k] is not False for k in ('sustituye_montaje', 'fabricacion_liberada', 'niebla_habilitada'))):
            raise ValueError('C3-P15 debe conservar M12/E1 y permisos OFF')
        proof = ROOT / candidate['salida'] / 'verificacion-flujo.json'
        result['entrada_celdas_candidata'] = dict(revision='C3-P15', fuentes_verificadas=True,
            circuito_aire=candidate['circuito_aire'], soporte_salidas=candidate['soporte_salidas'],
            agujas=sum(len(c['agujas']) for c in candidate['cartuchos']), miniatura='sin medir',
            sustituye_montaje=False, niebla='OFF',
            estado_verificacion=read(proof)['resultado'] if proof.exists() else 'pendiente')
    for key, proof_name in (('estudio_circuito_aire', 'verificacion-cfd.json'),
                            ('estudio_revision_circuito', 'verificacion-cribado.json'),
                            ('estudio_peine_trazas', 'verificacion-cribado.json'),
                            ('estudio_coche_real', 'verificacion-cribado.json')):
        if key not in active:
            continue
        cfg = read(ROOT / active[key]['configuracion'])
        proof = ROOT / cfg['salida'] / proof_name
        calculation = 'pendiente'
        if proof.exists():
            execution = ROOT / cfg['salida'] / 'estado-ejecucion.json'
            recorded = read(execution).get('fuentes_ejecucion', {}) if execution.exists() else {}
            fresh = (active[key]['configuracion'] in recorded and
                     all(checked_path(name).is_file() and sha(checked_path(name)) == digest
                         for name, digest in recorded.items()))
            calculation = read(proof)['resultado'] if fresh else 'desactualizado'
        result[key]['estado_calculo'] = calculation
    if 'estudio_revision_circuito' in result:
        result['estudio_revision_circuito'].update(alcance='cribado comparativo en una malla', cad_piezas_candidatas=False)
    if 'estudio_peine_trazas' in result:
        # A14 keeps five live outlets and also reads added ones: the count is no longer fixed at five.
        comb = read(ROOT / active['estudio_peine_trazas']['configuracion'])
        entry = result['estudio_peine_trazas']
        del entry['cinco_boquillas_simultaneas']
        entry.update(alcance='cribado comparativo en una malla', cad_piezas_candidatas=False,
            base_circuito=comb['estudio_base'] + ' ' + comb['variante_base'], salidas_activas=5,
            salidas_anadidas_evaluadas=max(len(v.get('salidas_anadidas', [])) for v in comb['variantes']))
    if 'estudio_coche_real' in result:
        # A15 changes the car, not the outlets: both cars on the supports it takes from A14.
        car = read(ROOT / active['estudio_coche_real']['configuracion'])
        result['estudio_coche_real'].update(
            alcance='cribado comparativo en una malla', cad_piezas_candidatas=False,
            base_circuito=comb_base(car), coches=sorted({v['coche'] for v in car['variantes']}),
            soportes=sorted({v['soporte'] for v in car['variantes']}),
            coche_para_estudios_nuevos=active['estudio_coche_real']['coche_para_estudios_nuevos'],
            miniatura_medida=False)
    return result


def summary():
    """One line per reference and per registered study, from the same checks as estado."""
    status = current_status()
    lines = ['GTWIND · mecánica ' + status['mecanica'] + ' · electrónica ' + status['electronica'] +
             ' · fabricación ' + ('liberada' if status['fabricacion_liberada'] else 'no liberada'), '']
    by_revision = {v['revision']: v for v in status.values() if isinstance(v, dict) and 'revision' in v}
    for name, (revision, *_) in ACTIONS.items():
        entry = by_revision.get(revision, {})
        state = entry.get('estado_calculo') or entry.get('estado_verificacion') or (
            'referencia' if revision == status['mecanica'] else 'fuentes verificadas' if entry.get('fuentes_verificadas') else 'registrado')
        note = 'camino de construcción elegido' if entry.get('camino_de_construccion_elegido') else ''
        lines.append(f'  {revision:<8}{name:<28}{state:<21}{note}'.rstrip())
    lines += ['', 'Niebla OFF en todos. Detalle: python3 gtwind.py estado']
    return '\n'.join(lines)


def comb_base(car):
    comb = read(ROOT / car['configuracion_base'])
    return comb['estudio_base'] + ' ' + comb['variante_base']


def records():
    return {str(p.relative_to(ROOT)): sha(p) for p in (ROOT / 'outputs').rglob('*')
            if p.is_file() and 'registro' in p.name.lower() and p.suffix in ('.json', '.csv')}


def invoke(args):
    subprocess.run(args, cwd=ROOT, check=True)


def archive_delivery(out, name):
    """Keep self-contained prior deliveries and their hashes before regeneration."""
    source = out / name
    if not source.exists():
        return
    with zipfile.ZipFile(source) as archive:
        if archive.testzip() is not None:
            raise RuntimeError('Entrega anterior dañada; conservarla y revisar antes de regenerar')
    digest = sha(source)
    history = ROOT / 'outputs/historico'
    history.mkdir(parents=True, exist_ok=True)
    saved = history / (out.name + '-' + digest + '.zip')
    if saved.exists() and sha(saved) != digest:
        raise RuntimeError('Archivo histórico divergente')
    if not saved.exists():
        shutil.copyfile(source, saved)
    if sha(saved) != digest:
        raise RuntimeError('Copia histórica inconsistente')
    dump(saved.with_suffix('.json'), dict(origen=str(source.relative_to(ROOT)),
        archivo=str(saved.relative_to(ROOT)), sha256=digest, fuentes_incluidas_en_zip=True))


def environment():
    if importlib.util.find_spec('cadquery') is None:
        local = ROOT / '.venv-cad' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
        if local.is_file() and Path(sys.prefix).resolve() != local.parent.parent.resolve():
            os.execv(str(local), [str(local), str(ROOT / 'gtwind.py'), *sys.argv[1:]])
        raise RuntimeError('Falta entorno CAD. Seguir docs/31-flujo-codex-y-cad-parametrico.md.')


def registered(active):
    """Independent studies and candidates of proyecto-activo.json, in file order."""
    return {key: entry for key, entry in active.items()
            if key not in REFERENCES and isinstance(entry, dict) and 'configuracion' in entry}


def candidate_inputs(active):
    """Input closure for estado, including all registered independent studies."""
    names = set()
    for entry in registered(active).values():
        name = entry['configuracion']
        names.add(name)
        names.update(e['ruta'] for e in read(ROOT / name).get('fuentes', []))
    catalog = read(ROOT / active['mecanica']['catalogo'])
    names.update(active['mecanica']['salida'] + '/3d/' + p['archivo'] for p in catalog['piezas'])
    return names


def write_package(names, config, out, zip_name, label=''):
    """Add the delivery's own files to an explicit input closure; write and check manifest and ZIP."""
    names = set(names)
    names.update(str(p.relative_to(ROOT)) for p in out.iterdir() if p.is_file()
                 and p.suffix != '.zip' and p.name != 'manifest.json')
    entries = [dict(ruta=name, sha256=sha(ROOT / name)) for name in sorted(names)]
    dump(out / 'manifest.json', dict(revision=config['revision'], archivos=entries,
                                    entorno='cad/requirements-piloto.lock.txt', fabricacion_liberada=False))
    destination = out / zip_name
    with zipfile.ZipFile(destination, 'w', zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(names | {str((out / 'manifest.json').relative_to(ROOT))}):
            archive.write(ROOT / name, name)
    with zipfile.ZipFile(destination) as archive:
        if archive.testzip() is not None or any(sha(ROOT / e['ruta']) != e['sha256'] for e in entries):
            raise RuntimeError('Paquete ' + label + 'inconsistente')
    return destination


def package(active, config, out):
    # Explicit input closure; this ZIP can reproduce the pilot without the 923 MB historical tree.
    names = {'gtwind.py', 'AGENTS.md', 'data/proyecto-activo.json', active['piloto']['configuracion'],
             'cad/proyecto.py', 'cad/boquillas_parametricas.py', 'cad/preparar_piloto.py',
             'cad/analizar_niebla_n3.py', 'cad/analizar_reparto_c3.py', 'cad/visor_vitrina.html',
             'cad/requirements-piloto.txt', 'cad/requirements-piloto.lock.txt',
             'tests/piloto_parametrico_test.py', 'tests/piloto_visor_test.cjs', 'tests/piloto_reproduccion_test.py',
             'docs/31-flujo-codex-y-cad-parametrico.md'}
    names.update(candidate_inputs(active))
    names.update(e['ruta'] for e in active['fuentes'])
    m12 = read(ROOT / active['mecanica']['configuracion'])
    names.update(e['ruta'] for e in m12['fuentes'])
    names.update(active['mecanica']['salida'] + '/3d/' + n['id'] + '.stl' for n in config['boquillas'])
    return write_package(names, config, out, 'cad-parametrico-p1.zip')


def pilot(browser=False, reproduce=False):
    from boquillas_parametricas import generate, verify
    from preparar_piloto import prepare
    active, config = resolve()
    out = ROOT / config['salida']
    preserved = records()
    inputs_before = {e['ruta']: sha(ROOT / e['ruta']) for e in config['fuentes']}
    started = time.monotonic()
    archive_delivery(out, 'cad-parametrico-p1.zip')
    if out.exists():
        for name in ('verificacion-cad.json', 'verificacion-visor.json', 'verificacion-flujo.json',
                     'verificacion-reproduccion.json', 'cad-parametrico-p1.zip'):
            (out / name).unlink(missing_ok=True)
    try:
        print('Generando sólidos y cálculo con los mismos parámetros…', flush=True)
        generate(active, config)
        report = verify(active, config)
        invoke([sys.executable, 'tests/piloto_parametrico_test.py'])
        prepare(active, config)
        if browser:
            invoke([os.environ.get('GTWIND_NODE', 'node'), 'tests/piloto_visor_test.cjs'])
        if records() != preserved:
            raise RuntimeError('Registros de ensayo modificados')
        if any(sha(ROOT / name) != digest for name, digest in inputs_before.items()):
            raise RuntimeError('Referencias modificadas durante el flujo')
        result = dict(revision=config['revision'], resultado='superado', boquillas=len(report['boquillas']),
                      parametros_compartidos=True, registros_preservados=len(preserved),
                      fuentes_preservadas=True, navegador_verificado=browser,
                      segundos=round(time.monotonic() - started, 2),
                      montaje_integrado=False, fabricacion_liberada=False, ensayos_fisicos=0)
        dump(out / 'verificacion-flujo.json', result)
        destination = package(active, config, out)
        if reproduce:
            invoke([sys.executable, 'tests/piloto_reproduccion_test.py'])
            result['reconstruccion_desde_zip'] = True
            dump(out / 'verificacion-flujo.json', result)
            destination = package(active, config, out)
        print(json.dumps({**result, 'paquete': str(destination.relative_to(ROOT))}, ensure_ascii=False, indent=2))
    except Exception as error:
        (out / 'cad-parametrico-p1.zip').unlink(missing_ok=True)
        dump(out / 'verificacion-flujo.json', dict(revision=config['revision'], resultado='fallido',
                                                error=str(error), fabricacion_liberada=False))
        raise


def package_campana(active, config, out):
    names = {'gtwind.py', 'AGENTS.md', 'data/proyecto-activo.json', active['piloto']['configuracion'],
             active['piloto_campana']['configuracion'], 'cad/proyecto.py', 'cad/campana_parametrica.py',
             'cad/boquillas_parametricas.py', 'cad/analizar_niebla_n3.py', 'cad/analizar_reparto_c3.py',
             'cad/recorridos_c3.py', 'cad/visor_vitrina.html', 'cad/requirements-piloto.txt',
             'cad/requirements-piloto.lock.txt', 'tests/campana_parametrica_test.py',
             'tests/campana_reproduccion_test.py', 'tests/campana_visor_test.cjs',
             'docs/31-flujo-codex-y-cad-parametrico.md', 'docs/32-campana-parametrica-c3-p2.md'}
    names.update(candidate_inputs(active))
    names.update(e['ruta'] for e in active['fuentes'] + config['fuentes'])
    m12 = read(ROOT / active['mecanica']['configuracion'])
    names.update(e['ruta'] for e in m12['fuentes'])
    cat = read(ROOT / active['mecanica']['catalogo'])
    names.update(active['mecanica']['salida'] + '/3d/' + p['archivo'] for p in cat['piezas'])
    return write_package(names, config, out, 'cad-campana-p2.zip', 'P2 ')


def campana(browser=False, reproduce=False):
    from campana_parametrica import generate, verify, prepare
    active, config = resolve_campana()
    out = ROOT / config['salida']
    preserved = records()
    sources = {e['ruta']: sha(ROOT / e['ruta']) for e in active['fuentes'] + config['fuentes']}
    sources.update({e['ruta']: sha(ROOT / e['ruta']) for e in read(ROOT / active['mecanica']['configuracion'])['fuentes']})
    sources.update({name: sha(ROOT / name) for name in (
        'data/proyecto-activo.json', active['piloto_campana']['configuracion'])})
    catalog = read(ROOT / active['mecanica']['catalogo'])
    sources.update({active['mecanica']['salida'] + '/3d/' + p['archivo']: p['sha256'] for p in catalog['piezas']})
    started = time.monotonic()
    archive_delivery(out, 'cad-campana-p2.zip')
    if out.exists():
        for name in ('verificacion-cad.json', 'verificacion-visor.json', 'verificacion-flujo.json',
                     'verificacion-reproduccion.json', 'cad-campana-p2.zip'):
            (out / name).unlink(missing_ok=True)
    try:
        print('Generando campana paramétrica y comprobando interfaces M12…', flush=True)
        generate(active, config)
        report = verify(active, config)
        invoke([sys.executable, 'tests/campana_parametrica_test.py'])
        prepare(active, config)
        if browser:
            invoke([os.environ.get('GTWIND_NODE', 'node'), 'tests/campana_visor_test.cjs'])
        if records() != preserved or any(sha(ROOT / name) != digest for name, digest in sources.items()):
            raise RuntimeError('Registros o referencias modificados durante el flujo P2')
        result = dict(revision=config['revision'], resultado='superado',
                      diferencia_simetrica_porcentaje=report['diferencia_simetrica_porcentaje'],
                      rutas_comprobadas=len(report['rutas_galga_radial_02mm']),
                      registros_preservados=len(preserved), fuentes_preservadas=True,
                      navegador_verificado=browser, reconstruccion_desde_zip=False,
                      segundos=round(time.monotonic() - started, 2),
                      sustituye_montaje=False, fabricacion_liberada=False, ensayos_fisicos=0)
        dump(out / 'verificacion-flujo.json', result)
        destination = package_campana(active, config, out)
        if reproduce:
            invoke([sys.executable, 'tests/campana_reproduccion_test.py'])
            result['reconstruccion_desde_zip'] = True
            result['segundos'] = round(time.monotonic() - started, 2)
            dump(out / 'verificacion-flujo.json', result)
            destination = package_campana(active, config, out)
        print(json.dumps({**result, 'paquete': str(destination.relative_to(ROOT))}, ensure_ascii=False, indent=2))
    except Exception as error:
        (out / 'cad-campana-p2.zip').unlink(missing_ok=True)
        dump(out / 'verificacion-flujo.json', dict(revision=config['revision'], resultado='fallido',
                                                error=str(error), fabricacion_liberada=False))
        raise


def package_humedo(active, config, out):
    names = candidate_inputs(active) | {
        'gtwind.py', 'AGENTS.md', 'data/proyecto-activo.json', 'cad/proyecto.py',
        'cad/humedo_p3.py', 'cad/visor_humedo_p3.html', 'cad/visor_vitrina.html',
        'cad/boquillas_parametricas.py', 'cad/preparar_piloto.py', 'cad/campana_parametrica.py',
        'cad/analizar_niebla_n3.py', 'cad/analizar_reparto_c3.py', 'cad/recorridos_c3.py',
        'cad/requirements-piloto.txt', 'cad/requirements-piloto.lock.txt',
        'tests/humedo_p3_test.py', 'tests/humedo_reproduccion_test.py', 'tests/humedo_visor_test.cjs',
        'tests/piloto_parametrico_test.py', 'tests/piloto_reproduccion_test.py', 'tests/piloto_visor_test.cjs',
        'tests/campana_parametrica_test.py', 'tests/campana_reproduccion_test.py', 'tests/campana_visor_test.cjs',
        'docs/31-flujo-codex-y-cad-parametrico.md', 'docs/32-campana-parametrica-c3-p2.md',
        'docs/33-modulo-humedo-c3-p3.md'}
    names.update(e['ruta'] for e in active['fuentes'])
    names.update(e['ruta'] for e in read(ROOT / active['mecanica']['configuracion'])['fuentes'])
    return write_package(names, config, out, 'modulo-humedo-p3.zip', 'P3 ')


def humedo(browser=False, reproduce=False):
    from humedo_p3 import generate
    active, config = resolve_humedo()
    out = ROOT / config['salida']
    preserved = records()
    inputs = candidate_inputs(active) | {e['ruta'] for e in active['fuentes']}
    inputs.update(e['ruta'] for e in read(ROOT / active['mecanica']['configuracion'])['fuentes'])
    inputs.add('data/proyecto-activo.json')
    sources = {n: sha(ROOT / n) for n in inputs}
    started = time.monotonic()
    archive_delivery(out, 'modulo-humedo-p3.zip')
    out.mkdir(parents=True, exist_ok=True)
    for name in ('verificacion-estudio.json', 'verificacion-visor.json', 'verificacion-flujo.json',
                 'verificacion-reproduccion.json', 'manifest.json', 'modulo-humedo-p3.zip'):
        (out / name).unlink(missing_ok=True)
    try:
        print('Calculando cotas, puertos y puntos bajos nominales del módulo húmedo…', flush=True)
        report = generate(active, config)
        invoke([sys.executable, 'tests/humedo_p3_test.py'])
        if browser:
            invoke([os.environ.get('GTWIND_NODE', 'node'), 'tests/humedo_visor_test.cjs'])
        if records() != preserved or any(sha(ROOT / n) != digest for n, digest in sources.items()):
            raise RuntimeError('Registros o referencias modificados durante el flujo P3')
        result = dict(revision=config['revision'], resultado='superado', puertos=report['puertos'],
            rutas=report['rutas'], completitud_fisica='pendiente', registros_preservados=len(preserved),
            fuentes_preservadas=True, navegador_verificado=browser, reconstruccion_desde_zip=False,
            sustituye_montaje=False, fabricacion_liberada=False, niebla='OFF', ensayos_fisicos=0,
            segundos=round(time.monotonic() - started, 2))
        dump(out / 'verificacion-flujo.json', result)
        destination = package_humedo(active, config, out)
        if reproduce:
            invoke([sys.executable, 'tests/humedo_reproduccion_test.py'])
            result['reconstruccion_desde_zip'] = True
            result['regresiones_p1_p2_temporales'] = True
            result['segundos'] = round(time.monotonic() - started, 2)
            dump(out / 'verificacion-flujo.json', result)
            destination = package_humedo(active, config, out)
        if records() != preserved or any(sha(ROOT / n) != digest for n, digest in sources.items()):
            raise RuntimeError('Registros o referencias modificados durante el empaquetado P3')
        print(json.dumps({**result, 'paquete': str(destination.relative_to(ROOT))}, ensure_ascii=False, indent=2))
    except Exception as error:
        for name in ('modulo-humedo-p3.zip', 'manifest.json', 'verificacion-estudio.json',
                     'verificacion-visor.json', 'verificacion-reproduccion.json'):
            (out / name).unlink(missing_ok=True)
        dump(out / 'verificacion-flujo.json', dict(revision=config['revision'], resultado='fallido',
            error=str(error), fabricacion_liberada=False, niebla='OFF'))
        raise


def verify_m12(browser=False, reproduce=False):
    resolve()
    # Existing reproduction test checks M12 in a temporary directory. It only updates its report in ROOT.
    invoke([sys.executable, 'tests/niebla_m12_reproduccion_test.py'])


# accion: (revisión, módulo de cad/ con run() o función local, admite --navegador, requiere entorno CAD)
ACTIONS = {
    'verificar-m12': ('C3-M12', verify_m12, True, True),
    'piloto': ('C3-P1', pilot, True, True),
    'campana': ('C3-P2', campana, True, True),
    'humedo': ('C3-P3', humedo, True, True),
    'conjunto-parametrico': ('C3-P4', 'conjunto_parametrico_p4', True, True),
    'distribuidor-parametrico': ('C3-P5', 'distribuidor_parametrico_p5', True, True),
    'soportes-parametricos': ('C3-P6', 'soportes_parametricos_p6', True, True),
    'mastiles-parametricos': ('C3-P7', 'mastiles_parametricos_p7', True, True),
    'extremos-parametricos': ('C3-P8', 'extremos_parametricos_p8', True, True),
    'base-suelo-parametricos': ('C3-P9', 'base_suelo_parametricos_p9', True, True),
    'estructura-parametrica': ('C3-P10', 'estructura_parametrica_p10', True, True),
    'alojamiento-modular': ('C3-P11', 'alojamiento_modular_p11', False, True),
    'arnes-modular': ('C3-P12', 'arnes_modular_p12', False, True),
    'correcciones-estructurales': ('C3-P13', 'correcciones_estructurales_p13', False, True),
    'caja-modular': ('C3-P14', 'caja_modular_p14', False, True),
    'entrada-celdas': ('C3-P15', 'entrada_celdas_p15', False, True),
    'simulacion-m12': ('A9-C3', 'simulacion_m12_a9', True, False),
    'mejora-trazas': ('A10-C3', 'mejora_trazas_a10', True, False),
    'orientacion-trazas': ('A11-C3', 'orientacion_trazas_a11', True, False),
    'circuito-aire': ('A12-C3', 'circuito_aire_a12', True, True),
    'revision-circuito': ('A13-C3', 'revision_circuito_a13', True, True),
    'peine-trazas': ('A14-C3', 'peine_trazas_a14', True, True),
    'coche-real': ('A15-C3', 'coche_real_a15', True, True),
    'control-niebla': ('C3-Q1', 'control_niebla_q1', True, False),
    'supervision-grove': ('C3-Q2', 'supervision_grove_q2', True, False),
    'electronica-grove': ('C3-Q3', 'grove_q3', False, True),
    'corte-independiente': ('C3-Q4', 'corte_independiente_q4', True, False),
    'control-coordinado': ('C3-Q5', 'control_coordinado_q5', False, False),
    'corte-circuito': ('C3-Q6', 'corte_circuito_q6', False, True),
    'proteccion-potencia': ('C3-Q7', 'proteccion_potencia_q7', False, True),
    'electronica-modular': ('C3-Q8', 'electronica_modular_q8', False, False),
}


def main():
    listing = '\n'.join(f'  {name:<28}{revision}' for name, (revision, *_) in ACTIONS.items())
    parser = argparse.ArgumentParser(description='GTWIND: estado y candidato CAD reproducible',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='acciones:\n  ' + f"{'estado':<28}" + 'referencias y estudios registrados, en JSON\n  ' +
        f"{'resumen':<28}" + 'lo mismo en una tabla\n' + listing)
    parser.add_argument('accion', choices=['estado', 'resumen', *ACTIONS], metavar='accion')
    parser.add_argument('--navegador', action='store_true', help='Comprobar también el visor con Playwright/Chrome')
    parser.add_argument('--reproducir', action='store_true', help='Reconstruir el piloto desde el ZIP en una carpeta temporal')
    args = parser.parse_args()
    if args.accion == 'estado':
        print(json.dumps(current_status(), ensure_ascii=False, indent=2))
        return
    if args.accion == 'resumen':
        print(summary())
        return
    _, run, browser, cad = ACTIONS[args.accion]
    if cad:
        environment()
    if isinstance(run, str):
        run = importlib.import_module(run).run
    run(*((args.navegador, args.reproducir) if browser else (args.reproducir,)))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, RuntimeError, OSError, ImportError, subprocess.CalledProcessError) as error:
        print('GTWIND: ' + str(error), file=sys.stderr)
        sys.exit(1)
