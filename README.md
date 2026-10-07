# GTWIND — Vitrina compacta a escala 1:18 con visualización del aire

Documento de proyecto · actualizado el 7 de octubre de 2026 · Versión 3.6

> **Nomenclatura y estado:** **C3-M12 / N4** es el montaje digital vigente, con entrada de aire y boquillas candidatas; **C3-E1** conserva Nano ESP32 desmontable y ESP32-S3 N16R8 externa para banco. M11 se mantiene como fuente de esta continuación. Consulta la [guía M12](docs/30-entrada-aire-y-boquillas-c3.md), la [entrega eléctrica](docs/28-electronica-compacta-c3.md) y las [versiones](docs/00-versiones-y-nomenclatura.md).

## Idea del producto

**Flujo de desarrollo con Codex:** [guía y piloto paramétrico C3-P1](docs/31-flujo-codex-y-cad-parametrico.md). `python3 gtwind.py estado` comprueba las referencias; `python3 gtwind.py piloto` genera cinco boquillas de sólidos CadQuery, STEP/STL, cálculo con parámetros compartidos y paquete independiente. M12/E1 siguen vigentes; A8 conserva M6. [Visor de comparación P1](outputs/cad-parametrico-p1-20261007/visor-boquillas.html).

Una vitrina con un coche deportivo **a escala 1:18** dentro y trazas de humo que permitan observar cómo pasa el aire real a su alrededor. **1:18 es la escala fija de todo el proyecto**: la elección de la miniatura y el diseño de la cabina, soportes y conductos se desarrollarán para ese tamaño. Las dimensiones de la cabina pueden ajustarse tras las pruebas, manteniendo la escala del coche.

Se desarrollará primero como un prototipo personal, con la posibilidad de convertirlo en un producto para vender después.

La experiencia buscada: encender la vitrina, ver el coche y seguir las trazas de humo mientras recorren su carrocería. El coche y el movimiento del aire serían los protagonistas.

GTWIND es el nombre provisional tomado de la carpeta del proyecto.

## Lo que está definido

| Aspecto | Información confirmada |
| --- | --- |
| Formato | Una vitrina con un coche deportivo dentro. |
| Escala | **1:18, fija para todo el proyecto.** |
| Tamaño de referencia | **C3-M12: 40 × 24 × 21 cm (largo × ancho × alto)**; cámara entre cristales 34,9 × 22,5 × 11,7 cm, entrada nominal 20,8 × 11 cm; reserva del coche 28 × 14,5 × 9 cm. Miniatura pendiente de medir. |
| Efecto | Mostrar de verdad el flujo de aire alrededor del coche mediante trazas de humo. |
| Destino | Primero un prototipo personal; posible comercialización posterior. |
| Presupuesto de pruebas | Flexible para desarrollar vitrinas de ensayo; reducir costes pensando en producción. El límite inicial de 250 € deja de regir esta fase. |
| Miniatura | **Lamborghini Huracán Performante 1:18**, elegido por el usuario; referencia de trabajo Maisto 31391, pendiente de medir. Cada vitrina se ajustará a ese coche. |
| Fabricación | C3-M12: 97 STL, 155 pares M3, tres cortes de vidrio conservados. Placa C3-E1 ruteada; sin impresión, Gerber ni fabricación liberada. |
| Apariencia | **Minimalista, base negra y vidrio sin postes, marcos ni bridas superiores.** Luz baja; cubierta transparente en U. |
| Activación | Botón en la base para un efecto de 15–30 segundos. |
| Trazas | Primer efecto con las cinco boquillas juntas, confirmado por el usuario. Pruebas individuales como diagnóstico; selección por zonas aplazada. |
| Etapa actual | **C3-M12 / N4 con C3-E1:** entrada de aire Ø4 × 30 mm y colas candidatas integradas; 91 piezas M11 idénticas. Dieciocho servicios y pasos internos sin interferencias. Niebla OFF; nivel de agua, salpicaduras, condensado, flexión y ensayos reales pendientes. |

## Desarrollo del primer prototipo

La continuación [C3-M12 / N4](docs/30-entrada-aire-y-boquillas-c3.md) incorpora una entrada trasera Ø4 × 30 mm en la campana y convierte las colas propuestas en boquillas 3D sustituibles. Conserva 91 de los 97 STL de M11 y los 155 pares M3; las cinco salidas, vidrio y electrónica se mantienen. Sólidos, pasos interiores, dieciocho servicios con galga radial de 0,2 mm y seis operaciones de mantenimiento en estados declarados pasan. La red de aire seco K2 recalculada requiere 6,614 Pa supuestos; presión disponible, nivel de agua y niebla sin medir. [Visor con cortes](outputs/c3-entrada-boquillas-20261007/visor-vitrina.html) · [Paquete mecánico editable](outputs/c3-entrada-boquillas-20261007/entrada-boquillas-c3-m12.zip). No hay fabricación liberada.

