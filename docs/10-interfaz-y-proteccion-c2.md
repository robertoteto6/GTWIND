# C2-E4 · Protección de niebla e interfaz PWM

Revisión digital · 3 de octubre de 2026 · Borrador eléctrico sobre C2-E3.

Se propone sustituir el fusible de salida de niebla por una protección electrónica con menor resistencia, y separar el mando PWM mediante un componente con salida alta cuando Uno pierde USB. La polaridad del firmware C2-E1 se conserva. **El circuito sigue siendo candidato: falta PCB y quedan casos de alimentación sin resolver.** No se han realizado compras, fabricación, montaje, carga de firmware ni ensayos físicos; la niebla sigue deshabilitada en el programa.

El [esquema por bloques](../outputs/c2-interfaz-20261003/esquema-interfaz.svg) y la [lista de redes](../outputs/c2-interfaz-20261003/conexiones.md) describen los cambios. Los STL C2-D1 y las revisiones eléctricas anteriores se conservan. C2-E4 prevalece para estas conexiones y para su lista de 41 partidas.

## Protección de la salida de 5 V

**TI TPS2553DBVR-1**, SOT-23 de seis pines, sustituye FMIST de 0,75 A. La referencia lleva `-1` al final: es la versión que bloquea la salida después de sobrecorriente sostenida; TPS2553DBVR sin ese sufijo mantiene corriente limitada. EN se conecta a la entrada de 5 V. El rearme requiere cambiar EN o cortar/restaurar esa alimentación. El botón actual del programa no rearma esta protección. [Ficha TI, SLVS841F](https://www.ti.com/lit/ds/symlink/tps2553.pdf).

La resistencia del interruptor DBV es 85 mΩ típica a 25 °C, 95 mΩ máxima a 25 °C y 135 mΩ máxima entre −40 y 125 °C. Esos valores pertenecen a las condiciones de operación de la ficha; no describen el dispositivo cuando limita corriente. Se proponen 100 nF de desacoplo de entrada y una reserva de 1 µF en salida. Faltan referencias de condensador, capacidad efectiva bajo tensión, capacidad interna del Grove y transitorios para cerrar esos valores.

Se propone **RILIM = 49,9 kΩ / 1 %**. Las ecuaciones de la ficha, incorporando el 1 % del resistor, dan una envolvente de estudio de **0,470–0,588 A**, con nominal calculado de 0,525 A. La tabla de características para 49,9 kΩ publica 0,520 A típico y límites distintos bajo sus condiciones específicas; el cálculo por ecuaciones se conserva como selección conservadora, sin intercambiar ambos conjuntos de números.

En las ecuaciones de la página 15, con R en kΩ y resultado en mA:

```text
IOSmin = 25230 / R^1,016
IOSnom = 23950 / R^0,977
IOSmax = 22980 / R^0,94
```

Se usa Rmáx en IOSmin y Rmín en IOSmax. Como comprobación independiente, el generador reproduce la fila publicada para **52,3 kΩ / 1 %**: 448,3 / 501,6 / 562,4 mA. No atribuye ±6 % de precisión a este ajuste: esa cifra destacada corresponde a otra corriente.

El Grove se estima en 0,4 A a 5 V, añadiendo **2 mA de reserva supuesta** para su buffer/SIG. Una sensibilidad de 0,44 A más esa reserva deja unos 28 mA bajo el límite mínimo calculado. Es un margen estrecho que **no valida el arranque**. También se estudia carga constante de 2 W, porque una corriente fija de 0,4 A puede infravalorar la corriente si la tensión cae. Ni ese modelo ni el 10 % adicional sustituyen datos reales del driver.

La respuesta a cortocircuito de 2 µs es **típica**, no una garantía de corte completo en ese tiempo. El bloqueo por sobrecorriente sostenida depende del filtrado interno de 5–10 ms; durante la respuesta pueden existir picos y corriente limitada. La ficha distingue además sensores térmicos con recuperación: **no se supone bloqueo permanente ante cualquier fallo térmico**. /FAULT queda NC en este borrador y Uno no recibe ese diagnóstico.

Esta protección limita corriente; **no protege Grove de una salida de 12 V por fallo del convertidor**. Su rango operativo termina en 6,5 V y no se ha desarrollado un corte por sobretensión. F12, FFAN, FLED y FBUCK se conservan como candidatos; su coordinación continúa pendiente. HFS pasa de cinco a cuatro portafusibles.

## Caída de tensión y longitud de cable

El [análisis reproducible](../outputs/c2-interfaz-20261003/analisis-interfaz.json) incluye **54 escenarios**: corriente supuesta del Grove 0,36/0,40/0,44 A, más 2 mA de reserva; ida de cable 0,10/0,15/0,50 m; resistencia de interruptor 85/95/135 mΩ y cobre a 20/60 °C. El retorno tiene la misma longitud. Se usa AWG22/0,33 mm², cobre ideal y coeficiente térmico supuesto; no se incluyen contactos ni empalmes.

Con idéntica comparación de 0,4 A, 0,5 m de ida y retorno y cobre a 20 °C:

| Modelo | Caída calculada |
| --- | ---: |
| C2-E3: fusible frío nominal 0,343 Ω y cable | 0,158 V |
| C2-E4: interruptor típico 0,085 Ω y cable | 0,055 V |
| C2-E4: interruptor máximo de ficha 0,135 Ω y cable | 0,075 V |

La reducción prevista es sustancial, pero compara datos de catálogo con distintas condiciones térmicas. No es una medida del montaje.

Se fija **0,15 m de ida como objetivo de trazado de la rama Grove**, pendiente de recorrido real. Con 0,402 A, interruptor típico y cobre a 20 °C, la pérdida resulta unos 0,041 V: Grove recibiría aproximadamente 4,959 V desde 5 V nominales.

Como estudio desfavorable de corriente fija, se descuentan del buck 2 % de ajuste, 0,2 % de regulación de línea y 0,4 % de carga, sumados sobre 5 V: **4,87 V antes del cable y protección**. A 0,15 m, 135 mΩ y cobre a 60 °C, Grove queda alrededor de **4,808 V**. El modelo de 2 W constantes queda ligeramente por debajo. Ese extremo omite coeficiente térmico del convertidor, contactos, envejecimiento y transitorios; tampoco constituye una cota certificada. Los 50 mVpp de rizado TRACO son típicos, no un máximo garantizado. [Ficha TRACO utilizada en C2-E3](https://www.mouser.com/datasheet/2/687/tsr1_datasheet-3049675.pdf).

Seeed publica 5 V para el Grove; no se ha encontrado un rango admisible suficiente para aceptar automáticamente esos valores. **La compatibilidad de tensión sigue pendiente.** No se eleva la salida fija por suponer una tolerancia no documentada. [Documentación Grove](https://wiki.seeedstudio.com/Grove-Water_Atomization/).

## Ventilador cuando desaparece USB

Se añade **TI ISO7710D, sin F**, y QPWM pasa de P2N2222A a **AO3400A** MOSFET N de drain abierto. ISO7710 conserva la señal: su entrada recibe D9; su salida acciona la puerta del MOSFET por RGPWM de 1,5 kΩ. La puerta tiene 10 kΩ a GND y la entrada ISO 10 kΩ a +5V_LOGICA. Se añaden 100 nF en cada alimentación.

VCC1 se alimenta del mismo rail USB de Uno. VCC2 se toma de **+5V_BUCK antes de la protección de niebla**, para que un disparo de UMIST no suprima el mando del ventilador. GND1 y GND2 se unen a la masa común del proyecto. El componente corta la conexión directa entre las señales de ambos lados, pero el conjunto conserva otras conexiones y **no se declara galvánicamente aislado**.

La ficha de ISO7710 establece salida alta cuando VCC1 no está alimentado y VCC2 sí lo está; la variante F establece salida baja. Esa diferencia determina el comportamiento y no admite sustitución automática. [TI ISO7710, revisión E](https://www.ti.com/lit/ds/symlink/iso7710.pdf).

| Con 12 V y buck válidos | Salida ISO | QPWM | Petición al ventilador |
| --- | --- | --- | --- |
| D9 alto | Alta | Conduce | 0 % |
| D9 bajo | Baja | No conduce en el modelo lógico | 100 % |
| Uno en reset / D9 libre | Alta por resistencia de entrada | Conduce | 0 % |
| USB ausente | Alta por estado por defecto | Conduce | 0 % |

Se conserva la inversión existente del firmware: D9 alto pide parada, D9 bajo pide máxima velocidad y el PWM intermedio conserva su relación lógica. ARCTIC especifica 25 kHz, entrada baja ≤0,8 V y corriente suministrada por la entrada hasta 5 mA. Su ficha del ACFAN00306A indica 0 rpm bajo el 5 % de PWM; no se sustituye por P12 Pro PST LN. [Manual ARCTIC](https://support.arctic.de/p12-pro-pst/), [ficha del modelo original](https://www.arctic.de/media/2c/de/c6/1750758983/Spec_Sheet_P12_Pro_PST_EN.pdf).

La salida ISO garantiza, bajo condiciones de ficha, al menos VCC2−0,4 V en alto y como máximo 0,4 V en bajo. A 4,87 V de alimentación y con divisor 1,5 kΩ/10 kΩ, la puerta alta calculada queda aproximadamente en 3,89 V, por encima de los 2,5 V de la especificación de resistencia del AO3400A. Su RDS(on) máxima a 2,5 V y 25 °C es 48 mΩ; a 5 mA se estima solo 0,24 mV en el transistor, sin añadir masas/cables. [Ficha AOS, revisión 3.1](https://www.aosmd.com/sites/default/files/res/datasheets/AO3400A.pdf).

El nivel bajo calculado de puerta es ≤0,35 V. Los umbrales y cargas de puerta no son un modelo de conmutación completo. Faltan verificar temperatura, impedancia de salida, fugas, flancos y distorsión de los pulsos a 25 kHz; no se extrapolan tiempos del MOSFET medidos con otra resistencia. Los números de footprint de QPWM se cerrarán con la orientación real; la red usa G/S/D.

**Si el buck pierde alimentación mientras permanecen 12 V en el ventilador, esta solución no garantiza parada.** ISO queda sin VCC2 y su salida es indeterminada; el MOSFET puede dejar la entrada PWM abierta y el ventilador puede girar al máximo. Las [12 combinaciones estáticas](../outputs/c2-interfaz-20261003/estados-alimentacion.json) mantienen ese caso abierto. También falta resolver brownout parcial del USB y posibles retornos por tacómetro. La parada pedida por PWM tampoco es un freno instantáneo: hay giro residual.

## Consumo, placa y control de revisiones

Se reserva un total **supuesto de 10 mA adicionales del buck** para las interfaces, incluyendo los 2 mA de la rama Grove. A 5 V, el subtotal de salida es 0,410 A; con eficiencia supuesta del 90 %, la entrada de 12 V para fan/LED/buck queda en unos **1,019 A**, excluyendo pérdidas de cable/fusible y arranque. Uno y el lado VCC1 toman energía del USB separado. Esta reserva no es un consumo medido ni un máximo garantizado del conjunto.

La placa de 40×25 mm continúa siendo una **reserva**, sin layout, pistas, conectores o disipación aprobados. Retirar un portafusibles libera un cuerpo de la distribución ideal C2-E3; no demuestra que quepan los componentes y cables nuevos. No se generan Gerber ni instrucciones de fabricación con un esquema todavía abierto.

La [lista vigente](../outputs/c2-interfaz-20261003/componentes.md) tiene **41 partidas**: se retira FMIST, se añaden ocho líneas, se actualiza QPWM/RB y quedan cuatro portafusibles. Mantiene tres observaciones de precio heredadas; no hay nuevas cotizaciones ni total. La hoja C2-E2 sigue histórica. [Datos C2-E4](../data/c2-interfaz.json).

El [informe digital](../outputs/c2-interfaz-20261003/verificacion-interfaz.json) verifica redes/pines/NC, ecuaciones frente a tabla TI, escenarios y conservación de firmware, fuentes anteriores, presupuesto histórico y 72 STL. No es SPICE ni una validación de circuito. El [registro de cinco comprobaciones futuras](../outputs/c2-interfaz-20261003/registro-interfaz.json) mantiene todos los resultados pendientes.

Las fichas nuevas leídas se guardan con URL, fecha y SHA-256 en `fuentes/`; el [complemento C2-E4](../outputs/c2-interfaz-20261003/kit-interfaz-c2-e4.zip) reúne documentos, datos, esquema y cálculos. Sigue requiriendo los kits anteriores para la geometría completa.

El siguiente desarrollo digital prioritario es cerrar el estado al perder el buck y la interfaz del tacómetro; después, desarrollar PCB y recorrido real de arnés, conseguir tolerancias del Grove y actualizar cotizaciones. Las dimensiones de vaso/mecha/transductor y el perfil de impresión siguen pendientes de datos reales.
