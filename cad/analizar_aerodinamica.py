"""GTWIND A1: geometry and ideal-air balances, never a resolved flow or CFD.

Public API: analizar(config, coche_id='GT18-006', ajustes=None) -> dict.
`config` is the JSON object in data/aerodinamica-coches.json. `ajustes` accepts
only the flat keys in AJUSTES; distances are mm, speeds m/s, droplet sizes um.
It does not mutate config. All numeric inputs must be finite. Measurement
nulls stay null; real-car drag coefficients are never used for the miniature.

Generate from any directory:
  python /absolute/path/cad/analizar_aerodinamica.py --config /path/config.json
  python /absolute/path/cad/analizar_aerodinamica.py --output /path/results

The generated CSV register is created exclusively and is never overwritten.
The HTML template is supplied by cad/visor_aerodinamica.html when available.
"""

import argparse
import copy
import csv
import itertools
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "data/aerodinamica-coches.json"
AJUSTES = {
    "velocidad_camara_m_s", "velocidad_salida_m_s", "yaw_grados",
    "offset_x_mm", "offset_y_mm", "base_z_mm", "boquilla_x_mm",
    "boquilla_y_rel_mm", "boquilla_z_mm", "diametro_interior_mm",
    "diametro_gota_hipotesis_um",
    "boquilla_yaw_grados", "boquilla_pitch_grados",
}


def _numero(value, name, positivo=False):
    if isinstance(value, bool) or not isinstance(value, (float, int)):
        raise ValueError(f"{name}: debe ser un número finito")
    value = float(value)
    if not math.isfinite(value) or (positivo and value <= 0):
        suffix = " y positivo" if positivo else ""
        raise ValueError(f"{name}: debe ser finito{suffix}")
    return value


def _vector(values, name, positivo=False):
    if not isinstance(values, (tuple, list)) or len(values) != 3:
        raise ValueError(f"{name}: se esperan tres dimensiones")
    return [_numero(v, f"{name}[{i}]", positivo) for i, v in enumerate(values)]


def _gota(diameter_um, rho_particle, rho_air, mu, speed, length_m, transit_s):
    """Stokes sphere sensitivity in still air, not aerosol path integration."""
    diameter_m = _numero(diameter_um, "diámetro de gota (um)", True) * 1e-6
    tau = rho_particle * diameter_m ** 2 / (18 * mu)
    settling = (rho_particle - rho_air) * 9.80665 * diameter_m ** 2 / (18 * mu)
    return {
        "diametro_hipotesis_um": diameter_um,
        "tiempo_relajacion_stokes_s": tau,
        "velocidad_sedimentacion_stokes_m_s": settling,
        "reynolds_sedimentacion": rho_air * abs(settling) * diameter_m / mu,
        "stokes_longitud": tau * speed / length_m,
        "caida_boquilla_frente_ideal_mm": None if transit_s is None else settling * transit_s * 1000,
        "caida_longitud_ideal_mm": settling * length_m / speed * 1000,
    }


def _rayo_caja(punto, direccion, minimo, maximo):
    """Positive ray interval in a box, in mm; tangent contact is included."""
    inicio, fin = 0.0, math.inf
    for p, d, lo, hi in zip(punto, direccion, minimo, maximo):
        if abs(d) < 1e-12:
            if p < lo or p > hi:
                return None
        else:
            a, b = sorted(((lo - p) / d, (hi - p) / d))
            inicio, fin = max(inicio, a), min(fin, b)
            if inicio > fin + 1e-9:
                return None
    return inicio, fin


