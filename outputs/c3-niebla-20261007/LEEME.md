# C3-N3 · Niebla y distribución sobre M11

7 de octubre de 2026. Cinco salidas simultáneas; estudio digital con propuestas sin integrar en CAD.

[Abrir visor](visor-niebla.html) · [Guía completa](../../docs/29-niebla-y-equilibrado-c3.md) · [Resultados](analisis-niebla.json) · [Comparación](comparacion.csv) · [Registro de ensayos](registro-ensayos.json).

Colas candidatas de 13 mm: 1.80, 2.00, 2.20, 2.50, 3.20 mm de interior para T1–T5, con salida y codo Ø2 conservados. No son STL ni cotas liberadas.

En el caso sintético K2 y entrada propuesta Ø4 × 20 mm: mayor/menor caudal 1.009×, 6.477 Pa necesarios para una salida mínima supuesta de 0,30 m/s, 0.284 L/min de aire portador. La presión disponible no está medida.

Los tiempos volumen/caudal describen sustitución de aire a régimen, no llegada de niebla. El registro contiene nueve pruebas con cinco salidas abiertas y se conserva al regenerar. No se predicen visibilidad ni condensación, y no se habilita el firmware.

```sh
python3 cad/analizar_niebla_n3.py
python3 tests/niebla_n3_test.py
python3 cad/preparar_niebla_n3.py
python3 cad/empaquetar_niebla_n3.py
python3 tests/niebla_n3_reproduccion_test.py
```
