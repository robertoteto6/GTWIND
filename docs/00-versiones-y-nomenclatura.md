# GTWIND · Versiones, nomenclatura y compatibilidad

## Referencia vigente

La **vitrina compacta C3-M12 / N4** continúa M11: 400 × 240 × 210 mm, entrada de aire trasera Ø4 × 30 mm y cuatro boquillas con colas candidatas. Conserva 91 STL de M11, cinco salidas simultáneas, seis tubos y doce rutas eléctricas; 97 STL y 155 pares M3. Geometría, galgas, pasos internos y mantenimiento en estados declarados comprobados. Nivel de agua, salpicaduras, sellado, condensado, flexión y ensayos reales pendientes. [Guía M12](30-entrada-aire-y-boquillas-c3.md). La entrega E1/M11 se conserva como fuente eléctrica y mecánica anterior.

La electrónica vigente **C3-E1** usa Nano ESP32 definitivo y ESP32-S3 N16R8 de banco externo, una fuente de 12 V y lógica de 3,3 V. Dos esquemas y placa ruteada pasan ERC/DRC nativos; los dos perfiles compilan con niebla OFF y radios sin iniciar. **C2-E6** y **C3-M10** son antecedentes: de sus entregas quedan sólo las entradas que E1, N3 y los candidatos Q fijan por huella. No deben mezclarse sus asignaciones eléctricas de 5 V/Uno con C3-E1.

Para **construir** la electrónica el usuario eligió el 13 de octubre de 2026 el candidato modular **C3-Q8**, sin placa propia y sin soldar. E1 sigue siendo la referencia registrada hasta que Q8 tenga alojamiento en M12 y comprobaciones propias; **C3-P11** plantea ese alojamiento con medidas de módulos aún supuestas y **C3-P12** traza en él cada cable y fija cuánto deben medir los latiguillos; las placas de Q3 a Q7 se conservan, pero no son el camino de construcción.

El antecedente **C3-R1** estudia nueve recorridos curvos sobre M8 sin cambiar piezas. Cuatro candidatos LED quedan nominalmente libres; cinco candidatos de tubo tienen interferencias. No sustituye M8 ni cierra el arnés o sus conexiones. Consulta la [guía de recorridos](23-recorridos-cables-y-tubos-c3.md).

## Estudios y candidatos registrados

Del más reciente al más antiguo. Ninguno sustituye la referencia vigente. `python3 gtwind.py --help` lista la acción que reproduce cada uno; `python3 gtwind.py estado` comprueba sus huellas y permisos y `python3 gtwind.py resumen` da el resultado en una tabla.

**C3-P15** lleva a piezas la variante CELDA de A14, elegida por el usuario el 15 de octubre de 2026, sobre la entrada del circuito E1S1. El extremo de entrada es un panal de 24 mm a todo su fondo, en 21 columnas simétricas con las celdas de M12; tres de ellas son ranuras con un cartucho extraíble cuya lámina lleva por dentro el conducto de cada aguja. Las cinco agujas, tubos comerciales de 2,5 × 0,25 mm pegados sin soldar, asoman 2 mm a la cámara a 1,7 mm o menos de las salidas de A14; no queda ningún soporte en la cámara. Los tornillos de las tapas pasan a celdas superiores macizas; los tubos salen de las salidas del distribuidor M12 y suben por la subida del suelo, que se amplía a 22 mm con parches a una copia de P9, como en P13, cerrando además los pasos que dejan los mástiles. Taladros de equilibrado de Ø1,8–2,4 mm igualan las cinco salidas en la red seca de N4. Comprueba exportación, encaje contra M12, 194 celdas, paredes de 0,8 mm, conductos, ocho tuercas, tubos y la extracción de tapas y cartuchos. La salida S1 sigue sin diseñar y esta geometría sin calcular con contraste de mallas; miniatura sin medir. No sustituye M12/N4 ni E1; fabricación sin liberar. [Guía P15](60-entrada-celdas-c3-p15.md).

**C3-P14** diseña la caja seca modular, tapa y registro como tres sólidos paramétricos y reproduce las dos placas de P11. Amplía la unión de los cuatro resaltes del registro a la tapa y comprueba doce trayectorias de tuerca. Recalcula los huecos P11 y los 41 conductores secos de P12 sobre las piezas nuevas, sin cambiar las medidas máximas ni los latiguillos de Q8; encaje contra M12 y mantenimiento local. Sigue siendo candidato, con módulos sin medir. [Guía P14](59-caja-modular-c3-p14.md).

