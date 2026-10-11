# Aerodinámica y pruebas del proyecto — GTWIND A8-C3

**Prioridad de diseño del 9 de octubre de 2026:** [A10-C3](../42-mejora-aire-y-trazas-a10.md) compara altura de T2 y posición del coche supuesto antes de continuar la parametrización. Ocho alternativas y 23 cálculos con sensibilidad; posiciones propuestas sin CAD ni visibilidad validados. [Abrir comparador A10](../../outputs/mejora-trazas-a10-20261009/visor-comparacion.html). A8/M6 y A9/M12 conservan sus fuentes y resultados.

**Continuación del 9 de octubre de 2026:** [A9-C3](../38-flujo-m12-cinco-boquillas-a9.md) crea un estudio independiente para cámara y puntas M12 con las cinco salidas juntas, controles y sensibilidad. [Abrir A9](../../outputs/simulacion-m12-a9-20261009/visor-m12.html). La documentación A8 que sigue conserva su referencia M6; sus resultados y registros no se han trasladado a M12.

5 de octubre de 2026. [Abrir simulador A8](../../outputs/simulacion-humo-a8-20261005/simulador-humo.html) · [Configuración](../../data/simulacion-humo-a8.json) · [Enlace CAD M6](../../outputs/simulacion-humo-a8-20261005/enlace-proyecto.json) · [Matriz](../../outputs/simulacion-humo-a8-20261005/matriz-ensayos.csv) · [Plantilla física](../../outputs/simulacion-humo-a8-20261005/registro-ensayos.csv).

A8 registra directamente la cámara, reserva y salidas del montaje de referencia **C3-M6** y añade un **cuaderno de pruebas reales**. Conserva medidas y repeticiones, compara velocidades previstas y observadas y prepara cálculos con U/V medidas. Ayuda a documentar cambios de boquilla, suministro, colocación y futuros ajustes del control; no convierte el caudal ideal a PWM/RPM. No hay ensayos físicos precargados, y registrar medidas no valida automáticamente el modelo.

La mecánica vigente es [C3-M12/N4](../30-entrada-aire-y-boquillas-c3.md), continuación de M11 con entrada de aire y colas candidatas: puntas centrales Y=110/120/129,5 y X=53. El estudio [C3-N3](../29-niebla-y-equilibrado-c3.md) usa esas posiciones para comparar reparto y preparar pruebas de cinco salidas; N4 recalcula la red para M12. A8 conserva las condiciones y medidas M6 y calcula una salida activa; N3 no adapta su solver ni traslada medidas entre montajes. Las referencias [M10](../../outputs/c3-integracion-20261006/referencia-aerodinamica-m10.json) y [M9](../../outputs/c3-distribucion-20261006/referencia-aerodinamica-m9.json) permanecen separadas.

## Referencias del montaje

El adaptador lee `data/c3-modulos.json`, el catálogo M6 y sus secciones. Deriva la caja entre caras interiores de los cristales y puntas `ref_tubo_*`, comprueba revisiones/dimensiones/sección y conserva SHA-256. A6 aporta la carrocería paramétrica y A7 identifica registros históricos. No importa los módulos inferiores al cálculo.

| Dominio | Cámara · mm | Origen CAD · mm |
| --- | --- | --- |
| M6 entre cristales | 349 × 225 × 117 | [25,5; 7,5; 90] |
| Nominal, antecedente A4–A6 | 350 × 208 × 110 | [25; 16; 90] |

| Salida | Punta CAD · mm | Punta local M6 · mm |
| --- | --- | --- |
| Lateral izquierdo · 45 mm | [45; 50; 135] | [19,5; 42,5; 45] |
| Central · 25 mm | [45; 120; 115] | [19,5; 112,5; 25] |
| Central · 55 mm | [45; 120; 145] | [19,5; 112,5; 55] |
| Central · 80 mm | [45; 120; 170] | [19,5; 112,5; 80] |
| Lateral derecho · 45 mm | [45; 190; 135] | [19,5; 182,5; 45] |

