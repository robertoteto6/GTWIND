# C2-E6 · Captura de fallos, placa y arnés

4 de octubre de 2026. Continúa la rama eléctrica C2-E5; sus recorridos se estudiaron sobre C2-D1 con tres piezas alternativas C2-D2. **Es un anteproyecto eléctrico: placa sin pistas ni DRC, sin montaje ni pruebas físicas.** C3-M4 es el objetivo mecánico actual; E6 aún no está adaptado ni verificado en esa vitrina. Consulta la [nomenclatura y compatibilidad](00-versiones-y-nomenclatura.md).

El avance incorpora captura de pérdidas de alimentación por interrupción, un supervisor adicional del USB, una placa editable de 85×30 mm y recorridos de cable comprobados contra las mallas existentes. La geometría completa 1:18, el coche elegido y los programas anteriores se conservan. La niebla permanece deshabilitada.

El [kit E6](../outputs/c2-placa-arnes-20261003/kit-placa-arnes-c2-e6.zip) contiene fuentes, datos, programa seco compilado, placa, recorridos, tres STL alternativos, montaje GLB y [visor local](../outputs/c2-placa-arnes-20261003/visor-placa-arnes.html). Requiere el kit C2-D1 para el resto de las piezas. Las [64 partidas](../outputs/c2-placa-arnes-20261003/componentes.md) y las [redes completas E6](../outputs/c2-placa-arnes-20261003/conexiones.md) prevalecen para esta propuesta.

## Fallos que se recuperan entre dos lecturas

El [firmware C2-E6](../firmware/gtwind_c2_e6/gtwind_c2_e6.ino) utiliza D8/PB0/PCINT0 para observar PG por interrupción. Durante un ciclo armado, leer PG bajo enclava un indicador en RAM y baja directamente D5 (permiso del fan) y D3 (señal de niebla). Recuperar PG no borra ese indicador. El siguiente paso de control pasa a `FALLO/ALIMENTACION`; reconocer con PG válido vuelve a espera y sólo una pulsación posterior inicia otro ciclo.

La escritura final de D5/D3 ocurre dentro de una sección atómica y **vuelve a comprobar el PG actual y el indicador**. Así, una interrupción que ocurra después de la lectura inicial impide que el programa vuelva a escribir una orden alta basada en información anterior. D7 continúa contando flancos por PCINT2, Timer1 mantiene PWM de 25 kHz y se conserva el watchdog nominal de 1 s.

La captura se arma al habilitar un ciclo y se desarma cuando el control sale de él. Una caída durante espera no inventa un fallo de ciclo; un intento de inicio sin PG sí produce fallo. El indicador sólo se borra en espera, con captura desarmada y PG alto. La lógica conserva la prioridad de alimentación sobre cancelación y cambios de fase.

