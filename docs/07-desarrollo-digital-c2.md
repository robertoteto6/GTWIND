# GTWIND C2-E1 · Electrónica, control y transporte de niebla

3 de octubre de 2026. Continuación exclusivamente digital. **Cero compras, impresión, cableado, carga en placa o ensayos físicos.** Esta es la primera revisión eléctrica de C2, no la geometría vigente: C2-D1 queda como antecedente y el objetivo mecánico actual es [C3-M4](18-extremos-y-juntas-vitrina-40cm.md). C2-E1 identifica una rama de electrónica y control, independiente de las revisiones de carcasa.

Entrega: [configuración y lista eléctrica](../data/c2-desarrollo-digital.json), [programa C2](../firmware/gtwind_c2/gtwind_c2.ino), [análisis de transporte](../outputs/c2-desarrollo-digital-20261003/analisis-transporte.md), [verificación](../outputs/c2-desarrollo-digital-20261003/verificacion-desarrollo.json) y [registro vacío de futuras pruebas](../outputs/c2-desarrollo-digital-20261003/registro-validacion.json). El [paquete digital complementario](../outputs/c2-desarrollo-digital-20261003/kit-desarrollo-c2-e1.zip) acompaña al kit CAD C2-D1 existente.

## Qué avanza y qué sigue abierto

| Área | Avance C2-E1 | Pendiente |
| --- | --- | --- |
| Alimentación | Referencias de adaptadores externos de 12 V y 5 V; ramas y consumos definidos | Cotización en España, conectores incompatibles, caídas y protección real |
| Luz y PWM | MOSFET y NPN candidatos concretos; resistencia de gate revisada a 330 Ω | Pinout de piezas adquiridas, montaje y funcionamiento eléctrico |
| Control | Giro obligatorio antes de niebla, fallo enclavado, impulso de arranque y watchdog | Nivel eléctrico del tacómetro, umbrales y comportamiento sobre placa |
| Niebla | Montaje por mecha aclarado; comparación de tubos y propuesta de interfaz | Dimensiones del disco, altura de agua, junta, visibilidad y condensación |
| Validación | Secuencia de pruebas, registro sin resultados y criterios de avance | Toda la evidencia física |

## Arquitectura eléctrica propuesta

Los adaptadores quedan fuera de la vitrina; dentro entran sus salidas DC. Se conserva alimentación USB regulada separada para Uno. No se unen los positivos de USB y 5 V de cargas. Los retornos de cargas van al punto común, con una conexión de referencia hacia GND de Uno; las corrientes del ventilador, LED y Grove no pasan por pistas o conectores de alimentación de la placa.

```text
PS12, 12 V → F12 (1,5 A candidato) → FFAN (0,5 A lento) → ventilador pin 2
                                └→ FLED (1 A) → seis tramos LED (+), en paralelo
LED (−) → drain QLED; source QLED → masa común
PS5, 5 V → FMIST (0,75 A candidato) → Grove VCC
Fuente USB independiente → USB-B de Uno
PS12 (−), PS5 (−), fan pin 1, Grove GND, source QLED y GND Uno → masa común
```

| Señal | Conexión C2-E1 |
| --- | --- |
| D2 | Pulsador normalmente abierto a GND; `INPUT_PULLUP` |
| D3 | Grove SIG; 10 kΩ de SIG a GND; pin NC Grove sin usar |
| D4 | 330 Ω a gate IRLZ44NPBF; 10 kΩ entre gate y source |
| D9 | 1 kΩ a base P2N2222A; 10 kΩ entre base y 5 V **lógica** |
| NPN PWM | Emisor a GND; colector al pin 4 del ventilador; señal invertida, 25 kHz |
| D7 | Pin 3 de tacómetro, **solo tras confirmar o acondicionar señal a 0–5 V**; 10 kΩ de pull-up a 5 V lógica |
| A0 | Cursor de potenciómetro lineal 10 kΩ; extremos a 5 V lógica y GND |
| D13 | LED ya integrado en Uno: parpadeo de fallo; accesible al retirar tapa |

