# GTWIND C2-D1 · Primera fabricación completa

**Antecedente de 66 cm:** la referencia mecánica actual es la vitrina compacta [C3-M4](18-extremos-y-juntas-vitrina-40cm.md). Esta guía y sus kits corresponden a C2-D1 y se conservan como archivo histórico. Las conexiones aquí descritas son también anteriores a C2-E6; no deben usarse como esquema eléctrico vigente. Consulta la [nomenclatura y compatibilidad](00-versiones-y-nomenclatura.md) antes de combinar entregas.

3 de octubre de 2026. El usuario no dispone ahora de la impresora ni de la miniatura. Se prepara **la base con vitrina, conductos y soportes completos** para la primera fabricación, conservando ajustes y acceso al mecanismo. Esta revisión sustituye la secuencia anterior de fabricar únicamente el soporte de ensayo antes de diseñar la carcasa.

Entrega: [paquete completo](../outputs/c2-vitrina-completa-20261003/kit-vitrina-c2-d1.zip), [visor 3D sin conexión](../outputs/c2-vitrina-completa-20261003/visor-vitrina.html), [catálogo de impresión](../outputs/c2-vitrina-completa-20261003/piezas-impresion.md) y [modelo ensamblado](../outputs/c2-vitrina-completa-20261003/3d/vitrina-ensamblada.glb).

![Montaje digital con ventanas y reserva del coche](../outputs/c2-vitrina-completa-20261003/visor-preview.png)

## Diseño preparado

| Elemento | C2-D1 |
| --- | --- |
| Carcasa nominal | 660 × 432 × 260 mm; no incluye cables exteriores o cabezas salientes de tornillos |
| Cámara de trabajo nominal | 420 × 400 × 150 mm |
| Reserva del Huracán 1:18 | 280 × 145 × 90 mm; margen propio, no medida física |
| Espacio antes / después de la reserva | 60 / 80 mm |
| Base | 12 módulos abiertos, 12 tapas atornilladas; altura total 100 mm |
| Paneles | Dos laterales de 419 × 150,5 × 3 mm y techo de 419 × 422 × 3 mm |
| Fabricación impresa | 72 STL distintos, 111 piezas; ninguna envolvente supera 180 mm por eje |
| Ajustes | Cuatro apoyos libres de rueda y cinco guías de tubo regulables en altura |
| Acceso | Techo, tapas de plenums, suelo y caja seca desmontables |

La estimación de la miniatura sigue siendo 250,3 × 124,2 × 64,7 mm, derivada del vehículo real y la escala. Espejos, ala, ruedas y detalles pueden diferir. La reserva mayor absorbe parte de esa incertidumbre; no demuestra compatibilidad con una miniatura todavía ausente. El bloque ámbar del visor representa esa reserva, no la carrocería de un Huracán.

La revisión crece respecto al objetivo C1 de 620 × 420 × 260 mm para dejar espacio a las uniones, al ventilador de 120 mm y al coche reservado. La configuración está en [c2-vitrina-digital.json](../data/c2-vitrina-digital.json); modificar las dimensiones principales exige revisar sus interfaces en el generador.

## Qué fabricar y qué comprar

Las piezas opacas, el suelo, los marcos, el enderezador de aire y los soportes se imprimen. Las ventanas son **metacrilato transparente cortado**: una impresión FDM convencional no proporciona estas ventanas transparentes. Las referencias de ventilador, vaso, electrónica, tubos y coche del GLB no son piezas imprimibles.

El [plano lateral DXF](../outputs/c2-vitrina-completa-20261003/planos/panel-lateral.dxf) y el [plano de techo DXF](../outputs/c2-vitrina-completa-20261003/planos/panel-techo.dxf) contienen contornos terminados en mm. Cantidades: dos laterales y un techo. Sin taladros; el proveedor compensa su ancho de corte. Las láminas SVG adyacentes muestran las cotas y no son plantillas a escala. Ranuras nominales de 3,8 mm para panel de 3 mm; junta fina en el apoyo inferior del lateral. Techo apoyado en rebajes, con 1 mm nominal por extremo lateral. No forzar paneles ni confiar en la fricción para transportar el conjunto agarrándolo por el techo.

