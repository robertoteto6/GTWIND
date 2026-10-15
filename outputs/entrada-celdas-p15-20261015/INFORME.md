# C3-P15 · Entrada E1S1 con agujas CELDA

Informe generado por `cad/entrada_celdas_p15.py`. Candidato digital: M12/N4 y E1 siguen vigentes; fabricación sin liberar, niebla OFF.

## Agujas

| Ramal | Cartucho | Punta (mm) | A14 (mm) | Desviación | Aguja | Taladro |
| --- | --- | --- | --- | ---: | ---: | ---: |
| T1 | cartucho_lateral_1 | 27,00, 52,30, 132,05 | 27,00, 52,75, 131,40 | 0,79 mm | 19,5 mm | Ø2,05 × 37,0 mm |
| T2 | cartucho_central | 27,00, 119,10, 113,15 | 27,00, 119,45, 112,50 | 0,74 mm | 19,5 mm | Ø1,80 × 18,1 mm |
| T3 | cartucho_central | 27,00, 119,10, 141,50 | 27,00, 119,45, 140,90 | 0,69 mm | 12,8 mm | Ø2,15 × 46,5 mm |
| T4 | cartucho_central | 27,00, 119,10, 169,85 | 27,00, 119,45, 169,20 | 0,74 mm | 6,0 mm | Ø2,35 × 74,8 mm |
| T5 | cartucho_lateral_2 | 27,00, 187,70, 132,05 | 27,00, 186,15, 131,40 | 1,68 mm | 19,5 mm | Ø2,40 × 37,0 mm |

## Panal

- Celdas regulares abiertas: 194; mínima sección abierta 15420 mm² de 22880 mm² de ventana: el 96,5 % de la sección abierta de las 220 celdas de E1.
- Dentro de la cámara sólo asoman las cinco agujas: 24,5 mm².

| X (mm) | Abierta (mm²) | Fracción |
| ---: | ---: | ---: |
| 1,5 | 15504 | 67,8 % |
| 8,0 | 15639 | 68,3 % |
| 12,0 | 15427 | 67,4 % |
| 16,0 | 15441 | 67,5 % |
| 20,5 | 15603 | 68,2 % |
| 24,5 | 15420 | 67,4 % |

## Reparto de caudal seco

Caudal objetivo por salida: 0,0565 L/min (0,30 m/s en Ø2 mm).

| Ramal | Tubo P15 (mm) | Tubo M12 (mm) | Taladro (mm) | Caudal K2 (L/min) |
| --- | ---: | ---: | ---: | ---: |
| T1 | 90,7 | 62,6 | 2,05 | 0,0580 |
| T2 | 183,3 | 179,8 | 1,80 | 0,0580 |
| T3 | 212,5 | 241,8 | 2,15 | 0,0565 |
| T4 | 241,8 | 298,3 | 2,35 | 0,0568 |
| T5 | 359,9 | 351,2 | 2,40 | 0,0572 |

| Pérdidas | Presión en la fuente P15 (Pa) | M12 (Pa) | Reparto máx/mín P15 | M12 |
| --- | ---: | ---: | ---: | ---: |
| sin_locales | 7,05 | 6,16 | 1,029 | 1,009 |
| K2 | 7,61 | 6,61 | 1,025 | 1,009 |
| K8 | 9,30 | 7,97 | 1,020 | 1,010 |

Con ±0,1 mm independientes en los cinco taladros (243 casos) el peor reparto es 1,187.

## Comprobaciones

- 9 piezas impresas candidatas exportadas y recargadas; 13 referencias (agujas, tornillos y tuercas).
- Encaje: 3862 pares sin interferencia con el montaje M12 restante, cables incluidos.
- 194 celdas con sonda y testigo; 5 conductos continuos de espiga a punta.
- 8 tuercas con trayectoria y alojamiento; 5 tubos sin choques, con curvas de 8 mm.
- 5 retiradas: dos tapas y tres cartuchos, con vidrio y cubierta presentes.
- Suelo: suelo_camara_1_1 1661 mm³ retirados y 669 mm³ añadidos; suelo_camara_1_2 1661 mm³ retirados y 671 mm³ añadidos.

Sin impresión, montaje, medidas ni ensayos. Las agujas, los tubos y los herrajes son referencias supuestas.
