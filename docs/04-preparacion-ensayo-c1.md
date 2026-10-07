# GTWIND — Preparación del ensayo C1-E1

**Estado histórico:** este documento conserva el soporte de ensayo C1. La referencia mecánica actual es la vitrina compacta [C3-M4](18-extremos-y-juntas-vitrina-40cm.md); las dimensiones y la luz de 5 V de C1 no definen su montaje.

3 de octubre de 2026 · Primera entrega de ingeniería de ensayo

**Actualización de montaje:** para la próxima impresión utilizar [C1-E1b](05-impresion-montaje-c1.md), que incorpora retención M3 del mástil, base de 12 mm y una probeta adicional. Las dimensiones y la abrazadera externa descritas aquí corresponden al soporte anterior C1-E1. El circuito, la secuencia de pruebas y el cuaderno siguen vigentes.

**Coche elegido por el usuario: Lamborghini Huracán Performante, escala 1:18.** La referencia de trabajo es Maisto **31391**, verde, recogida en la base como GT18-006. La referencia comercial y sus medidas físicas deberán confirmarse antes del montaje. C1 queda como antecedente del ensayo; la mecánica compacta actual es C3-M4. No se ha fabricado, comprado ni ensayado ningún componente.

Esta entrega permite preparar la prueba de una boquilla y del botón: incluye cuatro piezas STL, un montaje 3D, programa compilado para Arduino Uno, esquema de conexión de ensayo y un cuaderno editable. La carcasa y el colector de giro quedan abiertos hasta demostrar que se transporta y distingue la niebla.

## Geometría del Huracán

La estimación procede de dividir las dimensiones publicadas del vehículo real por 18, tomando el ancho con espejos. No son medidas de la réplica; el alerón y el embalaje no acreditan su envolvente real.

| Magnitud | Valor de trabajo | Qué falta comprobar |
| --- | ---: | --- |
| Largo estimado | 250,3 mm | Medir desde el punto más adelantado al más retrasado. |
| Ancho estimado con espejos | 124,2 mm | Medir ambos retrovisores y cualquier saliente. |
| Alto estimado | 64,7 mm | Medir la altura máxima incluyendo ala, con el coche sobre su apoyo. |
| Cámara inicial | 400 × 400 × 150 mm | Mantener hasta comparar extracción recta e integrada. |
| Morro desde la entrada de cámara | 60 mm | Registrar posición real, con puertas y capós cerrados. |
| Tramo disponible detrás, estimado | 89,7 mm | Recalcular con el largo físico. |
| Punta de boquilla desde entrada | 30 mm | Está a 30 mm del morro en esta posición inicial. |
| Caudal para 0,2 / 0,3 / 0,4 m/s | 43,2 / 64,8 / 86,4 m³/h | Son objetivos de sección × velocidad, no caudal demostrado. |

Sistema de coordenadas: **x** sigue el aire desde la entrada; **y** recorre el ancho desde el lateral; **z** sube desde el suelo. El eje del coche empieza en y = 200 mm. La separación respecto al suelo y el soporte se miden por separado. Una vez medido el coche, la longitud mínima de cámara de trabajo será 60 + largo + 80 mm; la altura se comprueba sumando coche y elevación del apoyo. El objetivo exterior de 620 × 420 × 260 mm continúa pendiente de empaquetado.

Para localizar trazas, empezar con una sola salida delante del morro. Probar una altura baja, una próxima al techo y otra a la altura física del ala; son posiciones de exploración. No se asignan alturas definitivas con las dimensiones del coche real. Los conductos ALA de la réplica no se dan por funcionales.

## Piezas del soporte de una boquilla

Los archivos están en [la carpeta de piezas](../outputs/c1-ensayo-20261003/3d/), junto a `soporte-ensamblado.glb` y el informe `verificacion.json`. Se regeneran desde [la configuración](../data/c1-huracan.json) y [el generador CAD](../cad/generar_soporte.py).

| Archivo | Envolvente en orientación de impresión | Función |
| --- | --- | --- |
| `calibracion.stl` | 60 × 20 × 4 mm | Probar seis taladros: 3,1 / 3,3 / 3,5 / 4,1 / 4,3 / 4,5 mm, en ese orden desde x = 5 mm. |
| `base.stl` | 90 × 36 × 8 mm | Alojamiento del mástil, fondo de 3 mm y dos fijaciones de 3,4 mm. |
| `mastil.stl` | 14 × 125 × 8 mm | Ranura vertical para fijar el carro con M3. Se imprime tumbado. |
| `carro.stl` | 28 × 20 × 18 mm | Guía para tubo rígido de 4 mm exterior; taladro de 4,3 mm y fijación M3 separada. |

