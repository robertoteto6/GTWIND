# Aerodinámica aplicada al proyecto — GTWIND A7-C3

5 de octubre de 2026. [Abrir simulador enlazado](../../outputs/simulacion-humo-a7-20261005/simulador-humo.html) · [Configuración generada](../../data/simulacion-humo-a7.json) · [Enlace CAD](../../outputs/simulacion-humo-a7-20261005/enlace-proyecto.json) · [Matriz de ensayos](../../outputs/simulacion-humo-a7-20261005/matriz-ensayos.csv) · [Registro físico pendiente](../../outputs/simulacion-humo-a7-20261005/registro-ensayos.csv).

A7 conecta el cálculo con **C3-M5: la cámara, la reserva del coche y las cinco salidas montadas en el CAD**. Sirve para preparar posiciones y condiciones que puedan trasladarse al montaje y para registrar las futuras pruebas. Conserva cortes, sonda, trazas, biblioteca y estudios de malla/tiempo de [A6](historico-a6-c3.md). No modifica el solver físico ni certifica el montaje. La revisión mecánica vigente es [C3-M6](../20-caja-y-deposito-vitrina-40cm.md): su catálogo conserva las mismas envolventes de los tres vidrios, las cinco salidas y la reserva del coche que usa A7. Las piezas inferiores M6 y sus conexiones quedan fuera del modelo; el enlace sigue identificado y registrado como M5.

## Datos compartidos con la mecánica

`cad/preparar_simulacion_proyecto.py` lee `data/c3-servicios.json`, el catálogo M5 y su ficha de secciones. Obtiene las caras interiores de los vidrios y las puntas de las referencias de tubo. Comprueba revisiones, dimensiones y sección antes de generar A7. Se conservan los SHA-256 de esos archivos y de A6, que aporta el modelo paramétrico del coche.

| Referencia | Dimensiones del dominio · mm | Origen CAD global · mm |
| --- | --- | --- |
| **C3-M5 entre cristales** — predeterminado | 349 × 225 × 117 | [25,5; 7,5; 90] |
| C3 nominal — antecedente A4–A6 | 350 × 208 × 110 | [25; 16; 90] |

Coordenadas CAD = coordenadas locales + origen del dominio. La diferencia de 0,5 mm en x procede de los extremos de los paneles del catálogo. Cambiar de dominio conserva la punta y el centro/apoyo del coche en CAD; **no conserva el campo calculado**, porque cambia el volumen y prepara una nueva ejecución. La cámara visible es una caja rectangular registrada entre cristales, no una importación de toda la vitrina.

| Salida | Punta CAD global · mm | Punta local en M5 · mm |
| --- | --- | --- |
| Lateral izquierdo · 45 mm | [45; 50; 135] | [19,5; 42,5; 45] |
| Central · 25 mm | [45; 120; 115] | [19,5; 112,5; 25] |
| Central · 55 mm | [45; 120; 145] | [19,5; 112,5; 55] |
| Central · 80 mm | [45; 120; 170] | [19,5; 112,5; 80] |
| Lateral derecho · 45 mm | [45; 190; 135] | [19,5; 182,5; 45] |

Las posiciones se obtienen de `ref_tubo_*`, no de los pasos de alimentación: los pasos centrales están en Y=114/120/126, mientras las tres puntas centrales están en Y=120. **Usar esta salida** aplica su punta, dirección +x y diámetro interior nominal 2 mm. Los preajustes Morro/Techo/Lateral también usan estas referencias. Una posición, orientación o diámetro diferente se identifica como condición que requiere revisar el diseño de la guía; puede explorarse numéricamente sin atribuirla al montaje actual.

Las cinco guías no implican suministro simultáneo: cada cálculo y cada condición del plan tiene una salida activa. Alimentación, tubos completos, retención y sellado siguen pendientes en [M5](../19-luces-boquillas-y-pasos-40cm.md).

## Decidir posición del coche y caudal

El panel **Decisiones para el montaje** muestra una planta CAD con cámara, envolvente girada, reserva y puntas. La reserva del catálogo va de [55;47,5;94] a [335;192,5;184] mm. El frente inicial se apoya en X=55, el centro y en Y=120 y la base en Z=94. El perfil de carrocería continúa siendo supuesto; las dimensiones proceden del campo medido de M5 cuando exista, o de su estimación mientras sea nulo.

Los seis márgenes se comparan contra la reserva y la cámara. Un coche girado puede caber entre los cristales y aun así rebasar la reserva de montaje: la configuración inicial a 10° muestra ese caso. La interfaz informa del exceso sin bloquear el estudio del rediseño. **Cabida en la reserva no verifica colisiones con todas las piezas**, accesos, tolerancias, ruedas o apoyos medidos. La reserva es una envolvente del anteproyecto.

A U=0,30 m/s, la sección visible de 225×117 mm pide **28,431 m³/h ideales** de corriente, y equivale por continuidad a **0,34517 m/s medios** en la entrada nominal 208×110 mm. La referencia anterior a 0,30 m/s pedía 24,7104 m³/h. El caudal pequeño de la boquilla se informa por separado y se suma al balance ideal de salida. El informe conserva también el caudal de entrada calculado por el solver cuando existe.

Estos balances no describen uniformidad, pérdidas ni el punto de trabajo del ventilador instalado. **No convierten velocidad a PWM/RPM** y no trasladan el caudal libre publicado del fan al montaje. L/U es un tiempo característico de tránsito de la caja, no una predicción de llegada del aerosol ni despejado de la vitrina. El ciclo de 15–30 s del producto sigue requiriendo pruebas; el cálculo corto no lo valida.

