# A15-C3 · Coche real sobre E1S1

Estado: **APROBADO**.

M12/N4 y E1 siguen vigentes. Fabricación sin liberar; niebla OFF. Diseño seleccionado: ninguno. La carrocería es una malla de terceros del coche real escalada al largo publicado: no es una medición de la miniatura.

Cribado comparativo sobre el circuito E1S1 de A13 a 0,3 m/s equivalentes, kOmegaSST, malla gruesa con zona fina de nivel 2 alrededor del coche y 800 iteraciones. Dos soportes de A14, cada uno con el coche supuesto y con el Huracán de malla; mismas salidas, caudales N4 y lectura de trazas. Sólo se interpretan diferencias.

## Los dos coches

| Coche | Qué es | Largo × ancho × alto (mm) | Volumen (cm³) | Caras |
|---|---|---:|---:|---:|
| SUPUESTO | supuesto | 250,3 × 124,2 × 64,72 | 860 | 864 |
| MALLA | Malla de terceros del coche real aportada por el usuario, escalada al largo publicado por el fabricante | 250,9 × 123,5 × 61,73 | 972 | 690254 |

Malla frente a la ficha del fabricante, sin forzar: ancho con espejos -0,5 %; ancho sin espejos +1,2 %; alto -3,8 %; batalla -0,1 %; via delantera -3,9 %; via trasera -0,5 %; diametro rueda delantera +1,1 %; diametro rueda trasera -0,6 %; ancho rueda delantera +24,8 %; ancho rueda trasera +1,4 %.

## Aire de la cámara

| Variante | Presión necesaria (Pa) | Retroceso a 30 / 40 / 52 mm | Retroceso junto al coche | Caudal por el tercio inferior |
|---|---:|---:|---:|---:|
| M12S · Mástiles M12 · coche supuesto | 14,2 ± 0,24 | 14 % / 26 % / 25 % | 9,7 % | 29 % |
| M12R · Mástiles M12 · Huracán de malla | 14,2 ± 0,2 | 14 % / 26 % / 25 % | 8,1 % | 26 % |
| CELDAS · Agujas en el panal · coche supuesto | 14,1 ± 0,17 | 17 % / 15 % / 14 % | 5,6 % | 28 % |
| CELDAR · Agujas en el panal · Huracán de malla | 14,1 ± 0,16 | 15 % / 14 % / 13 % | 4,5 % | 25 % |

## Trazas de las cinco salidas activas

| Variante | Puntos | Llegan a la cola | Retroceden | Limpias | Agitadas | Revueltas | Impactan | No llegan | Recorrido estable | Índice en el techo |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| M12S | 5 | 5 | 3 | 0 | 3 | 2 | 0 | 0 | 1 | 6,2 |
| M12R | 5 | 5 | 3 | 0 | 3 | 2 | 0 | 0 | 0 | 3,7 |
| CELDAS | 5 | 5 | 0 | 5 | 0 | 0 | 0 | 0 | 5 | 0,00029 |
| CELDAR | 5 | 5 | 0 | 5 | 0 | 0 | 0 | 0 | 5 | 0,0034 |

## Trazas de las salidas añadidas, sin chorro

| Variante | Puntos | Llegan a la cola | Retroceden | Limpias | Agitadas | Revueltas | Impactan | No llegan | Recorrido estable | Índice en el techo |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| M12S | — | — | — | — | — | — | — | — | — | — |
| M12R | — | — | — | — | — | — | — | — | — | — |
| CELDAS | 9 | 9 | 0 | 9 | 0 | 0 | 0 | 0 | 9 | 0,00024 |
| CELDAR | 9 | 9 | 0 | 9 | 0 | 0 | 0 | 0 | 9 | 0,0034 |

## Sondas de aire libre

| Variante | Puntos | Llegan a la cola | Retroceden | Limpias | Agitadas | Revueltas | Impactan | No llegan | Recorrido estable | Índice en el techo |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| M12S | 6 | 5 | 1 | 4 | 1 | 0 | 1 | 0 | 5 | 0,26 |
| M12R | 6 | 6 | 0 | 5 | 1 | 0 | 0 | 0 | 5 | 0,2 |
| CELDAS | 6 | 5 | 0 | 5 | 1 | 0 | 0 | 0 | 5 | 0,00033 |
| CELDAR | 6 | 6 | 0 | 6 | 0 | 0 | 0 | 0 | 6 | 0,00026 |

## Qué cambia al cambiar de coche

| Soporte | Presión (Pa): supuesto → malla | Retroceso junto al coche | Puntos que cambian de clase | Desplazamiento en el techo (mm): mediana / máximo | Más de 5 mm |
|---|---:|---:|---:|---:|---:|
| M12 | 14,2 → 14,2 (dentro de la oscilación) | 9,7 % → 8,1 % | 2 de 11 | 14 / 67 | 10 de 10 |
| CELDA | 14,1 → 14,1 (dentro de la oscilación) | 5,6 % → 4,5 % | 1 de 20 | 5,2 / 18 | 11 de 20 |

Orden de los soportes por trazas activas limpias: con el coche supuesto CELDA > M12; con el de malla CELDA > M12. El orden se mantiene.

## Punto por punto

### M12 · Mástiles M12 · coche supuesto frente a Mástiles M12 · Huracán de malla