**C3-P13** corrige los defectos de M12 que P8, P9 y P10 dejaron declarados, sobre sus piezas paramétricas. Cada corrección es una lista de parches que se aplica a copias de las configuraciones de P8–P10, que no se editan. Las seis tuercas de la descarga del ventilador entran por una ranura lateral; los cuatro resaltes del registro del suelo crecen bajo la losa (unión del 5,5 % al 52–71 %) y sus tuercas entran; la losa deja de cortar seis huecos de D1 y M8, con lo que dos tornillos del suelo recuperan el apoyo de la cabeza (54 → 95 %); el puente central crece 2 mm junto a sus pasos y el paso que la campana no deja cerrar pasa a ser una muesca abierta declarada; los puentes laterales crecen 1 mm y las ranuras del lado 2 se abren en espejo; las pestañas de los zócalos crecen 0,6 mm y sus tuercas bajan lo mismo (labio de 0,4 → 1 mm). Cambian 15 piezas, sólo en las zonas declaradas, sin mover ningún tornillo ni el exterior. Se repiten todas las comprobaciones de P8–P10 sin incidencias M12. Queda fuera el registro de `tapa_control`, que sigue siendo malla. No sustituye M12/E1; fabricación sin liberar. [Guía P13](58-correcciones-estructurales-c3-p13.md).

**C3-P12** traza cada cable del arnés de Q8 por la bandeja de P11, con las bornas de los módulos en posiciones supuestas: recorrido ortogonal más corto en celdas de 1 mm por cada nivel, rodeando módulos, mandos, empalmes y columnas, con cambio de nivel sólo donde la placa superior deja paso, más las rutas eléctricas de M12 fuera de la caja. De ahí salen la medida a la que se corta cada cable AWG22 y la longitud mínima de los cables que traen las piezas compradas, que la lista de compra de Q8 pide ahora: jack 35 cm, portafusibles 25, convertidor 30, alargador del ventilador 50, conectores de la tira LED 90 y puente del divisor 40; el alargador de 30 cm y el jack de 15 cm no llegaban. Comprueba también la ocupación de cada paso (17 % como máximo) y el sitio para doblar el cable en cada salida; por ese motivo revisa P11: la zona de empalmes inferior pasa 2 mm a la derecha y recibe los cables por detrás, el portafusibles y la columna derecha pasan 1 mm atrás y la zona superior 1 mm. Sin piezas nuevas; bornas, latiguillos y diámetros supuestos. No sustituye M12/E1; fabricación sin liberar. [Guía P12](57-arnes-modular-c3-p12.md).

**C3-P11** da sitio al arnés de Q8 en la caja seca de M12 y fija con ello la medida máxima de cada módulo y de cada mando que se compre. Mide el interior de la caja sobre su malla (107 × 116 × 60 mm) y comprueba que con los apoyos, estantes y repisas de E1 el arnés no entra. Propone la misma caja con el interior vacío —exterior, fijaciones y tapa intactos— y una bandeja de dos niveles: dos placas perforadas de 100 × 114 mm sobre separadores M3 comerciales, que se arma en la mesa y baja entera. Pulsador, potenciómetro y jack van en los tres taladros que M12 ya tiene en el frente; como las dos paredes suman 6,2 mm, la caja lleva dos pasos para que potenciómetro y jack se sujeten sólo a la pared de la base, y el cuerpo de los tres queda reservado tras ella. El adaptador del Nano va detrás, girado, con sus taladros de ficha en la placa superior y el Nano entre los resaltes del registro. Cinco huecos comprobados por ocupación en celdas de 1 mm y nueve empalmes con zona y capacidad; relés y adaptador con el Nano quedan sin margen de altura (21 y 26 mm). La caja es una malla derivada, no un sólido paramétrico; medidas de módulos y de mandos supuestas; rama del atomizador sin resolver. Revisado el mismo día por C3-P12 para dejar sitio a la salida de los cables. No sustituye M12/E1; fabricación sin liberar. [Guía P11](56-alojamiento-modular-c3-p11.md).