El estudio [C3-N3, niebla y equilibrio sobre M11](docs/29-niebla-y-equilibrado-c3.md) conserva las cinco salidas simultáneas y compara colas de boquilla sustituibles con interiores 1,80/2,00/2,20/2,50/3,20 mm durante 13 mm, manteniendo codos y puntas Ø2. Un caso de aire seco con entrada propuesta Ø4 y pérdidas sintéticas reduce la diferencia de caudal a 1,009×; necesita 6,477 Pa supuestos, sin presión disponible medida ni niebla simulada. Incluye 27 escenarios, sensibilidad de diámetro/presión, desfase de llenado y nueve ensayos vacíos. [Visor de reparto](outputs/c3-niebla-20261007/visor-niebla.html) · [Paquete de estudio](outputs/c3-niebla-20261007/estudio-niebla-c3-n3.zip). N3 conserva su estudio original sin cambios de STL; su continuación CAD se entrega ahora en M12/N4.

La entrega [C3-E1 / C3-M11](docs/28-electronica-compacta-c3.md) integra el control Nano ESP32, conserva la N16R8 para banco y añade soporte desmontable, dos registros de servicio, quinta rama protegida y rutas de cableado. Placa y esquemas nativos pasan ERC/DRC sin errores, advertencias ni exclusiones. La geometría nominal y los movimientos rígidos declarados pasan; desconexión inicial, flexión, radios comerciales y funcionamiento real siguen pendientes. [Visor sin conexión](outputs/c3-electromontaje-20261006/visor-vitrina.html) · [Conexiones](outputs/c3-electronica-20261006/conexiones.md) · [Paquete editable](outputs/c3-electronica-20261006/gtwind-c3-e1-m11.zip).


El antecedente [C3-M10, integración de conexiones](docs/27-integracion-conexiones-c3.md) incorpora una cuna al suelo y un marco desmontable para N2, seis tubos nominales 6/4 y cinco boquillas rígidas de paso interior Ø2. Se conserva el efecto único de cinco salidas. Sus 94 piezas y 143 pares pasan la comprobación de espacio; diez recorridos quedan libres también con 0,2 mm adicionales por lado. Se comprueban pasos interiores, captura de las bridas y mantenimiento local en banco. [Visor M10](outputs/c3-integracion-20261006/visor-vitrina.html) · [Paquete M10](outputs/c3-integracion-20261006/integracion-c3-m10.zip). Entrada de aire al depósito, sellado, encajes reales y desconexión/extracción inicial siguen pendientes.

El candidato [C3-N2, conexiones desmontables](docs/26-conexiones-desmontables-c3.md) concreta un distribuidor de alimentación ancha con seis cartuchos de brida, dos retenedores y tapa accesible. Diez STL y cinco pares M3; espacio comprobado en M9 conservando rutas LED y retirando distribuidor/tubos antiguos. Captura axial geométrica y ocho desmontajes locales en banco comprobados. [Visor N2](outputs/c3-conexiones-20261006/visor-conexiones.html) · [Paquete candidato](outputs/c3-conexiones-20261006/modulo-conexiones-c3-n2.zip). Su integración posterior se entrega en M10; N2 se conserva como antecedente independiente.

El estudio [C3-N1, reparto de niebla](docs/25-reparto-de-niebla-c3.md) continúa M9 para el primer efecto con las cinco boquillas. En un modelo de aire seco con presión igual en las puntas, T2 conduce 3,94 veces el caudal de T5. La comparación favorece estudiar transporte de mayor sección y puntas cortas desmontables, con entrada de aire definida y conexiones reales. [Informe](outputs/c3-reparto-20261006/LEEME.md). Son cálculos de resistencia, sin presión disponible medida ni predicción de niebla visible; no se modifican los STL M9.

El antecedente [C3-M9, distribuidor y boquillas](docs/24-distribuidor-y-boquillas-c3.md) sustituye el peine de tubos por un distribuidor con tapa, abre una salida lateral de la campana y revisa pasos, mástiles y guías. Los cinco ramales, la alimentación común y las cuatro rutas LED quedan nominalmente libres, también entre galgas ampliadas. Conserva 56 piezas M8 idénticas, con 79 piezas y 138 pares en total. [Visor M9](outputs/c3-distribucion-20261006/visor-vitrina.html) · [Plano](outputs/c3-distribucion-20261006/distribucion.svg) · [Paquete M9](outputs/c3-distribucion-20261006/estudio-distribucion-c3-m9.zip). Sellado, reparto de caudal y conexiones reales siguen pendientes; los siete desmontajes comprobados son locales en banco.

El antecedente [C3-R1, recorridos de cables y tubos](docs/23-recorridos-cables-y-tubos-c3.md) asigna provisionalmente cuatro canales a luces y cinco a boquillas, y comprueba nueve candidatos con curvas sobre las piezas M8 conservadas. Los cuatro ramales LED pasan frente a piezas/referencias con galga radial de 0,2 mm y no chocan entre sí en su diámetro nominal. Los cinco candidatos de tubo se rechazan por interferencias; quedan localizados la necesidad de distribuidor, el guiado hacia las boquillas y el paso insuficiente para la reserva del ventilador. [Visor de recorridos](outputs/c3-recorridos-20261006/visor-recorridos.html) · [Plano](outputs/c3-recorridos-20261006/recorridos.svg) · [Paquete R1](outputs/c3-recorridos-20261006/estudio-recorridos-c3-r1.zip). Las longitudes son entre puntos de servicio, sin conexiones ni bucles; no son cortes definitivos ni un arnés completo validado.

