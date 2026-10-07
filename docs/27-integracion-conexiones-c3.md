# C3-M10 — Integración de conexiones y cinco boquillas

6 de octubre de 2026. Desarrollo solo digital. Primera versión: un único efecto con cinco salidas simultáneas.

M10 integra el distribuidor candidato N2 en la vitrina de **400 × 240 × 210 mm**, mediante una cuna atornillada al suelo y un marco desmontable. Cambia los cinco ramales a tubo nominal **6/4 mm**, conserva una alimentación común 6/4 y añade cinco boquillas rígidas sustituibles. M9 y N2 se conservan como antecedentes y entradas verificadas por hash; sus archivos no se modifican.

## Entrega

- [Visor completo y detalle del distribuidor](../outputs/c3-integracion-20261006/visor-vitrina.html).
- [Paquete autónomo M10](../outputs/c3-integracion-20261006/integracion-c3-m10.zip).
- [Verificación del montaje](../outputs/c3-integracion-20261006/verificacion-montaje.json).
- [Longitudes de estudio](../outputs/c3-integracion-20261006/recorridos.csv).
- [Modelo ensamblado](../outputs/c3-integracion-20261006/3d/vitrina-ensamblada.glb).

Hay **94 STL de montaje**, un cupón estándar fuera del montaje y **143 pares tornillo/tuerca M3**. Se conservan 56 STL M9 idénticos. No se trasladan las siete muestras específicas M9: sus pasos estrechos no representan M10. Los tres paneles de vidrio nominales y el espacio reservado a la miniatura se conservan; la miniatura sigue sin medir.

## Cambios geométricos

La cuna recibe el cuerpo y limita el movimiento lateral; el marco aprieta su perímetro seco y limita la salida vertical. Dos tornillos M3×35 anclan la cuna al suelo y dos M3×30 fijan el marco. Los cinco pares del módulo N2 se conservan. Las placas de retención capturan las bridas de sus seis cartuchos. El cuerpo y la tapa reciben dos pasos nuevos Ø3,6 en esquinas secas, separados de la cámara y los puertos; los tornillos no atraviesan el volumen húmedo modelado.

Los pasos verticales de tubo pasan a X=38 mm y Ø6,8 mm. Las cinco puntas conservan X=53 mm y sus alturas; las tres centrales se separan en Y para admitir tubos más gruesos:

| Ramal | Punta XYZ, mm | Entrada de boquilla XYZ, mm |
| --- | --- | --- |
| T1 | 53, 50, 135 | 38, 50, 100 |
| T2 | 53, 110, 115 | 38, 110, 80 |
| T3 | 53, 120, 145 | 38, 120, 110 |
| T4 | 53, 129,5, 170 | 38, 129,5, 135 |
| T5 | 53, 190, 135 | 38, 190, 100 |

Cada boquilla tiene una cola interior Ø3,2 mm y un codo corto interior Ø2 mm, radio de eje 8 mm y longitud de codo 33,566 mm. La guía partida captura una brida rígida de Ø6 mm. Las espigas exteriores 4,4–4,8 mm suponen inserción elástica en tubo de interior nominal 4 mm; **ese ajuste no se ha ensayado**. Un tubo comercial no puede identificarse solo por su diámetro: material, rigidez y radio permitido siguen pendientes.

Los tubos dejan al menos 8 mm rectos junto a cada conexión antes de iniciar una curva. La ruta T5 sube antes de cruzar el borde de la bandeja; la alimentación común rodea el vaso por el lado de la caja. La cuna evita el apoyo de la bandeja y deja una ventana para los herrajes de la tapa N2. La guía central baja tiene su anclaje desplazado para que la herramienta no quede tapada por la propia guía.

## Qué se comprueba

Las comprobaciones recargan los STL y el GLB exportados, revisan sus hashes, volúmenes cerrados, una sola componente por pieza, envolvente máxima de impresión de 180 mm y espacio exterior. Todas las piezas impresas y referencias físicas se comprueban por intersección de sólidos. Solo se admite el solape intencional entre cada tornillo y su propia tuerca; los pasos y envolventes auxiliares se distinguen de piezas físicas.

Se estudian tres radios por cada uno de los diez recorridos. El radio elegido es 10 mm para seis tubos y el heredado para cuatro recorridos LED. **Las diez rutas elegidas quedan libres**, también con 0,2 mm adicionales por lado y entre sí. Otros radios pueden rechazarse por cabida, interferencia o falta de tramo recto para la conexión y se conservan en el informe. La discretización tiene paso máximo 0,6 mm y ángulo máximo 4°; estos resultados pertenecen al modelo discretizado, no certifican tolerancias de fabricación.