def apuntar_boquilla(nozzle, chamber, centre, dimensions, car_yaw, jet_yaw, jet_pitch):
    """Straight aiming ray clipped by chamber and oriented car envelope.

    Angles are in degrees. Positive yaw goes towards +y, pitch towards +z.
    A box intersection identifies envelope space, never a body surface.
    """
    alpha, beta, theta = map(math.radians, (jet_yaw, jet_pitch, car_yaw))
    direction = [math.cos(beta) * math.cos(alpha), math.cos(beta) * math.sin(alpha), math.sin(beta)]
    inside = all(0 <= nozzle[i] <= chamber[i] for i in range(3))
    result = {"direccion_unitaria": direction, "extremo_eje_local_mm": None,
              "cruza_envolvente": False, "entrada_envolvente_local_mm": None,
              "distancia_eje_entrada_mm": None, "boquilla_en_envolvente": False,
              "estado": "Boquilla fuera de cámara" if not inside else "El eje llega a la pared sin cruzar la envolvente"}
    if not inside:
        return result
    wall = _rayo_caja(nozzle, direction, [0, 0, 0], chamber)[1]
    c, s = math.cos(theta), math.sin(theta)
    delta = [nozzle[i] - centre[i] for i in range(3)]
    local = [c * delta[0] + s * delta[1], -s * delta[0] + c * delta[1], delta[2]]
    ray = [c * direction[0] + s * direction[1], -s * direction[0] + c * direction[1], direction[2]]
    half = [v / 2 for v in dimensions]
    hit = _rayo_caja(local, ray, [-v for v in half], half)
    in_car = all(abs(local[i]) <= half[i] for i in range(3))
    crosses = hit is not None and hit[0] <= wall + 1e-9
    distance = min(wall, hit[0]) if crosses else wall
    endpoint = [nozzle[i] + direction[i] * distance for i in range(3)]
    result.update({"extremo_eje_local_mm": endpoint, "cruza_envolvente": crosses,
                   "entrada_envolvente_local_mm": endpoint if crosses else None,
                   "distancia_eje_entrada_mm": distance if crosses else None,
                   "boquilla_en_envolvente": in_car,
                   "estado": "Boquilla dentro de la envolvente: revisar colocación" if in_car else
                       "El eje cruza la envolvente; contacto con carrocería pendiente" if crosses else result["estado"]})
    return result


