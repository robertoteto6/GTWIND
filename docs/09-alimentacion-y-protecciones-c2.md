# C2-E3 · Alimentación y protecciones candidatas

Revisión digital · 3 de octubre de 2026 · Geometría C2-D1, control C2-E1 y antecedente de arnés C2-E2.

Se adopta para el siguiente desarrollo **una fuente externa de 12 V para las cargas y un convertidor interno de 5 V fijo para el atomizador**. Uno conserva su alimentación USB independiente. Desaparece la segunda fuente de cargas con clavija P1J idéntica; ya no hay dos adaptadores P1J de distinta tensión que intercambiar en este esquema. Se seleccionan referencias candidatas de fusibles DC y portafusibles, y se separa la señal SIG mediante un buffer que contempla alimentación ausente.

Son decisiones de diseño. No se han realizado compras, fabricación, montaje, carga de firmware o ensayos físicos. El programa mantiene la niebla deshabilitada. La retención/polaridad de la única entrada, el tacómetro y la interfaz mecánica del atomizador siguen pendientes.

## Arquitectura propuesta

```mermaid
flowchart LR
    PS[Fuente externa 12 V, GST25E12-P1J] --> F12[F12 lento 2 A]
    F12 --> FF[FFAN lento 0,5 A]
    FF --> FAN[Ventilador ACFAN00306A]
    F12 --> FL[FLED lento 1 A]
    FL --> LED[Luz y MOSFET]
    F12 --> FB[FBUCK lento 1,5 A candidato]
    FB --> BUCK[TSR 1-2450 fijo, 5 V]
    BUCK --> FM[FMIST lento 0,75 A]
    FM --> M[Grove original]
    FM --> BUF[Buffer SIG con alimentación de cargas]
    USB[Alimentación USB separada] --> UNO[Uno R3]
    UNO -->|D3| BUF
    BUF -->|SIG| M
```

Las masas son comunes. **No se unen los positivos de 5 V de cargas y lógica**: el USB alimenta Uno; el convertidor alimenta Grove y su buffer. J12 conserva tres vías y JLED cuatro; J5, de dos vías, pasa a ser una conexión **interna**, después de FMIST. Los cables del transductor siguen conectados exclusivamente al driver original.

La [lista lógica nueva](../outputs/c2-alimentacion-20261003/conexiones.md) sustituye las conexiones de potencia y SIG anteriores. No cambia los pines de Uno ni la polaridad de activación del programa. No constituye un PCB ni un plano de fabricación.

## Convertidor fijo de 5 V