El antecedente [C3-M8, organización interior](docs/22-organizacion-interior-vitrina-40cm.md) añadió tres peines partidos bajo el suelo para ocho reservas de mazo y cinco de tubo, sin ampliar la vitrina ni añadir marcos al cristal. Ver [visor actualizado](outputs/c3-organizacion-20261005/visor-vitrina.html), [plano local](outputs/c3-organizacion-20261005/organizacion-interior.svg) y [paquete M8](outputs/c3-organizacion-20261005/estudio-organizacion-c3-m8.zip). Los peines se retiran del suelo para abrir sus tapas en banco; arnés, conexiones y alivio de tracción reales siguen pendientes. Conserva 66 piezas M7 idénticas y añade una muestra del peine de tubos.


El [antecedente C3-M7, tiras LED y guías desmontables](docs/21-tiras-led-y-guias-desmontables-40cm.md) añadió cuatro retenedores de bordes para tiras nominales y cinco tapas de guía de tubo, conservando los 40 × 24 × 21 cm y el vidrio sin marcos. Ver [visor actualizado](outputs/c3-retencion-20261005/visor-vitrina.html) y [paquete M7](outputs/c3-retencion-20261005/estudio-retencion-c3-m7.zip). Los canales se preparan en banco; las guías se retiran del mástil para abrirlas. Emisores y temperatura reales, retención axial de tubos, conexiones, sellado e impresión pendientes.

El [antecedente C3-M6](docs/20-caja-y-deposito-vitrina-40cm.md) fijó caja y depósito a la base y unió bandeja/cuna sin perforar el fondo de contención. M7 conserva sus piezas y recorridos; caja y tapa deslizan 15 mm antes de subir.

El [antecedente C3-M5](docs/19-luces-boquillas-y-pasos-40cm.md) fijó luces y boquillas y preparó nueve pasos de cable/tubo. M6 conserva su suelo, puentes y servicios; las conexiones completas y la fijación de tiras LED siguen abiertas.

El [antecedente C3-M4](docs/18-extremos-y-juntas-vitrina-40cm.md) fijó extremos, tapas y rejilla y preparó alojamientos de juntas. M5 conserva estos extremos y sustituye suelo, puentes con pasos, canales y mástiles/guías.

El [antecedente C3-M3, vitrina sin marcos](docs/17-vitrina-sin-marcos-40cm.md) eliminó los seis marcos y ocho bridas de M2 y trasladó la luz al suelo. Sus paneles se conservan; M4 sustituye suelo y piezas de los extremos.

El [antecedente C3-M2](docs/16-marcos-techo-vitrina-40cm.md) conserva la solución anterior con marcos y bridas, sustituida por el diseño sin marcos solicitado. No mezclar cortes y suelos M2/M3.

El [montaje inferior C3-M1](docs/15-montaje-vitrina-40cm.md) se conserva como antecedente: seis placas de base, cuatro puentes de suelo y 46 fijaciones nominales. No combinar sus suelos, marcos o laterales de 112,5 mm con los de M2.

**Base dimensional C3-D1:** [vitrina de 40 cm](docs/14-vitrina-40cm.md). Tiene **400 × 240 × 210 mm**, conductos que suben y bajan por los extremos, extractor horizontal bajo la salida y caja M1 trasladada 87 mm hacia la entrada. Mantiene el coche a escala 1:18 y su reserva de 280 × 145 × 90 mm. El [visor 3D compacto](outputs/c3-compacta-20261004/visor-vitrina.html) y el [paquete de estudio C3](outputs/c3-compacta-20261004/estudio-vitrina-c3-d1.zip) contienen el rediseño. Los 59 STL son de anteproyecto: faltan las fijaciones globales, juntas y adaptación del arnés antes de fabricar.

![Electrónica C3-E1 en el montaje C3-M11](outputs/c3-electromontaje-20261006/visor-preview.png)

**Antecedentes C2 (66 cm):** [C2-D1, vitrina completa](docs/06-vitrina-completa-digital.md). El usuario no puede usar ahora la impresora y no tiene la miniatura: se adelanta el diseño digital de toda la carcasa para que la primera fabricación sea el conjunto completo. Hay base segmentada, ventanas desmontables, extracción integrada, enderezador, depósito, caja seca, luz y soportes ajustables. Las piezas y los componentes de referencia comprobados no presentan solapes positivos; 134 recorridos de vástago M3 quedan libres. Esto no valida el efecto de la niebla ni asegura una primera impresión sin ajustes.