| Componente / material | Cantidad y especificación de diseño | Estado |
| --- | --- | --- |
| Ventilador | 1 ARCTIC P12 Pro PST, 120 × 120 × 25 mm, 12 V | Dimensiones y paso entre tornillos de 105 mm publicados |
| Atomizador | 1 Grove Water Atomization con driver y transductor originales | Montaje de mecha y soporte final del transductor pendiente |
| Recipiente | 1 vaso de vidrio 100 mL, cuerpo nominal Ø50 × 70 mm | DURAN 211062402 como referencia; pico y borde no modelados |
| Control | 1 Arduino Uno R3; potenciómetro lineal 10 kΩ para ajuste accesible al retirar tapa | Fijación universal desmontable dentro de caja seca |
| Pulsador | 1 normalmente abierto para panel de 16 mm, referencia Adafruit 1445 | Taladro impreso 16,2 mm; junta comercial adaptable |
| Luz | 1 tira analógica blanca 12 V, Adafruit 5864; cortar 6 tramos de 87,5 mm | Cada tramo contiene cinco segmentos de 17,5 mm |
| Tubos | Cinco puntas rígidas de Ø4 exterior / Ø2 interior y 44 mm de largo | Alimentar inicialmente una; tubo flexible y reparto pendientes de montaje |
| Alimentación externa | Capacidad candidata 12 V / 2 A y 5 V / 2 A para cargas; Uno por USB regulado separado | Modelo comercial, protección y conectores por elegir |
| Conmutación | NPN para PWM, MOSFET de nivel lógico para luz; resistencias 100 Ω, 1 kΩ y tres de 10 kΩ | Ver cableado; pinout según componente comprado |
| Montaje auxiliar | Tuercas y arandelas M3, cinta/junta desmontable, velcro, espuma, pasacables y cable | Ajustar al material real; sin uniones permanentemente pegadas |

