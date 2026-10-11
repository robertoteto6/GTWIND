# Flujo exploratorio M12 con cinco salidas: A9-C3

9 de octubre de 2026. A9 crea un cálculo independiente para la cámara del montaje **C3-M12/N4** y las cinco boquillas simultáneas. **C3-E1 sigue vigente; A8 conserva M6 y todas sus trayectorias y registros.** A9 no sustituye piezas ni incorpora electrónica Q3/Q4 al montaje. Fabricación no liberada, niebla OFF y cero ensayos físicos añadidos.

## Dos avances digitales

1. Registro nuevo de cámara, reserva y cinco puntas M12, con comprobación de referencias, dimensiones STL y coherencia de unidades y caudales. No se cambia la etiqueta de una trayectoria histórica.
2. Cálculo con cinco fuentes conservativas simultáneas, identificadas T1–T5, visor local, controles vacíos y comparación numérica de mallas. Las trayectorias se recalculan con la nueva geometría y fuentes.

## Geometría y parámetros

La cámara rectangular se deriva de las caras interiores del vidrio del catálogo M12, con suelo en la cota declarada por su fuente dimensional M11: **349 × 225 × 117 mm**, origen CAD **[25,5; 7,5; 90] mm**. Se comprueba su correspondencia con las dimensiones declaradas, la envolvente del coche supuesto dentro de la reserva, los cinco STL fijados y sus dimensiones. La comprobación STL aquí acredita identidad y envolvente, no vuelve a validar sólidos ni encajes: A9 no cambia CAD.

| Ramal | Punta CAD · mm | Punta local · mm | Interior cola · mm | Interior punta · mm |
| --- | --- | --- | --- | --- |
| T1 | 53; 50; 135 | 27,5; 42,5; 45 | 1,80 | 2,00 |
| T2 | 53; 110; 115 | 27,5; 102,5; 25 | 2,00 | 2,00 |
| T3 | 53; 120; 145 | 27,5; 112,5; 55 | 2,20 | 2,00 |
| T4 | 53; 129,5; 170 | 27,5; 122; 80 | 2,50 | 2,00 |
| T5 | 53; 190; 135 | 27,5; 182,5; 45 | 3,20 | 2,00 |

La tangente final de los arcos CAD confirma dirección nominal +X. Las colas regulan resistencia; sus diámetros no se usan como diámetro de emisión. CAD entra en mm; posiciones, diámetros y tamaños se convierten a metros dentro del solver. La carrocería paramétrica supuesta procede de A6; no es un escaneo de la miniatura ni un traslado de campos o medidas A8. Se conservan dimensiones y velocidades medidas como `null`.

## Enlace con N4

Los caudales secos calculados en `comparacion-aire.json` alimentan las cinco fuentes, en el mismo orden T1–T5. Se comprueba `q = v π d²/4` en SI. El caso K2 conserva **0,2839015 L/min** en total y **6,6137585 Pa** de presión de fuente calculada bajo sus supuestos. La presión disponible sigue desconocida.

La velocidad de cámara U es una hipótesis **independiente** de la alimentación de las boquillas. Se preparan 18 condiciones: U=0,20/0,30/0,40 m/s, pérdidas sin locales/K2/K8 y coche/vacía. Cambiar U no escala arbitrariamente los caudales N4. Es un enlace de ida: N4 supone presión igual en las puntas y A9 impone esos caudales; la presión calculada de cámara no se devuelve a la red. No es una solución acoplada completa.

## Método y límites

`flujo3d_a9.js` extiende el solver MAC histórico sin editarlo. Cada fuente se normaliza sobre celdas fluidas para integrar su caudal exacto. El término de cantidad de movimiento suma los cinco aportes, también cuando sus kernels se solapan; cada salida conserva su propia velocidad. La regularización nominal tiene radio **12 mm**, muy superior a una punta de Ø2 mm: el chorro de salida no queda resuelto.

Se emiten 36 muestras numéricas por segundo y por boquilla, con procedencia T1–T5 conservada incluso al terminar una trayectoria. Este número no expresa cantidad real de gotas, densidad óptica ni reparto de aerosol. El caso principal usa gotas supuestas de 10 µm; se calcula por separado un trazador ideal de 0 µm. Contacto con sólido voxelizado no equivale a adhesión o masa depositada.