Las puntas centrales comparten Y=120; los pasos Y=114/120/126 no son las puntas. Se calcula **una salida activa**, dirección nominal +x y diámetro interior 2 mm. Alimentaciones completas pendientes en [M6](../20-caja-y-deposito-vitrina-40cm.md).

Conserva planta CAD, envolvente girada contra reserva [55;47,5;94]–[335;192,5;184], transformación de coordenadas, cortes, sonda, trazas, biblioteca y sensibilidad numérica. Cambiar de dominio conserva coordenadas CAD y prepara un campo nuevo. Cabida en la reserva no comprueba todas las colisiones o tolerancias.

## Registrar y reutilizar las pruebas

La matriz tiene 18 condiciones `A8-M6-*`: U=0,20/0,30/0,40 m/s, cinco salidas con coche y control vacío central de 55 mm por velocidad. V=U es una hipótesis.

1. Seleccionar la condición en **Cuaderno de pruebas reales**. Introducir fecha y describir montaje, miniatura, posición e instrumento/método. Posiciones y coche de referencia son los del plan nominal; anotar diferencias del montaje real.
2. Introducir medidas disponibles: U media de cámara, V de salida, gota si se conoce, llegada/despejado, vídeo, visibilidad, condensación, ruido y observaciones. **Vacío es desconocido; cero es una medida de cero**. Una gota medida debe ser positiva: el trazador ideal 0 µm del solver no es una gota medida.
3. **Guardar nuevo ensayo** añade un identificador independiente. Las repeticiones conservan ensayos anteriores. Cada registro guarda ajustes nominales, revisión, control/salida y huellas de fuentes.
4. Seleccionar un registro para comparar U/V con las previstas. El caudal equivalente usa U y sección: requiere una **media de sección**, no una lectura puntual. Los tiempos se muestran tal como se registraron; no ajustan el solver.
5. **Preparar cálculo con estas medidas** requiere fecha, montaje/método y U/V. Aplica velocidades y gota si se conoce, con geometría nominal del plan. Conserva malla, duración, arranque, paso y regularización. Retirar antes cualquier STL: el registro no describe su geometría. Medidas fuera de rango se conservan y comparan, pero no se recortan para simularlas.
6. Calcular y descargar resultado o ficha JSON. `ensayo_fisico_referencia` conserva registro y ajustes efectivos, con validación física falsa. Cambiar ajustes retira ese enlace; el ensayo sigue guardado. El CSV de ficha contiene balance/coordenadas; las medidas se exportan con el cuaderno CSV.

Definir llegada con una marca reproducible en el vídeo, y despejado con el instante de corte y criterio de desaparición. El modelo emite continuamente durante el cálculo y **no predice el despejado al cortar niebla**; el ciclo de producto de 15–30 s sigue pendiente de pruebas.

## Compartir y recuperar datos

El cuaderno usa almacenamiento local `gtwind-cuaderno-ensayos-v1`, sin escribir en el CSV del proyecto ni sincronizar equipos. **Exportar JSON** conserva instantáneas; **CSV** facilita trabajar en hojas de cálculo e incluye ajustes/fuentes como columnas JSON. Exportar copias antes de cambiar equipo, ubicación del HTML o limpiar el navegador.

La importación valida el archivo completo antes de añadir registros. Omite filas sin medidas/observaciones y duplicados iguales. Un identificador con datos diferentes rechaza toda la importación sin sustituir ensayos. CSV A7 conserva **M5**, consultable/exportable pero no aplicable directamente a M6. Registrar el montaje M6 por separado.

Las filas CSV se contrastan con condición y coordenadas; columnas desconocidas/referencias incompatibles se rechazan para evitar perder contexto. A8 exporta instantáneas. CSV A7 originales usan la referencia A7 incluida: conservar el original si se habían cambiado nominales/posiciones. JSON conserva su propia instantánea; fuentes diferentes de las actuales impiden aplicar automáticamente sus medidas.

Antes de guardar, se relee el almacenamiento para incorporar registros de otra pestaña ya guardados. Si falla o el original es incompleto, nuevos registros quedan en memoria y se pide exportarlos; el original no se sobrescribe. **Recuperar original local** descarga el texto incompleto cuando existe. No se eliminan ensayos desde este cuaderno.