def analizar(config, coche_id="GT18-006", ajustes=None):
    """Calculate one candidate condition; geometry means bounding box only.

    Rotation is around a fixed centre. The nozzle remains referenced to the
    chamber centre y, even when the car is moved. `transito_boquilla_frente`
    is distance to the upstream bounding-box plane divided by uniform U.
    `relacion_momento_local` is the ratio rho*V²/(rho*U²), not total momentum
    fluxes, jet interaction, transverse injection, or predicted entrainment.
    """
    if not isinstance(config, dict):
        raise ValueError("config debe ser un objeto")
    ajustes = {} if ajustes is None else ajustes
    if not isinstance(ajustes, dict):
        raise ValueError("ajustes debe ser un objeto")
    unknown = set(ajustes) - AJUSTES
    if unknown:
        raise ValueError("ajustes desconocidos: " + ", ".join(sorted(unknown)))
    candidates = [c for c in config["coches"] if c["id"] == coche_id]
    if len(candidates) != 1:
        raise ValueError(f"coche {coche_id!r}: debe existir una única ficha")
    car = copy.deepcopy(candidates[0])
    if _numero(car["escala"], "denominador de escala", True) != 18:
        raise ValueError("La sección A1 está configurada para miniaturas 1:18; ajustar cámara y documentación antes de otra escala")
    measured = car.get("dimensiones_medidas_mm")
    measurement_source = car.get("fuente_dimensiones_medidas")
    has_measurement_evidence = isinstance(measurement_source, str) and bool(measurement_source.strip())
    dimensions = _vector(measured if measured is not None else car["dimensiones_estimadas_mm"],
                         "dimensiones del coche", True)
    length, width, height = dimensions
    chamber = _vector(config["camara"]["dimensiones_mm"], "dimensiones de cámara", True)
    origin = _vector(config["camara"]["origen_cad_mm"], "origen CAD")
    rho = _numero(config["fluido"]["densidad_kg_m3"], "densidad del aire", True)
    mu = _numero(config["fluido"]["viscosidad_pa_s"], "viscosidad", True)
    p, j, a = config["posicion"], config["chorro"], config["aerosol"]
    defaults = {
        "velocidad_camara_m_s": config["fluido"]["velocidad_camara_m_s"],
        "velocidad_salida_m_s": j["velocidad_salida_m_s"],
        "yaw_grados": p["yaw_grados"], "offset_x_mm": p["offset_x_mm"],
        "offset_y_mm": p["offset_y_mm"], "base_z_mm": p["base_z_mm"],
        "boquilla_x_mm": j["x_mm"], "boquilla_y_rel_mm": j["y_rel_mm"],
        "boquilla_z_mm": j["z_mm"], "diametro_interior_mm": j["diametro_interior_mm"],
        "diametro_gota_hipotesis_um": a["diametro_gota_hipotesis_um"],
        "boquilla_yaw_grados": j.get("yaw_grados", 0),
        "boquilla_pitch_grados": j.get("pitch_grados", 0),
    }
    defaults.update(ajustes)
    positive_keys = {"velocidad_camara_m_s", "velocidad_salida_m_s",
                     "diametro_interior_mm", "diametro_gota_hipotesis_um"}
    values = {key: _numero(value, key, key in positive_keys) for key, value in defaults.items()}
    if abs(values["yaw_grados"]) > 180:
        raise ValueError("yaw_grados: usar un valor entre -180 y 180")
    for key in ("boquilla_yaw_grados", "boquilla_pitch_grados"):
        if abs(values[key]) > 60:
            raise ValueError(f"{key}: usar un valor entre -60 y 60")
    centre_y = _numero(p["centro_y_mm"], "centro y de cámara")
    front_ref = _numero(p["frente_referencia_x_mm"], "frente de referencia")
    cx = front_ref + length / 2 + values["offset_x_mm"]
    cy = centre_y + values["offset_y_mm"]
    base_z = values["base_z_mm"]
    yaw = math.radians(values["yaw_grados"])
    envelope_l = length * abs(math.cos(yaw)) + width * abs(math.sin(yaw))
    envelope_w = width * abs(math.cos(yaw)) + length * abs(math.sin(yaw))
    low = [cx - envelope_l / 2, cy - envelope_w / 2, base_z]
    high = [cx + envelope_l / 2, cy + envelope_w / 2, base_z + height]
    clearances = {
        "entrada": low[0], "salida": chamber[0] - high[0],
        "lateral_izquierda": low[1], "lateral_derecha": chamber[1] - high[1],
        "techo": chamber[2] - high[2], "suelo": base_z,
    }
    fits = all(v >= 0 for v in clearances.values())
    cad_reserve = config["camara"].get("reserva_coche_cad_mm")
    exceeds_reserve = (any(envelope > limit for envelope, limit in zip(
        [envelope_l, envelope_w, height], _vector(cad_reserve, "reserva CAD", True)))
        if cad_reserve is not None else None)
    speed = values["velocidad_camara_m_s"]
    jet_speed = values["velocidad_salida_m_s"]
    nozzle_d_m = values["diametro_interior_mm"] / 1000
    nozzle = [values["boquilla_x_mm"], centre_y + values["boquilla_y_rel_mm"],
              values["boquilla_z_mm"]]
    aiming = apuntar_boquilla(nozzle, chamber, [cx, cy, base_z + height / 2], dimensions,
                             values["yaw_grados"], values["boquilla_yaw_grados"], values["boquilla_pitch_grados"])
    jet_vector = [jet_speed * d for d in aiming["direccion_unitaria"]]
    relative_speed = math.sqrt(sum((v - (speed if i == 0 else 0)) ** 2 for i, v in enumerate(jet_vector)))
    distance = low[0] - nozzle[0]
    transit_nozzle = distance / 1000 / speed if distance >= 0 else None
    dynamic_pressure = .5 * rho * speed ** 2
    # This is a bounding rectangle from floor to the upper envelope; it is
    # neither actual frontal area nor a wall correction for tunnel blockage.
    rectangle_from_floor = envelope_w * max(0, height + base_z)
    rho_particle = _numero(a["densidad_gota_kg_m3"], "densidad de gota", True)
    measured_droplet = a.get("diametro_gota_medido_um")
    if measured_droplet is not None:
        _numero(measured_droplet, "diámetro de gota medido", True)
    sensitivity = [_gota(d, rho_particle, rho, mu, speed, length / 1000, transit_nozzle)
                   for d in a["diametros_sensibilidad_um"]]
    selected_droplet = _gota(values["diametro_gota_hipotesis_um"], rho_particle, rho,
                             mu, speed, length / 1000, transit_nozzle)
    test = car.get("ensayo_aerodinamico") or {}
    drag, drag_area = test.get("cd_medido"), test.get("area_frontal_medida_mm2")
    if drag is not None:
        drag = _numero(drag, "Cd medido de la miniatura", True)
    if drag_area is not None:
        drag_area = _numero(drag_area, "área frontal medida de la miniatura", True)
    documented_test = (drag is not None and drag_area is not None
                       and isinstance(test.get("fuente"), str) and test["fuente"].strip()
                       and isinstance(test.get("configuracion"), str) and test["configuracion"].strip())
    warnings = [
        "No es CFD ni predice trayectorias, vórtices, separación o estela. Los preajustes son hipótesis de ensayo.",
        "La ocupación de envolvente no es bloqueo frontal real; incluye espacio al suelo, sin soporte no medido.",
        "Reynolds global no certifica un flujo laminar ni similitud con el coche real.",
        "Velocidad de cámara y salida son hipótesis; el caudal objetivo no es el caudal medido del ventilador.",
        "Diámetro de gota seleccionado como hipótesis; Stokes no incluye evaporación, turbulencia ni deposición sobre carrocería.",
    ]
    if measured is None:
        warnings.append("Dimensiones estimadas desde el coche real a 1:18; medir la miniatura, espejos, techo y ala.")
    elif not has_measurement_evidence:
        warnings.append("Medidas declaradas sin fuente/evidencia; confirmar con método, fecha y ficha de la miniatura.")
    if not fits:
        warnings.append("La envolvente no cabe en la cámara: hay al menos una holgura negativa.")
    if exceeds_reserve:
        warnings.append("La envolvente girada supera la reserva CAD del coche; revisar soportes y piezas vecinas aunque siga cabiendo en la cámara.")
    if values["offset_y_mm"] or values["yaw_grados"]:
        warnings.append("Las guías de boquilla quedan fijas respecto a la cámara: el giro o desplazamiento cambia la zona objetivo del coche.")
    nozzle_inside = all(0 <= nozzle[i] <= chamber[i] for i in range(3))
    if not nozzle_inside:
        warnings.append("La boquilla queda fuera de la cámara; revisar montaje y recorrido del tubo antes de ensayar.")
    if aiming["boquilla_en_envolvente"]:
        warnings.append("La boquilla está dentro de la envolvente del coche; revisar interferencias antes del ensayo.")
    if values["boquilla_yaw_grados"] or values["boquilla_pitch_grados"]:
        warnings.append("Boquilla inclinada: la coincidencia de posición nominal no verifica orientación ni montaje de la guía.")
    if transit_nozzle is None:
        warnings.append("La boquilla está aguas abajo del frente de la envolvente; no se da tiempo ideal de llegada al frente.")
    fixed_nozzle = any(all(abs(point - reference) < 1e-8 for point, reference in
                            zip(nozzle, guide["posicion_local_mm"])) for guide in config["boquillas_c2"])
    if not fixed_nozzle:
        warnings.append("No coincide con las cinco posiciones de referencia C2; revisar ajuste de guía y tubo.")
    if values["boquilla_z_mm"] >= high[2]:
        warnings.append("La boquilla está por encima de la envolvente global; ello no localiza el techo ni garantiza una traza sobre el ala.")
    if rho_particle <= rho or any(g["reynolds_sedimentacion"] >= 1 for g in sensitivity + [selected_droplet]):
        warnings.append("La sensibilidad de Stokes elegida queda fuera del supuesto de gota densa y arrastre a Reynolds de sedimentación menor que 1.")
    if (drag is not None or drag_area is not None) and not documented_test:
        warnings.append("No se calcula fuerza: Cd y área de la miniatura deben medirse y acompañarse de fuente y configuración del ensayo.")
    return {
        "metadata": {
            "revision": config["metadata"]["revision"], "fecha": config["metadata"]["fecha"],
            "cfd_realizado": False, "flujo_validado": False, "ensayos_fisicos_realizados": 0,
            "modelo": "Balances ideales de aire uniforme y envolvente rectangular; sin simulación de recorridos",
        },
        "coche": car,
        "ajustes": values,
        "geometria": {
            "dimensiones_mm": dimensions,
            "origen_dimensiones": ("medidas" if has_measurement_evidence else "declaradas_sin_evidencia") if measured is not None else "estimadas",
            "centro_local_mm": [cx, cy, base_z + height / 2],
            "centro_cad_mm": [cx + origin[0], cy + origin[1], base_z + height / 2 + origin[2]],
            "envolvente_rotada_mm": [envelope_l, envelope_w, height],
            "limites_local_mm": [low, high], "holguras_mm": clearances, "cabe": fits,
            "supera_reserva_cad": exceeds_reserve,
            "ocupacion_envolvente_pct": 100 * rectangle_from_floor / (chamber[1] * chamber[2]),
            "ocupacion_alcance": "Rectángulo de envolvente desde suelo hasta altura global; no es bloqueo real ni área frontal de carrocería.",
        },
        "flujo": {
            "caudal_objetivo_m3_h": chamber[1] * chamber[2] * 1e-6 * speed * 3600,
            "reynolds_longitud": rho * speed * length / 1000 / mu,
            "presion_dinamica_pa": dynamic_pressure,
            "transito_longitud_ideal_s": length / 1000 / speed,
            "distancia_boquilla_frente_envolvente_mm": distance,
            "transito_boquilla_frente_ideal_s": transit_nozzle,
        },
        "chorro": {
            "posicion_local_mm": nozzle,
            "posicion_cad_mm": [nozzle[i] + origin[i] for i in range(3)],
            "caudal_ideal_l_min": jet_speed * math.pi * nozzle_d_m ** 2 / 4 * 60000,
            "reynolds_diametro": rho * jet_speed * nozzle_d_m / mu,
            "relacion_velocidades": jet_speed / speed,
            "relacion_momento_local": (jet_speed / speed) ** 2,
            "momento_alcance": "Ratio de magnitudes rho*V² con igual densidad; no compara dirección ni flujos totales de cantidad de movimiento.",
            "velocidad_vectorial_salida_m_s": jet_vector,
            "diferencia_vectorial_velocidad_m_s": relative_speed,
            "apuntado": aiming,
            "coincide_guia_c2": fixed_nozzle, "dentro_camara": nozzle_inside,
        },
        "trazador": {
            "diametro_gota_medido_um": measured_droplet,
            "seleccion_hipotesis": selected_droplet, "sensibilidad": sensitivity,
            "alcance": "Esfera en aire quieto, Stokes; sensibilidad ideal sin validar ni integrar trayectoria. Diámetro de selección siempre hipotético.",
        },
        "fuerzas": {
            "resistencia_n": dynamic_pressure * drag * drag_area / 1e6 if documented_test else None,
            "carga_vertical_n": None,
            "estado": "Estimación F=q*Cd*A desde ensayo documentado de miniatura; verificar aplicabilidad al Re y configuración actuales." if documented_test else "Pendiente de Cd y área medidos y fuente/configuración de esta miniatura.",
            "fuente_ensayo": test.get("fuente") if documented_test else None,
        },
        "advertencias": warnings,
    }


