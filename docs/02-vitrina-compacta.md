# GTWIND — Vitrina elegante y mecanismo por ciclos

**Estado histórico:** este documento conserva la propuesta conceptual C1. La vitrina compacta vigente es [C3-M4](18-extremos-y-juntas-vitrina-40cm.md); las dimensiones y la luz de 5 V descritas aquí no definen su montaje. Consulta la [nomenclatura y compatibilidad de versiones](00-versiones-y-nomenclatura.md).

3 de octubre de 2026 · Revisión 0.2 · Propuesta conceptual para ensayos, sin fabricar

**Actualización C1-E1b:** el usuario ha elegido **Lamborghini Huracán Performante 1:18**. La referencia de trabajo es Maisto 31391; medidas, fijación y ala física siguen pendientes. La [preparación del ensayo](04-preparacion-ensayo-c1.md) incluye control por botón y cuaderno editable. La [guía de impresión y montaje](05-impresion-montaje-c1.md) añade retención M3 del mástil y cinco STL verificados digitalmente. El banco de una salida precede al selector y a los tres modos descritos aquí.

## Decisiones del usuario

La escala fija es **1:18**. La vitrina tendrá aspecto elegante y **base negra**. Se buscará el menor tamaño que conserve un funcionamiento satisfactorio, aprovechando el espacio para la miniatura. El efecto se activará con **un botón en la base** y durará **15–30 segundos**. Puede utilizar trazas fijas que cubran las zonas importantes o modos seleccionables.

El presupuesto de pruebas deja de tener un límite de 250 €. Se prioriza aprender con varias vitrinas de ensayo y reducir después coste, material, montaje y mantenimiento para una posible producción. Esto no equivale a una instrucción de comprar componentes. El total anterior de 318,17 € pertenece al banco B0: no es un presupuesto de esta nueva vitrina.

Cada vitrina se ajustará a **un coche concreto**, según la aclaración posterior del usuario. Aún no hay modelo de impresora elegido: se diseñan módulos con una envolvente objetivo de **180 × 180 × 180 mm**, pensando en una plataforma hipotética de 200 × 200 × 200 mm. Son valores de trabajo, no una garantía de compatibilidad con todas las impresoras de consumo. Marcos y conductos grandes se ensamblarán por segmentos; se revisarán orientación, soportes y holguras al seleccionar máquina y material.

## Apariencia propuesta

Base negra mate, paneles transparentes con pocos marcos, suelo oscuro y luz blanca lateral oculta. Botón de inicio en el frente y selector pequeño de tres posiciones junto a él. Una luz discreta indica el modo y si el ciclo está en marcha. El acabado, la iluminación y el selector son propuestas; lo confirmado es la base negra y el botón.

Entrada en un extremo corto y extracción en el opuesto, ocultas con cubiertas negras. El depósito sale como un pequeño cajón de mantenimiento. La electrónica ocupa un compartimento seco separado del recipiente y del paso de aire húmedo. Se conserva acceso a conductos, boquillas y recogida de gotas; la estética no debe impedir limpiar.

![Concepto de vitrina y distribución funcional](vitrina-compacta.png)

[Boceto vectorial editable](vitrina-compacta.svg). La ilustración muestra una distribución de ensayo y trazas esquemáticas; no es una simulación del flujo ni un plano de fabricación.

## Tamaño: reducir longitud antes de estrechar el paso del aire

| Parámetro | Banco B0 anterior | C1: objetivo de integración |
| --- | ---: | ---: |
| Conjunto exterior, largo × ancho × alto | 760 × 420 × 210 mm | **620 × 420 × 260 mm** |
| Cabina útil, largo × ancho × alto | 400 × 400 × 150 mm | **400 × 400 × 150 mm** |
| Envolvente provisional de miniatura | 260 × 120 × 75 mm | 260 × 120 × 75 mm |
| Posición inicial, espacio delante / detrás | 60 / 80 mm | 60 / 80 mm |
| Depósito | Externo | Integración propuesta en base |
| Extracción | Prolongación horizontal de salida | Giro hacia la base, a probar |