El [kit completo C2-D1](outputs/c2-vitrina-completa-20261003/kit-vitrina-c2-d1.zip) incluye STL, montaje GLB, planos de corte, guía, fuentes editables y verificaciones. El [visor 3D local](outputs/c2-vitrina-completa-20261003/visor-vitrina.html) permite girar el montaje y ver el interior. La reserva del coche es un bloque geométrico, no una miniatura medida.

La continuación [C2-E1: electrónica, control y transporte](docs/07-desarrollo-digital-c2.md) concreta fuentes y semiconductores candidatos, añade tacómetro al control y compara 27 escenarios de tubo. El nuevo firmware se entrega con **niebla deshabilitada**; sus pruebas digitales y compilación no validan el circuito. La interfaz de mecha/transductor y sus conexiones reales siguen abiertas. La geometría C2-D1 y su ZIP se conservan; el [complemento C2-E1](outputs/c2-desarrollo-digital-20261003/LEEME.md) contiene los cambios posteriores.

La revisión [C2-E2: presupuesto y cableado](docs/08-aprovisionamiento-y-cableado-c2.md) añade una hoja de 28 partidas para su arquitectura, hoy histórica, más portes. Define parejas JST SM de distinto número de vías y corrige el cable candidato a 0,33 mm² para esos contactos. Compara además 24 recorridos de alimentación ancha y punta corta. El [complemento C2-E2](outputs/01a1015c-b590-73d0-8893-10f483f62665/LEEME.md) conserva la geometría y el firmware anteriores.

El antecedente de alimentación [C2-E3](docs/09-alimentacion-y-protecciones-c2.md) elimina la fuente externa de 5 V de cargas y propone TRACO TSR 1-2450 desde los 12 V, fusibles DC y buffer SIG para Grove. Comparó 18 balances de potencia y un reparto ideal de cuerpos en caja. Sus 34 partidas corresponden a esa revisión. Ver [complemento C2-E3](outputs/c2-alimentacion-20261003/LEEME.md).

El antecedente eléctrico [C2-E4](docs/10-interfaz-y-proteccion-c2.md) sustituye FMIST por protección electrónica TPS2553DBVR-1 y propone ISO7710D/AO3400A para pedir parada del fan al perder USB, con buck válido. Reduce la caída prevista de 5 V y añade 54 escenarios, 12 estados estáticos y una [lista de 41 partidas](outputs/c2-interfaz-20261003/componentes.md). La pérdida del buck con 12 V presentes sigue sin parada garantizada; tampoco están cerrados el rango Grove, PCB y tacómetro. La hoja C2-E2 continúa histórica y no hay presupuesto total cerrado. Ver [complemento C2-E4](outputs/c2-interfaz-20261003/LEEME.md).

El antecedente [C2-E5: supervisión y tacómetro](docs/11-supervision-y-tacometro-c2.md) añade corte de positivo del fan, supervisor del buck alimentado por USB y recepción Schmitt del tacómetro. El [firmware independiente C2-E5](firmware/gtwind_c2_e5/gtwind_c2_e5.ino) incorpora D5/D8 y enclava pérdidas de alimentación observadas, con niebla deshabilitada. Incluye 62 partidas y 48 estados estáticos; pruebas de lógica y compilación Uno superadas. El corte real, el brownout y los parámetros del tacómetro requieren banco; no hay PCB fabricable ni presupuesto completo. Ver [complemento C2-E5](outputs/c2-supervision-20261003/LEEME.md).

La última revisión eléctrica documentada para C2 es [C2-E6: placa, arnés y captura de fallos](docs/12-placa-arnes-y-fallos-c2.md). Incorpora supervisor USB y captura PG por interrupción, y entrega una placa editable KiCad de 85×30 mm, 42 componentes y 138 pads. Las redes están asignadas; faltan esquema nativo, pistas y ERC/DRC. El arnés se estudió sobre C2; falta adaptarlo a C3. Se entregan tres STL alternativos C2-D2: dos suelos para luces y una caja seca con salida mayor. Pruebas del programa seco y compilación Uno pasan. Ver [kit y visor E6](outputs/c2-placa-arnes-20261003/LEEME.md).

La continuación mecánica [C2-M1: caja desmontable](docs/13-caja-desmontable-c2.md) añade apoyos con tuercas para la placa y una bandeja de fusibles con dos tornillos y ranuras de correa. Incluye caja alternativa, bandeja y cupón de calibración; conserva los suelos E6. El conjunto pasa a 112 piezas impresas, más cupón fuera del montaje. El barrido vertical de extracción de 75 mm queda libre en el estudio tras retirar tapa y suelo frontal central; correas/cables de fusibles, rigidez y sellado siguen pendientes. Ver [kit M1 y visor de caja](outputs/c2-sujeciones-20261004/LEEME.md).

![Vitrina C2-D1: montaje digital](outputs/c2-vitrina-completa-20261003/visor-preview.png)

La propuesta C1 y el banco B0 son antecedentes; C2-D1 es la anterior vitrina completa de 660 × 432 × 260 mm. **C3-M12 es el objetivo mecánico compacto vigente** y no debe mezclarse con suelos, paneles o cortes de revisiones C3 anteriores. Los 318,17 € son el presupuesto histórico B0, no el coste de C3. Para la nomenclatura completa y compatibilidades, consulta [Versiones del proyecto](docs/00-versiones-y-nomenclatura.md).