**C3-Q8** es el camino que el usuario eligió para construir la electrónica: módulos comerciales, sin placa propia y sin soldar. Un Nano ESP32 sobre su adaptador de bornas gobierna un módulo de cuatro relés que conmuta ventilador, luces y atomizador; un convertidor fijo da los 5 V y un divisor permite al programa vigilar el bus de 12 V. Jack, potenciómetro y pulsador son piezas de panel con sus cables ya montados, para los taladros del frente de la base. El flujo comprueba el cableado declarado como una netlist —49 conductores, 18 redes y diez empalmes de palanca—, la tensión que tolera cada terminal, las corrientes nominales (57 % del fusible de 2 A) y la ventana del bus; genera lista de compra, tabla de conexiones, esquema y hoja de puesta en marcha. El programa conserva el ciclo de E1 byte a byte, deja de invertir el PWM y compila en los dos perfiles. La rama del atomizador queda fuera del montaje seco. Pierde los fusibles por rama, los supervisores y las protecciones de Q6 y Q7. Sin compras, hardware ni lecturas; módulos genéricos sin ficha, y el arnés no cabe en un nivel de la caja seca de M12: su alojamiento lo plantea C3-P11. No sustituye E1; niebla OFF. [Guía Q8](55-electronica-modular-c3-q8.md).

**C3-Q7** añade a la placa de Q6 la protección de potencia pendiente y corrige sus límites de fabricación. Un TPS26600 entre F12 y los fusibles de rama bloquea la inversión, corta por sobretensión y subtensión, limita a 2 A y arranca en rampa, con un TVS en la entrada; un TPS25200 limita y corta la sobretensión del rail de 5 V; un zener protege la entrada del tacómetro. La placa de cuatro capas declara el ancho de cada red de alimentación por su corriente, une los pads pasantes a los planos con alivio térmico, mide el paso de cobre garantizado en los planos, añade ocho puntos de prueba y da al interruptor de entrada nueve vías térmicas y cobre RTN en la cara inferior. Dos ERC y el DRC nativos sin incidencias; el circuito de corte de Q6 y el firmware Q5 no cambian. Márgenes calculados de ficha, sin lecturas; térmica del interruptor de entrada sólo estimada y dos hilos nuevos de 2 A sin recorrido en M12. No sustituye E1/Q6; niebla, carga seca y WDI OFF. [Guía Q7](54-proteccion-potencia-c3-q7.md).

**A15-C3** calcula sobre el circuito E1S1 de A13 el mismo aire y las mismas trazas con dos coches: el de secciones supuestas de A12–A14 y la carrocería del Huracán Performante reconstruida de la malla que aportó el usuario, escalada al largo publicado por el fabricante. Dos soportes de A14 (mástiles M12 y agujas en el panal), cada uno con los dos coches, con una zona fina común de 1,4 mm alrededor del coche. El orden de los soportes de A14 no depende del coche; cambia por dónde rozan las trazas la carrocería. La carrocería de malla queda como obstáculo de los estudios de aire nuevos; A12–A14 conservan el supuesto. Malla de terceros y miniatura sin medir; una malla de cálculo, sin aerosol ni validación física. No sustituye M12/N4, E1 ni A12–A14. [Guía A15](53-coche-real-a15.md).

**A14-C3** compara sobre el circuito E1S1 de A13, elegido por el usuario, cuatro formas de sujetar y repartir las salidas de humo: los mástiles de M12, un peine exento de perfiles finos, un peine integrado en el panal frontal y agujas dentro de las celdas del panal, sin soportes en la cámara. Mismo coche, numérica y caudal impuesto que A13, con una zona fina común donde nacen las trazas. Lee el aire en ese tramo y el recorrido medio de cada traza hasta la cola del coche: cinco salidas activas con los caudales N4, nueve añadidas sin chorro y seis sondas de aire libre. Soportes sin piezas diseñadas ni tubos; una malla, turbulencia modelada, sin aerosol ni validación física; diseño sin seleccionar. No sustituye M12/N4, E1 ni A13. [Guía A14](52-peine-de-trazas-a14.md).

