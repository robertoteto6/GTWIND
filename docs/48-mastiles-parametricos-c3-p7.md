# Mástiles paramétricos C3-P7

11 de octubre de 2026. Candidato digital independiente: **M12/N4 y C3-E1 siguen vigentes**. Fabricación no liberada y niebla OFF.

## Avance y fuentes editables

P7 retoma el borrador aplazado el 9 de octubre y añade tres sólidos analíticos: los mástiles que sostienen las cinco guías de boquilla. Con P1/P2/P5/P6 reúne 31 piezas paramétricas en un conjunto de 97 elementos impresos; las otras 66 conservan las mallas M12 con sus huellas. Mantiene 155 fijaciones, la vitrina de 400 × 240 × 210 mm, vidrio sin marcos superiores y cinco boquillas simultáneas.

Python + JSON son las fuentes editables. `data/mastiles-parametricos-p7.json` contiene las cotas de migración; `data/mastiles-m12-referencia.json` fija su referencia nominal. Cada mástil se reconstruye con un pie de 28 × 20 × 6 mm, un poste de 5 × 24 × 92 mm, una orejeta de 7 × 6 × 12 mm por guía y un paso vertical Ø6,8 por salida. Los alojamientos de tornillo y tuerca se generan desde el catálogo de fijaciones M12: dos de pie y una por guía. No se envuelven mallas en STEP.

Esta migración conserva el montaje registrado. El mismo código sigue una cota editada, y una prueba lo comprueba con un poste 10 mm más alto, pero P7 rechaza cualquier geometría distinta de la referencia: subir o inclinar T2 como proponen A10 y A11 requiere otro candidato con criterios propios.

```sh
python3 gtwind.py estado
python3 gtwind.py mastiles-parametricos --navegador --reproducir
```

El lanzador usa `.venv-cad` con `cad/requirements-piloto.lock.txt`, sin modificar Python global. Diámetros T1–T5 resueltos por `cad/proyecto.py` y compartidos con el cálculo de aire seco. CAD/STEP/STL en mm; GLB en m con conversión explícita; red seca en SI. El cálculo no simula aerosol ni recalibra N4.

## Comprobaciones y mantenimiento

STEP individual y subconjunto de 31 sólidos recargados: validez, volumen, número de sólidos y ubicación. STL cerrado de una componente con los criterios de P6: envolvente dentro de 0,025 mm, paridad de volumen 0,5 % y diferencia simétrica frente a M12 2,5 %. Los tres mástiles quedan por debajo del 0,02 %. Son criterios de migración digital, no tolerancias de fabricación. GLB recargado con paridad por nodo y envolvente exterior comprobada.

Montaje simultáneo completo, 18 servicios con 0,2 mm de margen radial, seis puertos compartidos, sondas de boquilla, captura axial y las 17 operaciones de P6 recalculados con los mástiles nuevos.

Comprobaciones propias de los mástiles:

- **Cinco pasos de tubo en los pies.** Una sonda Ø6,6 debe cruzar el paso nominal Ø6,8 y un testigo Ø7,0 debe encontrar pared. Los pasos inferior y superior del mástil central (Y = 110 y 129,5 mm) cortan el canto de un pie que va de Y = 110 a 130: quedan abiertos lateralmente en M12 y así se conservan. El testigo sigue encontrando la pared restante.
- **Once fijaciones**, seis de pie y cinco de guía: tornillo y tuerca instalados sin interferencia con el mástil, y trayectoria nominal de cada tuerca M3 por su ranura lateral con el mástil aislado en banco.
- **Tres despegues.** Cada mástil sube 10 mm con sus guías, tapas, boquillas, las fijaciones de éstas y sus dos tuercas de pie. Vidrio, reserva del coche, suelo y el resto del montaje permanecen; sólo se retiran los dos tornillos de pie. Tubos y cables no forman parte de la comprobación.

En total 20 operaciones de mantenimiento y 15 trayectorias de tuerca en los estados declarados, muestreadas con paso máximo de 0,25 mm. No acreditan un barrido continuo, el acceso previo a los tornillos de pie bajo el suelo, la extracción completa de la vitrina ni la flexión de los tubos.

Pruebas negativas, sólo en carpetas temporales: un tapón en un paso, un paso sobredimensionado sin pared, una ranura de tuerca rellena con el asiento instalado libre, un taladro de guía cegado, un obstáculo sobre el mástil y un STEP desplazado. Cada defecto debe ser rechazado.

## Entrega reproducible y continuidad

Salida independiente `outputs/mastiles-parametricos-p7-20261011/`: STEP de 31 piezas, STL individuales, GLB completo, visor local sin red con una vista de mástiles y salidas, cálculo, informes y ZIP con fuentes, entradas consumidas y manifiesto SHA-256. La reproducción extrae a una carpeta temporal, elimina salidas y recalcula geometría, encaje, mantenimiento y aire; compara los resultados actuales y comprueba el rechazo de un fallo inyectado con retirada de aprobaciones. Registros con `null` y cero se preservan; los datos sintéticos no pasan al proyecto.

Antes de regenerar se archiva el paquete P7 anterior con huella. Un fallo elimina ZIP, manifiesto y aprobaciones actuales y deja `resultado=fallido`. Las entregas P1–P6/M12/E1 no se regeneran. Las fuentes y registros se cotejan antes y después de la ejecución. El borrador del 9 de octubre se conserva sin cambios en `borradores/`.

Quedan pendientes la migración de suelo, base, extremos de aire y módulos restantes, y el cierre húmedo con medidas reales de vaso, transductor, mecha y cable. Nivel operativo, sellado, condensado, flexión y pruebas físicas siguen abiertos. P7 no autoriza impresión, compras, banco ni niebla.
