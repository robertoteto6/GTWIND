# Extremos de aire paramétricos C3-P8

11 de octubre de 2026. Candidato digital independiente: **M12/N4 y C3-E1 siguen vigentes**. Fabricación no liberada y niebla OFF.

## Avance y fuentes editables

P8 añade quince sólidos analíticos: las piezas impresas que llevan el aire hasta la cámara y lo sacan de ella. En la entrada, los dos conductos de subida, las dos mitades del plenum con su panal y sus dos tapas. En la salida, las dos paredes, sus dos tapas y la rejilla. Con el ventilador, la placa, el cuello colector, la caja de descarga y el conducto de descarga. Con P1/P2/P5/P6/P7 reúne 46 piezas paramétricas en un conjunto de 97 elementos impresos; las otras 51 conservan las mallas M12 con sus huellas. Mantiene 155 fijaciones, la vitrina de 400 × 240 × 210 mm, vidrio sin marcos superiores y cinco boquillas simultáneas.

Doce de estas piezas figuran entre las dieciséis que las variantes de entrada y salida de A13 recortarían o retirarían, según su geometría comparada del 10 de octubre; las otras cuatro son módulos de base y de suelo. Quedan editables antes de que se elija variante. P8 no desarrolla ninguna.

Python + JSON son las fuentes editables. `data/extremos-parametricos-p8.json` contiene las cotas de migración; `data/extremos-m12-referencia.json` fija su referencia nominal. Cada pieza se declara como una secuencia fija: cajas que se suman, huecos y patrones que se restan, orejetas que se añaden, alojamientos de fijación y rebajes finales. Los patrones son las 110 celdas de cada panal y las once ranuras de la rejilla. Los alojamientos de las 38 fijaciones se generan desde el catálogo M12 según su tipo: ranura lateral, receptor, hexágono axial o cabeza cilíndrica. No se envuelven mallas en STEP.

La garganta del ventilador es un círculo Ø112 exacto. Las mallas M12 la aproximan con 40 cuerdas; de ahí la diferencia del 0,66 % en la placa y del 0,19 % en el cuello. Las otras trece piezas difieren menos del 0,01 %.

Esta migración conserva el montaje registrado. El mismo código sigue una cota editada, y dos pruebas lo comprueban, pero P8 rechaza cualquier geometría distinta de la referencia: una variante requiere otro candidato con criterios propios.

```sh
python3 gtwind.py estado
python3 gtwind.py extremos-parametricos --navegador --reproducir
```

El lanzador usa `.venv-cad` con `cad/requirements-piloto.lock.txt`, sin modificar Python global. Diámetros T1–T5 resueltos por `cad/proyecto.py` y compartidos con el cálculo de aire seco. CAD/STEP/STL en mm; GLB en m con conversión explícita; red seca en SI. El cálculo no simula aerosol ni recalibra N4.

## Comprobaciones y mantenimiento

STEP individual y subconjunto de 46 sólidos recargados: validez, volumen, número de sólidos y ubicación. STL cerrado de una componente con los criterios de P6: envolvente dentro de 0,025 mm, paridad de volumen 0,5 % y diferencia simétrica frente a M12 2,5 %. Son criterios de migración digital, no tolerancias de fabricación. GLB recargado con paridad por nodo y envolvente exterior comprobada. La paridad de volumen del GLB admite 0,15 mm³ o el redondeo de sus coordenadas de 32 bits sobre la superficie de la pieza, lo que sea mayor: el cuello colector, de 65 cm³, se desvía 0,16 mm³ sólo por ese redondeo, con sus límites dentro de 0,00001 mm.

Montaje simultáneo completo, 18 servicios con 0,2 mm de margen radial, seis puertos compartidos, sondas de boquilla, captura axial y las 20 operaciones de P7 recalculados con las piezas nuevas.

**Nueve pasos de aire, 237 aberturas.** Cada abertura declarada admite una sonda 0,1 mm menor por lado, y un testigo 0,1 mm mayor debe encontrar pared.

