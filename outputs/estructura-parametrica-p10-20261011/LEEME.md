# Estructura bajo el suelo paramétrica C3-P10

11 de octubre de 2026. Candidato digital independiente: **M12/N4 y C3-E1 siguen vigentes**. Fabricación no liberada y niebla OFF.

## Avance y fuentes editables

P10 añade diecisiete sólidos analíticos: las seis placas que cosen los módulos de la base, los cuatro puentes que cosen los del suelo, los seis zócalos ocultos donde asienta la cubierta de vidrio y la tapa del registro del suelo. Con P1/P2/P5/P6/P7/P8/P9 reúne 75 piezas paramétricas en un conjunto de 97 elementos impresos; las otras 22 conservan las mallas M12 con sus huellas. Mantiene 155 fijaciones, la vitrina de 400 × 240 × 210 mm, vidrio sin marcos superiores y cinco boquillas simultáneas.

Python + JSON son las fuentes editables. `data/estructura-parametrica-p10.json` contiene las cotas de migración; `data/estructura-m12-referencia.json` fija su referencia nominal. Cada pieza se declara con las etapas que le dieron forma, en su orden: M1 para placas y puentes, M3 para zócalos, M5 y M10 para los pasos que atraviesan los puentes y M11 para el registro. En cada etapa primero se suma y después se resta. Los alojamientos de sus 46 fijaciones salen del catálogo M12 según el tipo de cada grupo: hexágono abierto a la cara interior en las placas, receptor con entrada lateral en puentes y zócalos, o avellanado pasante. No se envuelven mallas en STEP.

Se han omitido las operaciones sin efecto neto: en el puente central, los pasos de tubo de M5 y M9 y los taladros de anclaje de M8 y M9, que M9 y M10 rellenaron por completo. Las mallas M12 aproximan cada taladro con 40 cuerdas y los sólidos usan círculos exactos: las diecisiete piezas difieren menos del 0,03 %.

Esta migración conserva el montaje registrado, incluidas sus debilidades. El mismo código sigue una cota editada, y seis pruebas lo comprueban, pero P10 rechaza cualquier geometría distinta de la referencia: una corrección o una variante requieren otro candidato con criterios propios.

```sh
python3 gtwind.py estado
python3 gtwind.py estructura-parametrica --navegador --reproducir
```

El lanzador usa `.venv-cad` con `cad/requirements-piloto.lock.txt`, sin modificar Python global. Diámetros T1–T5 resueltos por `cad/proyecto.py` y compartidos con el cálculo de aire seco. CAD/STEP/STL en mm; GLB en m con conversión explícita; red seca en SI. El cálculo no simula aerosol ni recalibra N4.

## Comprobaciones y mantenimiento

STEP individual y subconjunto de 75 sólidos recargados: validez, volumen, número de sólidos y ubicación. STL cerrado de una componente con los criterios de P6: envolvente dentro de 0,025 mm, paridad de volumen 0,5 % y diferencia simétrica frente a M12 2,5 %. Son criterios de migración digital, no tolerancias de fabricación. GLB recargado con paridad por nodo y envolvente exterior comprobada, con el margen de redondeo de P8.

Montaje simultáneo completo, 18 servicios con 0,2 mm de margen radial, seis puertos compartidos, sondas de boquilla, captura axial, nueve pasos de aire y todas las comprobaciones de base y suelo de P9 recalculados con las piezas nuevas: nueve pasos de servicio, doce aberturas, 94 asientos, 88 apoyos, diez tuercas, doce resaltes y las 27 operaciones de mantenimiento. Los resultados de P9 se mantienen; sólo se mueven unas centésimas los repartos en que intervienen un zócalo o el puente central, al sustituir sus mallas de 40 cuerdas por sólidos exactos.

**Diez empalmes.** Nueva en P10: cada placa y cada puente debe unir los módulos que declara, con un tornillo cuya cabeza apoye en cada uno y una cara en contacto con él. Después se comprueba que los seis módulos de la base quedan en un solo conjunto a través de las placas, y los seis del suelo a través de los puentes.

| Pieza | Módulos que une | Cara en contacto con cada uno |
| --- | --- | ---: |
| Seis placas de la base | dos cada una; forman un anillo | 158 mm² |
| Puente central 1 | los cuatro de las filas 1 y 2 | 1 299, 1 298, 198 y 198 mm² |
| Puente central 2 | los dos de la fila 2 | 1 306 mm² |
| Dos puentes laterales | filas 2 y 3 de su lado | 275 y 259 mm² |

