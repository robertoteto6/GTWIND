# GTWIND · C3-M9: distribuidor y alimentación de boquillas

6 de octubre de 2026. Revisión mecánica vigente, en desarrollo digital. Exterior **400 × 240 × 210 mm**, coche Huracán Performante **1:18**, vidrio sin marcos. La cámara libre permanece en 349 × 225 × 117 mm. No hay fabricación liberada ni ensayos físicos.

M9 resuelve los cinco candidatos de tubo que chocaban en R1 mediante un distribuidor bajo el suelo, una salida lateral del depósito y nuevos pasos y guías. Conserva las cuatro rutas LED de R1 y añade la alimentación común: **diez recorridos nominalmente libres** frente a piezas, componentes y herrajes, también con galga radial de 0,2 mm y entre las propias galgas. Esto verifica espacio en el modelo, sin demostrar sellado, resistencia, flujo uniforme ni compatibilidad con tubos reales.

[Visor local](../outputs/c3-distribucion-20261006/visor-vitrina.html) · [Planta](../outputs/c3-distribucion-20261006/distribucion.svg) · [Longitudes CSV](../outputs/c3-distribucion-20261006/recorridos.csv) · [Paquete M9](../outputs/c3-distribucion-20261006/estudio-distribucion-c3-m9.zip).

## Cambios y compatibilidad

Hay **79 piezas STL de montaje, siete muestras separadas y 138 pares de tornillo/tuerca** desde D1. Se conservan 56 piezas M8 byte a byte. Cambian los seis suelos, el puente central delantero, tres mástiles, cinco guías, cinco tapas y la campana; cuerpo y tapa del peine de tubos se sustituyen por distribuidor y tapa. Los dos peines de cables y los módulos inferiores se conservan. Las referencias de tubo, junta y tornillería del GLB no se imprimen.

Usar conjuntamente el suelo, puente, mástiles, guías, tapas, campana y distribuidor M9. Los tres cortes de vidrio M3 siguen siendo dos laterales de 349 × 120 mm y techo de 349 × 231 mm, de espesor candidato 3 mm; unión transparente pendiente. No mezclar componentes modificados M8/M9.

El cuerpo central del distribuidor mide 48 × 36 × 10 mm, comienza en [52,95,61] y tiene pies de anclaje fuera de esa caja. Su cámara común mide 10 × 22 × 7 mm. Cinco sockets nominales Ø4,6 reciben tubos Ø4/2; la entrada Ø6,8 recibe el tubo común Ø6/4. Pasos internos nominales Ø2,4 y Ø4,4. Son alojamientos con holgura, sin apriete axial ni racores seleccionados. La junta perimetral instalada de 1 mm es una referencia geométrica con material desconocido; no representa estanqueidad demostrada.

La campana cierra la antigua salida superior y abre una salida lateral centrada en Y=173, Z=77 hacia X positivo. El tubo T5 atraviesa una chimenea nominalmente aislada de su cámara húmeda, Ø5 interior y Ø10 exterior, centrada en [36,190], Z=72–82. La pared continua se comprueba geométricamente; aislamiento y fugas requieren prueba real.

Los tubos ascienden por X=36 y terminan en X=53, fuera de la reserva del coche que comienza en X=55. Puntas CAD: T1 [53,50,135], T2 [53,114,115], T3 [53,120,145], T4 [53,126,170], T5 [53,190,135]. Las tres puntas centrales se separan en Y; sus alturas sobre el suelo siguen en 25/55/80 mm. Las guías partidas Ø4,6 tienen tapas con llave de posición y holgura radial nominal de 0,3 mm para Ø4. Se verifica captura transversal, no retención axial del tubo ni resistencia de la llave.

## Longitudes de estudio

| Ruta | Diámetro exterior/interior · mm | Radio · mm | Longitud · mm |
| --- | --- | --- | --- |
| LED-1-1 | 2,4 / — | 8 | 324,4 |
| LED-1-2 | 2,4 / — | 8 | 362,2 |
| LED-2-1 | 2,4 / — | 8 | 432,5 |
| LED-2-2 | 2,4 / — | 8 | 470,4 |
| T1 | 4 / 2 | 8 | 153,3 |
| T2 | 4 / 2 | 8 | 81,1 |
| T3 | 4 / 2 | 8 | 111,1 |
| T4 | 4 / 2 | 8 | 136,1 |
| T5 | 4 / 2 | 8 | 319,8 |
| COMUN | 6 / 4 | 10 | 247,2 |

Longitudes de eje entre puntos de servicio, con arcos tangentes. Los sockets de los tubos incluyen sus extremos hasta el fondo nominal; los ramales LED excluyen interior de caja y terminaciones. **No usar como cortes definitivos**: faltan material real, racores, terminales, tolerancias, alivio de tracción y reservas de mantenimiento. El CSV mantiene `longitud_corte_mm` vacío.

