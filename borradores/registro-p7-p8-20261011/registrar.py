#!/usr/bin/env python3
"""Register C3-P7 and C3-P8 in the shared project files. Run once, from any directory.

The edits touch files pinned by the A12/A13 air studies (gtwind.py, proyecto-activo.json,
docs/00): apply them only while no air calculation is running, then regenerate both candidates.
Every step is idempotent and stops on an unexpected anchor instead of guessing.
"""
import datetime
import json
from pathlib import Path
import sys

ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
done, skipped, missing = [], [], []


def edit(name, marker, old, new, required=True):
    """Replace one exact anchor; `marker` tells whether the step was already applied."""
    path = ROOT / name
    text = path.read_text()
    label = name + ': ' + marker
    if marker in text:
        skipped.append(label)
    elif text.count(old) != 1:
        if required:
            raise SystemExit('Ancla inesperada, nada más se modifica: ' + label)
        missing.append(label)
    else:
        path.write_text(text.replace(old, new))
        done.append(label)


# --- gtwind.py: two actions and their status ---------------------------------
anchor = "    'soportes-parametricos': ('C3-P6', 'soportes_parametricos_p6', True, True),\n"
edit('gtwind.py', "'extremos-parametricos'", anchor, anchor
     + "    'mastiles-parametricos': ('C3-P7', 'mastiles_parametricos_p7', True, True),\n"
     + "    'extremos-parametricos': ('C3-P8', 'extremos_parametricos_p8', True, True),\n")
anchor = """    result = status()
    active = read(ROOT / 'data/proyecto-activo.json')
"""
edit('gtwind.py', "'extremos_parametricos_candidato'", anchor, anchor + """    for key, revision, parts in (('mastiles_parametricos_candidato', 'C3-P7', 31),
                                 ('extremos_parametricos_candidato', 'C3-P8', 46)):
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
    if 'extremos_parametricos_candidato' in result:
        blocked = [g['grupo'] for g in candidate['geometria']['uniones'] if 'incidencia_m12' in g]
        result['extremos_parametricos_candidato']['incidencias_m12_declaradas'] = blocked
""")

# --- data/proyecto-activo.json: two entries, appended in file order ----------
path = ROOT / 'data/proyecto-activo.json'
active = json.loads(path.read_text())
if 'extremos_parametricos_candidato' in active:
    skipped.append('data/proyecto-activo.json: entradas P7 y P8')
else:
    active['estudio_mejora_trazas']['parametrizacion_adicional_aplazada'] = False
    active['fecha_actualizacion'] = max(active.get('fecha_actualizacion', ''), datetime.date.today().isoformat())
    active['mastiles_parametricos_candidato'] = dict(revision='C3-P7',
        configuracion='data/mastiles-parametricos-p7.json', salida='outputs/mastiles-parametricos-p7-20261011',
        sustituye_montaje=False, piezas_parametricas=31, piezas_referencia_m12=66)
    active['extremos_parametricos_candidato'] = dict(revision='C3-P8',
        configuracion='data/extremos-parametricos-p8.json', salida='outputs/extremos-parametricos-p8-20261011',
        sustituye_montaje=False, piezas_parametricas=46, piezas_referencia_m12=51, tuercas_sin_trayectoria_m12=6)
    path.write_text(json.dumps(active, ensure_ascii=False, indent=2) + '\n')
    done.append('data/proyecto-activo.json: entradas P7 y P8')

# --- docs/00-versiones-y-nomenclatura.md -------------------------------------
P8 = ('**C3-P8** migra las quince piezas impresas de entrada y salida de aire: conductos de subida, plenum con panal, '
      'paredes, tapas, rejilla, placa, cuello, caja y conducto de descarga. 46 sólidos paramétricos y 51 mallas M12. '
      'Recalcula montaje y servicios y añade nueve pasos de aire con sonda y testigo, 38 asientos, 34 trayectorias de '
      'tuerca y cinco retiradas. Declara un defecto heredado de M1: seis tuercas de la caja y el conducto de descarga '
      'no tienen trayectoria de carga. No sustituye M12/E1 ni libera fabricación. '
      '[Guía P8](49-extremos-parametricos-c3-p8.md).')
