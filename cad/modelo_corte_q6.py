"""Q6: executable model of the candidate cutoff CIRCUIT and its relation to Q4.

Logical levels on a 1 ms clock, not voltages. Manufacturer limits, assumptions
and calculated bounds are kept apart in `tiempos()`. Sub-millisecond behaviour
(CLK pulse, thresholds) is bounded analytically in `analisis_estatico()`; it is
not simulated. Nothing here is a measurement.
"""
from dataclasses import asdict
import math
from corte_independiente_q4 import Cutoff, Inputs, Watchdog


def tiempos(q, fichas):
    """Qualification delay bounds from the datasheet row and the declared capacitor spread."""
    t = q['temporizador']
    row = fichas['temporizador']['retardo_ct_180nf_s']
    if t['fila_ficha_180nf_s'] != row:
        raise ValueError('Fila CT=180 nF divergente de la ficha fijada')
    k = fichas['temporizador']['constante_nf_por_s']
    offset = fichas['temporizador']['desplazamiento_s']
    nominal = t['condensador_ct_nf'] / k + offset
    low, high = t['tolerancia_condensador_supuesta']['min'], t['tolerancia_condensador_supuesta']['max']
    # Linear in CT (ficha §7.3.2); min/max spread taken from the 180 nF row ratio.
    minimum = ((t['condensador_ct_nf'] * (1 + low)) / k + offset) * row['min'] / row['typ']
    maximum = ((t['condensador_ct_nf'] * (1 + high)) / k + offset) * row['max'] / row['typ']
    wd = fichas['watchdog']['timeout_ms']
    return dict(
        cualificacion_ms=dict(min=math.floor(minimum * 1000), typ=round(nominal * 1000), max=math.ceil(maximum * 1000)),
        clasificacion='calculado: fórmula y fila de ficha TPS3808 con tolerancia de condensador supuesta',
        watchdog_timeout_ms=wd,
        dos_flancos_por_duracion=dict(requisito_ms=2 * wd['max'], disponible_ms=math.floor(minimum * 1000),
                                      margen_ms=math.floor(minimum * 1000) - 2 * wd['max']))


def analisis_estatico(q, fichas):
    """Analytic sub-millisecond bounds; every input is a datasheet value or a declared part value."""
    f, mr = fichas, q['filtro_mr']
    r_min = mr['resistencia_ohm'] * (1 - mr['tolerancia_resistencia'])
    r_max = mr['resistencia_ohm'] * (1 + mr['tolerancia_resistencia'])
    c_min = mr['condensador_nf'] * 1e-9 * (1 - mr['tolerancia_condensador'])
    pull = f['temporizador']['mr_pullup_ohm']
    vih, vil = f['temporizador']['mr_vih_vdd'], f['temporizador']['mr_vil_vdd']
    # /MR falls from VDD towards the divider level set by the internal pull-up.
    def fall_to(vdd_fraction, r, c, rp):
        final = r / (r + rp)
        tau = (r * rp / (r + rp)) * c
        return tau * math.log((1 - final) / (vdd_fraction - final))
    pulse = min(fall_to(vih, r_min, c_min, rp) for rp in (pull['min'], pull['typ']))
    low_level = r_max / (r_max + pull['min'])
    tw = f['memoria']['tw_clk_ns_3v3']
    rearm = q['filtro_rearme']
    pressed = rearm['bajada_ohm'] / (rearm['bajada_ohm'] + rearm['fuente_ohm'])
    schmitt = f['schmitt']
    en = f['puerta_en']
    return dict(
        pulso_clk=dict(minimo_calculado_us=round(pulse * 1e6, 3), requerido_ficha_ns=tw,
                       factor=round(pulse * 1e9 / tw, 1), superado=pulse * 1e9 > 100 * tw,
                       nota='El pulso CLK dura al menos lo que /MR tarda en bajar a VIH; no incluye retardos de puerta ni los 150 ns típicos MR→RESET'),
        mr_nivel_bajo=dict(fraccion_vdd_max=round(low_level, 4), vil_fraccion_vdd=vil, superado=low_level < vil),
        recuperacion_clr=dict(minimo_ms=tiempos(q, f)['cualificacion_ms']['min'], requerido_ficha_ns=f['memoria']['tsu_clr_inactivo_ns_3v3'],
                              nota='CLK sólo puede subir tras una cualificación completa posterior a la liberación de /CLR'),
        rearme_nivel=dict(pulsado_fraccion_vcc=round(pressed, 4), pulsado_v_a_3v0=round(3.0 * pressed, 3),
                          vt_mas_max_v_a_3v0=schmitt['vt_mas_v_3v0']['max'], superado=3.0 * pressed > schmitt['vt_mas_v_3v0']['max'],
                          constante_subida_ms=round((rearm['fuente_ohm'] + rearm['serie_ohm']) * rearm['condensador_nf'] * 1e-6, 3),
                          constante_bajada_ms=round((rearm['bajada_ohm'] + rearm['serie_ohm']) * rearm['condensador_nf'] * 1e-6, 3)),
        en_logica_sin_alimentar=dict(cota_v=round((en['ioff_max_ua'] + en['fuga_en_tps2553_max_ua']) * 1e-6 * en['rgenlow_ohm_max'], 5),
                                     vil_en_tps2553_v=en['vil_en_tps2553_v'],
                                     superado=(en['ioff_max_ua'] + en['fuga_en_tps2553_max_ua']) * 1e-6 * en['rgenlow_ohm_max'] < en['vil_en_tps2553_v'],
                                     nota='Cota estática con VCC lógica exactamente a 0 V; no valida rampas'),
        sense_valido=dict(vol_max_v=f['puerta_valido']['vol_max_v_100ua'], umbral_min_v=round(f['temporizador']['vit_v'] * (1 - f['temporizador']['vit_tolerancia']), 4),
                          superado=f['puerta_valido']['vol_max_v_100ua'] < f['temporizador']['vit_v'] * (1 - f['temporizador']['vit_tolerancia'])),
        pulso_minimo_no_reiniciado=dict(mr_us=round(max(fall_to(vil, r_max, mr['condensador_nf'] * 1e-9 * (1 + mr['tolerancia_condensador']), rp)
                                                       for rp in (pull['min'], pull['typ'])) * 1e6, 2),
                                        sense_us_tipico=f['temporizador']['sense_pulso_us_tipico'],
                                        nota='Pulsos de petición/rearme o de invalidez más cortos pueden no reiniciar el temporizador; /CLR sí borra la memoria'),
        medidas=None)