**Cinco pasos por los puentes.** Los tres pasos de tubo de Ø6,8 mm y los dos de cable de Ø4,5 mm que el catálogo prolonga bajo el suelo admiten una sonda 0,1 mm menor de radio a través del puente, y un testigo 0,1 mm mayor encuentra pared. Nueva en P10: en veinte cotas del espesor se mide el ligamento, el anillo de material más ancho que todavía rodea al paso por completo.

| Paso | Puente | Ligamento mínimo | Resultado |
| --- | --- | ---: | --- |
| Tubo central inferior, Y = 110 mm | central 1 | 0 mm | abierto al canto |
| Tubo central medio, Y = 120 mm | central 1 | 1,4 mm junto a los avellanados del mástil; 2,6 mm encima | completo |
| Tubo central superior, Y = 129,5 mm | central 1 | 0,1 mm | fino |
| Cable trasero, lado 1 | lateral 1 | 0,5 mm | fino |
| Cable trasero, lado 2 | lateral 2 | 0 mm entre Z = 79 y 81,6 mm; 0,5 mm en el resto | abierto a una ranura de tuerca |

**Sección de cada puente.** Menor sección transversal que queda a lo largo de la pieza, frente a su rectángulo bruto. Es una cifra, sin criterio: 60 mm² en el puente central 1, el 23 %; 158 mm² en el central 2, el 61 %; 104 mm² en cada lateral, el 65 %.

**46 fijaciones.** Tornillo y tuerca instalados sin interferencia con las diecisiete piezas. Incluye los seis tornillos de suelo a base, cuyo avellanado muerde la pared del zócalo, y los dos del mástil central, que atraviesan el puente.

**Seis apoyos de avellanado.** Con el criterio de P9: las cuatro cabezas del registro asientan en la tapa y las dos del mástil central en el puente, todas al 99,8 %.

**34 tuercas alojadas.** Trayectoria nominal de carga con la pieza aislada en banco, todas libres: doce a lo largo del tornillo en las placas, diez por el canto de los puentes y doce por el borde de las pestañas de los zócalos.

**34 paredes de alojamiento.** Nueva en P10: espesor medio de la propia pieza sobre la corona de cada tuerca, hacia la cabeza del tornillo —la pared que queda apretada— y por detrás.

| Unión | Tuercas | Pared hacia la cabeza | Pared opuesta |
| --- | ---: | ---: | --- |
| Placas de la base | 12 | 3,0 mm | abierta: por ahí entra la tuerca |
| Puentes del suelo | 10 | 4,4 mm | 3,0 mm |
| Zócalos | 12 | 0,4 mm | 0,5 mm |

**Doce cuellos.** Cada zócalo es un carril con dos pestañas atornilladas bajo el suelo. Carril y pestaña sólo comparten una franja de 12 × 2 mm, 24 mm², que se mide en la malla exportada junto con el ancho de la mayor franja inscrita.

**Dos asientos del vidrio.** Nueva en P10: la ranura deja 0,4 mm nominales a cada lado del panel de 3 mm. Un panel 0,3 mm mayor por lado entra en sus tres zócalos, y desplazado 0,5 mm encuentra pared a ambos lados en cada uno. Su canto inferior, de 349 × 3 mm, apoya en el 99,7 %: el 96,6 % en los carriles y el 3,1 % en los ligamentos del suelo entre zócalos. Criterio: 90 %.

**Criterio de pared.** Ligamentos, labios de tuerca y cuellos se comparan con 0,8 mm: dos líneas de extrusión de 0,4 mm supuestas mientras no haya impresora elegida. Es un criterio de cribado digital, fijo en el código, no una tolerancia de fabricación ni un cálculo de resistencia. Por debajo, la entrega sólo pasa si la configuración declara la incidencia.

No se añaden operaciones de mantenimiento: siguen siendo 27, con 83 trayectorias de tuerca libres en los estados declarados, muestreadas con paso máximo de 0,25 mm. No acreditan un barrido continuo, acceso con herramienta, rigidez, la unión pegada del vidrio ni la retirada del suelo completo con sus puentes y zócalos.

Pruebas negativas, sólo en carpetas temporales: un paso de puente tapado y otro sin pared, un taladro de placa cegado, la entrada de una tuerca rellena con el asiento libre, una placa que no cruza su junta, los puentes laterales ausentes, una ranura de vidrio estrechada, otra ensanchada y un carril sin fondo, un cuello de 0,5 mm, un apoyo de cabeza recortado, un ligamento y un labio finos sin declarar y un STEP desplazado. Cada defecto debe ser rechazado.

## Hallazgos sobre M12

P10 reproduce los tres porque migra el montaje registrado. Los declara en la configuración y exige que sigan presentes: una corrección obliga a retirar la declaración y otro resultado detiene la entrega. Una prueba repite las comprobaciones sobre las mallas M12 registradas, sin ninguna pieza paramétrica, con el mismo resultado.

