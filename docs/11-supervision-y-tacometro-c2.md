# C2-E5 · Corte del ventilador y recepción del tacómetro

Revisión digital · 3 de octubre de 2026 · Alimentación C2-E4 y carcasa C2-D1.

Se añade un **corte del positivo de alimentación del ventilador**, condicionado a la salida de 5 V del buck y al permiso del programa. En el modelo estático, perder USB o perder el buck retira ese permiso aunque el mando PWM quede abierto. Se prepara además la entrada de tacómetro a través de un buffer Schmitt, y un firmware independiente que enclava los fallos de alimentación que observa. La niebla sigue deshabilitada. **Es un esquema candidato: no hay PCB fabricable ni comportamiento físico validado.**

Las [redes completas](../outputs/c2-supervision-20261003/conexiones.md) y la [lista de 62 partidas](../outputs/c2-supervision-20261003/componentes.md) prevalecen sobre E4 para esta propuesta. Las entregas anteriores se conservan, incluyendo el programa C2-E1. El [kit C2-E5](../outputs/c2-supervision-20261003/kit-supervision-c2-e5.zip) reúne esquema por bloques, datos, cálculos, fuentes, firmware seco y verificación. Compras, impresión, montaje y ensayos físicos no ejecutados.

## Corte de potencia independiente del PWM

```mermaid
flowchart LR
    FF[FFAN / 12 V] --> QF[QFAN: corte del positivo] --> FAN[ARCTIC P12 Pro PST]
    BUCK[Buck: 5 V antes de UMIST] --> DIV[Divisor 100k / 10k] --> SUP[USUP: supervisor]
    SUP --> BUF[UBUF: Schmitt PG] --> AND[UAND: permiso AND]
    UNO[Uno D5] --> AND --> QEN[QEN: accionamiento] --> QF
    USB[USB de Uno] --> SUP
    USB --> BUF
    USB --> AND
    UNO9[Uno D9] --> ISO[ISO7710 / QPWM de E4] --> FAN
    BUF --> D8[Uno D8: lectura PG]
```

