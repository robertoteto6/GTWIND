# Entrada E1S1 con agujas CELDA: candidato C3-P15

15 de octubre de 2026. El usuario eligió desarrollar la variante **CELDA** de [A14](52-peine-de-trazas-a14.md): cada salida de humo es una aguja dentro de una celda del panal frontal del circuito E1S1, sin ningún soporte en la cámara. P15 la lleva a piezas: el extremo de entrada con el panal a todo su fondo, tres cartuchos extraíbles que llevan las cinco agujas, los tubos desde el distribuidor y el suelo delantero que los deja pasar. **M12/N4 y C3-E1 siguen vigentes.** P15 es un candidato: nada está impreso, comprado ni ensayado, y la miniatura sigue sin medir. Fabricación no liberada; niebla OFF.

[Vista desde la cámara](../outputs/entrada-celdas-p15-20261015/vista-frontal.svg) · [Cartucho central en corte](../outputs/entrada-celdas-p15-20261015/cartucho-central.svg) · [Tubos en planta](../outputs/entrada-celdas-p15-20261015/tubos-planta.svg) · [Informe con las medidas](../outputs/entrada-celdas-p15-20261015/INFORME.md)

## Qué cambia respecto a M12

| M12 | P15 |
| --- | --- |
| Pared frontal cerrada, colector de 10 mm y panal de 12 mm alimentado desde abajo por dos conductos de subida | El aire entra de frente por un panal de 24 mm, todo el fondo del extremo, en la ventana de 208 × 110 mm de E1 (A13) |
| Panal de 2 × 10 columnas con un nervio central de 7,1 mm | 21 columnas simétricas respecto al plano medio, con las celdas y el paso de M12 (8,7 × 8,35 mm cada 9,8 × 9,45 mm) |
| Tres mástiles con cinco boquillas, 20 mm por detrás del panal | Tres columnas del panal son ranuras con un cartucho; cada aguja asoma 2 mm a la cámara desde su celda, donde A14 situaba las salidas |
| Cuatro tornillos de las tapas en orejetas del colector | Los mismos cuatro tornillos, cada uno en una celda superior que queda maciza; la tuerca entra por delante como en M12 |
| Subida del suelo de 18 mm; pasos de tubo y tornillos de los mástiles en el suelo | Subida de 22 mm para que suban tres tubos juntos; los cinco pasos de tubo, los tres taladros de D1 en X = 32 mm y los seis tornillos de los mástiles se cierran |

Piezas impresas candidatas: las dos mitades del extremo (`entrada_frontal_1/2`), sus tapas (`tapa_frontal_1/2`), los tres cartuchos y las dos losas delanteras del suelo (`suelo_camara_1_1/1_2`): nueve. Se retiran de M12 las dos mitades del plenum, sus tapas, los dos conductos de subida, las dos losas delanteras, los tres mástiles, las cinco guías con sus tapas y las cinco boquillas, con sus herrajes y las reservas de recorrido de los tubos viejos. El exterior sigue siendo de 400 × 240 × 210 mm y en la cámara sólo entran las puntas de las agujas: 24,5 mm² de sección.

## Las decisiones de diseño

**Cartuchos.** Cada columna de agujas es una ranura de 9 mm a todo el alto del panal, abierta por arriba. En ella entra un cartucho de 8,7 mm: una lámina de 4 mm que hace de pared de la columna, con aletas en los mismos planos que las paredes del panal. La celda que queda junto a la lámina mide 4,7 × 8,35 mm, como la columna de 4,9 mm de A14. El cartucho central lleva T2, T3 y T4; los laterales, uno cada uno, T1 y T5, con la lámina hacia fuera para que las dos salidas queden simétricas. Entre la ranura y la celda vecina quedan 0,95 mm de pared.

**Agujas.** Cada aguja es un tubo comercial de acero inoxidable de 2,5 × 0,25 mm cortado a medida y pegado en su casquillo, sin soldar. El interior de 2 mm conserva la boca de N4 y A14: el mismo caudal sale a la misma velocidad. La aguja va en la esquina entre la lámina y la aleta, que es donde la situaba A14, y su punta queda en X = 27 mm. Las cinco puntas quedan a 1,7 mm o menos de las de A14.