La ficha ARCTIC identifica pin 3 como tacómetro, pero no especifica aquí sus niveles eléctricos o pulsos por vuelta. El esquema de colector abierto con pull-up a 5 V es una **hipótesis de interfaz**, pendiente de confirmación para este modelo. El documento de Noctua describe esas características en sus propios ventiladores; no se atribuyen automáticamente a ARCTIC. El programa cuenta pulsos, sin mostrar RPM ni inferir caudal. [ARCTIC P12](https://www.arctic.de/media/2c/de/c6/1750758983/Spec_Sheet_P12_Pro_PST_EN.pdf), [especificación Noctua](https://noctua.at/pub/media/wysiwyg/Noctua_PWM_specifications_white_paper.pdf).

Los dos adaptadores candidatos usan la misma clavija P1J. Antes de fijar el cableado deben existir adaptaciones retenidas con interfaces de 5 V y 12 V físicamente incompatibles; etiquetar dos hembras iguales no resuelve la inversión de fuentes. Los pasacables CAD Ø8,3 mm no validan el espacio de un jack o prensaestopas concreto. Mantener conectores de potencia separados del conector del transductor y de señales.

## Selección y balance de componentes

La [BOM eléctrica](../data/c2-desarrollo-digital.json) tiene 20 líneas, cantidades, estado, fuentes y precios sin cotizar. La [tabla legible](../outputs/c2-desarrollo-digital-20261003/componentes-electricos.md) se genera de esos mismos datos. Incluye cuatro resistencias de 10 kΩ; se añade la del tacómetro a las tres anteriores.

| Selección candidata | Motivo |
| --- | --- |
| MEAN WELL GST25E12-P1J, 12 V / 2,08 A | Adaptador europeo externo; capacidad frente a 0,829 A calculados |
| MEAN WELL GST25E05-P1J, 5 V / 4 A | Referencia documentada con rizado publicado de 80 mVpp; comparar una fuente menor de 5 V/2 A al cotizar |
| Infineon IRLZ44NPBF | Resistencia de conducción especificada con gate de nivel lógico; conmutación de luz por lado bajo |
| onsemi P2N2222A | NPN para señal PWM de colector abierto; confirmar patillas según encapsulado |
| Gate de 330 Ω | Limita a unos 15 mA el pico ideal de carga desde una señal de 5 V; sustituye el valor preliminar C2-D1 de 100 Ω |

La familia de adaptadores, tensiones, corrientes y clavija están publicadas por [MEAN WELL](https://www.meanwell.com/Upload/PDF/GST25E/GST25E-SPEC.PDF). Para los semiconductores consultar [Infineon](https://www.infineon.com/cms/de/product/power/mosfet/n-channel/irlz44n/?redirId=107346) y [onsemi](https://www.onsemi.com/pdf/datasheet/p2n2222a-d.pdf). Son candidatos seleccionados para revisión, sin pedido realizado.

Seis tramos de 87,5 mm suman 525 mm de tira. Proporcionalmente a los 0,95 A/m publicados: 0,499 A de LED; junto a los 0,33 A nominales del ventilador: 0,829 A y 9,945 W a 12 V. Es un balance nominal; faltan arranque y medidas reales. [LED Adafruit 5864](https://www.adafruit.com/product/5864), [ventilador ARCTIC](https://www.arctic.de/media/2c/de/c6/1750758983/Spec_Sheet_P12_Pro_PST_EN.pdf).

Para el Grove, 2 W/5 V = 0,4 A como cálculo desde la potencia máxima declarada. No alimentarlo desde un GPIO. La tolerancia y caída de la fuente de 5 V se comprobarán en el driver; 80 mVpp del adaptador no demuestra el rizado final de nuestro cableado. Uno recibe 5 V regulados por USB, sin aplicar esa tensión a VIN. [Seeed](https://wiki.seeedstudio.com/Grove-Water_Atomization/), [alimentación Arduino](https://support.arduino.cc/hc/en-us/articles/360018922259-What-power-supply-can-I-use-with-my-Arduino-board).

Los fusibles son valores de partida para dimensionar ramas, no referencias validadas. Falta comprobar corriente de arranque, curva de disparo, capacidad de interrupción a DC y coordinación con la limitación del adaptador. La limitación de una fuente puede impedir que un fusible abra con rapidez. El cable de 0,5 mm² es candidato para recorridos cortos; registrar longitud, caída, montaje y capacidad del fabricante. No hay protección de inversión de polaridad diseñada ni circuito impreso terminado. El volumen restante de la caja seca y el acceso a todos los conectores siguen pendientes de modelar con piezas reales.

No se publica un coste total: los importes `null` significan **sin cotizar**, no cero. Esta BOM eléctrica se sumará a coche, ventanas, impresión, tornillería, tubos, juntas y portes del conjunto C2. El presupuesto histórico B0 sigue sin representar esa suma.

## Control C2-E1 preparado

El nuevo sketch es [gtwind_c2](../firmware/gtwind_c2/gtwind_c2.ino). El programa C1 permanece como antecedente; no sustituir solo su archivo de ciclo ni mezclar sketches.

```mermaid
stateDiagram-v2
    [*] --> Espera
    Espera --> Arranque: Pulsación
    Arranque --> Niebla: 3 s y giro válido
    Niebla --> Despejado: 20 s o cancelación
    Arranque --> Despejado: Cancelación
    Despejado --> Espera: 7 s
    Arranque --> Fallo: Sin giro al terminar arranque
    Niebla --> Fallo: Giro inválido o pausa de control
    Despejado --> Fallo: Giro inválido tras gracia de arranque o pausa
    Arranque --> Fallo: Pausa de control
    Fallo --> Espera: Pulsación de reconocimiento
```

- Entrega con `HABILITAR_NIEBLA = false`: D3 permanece desactivado incluso si la secuencia entra en el estado de niebla. El ciclo en seco permite revisar ventilador, luz y cancelación en una futura sesión.
- Primer segundo de arranque: 100 % de mando; después, ajuste de 20–80 %. Son porcentajes PWM, sin conversión a m/s.
- Conteo de flancos descendentes en D7 mediante interrupción de cambio de pin; lectura atómica del contador.
- Se exige una tasa de 6–200 pulsos/s, calculada en ventanas de al menos 500 ms y como máximo 600 ms. Son umbrales de ensayo, pendientes de ajustar. Una línea fija alta o baja no permite entrar en niebla.
- Pérdida sostenida de pulsos durante niebla: fallo en hasta dos ventanas nominales (1 s), más la cadencia de consulta, que se vigila. Ruido dentro de la banda admitida puede simular giro; esto no es un sensor redundante ni una medición de aire.
- Pausa del bucle de más de 100 ms durante un ciclo: fallo cuando vuelve a ejecutarse. Watchdog AVR nominal de 1 s para reiniciar si el bucle queda detenido; el reinicio vuelve a espera. El reset y el bootloader reales requieren prueba en placa, sin prometer una latencia física exacta.
- Fallo: niebla y luz desactivadas, mando de ventilador a cero y LED integrado parpadeando. Se reconoce con una pulsación; hace falta otra para iniciar ciclo. No hay recuperación automática al reaparecer pulsos.
- Pulsador retenido al encender: liberar antes de empezar. Rebote de 35 ms; una pulsación mantenida genera un solo evento. Cancelar arranque permite despejado, con gracia de giro hasta completar los 3 s desde inicio del ventilador.

El ciclo nominal sigue siendo 3 + 20 + 7 s. Las pruebas de software ejercitan una habilitación hipotética de niebla; la entrega compilada conserva el modo seco. Solo cambiar a `true` tras registrar la validación eléctrica y mecánica futura. No hay supervisión de agua, temperatura o suministro de 5 V, ni detección de conducto obturado o fallo de MOSFET/driver. Pulsos del ventilador no prueban flujo suficiente ni permiten dejar el sistema funcionando sin supervisión.

## Interfaz del atomizador y conducción

Seeed indica colocar el transductor sobre material que lleve agua por capilaridad, con la cara inferior en contacto con agua y la superior por encima. Se conserva el driver y cable originales; su salida al transductor no se conecta a Uno. La documentación no da un caudal útil de niebla para nuestros tubos ni las cotas suficientes para cerrar este soporte. [Montaje Grove](https://wiki.seeedstudio.com/Grove-Water_Atomization/).

En C2-D1 el cilindro de referencia del vaso llega a Z=77 mm y el techo interior de la capota a Z=79 mm: apenas **2 mm nominales sobre el borde de referencia**. No incluye el pico o un disco/mecha soportados. Es margen CAD de una interfaz abierta, no espacio ya comprobado para el mecanismo. Antes de ampliar la capota, fijar estos datos:

| Dato requerido | Estado y uso |
| --- | --- |
| Diámetro, espesor y cara activa del disco | Sin medir; diseñar apoyo periférico desmontable sin cubrir zona activa |
| Vaso real: borde, pico y altura | Sin medir; adaptar junta y asegurar estabilidad |
| Nivel de agua y posición de mecha | Sin ensayo; mantener cara superior expuesta según fabricante |
| Cámara libre sobre disco | Sin definir; reservar captura y entrada de aire sin contacto con agua |
| Racores, salida y cable del transductor | Sin elegir; revisar paso, retención, junta y acceso |
| Transporte y goteo | Sin demostrar; prever desmontaje y recogida de gotas sin crear sifón de agua |

El [análisis reproducible](../cad/analizar_transporte_c2.py) aporta 27 escenarios de aire seco para interiores de 2/4/6 mm, largos de 100/300/500 mm y caudales de 0,05/0,10/0,30 L/min por tubo. Es una comparación de pérdidas y velocidades, **sin simular aerosol ni el flujo alrededor del coche**. Ver [tablas y límites](../outputs/c2-desarrollo-digital-20261003/analisis-transporte.md).

Propuesta a desarrollar: manguera de alimentación de mayor interior y punta corta de 2 mm, conservando las guías para exterior de 4 mm. El racor y la entrada de aire de la capota deben dimensionarse conjuntamente. La entrada actual Ø3,2 mm puede pasar a ser una restricción; no se ha resuelto como circuito. Empezar por una salida, registrar presión/caudal y revisar reparto antes de conectar cinco. No se añade aún bomba o válvulas ni se publican STL de un adaptador con cotas inventadas.

## Secuencia de validación reservada para cuando exista equipo

Estos pasos son un protocolo futuro; no se ejecutan en esta entrega.

| Orden | Prueba | Evidencia requerida para avanzar |
| ---: | --- | --- |
| V01 | Miniatura, vaso, disco, conectores e impresora | Medidas y referencias anotadas; interfaces y margen de impresión revisados |
| V02 | Fuentes y cableado sin agua | Tensiones, polaridad, caída, consumos y protección; tacómetro confirmado/acondicionado a 0–5 V |
| V03 | Ciclo seco sobre placa | Arranque, cancelación, pulsador retenido, 10 repeticiones y parada del mando; PWM físico comprobado |
| V04 | Fallos inducidos en seco | Tacómetro ausente/fijo, pérdida de fuente, reset y watchdog; sin activación de D3 ni reinicio automático |
| V05 | Montaje de transductor | Disco, mecha, nivel y junta ajustados; sin agua en caja seca; driver accesible |
| V06 | Una boquilla, primero sin coche | Llegada, transporte, goteo y despejado; ajustar tiempo y caudal antes de multiplicar salidas |
| V07 | Una boquilla con el Huracán | Trazas distinguibles antes, sobre y detrás; coche visible; objetivo de ≥15 s útiles registrado en tres ciclos |
| V08 | Cinco salidas o modos | Solo si V07 pasa; comparar reparto, condensación, ruido y limpieza entre ciclos |

El [registro JSON](../outputs/c2-desarrollo-digital-20261003/registro-validacion.json) deja todas las pruebas pendientes y resultados vacíos. V03/V04 con placa, V05–V08 con agua y V01 con medidas reales no se confunden con las simulaciones de software. La duración útil es tiempo de trazas visibles, no tiempo de D3 activado.

## Próximos avances digitales

1. Completar cotización de la lista candidata con IVA/portes y referencias de conectores, sin comprar. Medir o conseguir planos dimensionales oficiales antes de dar por verificado el volumen eléctrico.
2. Modelar adaptador y capota revisada cuando existan cotas del transductor/vaso. La holgura actual de 2 mm no permite cerrar esa interfaz de forma defendible.
3. Elegir perfil de impresora cuando se conozca máquina; calcular material, horas y agrupación con el laminador. No generar G-code genérico.
4. Tras los ensayos futuros, decidir reparto, tiempos y eventual revisión geométrica. CFD con una caja de reserva en lugar del coche no demostraría las trazas del Huracán real.

El trabajo digital realizado no acredita estanqueidad, resistencia, caudal real, efecto visible o compatibilidad eléctrica del montaje físico.
