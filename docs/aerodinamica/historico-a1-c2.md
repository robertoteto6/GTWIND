# Aerodinámica y colocación del humo — GTWIND

**Actualización 4/10/2026:** el objetivo mecánico pasa a [C3-D1, 40 × 24 × 21 cm](../14-vitrina-40cm.md). Esta guía conserva las coordenadas y pruebas C2. La caja M1 se traslada completa; el arnés, accesos y flujo C3 necesitan su propia validación.
**A1 · 4 de octubre de 2026.** Sección de trabajo para decidir dónde colocar cada coche 1:18 y por dónde introducir la niebla. Primera ficha: **Lamborghini Huracán Performante**, candidato Maisto 31391. Cámara de referencia C2-D1: **420 × 400 × 150 mm**.

[Abrir el calculador de colocación](../../outputs/aerodinamica-20261004/calculador-aerodinamica.html) · [Datos editables](../../data/aerodinamica-coches.json) · [Escenarios calculados](../../outputs/aerodinamica-20261004/analisis-aerodinamica.json) · [Matriz de ensayo](../../outputs/aerodinamica-20261004/matriz-ensayos.csv) · [Registro de resultados](../../outputs/aerodinamica-20261004/registro-ensayos.csv)

## Qué permite decidir ahora

El calculador relaciona velocidad del aire, caudal requerido, posición del coche, giro, altura y posición de la boquilla. Sus vistas en planta y perfil permiten comprobar espacios y situar el eje de inyección para ensayar morro, parabrisas, parte superior, flancos y ala. Los preajustes son **puntos de partida para un ensayo**; el efecto visible de cada uno permanece pendiente.

Hay tres tipos de información separados: datos publicados del coche real, cálculos con dimensiones estimadas de la miniatura y futuros resultados medidos. Las líneas discontinuas del visor indican el eje de la boquilla; **no son trayectorias calculadas del humo**. El modelo actual no resuelve el aire alrededor de la carrocería, la separación del flujo, los vórtices ni las fuerzas aerodinámicas.

