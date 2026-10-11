# Soportes y guías paramétricos C3-P6

9 de octubre de 2026. Candidato digital independiente: **M12/N4 y C3-E1 siguen vigentes**. Fabricación no liberada y niebla OFF.

## Avance y fuentes editables

P6 añade doce sólidos analíticos: cuna y marco del distribuidor, cinco guías y sus cinco tapas. Con P1/P2/P5 reúne 28 piezas paramétricas en un conjunto de 97 elementos impresos; las otras 69 piezas conservan las mallas M12 con sus huellas. Mantiene 155 fijaciones, la vitrina de 400 × 240 × 210 mm, vidrio sin marcos superiores y cinco boquillas simultáneas.

Python + JSON son las fuentes editables. `data/soportes-parametricos-p6.json` contiene las cotas de migración; `data/soportes-m12-referencia.json` fija su referencia nominal. Los asientos, cavidades de tuerca, llave de tapa y pasos se reconstruyen mediante operaciones analíticas conservadas de M10, contrastadas con M12. No se envuelven mallas en STEP. Las variantes geométricas requieren otro candidato y criterios propios; esta migración conserva el montaje registrado.

```sh
python3 gtwind.py estado
python3 gtwind.py soportes-parametricos --navegador --reproducir
python3 gtwind.py piloto --reproducir
```

El lanzador usa `.venv-cad` con `cad/requirements-piloto.lock.txt`, sin modificar Python global. Diámetros T1–T5 resueltos por `cad/proyecto.py` y compartidos con el cálculo de aire seco. CAD/STEP/STL en mm; GLB en m con conversión explícita; red seca en SI. El cálculo no simula aerosol ni recalibra N4.

## Comprobaciones y mantenimiento

STEP individual y subconjunto de 28 sólidos recargados: validez, volumen, número de sólidos y ubicación. STL cerrado de una componente; diferencia de envolvente máxima 0,025 mm, paridad de volumen 0,5 % y diferencia simétrica frente a M12 2,5 %. Son criterios de migración digital, no tolerancias de fabricación. GLB recargado con paridad por nodo y envolvente exterior comprobada.

Montaje simultáneo completo, 18 servicios con 0,2 mm de margen radial, seis puertos compartidos, sondas de boquilla y captura axial recalculados. Las cinco guías admiten sonda Ø4,4 en paso nominal Ø4,6; un testigo Ø4,8 debe detectar pared. Se comprueba el acceso nominal Ø6,6 al asiento de fijación y captura lateral de la llave con desplazamiento de 0,3 mm. No prueba acceso con una herramienta comercial.

Se recalculan las 15 operaciones P5 y se añaden dos: marco +20 mm y distribuidor cerrado +30 mm fuera de su cuna. **Conjunto en banco**, suelo, tubos, juntas y fijaciones retirados; para sacar el distribuidor también se retira el marco. Se muestrea con paso máximo de 0,25 mm, sin acreditar un barrido continuo ni la extracción inicial de la vitrina. Las cuatro tuercas de cuna se comprueban sobre las mallas nominales M3 con los demás componentes retirados. Se cotejan los asientos instalados de catorce fijaciones de soportes/guías.

Pruebas negativas introducen un tapón de guía, eliminan una llave, desplazan un STEP y bloquean la retirada del marco exclusivamente en carpetas temporales. Cada defecto debe ser rechazado.

## Entrega reproducible y continuidad

Salida independiente `outputs/soportes-parametricos-p6-20261009/`: STEP de 28 piezas, STL individuales, GLB completo, visor local sin red con vistas específicas de los doce soportes y del distribuidor/cuna, cálculo, informes y ZIP con fuentes, entradas consumidas y manifiesto SHA-256. La reproducción extrae a una carpeta temporal, elimina salidas y recalcula geometría, encaje, mantenimiento y aire; compara los resultados actuales y comprueba rechazo de un fallo inyectado con retirada de aprobaciones. Registros con `null` y cero se preservan; los datos sintéticos no pasan al proyecto.

Antes de regenerar se archiva el paquete P6 anterior con huella. Un fallo elimina ZIP, manifiesto y aprobaciones actuales y deja `resultado=fallido`. Las entregas P1–P5/M12/E1 no se regeneran. Las fuentes y registros se cotejan antes y después de la ejecución.

Quedan pendientes la migración de mástiles, suelo y módulos restantes, el circuito independiente Q4 y el cierre húmedo con medidas reales de vaso, transductor, mecha y cable. Nivel operativo, sellado, condensado, flexión y pruebas físicas siguen abiertos. P6 no autoriza impresión, compras, banco ni niebla.