P7 = ('**C3-P7** retoma el borrador aplazado y migra los tres mástiles de boquillas: 31 sólidos paramétricos y 66 mallas '
      'M12. Recalcula montaje, 18 servicios y seis puertos; añade cinco pasos de tubo, once trayectorias de tuerca y '
      'tres despegues de mástil con vidrio y reserva del coche presentes. No sustituye M12/E1 ni libera fabricación. '
      '[Guía P7](48-mastiles-parametricos-c3-p7.md).')
name = 'docs/00-versiones-y-nomenclatura.md'
anchor = ('Del más reciente al más antiguo. Ninguno sustituye la referencia vigente. `python3 gtwind.py --help` lista la '
          'acción que reproduce cada uno; `python3 gtwind.py estado` comprueba sus huellas y permisos.\n')
edit(name, '**C3-P8** migra', anchor, anchor + '\n' + P8 + '\n\n' + P7 + '\n')
edit(name, '| **P1–P8** |',
     '| **P1–P6** | Candidatos CAD paramétricos C3 y estudio del módulo húmedo | P1 boquillas, P2 campana, P3 estudio '
     'húmedo sin piezas, P4–P6 conjuntos que integran distribuidor, soportes y guías con las mallas M12 restantes. '
     'Ninguno sustituye C3-M12. |',
     '| **P1–P8** | Candidatos CAD paramétricos C3 y estudio del módulo húmedo | P1 boquillas, P2 campana, P3 estudio '
     'húmedo sin piezas, P4–P8 conjuntos que integran distribuidor, soportes, guías, mástiles y extremos de aire con '
     'las mallas M12 restantes. Ninguno sustituye C3-M12. |')
anchor = '- [Resumen y estado del proyecto](../README.md).\n'
edit(name, '(49-extremos-parametricos-c3-p8.md).\n- [', anchor, anchor
     + '- [Extremos de aire paramétricos C3-P8](49-extremos-parametricos-c3-p8.md).\n'
     + '- [Mástiles paramétricos C3-P7](48-mastiles-parametricos-c3-p7.md).\n')
edit(name, 'El borrador P7 quedó entonces aplazado', 'El borrador P7 queda aplazado, sin registro como entrega.',
     'El borrador P7 quedó entonces aplazado; se completó el 11 de octubre como C3-P7.', required=False)

# --- README.md ----------------------------------------------------------------
tail = ' genera y comprueba el paquete independiente. M12/E1 siguen vigentes; fabricación sin liberar, niebla OFF.'
anchor = ('Del más reciente al más antiguo; ninguno sustituye M12/E1. `python3 gtwind.py --help` lista las acciones y su '
          'revisión.\n')
edit('README.md', '**Extremos de aire paramétricos C3-P8:**', anchor, anchor
     + '\n**Extremos de aire paramétricos C3-P8:** reconstruye las quince piezas impresas de entrada y salida de aire e '
       'integra **46 sólidos analíticos y 51 mallas M12 conservadas**. Comprueba nueve pasos de aire con 237 aberturas, '
       '38 asientos, 34 trayectorias de tuerca y cinco retiradas en estados declarados. **Hallazgo:** las seis tuercas '
       'de la caja y el conducto de descarga del ventilador no tienen trayectoria de carga en M12; el defecto viene de '
       'M1 y queda declarado para la próxima revisión mecánica. '
       '[Visor local](outputs/extremos-parametricos-p8-20261011/visor-conjunto.html) · '
       '[Guía P8](docs/49-extremos-parametricos-c3-p8.md). '
       '`python3 gtwind.py extremos-parametricos --navegador --reproducir`' + tail + '\n'
     + '\n**Mástiles paramétricos C3-P7:** completa el borrador aplazado con los tres mástiles de boquillas; integra '
       '**31 sólidos analíticos y 66 mallas M12 conservadas**. Comprueba cinco pasos de tubo, once fijaciones con su '
       'trayectoria de tuerca y tres despegues de mástil con vidrio y reserva del coche presentes. '
       '[Visor local](outputs/mastiles-parametricos-p7-20261011/visor-conjunto.html) · '
       '[Guía P7](docs/48-mastiles-parametricos-c3-p7.md). '
       '`python3 gtwind.py mastiles-parametricos --navegador --reproducir`' + tail + '\n')
