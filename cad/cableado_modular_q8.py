"""C3-Q8 wiring contract: resolve the solderless modular candidate and check its declared wiring. Standard library only."""
import math
import re
from proyecto import ROOT, read, sha, check_sources

CONFIG = 'data/electronica-modular-q8.json'
FICHAS = 'data/fichas-modular-q8.json'
E1 = 'data/c3-electronica.json'
CATALOGO = 'outputs/c3-entrada-boquillas-20261007/catalogo.json'
OUTPUT = 'outputs/electronica-modular-q8-20261013'
FIRMWARE = 'firmware/gtwind_c3_q8'
# Control logic taken byte for byte from the reference firmware; only pins, PWM polarity and the bus window are new.
HEREDADOS = ('control.h', 'boton.h', 'alimentacion.h')
FUENTES = (E1, FICHAS, CATALOGO, 'data/fuentes/c3-q8/1n5819.pdf', 'data/fuentes/c3-q8/adaptador-bornas-asx00037.pdf',
           'data/fuentes/c3-q8/arctic-p12-pro-pst.pdf') + tuple('firmware/gtwind_c3_e1/' + n for n in HEREDADOS)
POSICIONES = {'221-412': 2, '221-413': 3, '221-415': 5}
SIN_SOLDAR = ('borna', 'pin', 'latiguillo', 'patilla')


def resolve(path=None):
    c = read(path or ROOT / CONFIG)
    expected = dict(revision='C3-Q8', mecanica='C3-M12', electronica_referencia='C3-E1', salida=OUTPUT, firmware=FIRMWARE,
                    sustituye_referencia=False, fabricacion_liberada=False, niebla_habilitada=False,
                    compras_realizadas=0, hardware_construido=False, programa_cargado=False)
    for key, value in expected.items():
        if c.get(key) != value or type(c.get(key)) is not type(value):
            raise ValueError('Q8 referencias o permisos incompatibles: ' + key)
    if {e['ruta'] for e in c['fuentes']} != set(FUENTES):
        raise ValueError('Cierre de fuentes Q8 incompleto')
    check_sources(c['fuentes'])
    fichas = read(ROOT / FICHAS)
    for part in ('adaptador', 'ventilador', 'diodo'):
        if sha(ROOT / fichas[part]['archivo']) != fichas[part]['sha256']:
            raise ValueError('Ficha Q8 alterada: ' + part)
    # A reading belongs to a trial record, never to the configuration of the candidate.
    if any(v is not None for v in c['medidas'].values()):
        raise ValueError('Q8: lecturas en la configuración sin registro de ensayo')
    if c['criterios']['soldadura'] is not False or c['criterios']['placa_propia'] is not False:
        raise ValueError('Q8: el candidato es sin soldadura y sin placa propia')
    firmware_contract(c, read(ROOT / E1))
    return c


