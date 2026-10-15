# Pruebas de GTWIND

Las pruebas no se ejecutan sueltas: **las lanza la acción de su estudio**, `python3 gtwind.py <acción>`, dentro de un flujo que antes regenera la entrega y después la empaqueta. Varias escriben su informe en la carpeta de `outputs/` del estudio, así que lanzarlas a mano puede dejar un informe que no corresponde a la entrega.

El nombre dice qué estudio comprueban y de qué tipo son:

| Sufijo | Qué hace | Necesita |
| --- | --- | --- |
| `_test.py` | Contrasta la entrega recién generada con valores escritos aparte en la propia prueba: piezas, redes, cotas, cuentas. | Python; el entorno `.venv-cad` en las de CAD |
| `_test.cpp` | Lógica del programa del controlador con entradas sintéticas, compilada y ejecutada en el ordenador. No prueba el hardware. | Compilador de C++ |
| `_fallos_test.py` y `--fallos` | Inyecta errores en copias temporales extraídas del ZIP y exige que el flujo los rechace sin dejar aprobaciones. | Lo mismo que su flujo |
| `_reproduccion_test.py` | Extrae el ZIP en una carpeta vacía, borra lo generado y reconstruye. | Lo mismo que su flujo |
| `_visor_test.cjs` | Abre el visor local con Playwright y Chrome y comprueba controles y ausencia de red. Sólo con `--navegador`. | Node, Playwright y Chrome |
| `_test.cjs` | Cálculo o inspección en JavaScript de los estudios de aire A8–A11. | Node |

Las pruebas con datos inventados trabajan siempre en carpetas temporales: ningún registro de ensayo de `outputs/` se crea ni se modifica desde aquí.

| Prefijo | Estudio | Acción |
| --- | --- | --- |
| `piloto_`, `campana_`, `humedo_` | P1, P2, P3 | `piloto`, `campana`, `humedo` |
| `conjunto_p4_` … `estructura_p10_` | P4–P10 | `conjunto-parametrico` … `estructura-parametrica` |
| `alojamiento_p11_` | P11 | `alojamiento-modular` |
| `arnes_p12_` | P12 | `arnes-modular` |
| `correcciones_p13_` | P13 | `correcciones-estructurales` |
| `caja_p14_` | P14 | `caja-modular` |
| `control_niebla_q1_`, `supervision_grove_q2_`, `grove_q3_`, `corte_q4_` | Q1–Q4 | `control-niebla`, `supervision-grove`, `electronica-grove`, `corte-independiente` |
| `control_coordinado_q5_`, `corte_q6_`, `proteccion_q7_` | Q5–Q7 | `control-coordinado`, `corte-circuito`, `proteccion-potencia` |
| `control_modular_q8_`, `electronica_modular_q8_` | Q8 | `electronica-modular` |
| `simulacion_m12_a9_`, `flujo_m12_a9_`, `mejora_trazas_a10_`, `orientacion_trazas_a11_` | A9–A11 | `simulacion-m12`, `mejora-trazas`, `orientacion-trazas` |
| `circuito_a12_`, `revision_a13_`, `peine_a14_`, `coche_real_a15_`, `carroceria_huracan_` | A12–A15 | `circuito-aire`, `revision-circuito`, `peine-trazas`, `coche-real` |
| `niebla_m12_`, `niebla_n3_`, `electromontaje_c3_`, `electronica_c3_`, `control_c3_e1_` | Referencias M12/N4, N3 y E1/M11 | `verificar-m12`; el resto compara con las entregas de referencia |
| `humo_`, `flujo3d_` | Simulador exploratorio A8 | — |
| `control_c2_e5_`, `control_c2_e6_` | Programas de C2, antecedentes | — |

Una comprobación que falla detiene la entrega y deja un `verificacion-flujo.json` con resultado «fallido»; un informe anterior no vale como prueba del cambio actual.
