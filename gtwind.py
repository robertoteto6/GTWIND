#!/usr/bin/env python3
"""Single entry point for project status, the parametric pilot and isolated M12 checks."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import zipfile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'cad'))
from proyecto import checked_path, dump, read, resolve, sha, status


def records():
    return {str(p.relative_to(ROOT)): sha(p) for p in (ROOT / 'outputs').rglob('*')
            if p.is_file() and 'registro' in p.name.lower() and p.suffix in ('.json', '.csv')}


def invoke(args):
    subprocess.run(args, cwd=ROOT, check=True)


def environment():
    if importlib.util.find_spec('cadquery') is None:
        local = ROOT / '.venv-cad' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
        if local.is_file() and Path(sys.prefix).resolve() != local.parent.parent.resolve():
            os.execv(str(local), [str(local), str(ROOT / 'gtwind.py'), *sys.argv[1:]])
        raise RuntimeError('Falta entorno CAD. Seguir docs/31-flujo-codex-y-cad-parametrico.md.')


def package(active, config, out):
    # Explicit input closure; this ZIP can reproduce the pilot without the 923 MB historical tree.
    names = {'gtwind.py', 'AGENTS.md', 'data/proyecto-activo.json', active['piloto']['configuracion'],
             'cad/proyecto.py', 'cad/boquillas_parametricas.py', 'cad/preparar_piloto.py',
             'cad/analizar_niebla_n3.py', 'cad/analizar_reparto_c3.py', 'cad/visor_vitrina.html',
             'cad/requirements-piloto.txt', 'cad/requirements-piloto.lock.txt',
             'tests/piloto_parametrico_test.py', 'tests/piloto_visor_test.cjs', 'tests/piloto_reproduccion_test.py',
             'docs/31-flujo-codex-y-cad-parametrico.md'}
    names.update(e['ruta'] for e in active['fuentes'])
    m12 = read(ROOT / active['mecanica']['configuracion'])
    names.update(e['ruta'] for e in m12['fuentes'])
    names.update(active['mecanica']['salida'] + '/3d/' + n['id'] + '.stl' for n in config['boquillas'])
    names.update(str(p.relative_to(ROOT)) for p in out.iterdir() if p.is_file()
                 and p.suffix != '.zip' and p.name != 'manifest.json')
    entries = [dict(ruta=name, sha256=sha(ROOT / name)) for name in sorted(names)]
    dump(out / 'manifest.json', dict(revision=config['revision'], archivos=entries,
                                    entorno='cad/requirements-piloto.lock.txt', fabricacion_liberada=False))
    destination = out / 'cad-parametrico-p1.zip'
    with zipfile.ZipFile(destination, 'w', zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(names | {str((out / 'manifest.json').relative_to(ROOT))}):
            archive.write(ROOT / name, name)
    with zipfile.ZipFile(destination) as archive:
        if archive.testzip() is not None or any(sha(ROOT / e['ruta']) != e['sha256'] for e in entries):
            raise RuntimeError('Paquete inconsistente')
    return destination


def pilot(browser=False, reproduce=False):
    from boquillas_parametricas import generate, verify
    from preparar_piloto import prepare
    active, config = resolve()
    out = ROOT / config['salida']
    preserved = records()
    inputs_before = {e['ruta']: sha(ROOT / e['ruta']) for e in config['fuentes']}
    started = time.monotonic()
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


def main():
    parser = argparse.ArgumentParser(description='GTWIND: estado y candidato CAD reproducible')
    parser.add_argument('accion', choices=['estado', 'piloto', 'verificar-m12'])
    parser.add_argument('--navegador', action='store_true', help='Comprobar también el visor con Playwright/Chrome')
    parser.add_argument('--reproducir', action='store_true', help='Reconstruir el piloto desde el ZIP en una carpeta temporal')
    args = parser.parse_args()
    if args.accion == 'estado':
        print(json.dumps(status(), ensure_ascii=False, indent=2))
        return
    environment()
    if args.accion == 'piloto':
        pilot(args.navegador, args.reproducir)
    else:
        resolve()
        # Existing reproduction test checks M12 in a temporary directory. It only updates its report in ROOT.
        invoke([sys.executable, 'tests/niebla_m12_reproduccion_test.py'])


if __name__ == '__main__':
    try:
        main()
    except (ValueError, RuntimeError, OSError, ImportError, subprocess.CalledProcessError) as error:
        print('GTWIND: ' + str(error), file=sys.stderr)
        sys.exit(1)
