"""Verify and package the digital supplement. Never upload to hardware."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zipfile

from analizar_transporte_c2 import generar, escenario

ROOT = Path(__file__).resolve().parents[1]
C = json.loads((ROOT / 'data/c2-desarrollo-digital.json').read_text())
OUT = ROOT / C['salida']


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def run(args):
    result = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stdout + result.stderr
    return result.stdout + result.stderr


def main():
    generar()
    # Physically impossible optimistic scenario and diameter sensitivity.
    tight = escenario(2, 300, 0.3)
    assert 69 < tight['perdida_tubo_recto_pa'] < 70
    assert tight['supera_max_estatico_ventilador']
    assert abs(tight['perdida_tubo_recto_pa'] / escenario(4, 300, 0.3)['perdida_tubo_recto_pa'] - 16) < 1e-9
    assert len(C['componentes']) == 20
    assert len({p['id'] for p in C['componentes']}) == 20
    assert all(p['precio_unitario_eur'] is None for p in C['componentes'])
    assert C['presupuesto']['total_cotizado_eur'] is None
    assert not C['niebla_habilitada_por_defecto']

    header = (ROOT / 'firmware/gtwind_c2/control.h').read_text()
    values = dict(re.findall(r'\b([A-Z][A-Z0-9_]*)\s*=\s*(\d+|false|true)', header))
    assert values['HABILITAR_NIEBLA'] == 'false'
    mapping = {'arranque': 'ARRANQUE_MS', 'niebla': 'NIEBLA_MS', 'despejado': 'DESPEJADO_MS',
               'impulso_100_por_ciento': 'IMPULSO_MS', 'ventana_giro': 'VENTANA_GIRO_MS',
               'max_ventana_giro': 'MAX_VENTANA_MS', 'max_pausa_control': 'MAX_PAUSA_MS'}
    assert all(C['tiempos_ms'][key] == int(values[constant]) for key, constant in mapping.items())
    assert C['pulsos_tacometro_por_segundo_admitidos'] == [int(values['MIN_PULSOS_S']), int(values['MAX_PULSOS_S'])]
    sketch = (ROOT / C['firmware']).read_text()
    for name, key in [('BUTTON', 'pulsador'), ('MIST', 'atomizador_sig'), ('LIGHT', 'luz_gate'),
                      ('TACH', 'tacometro'), ('FAN', 'pwm_ventilador'), ('SPEED', 'ajuste')]:
        assert re.search(r'\b' + name + r'\s*=\s*' + str(C['pins'][key]) + r'\b', sketch)
    assert 'wdt_enable(WDTO_1S)' in sketch and C['watchdog_nominal_ms'] == 1000

    # Confirm the pre-existing geometry without regeneration or rewriting reports.
    geom = ROOT / 'outputs/c2-vitrina-completa-20261003'
    catalog = json.loads((geom / 'catalogo.json').read_text())
    assert len(catalog['piezas']) == 72
    assert sum(p['cantidad'] for p in catalog['piezas']) == 111
    for part in catalog['piezas']:
        assert hashlib.sha256((geom / '3d' / part['archivo']).read_bytes()).hexdigest() == part['sha256']

    rows = ['# C2-E1 · Componentes eléctricos candidatos', '',
            'Lista de diseño para cotizar. Sin compras. Precios pendientes; no es el coste completo de la vitrina.', '',
            '| ID | Cantidad | Referencia / especificación | Estado |',
            '| --- | --- | --- | --- |']
    for part in C['componentes']:
        reference = part['referencia'] or 'Por seleccionar'
        qty = 'Por medir' if part['cantidad'] is None else str(part['cantidad'])
        rows.append(f"| {part['id']} | {qty} {part['unidad']} | {reference}. {part['especificacion']} | {part['estado']} |")
    rows += ['', 'Referencias y precios editables en [JSON de proyecto](../../data/c2-desarrollo-digital.json). Cableado y límites en [la guía C2-E1](../../docs/07-desarrollo-digital-c2.md).', '',
             'Las fuentes candidatas comparten clavija: cerrar interfaces físicamente incompatibles antes de preparar la instalación. Los fusibles requieren verificar curva y coordinación; no son una selección cerrada.', '']
    (OUT / 'componentes-electricos.md').write_text('\n'.join(rows))

    record = OUT / 'registro-validacion.json'
    if not record.exists():
        names = ['Medidas e interfaces', 'Fuentes y cableado en seco', 'Ciclo seco en placa',
                 'Fallos en seco', 'Montaje mecha/transductor', 'Una boquilla sin coche',
                 'Una boquilla con Huracán', 'Reparto entre salidas']
        dump(record, {'revision': C['revision'], 'registro_creado': '2026-10-03',
                      'nota': 'Plantilla. Toda evidencia física queda vacía; las pruebas de software se informan aparte.',
                      'pruebas': [{'id': f'V{i:02d}', 'nombre': name, 'estado': 'pendiente',
                                  'fecha': None, 'responsable': None, 'referencias_reales': [],
                                  'mediciones': {}, 'criterio_cumplido': None,
                                  'evidencias': [], 'observaciones': None}
                                 for i, name in enumerate(names, 1)]})

    compiler = shutil.which('clang++') or shutil.which('g++')
    assert compiler, 'Se requiere un compilador C++ para verificar la lógica.'
    results = {}
    with tempfile.TemporaryDirectory(prefix='gtwind-c2-tests-') as tmp:
        for test in ['control_c2_test', 'ciclo_test']:
            binary = str(Path(tmp) / test)
            run([compiler, '-std=c++11', '-Wall', '-Wextra', '-Werror',
                 str(ROOT / 'tests' / (test + '.cpp')), '-o', binary])
            results[test] = run([binary]).strip()

    cli = os.environ.get('GTWIND_ARDUINO_CLI') or shutil.which('arduino-cli')
    mac_cli = Path('/Applications/Arduino IDE.app/Contents/Resources/app/lib/backend/resources/arduino-cli')
    if not cli and mac_cli.is_file():
        cli = str(mac_cli)
    build_info = {'compilado': False, 'placa': 'arduino:avr:uno', 'firmware_cargado': False}
    if cli:
        with tempfile.TemporaryDirectory(prefix='gtwind-c2-compile-') as tmp:
            output = run([cli, 'compile', '--fqbn', 'arduino:avr:uno', '--warnings', 'all',
                          '--build-path', tmp, str(ROOT / 'firmware/gtwind_c2')])
            version = run([cli, 'version']).strip()
            (OUT / 'compilacion-uno.txt').write_text(version + '\n' + output)
            binary = OUT / 'gtwind-c2-e1-seco.hex'
            shutil.copyfile(Path(tmp) / 'gtwind_c2.ino.hex', binary)
            build_info.update({'compilado': True, 'cli': version,
                               'hex': binary.name, 'sha256_hex': hashlib.sha256(binary.read_bytes()).hexdigest(),
                               'advertencias': 'Consultar log; las advertencias existentes de new.cpp pertenecen al core Arduino, no al sketch.'})
    else:
        # Do not leave a stale binary or claim a compilation for changed sources.
        for name in ['gtwind-c2-e1-seco.hex', 'compilacion-uno.txt']:
            (OUT / name).unlink(missing_ok=True)
        build_info['limitacion'] = 'Arduino CLI no disponible; solo lógica verificada en este equipo.'

    missing = []
    for doc in [ROOT / 'README.md', ROOT / 'docs/07-desarrollo-digital-c2.md',
                ROOT / 'firmware/README.md', ROOT / 'cad/README.md',
                OUT / 'LEEME.md', OUT / 'componentes-electricos.md', OUT / 'analisis-transporte.md']:
        for target in re.findall(r'\]\(([^)]+)\)', doc.read_text()):
            if '://' in target or target.startswith('#'):
                continue
            dest = (doc.parent / target.split('#')[0]).resolve()
            if dest.name in {'verificacion-desarrollo.json', 'kit-desarrollo-c2-e1.zip'} and dest.parent == OUT:
                continue
            if not dest.exists(): missing.append([str(doc.relative_to(ROOT)), target])
    assert not missing, missing

    source_files = [ROOT / C['firmware'], *sorted((ROOT / 'firmware/gtwind_c2').glob('*.h')),
                    ROOT / 'tests/control_c2_test.cpp', ROOT / 'cad/analizar_transporte_c2.py',
                    Path(__file__), ROOT / 'data/c2-desarrollo-digital.json']
    report = {'revision': C['revision'], 'geometria_base': C['geometria_base'],
              'pruebas_logica': results, 'compilacion_uno': build_info,
              'niebla_habilitada_entrega': False, 'coherencia_configuracion_firmware': True,
              'escenarios_aire_seco': 27, 'stl_c2_d1_con_huellas_originales': 72,
              'cantidad_piezas_c2_d1': 111, 'bom_lineas': len(C['componentes']),
              'enlaces_locales_resueltos': True,
              'sha256_fuentes': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in source_files},
              'limites': ['Sin medida de caudal ni aerosol', 'Sin verificación eléctrica en placa',
                         'Tacómetro y umbrales pendientes de validar', 'Sin supervisión de nivel de agua'],
              'compras_realizadas': 0, 'impresiones_realizadas': 0, 'ensayos_fisicos_realizados': 0}
    dump(OUT / 'verificacion-desarrollo.json', report)

    # Overlay archive: extract into GTWIND alongside the existing C2-D1 kit.
    package = OUT / 'kit-desarrollo-c2-e1.zip'
    files = source_files + [ROOT / 'README.md', ROOT / 'docs/06-vitrina-completa-digital.md',
                            ROOT / 'docs/07-desarrollo-digital-c2.md', ROOT / 'firmware/README.md', ROOT / 'cad/README.md']
    files += [p for p in OUT.iterdir() if p.is_file() and p.suffix != '.zip' and p.name != 'manifest.json']
    files = sorted(set(files))
    manifest = {'revision': C['revision'], 'tipo': 'Complemento para extraer sobre la carpeta GTWIND junto al kit C2-D1',
                'archivos': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}
    dump(OUT / 'manifest.json', manifest)
    files.append(OUT / 'manifest.json')
    with zipfile.ZipFile(package, 'w', zipfile.ZIP_DEFLATED) as z:
        for p in files: z.write(p, p.relative_to(ROOT))
    with zipfile.ZipFile(package) as z:
        assert z.testzip() is None
        for p, expected in manifest['archivos'].items():
            assert hashlib.sha256(z.read(p)).hexdigest() == expected
    print(json.dumps({'pruebas': results, 'compilacion': build_info, 'zip_comprobado': str(package),
                      'bytes_zip': package.stat().st_size, 'stl_sin_cambios': 72,
                      'acciones_fisicas': 0}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
