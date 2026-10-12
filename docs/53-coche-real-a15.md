# A15-C3 · Coche real sobre E1S1

12 de octubre de 2026. Estudio independiente sobre el circuito candidato **E1S1 de A13**. Calcula el mismo aire y las mismas trazas con el coche supuesto de A12–A14 y con la carrocería del Huracán Performante reconstruida de la malla que aportó el usuario. **M12/N4 y C3-E1 siguen vigentes**; fabricación sin liberar y niebla OFF. No selecciona diseño ni contiene piezas.

## Por qué

A12, A13 y A14 usan como coche ocho secciones rectangulares supuestas en A6, con cuatro cilindros, dos cajas por espejos y un alerón de caja. El 12 de octubre el usuario dejó en `Miniatura-Geometria/` una malla 3D del Huracán Performante y la nota de prensa de Lamborghini con su ficha técnica, y pidió lanzar un estudio con ese coche sobre E1S1, compararlo con el modelo anterior y utilizar el mejor.

## Los dos coches

| Coche | Qué es | Largo × ancho × alto a 1:18 (mm) | Volumen (cm³) |
| --- | --- | ---: | ---: |
| **SUPUESTO** | Secciones de A6 sobre las cotas del coche real divididas entre 18. | 250,3 × 124,2 × 64,7 | 860 |
| **MALLA** | Sólido cerrado que `cad/carroceria_huracan_malla.py` reconstruye de `huracan.obj`. | 250,9 × 123,5 × 61,7 | 972 |

La malla es un modelo de terceros del coche real, exportado de Roblox Studio, de autor y licencia desconocidos: 135 superficies abiertas en unidades de juego y giradas 1,4°. El módulo la alinea sobre sus propios neumáticos, la escala con un único factor al largo publicado (4506 mm) y la convierte por vóxeles de 0,4 mm de miniatura en un sólido cerrado: habitáculo y vano motor macizos; pasos de rueda, bajos y hueco bajo el alerón abiertos; cada rueda apoyada en una huella plana. Ancho, alto, batalla y vías no se fuerzan: se comparan con la ficha y un desvío mayor que el declarado rechaza la carrocería.

| Cota del coche real | Publicada (mm) | Malla (mm) | Diferencia |
| --- | ---: | ---: | ---: |
| Batalla | 2620 | 2616 | −0,15 % |
| Ancho con espejos | 2236 | 2224 | −0,5 % |
| Ancho sin espejos | 1924 | 1948 | +1,2 % |
| Alto | 1165 | 1120 | −3,8 % |
| Vía delantera / trasera | 1668 / 1620 | 1603 / 1613 | −3,9 % / −0,5 % |
| Diámetro de rueda delantera / trasera | 655 / 691 | 662 / 687 | +1,1 % / −0,6 % |
| Ancho de rueda delantera / trasera | 245 / 305 | 306 / 309 | +25 % / +1,4 % |

**No es una medición del coche ni de la miniatura Maisto 31391**, cuyas dimensiones siguen en `null`.

## Variantes

Dos soportes de A14, cada uno con los dos coches en la misma reserva:

| Id | Soporte de A14 | Coche |
| --- | --- | --- |
| **M12S** | M12: tres mástiles y cinco boquillas registrados. Es el control. | Supuesto |
| **M12R** | M12 | Malla |
| **CELDAS** | CELDA: agujas de Ø2 mm dentro de celdas abiertas del panal. | Supuesto |
| **CELDAR** | CELDA | Malla |

Con el coche supuesto, el dominio debe ser bit a bit el que A14 registró (y A13, para M12): la configuración declara sus huellas y la preparación falla si no coinciden. Salidas activas, añadidas, sondas, caudales N4 y lectura de trazas se toman de `data/peine-trazas-a14.json` sin cambios.

## Ejecución

```sh
python gtwind.py estado
python gtwind.py coche-real --navegador --reproducir
```

Usa la máquina `gtwind-cfd-a12` y OpenFOAM Foundation 14 de A12. La primera ejecución tarda unas tres horas y media: cuatro mallas, de dos en dos, y cuatro soluciones seguidas de 40 a 60 minutos con seis núcleos. El equipo no debe entrar en reposo mientras calcula. Mallas y soluciones se reutilizan sólo con huellas idénticas; una comprobación fallida produce `cribado-fallido-a15.zip`, nunca un paquete aprobado.

## Método

`cad/coche_real_a15.py` reutiliza sin modificarlos los módulos de A12, A13 y A14. Sólo añade una cosa, común a los cuatro casos: una **zona fina de 1,4 mm alrededor del coche** (X 47–316, Y 48–192, Z 90–168 mm). A13 y A14 dejaban ahí celdas de 2,8 mm, con las que la forma del coche real no se distingue. Las mallas pasan de 0,9 a 1,6–1,7 millones de celdas; por eso M12S y CELDAS no son numéricamente idénticos a A14-M12 y A14-CELDA.

Cada traza se lee como en A14. Para cada soporte se compara después la misma salida con uno y otro coche: clase, distancia entre los puntos por los que pasa a la altura del capó, del techo y de la cola, distancia mínima a la carrocería y tramo a menos de 10 mm de ella. Las estaciones de capó, techo y cola son las mismas para los dos coches. Una diferencia de presión o de retroceso se declara sólo si supera dos veces la oscilación de los campos guardados, como en A13.

## Entrega

