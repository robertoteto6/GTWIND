# Base y suelo paramétricos C3-P9

11 de octubre de 2026. Candidato digital independiente: **M12/N4 y C3-E1 siguen vigentes**. Fabricación no liberada y niebla OFF.

## Avance y fuentes editables

P9 añade doce sólidos analíticos: los seis módulos de la base y los seis del suelo de la cámara. Con P1/P2/P5/P6/P7/P8 reúne 58 piezas paramétricas en un conjunto de 97 elementos impresos; las otras 39 conservan las mallas M12 con sus huellas. Mantiene 155 fijaciones, la vitrina de 400 × 240 × 210 mm, vidrio sin marcos superiores y cinco boquillas simultáneas.

Con estas doce quedan editables las dieciséis piezas que las variantes de entrada y salida de A13 recortarían o retirarían: `base_3_1`, `base_3_2`, `suelo_camara_3_1` y `suelo_camara_3_2` eran las cuatro que faltaban tras P8. P9 no desarrolla ninguna variante.

Python + JSON son las fuentes editables. `data/base-suelo-parametricos-p9.json` contiene las cotas de migración; `data/base-suelo-m12-referencia.json` fija su referencia nominal. Base y suelo se declaran como dos cuerpos enteros, cada uno con sus etapas en el orden en que D1–M12 las añadieron: en cada etapa primero se suma y después se resta. Al final se parten en seis módulos con la junta de 0,4 mm de M1, y el registro de M11 se abre en su módulo. Los taladros de las 94 fijaciones que tocan base o suelo salen del catálogo M12 por grupo: avellanado, receptor bajo los tornillos del suelo o ranura lateral en el registro. No se envuelven mallas en STEP.

El orden importa porque M12 conserva restos de revisiones anteriores. Se han omitido las operaciones sin efecto neto, taladros que una revisión abrió y otra rellenó por completo, y se han conservado las que dejan huella; la diferencia frente a M12 es la misma con la historia completa. Las mallas M12 aproximan cada taladro con 40 cuerdas y los sólidos usan círculos exactos: las doce piezas difieren menos del 0,01 %.

Esta migración conserva el montaje registrado, incluidos sus defectos. El mismo código sigue una cota editada, y tres pruebas lo comprueban, pero P9 rechaza cualquier geometría distinta de la referencia: una corrección o una variante requieren otro candidato con criterios propios.

```sh
python3 gtwind.py estado
python3 gtwind.py base-suelo-parametricos --navegador --reproducir
```

El lanzador usa `.venv-cad` con `cad/requirements-piloto.lock.txt`, sin modificar Python global. Diámetros T1–T5 resueltos por `cad/proyecto.py` y compartidos con el cálculo de aire seco. CAD/STEP/STL en mm; GLB en m con conversión explícita; red seca en SI. El cálculo no simula aerosol ni recalibra N4.

## Comprobaciones y mantenimiento

STEP individual y subconjunto de 58 sólidos recargados: validez, volumen, número de sólidos y ubicación. STL cerrado de una componente con los criterios de P6: envolvente dentro de 0,025 mm, paridad de volumen 0,5 % y diferencia simétrica frente a M12 2,5 %. Son criterios de migración digital, no tolerancias de fabricación. GLB recargado con paridad por nodo y envolvente exterior comprobada, con el margen de redondeo de P8.

Montaje simultáneo completo, 18 servicios con 0,2 mm de margen radial, seis puertos compartidos, sondas de boquilla, captura axial, nueve pasos de aire y las 25 operaciones de P8 recalculados con las piezas nuevas.

**Nueve pasos de servicio del suelo.** Los cuatro pasos de cable de Ø4,5 mm y los cinco de tubo de Ø6,8 mm registrados en el catálogo admiten una sonda 0,1 mm menor de radio a través de la losa, y un testigo 0,1 mm mayor encuentra pared.

**Doce aberturas.** Sonda 0,1 mm menor por lado y testigo 0,1 mm mayor, como en P8.