**Conductos.** Bajo cada cartucho hay una espiga de Ø4,4 como la de las boquillas M12, donde entra el tubo de silicona de 4 × 6 mm. Desde ella, un tramo corto en el pie del cartucho lleva el aire a un taladro vertical dentro de la lámina, que sube hasta la fila de su aguja y gira hacia el casquillo. El taladro es el restrictor de equilibrado, como la cola de las boquillas M12: su diámetro sale del cálculo y va de Ø1,8 a Ø2,4 mm, con 0,8 mm de pared como mínimo.

**Extracción.** Para limpiar o cambiar una aguja se quitan la tapa del extremo y la junta, se sueltan los tubos de sus espigas desde la toma frontal de la base y el cartucho sale hacia arriba: sube 9 mm hasta que las espigas dejan la placa inferior, avanza 2 mm para que las puntas de las agujas libren el borde del vidrio del techo y sale. El vidrio y la cubierta no se mueven.

**Toma de servicio.** La toma frontal de la base, que en M12 alimentaba la subida, queda libre. Por ella se llega a las espigas. Se comprueba que no hay piezas en el camino; el acceso de la mano es un supuesto.

**Suelo.** Tres tubos de Ø6 mm no caben juntos en la subida de 18 mm de M12. Igual que [P13](58-correcciones-estructurales-c3-p13.md), P15 no edita la configuración de P9: aplica parches a una copia y reconstruye con el código de P9 las dos losas delanteras, que son las únicas que cambian. La subida pasa a X = 2–24 mm. Como la base queda abierta por la toma, se cierran los agujeros de la losa que ya no sirven y comunicarían la cámara con ella.

**Tubos.** Salen de las mismas salidas del distribuidor M12, en capas de altura distintas para no cruzarse, con curvas de 8 mm. Los tres de la columna central suben juntos a 6,75 mm de paso; ninguno toca la placa de unión de la base ni los cables.

## Reparto de caudal

Con la red de aire seco de N3/N4 —mismas pérdidas supuestas, mismo caudal objetivo de 0,30 m/s en cada boca de Ø2 mm—, los taladros que igualan las cinco salidas son:

| Ramal | Tubo P15 | Tubo M12 | Taladro |
| --- | ---: | ---: | ---: |
| T1 | 90,7 mm | 62,6 mm | Ø2,05 mm |
| T2 | 183,3 mm | 179,8 mm | Ø1,80 mm |
| T3 | 212,5 mm | 241,8 mm | Ø2,15 mm |
| T4 | 241,8 mm | 298,3 mm | Ø2,35 mm |
| T5 | 359,9 mm | 351,2 mm | Ø2,40 mm |

Con pérdidas locales K2 la fuente necesita 7,6 Pa (6,6 Pa en M12) y el caudal mayor supera al menor un 2,5 % (0,9 % en M12). Con un error independiente de ±0,1 mm en cada taladro, el peor de los 243 casos llega al 18,7 %. Las cifras de los tres juegos de pérdidas están en el [informe](../outputs/entrada-celdas-p15-20261015/INFORME.md).

## Qué comprueba el flujo