def firmware_contract(c, e1):
    """Sketch settings must be the declared ones; the cycle logic must be the reference one."""
    folder = ROOT / c['firmware']
    for name in HEREDADOS:
        if sha(folder / name) != sha(ROOT / 'firmware/gtwind_c3_e1' / name):
            raise ValueError('Firmware Q8: ' + name + ' difiere de C3-E1')
    if not re.search(r'\bHABILITAR_NIEBLA\s*=\s*false\b', (folder / 'control.h').read_text()):
        raise ValueError('Firmware Q8: niebla habilitada')
    profile = (folder / 'perfil.h').read_text()
    for function, pin in {**c['pines'], 'indicador': c['indicador']}.items():
        if not re.search(r'\b' + pin['firmware'] + r'\s*=\s*' + str(pin['gpio']) + r'\b', profile):
            raise ValueError('GPIO firmware Q8 divergente: ' + function)
        shared = e1['pines'].get(function)
        if shared and (shared['gpio'], shared['etiqueta_nano']) != (pin['gpio'], pin['etiqueta_nano']):
            raise ValueError('Q8 mueve un pin compartido con C3-E1: ' + function)
    taken = [p['gpio'] for p in c['pines'].values()] + [c['indicador']['gpio']]
    if len(set(taken)) != len(taken):
        raise ValueError('Q8: GPIO repetido')
    bus = c['bus']
    settings = (folder / 'ajustes_q8.h').read_text()
    for name, value in dict(DIVISOR_MILESIMAS=bus['divisor_nominal'] * 1000, BUS_MIN_MV=bus['ventana_v']['min'] * 1000,
                            BUS_MAX_MV=bus['ventana_v']['max'] * 1000, MUESTRAS_FALLO=bus['muestras_fallo'],
                            MUESTRAS_VALIDO=bus['muestras_valido']).items():
        if value != int(value) or not re.search(r'\b' + name + r'\s*=\s*' + str(int(value)) + r'\b', settings):
            raise ValueError('Ajuste firmware Q8 divergente: ' + name)
    sketch = (folder / (folder.name + '.ino')).read_text()
    writes = re.findall(r'gpio_set_level\(gpio_num_t\(MIST\),([^;]*)\);', sketch)
    if sorted(writes) != ['0', 'permitir && control.atomizador()'] or re.search(r'#include\s*[<"](WiFi|BLE|Bluetooth|esp_wifi|esp_bt)', sketch):
        raise ValueError('Firmware Q8: escritura de niebla o radio no prevista')


def terminals(c):
    return {m['id'] + ':' + name: dict(tipo=spec[0], v_max=spec[1], fase=m.get('fase', 'seca'), modulo=m['id'])
            for m in c['modulos'] for name, spec in m['terminales'].items()}


def splices(c):
    return {'@' + e['id']: dict(id=e['id'], modelo=e['modelo'], posiciones=POSICIONES[e['modelo']], red=e['red'],
                               fase=e.get('fase', 'seca')) for e in c['empalmes']}