**No se promete capturar cualquier pulso físico.** La CPU debe funcionar y llegar a leer PG bajo en la interrupción. Un evento que termine antes de atenderla, una interrupción bloqueada o una tensión fuera de rango pueden escapar. Los supervisores conservan /RESET bajo durante su retardo después de recuperar la entrada, lo que ayuda a observar un evento detectado; no demuestra que detecten toda caída breve en la entrada. No hay enclavamiento hardware ni reset externo de la CPU en esta propuesta. [Microchip DS40002061B](https://ww1.microchip.com/downloads/aemDocuments/documents/MCU08/ProductDocuments/DataSheets/ATmega48A-PA-88A-PA-168A-PA-328-P-DS-DS40002061B.pdf), apartado 13.2; copia completa conservada en las fuentes E6.

## Supervisión adicional del USB

Se añade **USUPUSB TPS3808G50DBVR**, alimentado por +5V_LOGICA, con SENSE y /MR en ese mismo rail y CT abierto. Su salida /RESET se une a /RESET de USUP del buck en **PG_RAW**; ambas son drain abierto. Se conserva el único pull-up RPG y el primer canal Schmitt de UBUF. Una caída detectada por cualquiera retira PG y el permiso físico del fan. Se añade CUSB de 100 nF como desacoplo candidato. [TI TPS3808, revisión N](https://www.ti.com/lit/ds/symlink/tps3808.pdf).

El umbral USB nominal es **4,65 V**. Con ±2 % de tolerancia publicada para este umbral, la caída se estudia entre **4,557 y 4,743 V**. La histéresis máxima de 2,5 % da un extremo de rearme de **4,8616 V**. Se adopta **4,90 V en el rail de Uno como objetivo de alimentación para rearmar**, pendiente de medir con fuente/cable reales. Una alimentación USB baja puede impedir el inicio aunque Uno parezca encendido. Los niveles no se extrapolan a otra variante del supervisor.

La política de esta interfaz requiere lógica en al menos 4,5 V; el supervisor se selecciona por encima de ese límite para el estudio estático. No garantiza que una caída rápida corte antes de atravesarlo. Por debajo del rango operativo de supervisores y lógica, no se infiere una salida válida por continuidad. La falta total de USB conserva la hipótesis de gate descargada por su resistor e Ioff, pero las rampas intermedias requieren osciloscopio.

El `boards.txt` local de Arduino AVR 1.8.8 propone para Uno `extended_fuses=0xFD`: BODLEVEL 101, nominal 2,7 V según la tabla 29-12 de Microchip. **No se ha leído una placa**, y compilar no programa ni verifica fusibles. Tampoco se cambian fusibles por software en esta entrega. El supervisor USB añade una condición de permiso del fan; no valida todos los pines de Uno durante brownout ni protege Grove de sobretensión por fallo del buck.

## Placa editable y asignación de pads

La reserva histórica de 40×25 mm se sustituye por un **anteproyecto de 85×30×1,6 mm**, situado en coordenadas de conjunto `(211,10,13)` mm. Hay **42 componentes**, cinco grupos de pads para cable y cuatro agujeros Ø3,2 mm. Se utiliza cobre de dos caras como propuesta, todavía sin definir espesores de cobre, pistas, vías, planos o restricciones de fabricación.

Abrir [gtwind-c2-e6.kicad_pcb](../electronica/c2-e6/gtwind-c2-e6.kicad_pcb). El archivo contiene contorno, huellas, números de pad y redes. Las ocho huellas base se obtuvieron del repositorio oficial KiCad, fijadas a un commit y conservadas con huella SHA-256. El generador adapta el formato de huella al archivo de placa. **No se ha abierto con KiCad nativo ni ejecutado ERC/DRC**; el informe confirma lectura estructural del archivo y correspondencia de los pads, no compatibilidad completa del editor. [Formato de placa KiCad](https://dev-docs.kicad.org/en/file-formats/sexpr-pcb/).

La [tabla de pads](../electronica/c2-e6/pads-redes.csv) y la [lista completa de redes](../electronica/c2-e6/netlist-completa.json) permiten revisar la correspondencia. Los pasivos RPULL se separan en RSIG/RGATE/RPWMGATE y RB se representa como RGPWM; siguen siendo las mismas partidas agrupadas. La colocación tiene referencias y courtyards independientes, sin solapes positivos. No existe un esquema nativo `.kicad_sch` en esta entrega; la netlist completa documenta el circuito para ese siguiente trabajo.

| Puerto de placa | Pads y función |
| --- | --- |
| JMCU | 1 GND; 2 5V lógica; 3 D3; 4 D4; 5 D5; 6 D7; 7 D8; 8 D9 |
| JFAN | 1 GND; 2 12V conmutados; 3 TACH_RAW; 4 PWM_FAN |
| JMIST | 1 GND; 2 5V_MIST; 3 SIG |
| JPOWER | 1 GND; 2 rama después de FFAN; 3 rama después de FBUCK; 4 rama después de FLED |
| JLEDPCB | 1 12V_LED; 2 retorno de LED conmutado |

Son **pads THT de soldadura candidatos**, con taladro de 1 mm y paso de 2,54 mm. No se han elegido conectores de placa ni probado soldadura/retención de AWG22. Los JST SM J5/J12/JLED siguen siendo interfaces del arnés, con numeración distinta de estos puertos de placa. No intercambiar mapas por similitud de nombre. Pulsador y potenciómetro siguen hacia Uno; los transductores se conectan únicamente al driver original.

Los MOSFET SOT-23 usan pad 1 G, 2 S, 3 D; QLED TO-220 usa 1 G, 2 D, 3 S. DCDC usa 1 Vin, 2 GND, 3 Vout. Son asignaciones del anteproyecto que hay que contrastar con encapsulado/referencia y orientación del proveedor antes de fabricar. La resistencia RG se plantea en 0805 para señal, revisando la reserva anterior de 0,25 W. Condensadores y pasivos aún necesitan referencias comerciales y capacidades efectivas confirmadas.

No se generan Gerber. Faltan esquema nativo, ruteo, retorno de corrientes de motor/LED separado de las señales sensibles, desacoplo colocado sobre pistas reales, cobre térmico y revisión nativa de todas las conexiones.

## Caja y tres alternativas C2-D2

Se adelanta Uno **5 mm en X**, a `(225,45,13)`, para reservar un volumen de enchufe USB de 15×14×12 mm en su lado izquierdo. Es una reserva propia, no medida del enchufe. El driver Grove conserva su reserva de 40×20×12 mm en `(255,99,13)`.

Los cuatro portafusibles se proponen en un nivel superior, a Z=43 mm, sobre una **bandeja desmontable aún por diseñar**: X=225 mm e Y=46/62/78/94 mm. Cada cuerpo usa 48,5×11×11 mm, con 10 mm de reserva axial en cada extremo para salida de cable. La reserva no incluye el radio definitivo, los clips ni el acceso real para abrir el portafusibles. No apoyar estos cuerpos directamente sobre Uno.

La comprobación contra las mallas originales encontró tres cambios necesarios para estos recorridos:

| Alternativa | Cambio | Cantidad que sustituye |
| --- | --- | ---: |
| [suelo_camara_2_1-e6.stl](../outputs/c2-placa-arnes-20261003/3d-c2-d2/suelo_camara_2_1-e6.stl) | Paso LED frontal Ø6,3 mm en X=300, Y=30 del conjunto | 1 suelo 2_1 |
| [suelo_camara_2_3-e6.stl](../outputs/c2-placa-arnes-20261003/3d-c2-d2/suelo_camara_2_3-e6.stl) | Paso LED trasero Ø6,3 mm en X=300, Y=402 | 1 suelo 2_3 |
| [caja_control_seca-e6.stl](../outputs/c2-placa-arnes-20261003/3d-c2-d2/caja_control_seca-e6.stl) | Salida lateral de servicio aumenta de Ø8,3 a Ø14,3 mm | 1 caja seca |

Los tres STL conservan la orientación de impresión de D1, son mallas cerradas de un sólido y mantienen menos de 180 mm por eje. **Sustituyen piezas; no se suman a las 111 unidades del montaje.** Los 72 STL originales permanecen byte a byte iguales. Son alternativas para cerrar el arnés, no una autorización de fabricación antes de completar placa, sujeciones y pasamuros.

Se reservan cuatro grupos Ø4/3/3/3 mm a través de la salida seca, con centros en un cuadrado de 3,5 mm. Su envolvente geométrica es de aproximadamente **8,95 mm**: supera el paso original de 8,3 mm. El objetivo del pasamuros seleccionado será **diámetro libre de al menos 9,5 mm**, con retención desmontable. El agujero impreso de 14,3 mm no define el diámetro libre de una pieza comercial ni demuestra sellado. Una junta para un único cable redondo tampoco valida cuatro cables independientes.

## Recorridos y consumo

El [plano del arnés](../outputs/c2-placa-arnes-20261003/recorridos-arnes.svg) y sus [coordenadas](../outputs/c2-placa-arnes-20261003/arnes.json) recorren los pasos centrales de las paredes de la base. Los cables LED suben por los nuevos pasos, separados del marco, y entran desde arriba en sus canales. Faltan fijación de esos tramos verticales y su efecto sobre el aire visible.

| Recorrido | Línea central calculada | Reserva de corte candidata |
| --- | ---: | ---: |
| Fan, 4 conductores | 0,538 m | 0,70 m por conductor |
| Transductor, cable original | 0,686 m | No cortar ni prolongar; comprobar cable original |
| LED frontal, 2 conductores | 0,400 m | 0,54 m por conductor |
| LED trasero, 2 conductores | 0,783 m | 0,99 m por conductor |

Los valores redondeados son orientativos; el JSON conserva las cifras tras separar los centros de cada grupo. La reserva de corte suma 15 % y 80 mm para conexiones/bucle. **No son plantillas finales**: no hay curvas físicas, longitudes internas individuales, cable para todas las ramas de fusibles, empalmes AWG16–AWG22 ni radios verificados. Los puntos de servicio del fan son supuestos; parte de su cable original de 400 mm podrá componer el recorrido, evitando contabilizarlo otra vez al cotizar.

El recorrido del transductor vuelve relevante una restricción concreta: se necesitan aproximadamente **69 cm de recorrido de cable** en esta colocación, y no se conoce la longitud del original. Si no alcanza, revisar ubicación del driver en una zona seca próxima al depósito; no resolverlo alargando un cable de excitación sin validación. La capota utiliza su paso de cable existente en `(82,215)` y sigue sin fijación/mecha definitivas.

Se actualiza el modelo DC de alimentación con el divisor del buck, el divisor/descarga del fan y su accionamiento. Conservando 0,33 A fan, 0,49875 A LED, 0,410 A en buck y 90 % de eficiencia supuesta, resulta aproximadamente **1,019 A y 12,23 W** en 12 V. Se añade una reserva supuesta de 3 mA/15 mW del USB para las interfaces nuevas, excluyendo Uno y el lado lógico del aislador. **No son máximos garantizados** y no incluyen arranque, contactos, fusibles calientes ni todas las pérdidas. [Análisis E6](../outputs/c2-placa-arnes-20261003/analisis-alimentacion-e6.json).

## Qué se ha verificado y qué queda

Las [pruebas del control y la compilación Uno](../outputs/c2-placa-arnes-20261003/verificacion-placa-arnes.json) pasan, incluyendo eventos capturados y recuperación en nueve posiciones del ciclo, reconocimiento sin reinicio y una escritura basada en lectura anterior. Se conservan las pruebas E5/E1 y el modo seco; no se ha cargado una placa.

La [verificación geométrica](../outputs/c2-placa-arnes-20261003/verificacion-espacio.json) compara **54 envolventes** con las piezas impresas y las referencias relevantes. No encuentra solapes positivos entre ellas ni con la geometría. Los cuatro recorridos de tubos de reserva no chocan con la geometría después de los tres cambios propuestos; frente a D1, sí aparecen las interferencias que motivan esos cambios. Son cilindros rectos por tramos y envolventes de estudio, sin garantía de encaje físico ni de montaje completo.

El [registro de validación](../outputs/c2-placa-arnes-20261003/registro-validacion.json) mantiene seis grupos de pruebas sin resultados físicos. Continúan abiertas las dimensiones reales de Grove/USB, bandeja y clips de fusibles, capacidad del pasamuros, curvas del arnés, rango Grove y tacómetro, transitorios y sobretensión del buck.

El próximo trabajo digital concreto es crear el esquema nativo, rutear esta placa y revisar ERC/DRC; seleccionar pasamuros/retención y diseñar la bandeja desmontable; confirmar longitud del transductor y cotizar las 64 partidas. Laminar y fabricar sigue requiriendo la impresora y las comprobaciones de componentes reales.
