"""Q8 fault injection, only in candidates extracted to temporary folders; real sources and records are preserved."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
OUTPUT = Path('outputs/electronica-modular-q8-20261013')
ZIP = 'electronica-modular-c3-q8.zip'
CONFIG = 'data/electronica-modular-q8.json'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def edit(work, change):
    path = work / CONFIG
    q = json.loads(path.read_text())
    change(q)
    path.write_text(json.dumps(q, ensure_ascii=False, indent=2) + '\n')


def wire(q, name):
    return next(w for w in q['conductores'] if w['id'] == name)


def replace(work, name, old, new):
    path = work / name
    text = path.read_text()
    assert text.count(old) == 1, old
    path.write_text(text.replace(old, new))


def twelve_volts_on_gpio(q):
    # Wiring slip: the 12 V lead meant for the divider input lands on the ADC terminal next to it.
    wire(q, 'C07')['a'] = 'ADP:A1'
    wire(q, 'C42')['a'] = 'VSEN:VCC'


def fog_in_dry_build(q):
    del wire(q, 'C43')['fase']


def narrow_window(work):
    # Upper limit inside the studied rail, changed consistently in firmware and configuration.
    edit(work, lambda q: q['bus']['ventana_v'].update(max=12.0))
    replace(work, 'firmware/gtwind_c3_q8/ajustes_q8.h', 'BUS_MAX_MV = 14500', 'BUS_MAX_MV = 12000')


# case -> (change, stage of the expected failure, broken criterion of the analysis or None)
CASOS = {
    'fuente_alterada': (lambda w: (w / 'data/fichas-modular-q8.json').write_text((w / 'data/fichas-modular-q8.json').read_text() + '\n'), 'Fuente cambiada', None),
    'json_invalido': (lambda w: (w / CONFIG).write_text('{'), '', None),
    'niebla_habilitada': (lambda w: edit(w, lambda q: q.update(niebla_habilitada=True)), 'Q8 referencias o permisos', None),
    'compra_declarada_sin_registro': (lambda w: edit(w, lambda q: q.update(compras_realizadas=1)), 'Q8 referencias o permisos', None),
    'lectura_en_la_configuracion': (lambda w: edit(w, lambda q: q['medidas'].update(bus_12v_v=12.1)), 'Q8: lecturas', None),
    'firmware_de_ciclo_alterado': (lambda w: replace(w, 'firmware/gtwind_c3_q8/control.h', 'HABILITAR_NIEBLA = false', 'HABILITAR_NIEBLA = true'), 'Firmware Q8', None),
    'gpio_cambiado': (lambda w: replace(w, 'firmware/gtwind_c3_q8/perfil.h', 'MIST=6, LIGHT=7', 'MIST=7, LIGHT=6'), 'GPIO firmware Q8', None),
    'doce_voltios_a_un_gpio': (lambda w: edit(w, twelve_volts_on_gpio), 'analisis fallido', 'red.+12V_BUS.terminales_declarados'),
    'mando_de_niebla_en_el_montaje_seco': (lambda w: edit(w, fog_in_dry_build), 'analisis fallido', 'fases.conductor.C43'),
    'empalme_saturado': (lambda w: edit(w, lambda q: next(e for e in q['empalmes'] if e['id'] == 'N12B').update(modelo='221-412')), 'analisis fallido', 'empalme.N12B.posiciones'),
    'puente_fino_en_potencia': (lambda w: edit(w, lambda q: wire(q, 'C27').update(tipo='dupont')), 'analisis fallido', 'conductor.C27.tipo_compatible_con_sus_extremos'),
    'fusible_mayor_que_el_cable': (lambda w: edit(w, lambda q: q['alimentacion'].update(fusible_entrada_a=5.0)), 'analisis fallido', 'corrientes.fusible_protege_el_cable'),
    'ventilador_sin_rele': (lambda w: edit(w, lambda q: q['pasos'].remove(['KREL:COM1', 'KREL:NO1'])), 'analisis fallido', 'ventilador.alimentado_solo_por_rele'),
    'terminal_para_soldar': (lambda w: edit(w, lambda q: q['modulos'][4]['terminales'].update({'IN+': ['pad', 20]})), 'analisis fallido', 'terminales.sin_soldadura'),
    'potenciometro_con_pines_para_soldar': (lambda w: edit(w, lambda q: next(m for m in q['modulos'] if m['id'] == 'POT')['terminales'].update({'OUT': ['patilla', 3.3]})), 'analisis fallido', 'panel.POT.con_cables_montados'),
    'ventana_dentro_del_rail': (narrow_window, 'analisis fallido', 'bus.rail_estudiado_dentro_de_la_ventana'),
    'pwm_invertido': (lambda w: replace(w, 'firmware/gtwind_c3_q8/modular.h', '<< bits) * porcentaje)', '<< bits) * (100 - porcentaje))'), 'compilacion-pruebas fallido', None),
    'herramienta_ausente': (None, 'Falta Arduino CLI', None),
}


def main():
    results = []
    # The untouched copy must pass first: otherwise a rejection would prove nothing about the injected fault.
    for case in ('control', *CASOS):
        with tempfile.TemporaryDirectory(prefix='gtwind-q8-fallo-') as tmp:
            work = Path(tmp)
            with zipfile.ZipFile(ROOT / OUTPUT / ZIP) as z:
                z.extractall(work)
            out = work / OUTPUT
            record = out / 'registro-temporal.json'
            record.write_text('{"lectura":null,"prueba_temporal":true}\n')
            original = sha(record)
            env = dict(os.environ, GTWIND_Q8_ANIDADO='1')
            command = [sys.executable, 'cad/electronica_modular_q8.py']
            if case == 'control':
                r = subprocess.run(command, cwd=work, env=env, capture_output=True, text=True)
                assert r.returncode == 0 and json.loads((out / 'verificacion-flujo.json').read_text())['resultado'] == 'superado', r.stderr[-1500:]
                assert sha(record) == original
                results.append(dict(caso=case, superado=True, registro_preservado=True))
                continue
            change, stage, criterion = CASOS[case]
            if change:
                change(work)
            else:
                env['GTWIND_ARDUINO_CLI'] = str(work / 'tool-does-not-exist')
            r = subprocess.run(command, cwd=work, env=env, capture_output=True, text=True)
            assert r.returncode != 0, case
            for name in (ZIP, 'manifest.json', 'compilaciones.json', 'verificacion-q8.json', 'verificacion-logica.json', 'conexiones.md', 'lista-compra.md', 'firmware'):
                assert not (out / name).exists(), (case, name)
            flow = json.loads((out / 'verificacion-flujo.json').read_text())
            assert flow['resultado'] == 'fallido' and flow['error'].startswith(stage), (case, flow['error'][:300])
            if criterion:
                assert criterion in json.loads((out / 'analisis-modular.json').read_text())['criterios_no_cumplidos'], case
            assert sha(record) == original
            results.append(dict(caso=case, rechazado=True, etapa=stage or 'configuración ilegible', criterio=criterion,
                                aprobaciones_eliminadas=True, registro_preservado=True))
    (ROOT / OUTPUT / 'verificacion-fallos.json').write_text(json.dumps(
        dict(revision='C3-Q8', resultado='superado', pruebas_temporales=results), ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    main()