**C3-P10** migra las diecisiete piezas de estructura bajo el suelo: seis placas de unión de la base, cuatro puentes del suelo, seis zócalos ocultos de la cubierta y la tapa del registro. 75 sólidos paramétricos y 22 mallas M12. Recalcula montaje, servicios y las comprobaciones de P9 y añade diez empalmes con la unión de los módulos, cinco pasos por los puentes con su ligamento, 46 asientos, 34 trayectorias de tuerca con la pared de su alojamiento, doce cuellos de pestaña y los dos asientos del vidrio. Declara tres debilidades de M12: los pasos de tubo de M10 casi cortan el puente central y abren su canto, un paso de cable entra en la ranura de una tuerca de un puente lateral y los labios sobre las tuercas de los zócalos miden 0,4 mm. No sustituye M12/E1 ni libera fabricación. [Guía P10](51-estructura-parametrica-c3-p10.md).

**C3-P9** migra los seis módulos de la base y los seis del suelo de la cámara, reconstruidos como dos cuerpos con sus etapas D1–M12 y partidos al final. 58 sólidos paramétricos y 39 mallas M12. Recalcula montaje y servicios y añade nueve pasos de servicio, doce aberturas, 94 asientos, el apoyo de 88 avellanados, diez trayectorias de tuerca, doce uniones de resalte y dos operaciones. Declara tres defectos de M12: el registro del suelo de M11 sin unión ni entrada de tuerca, dos apoyos de tornillo reducidos por taladros de D1 y seis huecos heredados en el suelo. No sustituye M12/E1 ni libera fabricación. [Guía P9](50-base-y-suelo-parametricos-c3-p9.md).

**C3-P8** migra las quince piezas impresas de entrada y salida de aire: conductos de subida, plenum con panal, paredes, tapas, rejilla, placa, cuello, caja y conducto de descarga. 46 sólidos paramétricos y 51 mallas M12. Recalcula montaje y servicios y añade nueve pasos de aire con sonda y testigo, 38 asientos, 34 trayectorias de tuerca y cinco retiradas. Declara un defecto heredado de M1: seis tuercas de la caja y el conducto de descarga no tienen trayectoria de carga. No sustituye M12/E1 ni libera fabricación. [Guía P8](49-extremos-parametricos-c3-p8.md).

**C3-P7** retoma el borrador aplazado y migra los tres mástiles de boquillas: 31 sólidos paramétricos y 66 mallas M12. Recalcula montaje, 18 servicios y seis puertos; añade cinco pasos de tubo, once trayectorias de tuerca y tres despegues de mástil con vidrio y reserva del coche presentes. No sustituye M12/E1 ni libera fabricación. [Guía P7](48-mastiles-parametricos-c3-p7.md).

**A13-C3** compara el circuito seco M12 de A12 con tres revisiones candidatas: entrada frontal directa, salida a todo el ancho y ambas. Mismo dominio, malla gruesa y numérica de A12, con caudal impuesto en la descarga; cuatro variantes dentro de criterio. Mide presión necesaria y reparto en la cámara y lista las piezas M12 que cada variante afectaría. Volúmenes de paso sin piezas diseñadas ni encaje; una malla, sin contraste ni validación física; diseño sin seleccionar. No sustituye M12/N4, E1 ni la campaña A12. [Guía A13](47-revision-circuito-aire-a13.md).

**C3-Q6** resuelve en esquema los bloques de corte que Q4 dejó pendientes: vigilante, memoria, temporizador de cualificación, puerta final y rearme físico, con WDI en GPIO4. Dos esquemas pasan ERC y la netlist nativa coincide con la declarada; el modelo de circuito no concede lo que el contrato Q4 niega, con cuatro desviaciones declaradas. Placa de cuatro capas (planos interiores de GND y 3,3 V) ruteada, con DRC nativo y paridad sin incidencias; firmware Q5 sin cambios, sin hardware. Niebla, carga seca y WDI OFF; no sustituye E1/Q3. [Guía Q6](46-circuito-corte-c3-q6.md).

**A12-C3** diagnostica el circuito completo de aire de M12, con impulsión ideal, cinco fuentes N4/K2 y sensibilidades de coche y malla. Estudio independiente con OpenFOAM Foundation 14; aprobación condicionada a continuidad, balances, contraste analítico y convergencia. Dimensiones exactas de Maisto 31391 desconocidas. Sondas temporales del 10 de octubre corrigen la divergencia de la solución, pero dejan sin resultado aprobado la campaña: quedan por decidir el modo de imponer el caudal y el criterio de residuos. No sustituye M12/N4 ni E1; fabricación sin liberar y niebla OFF. [Guía A12](45-circuito-aire-a12.md).

