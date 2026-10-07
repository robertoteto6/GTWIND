# GTWIND · C3-R1: recorridos de cables y tubos sobre M8

6 de octubre de 2026. **Referencia mecánica conservada: C3-M8**, 400 × 240 × 210 mm, Huracán Performante 1:18, vidrio sin marcos. R1 es un estudio de conexiones y espacio; no añade una revisión de piezas impresas.

[Visor 3D](../outputs/c3-recorridos-20261006/visor-recorridos.html) · [Plano](../outputs/c3-recorridos-20261006/recorridos.svg) · [Resultados CSV](../outputs/c3-recorridos-20261006/recorridos.csv) · [Informe completo](../outputs/c3-recorridos-20261006/verificacion-recorridos.json) · [Paquete](../outputs/c3-recorridos-20261006/estudio-recorridos-c3-r1.zip).

## Resultado del siguiente paso

Se han asignado provisionalmente cuatro canales a las luces y cinco a las boquillas, y trazado **nueve candidatos entre puntos de servicio**, incluyendo curvas circulares. Las cuatro rutas LED quedan libres frente a piezas, herrajes y reservas de componentes M8, también con una galga que aumenta 0,2 mm el radio exterior. Sus envolventes nominales no chocan entre sí. **Los cinco candidatos de tubo se rechazan por interferencias**, y diez pares de sus rutas se cruzan entre sí. Dibujarlos completos ha localizado limitaciones que los tramos locales M8 no comprobaban.

Estos recorridos no forman todavía un arnés instalado: faltan el interior de caja, los terminales/pads reales, conectores, distribución de niebla, bucles de mantenimiento y fijación axial. La asignación no cambia el catálogo M8 ni sus reservas originales. No se ha comprado, medido ni ensayado material.

![Cuatro rutas LED nominalmente libres y cinco candidatos de tubo con interferencias](../outputs/c3-recorridos-20261006/visor-preview.png)

## Luces: cuatro ramales independientes

| Ruta | Canal provisional | Paso del suelo · mm | Longitud curva a R=8 mm |
| --- | --- | --- | ---: |
| LED-1-1, frontal entrada | C-F1 | X=38; Y=19,75 | 324,4 mm |
| LED-1-2, frontal salida | C-F2 | X=271; Y=19,75 | 362,2 mm |
| LED-2-1, trasero entrada | C-R1 | X=38; Y=220,25 | 432,5 mm |
| LED-2-2, trasero salida | C-R2 | X=271; Y=220,25 | 470,4 mm |

Cada ramal reserva un mazo **Ø2,4 mm**, dos conductores, con redes `+12V_LED` y `LED_NEG_CONMUTADO`, tomadas del documento E6. Las cuatro tiras se proponen en paralelo tras FLED y comparten el mando eléctrico existente; no se añaden cuatro salidas independientes ni se cambia el firmware. La distribución interna, sección y terminales de potencia continúan pendientes.

Los dos pasos de entrada precisan un **descentrado del cable de 0,4 mm hacia −X**: eje X=37,6 dentro del taladro nominal X=38. Debajo de Z=86 el labio del zócalo empieza en X=39 y toca un mazo centrado de Ø2,4. El tramo M8 comenzaba en Z=86 y no alcanzaba este obstáculo. El cable descentrado y su galga Ø2,8 pasan en el modelo. El diámetro libre final con pasamuros y la tolerancia impresa deben verificarse; no se atribuye esta holgura a una pieza comercial.

Los ramales hacia las luces de salida bajan a Z=56 antes de subir por los pasos de los puentes laterales. Los traseros rodean la caja por su derecha y suben después del puente central, evitando atravesar el ventilador. Se ha separado su cruce con los ramales de entrada mediante alturas distintas, manteniendo libres las cuatro envolventes entre sí. La galga se contrasta contra piezas y referencias; no se declara una separación mínima certificada entre mazos.

