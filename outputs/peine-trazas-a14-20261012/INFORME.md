# A14-C3 · Peine de trazas sobre E1S1

Estado: **APROBADO**.

M12/N4 y E1 siguen vigentes. Fabricación sin liberar; niebla OFF. Diseño seleccionado: ninguno. Los soportes son volúmenes candidatos: no hay piezas diseñadas, tubos ni encaje comprobado.

Cribado comparativo sobre el circuito E1S1 de A13 a 0,3 m/s equivalentes, coche supuesto HISTORICA, kOmegaSST, malla gruesa con zona fina común hasta el coche y 800 iteraciones. Cinco salidas activas con los caudales N4; las añadidas se leen sin chorro. Sólo se interpretan diferencias entre variantes.

## Aire donde nacen las trazas

| Variante | Sección ocupada | Retroceso a 30 / 40 / 52 mm | Retroceso junto al coche | Presión necesaria (Pa) |
|---|---:|---:|---:|---:|
| M12 · Mástiles M12 | 27 % | 14 % / 26 % / 25 % | 8,6 % | 14 ± 0,13 |
| FINO · Peine exento fino | 4,0 % | 17 % / 15 % / 14 % | 5,2 % | 13,9 ± 0,13 |
| PANAL · Peine integrado en el panal | 4,8 % | 16 % / 16 % / 14 % | 5,3 % | 14 ± 0,2 |
| CELDA · Agujas dentro del panal | 0,4 % | 16 % / 15 % / 14 % | 5,1 % | 13,9 ± 0,19 |

Sección ocupada: parte de la sección de cámara que tapan soportes y salidas en su tramo más cerrado entre el panal y el coche, medida en CAD sin coche. Retroceso: fracción del área con velocidad contraria.

## Trazas de las cinco salidas activas

| Variante | Puntos | Llegan a la cola | Retroceden | Limpias | Agitadas | Revueltas | Impactan | No llegan | Recorrido estable | Velocidad inicial | Índice en el techo |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| M12 | 5 | 5 | 5 | 0 | 4 | 1 | 0 | 0 | 0 | 11 % | 2,7 |
| FINO | 5 | 5 | 0 | 5 | 0 | 0 | 0 | 0 | 5 | 60 % | 0,00012 |
| PANAL | 5 | 5 | 2 | 3 | 2 | 0 | 0 | 0 | 4 | 39 % | 0,013 |
| CELDA | 5 | 5 | 0 | 5 | 0 | 0 | 0 | 0 | 5 | 57 % | 0,00018 |

## Trazas de las salidas añadidas, sin chorro

| Variante | Puntos | Llegan a la cola | Retroceden | Limpias | Agitadas | Revueltas | Impactan | No llegan | Recorrido estable | Velocidad inicial | Índice en el techo |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| M12 | — | — | — | — | — | — | — | — | — | — | — |
| FINO | 9 | 6 | 3 | 6 | 0 | 0 | 0 | 3 | 9 | 31 % | 0,00021 |
| PANAL | 9 | 9 | 3 | 6 | 3 | 0 | 0 | 0 | 7 | 17 % | 0,0027 |
| CELDA | 9 | 9 | 0 | 9 | 0 | 0 | 0 | 0 | 9 | 99 % | 0,00014 |

## Sondas de aire libre, lejos de cualquier soporte

| Variante | Puntos | Llegan a la cola | Retroceden | Limpias | Agitadas | Revueltas | Impactan | No llegan | Recorrido estable | Velocidad inicial | Índice en el techo |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| M12 | 6 | 5 | 0 | 4 | 1 | 0 | 1 | 0 | 5 | 222 % | 0,17 |
| FINO | 6 | 4 | 0 | 4 | 0 | 0 | 2 | 0 | 6 | 138 % | 0,00027 |
| PANAL | 6 | 4 | 0 | 4 | 0 | 0 | 2 | 0 | 6 | 146 % | 0,00067 |
| CELDA | 6 | 4 | 1 | 4 | 1 | 0 | 1 | 0 | 5 | 150 % | 0,00017 |