## Base de coches 1:18

La [investigación de 14 miniaturas y su efecto en GTWIND](docs/03-base-coches-1-18.md) compara fabricante, referencia, precio, disponibilidad, dimensiones y aerodinámica publicada del vehículo real. La [hoja editable](outputs/coches-1-18-20261003/base-coches-1-18.xlsx) recalcula espacio, estela, ocupación de sección, Reynolds y coste. La base también está en [CSV](data/coches-1-18.csv), [JSON](data/coches-1-18.json) y [SQLite](data/coches-1-18.sqlite), con [guía de datos](data/README.md).

El 296 GTB y el Huracán Performante permiten conservar por estimación los 80 mm de estela en la cámara de 400 mm; otros coches necesitarían ajustar su largo. Cada C1 se dimensionará para el modelo elegido tras medirlo. La comparación de costes usa B0 como referencia histórica y deja el total C1 pendiente de cotización. Las prestaciones aerodinámicas del vehículo real no se atribuyen a su miniatura.

## Aerodinámica y colocación del humo

La continuación [A8-C3: simulación y pruebas del proyecto](docs/aerodinamica/README.md) enlaza el [simulador](outputs/simulacion-humo-a8-20261005/simulador-humo.html) directamente con cámara, salidas y reserva CAD de **C3-M6**. Añade un cuaderno para guardar repeticiones, U/V medidas, llegada/despejado, vídeo y observaciones; compara velocidades y prepara cálculos con esas medidas conservando su referencia. Importa/exporta CSV/JSON y conserva antecedentes M5. Mantiene fichas, cortes, sonda, biblioteca y [18 condiciones](outputs/simulacion-humo-a8-20261005/matriz-ensayos.csv), con [plantilla física](outputs/simulacion-humo-a8-20261005/registro-ensayos.csv) que no se sobrescribe. No valida humo real ni convierte caudal a PWM/RPM. [Datos A8](data/simulacion-humo-a8.json) · [Antecedente A7](docs/aerodinamica/historico-a7-c3.md).

**Antecedente A3/C3:** La revisión [A3-C3](docs/aerodinamica/historico-a3-c3.md) amplía el [calculador de aerodinámica](outputs/aerodinamica-a3-20261004/calculador-aerodinamica.html) con orientación horizontal/vertical de la boquilla, entrada del eje en la envolvente girada y comparación de hasta doce configuraciones con notas, evidencia y exportación. Incluye **43 condiciones propuestas** para la vitrina de 40 cm; pruebas numéricas y del navegador superadas. El eje es geométrico: la forma de la miniatura, el recorrido del humo y las fuerzas siguen sin validar. [Datos A3](data/aerodinamica-a3.json).

**Cambio de sección C3-M3:** al eliminar los marcos, la sección visible entre cristales pasa a 225 × 117 mm. A3 conserva el paso nominal de 208 × 110 mm y debe adaptarse antes de usar sus velocidades para la nueva cámara. La [ficha M3](outputs/c3-minimal-20261004/secciones-y-caudales.json) distingue ambas secciones: 0,30 m/s visibles requieren 28,43 m³/h ideales, sin validar pérdidas ni uniformidad.

**Antecedente A2/C3:** El [calculador A2-C3 para la vitrina de 40 cm](outputs/c3-compacta-20261004/aerodinamica/calculador-aerodinamica.html) usa cámara 350 × 208 × 110 mm y punta a 20 mm locales. A 0,30 m/s requiere **24,71 m³/h nominales**; la ocupación rectangular de envolvente con apoyo sube a 37,3 %, sin ser una medida del bloqueo real. Incluye 34 condiciones y registro independiente. Ver [compromisos de compactación](docs/14-vitrina-40cm.md).

**Histórico A1/C2:** la [sección de aerodinámica A1](docs/aerodinamica/historico-a1-c2.md) empieza por el **Lamborghini Huracán Performante 1:18**. El [calculador interactivo](outputs/aerodinamica-20261004/calculador-aerodinamica.html) permite cambiar velocidad del aire, giro y posición del coche, posición de la boquilla y velocidad de salida. Muestra vistas en planta y perfil, espacios disponibles, caudal objetivo, Reynolds y relación entre chorro y corriente.

Incluye posiciones iniciales para morro, parabrisas, parte superior, ambos flancos, ala y giro de 10°, más una [matriz de ensayos](outputs/aerodinamica-20261004/matriz-ensayos.csv) y un [registro de resultados](outputs/aerodinamica-20261004/registro-ensayos.csv). A 0,30 m/s, el cálculo de referencia necesita 64,8 m³/h en la cámara y da Re ≈ 4979. La salida a 80 mm queda 11,3 mm por encima de la altura máxima estimada con el apoyo: acercar la traza al techo o al ala requiere ajustar y probar.