El dominio sólo incluye caja entre cristales y coche supuesto. Excluye plenums, enderezador, rejilla, mástiles, boquillas como obstáculos, luces, apoyos, módulos inferiores y pérdidas del ventilador. Sin turbulencia resuelta, evaporación, humedad, distribución de gotas ni predicción de visibilidad. No es CFD de todo el montaje. No predice tiempo de despejado tras cortar niebla. El dibujo del coche en el visor es esquemático; las trayectorias usan el obstáculo voxelizado con ruedas, espejos y ala supuestos del solver.

## Cálculos y comprobaciones

La ejecución actual calcula siete condiciones numéricas: K2/U=0,30 m/s con y sin coche, tres mallas (24/32/48) en una comparación breve de 0,4 s, trazador ideal y control vacío sin fuentes. Los dos casos principales usan 0,15 s de preparación y 1,5 s de emisión. No se presentan las otras condiciones preparadas como si ya estuvieran calculadas: el visor permite calcularlas localmente.

Se exige balance relativo inferior a 1e-5 y residuo relativo de presión inferior a 2e-5; las siete ejecuciones verifican convergencia del solucionador de presión en cada paso. **Esto no demuestra convergencia de malla ni validez física.** El cambio entre mallas se informa sin certificar fuerzas, estela o efecto del ala. Las comprobaciones comprueban también conservación individual de caudal, superposición de fuentes, coincidencia del campo de una sola fuente con el solver previo, reproducibilidad y contabilidad de partículas por boquilla.

En la ejecución de referencia K2/U=0,30 m/s se emiten 54 muestras por salida. Con coche, **T2 registra 21 contactos con el sólido voxelizado y ninguna salida de cámara durante la ventana calculada**; las demás boquillas no registran contactos con el coche en esa ventana. La cámara vacía no registra contactos. Es un indicio numérico para estudiar la traza central baja y compararla en banco; no estima porcentaje de niebla perdido ni justifica modificar M12. La variación relativa de la fuerza de presión X entre las mallas 32/48 en la comparación breve es aproximadamente **2,06 %**, sin convergencia de malla demostrada.

```sh
python3 gtwind.py estado
python3 gtwind.py simulacion-m12 --navegador --reproducir
python3 gtwind.py piloto --reproducir
```

Python estándar y Node existentes; no se instalan dependencias globales. `--navegador` usa Playwright/Chrome existentes y admite `GTWIND_NODE`, `GTWIND_NODE_PACKAGES` y `GTWIND_CHROME`. El HTML incluye fuentes y dos resultados principales; abre sin red. Permite cambiar condición, malla y trazador, calcular en un worker, detener, explorar tres vistas, recorrer el tiempo y descargar una instantánea JSON con huellas y validación física falsa. Cambiar ajustes invalida el resultado visible hasta recalcular.

## Historial y reproducción

Fuentes editables: Python + JSON para registro/campaña y JavaScript para cálculo/visor. La configuración fija por SHA-256 la geometría, red N4, base A6, solver previo y cinco STL. El ZIP incluye ese cierre y las pruebas, sin trasladar registros físicos. Se extrae en carpeta nueva y se ejecuta:

```sh
python3 cad/simulacion_m12_a9.py --reproducir
```

La prueba de reproducción comprueba huellas, borra resultados extraídos, ejecuta de nuevo siete cálculos y coteja seis artefactos byte a byte. Se archiva el ZIP anterior con huella antes de regenerar. Un fallo invalida las aprobaciones y el paquete actuales y registra `resultado=fallido`; los informes antiguos no acreditan el cambio.

`registro-ensayos.json` empieza vacío y nunca se sobrescribe si existe. Las pruebas con datos sintéticos sólo viven en carpetas temporales. Las fuentes y registros A8, E1 y Q3 se conservan; no se transfieren medidas M6 a M12. El informe de la ejecución actual decide si pasó.

## Continuación

El siguiente avance eléctrico sigue siendo resolver los bloques de Q4 en un circuito independiente y contrastar sus interfaces antes de banco. Para cerrar el efecto de aire hacen falta miniatura y velocidades/presión medidas, distribución real de gotas y condensado. Un futuro cálculo de cámara completa requiere incorporar y comprobar obstáculos y condiciones de contorno; esta entrega mantiene ese alcance pendiente de forma explícita.
