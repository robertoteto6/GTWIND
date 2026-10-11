# Mejorar aire y trazas antes del CAD · A10-C3

9 de octubre de 2026. El usuario prioriza **aire y trazas alrededor del coche** antes de continuar la migración paramétrica. Se aplaza el borrador de mástiles P7; no se registra como entrega. M12/N4 y C3-E1 siguen vigentes. Niebla OFF y fabricación sin liberar.

## Problema de diseño y alternativas concretas

El registro A9 sitúa el coche supuesto a sólo 2 mm después de las puntas. En la ventana calculada, la salida central baja T2 registra contactos con el sólido voxelizado y sus muestras no alcanzan la salida de cámara. Esto justifica comparar posiciones antes de consolidar mástiles y guías, pero no acredita pérdida de niebla real.

A10 recalcula ocho distribuciones con cinco boquillas simultáneas: referencia; T2 elevada 10, 20 y 40 mm; coche desplazado 20 mm hacia atrás; dos combinaciones de altura y separación; y un control con T2 elevada 60 mm para detectar trazas que pasan demasiado lejos del cuerpo. Conserva dirección +X, puntas Ø2 mm y caudales secos N4 K2 en orden T1–T5. Las colas no cambian. Elevar T2 cambia únicamente la posición impuesta en este modelo: su tubo, resistencia, orientación y soportes CAD siguen pendientes.

Las posiciones del coche quedan dentro de su reserva nominal. Esto sólo comprueba la envolvente supuesta, no la miniatura medida ni apoyos, mantenimiento o encaje real. Cada alternativa se etiqueta como posición propuesta; los resultados A9 y A8 se conservan íntegros.

## Qué se compara

La comparación principal usa U=0,30 m/s, malla longitudinal 32, radio de regularización 12 mm, 0,15 s de preparación y 1,5 s de emisión. Se contabilizan 54 muestras numéricas por salida. Para comparar alcance se usa una cohorte de 18 muestras por salida nacidas al menos un segundo antes del fin; incluye las que contactaron antes, evitando seleccionar sólo supervivientes.

La proximidad se describe mediante diez tramos longitudinales: presencia de muestras exteriores a ≤15 mm de la sección YZ del cuerpo supuesto. La distancia excluye ruedas, espejos y ala; es un indicador geométrico de cribado, no distancia exacta a toda la carrocería, permanencia de humo ni densidad óptica. La zona trasera empieza en el 90 % de la longitud supuesta. Un trazador sin contacto pero lejos del coche no gana por esa condición sola.

Se ordenan las propuestas por tramos próximos de T2, llegada a zona trasera, contactos totales y menor cambio. Los dos primeros son candidatos para estudiar, **no un diseño definitivo ni una elección física validada**. La referencia y ambos candidatos se recalculan además en mallas 24/48, U=0,20/0,40 m/s y radio 18 mm. En total son 23 condiciones actuales; las sensibilidades cambian un factor cada vez, sin cubrir todas las combinaciones.

Todas las ejecuciones comprueban conservación individual de caudal, contabilidad de muestras, convergencia del solucionador de presión, balance <1e-5 y residuo <2e-5. Esto no demuestra convergencia de malla ni validez física. El solver histórico se conserva sin cambios. El chorro Ø2 mm no queda resuelto; caja y coche son simplificados, sin plenums, enderezador, rejilla, mástiles, luces, pérdidas del ventilador o realimentación de presión a N4. No se predice visibilidad, aerosol, evaporación, condensado o tiempo de despejado.

## Entrega y reproducción

Fuentes editables Python + JSON + JavaScript. Salida independiente `outputs/mejora-trazas-a10-20261009/`: comparación, decisión con diseño seleccionado `null`, todos los cálculos, visor sin red, verificaciones y ZIP con entradas fijadas y manifiesto SHA-256. El informe generado contiene resultados actuales y sensibilidad por candidato.

```sh
python3 gtwind.py estado
python3 gtwind.py mejora-trazas --navegador --reproducir
```

El paquete también permite ejecutar `python3 cad/mejora_trazas_a10.py --reproducir` en carpeta nueva con Python y Node existentes, sin instalar dependencias globales. La reproducción elimina resultados extraídos, vuelve a calcular las 23 condiciones y compara seis artefactos byte a byte. Un permiso inválido inyectado exclusivamente en carpeta temporal debe rechazar la entrega, retirar aprobaciones y conservar el ZIP anterior con huella. Los registros existentes, incluidos `null` y cero, se cotejan antes y después; no se añaden lecturas ficticias al proyecto.

## Siguientes decisiones de diseño

Medir miniatura y posición antes de fijar alturas definitivas. Estudiar orientación de T2 y uniformidad de entrada/salida, incorporando obstáculos reales del montaje. Comprobar CAD, rutas y pérdidas del candidato elegido antes de parametrizar sus soportes. La presión disponible y distribución real de gotas siguen desconocidas. Esta entrega mejora la base para decidir el diseño y no modifica ni libera el montaje.