Cada traza es el recorrido del campo medio calculado desde 1 mm por delante de su salida. Velocidad inicial: media en los primeros 20 mm respecto a la equivalente. Índice de dispersión: viscosidad turbulenta modelada acumulada sobre el tiempo de recorrido, dividida por la de un recorrido recto a la velocidad equivalente en aire sin perturbar: vale 1 ahí y baja en aire más rápido. Recorrido estable: coincide en los tres campos guardados dentro de 5 mm a la altura del techo. Limpia: índice hasta 2, sin retroceso y con recorrido estable. Revuelta: índice desde 10. Agitada: el resto de las que llegan al techo. Impacta: termina sobre la carrocería, como una línea de remanso. Son ayudas de lectura con umbrales supuestos, no criterios.

## Salida por salida

### M12 · Mástiles M12

| Punto | Tipo | Y; Z (mm) | Velocidad inicial | Alcance X (mm) | Índice capó / techo / cola | Junto al coche (mm) | Clase | Estable |
|---|---|---:|---:|---:|---:|---:|---|---|
| T1 | activa | 50; 135 | -4,7 % | 388 | 5,4 / 5,2 / 4,6 | 0 | agitada | no |
| T2 | activa | 110; 115 | 66 % | 399 | 2,3 / 2,7 / 1,8 | 16,5 | agitada | no |
| T3 | activa | 120; 145 | 20 % | 400 | 1,2 / 1,1 / 0,79 | 0 | agitada | no |
| T4 | activa | 129,5; 170 | 11 % | 374 | 1,4 / 1,7 / 1,5 | 0 | agitada | no |
| T5 | activa | 190; 135 | -0,4 % | 374 | 19 / 16 / 11 | 0 | revuelta | no |
| S11 | sonda | 85; 115 | 176 % | 132 | 0,000031 / — / — | 80 | impacta | sí |
| S12 | sonda | 85; 145 | 229 % | 398 | 0,062 / 0,11 / 0,22 | 98 | limpia | sí |
| S13 | sonda | 85; 170 | 217 % | 394 | 0,0079 / 0,082 / 0,2 | 0 | limpia | sí |
| S21 | sonda | 155; 115 | 177 % | 400 | 0,0083 / 0,17 / 0,6 | 198 | agitada | no |
| S22 | sonda | 155; 145 | 253 % | 387 | 0,3 / 0,69 / 1,3 | 80 | limpia | sí |
| S23 | sonda | 155; 170 | 227 % | 376 | 0,35 / 0,97 / 1,2 | 30 | limpia | sí |

### FINO · Peine exento fino

| Punto | Tipo | Y; Z (mm) | Velocidad inicial | Alcance X (mm) | Índice capó / techo / cola | Junto al coche (mm) | Clase | Estable |
|---|---|---:|---:|---:|---:|---:|---|---|
| T1 | activa | 50; 135 | 82 % | 389 | 0,00015 / 0,00012 / 0,00017 | 0 | limpia | sí |
| T2 | activa | 120; 115 | 51 % | 399 | 0,00018 / 0,00012 / 0,000089 | 47,6 | limpia | sí |
| T3 | activa | 120; 145 | 60 % | 374 | 0,00028 / 0,00026 / 0,0008 | 0 | limpia | sí |
| T4 | activa | 120; 170 | 58 % | 375 | 0,0039 / 0,0039 / 0,0031 | 0 | limpia | sí |
| T5 | activa | 190; 135 | 87 % | 399 | 0,00014 / 0,00012 / 0,00049 | 0 | limpia | sí |
| C15 | anadida | 120; 105 | -4,8 % | 51 | — / — / — | 6,49 | no llega | sí |
| C35 | anadida | 120; 125 | 11 % | 399 | 0,00024 / 0,00021 / 0,00054 | 0 | limpia | sí |
| C45 | anadida | 120; 135 | 20 % | 398 | 0,00026 / 0,00022 / 0,00053 | 0 | limpia | sí |
| C65 | anadida | 120; 155 | 4,6 % | 77,8 | — / — / — | 0 | no llega | sí |
| C92 | anadida | 120; 182 | 31 % | 76,9 | — / — / — | 0 | no llega | sí |
| I25 | anadida | 50; 115 | 66 % | 373 | 0,000079 / 0,000078 / 0,000088 | 0 | limpia | sí |
| I62 | anadida | 50; 152 | 58 % | 393 | 0,00009 / 0,0002 / 0,0036 | 0 | limpia | sí |
| D25 | anadida | 190; 115 | 71 % | 375 | 0,000081 / 0,000095 / 0,00032 | 0 | limpia | sí |
| D62 | anadida | 190; 152 | 61 % | 393 | 0,000089 / 0,00049 / 0,0075 | 0 | limpia | sí |
| S11 | sonda | 85; 115 | 105 % | 139 | 0,000078 / — / — | 94,5 | impacta | sí |
| S12 | sonda | 85; 145 | 140 % | 390 | 0,00017 / 0,00015 / 0,00015 | 38 | limpia | sí |
| S13 | sonda | 85; 170 | 135 % | 374 | 0,00018 / 0,00069 / 0,0044 | 0 | limpia | sí |
| S21 | sonda | 155; 115 | 110 % | 136 | 0,000094 / — / — | 91,9 | impacta | sí |
| S22 | sonda | 155; 145 | 160 % | 399 | 0,0002 / 0,00017 / 0,00014 | 38 | limpia | sí |
| S23 | sonda | 155; 170 | 145 % | 394 | 0,0002 / 0,00038 / 0,002 | 0 | limpia | sí |