| Abertura | Pieza | Sección nominal |
| --- | --- | ---: |
| Toma de ambiente, 202 × 50 mm | base, frente | 101 cm² |
| Descarga al ambiente, 120 × 21 mm | base, trasera | 25,2 cm² |
| Tres pasos de pared, Ø16,2 y dos de Ø8,3 mm | base, lateral | 2,06 y 0,54 cm² |
| Ranura del tubo de entrada al depósito, 8,4 × 13,2 mm | base, lateral | 1,11 cm² |
| Subida frontal, 18 × 208 mm | suelo | 37,4 cm² |
| Bajada trasera, 18 × 128 mm menos dos apoyos de 8 × 6 mm | suelo | 22,1 cm² |
| Registro de servicio, 86 × 40 mm | suelo | 34,4 cm² |
| Dos ranuras del vidrio, 349,2 × 3,8 mm | suelo | 13,3 cm² cada una |

Son secciones de las aberturas declaradas en las piezas, no secciones efectivas del circuito de aire. La bajada trasera coincide con los 22,1 cm² que A13 midió sobre el dominio completo.

**94 fijaciones.** Tornillo y tuerca instalados sin interferencia con los doce módulos.

**88 apoyos de avellanado.** Nueva en P9: para cada tornillo cuya cabeza asienta en base o suelo se mide qué parte de una corona cónica de 0,3 mm alrededor del avellanado es material, y de qué pieza. Criterio: 90 % de apoyo en total y 50 % en la pieza propia. 86 cumplen y dos no; se describen abajo. Los cuatro tornillos extremos del suelo a la base reparten su apoyo entre la losa (60 %) y el zócalo oculto (35 %), como M3 declaró.

**Diez tuercas alojadas.** Trayectoria nominal de carga con la pieza aislada en banco: libres las seis de los asientos de la base y bloqueadas las cuatro del registro del suelo.

**Doce uniones de resalte.** Nueva en P9: sección exacta que cada resalte añadido comparte con su pieza a través del plano de unión, medida sobre la malla exportada. Criterio: la mitad de la sección del resalte. Los seis asientos de la base y los dos apoyos de la bajada trasera comparten más del 99 %; los cuatro resaltes del registro, el 5,5 %.

**Dos operaciones.** El registro del suelo sube 20 mm con sus cuatro tornillos retirados, vidrio presente y coche retirado. La cubierta de vidrio en U sube 10 mm como un cuerpo y sale de sus ranuras, con todo lo demás montado y la reserva del coche presente.

En total 27 operaciones de mantenimiento y 49 trayectorias de tuerca libres en los estados declarados, muestreadas con paso máximo de 0,25 mm. No acreditan un barrido continuo, acceso con herramienta, sellado, rigidez ni la retirada del suelo completo con todo lo que lleva atornillado.

Pruebas negativas, sólo en carpetas temporales: un paso de tubo tapado, un paso de cable sin pared, la bajada trasera estrechada, la toma ensanchada sin pared, un taladro de la base cegado, la entrada de una tuerca rellena con el asiento libre, un resalte débil y un apoyo reducido sin declarar, obstáculos sobre el registro y sobre la cubierta y un STEP desplazado. Cada defecto debe ser rechazado.

## Hallazgos sobre M12

P9 reproduce los tres porque migra el montaje registrado. Los declara en la configuración y exige que sigan presentes: una corrección obliga a retirar la declaración y otro resultado detiene la entrega. Cada uno se comprobó además sobre las mallas M12 registradas, sin las piezas paramétricas, con el mismo resultado.

### El registro del suelo no tiene dónde atornillarse

M11 abrió en `suelo_camara_2_1` un registro de 86 × 40 mm y añadió bajo el suelo cuatro resaltes de 8,4 mm de lado con la tuerca de cada tornillo de la tapa. Los resaltes quedan dentro de la abertura salvo 0,2 mm por dos de sus lados.