## Preparar y registrar ensayos

La matriz contiene **18 condiciones propuestas**: para cada U=0,20/0,30/0,40 m/s, un control de cámara vacía con salida central de 55 mm y cinco condiciones con coche, una por salida. V=U es una hipótesis inicial, no una velocidad medida. Cada fila tiene un identificador y el control de su grupo; permite comparar la influencia del coche bajo iguales parámetros nominales.

**Preparar esta condición** aplica cámara, posición, corriente y salida. Conserva malla, duración, arranque y parámetros de precisión del usuario. También conserva un STL importado y sus dimensiones; si cambia la geometría, la ficha conserva los ajustes efectivos y puede dejar de coincidir con una condición estándar. El nombre de guardado se prepara con el identificador del plan. No se lanza una batería de 18 cálculos ni se da por realizado ningún ensayo.

1. Preparar control y salida elegida; calcular y guardar ambos resultados. Revisar residuo, caudal, resolución de ala y sensibilidad de malla/tiempo antes de interpretar diferencias.
2. Descargar la **ficha del montaje JSON/CSV**: coordenadas CAD, ajustes efectivos, márgenes, caudales, referencia mecánica y huellas de fuentes. El resultado JSON completo también incluye esa referencia. Un resultado A4–A6 importado conserva su cámara y archivo originales; no se convierte silenciosamente a M5.
3. Para pruebas físicas futuras, copiar el registro y anotar fecha, U/V medidas, tamaño de gota si se conoce, vídeo, visibilidad antes/sobre/detrás del coche, llegada, despejado, condensación, ruido y observaciones. Identificar miniatura y montaje medidos en observaciones y enlazar la ficha/resultado que se contrasta.
4. Registrar desviaciones respecto a la condición propuesta, incluida otra dirección, diámetro, geometría o duración. Un cálculo, una condición preparada y un vídeo son evidencias distintas.

`registro-ensayos.csv` nace con mediciones vacías y estado propuesto. **Regenerar no sobrescribe un registro existente**, incluso si contiene observaciones. La matriz sí se regenera desde las fuentes. Si se actualiza el diseño, conservar el registro de la configuración ensayada y contrastar sus coordenadas con la matriz nueva antes de reutilizar identificadores.

## Mantener el enlace actualizado

El HTML guarda una instantánea y funciona sin conexión; no vigila los archivos CAD mientras está abierto. Al regenerarlo, si cambió alguna fuente respecto a su SHA-256, el generador se detiene con una indicación para rehacer el enlace. El adaptador A7 admite C3-M5 y rechaza otras revisiones hasta revisar su registro.

```sh
python3 cad/preparar_simulacion_proyecto.py --revision A7-C3
python3 cad/generar_simulacion_humo.py
python3 tests/humo_proyecto_test.py
node tests/humo_proyecto_test.cjs
node tests/humo_proyecto_visor_test.cjs
GTWIND_TEST_OUTPUT="$PWD/outputs/simulacion-humo-a7-20261005" node tests/humo_visor_test.cjs
GTWIND_TEST_OUTPUT="$PWD/outputs/simulacion-humo-a7-20261005" node tests/humo_biblioteca_test.cjs
```

Playwright/Chrome: indicar `GTWIND_NODE_PACKAGES` y `GTWIND_CHROME` si hace falta. El enlace usa Python estándar y JSON del CAD, sin regenerar la mecánica ni requerir sus bibliotecas. La fuente A7 generada es `data/simulacion-humo-a7.json`; editar fuentes mecánicas implica verificar/regenerar antes de continuar. A1–A6 y los registros previos se conservan.

## Comprobaciones y límites

[Pruebas de enlace CAD](../../outputs/simulacion-humo-a7-20261005/verificacion-enlace-cad.json): coordenadas interiores, cinco puntas, 18 condiciones/controles, rechazo de fuentes incompatibles y preservación de registros. [Pruebas de proyecto](../../outputs/simulacion-humo-a7-20261005/verificacion-proyecto.json): ida/vuelta de dominios, reserva girada, coincidencia de punta/dirección/diámetro, balances y cálculo real corto con la caja nueva. [Pruebas de interfaz](../../outputs/simulacion-humo-a7-20261005/verificacion-proyecto-visor.json): fichas/CSV, condiciones, importación A6, bloqueo durante cálculo y pantallas 360–1440 px, sin errores ni red. También pasan las suites del visor y de biblioteca.

[Ejemplo de ficha del montaje](../../outputs/simulacion-humo-a7-20261005/ejemplo-ficha-montaje.json) · [CSV de ficha](../../outputs/simulacion-humo-a7-20261005/ejemplo-ficha-montaje.csv) · [Ejemplo calculado en la nueva cámara](../../outputs/simulacion-humo-a7-20261005/ejemplo-resultado-calculado.json).

Se calculan únicamente caja rectangular y coche. **Se excluyen plenums, enderezador, rejilla, mástiles, iluminación, apoyos, conductos, curvas de tubos y pérdidas del ventilador**. No se valida física ni electrónicamente M5/E6, no se cambia firmware y no se simula alimentación del aerosol. Geometría del coche supuesta, sin turbulencia resuelta, evaporación o densidad óptica; presión sin tensión viscosa ni Cd/Cl físicos. El enlace da coherencia dimensional y permite preparar ensayos, sin resolver esos límites del modelo.

[Método físico A4](historico-a4-c3.md) · [Repetibilidad A5](historico-a5-c3.md) · [Inspección A6](historico-a6-c3.md).