edit('README.md', 'El borrador de mástiles P7, aplazado entonces',
     'El borrador de mástiles P7 queda aplazado; M12/N4 y E1 siguen vigentes, niebla OFF.',
     'El borrador de mástiles P7, aplazado entonces, se completó el 11 de octubre; M12/N4 y E1 siguen vigentes, '
     'niebla OFF.', required=False)
edit('README.md', 'M12/E1 siguen vigentes; P7 se completó después.',
     'M12/E1 siguen vigentes y P7 permanece aplazado.', 'M12/E1 siguen vigentes; P7 se completó después.', required=False)
edit('README.md', 'C3-P7 añade los tres mástiles y C3-P8',
     'reconstrucción desde ZIP comprobados. M12/E1 vigentes, niebla OFF, cero ensayos físicos añadidos. |\n',
     'reconstrucción desde ZIP comprobados. M12/E1 vigentes, niebla OFF, cero ensayos físicos añadidos. |\n'
     '| 11 de octubre de 2026 | Con mallas y aerodinámica calculándose aparte, el usuario pide avanzar el resto. Se '
     'retoma la migración CAD: C3-P7 añade los tres mástiles y C3-P8 las quince piezas de entrada y salida de aire; 46 '
     'de 97 piezas son paramétricas. P8 detecta seis tuercas sin trayectoria de carga heredadas de M1. M12/E1 '
     'vigentes, niebla OFF, cero ensayos físicos añadidos. |\n', required=False)
edit('README.md', '[P8](docs/49-extremos-parametricos-c3-p8.md) lleva la integración',
     '[P5](docs/40-distribuidor-parametrico-c3-p5.md) amplía la integración P4 a 16 sólidos paramétricos con el '
     'distribuidor y sus seis cartuchos; guías, cuna, marco y otras 81 piezas conservan las mallas M12 y son la '
     'siguiente migración CAD.',
     '[P8](docs/49-extremos-parametricos-c3-p8.md) lleva la integración paramétrica a 46 sólidos con mástiles y '
     'extremos de aire; base, suelo y los demás módulos, 51 piezas, conservan las mallas M12 y son la siguiente '
     'migración CAD.', required=False)

edit('README.md', 'El circuito Q6 resuelve en esquema y placa de cuatro capas el corte externo',
     'El contrato Q4 prepara el corte externo que Q3 todavía no implementa: resolver supervisor de rails, cualificador '
     'físico de rearme y vigilancia del trabajo del MCU, generar circuito independiente y verificarlo antes de '
     'caracterizar latencia y descarga con carga seca. [Guía Q4 y límites](docs/37-corte-independiente-c3-q4.md).',
     'El circuito Q6 resuelve en esquema y placa de cuatro capas el corte externo que Q4 especificó. Quedan revisar '
     'apilado y reglas con un fabricante, confirmar el estado de GPIO9 en reset y, sólo con autorización, habilitar '
     'WDI y caracterizar latencia y descarga con carga seca. [Guía Q6 y límites](docs/46-circuito-corte-c3-q6.md).',
     required=False)