La niebla del atomizador es un trazador de gotas. Queremos que siga el aire que ya atraviesa la cámara: una salida mucho más rápida puede crear su propio chorro y cambiar el efecto observado. Comparar velocidades ayuda a preparar pruebas, pero una relación de velocidades de 1 no demuestra que la inyección sea inocua. [NASA: visualización con humo](https://www.grc.nasa.gov/www/k-12/airplane/tunvsmoke.html).

## Primera ficha: Huracán Performante 1:18

Las dimensiones publicadas del vehículo real son 4506 mm de largo, 1924 mm de ancho de carrocería, 2236 mm con espejos y 1165 mm de alto. Se utiliza el ancho con espejos para reservar espacio. Dividir por 18 da **250,33 × 124,22 × 64,72 mm**. Son estimaciones, con la altura global del vehículo; no identifican el techo ni la altura del alerón de la réplica. [Ficha oficial de lanzamiento, página 10](https://preview.thenewsmarket.com/Previews/lamb/DocumentAssets/466201_v2.pdf).

El vehículo real incorpora splitter y ala fija con canales y compuertas ALA. Su funcionamiento activo cambia entre configuraciones; la reproducción de esos canales y compuertas en Maisto no está acreditada. No se asignan sus prestaciones a la miniatura. **Cd, área frontal, altura del ala, masa y dimensiones medidas siguen pendientes.** [Descripción oficial de ALA, páginas 2–4](https://preview.thenewsmarket.com/Previews/lamb/DocumentAssets/466201_v2.pdf).

La posición inicial conserva 60 mm desde la entrada de la cámara al plano frontal de referencia, centro lateral a 200 mm y cota inferior de la envolvente a 4 mm del suelo. Esos 4 mm son una hipótesis de apoyo del diseño, no una medida de la distancia libre de los bajos. Con giro cero, quedan **109,67 mm detrás** y **81,28 mm encima** de la envolvente estimada. La reserva CAD de 280 × 145 × 90 mm tiene márgenes propios; no se sustituye ni se reduce por este cálculo.

## Coordenadas que se pueden llevar a la vitrina

Se mide desde la entrada de la cámara: **x** sigue el aire hacia el extractor; **y** cruza los 400 mm de ancho; **z** sube desde el suelo. El centro lateral de la cámara es y = 200 mm. El signo de un desplazamiento lateral siempre se refiere a ese sistema, no a la izquierda del conductor.

Para pasar al CAD C2: **(x, y, z) CAD = (x + 100, y + 16, z + 100) mm**. Las boquillas disponibles tienen punta x = 30 mm local, centro y = 200 mm a alturas 25/55/80 mm y laterales y = 130/270 mm a altura 45 mm. Corresponden a las coordenadas de [C2-D1](../../data/c2-vitrina-digital.json).

El giro se hace alrededor del centro de la envolvente. El control de frente de referencia fija la posición que tendría el coche sin girar; al girarlo cambian el extremo delantero y la distancia de la boquilla al coche. El calculador refleja este cambio. La posición lateral de la boquilla se mantiene referida a la cámara cuando se desplaza el coche.

## Posiciones para buscar efectos diferentes

Todas las salidas empiezan orientadas paralelas al aire y a x = 30 mm. Se prueba **una boquilla** antes de activar varias. Alturas y recorridos se ajustan después sobre la miniatura; no se instalan válvulas ni se añaden modos al programa de control con esta sección.

| Ensayo | Boquilla local: y / z (mm) | Posición inicial del coche | Efecto que se busca observar | Ajuste que puede necesitar |
| --- | --- | --- | --- | --- |
| Morro y perfil bajo | 200 / 25 | Centrado, giro 0° | Desvío de una traza por la parte delantera | Barrer altura hasta localizar el morro real; puede aparecer impacto y difusión |
| Parabrisas y perfil medio | 200 / 55 | Centrado, giro 0° | Subida de la traza por capó/parabrisas | La altura de cada superficie se mide antes de fijar la salida |
| Parte superior | 200 / 80 | Centrado, giro 0° | Traza que cruza por encima y permite buscar el contorno superior | A 80 mm está 11,28 mm sobre el máximo estimado con apoyo: bajar gradualmente para acercarla |
| Flanco y− | 130 / 45 | Centrado, giro 0° | Paso junto al lateral y zona de espejos | La salida queda 7,89 mm fuera del semiancho máximo estimado; acercar el coche o la boquilla según el resultado |
| Flanco y+ | 270 / 45 | Centrado, giro 0° | Comparación del lateral opuesto | Mantener velocidad e iluminación al comparar los dos lados |
| Ala y salida posterior | 200 / barrido 55–80 | Centrado, giro 0° | Buscar paso cerca del ala y evolución tras ella | La altura del ala es desconocida; el punto de entrada no garantiza llegada al ala tras cruzar la carrocería |
| Asimetría | 200 / 55 | Giro inicial +10°, repetir a −10° | Diferencias de recorrido entre ambos lados y cambios detrás | Registrar giro y márgenes; no equivale a reproducir un giro real del vehículo |

A ±10°, la envolvente estimada pasa a **268,10 × 165,80 mm** en planta. Girando alrededor del centro inicial, quedan aproximadamente 51,12 mm antes, 100,78 mm después y 117,10 mm a cada pared lateral. El ancho supera los 145 mm de la reserva CAD, aunque cabe en la cámara nominal: hay que revisar los componentes próximos antes de montar ese giro. Son espacios geométricos; no determinan la longitud física de la estela. Las posiciones fuera de la cámara se marcan como incompatibles.

Los controles permiten explorar posiciones que requieren recolocar apoyos o guías. Una posición válida dentro de la cámara no comprueba choque con mástiles, tubos, ruedas, luces o paredes de la carcasa. Verificar ese encaje contra el CAD antes de fabricar una modificación.

## Cálculos y condiciones

Se usa aire ambiente supuesto: densidad **ρ = 1,20 kg/m³**, viscosidad dinámica **μ = 1,81 × 10⁻⁵ Pa·s**. La velocidad de la cámara es un objetivo hasta medirla; no se deduce de las RPM del ventilador. La [guía de transporte C2-E1](../07-desarrollo-digital-c2.md) y sus revisiones estudian las pérdidas de los tubos por separado.

| Magnitud | Fórmula | Para U = 0,30 m/s y Huracán estimado | Uso y límite |
| --- | --- | --- | --- |
| Caudal requerido en cámara | Q = A_cámara U | 64,80 m³/h | Sección nominal 0,060 m²; no calcula el punto de trabajo del ventilador |
| Reynolds por longitud | Re = ρ U L / μ | 4979 | Sirve para documentar la condición; no certifica flujo laminar sobre el coche |
| Presión dinámica | q = ρ U² / 2 | 0,054 Pa | Escala del flujo uniforme; no es presión local ni pérdida del circuito |
| Tránsito de una longitud | t = L / U | 0,834 s | Aire a velocidad uniforme, sin rodear la carrocería |
| Tránsito desde punta al plano frontal | t = distancia / U | 0,100 s a 30 mm | Excluye depósito, tubo, mezcla y el cambio local de velocidad |
| Caudal por boquilla de Ø2 mm | Q_b = U_b πd²/4 | 0,05655 L/min a U_b = 0,30 m/s | Hipótesis por salida; el caudal real debe medirse |
| Relación de velocidades | U_b / U | 1 | Compara inyección con corriente; sin umbral de aceptación validado |
| Relación de densidad de flujo de momento | ρ_b U_b² / (ρ U²) | 1 con igual densidad | Comparación local, sin sumar áreas; no es una fuerza total |
| Ocupación de envolvente desde suelo | W_proyectado (H + z_base) / A_cámara | 14,23 % | Cota rectangular de diseño; no mide bloqueo por área frontal ni corrige paredes |

Las fórmulas de caudal, Reynolds y presión dinámica se apoyan en [NASA: continuidad](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/mass-flow-rate/), [NASA: Reynolds](https://www.grc.nasa.gov/www/k-12/airplane/reynolds.html) y [NASA: presión dinámica](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/dynamic-pressure/). Para el giro β se usa L_proyectado = L |cos β| + W |sin β| y W_proyectado = W |cos β| + L |sin β|.

Con U = 0,20 / 0,30 / 0,40 m/s, el caudal objetivo es **43,20 / 64,80 / 86,40 m³/h** y Re es aproximadamente **3319 / 4979 / 6639**. El paquete incluye 27 combinaciones de esas velocidades, giro −10/0/+10° y velocidad de salida 0,15/0,30/0,60 m/s. La matriz añade las siete posiciones de humo, con **34 condiciones propuestas** en total. Es una comparación de supuestos, no ensayos realizados. La matriz se regenera; las observaciones se guardan en el registro separado.

La fuerza de resistencia F = q Cd A_frontal solo se habilita en el motor cuando existen **Cd y área frontal medidos de la miniatura, fuente y configuración del ensayo**. Actualmente devuelve resultado pendiente. Incluso con esos datos solo estima fuerza en la condición del coeficiente; no calcula la distribución sobre la carrocería ni el choque local del chorro. La carga vertical necesita su propio coeficiente y ensayo, todavía ausentes.

## ¿Las gotas siguen al aire?

El diámetro de gota del equipo no está medido. Se compara sensibilidad a **2/5/10/20 μm**, suponiendo gotas esféricas de agua, densidad 1000 kg/m³, sin evaporación y en régimen de Stokes. El tiempo de respuesta aproximado es τ = ρ_gota d²/(18μ); del equilibrio entre gravedad y arrastre de Stokes se deriva la velocidad de caída v_s = (ρ_gota − ρ_aire) g d²/(18μ). Estas relaciones son un modelo simple de partícula, no una simulación de la niebla. [NASA: técnicas de medición de flujo, página 89, ecuación 8.1 para el tiempo de respuesta](https://tfaws.nasa.gov/wp-content/uploads/Non-Intrusive-Measurement-Techniques-for-Flow-Characterization-of-Hypersonic-Wind-Tunnels-Paper.pdf). El [registro de fuentes](../../outputs/aerodinamica-20261004/fuentes.json) identifica el acceso al extracto indexado y la aproximación continua utilizada.

A 0,30 m/s, en el tiempo ideal de recorrer 250,33 mm, la caída calculada sería aproximadamente **0,10 / 0,63 / 2,51 / 10,04 mm**, respectivamente. Es una razón para registrar tamaño del trazador, condensación y cambios de altura. La distribución real de gotas, humedad, temperatura, mezcla, paredes y curvas de flujo pueden cambiar mucho el resultado. El valor inicial de 10 μm es una hipótesis de sensibilidad; no es una especificación del atomizador.

La aproximación continua omite corrección de deslizamiento, interacción entre gotas y deposición en superficies. Un tiempo de respuesta pequeño comparado con L/U no demuestra que las gotas sigan estructuras pequeñas alrededor de espejos o del ala.

## Cómo convertir las posiciones en resultados

1. Medir miniatura completa con espejos/ala, altura de apoyo y alturas de morro, techo y ala; revisar huecos reales y bajos. Cerrar puertas y capós. Registrar referencia, fecha y medidas sin sustituir desconocidos por cero.
2. Medir la velocidad con la cámara vacía y sin niebla en varios puntos, después con el coche colocado. Registrar método, variación y ajuste del ventilador. Las RPM por sí solas no dan velocidad en la cámara.
3. Con una salida, fijar posición centrada y probar primero 0,20/0,30/0,40 m/s con el mismo trazador y luz. Ajustar el caudal de la boquilla registrando el cambio; comprobar también la traza sin coche para distinguir perturbación de inyección y efecto de la carrocería.
4. A velocidad constante, recorrer los preajustes y modificar solo una variable cada vez. Grabar vista lateral y superior, con una referencia de tamaño. Repetir el barrido de ala y el giro con ambos signos.
5. Anotar configuración, velocidad medida, caudal o velocidad de salida medida, vídeo, visibilidad, tiempo útil, dispersión, gotas y residuos. Repetir las configuraciones elegidas para comprobar que el efecto se reproduce; escoger las que dejen ver el coche durante los 15–30 s buscados.
6. Marcar cada posición como probada solo al enlazar su evidencia. La matriz de ensayo tiene resultados pendientes; la regeneración conserva el registro editable existente. No usar el firmware seco vigente para habilitar niebla hasta cerrar su interfaz según la documentación eléctrica.

## Añadir más coches

Cada entrada de [aerodinamica-coches.json](../../data/aerodinamica-coches.json) conserva un ID estable de la [base 1:18](../../data/coches-1-18.json), referencia, escala, dimensiones estimadas, dimensiones medidas y campos de ensayo. La ficha inicial activa es GT18-006. Para añadir otro modelo, incorporar su ficha y sus fuentes, medirlo cuando sea posible y crear preajustes asociados; los campos desconocidos siguen en `null`.

Las tres medidas positivas de una miniatura y su evidencia sustituyen la envolvente estimada. El calculador admite explorar medidas manuales, identificadas como entrada del usuario; guardar esa configuración no actualiza por sí solo los datos maestros. No heredar alturas de morro/ala, resultados de humo ni coeficientes del Huracán al cambiar de coche.

Desde la raíz del proyecto:

```sh
python3 cad/analizar_aerodinamica.py
python3 tests/aerodinamica_test.py
```

El generador usa Python estándar y admite configuración/salida alternativas. El visor funciona localmente y exporta sus ajustes. Las vistas y cálculos no cambian el firmware, las mallas de fabricación ni el catálogo histórico. [Archivos del paquete](../../outputs/aerodinamica-20261004/LEEME.md).

## Para predecir el recorrido alrededor de la carrocería

La siguiente ampliación requiere geometría real de la miniatura, obtenida de un modelo fiel o escaneo con derechos de uso, incluyendo espejos, ala, bajos, ruedas y soportes. Antes de resolver flujo se necesitan velocidad y condiciones de entrada, suelo fijo, paredes y salida del túnel, además del trazador que se utilice.

El estudio numérico deberá comprobar calidad de malla, balance de caudal, convergencia temporal y sensibilidad a malla/condiciones. A estas velocidades y escala la elección de régimen/transición debe justificarse. Las partículas se añaden con tamaño y distribución medidos; una animación de líneas no basta para validar su comportamiento. Se comparan finalmente los resultados con trazas grabadas en la vitrina.

Hasta entonces, GTWIND dispone de un **calculador de condiciones y colocación** y un procedimiento para obtener el mapa de efectos de cada coche. A escala geométrica ideal 1:18, el Reynolds de la réplica es dieciocho veces menor que el del vehículo real a igual velocidad en el mismo aire; la fidelidad geométrica de la miniatura sigue pendiente de medir. Suelo fijo, ruedas quietas y paredes también alteran la correspondencia. Las cifras del coche real orientan qué elementos estudiar, sin transferir sus fuerzas ni certificar fidelidad aerodinámica. [NASA: similitud de Reynolds](https://www.grc.nasa.gov/www/k-12/airplane/reynolds.html).