**Las longitudes son distancias entre puntos de servicio**, desde el exterior de la salida lateral de caja hasta la terminación previa a la tira. Excluyen recorrido interior, soldadura, conectores y reserva para retirar el suelo. No son longitudes de corte: el CSV deja esa columna vacía.

## Tubos: conexiones localizadas, candidatos rechazados

| Canal provisional | Destino CAD | Paso del suelo | Longitud candidata a R=8 mm |
| --- | --- | --- | ---: |
| T1 | Lateral Y=50, altura 45 | [51,5;50] | 323,1 mm |
| T2 | Central, altura 25 | [51,5;114] | 323,6 mm |
| T3 | Central, altura 55 | [51,5;120] | 365,1 mm |
| T4 | Central, altura 80 | [51,5;126] | 402,6 mm |
| T5 | Lateral Y=190, altura 45 | [51,5;190] | 437,1 mm |

Son tubos nominales **Ø4 exterior/Ø2 interior**, conservados de M8. Las tres puntas centrales están en Y=120; sus pasos inferiores están en Y=114/120/126. Los candidatos recorren el peine y vuelven hacia los pasos para girar hacia las puntas +X. En esos retornos se detectan intersecciones con conductos de entrada, campana, plenums, peines, puentes, soportes y algunas fijaciones. El informe nombra cada pieza y cuantifica el solape.

Los cinco orígenes son **puntos hipotéticos de salida de un distribuidor**, no racores existentes. M8 sólo prepara una salida de campana Ø6,3, otro paso Ø5,3 y un paso Ø3,2, conservados de M6. Cinco tubos Ø4 no caben juntos en Ø6,3: incluso la cota inferior por área exige **8,94 mm**, antes de considerar el empaquetado o el espesor de un pasamuros. Esto obliga a estudiar una salida común seguida de un distribuidor, o a rediseñar la campana; no demuestra que la salida común actual entregue suficiente niebla a cinco ramales.

La campana también invade los arranques hipotéticos. Ninguna interfaz del distribuidor se presenta como resuelta. Las longitudes de esta tabla corresponden a candidatos rechazados y sólo sirven para comparar diseño. **La prueba de estas rutas no demuestra que toda alternativa en M8 sea imposible**: no se ha hecho una búsqueda de caminos exhaustiva. Los choques localizan dónde modificar el candidato o estudiar guiado y conexiones en M9.

## Canales restantes, conectores y mantenimiento

C-F3/C-F4/C-R3/C-R4 quedan **sin asignación**, para conservar espacio hasta concretar los enlaces. No se fuerza el mazo del ventilador a uno de ellos: la reserva E6 es Ø4 y el paso M8 es Ø3. Es una incompatibilidad nominal; diámetro y salida reales del cable original todavía se desconocen. El cable del transductor Grove permanece original, sin proponer cortes o extensiones: longitud, diámetro y posición reales pendientes. Alimentación, USB, botón, potenciómetro y enlaces internos no se han trazado en R1.

Se definen interfaces lógicas LED de dos vías, con positivo y retorno conmutado diferenciados. No se inventa una referencia comercial, pin físico, tamaño de carcasa o radio mínimo de fabricante. La numeración lógica 1/2 de la configuración reproduce JLED E6; deberá contrastarse con el conector elegido. El diámetro del mazo no es el tamaño del conector.

Para mantenimiento se propone:

1. Desenergizar las entradas y retirar la cubierta según M8.
2. Acceder a las desconexiones de cuatro ramales LED y cinco ramales húmedos **antes** de levantar el suelo. Su ubicación accesible y carrera de desenchufado quedan como requisitos de M9, todavía sin geometría validada.
3. Mantener el cable Grove original desconectable y separado del líquido; evitar transmitir tracción al transductor. Incorporar una barrera y recogida de goteo al estudiar distribuidor/conectores.
4. Con el suelo ya separado, llevar los peines a banco y abrir sus tapas siguiendo M8. Un conector grande no debe suponerse capaz de atravesar Ø3/Ø4,6/Ø4,5/Ø5: preparar el mazo antes de terminarlo o liberar el alojamiento partido.
5. Dimensionar reservas de cable/tubo a partir del desplazamiento y carrera de desconexión reales. No basta con sumar un porcentaje arbitrario a estas longitudes.