def escenarios(config, coche_id="GT18-006"):
    """Cartesian sensitivity table for U, yaw, nozzle V: 27 default cases."""
    sweep = config["barrido"]
    rows = []
    for index, (speed, yaw, jet) in enumerate(itertools.product(
            sweep["velocidades_camara_m_s"], sweep["yaw_grados"],
            sweep["velocidades_salida_m_s"]), 1):
        case = analizar(config, coche_id, {"velocidad_camara_m_s": speed,
                       "yaw_grados": yaw, "velocidad_salida_m_s": jet})
        case["id_condicion"] = f"{config['metadata']['revision']}-{index:03d}"
        rows.append(case)
    return rows


REGISTER_COLUMNS = [
    "id_ensayo", "fecha_hora", "coche_id", "referencia_miniatura", "id_condicion",
    "preajuste", "velocidad_camara_medida_m_s", "velocidad_salida_medida_m_s",
    "boquilla_x_mm", "boquilla_y_local_mm", "boquilla_z_mm", "yaw_grados",
    "offset_x_mm", "offset_y_mm", "base_z_mm", "duracion_s", "repeticion",
    "temperatura_c", "humedad_relativa_pct", "agua_o_fluido", "video_o_foto",
    "efecto_observado", "deposicion", "residuos", "condensacion",
    "cd_medido", "area_frontal_medida_mm2", "fuente_y_configuracion", "notas",
    "boquilla_yaw_grados", "boquilla_pitch_grados",
]