def analyze(c, fichas, e1, catalog):
    """Check the declared wiring as a netlist, with voltages, currents, bus window and build phases.

    Returns the report; `criterios_no_cumplidos` lists every broken rule and `pendientes` what only a
    measurement on the bought parts can close.
    """
    fails, pending = [], []

    def need(ok, key):
        if not ok and key not in fails:
            fails.append(key)

    term, splice, wires, nets = terminals(c), splices(c), c['conductores'], c['redes']
    need(all(t['tipo'] in SIN_SOLDAR and t['tipo'] in c['criterios']['tipos_de_terminal'] for t in term.values()), 'terminales.sin_soldadura')
    need(len({w['id'] for w in wires}) == len(wires), 'conductores.identificadores_unicos')
    need(not any(m.get('terminales') and t in m['terminales'] for m in c['modulos'] for t in m.get('sin_conectar', [])),
         'terminales.sin_conectar_y_usados')

    # Structure: declared ends, one conductor per terminal, splice capacity, cable kind against terminal kind.
    ends = {}
    for w in wires:
        known = [e for e in (w['de'], w['a']) if e in term or e in splice]
        need(len(known) == 2 and w['de'] != w['a'], 'conductor.%s.extremos_declarados' % w['id'])
        need(w['red'] in nets and w['tipo'] in c['cables'], 'conductor.%s.red_y_tipo_declarados' % w['id'])
        if len(known) != 2 or w['tipo'] not in c['cables']:
            continue
        for e in known:
            ends.setdefault(e, []).append(w['id'])
        kinds = sorted('palanca' if e in splice else term[e]['tipo'] for e in known)
        own = sum(k in ('latiguillo', 'patilla') for k in kinds)
        need(all(k in c['cables'][w['tipo']]['terminales'] for k in kinds) and
             {'AWG22': own == 0, 'dupont': 'pin' in kinds, 'propio': own == 1}[w['tipo']], 'conductor.%s.tipo_compatible_con_sus_extremos' % w['id'])
    for t in term:
        need(len(ends.get(t, [])) == 1, 'terminal.%s.un_solo_conductor' % t)
    for s, e in splice.items():
        need(2 <= len(ends.get(s, [])) <= e['posiciones'], 'empalme.%s.posiciones' % e['id'])

    # Netlist: what the conductors join must be exactly what each net declares.
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for w in wires:
        parent[find(w['de'])] = find(w['a'])
    for group in c['puentes_internos']:
        need(all(t in term for t in group), 'puentes_internos.terminales_declarados')
        for t in group[1:]:
            parent[find(group[0])] = find(t)
    joined, names = {}, {}
    for t in term:
        joined.setdefault(find(t), set()).add(t)
    for w in wires:
        names.setdefault(find(w['de']), set()).add(w['red'])
    for s, e in splice.items():
        names.setdefault(find(s), set()).add(e['red'])
    seen = []
    for root, members in joined.items():
        label = names.get(root, set())
        need(len(label) == 1, 'red.sin_mezclar.' + '+'.join(sorted(label or members)))
        for name in label:
            seen.append(name)
            need(members == set(nets[name]['terminales']) if name in nets else False, 'red.%s.terminales_declarados' % name)
    need(sorted(seen) == sorted(nets), 'redes.todas_cableadas_una_vez')
    net_of = {t: name for name, n in nets.items() for t in n['terminales']}
    need(set(net_of) == set(term), 'terminales.todos_en_una_red')
    for name, n in nets.items():
        need(n['origen'] in n['terminales'], 'red.%s.origen' % name)
        nodes = {e for w in wires if w['red'] == name for e in (w['de'], w['a'])} | set(n['terminales'])
        merged = sum(len(g) - 1 for g in c['puentes_internos'] if net_of.get(g[0]) == name)
        # A tree: one path between any two points, so each conductor carries a defined current.
        need(sum(w['red'] == name for w in wires) == len(nodes) - merged - 1, 'red.%s.sin_bucles' % name)

    # Voltages: no terminal on a net above what it tolerates; unpublished limits stay pending.
    for name, n in nets.items():
        for t in n['terminales']:
            if t not in term:
                continue
            if term[t]['v_max'] is None:
                if n['v'] > 5.5:
                    pending.append('Tensión máxima no publicada: %s en %s (%.2f V)' % (term[t]['modulo'], name, n['v']))
            else:
                need(n['v'] <= term[t]['v_max'], 'tension.%s.%s' % (name, t))
    risks = []
    for item in c['tensiones_impuestas']:
        t = item['terminal']
        need(t in term and item['medida'] in c['medidas'] and len(item['mitigacion']) > 40, 'tension_impuesta.%s.declarada' % t)
        if t in net_of:
            limit = min(term[x]['v_max'] for x in nets[net_of[t]]['terminales'] if x in term and term[x]['v_max'] is not None)
            risks.append(dict(terminal=t, red=net_of[t], tension_impuesta_v=item['v'], limite_de_la_red_v=limit,
                              medida_pendiente=item['medida'], mitigacion=item['mitigacion']))
            pending.append('Medir antes de conectar: %s (%s)' % (t, item['medida']))
    # The fan is only powered through its relay, which is what keeps its PWM pull-up away from an unpowered GPIO.
    need(nets.get('+12V_FAN', {}).get('origen') == 'KREL:NO1' and ['KREL:COM1', 'KREL:NO1'] in c['pasos'], 'ventilador.alimentado_solo_por_rele')

    # Currents: loads, pass-through elements and the converter, for the dry build and with the fog branch.
    supply, conv = c['alimentacion'], c['convertidor']
    loads = {l['terminal']: l for l in c['cargas']}
    down = {a: b for a, b in c['pasos']}
    need(all(t in term for t in list(loads) + list(down) + list(down.values())), 'cargas_y_pasos.terminales_declarados')

    def inflow(t, phases):
        if t in loads:
            return loads[t]['a'] if term[t]['fase'] in phases else 0.0
        if t in down:
            return total(net_of[down[t]], phases)
        if t == conv['entrada']:
            return total(net_of[conv['salida']], phases) * supply['rail_5v_v'] / (
                supply['rail_estudiado_v']['min'] * supply['eficiencia_convertidor_supuesta'])
        return 0.0

    def total(name, phases):
        return sum(inflow(t, phases) for t in nets[name]['terminales'] if t != nets[name]['origen'])

    def flows(name, injected):
        links = {}
        for w in wires:
            if w['red'] == name:
                links.setdefault(w['de'], []).append((w['a'], w['id']))
                links.setdefault(w['a'], []).append((w['de'], w['id']))
        for group in c['puentes_internos']:
            if net_of.get(group[0]) == name:
                for t in group[1:]:
                    links.setdefault(group[0], []).append((t, None))
                    links.setdefault(t, []).append((group[0], None))
        result, visited = {}, set()

        def walk(node):
            visited.add(node)
            amount = injected.get(node, 0.0)
            for other, wire in links.get(node, []):
                if other not in visited:
                    branch = walk(other)
                    if wire:
                        result[wire] = abs(branch)
                    amount += branch
            return amount

        return result, walk(nets[name]['origen'])

    both = ('seca', 'niebla')
    current, totals = {}, {}
    if not fails:
        for name, n in nets.items():
            if name == 'GND':
                continue
            result, _ = flows(name, {t: inflow(t, both) for t in n['terminales'] if t != n['origen']})
            current.update(result)
        returning = {l['retorno']: l['a'] for l in c['cargas']}
        returning[conv['retorno_entrada']] = inflow(conv['entrada'], both)
        returning[conv['retorno_salida']] = -total(net_of[conv['salida']], both)
        result, back = flows('GND', returning)
        current.update(result)
        totals = dict(entrada_12v_seca_a=total('+12V_ENTRADA', ('seca',)), entrada_12v_con_niebla_a=total('+12V_ENTRADA', both),
                      rail_5v_seca_a=total('+5V', ('seca',)), rail_5v_con_niebla_a=total('+5V', both),
                      atomizador_a=total('+5V_MIST', both), retorno_por_masa_a=back)
        need(abs(back - totals['entrada_12v_con_niebla_a']) < 1e-9, 'corrientes.retorno_igual_a_la_entrada')
        need(supply['fusible_entrada_a'] <= c['cables']['AWG22']['corriente_max_a'], 'corrientes.fusible_protege_el_cable')
        need(totals['entrada_12v_con_niebla_a'] <= supply['uso_maximo_del_fusible'] * supply['fusible_entrada_a'], 'corrientes.margen_del_fusible')
        need(totals['entrada_12v_con_niebla_a'] <= supply['corriente_fuente_a'], 'corrientes.dentro_de_la_fuente')
        need(totals['rail_5v_con_niebla_a'] <= supply['convertidor_salida_min_a'], 'corrientes.dentro_del_convertidor')
        need(totals['atomizador_a'] <= supply['uso_maximo_del_fusible'] * supply['fusible_atomizador_a'], 'corrientes.margen_del_fusible_del_atomizador')
        for w in wires:
            limit = c['cables'][w['tipo']]['corriente_max_a']
            if limit is not None:
                need(current[w['id']] <= limit, 'corrientes.conductor.%s' % w['id'])
            elif current[w['id']] > c['cables']['dupont']['corriente_max_a']:
                pending.append('Sección del hilo propio %s (%s): lleva %.2f A' % (w['id'], w['de'], current[w['id']]))

    # Bus window read by the ADC: real thresholds once divider and ADC tolerances are applied.
    bus = c['bus']
    td, ta, window, rail = bus['tolerancia_divisor_supuesta'], bus['tolerancia_adc_supuesta'], bus['ventana_v'], supply['rail_estudiado_v']
    real = {k: [v * (1 - td) / (1 + ta), v * (1 + td) / (1 - ta)] for k, v in window.items()}
    at_adc = window['max'] / bus['divisor_nominal']
    r1, r2 = bus['resistencias_nominales_ohm']
    need(abs((r1 + r2) / r2 - bus['divisor_nominal']) < 1e-9, 'bus.divisor_coherente')
    need(real['min'][1] < rail['min'] and rail['max'] < real['max'][0], 'bus.rail_estudiado_dentro_de_la_ventana')
    need(at_adc * (1 + ta) <= bus['adc_medible_max_v'] and at_adc <= nets['BUS_SENSE']['v'] <= term['ADP:A1']['v_max'], 'bus.umbral_alto_medible')
    need(real['max'][1] <= min(bus['limites_v'].values()) and real['max'][1] <= term['U5:IN+']['v_max'], 'bus.corte_antes_de_cada_limite_registrado')
    need(bus['limites_v']['vin_nano_max'] == fichas['nano']['vin_v']['max'] == term['ADP:VIN']['v_max'], 'bus.vin_segun_ficha')
    need(abs(bus['limites_v']['entrada_divisor_para_3v3'] - fichas['nano']['pines_v'] * bus['divisor_nominal']) < 1e-9, 'bus.limite_del_divisor')
    pending.append('La ventana del bus no se contrasta con las tensiones máximas de ventilador y tira LED: no están registradas')

    # Build phases: everything that reaches the atomiser stays out of the dry build.
    for w in wires:
        fog = nets.get(w['red'], {}).get('fase') == 'niebla' or any(term[e]['fase'] == 'niebla' for e in (w['de'], w['a']) if e in term)
        need(w.get('fase', 'seca') == ('niebla' if fog else 'seca'), 'fases.conductor.%s' % w['id'])
    command = [w for w in wires if w['red'] == 'NIEBLA_MANDO']
    need(len(command) == 1 and command[0].get('fase') == 'niebla' and nets['NIEBLA_MANDO'].get('fase') == 'niebla', 'fases.mando_de_niebla_fuera_del_montaje_seco')
    need('MIST:SIG' in nets['+5V_MIST']['terminales'] and nets['+5V_MIST_FUS']['origen'] == 'KREL:NO3', 'fases.atomizador_sin_tension_con_el_rele_abierto')

    # Pins: each function on the terminal its GPIO has on the board, through the adapter silk.
    nano, adapter = fichas['nano'], fichas['adaptador']
    silk = []
    for position, text in adapter['j17'].items():
        n = int(position)
        silk.append((n, text.split('/')[0], (nano['jp1'][position] if n <= 15 else nano['jp2'][str(31 - n)]).split('/')[0].strip()))
    same = {a for _, a, b in silk if a == b}
    for function, pin in c['pines'].items():
        on_board = [t for t in nets[pin['red']]['terminales'] if t.startswith('ADP:')]
        need(on_board == ['ADP:' + pin['etiqueta_nano']], 'pines.%s.borna' % function)
        need(pin['etiqueta_nano'] in same, 'pines.%s.serigrafia_del_adaptador' % function)
    need({'VIN', 'GND', '+3V3'} <= same, 'pines.alimentacion_en_la_serigrafia')
    renamed = {'%d %s' % (n, a): b for n, a, b in silk if a != b and (a, b) not in (('TX', 'D1'), ('RX', 'D0'))}

    # Housing: an indicator against the dry box of M12, not a fit check.
    housing = c['alojamiento']
    box = next(p['envolvente_impresion_mm'] for p in catalog['piezas'] if p['archivo'] == 'caja_control_seca.stl')
    need(box == housing['caja_seca_exterior_mm'], 'alojamiento.caja_segun_catalogo')
    boxes = [m['envolvente_mm'] for m in c['modulos'] if m.get('envolvente_mm') and m['id'] not in ('POT', 'DCTRL')]
    boxes += [housing['envolvente_empalmes_mm'][e['modelo']] for e in c['empalmes']]
    footprint, floor = sum(b[0] * b[1] for b in boxes), box[0] * box[1]
    levels = math.ceil(footprint / (floor * housing['margen_para_cables']))
    pending.append('Alojamiento: los módulos ocupan %.0f %% de la planta exterior de la caja seca de M12; hace falta una bandeja de %d niveles o más, que plantea C3-P11'
                   % (100 * footprint / floor, levels))
    pending.append('Envolventes de los módulos: supuestas, medir al recibir')
    for m in c['modulos']:
        limit, size = m.get('medidas_maximas_mm'), m.get('envolvente_mm')
        if limit:
            # Plan dimensions in either orientation, then height: the slot the housing study reserves.
            need(bool(size) and all(a <= b for a, b in zip(sorted(size[:2], reverse=True) + size[2:], limit)),
                 'alojamiento.%s.envolvente_dentro_de_la_medida_maxima' % m['id'])
    # The adapter is the one module with a published outline: its envelope is that outline, not a guess.
    board = next(m for m in c['modulos'] if m['id'] == 'ADP')
    need(adapter['contorno_mm'] == board['envolvente_mm'][:2], 'alojamiento.ADP.contorno_segun_ficha')
    need(0 < board.get('altura_lateral_max_mm', 0) < board['medidas_maximas_mm'][2], 'alojamiento.ADP.altura_de_bornas_declarada')
    # Panel parts go through the front wall of the base: a bare panel jack, pot or button brings solder lugs,
    # so each must come with its leads fitted and with the hole and body the housing study reserves for it.
    panel = {m['id']: m for m in c['modulos'] if 'montaje_en_panel' in m}
    need(set(panel) == set(c['criterios']['mandos_de_panel']), 'panel.mandos_declarados')
    for name, m in panel.items():
        spec = m['montaje_en_panel']
        need(bool(m['terminales']) and all(t[0] == 'latiguillo' for t in m['terminales'].values()), 'panel.%s.con_cables_montados' % name)
        need(all(isinstance(spec.get(k), (int, float)) and spec[k] > 0 for k in ('taladro_mm', 'cuerpo_diametro_max_mm', 'fondo_max_mm', 'panel_mm'))
             and bool(spec.get('rosca')) and float(spec['rosca'][1:]) <= spec['taladro_mm'] < spec['cuerpo_diametro_max_mm'], 'panel.%s.taladro_y_cuerpo_declarados' % name)

    def r(x):
        return round(x, 4)

    return dict(
        revision='C3-Q8', resultado='superado' if not fails else 'fallido', criterios_no_cumplidos=fails, pendientes=sorted(set(pending)),
        alcance='Contrato de cableado declarado y cálculo nominal; sin hardware, sin lecturas',
        modulos=len(c['modulos']), terminales=len(term), conductores=len(wires), redes=len(nets),
        conductores_por_tipo={k: sum(w['tipo'] == k for w in wires) for k in c['cables']},
        conductores_fase_niebla=sorted(w['id'] for w in wires if w.get('fase') == 'niebla'),
        empalmes={e['id']: dict(modelo=e['modelo'], posiciones=e['posiciones'], usadas=len(ends.get(s, [])), red=e['red'],
                                conductores=sorted(ends.get(s, []))) for s, e in splice.items()},
        empalmes_por_modelo={m: sum(e['modelo'] == m for e in splice.values()) for m in POSICIONES},
        corrientes_a={k: r(v) for k, v in totals.items()},
        corriente_por_conductor_a={k: r(current[k]) for k in sorted(current)},
        uso_del_fusible=r(totals['entrada_12v_con_niebla_a'] / supply['fusible_entrada_a']) if totals else None,
        clasificacion_corrientes='Nominales de ficha y supuestos declarados en cargas; ninguna medida',
        bus=dict(ventana_nominal_v=window, umbral_bajo_real_v=[r(x) for x in real['min']], umbral_alto_real_v=[r(x) for x in real['max']],
                 margen_inferior_v=r(rail['min'] - real['min'][1]), margen_superior_v=r(real['max'][0] - rail['max']),
                 tension_en_el_adc_en_el_umbral_alto_v=r(at_adc), clasificacion=bus['clasificacion']),
        riesgos_declarados=risks,
        serigrafia_del_adaptador_distinta_en_nano_esp32=renamed,
        alojamiento=dict(planta_modulos_mm2=r(footprint), planta_caja_exterior_mm2=r(floor), ocupacion=r(footprint / floor),
                         niveles_estimados=levels, encaje_comprobado=False, clasificacion=housing['clasificacion_envolventes']),
        mandos_de_panel={name: m['montaje_en_panel'] for name, m in panel.items()},
        niebla='OFF', fabricacion_liberada=False, ensayos_fisicos=0)