Radios de diseño: luces 4/8/12 mm, ramales 6/8/10 mm y común 8/10/12 mm. Se estudian 30 escenarios: 24 construibles y seis rechazados sin reducir automáticamente el radio. Los radios de referencia son 8 mm para luces/ramales y 10 mm para común. Son hipótesis de diseño, sin especificación de fabricante.

## Montaje y mantenimiento comprobado

Se verifican las inserciones continuas de las 14 tuercas de fijaciones modificadas, los asientos nominales de cabeza/tuerca y cinco accesos a anclajes de guía con herramienta Ø6. El estado del receptor debe coincidir con `catalogo.json`: pieza en banco, contrapartes, tornillos y tubos retirados según cada operación. No se certifica acceso a todas las conexiones dentro del conjunto instalado.

Las cinco tapas de guía se elevan 15 mm cuando su guía ya está fuera del mástil y sin tubo ni tornillo. La llave de posición se comprueba separadamente para que el volumen de barrido no rellene artificialmente su alojamiento.

El distribuidor y su tapa bajan 20 mm cuando el suelo completo ya está separado de la base y en banco, los módulos inferiores están ausentes y se han retirado seis tubos y dos anclajes. Su tapa se eleva 15 mm con el distribuidor ya fuera del suelo, sin tubos ni tornillos de tapa, y la junta nominal colocada. Son siete operaciones locales comprobadas. **La desconexión inicial y extracción del suelo con todos los enlaces siguen sin validar**; no trasladar automáticamente las comprobaciones de mantenimiento sin enlaces M8 a M9.

## Evidencia y reproducción

También se han comprobado dos pasos de la campana —salida lateral y paso seco T5— y siete ventanas locales del circuito de aire, incluyendo los nuevos recorridos como obstáculos. Las sondas quedan libres en el modelo; estas ventanas no demuestran uniformidad ni presión disponible en las boquillas.

[Informe geométrico](../outputs/c3-distribucion-20261006/verificacion-montaje.json): mallas recargadas desde STL/GLB, sólidos cerrados de un cuerpo, tamaño máximo 180 mm, transformaciones y SHA-256; ningún solape reportado entre impresos, referencias físicas ni recorridos de referencia. Se mantienen las excepciones nominales tornillo/tuerca, sin rosca modelada. Las reservas cortas que representan el propio tubo/cable se excluyen de obstáculos duplicados. Se comprueban seis sondas interiores que conectan los puertos del distribuidor a su cámara común.

Las colisiones usan facetas y muestreo de curvas heredado de R1; umbral de solape 0,02 mm³, sin tolerancia de fabricación certificada. Las operaciones usan envolventes conservadoras particionadas cuya suma de volumen coincide con la pieza. No hay simulación de flexión, deformación de junta o pérdida de carga.

El visor funciona sin red, permite selección de diez rutas, vista del distribuidor y ocultación de tapas; pruebas en 390/768/1360 px. El ZIP verifica CRC y SHA-256 y se reconstruye tras eliminar su salida M9 extraída, comparando catálogo, 86 STL, GLB, informe, HTML, CSV, SVG y referencia aerodinámica byte a byte. Incluye las entradas M8 y catálogos de arranque requeridos por los módulos compartidos; los runtimes CAD y navegador se proporcionan aparte.

```sh
python cad/generar_distribucion_c3.py
python tests/distribucion_c3_test.py
python cad/preparar_distribucion_c3.py
node tests/distribucion_c3_visor_test.cjs
python cad/empaquetar_distribucion_c3.py
python tests/distribucion_c3_reproduccion_test.py
python cad/empaquetar_distribucion_c3.py
```

## Continuación

Para validar el reparto de niebla, comenzar con una boquilla y las demás salidas obturadas mediante conexiones de ensayo todavía por definir. Repetir con cada ramal y después con los cinco abiertos, registrando llegada, intensidad visible, goteo y despejado en vídeo. T2 mide 81,1 mm y T5 319,8 mm: no se presupone igual caudal con tubos de distinta longitud. Se conserva la hipótesis de transporte por aspiración; el distribuidor no añade una bomba ni válvulas para seleccionar zonas. La presión disponible, las pérdidas y el transporte de aerosol requieren medición antes de decidir si hay que ampliar interiores o incorporar regulación.

Seleccionar y modelar conexiones desmontables, sujeción axial y reservas para retirar módulos; resolver el mazo del ventilador Ø4 que sigue sin caber en los peines Ø3 y el interior eléctrico compacto. Adaptar después A8 a las puntas M9: [referencia independiente](../outputs/c3-distribucion-20261006/referencia-aerodinamica-m9.json). A8 conserva su geometría M6 y sus registros; no se renombran datos históricos ni se trasladan automáticamente resultados. E6 sigue en seco, sin nuevas pistas, firmware o habilitación eléctrica. Medir componentes, imprimir cupones y probar fugas/niebla cuando exista equipo.
