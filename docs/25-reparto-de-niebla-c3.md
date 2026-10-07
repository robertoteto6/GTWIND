# GTWIND · C3-N1: reparto de niebla sobre M9

6 de octubre de 2026. El usuario confirma desarrollo solo digital y **un único efecto con las cinco boquillas juntas** para la primera versión. Las pruebas de una boquilla aislada se conservan como diagnóstico; no son modos del producto.

La mecánica vigente sigue siendo [C3-M9](24-distribuidor-y-boquillas-c3.md). N1 es un estudio de alimentación y reparto, sin piezas nuevas. [Informe de cálculo](../outputs/c3-reparto-20261006/LEEME.md) · [Resultados](../outputs/c3-reparto-20261006/analisis-reparto.json) · [Plan de medidas vacío](../outputs/c3-reparto-20261006/registro-reparto.json).

## Resultado que orienta el diseño

Con tubos interiores de 2 mm y la misma presión en las puntas, el modelo laminar de aire seco da **3,94 veces más caudal en T2 que en T5**. Usa las longitudes de eje verificadas de M9 y la resistencia de la alimentación común interior de 4 mm. No predice proporciones de niebla, porque no calcula gotas ni concentración.

Para que la salida más lenta alcance 0,30 m/s, el modelo necesita 22,12 Pa entre campana y puntas. Es una velocidad ilustrativa, no un requisito validado del efecto. Una alternativa con transporte interior de 4 mm y punta interior de 2 mm durante los últimos 20 mm reduce el cálculo a 6,33 Pa y la relación de caudales a 1,63. Esa alternativa omite adaptadores y pérdidas locales y **todavía no cabe de forma comprobada en M9**.

La presión disponible en las puntas se desconoce. Los 6,9 mmH₂O máximos del extractor no se pueden trasladar como succión de boquilla. [Ficha ARCTIC](https://www.arctic.de/media/2c/de/c6/1750758983/Spec_Sheet_P12_Pro_PST_EN.pdf). La comparación usa resistencias de Poiseuille y viscosidad de aire a 20 °C. [OpenStax](https://openstax.org/books/college-physics/pages/12-4-viscosity-and-laminar-flow-poiseuilles-law).

## Prioridad para la siguiente revisión mecánica

Desarrollar una **alimentación de mayor sección con puntas cortas desmontables**, empezando por entrada de aire definida en la campana, conexiones y pasos internos del distribuidor, con atención al ramal T5. Revisar la alimentación común junto con los ramales. Verificar después curvas, retención, estanqueidad y mantenimiento del conjunto. Reservar la selección por zonas para una versión posterior; la necesidad de transporte asistido se decidirá cuando se conozca la presión y el efecto.

Un ensayo aislado mejora al cerrar los demás ramales; no certifica el reparto de las cinco salidas. El registro preparado separa cinco condiciones individuales y una conjunta, con resultados vacíos. Cuando exista equipo: aire seco y medidas de presión/caudal, niebla con cámara vacía, niebla con miniatura y ciclos repetidos con vídeo. Medir llegada, 15–30 s de efecto, goteo y despejado; no deducirlos del tránsito de aire.

## Evidencia digital

Cuatro alternativas, tres velocidades por alternativa, nueve presiones exploratorias y sensibilidades de diámetro/presión. Ocho pruebas verifican conservación, simetría, red en serie, inversión de flujo, reparto, referencias M9 y regeneración sin sobrescribir medidas. El análisis guarda huellas de las entradas y rechaza referencias M9 incompatibles.

```sh
python3 cad/analizar_reparto_c3.py
python3 tests/reparto_c3_test.py
```

M9 conserva sus STL y el ZIP de entrega como instantánea anterior; este estudio se entrega por separado. A8 mantiene su referencia M6 y sus registros. No hay ensayos físicos ni revisión eléctrica nueva.
