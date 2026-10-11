# Circuito del corte independiente: candidato C3-Q6

10 de octubre de 2026. Resuelve en esquema los bloques que Q4 dejó pendientes y conecta el latido que Q5 preparó. **M12/N4 y C3-E1 siguen vigentes.** Q6 es un candidato independiente: conserva íntegros Q3, Q4 y Q5, entrega una placa de cuatro capas ruteada que pasa el DRC nativo, no modifica firmware y no conecta hardware. Niebla, carga seca y salida WDI deshabilitadas; fabricación no liberada.

## Qué resuelve

| Bloque pendiente en Q4 | Solución candidata |
| --- | --- |
| Vigilante | TPS3431 con CWD a VDD por 10 kΩ, SET1 y EN fijos altos. /WDO con pull-up y entrada Schmitt. |
| Supervisor de rails y reset | La AND cableada de los dos TPS3808 que ya existen (5 V y 3,3 V), acondicionada como PG_LOGICA. |
| Memoria de permiso | SN74LVC1G74 con D y /PRE altos; /CLR recibe VALIDO. |
| Cualificador de rearme | Un tercer TPS3808 usado como temporizador reiniciable: SENSE recibe VALIDO y /MR el reposo filtrado. |
| Puerta final | SN74LVC1G11 de tres entradas en el lugar de la AND de Q3. |
| Rearme físico | Pulsador propio, separado del botón de ciclo, con filtro RC y Schmitt. |
| WDI | GPIO4 / A3 por J7, con pull-down de 10 kΩ en placa. |

```
VALIDO      = WDO_N · PG_LOGICA · GROVE_FAULT_N
REPOSO      = NOR(GROVE_REQ, REARME)
CUALIFICADO = VALIDO y REPOSO sostenidos durante el retardo del temporizador
CLK_REARME  = CUALIFICADO · REARME
PERMISO     = memoria: sube con CLK_REARME, cae con VALIDO bajo
GROVE_EN    = PERMISO · VALIDO · GROVE_REQ
```

Ninguna lectura ni interrupción del controlador participa en el corte. Pulsar el rearme reinicia el temporizador, de modo que CLK baja solo: cada pulsación produce un único flanco y los rebotes posteriores no hacen nada. Mantener el botón, o dejar la petición alta, impide cualificar. Un fallo simultáneo borra la memoria por la entrada asíncrona.

**Un solo temporizador cubre cuatro requisitos.** Con CT = 220 nF el retardo calculado es 552 / 1258 / 1935 ms. El mínimo supera dos veces el timeout máximo del vigilante (460 ms): mantener /WDO alto durante toda la espera exige al menos dos flancos de WDI. También cubre con holgura los 100 ms de estabilidad y los 20 ms de petición baja y fallo alto de Q4. Quien rearma debe soltar el botón, esperar unos dos segundos y pulsar; una pulsación prematura se ignora y reinicia la espera.

## Datos de fabricante y cotas calculadas