El conjunto alcanza **128 mm** de alto y permite variar el eje del tubo entre **29 y 123 mm** respecto a la base. El montaje 3D lo presenta a 70 mm. La regulación no incluye inclinación: esta se explora desplazando el conjunto y ajustando el extremo del tubo. El tramo de salida inicial usa tubo rígido comercial de **4 mm exterior / 2 mm interior**; se compara después con 3 mm interior. No se imprime un conducto húmedo de 2 mm ni un depósito supuestamente estanco.

El soporte sirve primero para comprobar transporte en un banco abierto. Para la cámara, colocar base y mástil fuera del paso útil, dejando solo el tramo de inyección imprescindible dentro. La forma de atravesar el panel, el codo y la longitud del tubo se resolverán tras medir el montaje. Si se introduce el soporte completo temporalmente, grabar la cámara vacía con y sin él: su obstrucción puede dominar la traza. No es el peine definitivo de cinco salidas.

Montaje propuesto: insertar mástil en su alojamiento de 14,4 × 8,4 mm, asegurar externamente con una pequeña escuadra o abrazadera desmontable y fijar la base al banco. El encaje no contiene un cierre incorporado. Un tornillo **M3 × 35 mm**, dos arandelas y tuerca une mástil y carro; comprobar longitud con la tornillería real. La guía del tubo es de deslizamiento, no un racor estanco: retenerlo con cinta desmontable fuera del paso útil. No apretar sobre pintura ni carrocería.

Empezar por la probeta de calibración. Capa 0,2 mm, tres perímetros y PETG son ajustes candidatos, pendientes de impresora y laminador. Revisar puentes de los taladros horizontales del carro y soportes si hacen falta; imprimir el mástil con la ranura atravesando el espesor de 8 mm. Las cuatro piezas tienen mallas cerradas, un sólido por archivo y menos de 180 mm por eje. Esto verifica geometría digital, no tolerancia impresa, resistencia ni estanqueidad. El volumen de sólido CAD no se usa como consumo de filamento: presupuestar después de laminar.

## Conexión y control de ensayo

El programa está en [gtwind_c1.ino](../firmware/gtwind_c1/gtwind_c1.ino). **Arduino Uno R3 de 5 V y 16 MHz** es la placa candidata para este ensayo, no una elección definitiva de producción. La temporización no bloquea la lectura del botón.

| Pin de Uno | Conexión propuesta | Función |
| --- | --- | --- |
| D2 | Pulsador normalmente abierto a GND, con `INPUT_PULLUP` | Inicia el ciclo o cancela la niebla. |
| D3 | Señal SIG del Grove Water Atomization; resistencia de 10 kΩ a GND | Habilitación alta solo en fase de niebla. |
| D4 | Gate de MOSFET de luz mediante 100 Ω; 10 kΩ entre gate y GND | Conmutar una barra LED de 5 V mediante su rama de potencia. |
| D9 | Base de NPN mediante 1 kΩ; resistencia adicional de 10 kΩ de base a +5 V | Salida PWM de colector abierto para el ventilador. |
| A0 | Cursor de potenciómetro lineal de 10 kΩ entre +5 V y GND | Ajuste de duty del ventilador, provisionalmente 20–80 %. |

Ventilador ARCTIC P12 Pro PST: pin 1 a masa, pin 2 a **12 V**, pin 3 de tacómetro sin conectar por ahora, pin 4 al colector del NPN; emisor a masa común. Verificar la numeración del conector con la ficha, sin deducirla del color del cable. El transistor invierte la señal: D9 alto mantiene el PWM del ventilador bajo, y el programa invierte el duty. La resistencia de base a +5 V intenta mantenerlo parado durante el reinicio; confirmar ese comportamiento en banco. Sin alimentación de control de 5 V y con 12 V presentes, el ventilador puede girar por su pull-up interno. No es una desconexión de potencia ni un sistema de parada independiente.

La luz de 5 V, con resistencia/driver propios, se conecta con positivo a su rama +5 V y negativo al drain del MOSFET; source a GND. Elegir MOSFET de nivel lógico con resistencia documentada a Vgs de 4,5 V y corriente suficiente para la barra elegida. Un 2N2222A es candidato para el PWM; comprobar pinout y tensión/corriente del componente comprado. No alimentar ventilador, atomizador ni barra LED desde un GPIO. Comprobar el cable Grove por etiquetas SIG/VCC/GND y dejar el conductor no utilizado aislado.