- **Unión.** Cada resalte comparte con la losa un labio en L de 0,2 mm de ancho: 3,32 mm² de los 60,4 mm² de su sección, el 5,5 %. Es menos que una línea de extrusión habitual. La malla es un único cuerpo cerrado, así que una comprobación de sólido la acepta.
- **Tuerca.** La ranura lateral de carga termina a 4,1 mm del eje y el resalte llega a 4,2 mm: una piel de 0,1 mm la cierra. La tuerca la encuentra antes de 1 mm de recorrido.

`registro_caja` repite la misma construcción en `tapa_control`, con las mismas cifras medidas sobre la malla M12. Esa pieza no pertenece a P9 y se declarará al migrarla.

Una prueba muestra que el modelo responde: con los resaltes 4 mm más largos bajo la losa por sus dos lados exteriores y la ranura hasta la nueva cara, la unión pasa al 60 % y las cuatro tuercas quedan libres. Esa opción invade el puente central del suelo en dos esquinas; es una decisión de diseño para la próxima revisión mecánica, sin evaluar aquí.

### Dos tornillos del suelo asientan sobre un taladro de D1

Los tornillos centrales del suelo a la base, en X = 200 mm, coinciden con dos taladros de servicio de Ø5,3 mm que D1 dejó a 1 mm de su eje. El taladro retira el cono de apoyo por el lado interior y el cajeado del zócalo de M3 lo retira por el exterior: la losa conserva el 19 % del apoyo y el zócalo el 35 %, un 54 % en total frente al 95 % de los otros cuatro tornillos.

### Seis huecos heredados en el suelo

| Hueco | Origen | Queda abierto | Qué lo cubre |
| --- | --- | ---: | --- |
| Tres taladros Ø6,3 en X = 32 mm | D1, pasos de tubo | 88–90 % | El pie de cada mástil por encima; el central, además, el puente por debajo. |
| Dos taladros Ø5,3 en X = 200 mm | D1, pasos de LED | 100 % | Nada por encima. Por debajo, el asiento de la base y su tornillo cubren el 87 %. |
| Corona de avellanado en X = 36, Y = 114 mm | M8, peine de tubos retirado en M9 | 27 % | Mástil central y puente. |

Los dos taladros de X = 200 mm comunican la cámara con el volumen bajo el suelo, junto a cada vidrio. A12 y A13 declaran cerrar idealmente los huecos fuera del circuito; no se ha comprobado cómo tratan estos dos. Los rellenos con que M10 cerró los pasos de M9 dejaron además un tabique de 1,1 mm entre cada taladro de X = 32 mm y el paso de tubo contiguo.

Corregirlos corresponde a la próxima revisión mecánica, junto con las seis tuercas de la descarga que P8 declaró. Ninguno impide el desarrollo digital; los tres afectan a piezas que habría que imprimir.

## Entrega reproducible y continuidad

Salida independiente `outputs/base-suelo-parametricos-p9-20261011/`: STEP de 58 piezas, STL individuales, GLB completo, visor local sin red con una vista de base y suelo, cálculo, informes y ZIP con fuentes, entradas consumidas y manifiesto SHA-256. La reproducción extrae a una carpeta temporal, elimina salidas y recalcula geometría, encaje, mantenimiento y aire; compara los resultados actuales y comprueba el rechazo de un fallo inyectado con retirada de aprobaciones. Registros con `null` y cero se preservan; los datos sintéticos no pasan al proyecto.

Antes de regenerar se archiva el paquete P9 anterior con huella. Un fallo elimina ZIP, manifiesto y aprobaciones actuales y deja `resultado=fallido`. Las entregas P1–P8/M12/E1 no se regeneran. Las fuentes y registros se cotejan antes y después de la ejecución.

Quedan pendientes la migración de los 39 módulos restantes —caja de control, bandejas, placas de unión, puentes, zócalos, canales de luz, peines, apoyos y registros— y el cierre húmedo con medidas reales de vaso, transductor, mecha y cable. Nivel operativo, sellado, condensado, flexión y pruebas físicas siguen abiertos. P9 no autoriza impresión, compras, banco ni niebla.
