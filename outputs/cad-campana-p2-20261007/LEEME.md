# Campana paramétrica candidata C3-P2

7 de octubre de 2026. Referencia conservada: C3-M12/N4 con electrónica C3-E1.

P2 continúa el piloto de boquillas P1 con la campana del depósito. Reconstruye como sólido CadQuery el cuerpo, la cámara interior, cuatro asientos avellanados, los pasos secos y del transductor, la salida lateral y la entrada de aire Ø4 × 30 mm. La fuente editable es Python + JSON; STEP intercambia el sólido, STL y GLB sirven para exportación e inspección. No sustituye piezas del montaje vigente.

## Fuentes y unidades

`data/campana-m12-referencia.json` conserva las cotas nominales reconstruidas de M6, M9, M10 y M11; la entrada y fijaciones se heredan de M12 mediante `cad/proyecto.py`. `data/cad-campana-p2.json` fija huellas de esa referencia, generadores históricos, configuraciones de servicios y escena M12. La resolución comprueba también las huellas de las 97 piezas del catálogo M12 antes de generar. P2 sólo permite ajustar la precisión de exportación: una modificación dimensional requiere una nueva revisión y nuevas comprobaciones.

STEP/STL conservan las coordenadas de montaje M12 en mm. GLB usa metros con conversión explícita. Las dimensiones de vaso, tubos y herrajes son nominales; no son mediciones ni validación física. Nivel máximo de agua medido: desconocido (`null`).

## Generación reproducible

Con el entorno `.venv-cad` fijado en `cad/requirements-piloto.lock.txt`:

```sh
python3 gtwind.py estado
python3 gtwind.py campana --navegador --reproducir
```

El lanzador encuentra el entorno local. `--navegador` usa los mismos ajustes `GTWIND_NODE`, `GTWIND_NODE_PACKAGES` y `GTWIND_CHROME` de P1; sin esa opción el informe declara que el visor no se ha comprobado. No instala dependencias ni navegadores automáticamente.

La salida propia `outputs/cad-campana-p2-20261007/` contiene STEP, STL, GLB, catálogo con huellas, parámetros resueltos, visor sin red, informes y ZIP con fuentes e inputs suficientes. El ZIP puede extraerse en una carpeta vacía y regenerarse con el entorno CAD. No sobrescribe la entrega P1 ni M12. Antes de regenerar P1 o P2, el lanzador conserva automáticamente el ZIP anterior en `outputs/historico/`, identificado por su SHA-256 y acompañado de un índice JSON. Sus fuentes e informes históricos quedan dentro del ZIP; no se usan como aprobación del cambio actual.

## Comprobaciones y alcance

La ejecución de esta entrega obtiene una envolvente de **84 × 107 × 10 mm**, un sólido STEP de **27 027,646 mm³** y una diferencia simétrica con M12 del **0,052763 %**. No detecta interferencias con las otras 96 piezas, 414 referencias físicas ni las dieciocho galgas de servicio. Pasan los cuatro pasos interiores y las 81 posiciones de extracción. El visor pasa cinco vistas en pantallas de 320, 390, 768 y 1360 px, sin errores ni solicitudes de red. Se conservan los catorce registros existentes; la reconstrucción desde ZIP reproduce cotas y volumen. Estos resultados son digitales; las limitaciones físicas se detallan a continuación.

- Un sólido válido; STEP recargado, STL cerrado y volumen concordante dentro del 0,5 %. Dimensiones STEP/STL y paridad GLB, incluida la conversión de unidades.
- Envolvente comparada con M12, límite de 0,025 mm. Diferencia simétrica de volumen añadido y retirado con límite digital del 0,5 %; no es una tolerancia de fabricación.
- Cuatro pasos comprobados con sondas de 0,2 mm de margen radial y testigos mayores que detectan pared. Cámara central libre, excluyendo el resalte intencionado del paso seco.
- Interferencias frente a las otras 96 piezas y referencias físicas del montaje M12; cuatro fijaciones nominales conservadas. Dieciocho servicios con galga radial de 0,2 mm frente a la campana.
- Extracción vertical de 20 mm en 81 posiciones a intervalos de 0,25 mm, en el mismo estado de servicio declarado para M12: suelo, puentes, zócalos y enlaces retirados, cuatro pares de fijación propios fuera. Vaso, bandeja, base y electrónica permanecen. Es un muestreo geométrico, no un barrido continuo ni comprobación de flexión o de la desconexión inicial.
- Reconstrucción desde ZIP en carpeta temporal, comprobando volumen y cotas, recalculando interfaces, conservando registros con cero y `null`, rechazando fuentes alteradas antes de modificar salidas y suprimiendo ZIP/aprobaciones anteriores ante un fallo geométrico. Los datos ficticios de estas pruebas sólo existen en carpetas temporales.

Los informes de la ejecución actual son la evidencia de la entrega. Un fallo elimina el ZIP y escribe un resultado fallido. La comprobación de interfaces corresponde a la sustitución nominal de la campana para análisis; P2 sigue siendo candidato independiente, no un nuevo montaje M13.

Sellado, material y juntas, nivel de agua, salpicaduras, condensado, diámetro impreso, flexión y ensayos físicos siguen pendientes. No hay compras ni cambios de firmware; fabricación no liberada y niebla OFF. El siguiente incremento puede estudiar la protección frente a salpicaduras cuando se defina la envolvente del transductor y el rango de nivel de agua.