### PANAL · Peine integrado en el panal

| Punto | Tipo | Y; Z (mm) | Velocidad inicial | Alcance X (mm) | Índice capó / techo / cola | Junto al coche (mm) | Clase | Estable |
|---|---|---:|---:|---:|---:|---:|---|---|
| T1 | activa | 50; 135 | 66 % | 389 | 0,00016 / 0,00014 / 0,00044 | 0 | limpia | sí |
| T2 | activa | 120; 115 | 16 % | 375 | 0,0037 / 0,013 / 0,019 | 0 | limpia | sí |
| T3 | activa | 120; 145 | 19 % | 385 | 7 / 5,1 / 3,2 | 0 | agitada | sí |
| T4 | activa | 120; 170 | 39 % | 399 | 3,9 / 5,1 / 3,2 | 0 | agitada | no |
| T5 | activa | 190; 135 | 63 % | 389 | 0,00016 / 0,00019 / 0,0018 | 0 | limpia | sí |
| C15 | anadida | 120; 105 | -1,1 % | 362 | 0,13 / 0,072 / 0,038 | 17,8 | agitada | sí |
| C35 | anadida | 120; 125 | -6,6 % | 375 | 0,0024 / 0,0027 / 0,01 | 0 | limpia | sí |
| C45 | anadida | 120; 135 | 3,8 % | 399 | 0,0049 / 0,0036 / 0,022 | 0 | limpia | sí |
| C65 | anadida | 120; 155 | 3,2 % | 374 | 7,6 / 4,9 / 3,1 | 0 | agitada | no |
| C92 | anadida | 120; 182 | 17 % | 385 | 8,7 / 8,2 / 4,9 | 0 | agitada | no |
| I25 | anadida | 50; 115 | 39 % | 374 | 0,00013 / 0,00013 / 0,00026 | 0 | limpia | sí |
| I62 | anadida | 50; 152 | 38 % | 399 | 0,00014 / 0,00021 / 0,0043 | 0 | limpia | sí |
| D25 | anadida | 190; 115 | 45 % | 374 | 0,00011 / 0,00013 / 0,00053 | 0 | limpia | sí |
| D62 | anadida | 190; 152 | 35 % | 400 | 0,00014 / 0,00058 / 0,012 | 0 | limpia | sí |
| S11 | sonda | 85; 115 | 115 % | 147 | 0,00011 / — / — | 108 | impacta | sí |
| S12 | sonda | 85; 145 | 151 % | 390 | 0,00016 / 0,00015 / 0,0002 | 36 | limpia | sí |
| S13 | sonda | 85; 170 | 127 % | 374 | 0,00018 / 0,0012 / 0,0082 | 0 | limpia | sí |
| S21 | sonda | 155; 115 | 141 % | 137 | 0,00013 / — / — | 96 | impacta | sí |
| S22 | sonda | 155; 145 | 187 % | 399 | 0,0002 / 0,00017 / 0,00024 | 36 | limpia | sí |
| S23 | sonda | 155; 170 | 151 % | 395 | 0,00022 / 0,0016 / 0,0089 | 0 | limpia | sí |

### CELDA · Agujas dentro del panal