Fichas y SHA-256 en `data/fuentes/c3-q4/` y `data/fuentes/c3-q6/`; valores, documento y sección en `data/fichas-corte-q6.json`. Fuentes primarias: [TPS3431](https://www.ti.com/lit/ds/symlink/tps3431.pdf), [TPS3808](https://www.ti.com/lit/ds/symlink/tps3808.pdf), [SN74LVC1G74](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf), [SN74LVC1G11](https://www.ti.com/lit/ds/symlink/sn74lvc1g11.pdf), [SN74LVC1G02](https://www.ti.com/lit/ds/symlink/sn74lvc1g02.pdf), [SN74LVC2G17](https://www.ti.com/lit/ds/symlink/sn74lvc2g17.pdf).

- **Retardo de cualificación.** La ficha TPS3808 (SBVS050N, §6.6) garantiza 0,62 / 1,03 / 1,44 s con CT = 180 nF y da la fórmula lineal de §7.3.2. Los límites para 220 nF se obtienen por proporcionalidad y con una tolerancia de condensador **supuesta** de −27 % / +10 %; no son una fila garantizada.
- **Pulso de reloj.** Un RC de 10 kΩ / 1 nF en /MR fija el ancho mínimo de CLK en 3,4 µs calculados, frente a 2,7 ns exigidos por la memoria. No se apoya en el retardo MR→RESET, que la ficha sólo da como típico.
- **Recuperación de /CLR.** CLK sólo puede subir tras una cualificación completa posterior a la liberación de /CLR.
- **EN con la lógica sin alimentar.** Se hereda la cota estática de Q3 con el Ioff del 1G11: 0,106 V frente a 0,66 V. Vale con VCC exactamente a 0 V; no describe una rampa.

Las huellas VSON-8 y SM8 se trazan desde los planos de encapsulado de las fichas conservadas. La almohadilla térmica del TPS3431 se simplifica a su rectángulo central.

## Modelo comprobado y desviaciones respecto a Q4

`cad/modelo_corte_q6.py` modela el circuito con un paso de 1 ms y lo ejecuta junto al contrato Q4 sobre las mismas historias. En las 27 combinaciones de timeout, pulso de fallo y retardo se comprueba que el circuito nunca concede permiso ni EN cuando el contrato lo niega. Se recorren corte por cada causa, fallo simultáneo con la pulsación, rebotes, botón mantenido, petición alta, controlador detenido, latido ausente o de un solo flanco e historias aleatorias con latido vivo.

El circuito es más estricto que el contrato en la espera de rearme. Es **menos estricto** en estos puntos, que quedan fijados por pruebas para que un cambio se note:

1. **Recencia del latido.** Q4 exige un flanco en los 50 ms anteriores a la pulsación; Q6 admite el rearme mientras /WDO siga alto, hasta 230 ms después del último flanco. Si la petición subiera en ese intervalo, EN duraría como máximo hasta el corte del vigilante, que sigue llegando 170–230 ms después del último flanco.
2. **Petición indeterminada.** Q4 borra el permiso; Q6 la resuelve como baja por el pull-down y no la detecta.
3. **Simultaneidad.** Si petición y rearme cambian a la vez, el orden por debajo de la reacción del temporizador no está definido.
4. **Pulsos muy cortos.** Una invalidez o petición de menos de unos 15–20 µs puede no reiniciar el temporizador; la memoria sí se borra.

Además, **la línea de reset del controlador no llega a la placa.** «Reset» en Q6 es el de los supervisores de alimentación. Un reinicio del MCU se cubre con el pull-down de petición y con el vigilante; falta confirmar que GPIO9 queda en alta impedancia durante el reset en ambos perfiles.

## Terminales

| Función | Nano | GPIO | Conexión |
| --- | --- | --- | --- |
| Latido WDI | A3 | 4 | J7 pad 1 |
| Alimentación del pulsador (3,3 V por 1 kΩ) | — | — | J7 pad 2 |
| Retorno del pulsador de rearme | — | — | J7 pad 3 |

La posición JP1-7 de A3 se deduce de la secuencia A0–A3; contrástala con el [pinout oficial](https://docs.arduino.cc/resources/pinouts/ABX00083-full-pinout.pdf) antes de cablear. El VIH de WDI (0,8 × VDD) coincide con el VOH mínimo declarado de un GPIO cargado; el margen real queda por medir. Puntos de medida para el banco de Q4: PERMISO en TP1, CUALIFICADO en RQ, EN en RGENLOW, /WDO en RWDO, /FAULT en J6 y tensión de carga en J3.

## Placa de cuatro capas

Decisión del usuario del 10 de octubre de 2026: completar la placa en **cuatro capas**, sin cambiar pasivos ni separar el corte en una placa hija. Se mantienen los 85 × 30 mm, la colocación y las reglas de Q3: pista de 0,18 mm (0,5 mm en las redes de 12 V), separación de 0,15 mm y vías de 0,6/0,3 mm.

| Capa | Uso |
| --- | --- |
| F.Cu | Componentes y señales, preferencia horizontal |
| In1.Cu | Plano de GND |
| In2.Cu | Plano de +3V3_LOGICA |
| B.Cu | Señales, preferencia vertical |

Cada pad SMD de GND y de 3,3 V baja a su plano por un tramo corto y una vía pasante; los pads pasantes llegan directamente. Las señales no usan las capas interiores. El enrutador determinista de Q3 dejaba enlaces sin resolver porque nunca deshacía lo ya trazado: ahora, cuando una conexión no cabe, retira el cobre ruteado que estorba y lo vuelve a trazar, sin cruzar nunca pads ni las salidas reservadas de los integrados. Dos vías de una misma red no pueden quedar a menos de 0,7 mm entre centros. Segmentos, vías, enlaces pendientes tras la primera pasada y retiradas están en `ruteo.json`.

KiCad rellena los dos planos y ejecuta el **DRC nativo** con todas las severidades, paridad con el esquema y sin exclusiones: cero infracciones, cero elementos sin conectar y cero diferencias. Las pruebas comprueban además cuatro capas de cobre, un único polígono relleno por plano, señales sólo en las capas exteriores y una vía al plano por cada pad SMD de alimentación. Vistas en `placa-cobre.svg` y `placa-planos.svg`.

Límites: el DRC acredita reglas geométricas y conectividad, no fabricabilidad con un proveedor concreto, apilado, corrientes ni temperatura. Los planos se unen macizos a los pads pasantes, lo que dificulta la soldadura manual de los conectores; un plano con un solo polígono puede tener estrechamientos entre antipads que no se han medido. **Fabricación no liberada.**

## Generación y comprobaciones

```sh
python3 gtwind.py estado
python3 gtwind.py corte-circuito --reproducir
```

Usa `.venv-cad`, KiCad y Arduino CLI existentes; admite `GTWIND_KICAD_CLI` y `GTWIND_ARDUINO_CLI`. No modifica Python global ni descarga herramientas.

El flujo rechaza fuentes alteradas, archiva el ZIP anterior con huella y borra las aprobaciones antes de regenerar. Rutea la placa, normaliza huellas con el Python de KiCad (`GTWIND_KICAD_PYTHON`) y comprueba dos ERC y un DRC nativos sin exclusiones, la netlist que exporta KiCad frente a la netlist declarada, cada pin frente a la tabla de su ficha, GPIO sin conflictos, el modelo frente al contrato Q4 y los márgenes calculados. Compila el firmware Q5 sin cambios para Nano y N16R8. Ocho inyecciones en carpetas temporales deben fallar: fuente alterada, JSON inválido, herramienta ausente, WDI habilitado, red intercambiada, temporizador corto, vías de una misma red taladradas demasiado juntas (las rechaza el DRC) y ruteo sin retiradas (lo rechaza el enrutador). `--reproducir` extrae el ZIP, borra lo generado, repite todo y compara nueve artefactos deterministas.

Son comprobaciones de esquema, modelo, placa y compilación. No acreditan tiempos de corte, descarga, alimentación parcial ni funcionamiento real.

## Próximos pasos

Revisar el apilado y las reglas con el fabricante elegido antes de cualquier pedido, y valorar alivios térmicos en los pads pasantes. Confirmar el estado de GPIO9 en reset y el carrier N16R8. Después, y sólo con autorización, habilitar WDI en firmware y ejecutar con carga seca los siete ensayos preparados en Q4, midiendo retardo de cualificación, ancho de CLK, corte de EN y descarga. Siguen desconocidos el tiempo total admisible, la capacidad del módulo húmedo, la presión disponible y el aerosol.