Se propone **TRACO POWER TSR 1-2450**, con entrada 6,5–36 V, salida fija 5 V/1 A y encapsulado SIP3. La ficha declara ajuste ±2 %, rizado típico de 50 mVpp a 20 MHz, limitación típica de 2,5 A y recuperación automática tras cortocircuito. La eficiencia de 94 % es típica a entrada mínima: no se atribuye como garantía a nuestra carga. Se usa la revisión de agosto de 2025 de la [ficha del fabricante distribuida por Mouser](https://www.mouser.com/datasheet/2/687/tsr1_datasheet-3049675.pdf).

Su cuerpo mide 11,7 × 7,5 × 10,1 mm, excluyendo la reserva de placa y conexión. Patillas según la **vista inferior** publicada: 1 +Vin, 2 GND, 3 +Vout. No es un módulo con bornes listo para cablear: necesita placa y soporte. Se elige una salida fija para no depender de un ajuste manual de tensión.

TRACO recomienda fusible de entrada lento de 1,6 A y exige evaluar su necesidad en la aplicación. La propuesta FBUCK de 1,5 A **no es ese mismo valor**: es un candidato para la carga reducida de 2 W, pendiente de comprobar el impulso de arranque y su coordinación. No se declara conforme a la recomendación por redondear 1,6 a 1,5. La reserva de placa no incluye un filtro EMC desarrollado ni valida temperatura dentro de la caja.

## Balance de potencia

Los 2 W del Grove equivalen a 0,4 A a 5 V. Con eficiencia **supuesta** de 90 %:

- Entrada del convertidor: 2 W / 0,90 / 12 V = 0,185 A.
- Ventilador y luz: 0,33 + 0,49875 = 0,829 A nominales.
- Total calculado: **1,014 A y 12,167 W** en el rail nominal de 12 V.
- Pérdida estimada del convertidor: 0,222 W. No es una medida térmica.

Este subtotal cuantifica ventilador, LED y Grove. No incluye el consumo adicional del buffer, su carga SIG o pérdidas de la futura placa; Uno y sus resistencias toman energía del USB separado. Se deberán incorporar los consumos medidos del conjunto a la revisión final.

La fuente conservada entrega nominalmente 12 V/2,08 A y declara tolerancia de ±3 % y protección de sobrecarga con recuperación automática. [Ficha MEAN WELL](https://www.meanwell.com/Upload/PDF/GST25E/GST25E-SPEC.PDF).

El [análisis reproducible](../outputs/c2-alimentacion-20261003/analisis-alimentacion.json) combina 18 escenarios: 11,64/12/12,36 V, eficiencia supuesta 80/90/94 % y carga nominal o aumentada un 20 %. Todos quedan bajo 2,08 A en esta comparación. El 20 % es sensibilidad de diseño; **no representa el arranque del ventilador ni el impulso de entrada del convertidor**. Las nuevas corrientes sustituyen el balance de cargas de C2-E1/E2, que usaba una fuente de 5 V separada.

## Fusibles y portafusibles

| ID | Referencia candidata | Corriente | Función |
| --- | --- | ---: | --- |
| F12 | Littelfuse 0229002.MXP | 2 A, lento | Entrada común de cargas; sustituye 1,5 A preliminar |
| FFAN | Littelfuse 0229.500MXP | 0,5 A, lento | Rama de ventilador |
| FLED | Littelfuse 0229001.MXP | 1 A, lento | Rama de luz |
| FBUCK | Littelfuse 022901.5MXP | 1,5 A, lento | Entrada de convertidor; arranque pendiente |
| FMIST | Littelfuse 0229.750MXP | 0,75 A, lento | Salida hacia Grove y buffer |

La [serie 229 del fabricante](https://www.littelfuse.com/assetdocs/littelfuse-fuse-229-230-datasheet?assetguid=4dc83e9a-53ad-466b-a4c5-6d892a1e349b) publica para estas corrientes interrupción de 10 kA a 125 VDC. No se escogen fusibles basándose únicamente en un voltaje AC. Son cartuchos 2AG, no 5×20 mm. Los sufijos mostrados son referencias de presentación; antes de cotizar confirmar unidad mínima y embalaje para no presupuestar una caja completa como una unidad.

La misma serie admite de 3 a 20 s de apertura al 200 % nominal y hasta una hora al 135 %. **No son protecciones de parada instantánea.** La fuente entra en modo de recuperación y el convertidor también puede limitar/reintentar; no se ha demostrado que mantengan corriente suficiente para abrir los fusibles ni que abra primero la rama afectada. F12 de 2 A necesitaría 4 A sostenidos para aplicar el intervalo de apertura citado, por encima de los 2,08 A nominales de la fuente. FBUCK de 1,5 A necesitaría 3 A. Es una razón concreta para mantener la coordinación pendiente.

Se proponen **cinco Littelfuse 01500274Z**, compatibles con 2AG: cuerpo nominal de 47,5 ±1 mm y Ø11 mm, según [ficha indexada del fabricante](https://www.littelfuse.com/assetdocs/fuse-holder-150-datasheet?assetguid=662e5ae4-2c3a-4d7a-8642-e7d9db02703d). La [versión de ficha del fabricante alojada por RS](https://docs.rs-online.com/6096/0900766b813f0576.pdf) confirma compatibilidad y cables de fábrica AWG16. El enlace actual del fabricante no se pudo abrir de forma directa; no se trata como ficha descargada o verificada por huella.

**AWG16 no cabe en los contactos JST SM elegidos.** Los portafusibles precisan una transición documentada a AWG22/0,33 mm² mediante unión y aislamiento por seleccionar, con retención. El cuerpo puede caber en un reparto ideal sin que quepan los extremos, curvaturas, empalmes y acceso para cambiar fusibles.

## Caídas que faltaban en el cálculo anterior

La resistencia fría nominal del fusible de ventilador es 0,6935 Ω; la de FMIST, 0,343 Ω. A las corrientes previstas aportan aproximadamente 0,229 V y 0,137 V respectivamente. Se añaden ahora a la resistencia del cobre; antes solo se calculaba el cable. Son resistencias frías nominales, no cotas máximas en caliente. [Datos de la serie 229](https://www.littelfuse.com/assetdocs/littelfuse-fuse-229-230-datasheet?assetguid=4dc83e9a-53ad-466b-a4c5-6d892a1e349b).

Con un tramo supuesto de 0,5 m de ida y otro igual de retorno, AWG22 de 0,33 mm², la caída después del convertidor resulta **0,158 V** entre cable y FMIST. Grove recibiría unos **4,842 V** con salida de 5 V, o **4,742 V** si se aplica solo el error de ajuste negativo del 2 %. Estas cifras omiten contactos, temperatura y demás regulación. La documentación revisada de Grove indica 5 V; no aporta aquí un rango de tolerancia suficiente para aprobar este extremo. La referencia de FMIST puede necesitar revisión por caída de tensión. [Grove](https://wiki.seeedstudio.com/Grove-Water_Atomization/).

No se declara el conjunto protegido o eléctricamente validado por haber elegido referencias de catálogo. Tampoco se añade protección de inversión de polaridad o de fallo del convertidor en sobretensión en esta revisión: requieren diseño específico si se incorporan.

## Señal del atomizador con alimentación ausente

Con Uno por USB y cargas por otra fuente, una conexión D3–SIG directa requiere contemplar qué ocurre cuando Grove no tiene alimentación. Se añade **SN74LVC1G125DBVR**, alimentado desde el mismo +5V_MIST que Grove. Su entrada recibe D3, su salida entrega SIG y mantiene activación por nivel alto. /OE queda a GND; entrada y salida tienen sendas resistencias de 10 kΩ a GND; se añade desacoplo de 100 nF.

La ficha del fabricante contempla entradas hasta 5,5 V y función **Ioff con VCC=0**, que desactiva la salida para limitar alimentación por señales. No garantiza toda transición intermedia de tensión. [TI, revisión U de agosto de 2026](https://www.ti.com/lit/ds/symlink/sn74lvc1g125.pdf). En DBV/SOT-23-5: 1 /OE, 2 A, 3 GND, 4 Y, 5 VCC. Hace falta PCB y revisar los niveles del Grove antes del montaje.

La pérdida de USB del Uno tampoco debe confundirse con una parada física garantizada del ventilador: su entrada PWM puede quedar abierta y el pull-up de base anterior depende de la alimentación lógica. Esta revisión no cambia ese circuito ni declara garantizado su estado. Se incorpora ese caso a las pruebas futuras. Niebla, ventilación y ausencia de alimentación necesitan comprobarse como sistema, aunque el programa esté entregado en modo seco.

## Espacio y entregables

El [estudio de caja](../outputs/c2-alimentacion-20261003/estudio-caja.svg) sitúa cuerpos de cinco portafusibles, Uno y reservas de Grove/placa en el interior nominal de 107×116 mm. Las envolventes 2D no se solapan. **No valida el montaje completo**: excluye conectores de Uno, extremos, cables y acceso, y las reservas de Grove y placa no tienen geometría final. No modifica los STL.

La [lista vigente de 34 partidas](../outputs/c2-alimentacion-20261003/componentes.md) retira PS5 externa y añade siete líneas: convertidor, FBUCK, cinco portafusibles, buffer, condensador, resistencia de entrada y placa. Portafusibles y placa se cotizan aparte del arnés. La [configuración C2-E3](../data/c2-alimentacion.json) conserva los tres precios observados heredados que aún corresponden a piezas activas; el total continúa vacío.

La hoja C2-E2 se conserva como **presupuesto histórico de otra arquitectura**, sin alteraciones. No representa C2-E3 hasta aplicar la retirada/adiciones y revisar el precio del arnés. El subtotal anterior corresponde únicamente al circuito anterior.

El [informe de verificación](../outputs/c2-alimentacion-20261003/verificacion-alimentacion.json) comprueba redes lógicas, 18 balances, ausencia de solapes 2D y huellas de 72 STL, firmware y presupuesto histórico. No hay simulación SPICE ni ensayos de circuito. El [registro nuevo](../outputs/c2-alimentacion-20261003/registro-alimentacion.json) contiene seis pruebas futuras, todas pendientes. El [complemento descargable C2-E3](../outputs/c2-alimentacion-20261003/kit-alimentacion-c2-e3.zip) se añade a las revisiones anteriores.

Los próximos avances digitales son resolver la caída de tensión/protección de 5 V, el comportamiento al perder USB, la placa y el espacio real de cableado. Permanecen pendientes las cotas de vaso/transductor y conocer la impresora para laminar. Ningún dato de prueba física se ha rellenado con resultados teóricos.