# --- cad/README.md and data/README.md -----------------------------------------
edit('cad/README.md', '| Paramétrico P1–P8 (CadQuery) |',
     '| Paramétrico P1–P6 (CadQuery) | `boquillas_parametricas.py`, `preparar_piloto.py`, `campana_parametrica.py`, '
     '`humedo_p3.py`, `conjunto_parametrico_p4.py`, `distribuidor_parametrico_p5.py`, `soportes_parametricos_p6.py` |',
     '| Paramétrico P1–P8 (CadQuery) | `boquillas_parametricas.py`, `preparar_piloto.py`, `campana_parametrica.py`, '
     '`humedo_p3.py`, `conjunto_parametrico_p4.py`, `distribuidor_parametrico_p5.py`, `soportes_parametricos_p6.py`, '
     '`mastiles_parametricos_p7.py`, `extremos_parametricos_p8.py` |')
anchor = '## Soportes y guías C3-P6\n'
edit('cad/README.md', '## Extremos de aire C3-P8\n', anchor,
     '## Extremos de aire C3-P8\n\n`python3 gtwind.py extremos-parametricos --navegador --reproducir` reconstruye las '
     'quince piezas de entrada y salida de aire sobre P7. 46 sólidos STEP y 51 mallas M12 con huellas; montaje, 18 '
     'servicios, nueve pasos de aire, 38 asientos, 34 trayectorias de tuerca y cinco retiradas comprobados. Seis '
     'tuercas de la descarga quedan declaradas sin trayectoria de carga en M12. '
     '[Guía P8](../docs/49-extremos-parametricos-c3-p8.md). Python/JSON editables, paquete independiente y permisos '
     'OFF.\n\n## Mástiles C3-P7\n\n`python3 gtwind.py mastiles-parametricos --navegador --reproducir` reconstruye los '
     'tres mástiles de boquillas sobre P6. 31 sólidos STEP y 66 mallas M12 con huellas; montaje, 18 servicios, cinco '
     'pasos de tubo, once trayectorias de tuerca y tres despegues comprobados. '
     '[Guía P7](../docs/48-mastiles-parametricos-c3-p7.md). Python/JSON editables, paquete independiente y permisos '
     'OFF.\n\n' + anchor)
anchor = '## Diagnóstico A12-C3\n'
edit('data/README.md', '## Extremos de aire paramétricos candidatos C3-P8\n', anchor,
     '## Mástiles paramétricos candidatos C3-P7\n\n[mastiles-parametricos-p7.json](mastiles-parametricos-p7.json) '
     'conserva las cotas de [mastiles-m12-referencia.json](mastiles-m12-referencia.json) y fuentes históricas fijadas '
     'por SHA-256. Añade los tres mástiles de boquillas al candidato P6: 31 sólidos y 66 mallas M12. Las cotas son '
     'nominales; las medidas físicas siguen pendientes. [Guía P7](../docs/48-mastiles-parametricos-c3-p7.md). No '
     'sustituye M12/E1 y conserva permisos OFF.\n\n## Extremos de aire paramétricos candidatos C3-P8\n\n'
     '[extremos-parametricos-p8.json](extremos-parametricos-p8.json) conserva las cotas de '
     '[extremos-m12-referencia.json](extremos-m12-referencia.json) y fuentes históricas fijadas por SHA-256. Declara '
     'quince piezas de entrada y salida de aire como cajas, patrones y alojamientos, sus 38 fijaciones, nueve pasos '
     'de aire y cinco retiradas: 46 sólidos y 51 mallas M12. Dos grupos de fijación llevan una incidencia heredada de '
     'M12. Las cotas son nominales; las medidas físicas siguen pendientes. '
     '[Guía P8](../docs/49-extremos-parametricos-c3-p8.md). No sustituye M12/E1 y conserva permisos OFF.\n\n' + anchor)

for title, rows in (('Aplicado', done), ('Ya estaba', skipped), ('Ancla opcional no encontrada; revisar a mano', missing)):
    for row in rows:
        print(title + ': ' + row)
print('Siguiente: python3 gtwind.py estado && python3 gtwind.py mastiles-parametricos --navegador --reproducir '
      '&& python3 gtwind.py extremos-parametricos --navegador --reproducir')