Fuentes dimensionales y eléctricas: [ARCTIC](https://www.arctic.de/media/2c/de/c6/1750758983/Spec_Sheet_P12_Pro_PST_EN.pdf), [Seeed Grove](https://wiki.seeedstudio.com/Grove-Water_Atomization/), [Arduino Uno](https://docs.arduino.cc/hardware/uno-rev3/), [catálogo DWK/DURAN](https://wetenschapsshop.be/_clientfiles/PDF/PDF/DWK/Katalog%20DWK-Duran%202018.pdf), [pulsador Adafruit](https://www.adafruit.com/product/1445), [tira LED Adafruit](https://www.adafruit.com/product/5864). Estas referencias no constituyen compras ni un presupuesto entregado en España.

## Tornillería prevista

| Tornillo | Cantidad nominal | Uso |
| --- | ---: | --- |
| M3 × 12, cabeza cilíndrica | 90 | 34 entre cajas; 20 pies de escuadra; 12 pies de marco; 8 uniones superiores de marco; 6 mástiles; 6 enderezadores; 4 cuello al suelo |
| M3 × 16, cabeza cilíndrica | 48 | Cuatro por tapa de suelo |
| M3 × 10, cabeza cilíndrica | 28 | 20 escuadras a paredes; 8 uniones de travesaños |
| M3 × 30, cabeza cilíndrica | 9 | Cinco guías de tubo y cuatro extremos de travesaño a marcos |
| M3 × 35, cabeza cilíndrica | 4 | Ventilador a su placa |
| M3 × 12, cabeza avellanada | 4 | Placa inferior al cuello; cabeza enrasada para no invadir el ventilador |

Total nominal: **183 tornillos y 183 tuercas M3**. Las ventanas no llevan tornillos. Usar arandelas en apoyos planos accesibles; no añadirlas bajo las cuatro cabezas avellanadas. La longitud presupone tuercas M3 estándar y arandelas finas; comprobar asiento y rosca útil antes de apretar. Los alojamientos de tuerca tienen holgura nominal de 6,4 mm y altura 3 mm. No todos los tornillos, cabezas, herramientas y tuercas se han simulado como volúmenes completos.

## Preparación para imprimir el conjunto

1. Elegir impresora y laminador; confirmar que las envolventes de la lista caben incluyendo margen de cama, brim y sujeción. Los 180 mm son límite de pieza, no una certificación para cualquier impresora de cama nominal de 180 mm.
2. Importar los STL en mm a escala 100 %, manteniendo su orientación de entrega. Cajas abiertas hacia arriba; marcos sobre la cara exterior; enderezador con celdas verticales; mástiles verticales, pie abajo.
3. PETG negro para carcasa es candidato. Ajustes iniciales propios: capa 0,2 mm, cuatro perímetros, cinco capas inferiores/superiores, 25 % de relleno. Utilizar temperaturas y adhesión del perfil de impresora/material elegido. Para mástiles, brim inicial 5 mm.
4. Revisar soportes únicamente en puentes, alojamientos de tuerca y salientes que lo necesiten; no rellenar celdas ni ranuras con soportes difíciles de extraer. Pared de celda 1,2 mm; revisar que el laminador la conserva.
5. Organizar trabajos por grupos: cajas y suelo, conductos, paredes y marcos, travesaños y tapas, pequeños soportes. El catálogo fija todas las cantidades para fabricar la vitrina completa. Guardar nombres y números de módulo.

No hay G-code ni estimación fiable de horas o filamento hasta elegir y laminar para una máquina. El volumen geométrico de 7,299 litros no equivale a consumo de filamento. El conjunto requiere varias impresiones y montaje. Las cotas de encaje están resueltas nominalmente; la contracción, deformación de tapas y tolerancia de la máquina siguen sin medir. Ver [guía de PETG de Prusa](https://help.prusa3d.com/article/petg_2059) para las propiedades del material y la adhesión a la superficie correspondiente.

## Orden de montaje

Ejes del modelo: X desde entrada a extractor; Y desde cara del pulsador hacia la cara opuesta; Z vertical. Los módulos `base_i_j` y `suelo_camara_i_j` comparten posición: i=1…4 en X, j=1…3 en Y. El visor y las transformaciones del catálogo permiten consultar la posición exacta.

1. Disponer las doce cajas en una matriz 4 × 3, sin tapas. `base_2_1` contiene pulsador y alimentación; `base_4_2`, salida del aire. Unir las 17 interfaces internas con dos M3 × 12 cada una. No obturar los pasos de cable.
2. Preparar el extractor aparte: ventilador bajo `placa_ventilador`, flecha de flujo hacia abajo; cuatro M3 × 35. Colocar `cuello_ventilador` encima, con los cuatro M3 × 12 avellanados desde la placa. Las cabezas quedan enrasadas; los tornillos del ventilador tienen rebajes en el cuello.
3. Colocar `caja_descarga_ventilador` y `conducto_descarga` bajo el ventilador, con juntas en encuentros y apoyo de fondo. La descarga conduce hacia `base_4_2`. Ajustar la rejilla desmontable desde fuera; no es un filtro de aerosol.
4. Colocar bandeja, cuna y vaso bajo la entrada, y caja seca bajo el pulsador. Retener las piezas auxiliares con cinta/velcro desmontable. Colocar mecha y transductor según Seeed; la capota tiene paso principal Ø6,3, paso de cable Ø5,3 y entrada Ø3,2. El soporte exacto del transductor y la junta del pico siguen abiertos: no se ha demostrado que esta capota sea un depósito de niebla estanco o que alimente los tubos.
5. Preparar cableado en la caja seca y pasar tubos/cables por los orificios previstos con pasacables. La caja ofrece separación de salpicaduras, sin certificación IP. La bandeja impresa no se presume estanca; usar el vaso comercial para contener agua.
6. Introducir las tuercas cautivas de las tapas y cerrar el suelo con 48 M3 × 16. Atornillar el cuello al suelo con cuatro M3 × 12. Sellar las juntas del suelo con cinta fina desmontable, conservando una superficie lo más lisa posible en la cámara.
7. Montar paredes de entrada y salida con sus escuadras: cuatro `escuadra_corta` cerca del enderezador, dos `escuadra_extractor` en salida, catorce normales en las demás posiciones. Tornillo vertical × 12 y horizontal × 10. No intercambiar escuadras cortas y de extractor.
8. Instalar los tres enderezadores con dos M3 × 12 cada uno. Instalar los tres mástiles con dos M3 × 12 por pie. Cinco guías con M3 × 30, arandelas y tuercas: tres centrales y una por lateral. No estrangular el tubo al retenerlo.
9. Montar los seis marcos en sus pies de suelo con doce M3 × 12. Colocar cuatro placas `union_marcos` en sus rebajes superiores, con ocho M3 × 12. Unir los tres tramos de cada travesaño con las cuatro placas `union_travesano` y ocho M3 × 10; fijar sus cuatro extremos a los marcos con M3 × 30. Introducir tuercas antes de cubrir los accesos.
10. Colocar las seis luces en sus canales, adherirlos al interior de los marcos y conducir los cables fuera de la zona de ventanas. Probar control en seco antes de cubrir. Deslizar los paneles laterales desde arriba sobre junta fina, colocar techo transparente y seis tapas opacas con retención desmontable.
11. Posicionar cuatro apoyos bajo los neumáticos reales. Los valores mostrados en el visor son orientativos: desplazarlos según batalla y vía, manteniendo el morro después de las boquillas y dejando espacio a la estela.

Las tapas de suelo permiten acceder a casi toda la base; la caja seca y el vaso se mantienen bajo superficies opacas. Retirar primero techo y paneles cuando haga falta acceder a tornillos superiores. No pegar permanentemente el conjunto para ocultar juntas.

## Conexiones C2: luz a 12 V

Se conserva el programa existente [gtwind_c1.ino](../firmware/gtwind_c1/gtwind_c1.ino), su ciclo de 3 s de arranque, 20 s de habilitación y 7 s de despejado, y su lógica de una boquilla. Su compilación anterior no verifica el cableado de C2. Cinco soportes no implican cinco modos automáticos ni válvulas instaladas.

**Cambio frente al esquema C1:** los LED candidatos de C2 son de 12 V. Su positivo va a la rama de 12 V; el GPIO conserva únicamente la señal de control del MOSFET. No usar la conexión de luz a 5 V del documento anterior para esta tira.

```text
12 V regulados → protección de rama → pin 2 ventilador
                                    → LED (+); LED (−) → drain MOSFET
5 V cargas regulados → protección → Grove VCC
USB regulado separado → Uno
Todas las masas → punto común en caja seca

D2 → pulsador normalmente abierto → GND
D3 → Grove SIG; 10 kΩ entre SIG y GND
D4 → 100 Ω → gate MOSFET; 10 kΩ gate-source; source → GND
D9 → 1 kΩ → base NPN; 10 kΩ base-5 V lógica
NPN emisor → GND; colector → pin 4 PWM ventilador
Pin 1 ventilador → GND; pin 3 tacómetro sin conectar
Potenciómetro 10 kΩ: extremos a 5 V lógica / GND; cursor a A0
```

El potenciómetro queda dentro de la caja para ajustes iniciales: no hay un mando exterior adicional modelado. El NPN invierte el PWM; el programa ya compensa esa inversión. Elegir MOSFET con resistencia especificada a Vgs=4,5 V y capacidad para esta carga. Conservar driver y conexiones de transductor originales: no conectar su salida al Arduino. No unir los positivos de USB y fuente de cargas. Uno por USB de 5 V regulados; 5 V no se conecta a VIN. Fuente: [alimentación Arduino](https://support.arduino.cc/hc/en-us/articles/360018922259-What-power-supply-can-I-use-with-my-Arduino-board).

La lista aún no especifica modelos de fuentes, protección de rama, MOSFET, conectores ni retención del transductor. La caja usa fijación adaptable para permitir resolverlos sin cambiar su carcasa. Antes de usar agua, verificar polaridad, aislamiento, PWM y parada en seco. El sistema no supervisa nivel de agua ni fallo del ventilador.

## Evidencia digital y límites

El [informe de verificación](../outputs/c2-vitrina-completa-20261003/verificacion-digital.json) confirma mallas cerradas, volumen positivo y un solo sólido por STL, tamaños y transformaciones. El análisis de intersecciones evalúa pares próximos del montaje; no encuentra solapes positivos entre piezas impresas ni con los componentes de referencia comprobados. Revisa 134 recorridos de vástago M3 sin obstrucciones. No es un análisis de resistencia, de todas las cabezas o de acceso con herramientas.

El [visor probado](../outputs/c2-vitrina-completa-20261003/verificacion-visor.json) abre sin errores, permite cambiar vista y ventanas y no desborda a 390 px. El montaje GLB usa metros conforme a glTF; los STL usan mm. El generador conserva fuentes editables y huellas SHA-256 por STL.

El [balance de aire y potencia](../outputs/c2-vitrina-completa-20261003/analisis-aire-potencia.md) calcula 43,2 / 64,8 / 86,4 m³/h para objetivos de 0,2 / 0,3 / 0,4 m/s en la cámara. No calcula el punto real de trabajo ni el flujo alrededor del coche. No se ha ejecutado CFD y no hay ensayos físicos. La geometría real del coche, el aerosol, la mecha y las tolerancias del equipo faltan para una predicción física defendible.

La siguiente fabricación puede ser la vitrina completa de esta entrega. Cuando haya equipo, quedarán el laminado específico, montaje y puesta en marcha: encajes reales, luz, ruido, condensación, distribución de trazas y tiempo visible. El diseño busca que esos ajustes se hagan sobre el mismo conjunto; **no garantiza que la primera impresión o el primer ciclo funcionen sin ajustes**. La interfaz de transductor/capota es el principal punto mecánico todavía abierto.