| Punto | Tipo | Clase: supuesto → malla | Desplazamiento capó / techo / cola (mm) | Distancia mínima al coche (mm) | Junto al coche (mm) |
|---|---|---|---:|---:|---:|
| T1 | activa | revuelta → revuelta | 17 / 15 / 14 | 15 → 15 | 0 → 0 |
| T2 | activa | agitada → agitada | 38 / 36 / 62 | 1,8 → 3,6 | 16,5 → 33,5 |
| T3 | activa | agitada → agitada | 12 / 9,7 / 26 | 20 → 14 | 0 → 0 |
| T4 | activa | agitada → agitada | 59 / 67 / 57 | 6,6 → 25 | 32 → 0 |
| T5 | activa | revuelta → revuelta | 12 / 13 / 12 | 8,4 → 11 | 18 → 0 |
| S11 | sonda | impacta → agitada | 17 / — / — | 1,9 → 0,41 | 103 → 250 |
| S12 | sonda | limpia → limpia | 4,8 / 6,1 / 11 | 2,8 → 5,4 | 74 → 98 |
| S13 | sonda | limpia → limpia | 1,5 / 8 / 17 | 8,4 → 17 | 16 → 0 |
| S21 | sonda | limpia → limpia | 16 / 18 / 51 | 2 → 2,4 | 218 → 56 |
| S22 | sonda | agitada → limpia | 3,9 / 15 / 4,1 | 4,3 → 6,4 | 44 → 18 |
| S23 | sonda | limpia → limpia | 1,4 / 7 / 12 | 3,7 → 17 | 34 → 0 |

### CELDA · Agujas en el panal · coche supuesto frente a Agujas en el panal · Huracán de malla

| Punto | Tipo | Clase: supuesto → malla | Desplazamiento capó / techo / cola (mm) | Distancia mínima al coche (mm) | Junto al coche (mm) |
|---|---|---|---:|---:|---:|
| T1 | activa | limpia → limpia | 0,56 / 4,9 / 5,3 | 22 → 19 | 0 → 0 |
| T2 | activa | limpia → limpia | 11 / 5,1 / 11 | 3,7 → 4,9 | 100 → 176 |
| T3 | activa | limpia → limpia | 5,3 / 6 / 11 | 19 → 15 | 0 → 0 |
| T4 | activa | limpia → limpia | 1,5 / 2,9 / 3,6 | 25 → 25 | 0 → 0 |
| T5 | activa | limpia → limpia | 0,42 / 4,8 / 5 | 21 → 9 | 0 → 10 |
| C13 | anadida | limpia → limpia | 7,1 / 9,7 / 7,1 | 5,5 → 2,2 | 264 → 264 |
| C32 | anadida | limpia → limpia | 17 / 6,6 / 9,2 | 4,6 → 9,1 | 40 → 26 |
| C41 | anadida | limpia → limpia | 8,6 / 7,7 / 12 | 13 → 12 | 0 → 0 |
| C60 | anadida | limpia → limpia | 4,5 / 4,1 / 6,6 | 20 → 18 | 0 → 0 |
| C89 | anadida | limpia → limpia | 0,55 / 2,5 / 2,5 | 27 → 28 | 0 → 0 |
| I22 | anadida | limpia → limpia | 0,43 / 3,7 / 3,6 | 18 → 18 | 0 → 0 |
| I60 | anadida | limpia → limpia | 0,31 / 5,2 / 5,1 | 24 → 24 | 0 → 0 |
| D22 | anadida | limpia → limpia | 0,68 / 4,3 / 3,6 | 17 → 13 | 0 → 0 |
| D60 | anadida | limpia → limpia | 0,39 / 5,9 / 4,6 | 13 → 17 | 0 → 0 |
| S11 | sonda | limpia → limpia | 12 / 17 / — | 0,33 → 0,93 | 156 → 208 |
| S12 | sonda | limpia → limpia | 3,3 / 7,1 / 12 | 3,5 → 11 | 34 → 0 |
| S13 | sonda | limpia → limpia | 0,65 / 4,3 / 7,8 | 17 → 25 | 0 → 0 |
| S21 | sonda | agitada → limpia | 14 / 18 / 23 | 0,31 → 0,23 | 202 → 266 |
| S22 | sonda | limpia → limpia | 3,5 / 7,1 / 12 | 4,4 → 9,3 | 34 → 6 |
| S23 | sonda | limpia → limpia | 0,44 / 4,8 / 8,1 | 15 → 23 | 0 → 0 |

Desplazamiento: distancia entre los puntos por los que pasa la misma traza con uno y otro coche, a la altura del capó, del techo y de la cola. Clases e índice, como en A14: ayudas de lectura con umbrales supuestos.

## Alcance

Una sola malla, sin contraste, con celdas de 1,4 mm junto al coche: alerón, espejos, radios y los 4–5 mm de bajos quedan resueltos con muy pocas celdas. Flujo con oscilación residual; turbulencia modelada por RANS a un Reynolds bajo. La carrocería procede de una malla de terceros de autor y licencia desconocidos, 45 mm reales más baja que la ficha y con neumáticos delanteros tan anchos como los traseros; la miniatura Maisto sigue sin medir. Sin aerosol, gotas ni visibilidad: el estudio dice qué conclusiones dependen de la forma del coche, no predice la imagen. No sustituye a A12–A14 ni a un ensayo.