### Los pasos de tubo casi cortan el puente central

M10 llevó los tres tubos centrales a X = 38 mm con pasos de Ø6,8 mm en Y = 110, 120 y 129,5 mm. El puente central 1 mide 26 mm de ancho, de Y = 107 a 133 mm, y los tres pasos suman 20,4 mm.

- El paso de Y = 110 mm sobresale 0,4 mm del canto: deja una muesca abierta de 3,2 mm en la cara lateral.
- El paso de Y = 129,5 mm queda a 0,1 mm del otro canto: una piel que no llega a una línea de extrusión.
- En X = 38 mm quedan 60 mm² de los 260: dos ligamentos de 3,2 y 2,7 mm y esa piel.

El tramo que queda al otro lado, de X = 25 a 34,6 mm, no sujeta nada: los tornillos del mástil central están en X = 44 mm y los del puente en X = 66 y 143 mm. La unión de los cuatro módulos del suelo no depende de él.

Una prueba muestra que el modelo responde: con 2 mm más de puente por cada canto, los dos pasos quedan cerrados, con 1,6 y 2,1 mm hasta el borde, y la sección mínima sube a 96 mm². Recortar el tramo sobrante o mover los pasos son otras opciones; es una decisión de diseño para la próxima revisión mecánica, sin evaluar aquí.

### Un paso de cable entra en la ranura de una tuerca

M1 abrió las ranuras de carga de los dos puentes laterales hacia +Y, sin espejo. M5 colocó los pasos de cable en espejo, en Y = 19,75 y 220,25 mm. En el puente del lado 1 quedan en cantos opuestos. En el del lado 2 coinciden: el paso de Ø4,5 mm corta la ranura de la tuerca `puente_lateral_2_275` en un hueco de 0,5 × 2,9 × 2,6 mm.

La tuerca sigue teniendo trayectoria de carga y el cable nominal de Ø2,4 mm no la toca; los 18 servicios pasan con su margen. Lo que falta es la pared entre ambos. Con las ranuras del lado 2 en espejo, otra prueba deja el paso cerrado y las dos tuercas libres.

En los dos puentes laterales el paso queda además a 0,5 mm del canto.

### Labios de 0,4 mm sobre las tuercas de los zócalos

La pestaña de cada zócalo mide 3,5 mm de alto y aloja una tuerca de 2,4 mm. Entre la tuerca y el suelo queda un labio de 0,4 mm; debajo, un fondo de 0,5 mm. La guía de M3 declaró el inferior con impresión y resistencia pendientes; el superior no figuraba. La muestra de zócalo que M3 preparó se retiró con su entrega y no se ensayó.

Al apretar, el labio trabaja a compresión entre la tuerca y la losa. Lo que cuelga de él es el zócalo con el peso de la cubierta: de las doce tuercas y de sus doce cuellos de 24 mm². No se ha calculado resistencia ni se conoce el peso del vidrio.

Una prueba muestra la cota que lo gobierna: con la tuerca 0,6 mm más baja y la pestaña 0,6 mm más gruesa, el labio pasa a 1 mm y la tuerca sigue entrando.

Corregirlos corresponde a la próxima revisión mecánica, junto con lo que P8 y P9 declararon. Ninguno impide el desarrollo digital; los tres afectan a piezas que habría que imprimir.

## Entrega reproducible y continuidad

Salida independiente `outputs/estructura-parametrica-p10-20261011/`: STEP de 75 piezas, STL individuales, GLB completo, visor local sin red con una vista de la estructura bajo el suelo, cálculo, informes y ZIP con fuentes, entradas consumidas y manifiesto SHA-256. La reproducción extrae a una carpeta temporal, elimina salidas y recalcula geometría, encaje, mantenimiento y aire; compara los resultados actuales y comprueba el rechazo de un fallo inyectado con retirada de aprobaciones. Registros con `null` y cero se preservan; los datos sintéticos no pasan al proyecto.

Antes de regenerar se archiva el paquete P10 anterior con huella. Un fallo elimina ZIP, manifiesto y aprobaciones actuales y deja `resultado=fallido`. Las entregas P1–P9/M12/E1 no se regeneran. Las fuentes y registros se cotejan antes y después de la ejecución.

Quedan pendientes la migración de los 22 módulos restantes —caja de control con su tapa, registro y soporte del Nano, las dos bandejas, canales de luz con sus retenedores, peines con sus tapas y apoyos de rueda— y el cierre húmedo con medidas reales de vaso, transductor, mecha y cable. Nivel operativo, sellado, condensado, flexión y pruebas físicas siguen abiertos. P10 no autoriza impresión, compras, banco ni niebla.