- **Exportación.** Cada pieza impresa tiene STEP, que se recarga como un único sólido válido con el mismo volumen y límites, y STL cerrado. Agujas, tornillos y tuercas se exportan igual, como referencias.
- **Encaje.** Las piezas nuevas, agujas, tornillos y tuercas contra todo lo que queda de M12 cerca del extremo, vidrio, juntas, coche y cables incluidos: 3862 pares sin interferencia. Los únicos contactos previstos son cada aguja en su casquillo y cada tornillo y tuerca en su fijación.
- **Panal.** Cada una de las 194 celdas regulares admite una sonda 0,1 mm menor por lado a todo el fondo, y un testigo 0,1 mm mayor encuentra pared. La sección abierta mínima, medida en seis cortes, es de 15 420 mm²: el 96,5 % de la de las 220 celdas de E1.
- **Paredes.** 0,8 mm como mínimo: entre celdas, entre ranura y celda (con testigos de material a lo largo de cada ranura), en espigas, pies y casquillos, y alrededor de cada taladro, donde una envolvente de 0,8 mm tiene que quedar dentro del cartucho.
- **Conductos.** Una sonda de Ø0,8 mm recorre cada conducto desde la boca de la espiga hasta más allá de la punta de la aguja sin tocar material.
- **Tuercas.** Las ocho tuercas del extremo (cuatro de las tapas y cuatro del suelo) entran por su ranura y tienen material alrededor; una tuerca que cayera en una celda abierta se rechaza.
- **Tubos.** Ninguno toca otra pieza, otro tubo ni un cable con 0,25 mm de margen; cada uno cubre su espiga y conserva sus curvas.
- **Mantenimiento.** Las dos tapas suben 130 mm y los tres cartuchos salen por el recorrido descrito, con pasos de 0,25 mm.
- **Suelo.** Sólo cambian las dos losas delanteras; las otras diez piezas de base y suelo salen iguales con y sin parches.

Las pruebas (`tests/entrada_p15_test.py`) repiten las medidas principales con sondas sobre los STEP y STL exportados, sin el código del flujo. Con `--fallos` comprueban además que se rechacen, en una copia temporal: una fuente alterada, la fabricación liberada, una lectura escrita en la configuración, una ranura que deja menos de 0,8 mm de pared, un taladro de equilibrado demasiado grueso para la lámina, una aguja lejos de A14, un tubo contra la placa de la base, el suelo sin ampliar y una tuerca de la tapa en una celda abierta.

## Límites

- **Sólo digital.** Sin impresora elegida, sin piezas, sin agujas ni tubos comprados. Los 0,8 mm de pared son dos líneas de extrusión supuestas. Un taladro de Ø1,8 mm y 75 mm de largo impreso en una lámina de 4 mm es exigente: su diámetro real, y con él el reparto, hay que medirlo.
- **Aire.** P15 reproduce CELDA dentro de 1,7 mm, pero no es la geometría que calculó A14: las celdas de las agujas laterales miden 4,7 mm y no 8,7, hay cartuchos y casquillos en el panal y la ventana tiene 21 columnas. Falta calcular esta geometría con contraste de mallas y la carrocería de malla de A15.
- **Reparto.** Pérdidas locales supuestas, sin aerosol ni condensación; el caudal de niebla disponible es desconocido. Las nueve salidas añadidas de A14 quedan como celdas libres.
- **Extremo de salida.** S1 no está diseñado: P15 sólo cambia la entrada. La salida M12 y E1 juntas no son E1S1.
- **Toma abierta.** La base queda abierta al ambiente por la toma frontal y se ve desde delante. Una rejilla o tapa queda para la revisión de montaje, igual que cerrar los otros agujeros heredados del suelo que [P13](58-correcciones-estructurales-c3-p13.md) ya corrige.
- **Miniatura sin medir.** Las alturas de las salidas son las de A14, que usaba el coche supuesto.

## Generación y comprobaciones

```sh
python3 gtwind.py estado
python3 gtwind.py entrada-celdas --reproducir
```

Usa `.venv-cad` (CadQuery, trimesh y manifold3d). La configuración es `data/entrada-celdas-p15.json` y fija por huella el catálogo y el GLB de M12, la configuración y el código de P9, A13, A14 y la red N4. `--reproducir` extrae el ZIP en una carpeta temporal, borra lo generado, repite todo y compara informe, verificación, reparto y dibujos byte a byte.

La entrega deja en `outputs/entrada-celdas-p15-20261015/` las nueve piezas y las referencias en STEP y STL, el conjunto en GLB, los tres dibujos, el reparto de caudal, el informe y la verificación completa.

## Siguiente paso

Medir la miniatura. Diseñar la salida S1 para tener E1S1 completo y calcular el aire de esa geometría con contraste de mallas y la carrocería de A15. Después, reunir P13, P14 y P15 en una revisión de montaje.