| Punto | Tipo | Y; Z (mm) | Velocidad inicial | Alcance X (mm) | Índice capó / techo / cola | Junto al coche (mm) | Clase | Estable |
|---|---|---:|---:|---:|---:|---:|---|---|
| T1 | activa | 52,75; 131,4 | 80 % | 388 | 0,00018 / 0,00016 / 0,0002 | 0 | limpia | sí |
| T2 | activa | 119,5; 112,5 | 32 % | 399 | 0,0007 / 0,00043 / 0,00036 | 112 | limpia | sí |
| T3 | activa | 119,5; 140,9 | 57 % | 399 | 0,00017 / 0,00015 / 0,0017 | 0 | limpia | sí |
| T4 | activa | 119,5; 169,2 | 56 % | 399 | 0,00039 / 0,0064 / 0,013 | 0 | limpia | sí |
| T5 | activa | 186,2; 131,4 | 76 % | 388 | 0,00019 / 0,00018 / 0,00059 | 0 | limpia | sí |
| C13 | anadida | 119,5; 103 | 99 % | 399 | 0,000017 / 0,000015 / 0,000011 | 264 | limpia | sí |
| C32 | anadida | 119,5; 121,9 | 78 % | 387 | 0,000089 / 0,000079 / 0,00014 | 38 | limpia | sí |
| C41 | anadida | 119,5; 131,4 | 99 % | 375 | 0,000082 / 0,000083 / 0,00055 | 0 | limpia | sí |
| C60 | anadida | 119,5; 150,3 | 96 % | 399 | 0,000099 / 0,00016 / 0,0026 | 0 | limpia | sí |
| C89 | anadida | 119,5; 178,7 | 94 % | 399 | 0,01 / 0,027 / 0,027 | 0 | limpia | sí |
| I22 | anadida | 52,75; 112,5 | 127 % | 386 | 0,00014 / 0,00013 / 0,00013 | 0 | limpia | sí |
| I60 | anadida | 52,75; 150,3 | 133 % | 392 | 0,00016 / 0,00016 / 0,00064 | 0 | limpia | sí |
| D22 | anadida | 186,2; 112,5 | 126 % | 399 | 0,00015 / 0,00014 / 0,00023 | 0 | limpia | sí |
| D60 | anadida | 186,2; 150,3 | 130 % | 391 | 0,00017 / 0,00018 / 0,0013 | 0 | limpia | sí |
| S11 | sonda | 85; 115 | 132 % | 148 | 0,0001 / — / — | 110 | impacta | sí |
| S12 | sonda | 85; 145 | 154 % | 390 | 0,00015 / 0,00014 / 0,00013 | 38 | limpia | sí |
| S13 | sonda | 85; 170 | 111 % | 399 | 0,00015 / 0,0003 / 0,0017 | 0 | limpia | sí |
| S21 | sonda | 155; 115 | 172 % | 284 | 0,00014 / 0,000092 / — | 329 | agitada | no |
| S22 | sonda | 155; 145 | 192 % | 398 | 0,00019 / 0,00017 / 0,00012 | 38 | limpia | sí |
| S23 | sonda | 155; 170 | 145 % | 394 | 0,00017 / 0,0002 / 0,00086 | 0 | limpia | sí |

## Qué cambiaría en el montaje

- **FINO · Peine exento fino:** retira 18 piezas M12 y 32 herrajes; añade 3 volúmenes de soporte; 14 salidas evaluadas, 9 de ellas añadidas.
- **PANAL · Peine integrado en el panal:** retira 18 piezas M12 y 32 herrajes; añade 5 volúmenes de soporte; 14 salidas evaluadas, 9 de ellas añadidas.
- **CELDA · Agujas dentro del panal:** retira 18 piezas M12 y 32 herrajes; añade 0 volúmenes de soporte y abre 11 celdas en el panal; 14 salidas evaluadas, 9 de ellas añadidas.

Retirar una pieza en el cálculo no es rediseñarla: tubos, distribuidor, reparto de caudal entre salidas, impresión y mantenimiento siguen sin resolver. Las piezas de E1S1 que A13 listó se mantienen.

## Alcance

Una sola malla, sin contraste; flujo con oscilación residual; turbulencia modelada por RANS a un Reynolds bajo, con intensidad de entrada supuesta; coche de forma supuesta y miniatura sin medir; ventilador sin palas ni curva. Las salidas añadidas no inyectan caudal y el caudal de niebla disponible es desconocido. Sin aerosol, gotas, evaporación ni visibilidad: el estudio ordena variantes, no predice la imagen. No sustituye a A12/A13 ni a un ensayo.

## Siguiente paso propuesto

Elegir soporte y reparto de salidas. Después: CAD de las piezas de E1S1 y del peine con encaje, servicios y mantenimiento, recálculo del reparto de caudal con el número de salidas elegido y repetición del cálculo con contraste de mallas antes de proponer una revisión de montaje.