**QFAN AO3401A** tiene source hacia FFAN y drain hacia el ventilador. Su resistencia gate-source de 47 kΩ lo mantiene apagado sin permiso; otra resistencia de 47 kΩ conecta gate al drain de **QEN AO3400A**, cuyo source va a GND. QEN conduce sólo cuando UAND entrega permiso. El divisor limita la magnitud de VGS del PMOS a aproximadamente la mitad de la tensión de entrada. No se lleva su gate directamente a GND: AO3401A admite como máximo ±12 V en gate, y la fuente nominal de 12 V puede alcanzar 12,36 V según el estudio anterior. [Ficha AOS AO3401A](https://www.aosmd.com/sites/default/files/res/datasheets/AO3401A.pdf).

Se estudia 11–12,36 V en la rama fan, incluyendo margen supuesto para las pérdidas previas. Con resistencias de 1 %, la magnitud de VGS queda por encima de 4,5 V y por debajo de 12 V en todos los casos calculados. La resistencia máxima de catálogo de 60 mΩ a −4,5 V y 25 °C da una caída estimada de 19,8 mV y una pérdida de 6,5 mW a 0,33 A. No son cotas en caliente ni incluyen arranque, pistas, fusibles o transitorios.

**UAND SN74LVC1G08DBVR** realiza `D5 AND PG` y toma energía del USB, no del buck. D5 tiene 10 kΩ a GND; la gate de QEN tiene 330 Ω en serie y 10 kΩ a GND. Al desaparecer totalmente USB, Ioff máximo de 10 µA sobre 10,1 kΩ da una gate calculada de 0,101 V, por debajo del umbral mínimo de 0,65 V del AO3400A a las condiciones publicadas. Con lógica válida, se conserva margen sobre la especificación a 2,5 V. Estos cálculos no cubren un rail USB parcialmente alimentado. [TI SN74LVC1G08](https://www.ti.com/lit/ds/symlink/sn74lvc1g08.pdf), [AOS AO3400A](https://www.aosmd.com/sites/default/files/res/datasheets/AO3400A.pdf).

RDIS de 100 kΩ proporciona una descarga pasiva del rail fan. No se ha medido la capacidad interna del ventilador ni el tiempo de descarga. Cortar energía tampoco frena instantáneamente el rotor. El MOSFET simple no proporciona bloqueo bidireccional, protección contra polaridad invertida ni cobertura de un cortocircuito interno suyo. No conectar otros ventiladores/alimentaciones mediante la derivación PST en esta arquitectura.

## Supervisión del buck

**TPS3808G01DBVR** se alimenta del USB y mide la salida del buck antes de UMIST. Su SENSE recibe 100 kΩ / 10 kΩ, ambos de 0,1 %. /MR se une a VDD, CT queda abierto y /RESET tiene 10 kΩ a USB. El primer canal del **SN74LVC2G17DBVR** convierte ese nivel en PG para D8 y UAND: su entrada Schmitt admite el flanco lento del pull-up sin llevarlo directamente a una entrada AND que exige flancos rápidos. [TI TPS3808](https://www.ti.com/lit/ds/symlink/tps3808.pdf), [TI SN74LVC2G17](https://www.ti.com/lit/ds/symlink/sn74lvc2g17.pdf).

El umbral nominal referido al buck es **4,455 V**. El cálculo incorpora tolerancia de referencia de ±2 %, resistencias de 0,1 % y corriente de SENSE de ±25 nA. Para el rearme suma la histéresis máxima de 3 % de la variante G01. El informe entrega los extremos numéricos y conserva cada combinación; el rearme superior calculado queda bajo 4,87 V, el mínimo DC de estudio E4. Esto deja margen frente a aquel modelo, pero **no certifica alimentación válida para Grove**: el umbral sólo se utiliza para permitir el ventilador, y el rango admisible de Grove sigue pendiente.

CT abierto introduce un retardo publicado de 12–28 ms, típico 20 ms, para liberar /RESET. La demora al detectar caída depende del estímulo; no se atribuye corte instantáneo ni se convierte un tiempo típico en máximo general. La alimentación del supervisor independiente del buck evita que un buck a 0 V suprima simultáneamente su capacidad de detectar esa pérdida mientras USB siga válido.

La red SENSE no comparte los positivos USB y buck. Los valores recomendados de SENSE admiten hasta 6,5 V, pero **eso no garantiza ausencia de toda fuga con VDD=0**; medir retornos y secuencias de alimentación. Una salida buck de 12 V por fallo deja SENSE alrededor de 1,09 V y no dispara por baja tensión: sigue faltando protección de sobretensión de Grove y del lado de cargas del aislador.

## Tacómetro condicionado

Se elimina la conexión directa `FAN:3 → D7` y el pull-up a USB. Se propone divisor **33 kΩ desde +12V_FAN conmutado y 18 kΩ a GND**, con FAN:3 en su punto medio. Desde ahí, 1 kΩ en serie y 1 nF a GND alimentan el segundo canal Schmitt de UBUF. Su salida, alimentada del USB de Uno, va a D7. El PWM a 25 kHz conserva el circuito E4 y su inversión.

Esta topología necesita que FAN:3 sea una salida de colector/drain abierto que tolere la polarización y pueda hundir aproximadamente 0,38 mA. **Es una hipótesis pendiente de confirmar para ACFAN00306A**: la ficha ARCTIC identifica el pin de tacómetro, pero no aporta las cotas eléctricas suficientes para aprobar esta recepción. No se atribuyen al modelo parámetros de otro fabricante ni de la versión LN. [Ficha del P12 Pro PST original](https://www.arctic.de/media/2c/de/c6/1750758983/Spec_Sheet_P12_Pro_PST_EN.pdf).

Para lógica entre 4,5 y 5,5 V se usa como comparación conservadora el umbral alto máximo de 3,7 V y el bajo mínimo de 1,1 V de las filas publicadas del Schmitt. Se combinan 11/12/12,36 V del rail fan, resistencias al 1 % y fuga de entrada ±5 µA. El alto calculado supera 3,7 V y queda bajo 5,5 V. Si el tacómetro entrega como máximo 0,8 V en bajo, el filtro deja un bajo calculado ≤0,8051 V. **Ese VOL de 0,8 V es una condición a comprobar, no una especificación ARCTIC encontrada.**

El RC tiene una constante de tiempo de unos 13 µs, según tolerancias, muy menor que el período de pulsos de estudio de 5 ms a 200 flancos/s. No elimina todo ruido; falta medir los anchos reales y el cable completo. El pull-up toma energía de la alimentación conmutada del fan, por lo que desaparece al cortar éste y no inyecta USB por ese resistor hacia un ventilador apagado. Ioff del buffer contempla USB totalmente ausente dentro de los límites de ficha; brownout y fallos de cableado siguen pendientes.

No se convierte la cuenta a RPM: pulsos por vuelta continúa desconocido para el modelo. El firmware conserva 6–200 flancos/s como límites candidatos, sin medir caudal ni demostrar presencia de aire en la cabina.

## Control C2-E5 y verificación

Abrir [gtwind_c2_e5.ino](../firmware/gtwind_c2_e5/gtwind_c2_e5.ino) para Uno R3. Es una carpeta independiente; no mezclar sus archivos con C2-E1. Añade **D5 permiso del fan y D8 PG**. D5 inicia bajo antes de preparar los demás pines. El programa establece PWM antes de permitir potencia y retira el permiso al pasar a espera/fallo. La protección hardware por PG actúa aunque el programa no consulte D8 en ese instante, bajo las condiciones del modelo.

Durante arranque, niebla o despejado, observar PG bajo produce `FALLO/ALIMENTACION`, desactiva las salidas y enclava el estado. Un intento de inicio sin PG también produce fallo. Recuperar PG no inicia un ciclo: una pulsación reconoce y vuelve a espera; otra inicia. La falta de PG durante espera sin pulsación no inventa un ciclo ni exige reconocer un evento de encendido normal.

**El enclavamiento es de software para fallos observados.** El supervisor rearma automáticamente después de la recuperación. Un pulso de caída que escape al muestreo puede cortar y restaurar potencia sin quedar registrado; falta decidir y probar si se incorpora captura por interrupción o enclavamiento hardware. El watchdog nominal de 1 s se conserva; tampoco cubre todo fallo analógico ni hace de freno. No se declara resolución completa del brownout USB.

La [verificación reproducible](../outputs/c2-supervision-20261003/verificacion-supervision.json) comprueba redes, pines, márgenes DC, 48 estados estáticos y conservación de las revisiones anteriores y los 72 STL. Las pruebas del programa cubren pérdida de alimentación en nueve posiciones del ciclo, fallo al iniciar sin fuente, prioridad sobre cancelación, reconocimiento y recuperación sin reinicio automático, además de los ciclos, giro y límites temporales heredados. Se compila para Uno sin cargar una placa; las advertencias del núcleo Arduino se conservan en el registro de compilación.

No hay simulación SPICE, layout o validación de cableado. El [registro de seis pruebas](../outputs/c2-supervision-20261003/registro-supervision.json) tiene mediciones y resultados físicos vacíos. Las cuatro fichas nuevas se conservan con URL, fecha y huella SHA-256 en `fuentes/`.

## Continuación

1. Revisar transitorios/brownout y decidir captura de fallos breves; confirmar tacómetro y rango Grove.
2. Actualizar balance de consumo con las ramas USB y 12 V nuevas. El subtotal E4 no incluye estas adiciones; no se presenta como potencia final E5.
3. Crear esquema CAD eléctrico y PCB, revisar footprints y disipación, y trazar el arnés sobre la caja completa. La reserva 40×25 mm no demuestra que quepa E5.
4. Cotizar las 62 partidas y actualizar el presupuesto, manteniendo el Excel E2 como histórico.
5. Completar vaso/mecha/transductor y laminado cuando se conozcan sus medidas y la impresora; después hacer las pruebas sobre la vitrina.

Las tolerancias de Grove, las curvas/coordinación de fusibles, la retención/polaridad de entrada y la protección de sobretensión permanecen abiertas. Son tareas concretas de desarrollo y no se rellenan con resultados físicos supuestos.