**A11-C3** estudia inclinación de T2 con siete distribuciones y 27 cálculos, incluidos referencia, control H10 y dos candidatos bajo las mismas sensibilidades. Mantiene cinco fuentes N4 y un disco emisor normal a cada dirección. Orientaciones propuestas, sin CAD, selección definitiva ni validación física. A8/A9/A10 se conservan. [Guía A11](43-orientacion-trazas-a11.md).

**C3-Q5** coordina ventilador y ventana seca en un solo ciclo y prepara WDI tras trabajo completado. Firmware independiente que pasa pruebas de fallos y compila en ambos perfiles; no implementa el circuito Q4 ni modifica placa o arnés. Niebla, carga seca y WDI OFF; no sustituye E1/Q3. [Guía Q5](44-control-coordinado-c3-q5.md).

**A10-C3** compara posiciones propuestas de T2 y del coche supuesto para mejorar aire y trazas antes de continuar la migración CAD. Ocho alternativas y 23 cálculos actuales con sensibilidad; cinco fuentes N4 simultáneas. No selecciona automáticamente un diseño ni valida encaje, miniatura o visibilidad. El borrador P7 quedó entonces aplazado; se completó el 11 de octubre como C3-P7. [Guía A10](42-mejora-aire-y-trazas-a10.md).

**C3-P6** migra cuna y marco del distribuidor, cinco guías y cinco tapas: 28 sólidos paramétricos y 69 mallas M12. Recalcula montaje, 18 servicios y seis puertos; añade retirada local de marco/distribuidor y cuatro trayectorias de tuerca en banco. No sustituye M12/E1 ni libera fabricación. [Guía P6](41-soportes-parametricos-c3-p6.md).

**C3-P5** amplía el conjunto candidato P4 con diez piezas paramétricas del distribuidor: cuerpo, tapa, dos retenedores y seis cartuchos. Reúne 16 sólidos STEP analíticos y conserva 81 mallas M12; comprueba coexistencia, 18 servicios, seis puertos y 15 operaciones de mantenimiento en estados declarados. No sustituye M12/E1 ni libera fabricación. [Guía P5](40-distribuidor-parametrico-c3-p5.md).

**C3-P4** reúne simultáneamente las cinco boquillas P1 y la campana P2 en un candidato completo con 91 piezas M12 conservadas. Se comprueban montaje, 18 servicios y mantenimiento en estados declarados. Seis sólidos analíticos en STEP; el resto sigue como mallas de referencia. No sustituye M12/E1 ni libera fabricación. [Guía P4](39-conjunto-parametrico-c3-p4.md).

**A9-C3** registra de nuevo cámara y cinco puntas M12, impone caudales secos N4 y calcula cinco fuentes simultáneas con controles y sensibilidad de malla. Es una caja simplificada con coche supuesto, sin CFD completo del montaje ni validación física. A8 conserva M6 y sus registros. [Guía A9](38-flujo-m12-cinco-boquillas-a9.md).

**C3-Q4** especifica vigilante y memoria externos para el caso MCU detenido de Q3. Es un contrato de bloques comprobable con visor y preparación de banco; circuito, cualificador de rearme y supervisor de rails pendientes. Conserva Q3 íntegro y M12/E1 vigentes, sin habilitar banco ni niebla. [Guía Q4](37-corte-independiente-c3-q4.md).

**C3-Q3** concreta el contrato Q2 en una placa y dos esquemas candidatos independientes, GPIO9/2 y firmware de supervisión. Niebla y prueba seca deshabilitadas; sin sustitución de E1 ni integración de los dos hilos nuevos en M12. [Guía Q3](36-electronica-grove-c3-q3.md).

**C3-Q2** continúa Q1 con un contrato lógico candidato de supervisión Grove: detección, corte y rearme manual, con alimentación parcial y eventos de fallo modelados. No implementa circuito ni firmware; GPIO y componentes siguen por determinar. M12/E1 permanecen vigentes. [Guía Q2](35-supervision-grove-c3-q2.md).