def _json_write(path, payload):
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def generar(config, output, coche_id="GT18-006"):
    """Write reproducible deliverables and preserve an existing test register."""
    output = Path(output)
    # Validate all cases before creating or replacing generated deliverables.
    base = analizar(config, coche_id)
    cases = escenarios(config, coche_id)
    presets = [{"preajuste": copy.deepcopy(preset),
                "analisis": analizar(config, coche_id, preset["ajustes"])}
               for preset in config["preajustes"]]
    angles = config.get("barrido_boquilla", {})
    directions = []
    for index, (yaw, pitch) in enumerate(itertools.product(
            angles.get("yaw_grados", []), angles.get("pitch_grados", [])), 1):
        case = analizar(config, coche_id, {"boquilla_yaw_grados": yaw,
                       "boquilla_pitch_grados": pitch})
        case["id_condicion"] = f"{config['metadata']['revision']}-B{index:02d}"
        directions.append(case)
    output.mkdir(parents=True, exist_ok=True)
    report = {"revision": config["metadata"]["revision"], "fecha": config["metadata"]["fecha"],
              "caso_base": base, "escenarios": cases, "preajustes": presets, "orientaciones_boquilla": directions,
              "formulas": {
                  "Q_m3_h": "ancho_camara_mm * alto_camara_mm * 1e-6 * U * 3600",
                  "Re_L": "rho * U * largo_coche_mm / 1000 / mu",
                  "q_Pa": "0.5 * rho * U^2",
                  "caudal_boquilla_L_min": "V * pi * (diametro_mm/1000)^2 / 4 * 60000",
                  "envolvente_giro": "Lenv=L*abs(cos(yaw))+W*abs(sin(yaw)); Wenv=W*abs(cos(yaw))+L*abs(sin(yaw))",
                  "direccion_boquilla": "[cos(pitch)*cos(yaw), cos(pitch)*sin(yaw), sin(pitch)]",
                  "diferencia_vectorial_velocidad": "norma(V*direccion_boquilla - [U,0,0]); sin modelo de mezcla",
                  "fuerza_condicional_N": "q * Cd_medido_miniatura * area_frontal_medida_mm2 / 1e6; exige fuente y configuración",
              }}
    _json_write(output / "analisis-aerodinamica.json", report)
    payload = {"config": config, "caso_base": base, "escenarios": cases}
    _json_write(output / "payload-visor.json", payload)
    columns = ["id_condicion", "tipo_condicion", "preajuste", "objetivo", "barrido_altura_mm",
               "coche_id", "estado", "velocidad_camara_m_s", "yaw_grados",
               "velocidad_salida_m_s", "boquilla_x_mm", "boquilla_y_local_mm", "boquilla_z_mm",
               "caudal_objetivo_m3_h", "reynolds_longitud", "presion_dinamica_pa",
               "caudal_boquilla_l_min", "relacion_velocidades", "relacion_momento_local",
               "ocupacion_envolvente_pct", "holgura_entrada_mm", "holgura_salida_mm",
               "holgura_lateral_min_mm", "cabe", "boquilla_yaw_grados", "boquilla_pitch_grados",
               "cruza_envolvente", "distancia_eje_entrada_mm", "diferencia_vectorial_velocidad_m_s"]
    with (output / "matriz-ensayos.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        matrix_cases = []
        for index, item in enumerate(presets, 1):
            preset = item["preajuste"]
            matrix_cases.append((item["analisis"], {
                "id_condicion": f"{config['metadata']['revision']}-P{index:02d}", "tipo_condicion": "Posición de traza",
                "preajuste": preset["id"], "objetivo": preset["objetivo"],
                "barrido_altura_mm": json.dumps(preset.get("barrido_altura_mm", [])),
            }))
        for case in cases:
            matrix_cases.append((case, {"id_condicion": case["id_condicion"],
                "tipo_condicion": "Sensibilidad U/guiñada/V",
                "preajuste": "perfil-bajo", "objetivo": "Comparar condiciones de aire y salida; no predice efecto visual.",
                "barrido_altura_mm": "[]"}))
        for case in directions:
            matrix_cases.append((case, {"id_condicion": case["id_condicion"],
                "tipo_condicion": "Orientación de boquilla", "preajuste": "perfil-bajo",
                "objetivo": "Comparar ejes geométricos; no predice impacto ni recorrido del humo.",
                "barrido_altura_mm": "[]"}))
        for case, context in matrix_cases:
            flow, jet, geom = case["flujo"], case["chorro"], case["geometria"]
            clear = geom["holguras_mm"]
            writer.writerow({**context, "coche_id": coche_id,
                             "estado": "Propuesto; sin ensayo",
                             "velocidad_camara_m_s": case["ajustes"]["velocidad_camara_m_s"],
                             "yaw_grados": case["ajustes"]["yaw_grados"],
                             "velocidad_salida_m_s": case["ajustes"]["velocidad_salida_m_s"],
                             "boquilla_x_mm": jet["posicion_local_mm"][0],
                             "boquilla_y_local_mm": jet["posicion_local_mm"][1],
                             "boquilla_z_mm": jet["posicion_local_mm"][2],
                             "caudal_objetivo_m3_h": flow["caudal_objetivo_m3_h"],
                             "reynolds_longitud": flow["reynolds_longitud"],
                             "presion_dinamica_pa": flow["presion_dinamica_pa"],
                             "caudal_boquilla_l_min": jet["caudal_ideal_l_min"],
                             "relacion_velocidades": jet["relacion_velocidades"],
                             "relacion_momento_local": jet["relacion_momento_local"],
                             "ocupacion_envolvente_pct": geom["ocupacion_envolvente_pct"],
                             "holgura_entrada_mm": clear["entrada"], "holgura_salida_mm": clear["salida"],
                             "holgura_lateral_min_mm": min(clear["lateral_izquierda"], clear["lateral_derecha"]),
                             "cabe": geom["cabe"],
                             "boquilla_yaw_grados": case["ajustes"]["boquilla_yaw_grados"],
                             "boquilla_pitch_grados": case["ajustes"]["boquilla_pitch_grados"],
                             "cruza_envolvente": jet["apuntado"]["cruza_envolvente"],
                             "distancia_eje_entrada_mm": jet["apuntado"]["distancia_eje_entrada_mm"],
                             "diferencia_vectorial_velocidad_m_s": jet["diferencia_vectorial_velocidad_m_s"]})
    register_created = False
    try:
        with (output / "registro-ensayos.csv").open("x", newline="", encoding="utf-8") as handle:
            csv.writer(handle).writerow(REGISTER_COLUMNS)
        register_created = True
    except FileExistsError:
        pass
    template = ROOT / "cad/visor_aerodinamica.html"
    html_generated = False
    if template.exists():
        source = template.read_text(encoding="utf-8")
        marker = "__AERO_DATA__"
        if source.count(marker) != 1:
            raise ValueError("El visor debe incluir exactamente un marcador __AERO_DATA__")
        # Prevent text data from closing its embedding script element.
        embedded = json.dumps(payload, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c")
        (output / "calculador-aerodinamica.html").write_text(source.replace(marker, embedded), encoding="utf-8")
        html_generated = True
    return {"revision": config["metadata"]["revision"], "coche": coche_id,
            "escenarios": len(cases), "preajustes": len(presets), "orientaciones_boquilla": len(directions),
            "condiciones_matriz": len(cases) + len(presets) + len(directions),
            "salida": str(output.resolve()),
            "registro_creado": register_created, "registro_preservado": not register_created,
            "visor_generado": html_generated, "cfd_realizado": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output", type=Path, help="carpeta de resultados; por defecto la salida del proyecto")
    parser.add_argument("--coche", default="GT18-006", help="identificador del coche en la configuración")
    args = parser.parse_args(argv)
    try:
        config = json.loads(args.config.read_text(encoding="utf-8"))
        output = args.output if args.output is not None else ROOT / config["metadata"]["salida"]
        result = generar(config, output, args.coche)
    except (ValueError, KeyError, OSError) as error:
        parser.exit(2, f"No se pudo calcular A1: {error}\n")
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