`registro-ensayos.csv` es una plantilla con medidas vacías: **regenerar no reemplaza un archivo existente**. Matriz/configuración sí se regeneran. Al cambiar montaje, preservar el registro ensayado y revisar referencias antes de reutilizar medidas.

## Balances y alcance

A U=0,30 m/s: **28,431 m³/h ideales** de corriente, equivalentes a **0,34517 m/s medios** en entrada 208×110 mm. Boquilla informada por separado. L/U es tránsito característico, distinto de llegada/despejado observados. No determina uniformidad, pérdidas o punto del ventilador instalado.

Solo caja rectangular y coche supuesto. Se excluyen plenums, enderezador, rejilla, mástiles, luces, apoyos, módulos inferiores, conductos, pérdidas del ventilador, turbulencia resuelta, evaporación y densidad óptica. Sin Cd/Cl físicos ni geometría medida de miniatura; presión sin tensión viscosa. No cambia firmware E6 ni valida montaje, agua, niebla o electrónica.

## Reproducción y comprobaciones

```sh
python3 cad/preparar_simulacion_proyecto.py --revision A8-C3
python3 cad/generar_simulacion_humo.py
python3 tests/humo_cuaderno_test.py
node tests/humo_cuaderno_test.cjs
node tests/humo_cuaderno_visor_test.cjs
GTWIND_TEST_OUTPUT="$PWD/outputs/simulacion-humo-a8-20261005" node tests/humo_visor_test.cjs
GTWIND_TEST_OUTPUT="$PWD/outputs/simulacion-humo-a8-20261005" node tests/humo_biblioteca_test.cjs
```

Python estándar; navegador de pruebas Playwright/Chrome mediante `GTWIND_NODE_PACKAGES` y `GTWIND_CHROME`. Fuentes con SHA-256 cambiado impiden generar HTML y señalan cómo rehacer el enlace. HTML sin red, instantánea que no vigila CAD mientras está abierto. Preparación por defecto A8; A7 requiere `--revision A7-C3`.

[Enlace M6/preservación CSV](../../outputs/simulacion-humo-a8-20261005/verificacion-enlace-cad.json) · [Cuaderno](../../outputs/simulacion-humo-a8-20261005/verificacion-cuaderno.json) · [Interfaz/persistencia](../../outputs/simulacion-humo-a8-20261005/verificacion-cuaderno-visor.json) · [Cálculo/STL](../../outputs/simulacion-humo-a8-20261005/verificacion-visor.json) · [Biblioteca/estudios](../../outputs/simulacion-humo-a8-20261005/verificacion-biblioteca.json).

[Cuaderno SINTÉTICO de prueba](../../outputs/simulacion-humo-a8-20261005/ejemplo-cuaderno-SINTETICO.json) · [CSV sintético](../../outputs/simulacion-humo-a8-20261005/ejemplo-cuaderno-SINTETICO.csv) · [Cálculo con medidas SINTÉTICAS](../../outputs/simulacion-humo-a8-20261005/ejemplo-resultado-medidas-SINTETICAS.json). Verifican intercambio; **no son ensayos físicos y no se precargan**.

[Enlace A7](historico-a7-c3.md) · [Inspección A6](historico-a6-c3.md) · [Repetibilidad A5](historico-a5-c3.md) · [Método físico A4](historico-a4-c3.md).

## Diagnóstico A12-C3

A12 estudia el circuito completo M12; A8 conserva su geometría histórica M6. [Guía A12](../45-circuito-aire-a12.md). La aprobación depende del registro de comprobaciones actual; M12/N4 y E1 siguen vigentes, fabricación sin liberar y niebla OFF.

## Revisión candidata A13-C3

A13 compara el circuito M12 de A12 con una entrada frontal directa, una salida a todo el ancho y ambas, en una sola malla y con el mismo cálculo. [Guía A13](../47-revision-circuito-aire-a13.md). Vale lo que diga el registro de comprobaciones actual; M12/N4 y E1 siguen vigentes, sin diseño seleccionado, fabricación sin liberar y niebla OFF.