Los [datos por coche](data/aerodinamica-coches.json) permiten ampliar esta sección a nuevas miniaturas. Las posiciones A1–A3 siguen como hipótesis de ensayo; A4–A8 añaden cálculo 3D exploratorio sobre una carrocería supuesta. No hay geometría medida ni trayectorias de humo validadas. Cd y fuerzas de la miniatura permanecen pendientes; las prestaciones del vehículo real no se trasladan a la réplica.

## Decisiones pendientes

1. Impresora, perfil de material y laminado específico: faltan para crear G-code y estimar consumo y duración.
2. Confirmar la referencia exacta del Huracán y sus medidas cuando esté disponible; los apoyos ya permiten desplazamiento.
3. Cerrar mecha, fijación del transductor, junta del vaso y distribución de niebla; la capota es adaptable, sin funcionamiento demostrado.
4. Medir cables, conectores, zócalos y placa reales; cerrar desconexión inicial y flexión del arnés conservado de M11 en M12 con las reservas propuestas. Ensayar alimentación parcial/USB, arranque, supervisión, térmica y tacómetro de C3-E1. Verificar la entrada M12, fijar nivel de agua, protección de salpicaduras y sellado del depósito, y adaptar el simulador A8 a las puntas conservadas de M10, manteniendo registros físicos anteriores.
5. Verificar sobre la vitrina completa el efecto visible de 15–30 s, condensación, ruido y despejado.

Estas comprobaciones físicas se harán cuando exista equipo; ya no condicionan avanzar el diseño de la carcasa.

## Primera propuesta de funcionamiento

Esta sección resume la hipótesis de funcionamiento; la propuesta detallada contiene los componentes y dimensiones candidatos, pendientes de pruebas.

La propuesta integra una zona transparente para el coche y una base negra con depósito, control seco y extractor después del coche. Un sistema mueve aire y otro introduce pequeñas trazas antes del morro, con salidas orientadas a perfil y laterales. La primera versión activa las cinco boquillas juntas; la iluminación blanca lateral se ensayará para mejorar su visibilidad.

Esquema funcional provisional:

```text
Entrada y preparación → Boquillas por zonas → Coche → Salida hacia extractor en base
                            ↑                                      ↓
                   Depósito + atomizador                    Rejilla al ambiente
```

El circuito de prueba sigue siendo abierto y puede expulsar niebla al ambiente. Recoger gotas no equivale a capturar todo el aerosol. La integración y el giro hacia el extractor necesitan pruebas de reparto del flujo y condensación. Una posible recirculación se estudiará después de validar el efecto.

El botón inicia un ciclo automático. Primer ajuste de ensayo: 3 s de arranque, 20 s de generación y 7 s de despejado, total 30 s. El efecto visible no coincide exactamente con la habilitación del atomizador; se debe conseguir y medir al menos 15 s útiles antes de fijar los tiempos. Una segunda pulsación cancela la niebla y pasa al despejado.

Para una primera demostración del flujo, se propone probar un ventilador de velocidad regulable, un elemento que ordene el aire antes del coche y una inyección localizada del trazador. La técnica concreta para producirlo se elegirá tras comprobar visibilidad, residuos, condensación, mantenimiento y adecuación al uso previsto.

El efecto debe surgir del aire que pasa físicamente alrededor del coche. La iluminación puede mejorar su visibilidad, pero las trazas deben permitir observar el recorrido y los cambios del flujo causados por la miniatura.

## Qué necesitamos comprobar

| Pregunta | Evidencia que buscar en el prototipo |
| --- | --- |
| ¿Se distingue el recorrido del aire? | Trazas visibles antes del coche, sobre él y detrás, registradas en vídeo. |
| ¿El coche sigue siendo visible? | El humo no llena la vitrina hasta ocultarlo. |
| ¿Cabe el mecanismo? | Boceto con medidas del coche, zona visible, base y conductos. |
| ¿El efecto se mantiene? | Medir 15–30 s útiles por activación y comprobar ciclos repetidos, tiempo de llegada y despejado. |
| ¿Es cómodo de tener en una mesa? | Evaluación de ruido, vibraciones, salida del humo y manejo. |
| ¿Se puede mantener limpio? | Inspección de coche y paredes después de varios ciclos y prueba de limpieza. |

La visualización del flujo y la medición de fuerzas son funciones distintas. Este documento propone explorar la primera; no define todavía sensores ni un método para medir resistencia o carga aerodinámica. Tampoco se ha validado que el flujo de la miniatura reproduzca el de un coche a tamaño real.

## Primer prototipo propuesto

El primer montaje completo se prepara sobre C3-M12/C3-E1 y las revisiones que cierren su alimentación y conexiones. Antes de fabricarlo hay que cerrar cortes de vidrio y unión, juntas, retenciones de luces/boquillas, arnés y lista compatible de piezas. La primera puesta en marcha usará una boquilla para diagnóstico antes de probar las cinco juntas, que constituyen el único efecto previsto para esta versión.

La fabricación completa no equivale a producto validado. Encajes reales, visibilidad, ruido y condensación se registrarán después del montaje, manteniendo la escala 1:18 y el coche elegido.

