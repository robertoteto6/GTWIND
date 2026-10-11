# Orientación de T2 y continuidad de trazas · A11-C3

9 de octubre de 2026. Continúa A10 comparando inclinación de la boquilla central baja con cinco fuentes simultáneas. M12/N4 y C3-E1 siguen vigentes. Posiciones y orientaciones propuestas, sin modificación del montaje ni fabricación liberada. Niebla OFF.

Se comparan siete distribuciones: M12 horizontal, control de altura +10 mm de A10, inclinaciones +5°, +10° y +15° sin elevar la punta, y altura +10 mm con +5° o −5°. Positivo significa hacia arriba. T1/T3/T4/T5, coche supuesto, caudales N4 K2, interiores y colas se conservan. Cambiar dirección es una hipótesis de cálculo: no se ha rediseñado el codo, sus soportes ni sus tubos.

El nuevo solucionador conserva el método de A9 en un archivo independiente. Generaliza la dirección de cada fuente y emite sobre un disco perpendicular al eje propuesto. Comprueba normalización, rango angular, caudal individual, balance y convergencia de presión. El control +X se contrasta con campos calculados por A9; las fuentes y entregas A8/A9/A10 permanecen idénticas. Una dirección inválida detiene el cálculo.

La campaña principal mantiene U=0,30 m/s, nx=32, radio de regularización de 12 mm, preparación de 0,15 s y emisión de 1,5 s. Se recalculan referencia, control H10 y dos alternativas de cribado con nx=24/48, U=0,20/0,40 y radio de 18 mm: 27 condiciones. El criterio de cribado conserva proximidad en diez secciones, llegada trasera y contactos, sin seleccionar diseño definitivo. Las magnitudes son calculadas; presión, miniatura, gotas y velocidad medida siguen en `null`.

```sh
python3 gtwind.py orientacion-trazas --navegador --reproducir
```

La salida independiente `outputs/orientacion-trazas-a11-20261009/` incluye comparación, condiciones con trayectorias, visor sin red, pruebas actuales y ZIP con fuentes y SHA-256. La reconstrucción en carpeta vacía borra resultados y recalcula los seis artefactos deterministas. Las pruebas de permisos inválidos y registros con `null`/cero se ejecutan en carpetas temporales. Un fallo retira paquete y aprobaciones actuales y conserva el ZIP anterior con huella.

Este modelo no resuelve el chorro Ø2 mm, los obstáculos completos del montaje, aerosol o visibilidad. Sensibilidad no demuestra convergencia de malla ni validación física. El informe actual indica si la orientación merece seguir estudiándose; antes de fijarla hacen falta miniatura medida, rutas/pérdidas recalculadas y CAD con encaje y mantenimiento comprobados. P7 permanece aplazado.