**C3-Q1** es un estudio independiente de alimentación Grove, aire seco M12 y cobertura de fallos E1. Entrega visor y preparación de ensayos, sin modificar referencias eléctricas/mecánicas ni habilitar niebla. [Guía Q1](34-control-electronica-y-niebla-c3-q1.md).

**C3-P3** identifica un estudio independiente del módulo húmedo sobre M12: cotas, puertos, interfaz transductor/mecha y condensado nominal. No añade piezas ni sustituye M12; capacidad y nivel operativo permanecen desconocidos. [Guía P3](33-modulo-humedo-c3-p3.md).

**C3-P1 / C3-P2** identifican candidatos paramétricos independientes. P1 reconstruye cinco boquillas; P2 reconstruye la campana y comprueba sus interfaces nominales en M12. Conservan la referencia vigente M12/N4 y no son revisiones de montaje. [Guía P1](31-flujo-codex-y-cad-parametrico.md) · [Guía P2](32-campana-parametrica-c3-p2.md).

**C3-N4** identifica el desarrollo CAD de las propuestas N3, integrado como **C3-M12**. Sus registros y cálculos con entrada de 30 mm son independientes de N3. [Guía N4/M12](30-entrada-aire-y-boquillas-c3.md).

**C3-N3** continúa el estudio de niebla sobre M11: propone colas equilibradas y entrada de aire, compara pérdidas sintéticas y prepara nueve ensayos. No modifica STL ni simula aerosol. [Guía N3](29-niebla-y-equilibrado-c3.md).

**C3-N1** identifica el estudio de alimentación/reparto de niebla sobre M9: es una rama de cálculo, sin revisión de STL. El usuario confirma cinco boquillas simultáneas y desarrollo solo digital. [Guía N1](25-reparto-de-niebla-c3.md).

**C3-N2** desarrolla un módulo candidato de conexiones desmontables: diez STL con seis cartuchos de brida y cinco pares M3. Se comprueba espacio en M9 retirando distribuidor y tubos anteriores; su integración con anclajes y rutas anchas se entrega en M10. Se conserva como antecedente independiente; ventilación y sellado pendientes. [Guía N2](26-conexiones-desmontables-c3.md).

## Cómo leer los códigos