No se verifica una extracción del suelo con enlaces conectados, ni alivio de tracción, estanqueidad, retención axial o protección eléctrica. Las comprobaciones de mantenimiento previas M8 siguen referidas a su estado sin enlaces completos; no se trasladan automáticamente a R1.

## Método y comprobaciones

Se recargan los **79 STL** originales con sus transformaciones y SHA-256, junto con el GLB y referencias de herrajes/componentes. Se excluyen del conjunto de obstáculos las reservas cortas de paso, organización y boquilla que representarían el mismo material de la ruta; se mantienen las piezas sólidas, las tiras, vidrio, coche reservado, vaso, ventilador y herrajes. Se comprueba cada envolvente exterior como sólido completo, incluido el interior del tubo de forma conservadora.

Se estudian radios LED de **4/8/12 mm** y tubo de **6/8/12 mm**: 27 escenarios, **18 construibles** y nueve rechazados porque los arcos de R=12 no caben en los segmentos propuestos. Los radios son objetivos de diseño, no especificaciones certificadas. El algoritmo calcula arcos tangentes de radio solicitado y nunca reduce el radio automáticamente. La longitud usa segmentos y arcos analíticos; las colisiones usan mallas con pasos de hasta 0,6 mm y ángulos de hasta 4°. Umbral de solape reportado: 0,02 mm³; el muestreo y la faceta circular limitan la precisión. No se certifica una tolerancia de fabricación.

Se comprueban pares de rutas nominales, fuentes conservadas, radio/longitud contra resultados analíticos independientes, detección de un obstáculo en una curva, rechazo de radios imposibles y correspondencia de las nueve envolventes con el GLB entregado. El navegador comprueba selección individual, colores, controles, WebGL y anchos 390/768/1360, sin red. El paquete incluye fuentes y geometría M8 de entrada y verifica CRC/SHA-256; una reconstrucción temporal contrasta seis archivos generados byte a byte.

```sh
python cad/preparar_recorridos_c3.py
python tests/recorridos_c3_test.py
node tests/recorridos_c3_visor_test.cjs
python cad/empaquetar_recorridos_c3.py
python tests/recorridos_c3_reproduccion_test.py
python cad/empaquetar_recorridos_c3.py
```

Usar el entorno CAD de `cad/requirements.txt` ya existente y Playwright/Chrome para el navegador; no se incluyen los runtimes en el ZIP. Si cambia una fuente, el enlace se rechaza hasta revisar y actualizar sus huellas explícitamente. Los paquetes anteriores y los registros físicos se conservan; no se generan STL, G-code, PCB, nuevas condiciones A8 ni firmware.

## Continuación realizada en M9

Estudiar en **M9** la salida común y el distribuidor de cinco ramales, la transición vertical a boquillas evitando el retorno por los plenums, las conexiones desmontables y un alojamiento compatible con el mazo del ventilador. Reutilizar las cuatro rutas LED como candidatos y volver a verificar cuando existan pasamuros, terminales y bucles. Medir componentes reales antes de fijar diámetros, radios, pin físico o corte; impresión y ensayo de niebla siguen pendientes.

La [revisión C3-M9](24-distribuidor-y-boquillas-c3.md) incorpora distribuidor, salida lateral, nuevos pasos y guías con cinco ramales y alimentación común nominalmente libres. R1 conserva sus resultados originales sobre M8. M9 no resuelve aún conexiones comerciales, paso del mazo del ventilador, arnés completo ni extracción inicial con enlaces.