Once envolventes Ø6,4 comprueban la inserción de 8 mm en seis espigas del distribuidor y cinco de boquilla, sin choque con otras piezas o rutas. Se excluye su propia espiga: el contacto elástico no está ensayado y esta comprobación no demuestra agarre ni sellado.

Cinco sondas recorren el interior completo de las boquillas y se comprueba captura axial de sus bridas en ambos sentidos. Se verifican carga lateral de las 19 tuercas afectadas, apoyo de cabeza y tuerca, y acceso para herramienta Ø6 mm en estados explícitos. Siete sondas de los pasos de aire principales permanecen libres. La entrada de aire del depósito es una cuestión distinta y todavía no está definida.

Las cinco tapas de guía y el marco se extraen localmente en banco, mediante 61 posiciones a paso 0,25 mm. Es una comprobación muestreada, no un barrido continuo certificado. La carga de tuercas usa envolventes continuas sobre el receptor suelto. La captura y extracción local de cartuchos N2 se documentó en N2; no se extrapola a su retirada inicial dentro de M10.

## Lectura de longitudes y reparto

Las longitudes CSV son líneas de eje entre los puntos de servicio. No incluyen inserción sobre espigas, reserva de mantenimiento ni todas las conexiones internas. **No son medidas de corte.** Los seis tubos están representados por envolventes macizas de espacio; los contactos elásticos y abrazaderas definitivas no están modelados ni validados.

[Comparación de aire seco](../outputs/c3-integracion-20261006/comparacion-reparto.json) usa las longitudes reales M10, pasos del cartucho N2, colas de boquilla y codos interiores Ø2. Aplica el mismo modelo de Poiseuille N1, con presión igual en las cinco puntas. Con las hipótesis de N1, la relación de caudal máximo/mínimo pasa de 3,94 en M9 a 1,43 en M10; esa comparación teórica no garantiza el reparto real de niebla. Omite pérdidas locales, cámara compartida, entrada de aire, humedad, gotas y fugas. La presión calculada corresponde a ese circuito idealizado; no es la presión disponible del ventilador ni una validación del efecto visible. No se ha simulado aerosol.

## Montaje y mantenimiento previstos

1. Cargar las tuercas en cada receptor suelto; revisar encaje con el cupón y componentes reales cuando estén disponibles.
2. Presentar la cuna al suelo y montar sus dos anclajes; completar esta operación con el suelo fuera de la base.
3. Preparar el distribuidor N2 en banco, con sus juntas y cartuchos. Colocarlo en la cuna y montar el marco.
4. Preparar las cinco guías y boquillas, instalar los tubos y completar el montaje del suelo.
5. Para limpiar el módulo, desconectar primero los tubos y retirar el conjunto siguiendo un procedimiento aún pendiente de verificar dentro de la vitrina. Para cargar tuercas de la tapa N2, retirar antes el marco y liberar el cuerpo.

No se declara validada la desconexión inicial ni la extracción del módulo con enlaces dentro de la vitrina. El estado en banco no demuestra que se pueda llegar a él con todo montado.

## Límites y siguiente cierre

**Sin fabricación liberada ni ensayos físicos.** Quedan entrada de aire definida al depósito, juntas y sellado, control de condensación, material y encaje del tubo, soporte de los recorridos, abrazaderas, holgura de servicio, resistencia de piezas y retirada inicial. El arnés completo y el paso del ventilador también siguen pendientes. C2-E6 permanece como propuesta eléctrica seca, pendiente de adaptación a C3.

Se entrega una [referencia aerodinámica M10 separada](../outputs/c3-integracion-20261006/referencia-aerodinamica-m10.json). A8 conserva M6 y sus registros: no usar automáticamente sus posiciones anteriores como si fueran M10.

Reconstrucción: Python con las dependencias de `cad/requirements.txt`; ejecutar `cad/generar_integracion_c3.py`, `tests/integracion_c3_test.py` y `cad/preparar_integracion_c3.py`. La prueba del visor requiere Node, Playwright y Chromium. El paquete incluye los insumos M9/N2 necesarios y se comprueba reconstruyendo en un directorio temporal, con los resultados M10 borrados antes de generar.