| Código | Significado en este proyecto | Estado y relación |
| --- | --- | --- |
| **B0** | Banco de pruebas inicial | Histórico; sirve como referencia para ensayos y costes. |
| **C1** | Concepto compacto y pruebas iniciales | Histórico; no es la vitrina compacta actual. |
| **C2** | Generación anterior de vitrina completa, de unos 66 cm | Antecedente mecánico sustituido por C3; varias decisiones eléctricas siguen como referencia. |
| **C3** | Generación compacta de la vitrina completa | Objetivo actual, con exterior de 400 × 240 × 210 mm. |
| **D1 / D2** | Revisiones mecánicas base y cambios de piezas dentro de C2 o C3, según el documento | No indican electrónica. C3-D1 es la base dimensional; su montaje evolucionó en C3-M1–M12. |
| **Q1–Q8** | Estudios y candidatos de control y electrónica C3 | Q1–Q2 estudian la rama Grove; Q3 es la placa candidata; Q4 el contrato de corte; Q5 el firmware coordinado; Q6 el circuito de corte en esquema y placa de cuatro capas; Q7 la protección de potencia y la fabricabilidad de esa placa; Q8 la electrónica modular sin soldadura, elegida para construir. Ninguno sustituye C3-E1. |
| **C2-E1–E6 / C3-E1** | Revisiones eléctricas, con numeración local por familia | C3-E1 es la referencia vigente ESP32-S3; E6 se conserva como antecedente AVR. |
| **M1, M2…** | Incrementos mecánicos | El contexto importa: C2-M1 actualiza la caja de control; C3-M1–M12 revisan el montaje de la vitrina compacta. |
| **P15** | Entrada E1S1 con agujas CELDA | Panal a todo el fondo, tres cartuchos con cinco agujas, tubos nuevos y suelo delantero ampliado; reparto de caudal recalculado. Salida S1 sin diseñar; candidato sin sustitución de M12. |
| **P14** | Caja seca modular paramétrica | Carcasa, tapa y registro para Q8, con refuerzos del registro y recálculo de alojamiento y arnés. Reproduce las placas P11; candidato sin sustitución de M12. |
| **P13** | Correcciones estructurales de M12 | Corrige sobre las piezas de P8–P10, con parches a copias de sus configuraciones, los defectos de M12 que esos candidatos declararon; repite sus comprobaciones sin incidencias. Cambian 15 piezas. No sustituye M12. |
| **P12** | Recorridos y longitudes del arnés modular Q8 | Traza cada cable por la bandeja de P11 y las rutas exteriores de M12; fija la longitud de corte de cada cable y la mínima de los latiguillos que pide la lista de compra de Q8. Sin piezas nuevas. No sustituye M12. |
| **P11** | Alojamiento del arnés modular Q8 | Caja seca de M12 con el interior vacío, dos pasos para los mandos del frente y bandeja de dos niveles con dos placas perforadas; fija las medidas máximas de compra de Q8. No sustituye M12. |
| **P1–P10** | Candidatos CAD paramétricos C3 y estudio del módulo húmedo | P1 boquillas, P2 campana, P3 estudio húmedo sin piezas, P4–P10 conjuntos que integran distribuidor, soportes, guías, mástiles, extremos de aire, base, suelo y estructura bajo el suelo con las mallas M12 restantes. Ninguno sustituye C3-M12. |
| **A1–A15** | Estudios de aerodinámica y simulación | A8 conserva M6. A9 registra cámara y salidas M12; A10 y A11 comparan posiciones y orientación propuestas sobre esa caja y coche supuesto, con cinco fuentes N4 simultáneas; A12 diagnostica el circuito completo de aire, A13 compara sobre él revisiones candidatas de entrada y salida A14 compara sobre E1S1 soportes y reparto de las salidas de humo y A15 repite dos de ellos con la carrocería del Huracán reconstruida de una malla aportada. Cada cálculo declara su geometría y alcance; no sustituye ensayos físicos. |
| **R1** | Estudio de recorridos y conexiones C3 | C3-R1 analiza candidatos sobre M8; no es una revisión de piezas ni una liberación eléctrica. |
| **N1** | Estudio de alimentación y reparto de niebla C3 | C3-N1 compara resistencias de aire sobre rutas M9; sin transporte de aerosol simulado, presión disponible medida ni geometría alternativa comprobada. |
| **N2** | Módulo candidato de interfaces de niebla C3 | Antecedente independiente de cartuchos; integración de rutas y anclajes en M10. |
| **N3** | Alimentación, equilibrio y arranque de niebla sobre M11 | Estudio de aire seco conservado; propuestas desarrolladas en N4/M12. |
| **N4** | Desarrollo CAD de entrada y boquillas | Integrado en M12; diámetros candidatos sin calibración ni aerosol simulado. |

El patrón general es **familia + área + revisión**. La familia C indica una generación de la vitrina; las letras D, E, M y A distinguen ramas de trabajo. La numeración es local a cada rama, no una secuencia universal: por ejemplo, C3-M7 y C2-E6 pueden coexistir porque describen áreas distintas.

## Secuencia mecánica C3

| Revisión | Cambio principal | Relación con la vigente |
| --- | --- | --- |
| **C3-D1** | Reduce la envolvente y define la distribución compacta inicial. | Base dimensional e histórica. |
| **C3-M1** | Añade montaje inferior desmontable. | Antecedente; sus suelos no deben mezclarse con revisiones posteriores. |
| **C3-M2** | Añade marcos laterales y techo desmontable. | Alternativa con marcos, sustituida por M3. |
| **C3-M3** | Elimina marcos y bridas superiores; propone cubierta de vidrio en U. | Base visual y paneles conservados en M4–M12. |
| **C3-M4** | Sujeta extremos, tapas y rejilla; prepara alojamientos para juntas. | Antecedente de extremos conservados. |
| **C3-M5** | Fija luces y boquillas; prepara pasos locales de cables y tubos. | Pasos, puente delantero y mástiles evolucionan en M9; canales conservados. |
| **C3-M6** | Fija caja y depósito; añade tapas desmontables y preserva el fondo de goteo. | Módulos conservados en M7–M9; campana sustituida en M9. |
| **C3-M7** | Añade retenedores de tira LED y tapas de guía desmontables. | Retención conservada en M8. |
| **C3-M8** | Añade tres peines partidos y 13 reservas locales bajo el suelo. | Antecedente; peine de tubos sustituido en M9. |
| **C3-M9** | Distribuidor y salida lateral; pasos y boquillas revisados, diez recorridos libres. | Antecedente de M10. |
| **C3-M10** | Integra N2 con cuna, marco, seis tubos anchos y cinco boquillas rígidas. | Antecedente de M11; niebla y vidrio se preservan. |
| **C3-M11** | Nano desmontable, quinta rama protegida, registros y doce rutas eléctricas. | Fuente conservada de M12 y entrega eléctrica C3-E1. |
| **C3-M12 / N4** | Entrada trasera y colas de boquilla candidatas integradas. | Vigente con C3-E1; nivel de agua, salpicaduras, sellado, condensado y ensayos pendientes. |