```text
Fuente externa 12 V ── protección de rama ── ventilador (+12 V)
                                              PWM ← colector NPN ← D9
Fuente externa 5 V ─── protección de rama ── atomizador (VCC), SIG ← D3
                    ├─ Uno (alimentación 5 V regulada prevista)
                    └─ barra LED ── MOSFET ← D4
Todas las masas ─────── común en compartimento seco
Pulsador ── D2 / GND       Potenciómetro ── +5 V / A0 / GND
```

Durante programación, usar USB para Uno y fuente separada de 5 V para las cargas, con masas comunes; no unir sus positivos. Para el banco autónomo, verificar cómo alimentar la placa y evitar retorno a USB antes de emplear una fuente común. La suma de corrientes, protecciones, conectores, MOSFET, alimentación final y distribución húmeda/seca siguen pendientes de cerrar con los componentes físicos. El circuito anterior es un esquema de ensayo revisable, no un cableado de producción ya validado.

El P12 declara 12 V, 0,33 A y parada por debajo del 5 % de PWM. El duty no mide velocidad del aire. La ficha del Grove indica 5 V y máximo 2 W, con habilitación digital en su ejemplo. Instalar el transductor con mecha y orientación indicada por Seeed, conservar su driver y aislar las conexiones del transductor: esa salida tiene tensión elevada aunque la entrada sea de 5 V. Mantener electrónica seca y revisar agua en el extractor, que no se ha seleccionado como componente resistente al agua. Fuentes: [ARCTIC, especificación y pinout](https://www.arctic.de/media/2c/de/c6/1750758983/Spec_Sheet_P12_Pro_PST_EN.pdf), [Seeed, montaje y señal](https://wiki.seeedstudio.com/Grove-Water_Atomization/), [Arduino Uno R3](https://docs.arduino.cc/hardware/uno-rev3/).

El PWM usa Timer1 a **25 kHz**: no usar simultáneamente Servo u otra función que reclame ese temporizador. Las pruebas digitales no miden la señal real ni prueban el transistor. Confirmar frecuencia, inversión y parada con instrumento adecuado antes de conectar el resto.

## Comportamiento del botón

1. Una pulsación estabilizada durante 35 ms inicia extractor y luz. Un botón retenido al encender requiere liberación previa.
2. Después de 3 s se habilita niebla durante 20 s.
3. Después se mantiene extracción y luz durante 7 s, y vuelve a espera.
4. Pulsar durante arranque o niebla corta la generación y pasa a despejado. Durante despejado las pulsaciones no alargan el ciclo.

El total nominal es 30 s. La visibilidad depende del transporte: obtener **15–30 s útiles** sigue siendo la meta del proyecto. Esta entrega prueba una salida; el selector mecánico y los modos perfil/laterales/conjunto se incorporarán tras localizar trazas útiles. El programa no detecta nivel de agua, humedad ni fallo de ventilador: esos sensores quedan fuera del primer ensayo y la inspección es manual.

## Secuencia de pruebas y criterio para avanzar

| Paso | Preparación y registro | Criterio propuesto |
| --- | --- | --- |
| E0 · Dimensiones y ajustes | Medir coche, ala, apoyo, tube y componentes; imprimir probeta y comprobar encaje. | Tres dimensiones físicas registradas; tubo y M3 encajan sin forzar. |
| E1 · Control seco | Cargas de prueba, PWM y botón; simular cancelación y reinicio. | Secuencia y polaridades correctas; reinicio no activa niebla. |
| E2 · Transporte, una salida | Tubo corto, recipiente externo y recogida de gotas; tres ciclos. Registrar longitud, ID/OD, asistencia, llegada y tiempo útil. | Tres ciclos con ≥15 s útiles y una traza distinguible. Si falla aspiración pasiva, probar asistencia regulable antes de multiplicar salidas. |
| E3 · Cámara vacía | Entrada y extracción rectas de B0; repetir con C1. Medir velocidad en una cuadrícula 3 × 3 aguas arriba del coche. | Cámara y traza visibles; diferencias B0/C1 documentadas a velocidad comparable. |
| E4 · Huracán | Puertas cerradas y apoyo fijo; desplazar la salida por morro, techo y altura de ala. | Vídeo identifica las zonas observables sin ocultar el coche. |
| E5 · Tres y cinco salidas | Solo tras E2–E4; ramas de longitud semejante. | Cada salida añade información; retirar las que solo mezclan niebla. |
| E6 · Compactación | 400 → 360 → 320 mm de ancho, luego altura 150/180 mm; una variable cada vez. | Seleccionar la menor geometría con efecto útil y documentar cambios. |
| E7 · Repetibilidad | Diez ciclos nominales con 30 s de espera entre ellos. Registrar agua, temperatura, humedad y ruido. | Sin deterioro progresivo ni agua en electrónica o ventilador. Detener y corregir si aparecen gotas allí. |

Utilizar un instrumento con resolución y rango declarados adecuados a **0,2–0,4 m/s**; no convertir duty o rpm en esa medida. Grabar lateral y zaga con cámara fija y exposición repetible. Definir llegada como la primera traza reconocible, tiempo útil como intervalo en que se distinguen traza y coche, y despejado desde deshabilitar generación hasta recuperar la visibilidad acordada. Registrar también niebla en la salida; recoger gotas no captura todo el aerosol. La extracción del banco y la influencia de las paredes se apoyan en [Virginia Tech](https://www.aoe.vt.edu/instruction/aoe3054/expt1.html), sin trasladar sus resultados a este diseño.

El [cuaderno de ensayo](../outputs/c1-ensayo-20261003/cuaderno-c1.xlsx) contiene `Ensayos` y `Materiales`. Las celdas amarillas se rellenan con mediciones/cotizaciones; los resultados no convierten los objetivos en ensayos realizados. `Ensayos` permite una serie de diez ciclos de una configuración: registrar geometría, tubo, modo y vídeo antes de empezar una serie nueva. Conservar un archivo por configuración y no mezclar B0/C1 o distintas boquillas en el mismo resumen.

## Materiales y coste C1

El cuaderno contiene el Huracán, ventilador y atomizador con precios de ficha consultados el **3 de octubre de 2026**, y los componentes restantes sin precio hasta cotizarlos. El subtotal de esas tres referencias es **78,90 €**, sin confirmar portes ni precio entregado. **No es el coste de C1 ni el presupuesto del banco terminado.** La ficha del atomizador muestra varios estados de stock; confirmar su variante. El precio del coche es 49,99 € en [Bburago](https://www.bburago.com/es-es/products/lamborghini-huracan-performante-verde-modellino-diecast-in-scala-1-18), el ventilador 12,95 € en [PcComponentes](https://www.pccomponentes.com/ventilador-suplementario-arctic-p12-pro-pst-120-mm-3000-rpm-con-pwm-y-rodamiento-fdb) y el atomizador 15,96 € en [Robot Italy](https://robot-italy.com/en/products/101020090_grove-water-atomization-sensor-ultrasonic-atomization).

Cotizar por separado paneles y corte, material impreso/negro, placa y mandos, electrónica de potencia, alimentación, depósito/mecha/drenaje, tubos, juntas, tornillería, selector y ramales, portes y reserva. La instrumentación y herramientas son coste de ensayo, no necesariamente coste repetido por vitrina. El control PWM integrado evita necesitar el NA-FC1 en esta propuesta; requiere comprobar su implementación y contabilizar electrónica y montaje. El total se mantiene pendiente mientras falten partidas; un cero explícito significa reutilización sin compra, no dato desconocido.

## Verificación de esta entrega y siguiente hito

Las cuatro mallas STL se han exportado y vuelto a leer: cada una es cerrada, tiene volumen positivo y un solo sólido, y cabe dentro de 180 mm por eje en su orientación de impresión. El montaje digital conserva el carro dentro de la ranura. El programa ha compilado para Uno usando el núcleo AVR instalado, y las pruebas de lógica cubren tiempos, cancelación, rebote, botón retenido, diez ciclos simulados, lectura tardía y desbordamiento del reloj. El cuaderno se ha recalculado y revisado visualmente en ambas pestañas; se han comprobado medidas completas, cero inválido, precios ausentes frente a cero explícito y umbral de 15 s, y no aparecen errores de fórmula. No se ha probado en Excel nativo, cargado una placa ni comprobado flujo, impresión o señal PWM real.

El siguiente hito físico es **medir el Huracán y demostrar tres ciclos útiles con una salida**. Con esa evidencia se dimensionarán fijación del coche, peine, paneles segmentados y colector de giro. La documentación ya permite empezar el banco; el diseño de fabricación definitivo depende de esas mediciones.
