# GTWIND A8-C3 · Simulación y cuaderno de pruebas C3-M6

5 de octubre de 2026. Abrir `simulador-humo.html` con JavaScript. Funciona sin red.

Cámara 349×225×117 mm y cinco salidas registradas directamente desde M6. El cuaderno conserva repeticiones, U/V medidas, gota si se conoce, llegada/despejado, vídeo y observaciones; compara velocidades y prepara cálculos con esas medidas y geometría nominal. JSON de ficha y resultado conservan el ensayo aplicado. Cambiar ajustes retira ese enlace.

El cuaderno se guarda en este navegador y se exporta/importa como CSV/JSON. No escribe automáticamente en los archivos del proyecto. Exportar copias antes de cambiar equipo o limpiar el navegador. Registros A7 conservan M5 y no se aplican directamente como M6.

`matriz-ensayos.csv/json`: 18 condiciones propuestas. `registro-ensayos.csv`: plantilla física vacía, no sobrescrita al regenerar. `enlace-proyecto.json`: referencias CAD y huellas de fuentes.

Los archivos con SINTETICO/SINTETICAS contienen datos ficticios de prueba, no mediciones físicas. No se cargan en el cuaderno inicial. `ejemplo-resultado-calculado.json` es también un cálculo numérico exploratorio.

Modelo limitado a caja rectangular y coche supuesto. Sin plenums, servicios, pérdidas del ventilador, despejado tras cortar niebla, Cd/Cl físicos o conversión a PWM/RPM. Firmware sin cambios. [Guía y pruebas](../../docs/aerodinamica/README.md).