### Alcance y presupuesto

El presupuesto actual de pruebas es flexible por indicación del usuario. Se conservan los costes anteriores como referencia histórica y se calculará una nueva lista para C3. La selección debe incluir coche, sistema de aire, trazador, paneles, alimentación, control por ciclos, materiales y margen para ajustes. Se buscará simplificar componentes, material y montaje para una posible producción; no se han realizado compras.

Se empieza con el Huracán Performante 1:18 elegido y controles sencillos. Se comprobarán sus dimensiones físicas, carrocería y facilidad de fijación. La zona de paso del aire se ajustará a la miniatura y las pruebas.

El control automático del ciclo forma parte de la propuesta actual. Sensores de fuerza y control desde el móvil siguen fuera de su alcance. Se registra coste por unidad, montaje y mantenimiento pensando en producción, sin fijar todavía precio de venta.

## Referencias iniciales

- [NASA Glenn — túnel de visualización del flujo](https://www.grc.nasa.gov/www/k-12/airplane/tunsmoke.html): ejemplo de un túnel que introduce humo antes de pequeños modelos para observar el paso del aire. Sirve como referencia del principio; no valida nuestro tamaño ni presupuesto.
- [NASA Glenn — visualización con humo y filamentos](https://www.grc.nasa.gov/www/K-12/airplane/tunvsmoke.html): explica la visualización mediante humo, la importancia de introducirlo sin alterar el flujo y la posible aparición de residuos según el trazador.

## Próximo paso

La siguiente etapa parte de [M12/N4](docs/30-entrada-aire-y-boquillas-c3.md): concretar nivel de agua e interfaz del atomizador para cerrar protección de la entrada y gestión de condensado. Se mantienen pendientes las medidas comerciales, desconexión inicial y flexión del arnés heredado de M11, ensayos de C3-E1 y adaptación de A8 a las cinco posiciones actuales. Continúa el desarrollo digital, un único efecto con cinco boquillas y el programa seco.

La electrónica C3-E1 ya tiene esquema, placa ruteada y ERC/DRC nativos sin incidencias. El Nano ESP32 es el control definitivo; N16R8 externa para banco. Los paquetes C2-E6 y C3-M10 conservan su estado histórico y no se actualizan como si fueran C3-E1/M11. No hay fabricación completa liberada.


Cuando vuelva a haber impresora: seleccionar perfil, revisar laminado del kit completo y fabricar por grupos. Cuando exista miniatura y mecanismo: ajustar apoyos y boquillas, cerrar la interfaz del transductor y registrar ciclos sobre la vitrina montada. No se requiere fabricar primero el soporte independiente C1.

Se conservan la [guía C1-E1b](docs/05-impresion-montaje-c1.md), el [plan de ensayo C1-E1](docs/04-preparacion-ensayo-c1.md) y el [cuaderno editable](outputs/c1-ensayo-20261003/cuaderno-c1.xlsx). Sus geometrías y conexiones de luz históricas no se mezclan con C2; el programa de ciclo sigue siendo reutilizable.

## Decisiones registradas

| Fecha | Decisión |
| --- | --- |
| 2 de octubre de 2026 | El humo debe mostrar flujo de aire real alrededor del coche. |
| 2 de octubre de 2026 | Los 20 cm son orientativos; se puede ajustar el tamaño. |
| 2 de octubre de 2026 | La primera etapa será un prototipo personal, con posibilidad de venderlo después. |
| 2 de octubre de 2026 | Presupuesto del primer prototipo: entre 100 y 250 €. |
| 2 de octubre de 2026 | Se puede elegir una miniatura para el prototipo; no hay un coche concreto impuesto. |
| 2 de octubre de 2026 | Se contempla acceso a impresión 3D; el 3 de octubre el usuario aclara que ahora no puede usarla. |
| 3 de octubre de 2026 | El coche debe aprovechar mucho más el alto y algo más el largo de la cabina. Se revisa la propuesta de geometría. |
| 3 de octubre de 2026 | Se prefiere una miniatura físicamente mayor, aunque haya que ampliar la cabina. El usuario elige escala 1:18. |
| 3 de octubre de 2026 | Se establece 1:18 como escala fija de todo el proyecto y se unifican documentos y bocetos. |
| 3 de octubre de 2026 | Apariencia elegante con base negra; minimizar tamaño conservando funcionamiento. |
| 3 de octubre de 2026 | Efecto de 15–30 s mediante botón en la base; trazas fijas útiles o modos seleccionables. |
| 3 de octubre de 2026 | Presupuesto de ensayo flexible; optimizar coste para posible producción. Se sustituye el límite inicial de 250 €. |
| 3 de octubre de 2026 | Cada vitrina se ajustará a un coche concreto. |
| 3 de octubre de 2026 | Sin impresora elegida: utilizar dimensiones generales como hipótesis de diseño. |
| 3 de octubre de 2026 | El usuario elige Lamborghini Huracán Performante para la primera vitrina 1:18; se propone la referencia Maisto 31391 de la base existente. |
| 3 de octubre de 2026 | Sin impresora disponible ni miniatura física ahora: avanzar todo lo posible en digital y preparar la primera fabricación de base y vitrina completas. |
| 3 de octubre de 2026 | Continuar los siguientes pasos sin intervención física: complemento C2-E1 de electrónica, control y transporte. Compras, impresión, montaje y pruebas reales no ejecutados. |
| 3 de octubre de 2026 | Continuación digital C2-E2: presupuesto de 28 partidas, conectores SM y corrección del cable candidato, con 24 escenarios adicionales de tubo. Fuentes intercambiables y cotas del atomizador aún pendientes. |
| 3 de octubre de 2026 | Propuesta C2-E3: una fuente de cargas de 12 V y convertidor fijo interno de 5 V, fusibles DC y buffer SIG. 34 partidas, 18 balances y estudio de espacio. Sin compras ni pruebas físicas. |
| 3 de octubre de 2026 | Continuación digital C2-E5: corte candidato del positivo fan, supervisor buck por USB, recepción Schmitt y firmware seco con fallo de alimentación. 62 partidas, 48 estados estáticos y compilación Uno; sin PCB ni ensayos físicos. |
| 4 de octubre de 2026 | Continuación digital C2-E6: captura PG por interrupción, supervisor USB, placa editable sin pistas y cuatro recorridos. Tres STL alternativos C2-D2; 64 partidas, pruebas y compilación Uno, sin ensayos físicos. |
| 4 de octubre de 2026 | Nueva sección A1 de aerodinámica y colocación del humo por coche, empezando por Huracán Performante 1:18: calculador de condiciones y geometría, posiciones de ensayo y registro de resultados; sin CFD ni validación física. |
| 6 de octubre de 2026 | Estudio C3-R1 sobre M8 conservado: nueve recorridos y 27 radios; cuatro rutas LED nominalmente libres, cinco candidatos de tubo con interferencias. Visor, CSV, análisis de conexiones y paquete reproducible; sin cortes definitivos ni ensayos físicos. |
| 4 de octubre de 2026 | Continuación mecánica C2-M1: caja con apoyos PCB y ojales, bandeja desmontable y cupón; barrido de extracción de 75 mm sin choques en el estudio. 112 piezas en montaje; sin impresión ni ensayos físicos. |
| 6 de octubre de 2026 | C3-M9: distribuidor de cinco ramales, alimentación común y campana lateral; diez recorridos libres con galga ampliada. 79 piezas, siete muestras, 138 pares y siete desmontajes locales comprobados. Conexiones y pruebas físicas pendientes. |
| 6 de octubre de 2026 | El usuario confirma desarrollo solo digital y primer efecto con cinco boquillas juntas. C3-N1 compara la red de aire de M9 y alternativas; prioridad a entrada de aire, conexiones y transporte de mayor sección con puntas cortas. Presión disponible y niebla sin validar. |
| 6 de octubre de 2026 | C3-N2 concreta un módulo candidato de seis conexiones con brida para tubo 6/4, pasos de 4/3,2 mm y cámara accesible. Diez piezas, cinco pares M3, captura axial geométrica y ocho operaciones locales comprobadas. M9 conserva vigencia; recorridos nuevos, anclajes, ventilación y sellado pendientes. |
| 6 de octubre de 2026 | C3-M10 integra N2 con cuna, marco, seis tubos 6/4 y cinco boquillas rígidas. 94 piezas, 143 pares y diez recorridos libres con galga ampliada. Sellado, ventilación y retirada inicial pendientes; desarrollo solo digital. |
| 7 de octubre de 2026 | C3-E1/M11: Nano ESP32 desmontable, perfil ESP32-S3 N16R8 de banco, placa ruteada y dos esquemas con ERC/DRC nativos sin incidencias. 97 STL, 155 pares M3, doce rutas eléctricas y seis tubos conservados. Niebla OFF; medidas comerciales, flexión y ensayos físicos pendientes. |
| 7 de octubre de 2026 | C3-N3 sobre M11: colas de boquilla candidatas para equilibrar cinco salidas, entrada de aire equivalente, 27 escenarios y nueve pruebas vacías. Cálculo de aire seco y sensibilidad; sin cambios de STL, presión disponible medida ni ensayos físicos. |
| 7 de octubre de 2026 | C3-M12/N4 integra entrada de aire trasera Ø4 × 30 mm y colas candidatas: 97 STL, 91 idénticos a M11, 155 pares. Dieciocho servicios y pasos internos libres; nivel de agua, salpicaduras, sellado y condensado pendientes. C3-E1 conservado, niebla OFF; sin ensayos físicos. |

La escala 1:18 y las decisiones del usuario quedan fijadas. La distribución C1 y sus tres modos son antecedentes; la primera versión actual usará las cinco boquillas juntas. Las medidas y tiempos detallados son propuestas pendientes de ensayos. La flexibilidad de presupuesto no supone que el coste de C1 esté calculado ni que se hayan encargado componentes.