def fisico(i):
    """Declared mapping from the abstract Q4 inputs to the signals that exist on the Q6 board."""
    pg = all(v is True for v in (i.logica_valida, i.buck_valido, i.pg_hardware, i.reset_n, i.vigilante_listo))
    return dict(logica=i.logica_valida is True, pg=pg, fault_n=i.fault_n is True,
                req=i.peticion is True, wdi=i.wdi, rearme=i.rearme_fisico is not False)


MAPEO = [
    'PG_LOGICA reúne rail lógico, rail de carga, PG, reset de supervisores y arranque del vigilante: son la misma señal PG_RAW de dos TPS3808.',
    'La línea RST del MCU no llega a la placa; un reset del controlador se cubre con el pull-down de petición y el vigilante.',
    'Petición indeterminada se resuelve como baja por RREQ: Q6 no la detecta ni borra el permiso (desviación declarada).',
    'Rearme indeterminado se trata como pulsado: nunca cuenta como liberación.']


class Circuito:
    """TPS3431 + 2G17 + 1G11 + TPS3808 + 1G02 + 1G08 + 1G74 + 1G11, one step per millisecond."""
    def __init__(self, timeout, reset, cualificacion, simultaneo='rearme_primero'):
        self.wd = Watchdog(timeout, reset)
        self.tq = cualificacion
        self.simultaneo = simultaneo
        self.permiso = False
        self.inicio = None
        self.rearme_previo = True
        self.req_previa = True
        self.t = None

    def step(self, t, logica, pg, fault_n, req, wdi, rearme):
        if self.t is not None and t != self.t + 1:
            raise ValueError('El modelo de circuito Q6 avanza de 1 ms en 1 ms')
        self.t = t
        if not logica:
            # Unpowered logic: memory lost, EN held low only by RGENLOW (inherited static bound).
            self.wd.step(t, False, wdi)
            self.permiso, self.inicio = False, None
            self.rearme_previo, self.req_previa = True, True
            return dict(t_ms=t, wdo_n=None, valido=False, cualificado=False, clk=False, permiso=False, en=False)
        wdo, _, _ = self.wd.step(t, True, wdi)
        valido = bool(pg and fault_n and wdo is True)
        cualificado = self.inicio is not None and t - self.inicio >= self.tq
        flanco = rearme and not self.rearme_previo
        clk = flanco and cualificado and not (req and not self.req_previa and self.simultaneo == 'peticion_primero')
        if clk:
            self.permiso = True
        if not valido:
            self.permiso = False          # asynchronous /CLR dominates the clock
        reposo = valido and not req and not rearme
        self.inicio = (self.inicio if self.inicio is not None else t) if reposo else None
        self.rearme_previo, self.req_previa = rearme, req
        return dict(t_ms=t, wdo_n=wdo, valido=valido, cualificado=cualificado, clk=bool(clk),
                    permiso=self.permiso, en=bool(self.permiso and valido and req))


def comparar(config_q4, eventos, timeout, reset, cualificacion, simultaneo='rearme_primero'):
    """Run contract and circuit on the same dense timeline; return per-ms rows."""
    contrato = Cutoff(config_q4, timeout, reset)
    circuito = Circuito(timeout, reset, cualificacion, simultaneo)
    niveles, filas, pendientes = asdict(Inputs()), [], sorted(eventos, key=lambda e: e[0])
    fin = pendientes[-1][0]
    indice = 0
    for t in range(fin + 1):
        while indice < len(pendientes) and pendientes[indice][0] == t:
            niveles.update(pendientes[indice][1])
            indice += 1
        entradas = Inputs(**niveles)
        a = contrato.step(t, entradas)
        b = circuito.step(t, **fisico(entradas))
        filas.append(dict(t_ms=t, en_contrato=a['en_modelado'], armado_contrato=not a['enclavado'],
                          en_circuito=b['en'], permiso_circuito=b['permiso'], cualificado=b['cualificado'],
                          wdo_n=b['wdo_n'], valido=b['valido']))
    return filas


def latido(desde, hasta, semiperiodo=15):
    eventos, nivel = [], False
    for t in range(desde, hasta, semiperiodo):
        nivel = not nivel
        eventos.append((t, {'wdi': nivel}))
    return eventos


def secuencia_base(cualificacion_max, margen=50):
    """Nominal Q6 procedure: heartbeat alive, wait, press, release, new request."""
    pulsar = 230 + cualificacion_max + margen
    eventos = [(0, {})] + latido(1, pulsar + 600)
    eventos += [(pulsar, {'rearme_fisico': True}), (pulsar + 80, {'rearme_fisico': False}),
                (pulsar + 120, {'peticion': True})]
    return eventos, pulsar
