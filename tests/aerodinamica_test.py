"""Numerical acceptance tests for A1; they do not validate airflow physically."""

import copy
import csv
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("aerodinamica", ROOT / "cad/analizar_aerodinamica.py")
ENGINE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ENGINE)
CONFIG = json.loads((ROOT / "data/aerodinamica-coches.json").read_text(encoding="utf-8"))


class AerodinamicaTest(unittest.TestCase):
    def test_aiming_ray_rotated_box_and_chamber_clipping(self):
        def aim(point, car_yaw=0, jet_yaw=0, pitch=0, centre=None):
            return ENGINE.apuntar_boquilla(point, [100, 100, 100], centre or [50, 50, 50],
                [20, 40, 20], car_yaw, jet_yaw, pitch)
        frontal = aim([0, 50, 50])
        self.assertEqual(frontal["entrada_envolvente_local_mm"], [40, 50, 50])
        self.assertEqual(frontal["distancia_eje_entrada_mm"], 40)
        rotated = aim([0, 50, 50], car_yaw=90)
        self.assertAlmostEqual(rotated["distancia_eje_entrada_mm"], 30)
        missing = aim([0, 10, 50])
        self.assertFalse(missing["cruza_envolvente"])
        self.assertEqual(missing["extremo_eje_local_mm"], [100, 10, 50])
        tangent = aim([0, 30, 40])
        self.assertTrue(tangent["cruza_envolvente"])
        self.assertTrue(aim([50, 50, 50])["boquilla_en_envolvente"])
        self.assertIsNone(aim([-1, 50, 50])["extremo_eje_local_mm"])
        self.assertFalse(aim([80, 50, 50])["cruza_envolvente"])
        self.assertFalse(aim([0, 50, 50], centre=[140, 50, 50])["cruza_envolvente"])
        tilted = aim([0, 50, 50], pitch=45)
        self.assertFalse(tilted["cruza_envolvente"])
        self.assertAlmostEqual(tilted["extremo_eje_local_mm"][2], 100)
        # Point lies in the axis-aligned bounding rectangle, but outside the rotated box.
        self.assertFalse(aim([29, 29, 50], car_yaw=45)["boquilla_en_envolvente"])

    def test_jet_vector_difference_and_a3_output(self):
        case = ENGINE.analizar(CONFIG, ajustes={"boquilla_pitch_grados": 60})
        self.assertAlmostEqual(case["chorro"]["diferencia_vectorial_velocidad_m_s"], .3)
        self.assertAlmostEqual(case["chorro"]["velocidad_vectorial_salida_m_s"][0], .15)
        self.assertEqual(ENGINE.analizar(CONFIG)["chorro"]["diferencia_vectorial_velocidad_m_s"], 0)
        for key in ("boquilla_yaw_grados", "boquilla_pitch_grados"):
            with self.assertRaises(ValueError):
                ENGINE.analizar(CONFIG, ajustes={key: 61})
        config = json.loads((ROOT / "data/aerodinamica-a3.json").read_text())
        original = copy.deepcopy(config)
        with tempfile.TemporaryDirectory() as output:
            status = ENGINE.generar(config, output)
            self.assertEqual(status["condiciones_matriz"], 43)
            self.assertEqual(status["orientaciones_boquilla"], 9)
            report = json.loads((Path(output) / "analisis-aerodinamica.json").read_text())
            self.assertEqual(len(report["orientaciones_boquilla"]), 9)
            self.assertAlmostEqual(report["caso_base"]["flujo"]["caudal_objetivo_m3_h"], 24.7104)
        self.assertEqual(config, original)

    def test_c2_and_catalogue_are_the_same_physical_references(self):
        c2 = json.loads((ROOT / "data/c2-vitrina-digital.json").read_text())
        catalog = json.loads((ROOT / "data/coches-1-18.json").read_text())
        car = next(c for c in catalog["coches"] if c["id"] == "GT18-006")
        self.assertEqual(CONFIG["camara"]["dimensiones_mm"], c2["camara_nominal_mm"])
        self.assertEqual(CONFIG["camara"]["origen_cad_mm"], c2["origen_camara_mm"])
        self.assertEqual(CONFIG["coches"][0]["referencia"], car["referencia"])
        self.assertEqual(CONFIG["coches"][0]["fabricante_miniatura"], car["fabricante_miniatura"])
        self.assertEqual(CONFIG["coches"][0]["dimensiones_estimadas_mm"], c2["dimensiones_coche_estimadas_mm"])
        self.assertIsNone(CONFIG["coches"][0]["dimensiones_medidas_mm"])
        self.assertEqual([p["posicion_cad_mm"] for p in CONFIG["boquillas_c2"]],
                         [[130, 216, 125], [130, 216, 155], [130, 216, 180],
                          [130, 146, 145], [130, 286, 145]])

    def test_base_balance_against_independent_reference_values(self):
        case = ENGINE.analizar(CONFIG)
        self.assertAlmostEqual(case["flujo"]["caudal_objetivo_m3_h"], 64.8, places=9)
        self.assertAlmostEqual(case["flujo"]["reynolds_longitud"], 4979.00552486122, places=6)
        self.assertAlmostEqual(case["flujo"]["presion_dinamica_pa"], .054, places=12)
        self.assertAlmostEqual(case["flujo"]["transito_longitud_ideal_s"], .834444444444, places=10)
        self.assertAlmostEqual(case["flujo"]["transito_boquilla_frente_ideal_s"], .1, places=12)
        self.assertAlmostEqual(case["chorro"]["caudal_ideal_l_min"], .05654866776461627, places=12)
        self.assertAlmostEqual(case["chorro"]["reynolds_diametro"], 39.77900552486188, places=10)
        self.assertEqual(case["chorro"]["relacion_velocidades"], 1)
        self.assertEqual(case["chorro"]["relacion_momento_local"], 1)
        self.assertEqual(case["chorro"]["posicion_local_mm"], [30, 200, 25])
        self.assertEqual(case["chorro"]["posicion_cad_mm"], [130, 216, 125])
        self.assertTrue(case["geometria"]["cabe"])
        self.assertFalse(case["metadata"]["cfd_realizado"])
        self.assertFalse(case["metadata"]["flujo_validado"])
        self.assertIsNone(case["trazador"]["diametro_gota_medido_um"])
        self.assertEqual(case["trazador"]["seleccion_hipotesis"]["diametro_hipotesis_um"], 10)

    def test_yaw_has_fixed_centre_and_known_envelope(self):
        case = ENGINE.analizar(CONFIG, ajustes={"yaw_grados": 10})
        geom = case["geometria"]
        self.assertAlmostEqual(geom["centro_local_mm"][0], 185.16666666665, places=10)
        self.assertEqual(geom["centro_local_mm"][1], 200)
        self.assertAlmostEqual(geom["envolvente_rotada_mm"][0], 268.10117, places=5)
        self.assertAlmostEqual(geom["envolvente_rotada_mm"][1], 165.80493, places=5)
        self.assertAlmostEqual(geom["holguras_mm"]["entrada"], 51.1161, places=4)
        self.assertAlmostEqual(geom["holguras_mm"]["salida"], 100.78275, places=5)
        self.assertAlmostEqual(geom["holguras_mm"]["lateral_izquierda"], 117.0975, places=4)
        self.assertTrue(geom["supera_reserva_cad"])
        self.assertTrue(geom["cabe"])
        opposite = ENGINE.analizar(CONFIG, ajustes={"yaw_grados": -10})["geometria"]
        self.assertEqual(geom["envolvente_rotada_mm"], opposite["envolvente_rotada_mm"])

    def test_clearance_failures_and_nozzle_chamber_reference(self):
        case = ENGINE.analizar(CONFIG, ajustes={"offset_y_mm": 160, "boquilla_y_rel_mm": 70, "boquilla_z_mm": 45})
        self.assertFalse(case["geometria"]["cabe"])
        self.assertLess(case["geometria"]["holguras_mm"]["lateral_derecha"], 0)
        self.assertEqual(case["chorro"]["posicion_local_mm"][1], 270)
        self.assertTrue(case["chorro"]["coincide_guia_c2"])
        self.assertTrue(any("fijas respecto" in warning for warning in case["advertencias"]))
        underground = ENGINE.analizar(CONFIG, ajustes={"base_z_mm": -1})
        self.assertFalse(underground["geometria"]["cabe"])
        downstream = ENGINE.analizar(CONFIG, ajustes={"boquilla_x_mm": 70})
        self.assertIsNone(downstream["flujo"]["transito_boquilla_frente_ideal_s"])
        self.assertFalse(downstream["chorro"]["coincide_guia_c2"])

    def test_invalid_inputs_fail_before_returning_plausible_numbers(self):
        for key in ENGINE.AJUSTES:
            for value in (float("nan"), float("inf"), "0.3", True, None):
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    ENGINE.analizar(CONFIG, ajustes={key: value})
        for key in ("velocidad_camara_m_s", "velocidad_salida_m_s", "diametro_interior_mm",
                    "diametro_gota_hipotesis_um"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                ENGINE.analizar(CONFIG, ajustes={key: 0})
        with self.assertRaises(ValueError):
            ENGINE.analizar(CONFIG, ajustes={"yaw_grados": 181})
        with self.assertRaises(ValueError):
            ENGINE.analizar(CONFIG, ajustes={"ajuste_inexistente": 1})
        with self.assertRaises(ValueError):
            ENGINE.analizar(CONFIG, "NO-EXISTE")
        for group, key in (("fluido", "viscosidad_pa_s"), ("fluido", "densidad_kg_m3")):
            bad = copy.deepcopy(CONFIG)
            bad[group][key] = 0
            with self.assertRaises(ValueError):
                ENGINE.analizar(bad)
        bad = copy.deepcopy(CONFIG)
        bad["coches"][0]["escala"] = 24
        with self.assertRaises(ValueError):
            ENGINE.analizar(bad)

    def test_force_requires_documented_miniature_measurements(self):
        config = copy.deepcopy(CONFIG)
        car = config["coches"][0]
        # Even supplied real-car data may not establish miniature force.
        car["cd_real"] = .39
        car["area_frontal_real_m2"] = 2.21
        self.assertIsNone(ENGINE.analizar(config)["fuerzas"]["resistencia_n"])
        car["ensayo_aerodinamico"]["cd_medido"] = .4
        self.assertIsNone(ENGINE.analizar(config)["fuerzas"]["resistencia_n"])
        car["ensayo_aerodinamico"]["area_frontal_medida_mm2"] = 5000
        self.assertIsNone(ENGINE.analizar(config)["fuerzas"]["resistencia_n"])
        car["ensayo_aerodinamico"].update({"fuente": "ensayo medido de fixture de prueba",
                                         "configuracion": "réplica GT18-006, U=0.3 m/s"})
        force = ENGINE.analizar(config)["fuerzas"]
        self.assertAlmostEqual(force["resistencia_n"], .000108, places=12)
        self.assertIsNone(force["carga_vertical_n"])

    def test_measured_geometry_is_used_and_input_is_not_changed(self):
        config = copy.deepcopy(CONFIG)
        config["coches"][0]["dimensiones_medidas_mm"] = [260, 125, 70]
        config["coches"][0]["fuente_dimensiones_medidas"] = "Calibre; fixture de prueba"
        before = copy.deepcopy(config)
        result = ENGINE.analizar(config)
        self.assertEqual(config, before)
        self.assertEqual(result["geometria"]["dimensiones_mm"], [260, 125, 70])
        self.assertEqual(result["geometria"]["origen_dimensiones"], "medidas")
        self.assertAlmostEqual(result["geometria"]["holguras_mm"]["salida"], 100)
        config["coches"][0]["fuente_dimensiones_medidas"] = None
        undocumented = ENGINE.analizar(config)
        self.assertEqual(undocumented["geometria"]["origen_dimensiones"], "declaradas_sin_evidencia")
        self.assertTrue(any("sin fuente/evidencia" in warning for warning in undocumented["advertencias"]))
        config["coches"][0]["dimensiones_medidas_mm"] = [260, None, 70]
        with self.assertRaises(ValueError):
            ENGINE.analizar(config)

    def test_speed_sweep_momentum_and_stokes_sensitivity(self):
        cases = ENGINE.escenarios(CONFIG)
        self.assertEqual(len(cases), 27)
        self.assertEqual(len({(c["ajustes"]["velocidad_camara_m_s"], c["ajustes"]["yaw_grados"],
                              c["ajustes"]["velocidad_salida_m_s"]) for c in cases}), 27)
        fast_jet = ENGINE.analizar(CONFIG, ajustes={"velocidad_salida_m_s": .6})
        self.assertEqual(fast_jet["chorro"]["relacion_velocidades"], 2)
        self.assertEqual(fast_jet["chorro"]["relacion_momento_local"], 4)
        base = ENGINE.analizar(CONFIG)
        large = ENGINE.analizar(CONFIG, ajustes={"diametro_gota_hipotesis_um": 20})
        small_tau = base["trazador"]["seleccion_hipotesis"]["tiempo_relajacion_stokes_s"]
        big_tau = large["trazador"]["seleccion_hipotesis"]["tiempo_relajacion_stokes_s"]
        self.assertAlmostEqual(big_tau / small_tau, 4)
        self.assertAlmostEqual(base["trazador"]["seleccion_hipotesis"]["velocidad_sedimentacion_stokes_m_s"],
                               .00300641, places=8)

    def test_outputs_never_replace_observations(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            first = ENGINE.generar(CONFIG, output)
            self.assertTrue(first["registro_creado"])
            register = output / "registro-ensayos.csv"
            observations = register.read_bytes() + b"A1-MED-001,2026-10-04,GT18-006,observacion real\r\n"
            register.write_bytes(observations)
            second = ENGINE.generar(CONFIG, output)
            self.assertTrue(second["registro_preservado"])
            self.assertEqual(register.read_bytes(), observations)
            with (output / "matriz-ensayos.csv").open(encoding="utf-8") as handle:
                matrix = list(csv.DictReader(handle))
            self.assertEqual(len(matrix), 34)
            self.assertEqual(len([r for r in matrix if r["tipo_condicion"] == "Posición de traza"]), 7)
            self.assertEqual(matrix[5]["barrido_altura_mm"], "[55, 80]")
            self.assertNotIn("resultado_observado", matrix[0])
            payload = json.loads((output / "payload-visor.json").read_text())
            self.assertEqual(payload["caso_base"]["coche"]["id"], "GT18-006")
            self.assertEqual(len(payload["escenarios"]), 27)

    def test_cli_is_independent_of_working_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "resultado"
            run = subprocess.run([sys.executable, str(ROOT / "cad/analizar_aerodinamica.py"),
                                  "--config", str(ROOT / "data/aerodinamica-coches.json"),
                                  "--output", str(out)], cwd=directory, text=True,
                                 capture_output=True, check=True)
            status = json.loads(run.stdout)
            self.assertEqual(status["escenarios"], 27)
            self.assertEqual(status["salida"], str(out.resolve()))
            self.assertTrue((out / "analisis-aerodinamica.json").is_file())


if __name__ == "__main__":
    unittest.main()