| Paso | Aberturas | Sección nominal |
| --- | ---: | ---: |
| Subida de entrada, cada conducto | 1 de 18 × 98 mm | 17,6 cm² |
| Colector frontal ante el panal | 1 de 10 × 208 mm | 20,8 cm² |
| Panal, cada mitad | 110 de 8,7 × 8,35 mm | 79,9 cm² |
| Rejilla de salida | 11 de 112 × 6 mm | 73,9 cm² |
| Descenso tras la rejilla, entre orejetas | 1 de 19 × 112 mm | 21,3 cm² |
| Garganta del ventilador | 1 de Ø112 mm | 98,5 cm² |
| Descarga, entre orejetas | 1 de 110 × 21 mm | 23,1 cm² |

Son secciones de las aberturas declaradas en las piezas. No son secciones efectivas del circuito, pérdidas ni caudales, y no sustituyen las medidas de A13 sobre el dominio completo.

**38 fijaciones.** Tornillo y tuerca instalados sin interferencia con las piezas que sujetan.

**34 tuercas cautivas.** Trayectoria nominal de carga con la pieza aislada en banco: 28 libres y seis bloqueadas, descritas abajo.

**Cinco retiradas.** Cada tapa de extremo sube 20 mm y la rejilla entra 15 mm en la cámara. Vidrio, reserva del coche y el resto del montaje permanecen; sólo se retiran los tornillos de la pieza y, para las tapas, la junta del extremo.

En total 25 operaciones de mantenimiento y 43 trayectorias de tuerca libres en los estados declarados, muestreadas con paso máximo de 0,25 mm. No acreditan un barrido continuo, acceso con herramienta, sellado ni la retirada inicial de la vitrina.

Pruebas negativas, sólo en carpetas temporales: una celda de panal tapada, una ranura de rejilla ensanchada sin pared, una garganta estrechada, un taladro de tapa cegado, una ranura de tuerca rellena con el asiento libre, un obstáculo sobre una tapa y un STEP desplazado. Cada defecto debe ser rechazado.

## Hallazgo: seis tuercas sin trayectoria de carga en M12

Las cuatro tuercas M3 de la caja de descarga del ventilador y las dos del conducto de descarga no pueden colocarse en la pieza ya impresa. Su alojamiento es un hexágono vertical abierto hacia arriba, pero su centro está a 1 mm de la cara interior de la pared: entre 1,75 y 2,2 mm de la tuerca quedan bajo la pared de la propia pieza, que sigue hasta el borde superior. Al recorrer el eje del tornillo, la tuerca choca a 3,7 mm de su asiento. El conducto de descarga tiene además techo.

La comprobación se repitió sobre las mallas M12 registradas, sin las piezas paramétricas, con el mismo resultado. El defecto viene de C3-M1: las comprobaciones anteriores cubrían el asiento instalado de estas tuercas, no su carga. Las dos piezas son además de las que la variante de salida de A13 modificaría.

P8 lo reproduce porque migra el montaje registrado. Lo declara en la configuración y exige que siga bloqueado: una corrección obliga a retirar la declaración y otro resultado detiene la entrega.

Corregirlo corresponde a la próxima revisión mecánica. Una prueba muestra que basta editar dos cotas para liberar las seis tuercas, prolongando ambos alojamientos hasta el borde superior de su pieza; esa opción perfora el techo del conducto de descarga. Sin evaluar: desplazar orejeta y tornillo hacia el interior, o una ranura lateral como la de las uniones de los extremos.

## Entrega reproducible y continuidad

Salida independiente `outputs/extremos-parametricos-p8-20261011/`: STEP de 46 piezas, STL individuales, GLB completo, visor local sin red con una vista de entrada y salida de aire, cálculo, informes y ZIP con fuentes, entradas consumidas y manifiesto SHA-256. La reproducción extrae a una carpeta temporal, elimina salidas y recalcula geometría, encaje, mantenimiento y aire; compara los resultados actuales y comprueba el rechazo de un fallo inyectado con retirada de aprobaciones. Registros con `null` y cero se preservan; los datos sintéticos no pasan al proyecto.

Antes de regenerar se archiva el paquete P8 anterior con huella. Un fallo elimina ZIP, manifiesto y aprobaciones actuales y deja `resultado=fallido`. Las entregas P1–P7/M12/E1 no se regeneran. Las fuentes y registros se cotejan antes y después de la ejecución.

Quedan pendientes la migración de base, suelo y módulos restantes, y el cierre húmedo con medidas reales de vaso, transductor, mecha y cable. Nivel operativo, sellado, condensado, flexión y pruebas físicas siguen abiertos. P8 no autoriza impresión, compras, banco ni niebla.