Para reconstruir el montaje vigente, usa las referencias y paquetes indicados en la guía M12/N4 y la entrega eléctrica C3-E1/M11. No combines suelos, paneles, cortes ni paquetes M1/M2/M3 por el mero hecho de compartir las dimensiones exteriores.

## Qué contiene `outputs/`

Desde el 11 de octubre de 2026 `outputs/` guarda sólo lo vigente y se versiona en Git:

- **Referencias, completas:** `c3-entrada-boquillas-20261007` (M12/N4), `c3-niebla-20261007` (cálculo N3/N4), `c3-electronica-20261006` (E1) y `c3-electromontaje-20261006` (M11, fuente de M12 y montaje eléctrico de E1).
- **Estudios y candidatos registrados:** una carpeta por cada entrada de `data/proyecto-activo.json` (P1–P15, Q1–Q8, A9–A15) y el simulador exploratorio A8.
- **Entradas fijadas por huella de entregas retiradas:** ocho huellas KiCad de C2-E6 (`c2-placa-arnes-20261003/fuentes`), catálogo, comprobaciones y GLB de M10 (`c3-integracion-20261006`) y los catálogos y secciones M5/M6 que lee A8 (`c3-servicios-20261004`, `c3-modulos-20261005`).

Las demás entregas —B0, C1, C2, C3-D1 a M10, R1, N1, N2 y A1 a A7— se retiraron por decisión del usuario, y con ellas las fuentes que sólo servían para generarlas o comprobarlas: empaquetadores, planos, pruebas, el calculador A1–A3, el firmware C1 y C2-E1 y las configuraciones C1/C2. Quedan sus guías, como historia del diseño, y los generadores y configuraciones que los estudios vigentes fijan por huella, que sin esas entregas ya no se ejecutan ([tabla en `cad/README.md`](../cad/README.md#antecedentes-c3-d1-a-m10-r1-n1-y-n2)). Los enlaces de las guías antiguas a `outputs/` y a los scripts retirados no resuelven; lo retirado sigue en el historial de Git hasta el commit `a2ebf9d`.

Git no incluye lo que cada acción regenera: el paquete ZIP y el visor con el modelo incrustado de los estudios (`visor-conjunto.html`, `visor-boquillas.html`), las superficies, mallas y campos CFD de A12–A15 y `outputs/historico/`, donde las acciones archivan el paquete anterior al regenerar. En un clon, `python3 gtwind.py estado` y `verificar-m12` funcionan sin más archivos; el resto se obtiene ejecutando la acción correspondiente.

## Qué significan las etiquetas de entrega

- Una fecha como `20261004` indica cuándo se preparó el paquete; no sustituye el código de revisión.
- Un `README` o documento con número de versión propio identifica la revisión editorial de ese documento, no una versión de hardware.
- Un paquete con sufijo como `c3-m4` contiene una entrega de esa revisión. Puede depender de archivos de base que se enlazan en su guía; no implica que sea un conjunto liberado para fabricar.

## Documentos principales

- [Resumen y estado del proyecto](../README.md).
- [Índice de guías](README.md): todas las guías, agrupadas por lo que resuelven, con su entrega y su acción.
- [Historia del proyecto y decisiones registradas](historia-del-proyecto.md).
- [Flujo de trabajo y piloto C3-P1](31-flujo-codex-y-cad-parametrico.md).