**620 × 420 × 260 mm es un objetivo de empaquetado**, no el mínimo que ya funciona. Se reserva una longitud aproximada de 90 mm para entrada y 110 mm para salida, más 400 mm de cámara y 20 mm para cierres. La base tendría unos 100 mm de alto; el resto corresponde a cámara y marcos. Las reservas se revisarán al medir conectores, recipiente, ventilador, soportes y radios de giro. La fuente externa y la holgura necesaria para ventilar y extraer el cajón quedan fuera de esas medidas.

La superficie ocupada por la carcasa bajaría de 0,3192 a 0,2604 m²: **18,4 % menos**, a cambio de 50 mm más de altura. El volumen exterior de referencia subiría de 67,03 a 67,70 litros, aproximadamente un 1 %. La mejora buscada es de integración y espacio de mesa, no una reducción demostrada del volumen total. La comparación anterior no incluía el depósito externo de B0.

Con la cámara de 400 × 150 mm, el cociente de la envolvente frontal del coche sigue siendo 15 %. No representa su área frontal real. Estrechar a 360 mm daría 16,7 % y a 320 mm, 18,75 %. Por eso se conserva primero el ancho de 400 mm y se ensayan paredes laterales móviles: 400 → 360 → 320 mm, ampliando de nuevo si empeora el patrón. La influencia de las paredes está documentada por [Virginia Tech](https://www.aoe.vt.edu/instruction/aoe3054/expt1.html); no se fija un umbral que garantice comportamiento de aire libre.

La reducción de ancho podría permitir posteriormente carcasas de aproximadamente 380 o 340 mm, sin prometer ahora esa compactación. Para coches más largos o altos se recalculan márgenes y paso libre: la escala por sí sola no garantiza que todas las miniaturas quepan. Un suplemento de altura de 30 mm permite comparar cámaras de 150 y 180 mm; aumenta la altura total y se debe cotizar.

La [base de 14 coches 1:18 y su efecto en C1](03-base-coches-1-18.md) permite seleccionar la miniatura y recalcular márgenes, sección y caudal. El 296 GTB y el Huracán Performante mantienen por estimación 80 mm de estela dentro de los 400 mm; un Sián necesitaría aproximadamente 417 mm para conservar 60 mm delante y 80 mm detrás. No se reserva una cámara universal: se medirán el coche elegido, su ala y retrovisores y se ajustarán cámara, apoyo y boquillas. La [hoja editable](../outputs/coches-1-18-20261003/base-coches-1-18.xlsx) deja el coste C1 pendiente hasta cotizar sus componentes; las cifras B0 se identifican como históricas.

## Recorrido del aire

```text
Aire ambiente → Cámara de entrada → Enderezador → Boquillas → Coche → Cámara de salida
                                                                           ↓
                                                Recogida de gotas → Extractor en base
                                                                           ↓
                                                            Rejilla al ambiente

Depósito de agua → Atomizador → Recogida de gotas → Selector → Grupos de boquillas
```

La entrada conserva aire ambiente y preparación del flujo antes de la miniatura. El ventilador permanece después del coche. La propuesta traslada el extractor a la base, bajo el extremo de salida, mediante una cámara de giro con piezas intercambiables. El recorrido húmedo ocupa ese extremo; no pasa abierto por el compartimento de control ni por el depósito.

Para explorar el empaquetado, el ventilador de 120 mm puede orientarse horizontalmente, aspirando desde arriba y descargando en una cámara inferior con salida lateral. Esto necesita comprobar pérdidas, separación, reparto del caudal y agua en el ventilador. No basta con que el componente quepa: si el giro empeora las trazas, se amplía el colector o se vuelve temporalmente a la extracción recta del banco B0. La entrada compacta de 90 mm también se compara con el módulo recto anterior; cartucho y transición no se dan por validados.

Intervalo inicial conservado: velocidad media de ensayo 0,2–0,4 m/s, equivalente por cálculo a 43,2–86,4 m³/h en la sección de 0,06 m². Debe medirse con el conjunto montado. La especificación de caudal libre de un ventilador no confirma este funcionamiento.

**C1 es de circuito abierto**: puede salir niebla por la rejilla. Un recogedor de gotas no captura todo el aerosol. La recirculación y la retención de niebla se estudiarán si hacen falta después de comprobar el efecto; no se atribuye a la carcasa una función de captura que no se ha ensayado.

## Trazas: tres modos con un generador compartido

| Modo propuesto | Salidas iniciales | Zonas que se intenta observar |
| --- | --- | --- |
| Perfil | Tres salidas en el plano central, a distintas alturas | Desvío ante el morro, capó/parabrisas, techo y continuidad hacia la estela. |
| Laterales | Dos salidas desplazadas lateralmente, una por lado | Desvío alrededor de aletas, ruedas y flancos, según el coche y la posición de las salidas. |
| Conjunto | Los dos grupos abiertos: cinco salidas | Vista general, solo si las trazas siguen separadas y el coche permanece visible. |

Todas las salidas se sitúan **antes del coche**, inicialmente 25–30 mm antes del morro, y apuntan en el sentido del aire. No se dibuja una trayectoria como resultado previsto: algunas trazas podrán desviarse, mezclarse o dejar de ser visibles. La estela se observa siguiendo las trazas que vienen desde delante. El modo lateral requiere comprobar la perspectiva de observación; una traza del lado opuesto puede quedar oculta.

No se promete mostrar el flujo bajo el coche: la altura al suelo, el fondo cerrado de algunas miniaturas y la luz pueden impedirlo. Se probaría por separado si el modelo lo permite, manteniendo registrada la posición del coche y su separación respecto al suelo.

El primer montaje utiliza **una boquilla móvil** para descubrir las posiciones útiles. Después se fabrica un soporte con cinco salidas ajustables y dos ramas: perfil y laterales. Se prueban tubos de longitud semejante y restrictores intercambiables para equilibrar el suministro. Diámetro interior de partida: 2–3 mm, sin asumir que el atomizador podrá abastecer las cinco simultáneamente.

El selector de tres posiciones puede accionar dos válvulas mecánicas mediante una leva: perfil abierto, laterales abiertos o ambos abiertos. Debe cerrar de forma repetible y evitar una posición estable con ambas ramas cerradas mientras se genera niebla. La mezcla de gotas, estanqueidad y esfuerzo del mando se ensayan antes de adoptarlo. Si resulta difícil de limpiar o inconsistente, se compara con válvulas eléctricas: su coste y compatibilidad con aerosol están pendientes.

Se propone mantener **un atomizador de agua compartido**. La aspiración pasiva desde un recipiente con entrada de aire regulable se prueba primero; no se supone suficiente para todas las ramas. Se reserva espacio para un pequeño suministro auxiliar regulable si hace falta, sin seleccionarlo aún. La niebla debe entrar con poco impulso adicional para no dominar el movimiento que queremos observar. [NASA](https://www.grc.nasa.gov/www/K-12/airplane/tunvsmoke.html) explica este criterio; [Virginia Tech](https://www.aoe.vt.edu/instruction/aoe3054/expt1.html) documenta inyección múltiple de niebla de agua y obstrucciones por gotas. Estos precedentes justifican el ensayo, no validan nuestra combinación de componentes.

## Un botón y un ciclo automático

Objetivo de experiencia: pulsar y observar el efecto durante 15–30 segundos, sin mantener el botón apretado. Primer ajuste propuesto de ciclo completo: **30 segundos**.

| Tiempo provisional | Acción |
| --- | --- |
| 0–3 s | Encender luz y extractor, estabilizar el aire. |
| 3–23 s | Habilitar niebla durante 20 s en el modo elegido. |
| 23–30 s | Detener niebla y mantener extracción para despejar la cámara. |
| Desde 30 s | Apagar extractor; volver a espera. |

La ventana de habilitación no equivale exactamente al efecto visible: hay tiempo de transporte en los tubos y niebla residual. Se mide desde que llegan las trazas útiles hasta que desaparecen. El objetivo inicial es conseguir al menos **15 segundos útiles** con este ciclo. Si no se logra, se ajustan transporte, dosificación y tiempos antes de fijar la duración al usuario. No se considera validado un arranque en tres segundos: algunos equipos de referencia tienen calentamiento o preparación apreciables.

Un pequeño controlador temporiza extractor, habilitación del atomizador e iluminación. Los ajustes de aire y niebla quedan accesibles detrás de una tapa durante las pruebas, sin añadir controles complejos al frente. El módulo [Seeed Grove Water Atomization](https://wiki.seeedstudio.com/Grove-Water_Atomization/) ya propuesto permite habilitación digital; eso no confirma su respuesta ni su caudal en nuestro circuito.

Pulsar durante el efecto cancela la niebla y pasa a despejado. Las pulsaciones durante el despejado no alargan el ciclo. El modo se cambia en espera; en ensayos manuales se registra si cambiarlo durante la marcha perjudica la repetibilidad. Al restablecer alimentación, el sistema queda en espera, sin iniciar un ciclo automáticamente. La iluminación en espera queda como ajuste de ensayo, no como función confirmada.

## Ensayos antes de cerrar la carcasa

| Ensayo | Comparación / registro | Condición para avanzar |
| --- | --- | --- |
| Transporte | Una salida, tubo corto, con y sin asistencia | Registrar tiempo de llegada y obtener 15 s útiles de traza en tres ciclos. |
| Cámara vacía | B0 recto frente a C1 compacto; mismas posiciones y velocidad medida | Trazas identificables desde la posición de observación, sin mezcla previa que impida entender el efecto del coche. |
| Modos | Perfil, laterales y conjunto; coche y ajustes iguales | Vídeo con trazas y coche visibles; descartar conjunto si lo oculta. |
| Ancho y altura | 400/360/320 mm de ancho; 150/180 mm de alto, una variable cada vez | Elegir la menor configuración que conserve el efecto útil para la miniatura ensayada. |
| Ciclos repetidos | Diez ciclos de 30 s, con 30 s de espera entre ellos; registrar temperatura y humedad | Sin pérdida progresiva del efecto, obstrucciones ni gotas alcanzando electrónica. Interrumpir si aparecen problemas. |
| Despejado | Tras cortar generación, registrar cámara y salida | Medir desaparición de niebla y ajustar el tiempo; no prometer despejado completo en 7 s sin vídeo. |
| Mantenimiento | Extraer depósito, recoger agua, limpiar salidas y ventanas | Acceso sin desmontar toda la vitrina; registrar tiempo y herramientas. |

Los tiempos, número de ciclos y criterios son objetivos propios de prueba, no resultados ni límites certificados. Se registran dimensiones reales del coche y el caudal o velocidad medidos. El suelo fijo y las paredes influyen en lo observado; no se presenta como medición de resistencia ni reproducción validada del coche real.

## Reducir coste después de demostrar el efecto

1. Compartir un atomizador y un extractor entre todos los modos, si las pruebas muestran suministro suficiente.
2. Usar cinco salidas solo si aportan información visible; eliminar las que no aporten nada y comparar con un único peine fijo.
3. Fabricar conductos de prueba por impresión 3D y reducir material tras validar paredes, uniones y resistencia. No imprimir superficies transparentes.
4. Repetir tornillos, conectores, juntas y espesores de panel; calcular consumo de material y tiempo de montaje.
5. Comparar selector mecánico y válvulas eléctricas por coste completo, limpieza, fugas y fiabilidad.
6. Integrar temporizador y control del extractor para evitar mandos comerciales separados cuando el circuito esté verificado. El coste no se supone menor sin cotizar.
7. Separar costes de aprendizaje y herramientas de los costes repetidos por vitrina. Cotizar 1, 10 y 50 unidades antes de elegir un proceso de producción.

El presupuesto de C1 deberá añadir controlador, botón, selector, ramales, colector de giro y compartimentos integrados. Podrá reutilizar componentes de B0, pero su coste final no está calculado. La fuente puede permanecer externa durante la integración; una única alimentación con ramas adecuadas se estudiará al cerrar consumos y conectores.

## Información pendiente

- Medidas del Huracán Performante 1:18 elegido: confirmar referencia Maisto 31391 y medir ala y envolvente. La vitrina y la posición final de boquillas se ajustarán a esas medidas. La fijación será desmontable para limpiar, aunque la vitrina no se diseñe como universal.
- Modelo de impresora y material: por ahora, módulos de hasta 180 mm por eje, con uniones y orientación pendientes de verificación.
- Cuánta niebla al ambiente y qué ruido resultan aceptables durante las pruebas.
- Dimensiones físicas de una miniatura concreta y disposición real de componentes. Antes de fabricar se necesitan modelo 3D, tolerancias, drenaje y esquema de conexión revisado.

El banco anterior se conserva en [01-prototipo.md](01-prototipo.md) como referencia B0 para comparar el flujo. **C1 es una propuesta histórica; la referencia mecánica actual es C3-M4. Ninguna revisión C3 ha pasado aún ensayos físicos.**