`outputs/coche-real-a15-20261012/` contiene geometría comparada, casos con registros y series, último campo de cada variante, `comparacion.json`, `INFORME.md`, visor local sin red y paquete con fuentes y huellas. El [visor](../outputs/coche-real-a15-20261012/visor-coche-a15.html) dibuja en perfil y en planta las trazas de la variante elegida sobre su coche y, a trazos y en gris, el otro coche y sus trazas con el mismo soporte.

`--reproducir` extrae el paquete, comprueba las huellas, reconstruye la carrocería, las superficies y los diccionarios desde las fuentes empaquetadas, relee secciones y trazas y verifica el visor.

## Resultado del cribado

Las cuatro variantes cumplen los criterios de malla, balance y estabilidad. A 0,30 m/s equivalentes:

| Variante | Presión necesaria (Pa) | Retroceso junto al coche | Activas limpias | Añadidas limpias | Sondas que llegan a la cola |
| --- | ---: | ---: | ---: | ---: | ---: |
| M12S · mástiles, coche supuesto | 14,2 | 9,7 % | 0 de 5 | — | 5 de 6 |
| M12R · mástiles, Huracán de malla | 14,2 | 8,1 % | 0 de 5 | — | 6 de 6 |
| CELDAS · agujas, coche supuesto | 14,1 | 5,6 % | 5 de 5 | 9 de 9 | 5 de 6 |
| CELDAR · agujas, Huracán de malla | 14,1 | 4,5 % | 5 de 5 | 9 de 9 | 6 de 6 |

- **Las conclusiones de A14 no dependen del coche.** Con los mástiles de M12 ninguna traza activa es limpia con ninguno de los dos; con las agujas en el panal las catorce salidas son limpias, estables y llegan a la cola con los dos. El orden de los soportes se mantiene.
- **El circuito no nota el cambio.** La presión necesaria queda en 14,1–14,2 Pa; la diferencia entre coches está dentro de la oscilación.
- **El coche real deja menos aire en retroceso a su alrededor.** El retroceso medio junto al coche baja del 9,7 al 8,1 % con mástiles y del 5,6 al 4,5 % con agujas, por encima de la oscilación. Con el coche real las seis sondas de aire libre llegan a la cola; con el supuesto una se detenía contra su frontal en escalón.
- **Las trazas cambian de sitio, no de clase.** Con agujas, la misma traza pasa a la altura del techo a 5,2 mm de mediana de donde pasaba con el coche supuesto, 18 mm como máximo; sólo una sonda de 20 puntos cambia de clase, a mejor. Con mástiles el desplazamiento es mayor (14 mm de mediana, hasta 67), pero esas trazas ya eran inestables entre campos guardados y no se pueden atribuir al coche.
- **Dónde tocan la carrocería sí depende de la forma.** Con agujas, la salida T2 del plano medio (22 mm del suelo) recorre 176 mm a menos de 10 mm de la carrocería real, sobre morro, capó y parabrisas, frente a 100 mm en la supuesta; las sondas bajas de los flancos pasan de 156–202 mm a 208–266 mm pegadas al costado. Las salidas medias y altas pasan libres por encima del techo con los dos coches.

Las cifras exactas y los puntos uno por uno están en `INFORME.md` y `comparacion.json` de la entrega. Si este resumen y la entrega difieren, manda la entrega.

## Coche para los estudios nuevos

Se adopta la **carrocería de malla** como obstáculo de los estudios de aire nuevos (`coche_para_estudios_nuevos` en `data/proyecto-activo.json`): tiene la forma del coche que se va a montar, sus cotas quedan a menos del 4 % de la ficha del fabricante —salvo el ancho del neumático delantero— y decide por dónde rozan las trazas la carrocería, que es lo que se quiere ver. El coche supuesto sirvió para ordenar soportes y ese orden no cambia.

A12, A13 y A14 conservan el coche supuesto: sus entregas no se recalculan ni se reetiquetan. La carrocería de malla no convierte ningún resultado en validación física y debe corregirse con medidas de la miniatura cuando existan.

## Límites

Una sola malla, sin contraste. Con celdas de 1,4 mm junto al coche, el alerón, los espejos, los radios de las llantas y los 4–5 mm de bajos quedan resueltos con muy pocas celdas: se lee el efecto de la forma general, no el de esos detalles. Flujo con oscilación residual; turbulencia de un modelo RANS a un Reynolds bajo.

La malla del coche es de terceros, de autor y licencia desconocidos; va 45 mm reales más baja que la ficha y lleva delante neumáticos tan anchos como los traseros. El sólido engorda hasta 0,4 mm las piezas finas. La miniatura Maisto sigue sin medir y puede diferir del coche real en altura, vías, ruedas y detalle.

Las salidas añadidas no inyectan caudal. Sin aerosol, gotas, evaporación ni visibilidad: el estudio dice qué conclusiones dependen de la forma del coche, no predice la imagen. No sustituye a A12–A14 ni a un ensayo.

## Siguiente paso

Medir la miniatura —largo, ancho con y sin espejos, alto, altura libre y vías— y corregir con ello la carrocería. El avance de aire sigue siendo el de A14: CAD de las piezas de entrada de E1S1 con el peine dentro del panal, reparto de caudal para el número de salidas elegido y cálculo con contraste de mallas, ya con la carrocería de malla y una zona más fina en morro, alerón y bajos.
