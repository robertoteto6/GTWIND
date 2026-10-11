# Datos de GTWIND

`proyecto-activo.json` es el registro de referencias vigentes y estudios; cada estudio tiene su configuración aquí con sus fuentes fijadas por SHA-256. Los `*-referencia.json` conservan cotas extraídas de M12, los `ficha*.json` datos de fabricante y `fuentes/` sus PDF. La base de miniaturas 1:18 se describe desde [Catálogo de investigación inicial](#catálogo-de-investigación-inicial). Las secciones van de la revisión más reciente a la más antigua.


## Circuito de corte · C3-Q6

`python3 gtwind.py corte-circuito --reproducir` genera esquemas y placa de cuatro capas, comprueba ERC, DRC, netlist, modelo frente a Q4 y compilación. Configuración en `data/corte-circuito-q6.json`, datos de fabricante en `data/fichas-corte-q6.json` y fichas con huella en `data/fuentes/c3-q6/`. `data/c3-electronica-q6-resuelta.json` es un resultado generado. [Guía Q6](../docs/46-circuito-corte-c3-q6.md). Fabricación sin liberar; niebla, carga seca y WDI OFF.

## Continuación de diseño y control · A11 / Q5

`python3 gtwind.py orientacion-trazas --navegador --reproducir` compara orientación/altura de T2 en 27 condiciones con cinco fuentes simultáneas. Configuración en `data/orientacion-trazas-a11.json`; solver nuevo conserva A8/A9/A10. [Guía A11](../docs/43-orientacion-trazas-a11.md).

`python3 gtwind.py control-coordinado --reproducir` comprueba la secuencia común ventilador/carga seca y latido ligado al trabajo completado. Configuración en `data/control-coordinado-q5.json`; firmware candidato Q5, niebla/carga seca/WDI OFF. Recompila Nano y N16R8 con herramientas existentes, sin circuito Q4 implementado. [Guía Q5](../docs/44-control-coordinado-c3-q5.md).

M12/N4 y C3-E1 permanecen vigentes, sin fabricación liberada ni nuevas medidas físicas.

## Mejora de aire y trazas A10

[mejora-trazas-a10.json](mejora-trazas-a10.json) fija ocho propuestas de posición, criterios de proximidad y una campaña de 23 cálculos con sensibilidad. Conserva las medidas desconocidas como `null`, las cinco fuentes N4 y M12/E1 vigentes. Las propuestas no son piezas CAD comprobadas. [Guía A10](../docs/42-mejora-aire-y-trazas-a10.md).

## Flujo simultáneo A9-C3 sobre M12

El estudio independiente [simulacion-m12-a9.json](simulacion-m12-a9.json) fija fuentes M12/N4 para cinco salidas simultáneas, conserva medidas desconocidas y declara supuestos. [Guía A9](../docs/38-flujo-m12-cinco-boquillas-a9.md). La configuración A8 conserva M6.

## Corte independiente candidato C3-Q4

`corte-independiente-q4.json` fija referencias Q3, supuestos y medidas instaladas desconocidas. `fichas-corte-q4.json` atribuye tiempos del vigilante y memoria candidata; PDFs conservados con huellas en `fuentes/c3-q4/`. Es un contrato sin circuito implementado, GPIO nuevo ni permiso de carga. [Guía Q4](../docs/37-corte-independiente-c3-q4.md). M12/E1 vigentes; niebla OFF.

## Candidato eléctrico Grove C3-Q3

`python3 gtwind.py electronica-grove --reproducir` genera una placa y dos esquemas nativos, comprueba ERC/DRC y compila los perfiles Nano/N16R8. Fuentes independientes, niebla y prueba seca OFF; M12/E1 conservados. [Guía Q3](../docs/36-electronica-grove-c3-q3.md). `data/electronica-grove-q3.json` fija fuentes y supuestos; las medidas permanecen desconocidas.


## Supervisión Grove C3-Q2

`supervision-grove-q2.json` fija tiempos supuestos y fuentes del contrato lógico candidato. `ficha-supervision-q2.json` conserva datos TI atribuidos, separados de las medidas instaladas desconocidas. GPIO y componentes nuevos permanecen `null`; EN sólo se modela para carga seca. [Guía Q2](../docs/35-supervision-grove-c3-q2.md).

## Electrónica y niebla C3-Q1

`control-niebla-q1.json` fija fuentes y supuestos del estudio conjunto E1/M12; `fichas-control-niebla-q1.json` conserva cifras de fabricante atribuidas y consultadas. Salidas propias, sin lecturas ficticias ni habilitación de niebla. [Guía Q1](../docs/34-control-electronica-y-niebla-c3-q1.md).

## Estudio del módulo húmedo C3-P3

`data/humedo-p3.json` y `cad/humedo_p3.py` separan referencias nominales, supuestos, medidas pendientes y resultados. `python3 gtwind.py humedo --navegador --reproducir` genera análisis, visor sin red y ZIP reproducible independiente. No calcula capacidad útil ni fija nivel operativo; conserva M12/E1, P1/P2, registros y niebla OFF. [Guía P3](../docs/33-modulo-humedo-c3-p3.md).

## Montaje vigente C3-M12 / N4

[c3-niebla-cad.json](c3-niebla-cad.json) enlaza M11/N3 con huellas y define colas candidatas, entrada recta Ø4 × 30 mm y ranura de base. 97 STL, 91 idénticos a M11 y 155 pares M3. C3-E1 permanece conservado con niebla OFF. [Guía](../docs/30-entrada-aire-y-boquillas-c3.md) · [Visor con cortes](../outputs/c3-entrada-boquillas-20261007/visor-vitrina.html). Registro N4 independiente preservado al regenerar. Nivel de agua, salpicaduras, sellado y condensado pendientes.

## Electrónica vigente C3-E1 y antecedente mecánico C3-M11

[c3-electronica.json](../data/c3-electronica.json) registra Nano desmontable, perfil N16R8 de banco, redes y interfaces; [c3-electromontaje.json](../data/c3-electromontaje.json) contiene doce rutas eléctricas sobre M10. Placa nativa ruteada, dos esquemas y bibliotecas locales; 97 STL y 155 pares M3. [Guía](../docs/28-electronica-compacta-c3.md) · [Visor](../outputs/c3-electromontaje-20261006/visor-vitrina.html).

Reconstruir en una carpeta nueva con `python cad/reproducir_c3_e1.py`, herramientas indicadas en la guía. Las verificaciones nativas no ocultan reglas. Geometría/galga y mantenimiento rígido pasan en estados explícitos; flexión, retirada inicial, radios comerciales y pruebas físicas pendientes. E6 y M10 se conservan. Sin fabricación liberada.


## Niebla y reparto C3-N3 sobre M11

[c3-niebla-n3.json](c3-niebla-n3.json) fija huellas de siete entradas M10/M11, propiedades supuestas del aire, entrada equivalente 2/4/6 mm y pérdidas locales sintéticas. El estudio conserva los cinco ramales y compara colas sustituibles de 13 mm con puntas Ø2 conservadas; ninguna alternativa está integrada en CAD. [Guía](../docs/29-niebla-y-equilibrado-c3.md) · [Visor](../outputs/c3-niebla-20261007/visor-niebla.html). Nueve ensayos vacíos se guardan aparte y nunca se sustituyen al regenerar. A8 conserva M6 y sus medidas; C3-E1 continúa con niebla OFF.

## Conexiones desmontables candidatas C3-N2

[c3-conexiones.json](c3-conexiones.json) registra las interfaces nominales del módulo, cinco puertos a 12 mm y entrada trasera X=95,5. Fuentes M9 con SHA-256; diez piezas, cinco pares M3 y tubos propuestos 6/4. La espiga reduce el paso a 3,2 mm durante 8 mm. [Guía](../docs/26-conexiones-desmontables-c3.md) · [Visor](../outputs/c3-conexiones-20261006/visor-conexiones.html). Candidato independiente, sin nuevas rutas completas ni anclajes: no sustituye M9.

## Reparto de niebla C3-N1

[c3-reparto-niebla.json](c3-reparto-niebla.json) configura una red de aire seco sobre longitudes verificadas M9, con cinco boquillas simultáneas. Presiones y variantes son supuestas; no sustituyen medidas. [Informe](../outputs/c3-reparto-20261006/LEEME.md) · [Guía](../docs/25-reparto-de-niebla-c3.md). `analizar_reparto_c3.py` conserva el registro físico existente al regenerar. Los STL y el paquete M9 se conservan como entrega anterior; N1 se entrega separado.

## Antecedente C3-M9: distribuidor y boquillas

[c3-distribucion.json](../data/c3-distribucion.json) define cinco ramales y alimentación común, conserva cuatro rutas LED R1 y modifica campana, pasos y guías. Diez recorridos nominalmente libres con galga radial de 0,2 mm frente a piezas y entre galgas. 79 piezas, siete muestras, 138 pares; 56 STL M8 idénticos. [Guía M9](../docs/24-distribuidor-y-boquillas-c3.md) · [Visor](../outputs/c3-distribucion-20261006/visor-vitrina.html). Conexiones reales, sellado y arnés completo pendientes.

Radios nominales LED/ramales R8 y común R10; 30 escenarios, 24 construibles. Longitudes entre puntos de servicio, sin cortes liberados. La referencia aerodinámica M9 se entrega separada: A8 continúa M6 y E6 no cambia. Material, radios comerciales, conexión axial y mantenimiento completo no confirmados.


## Recorridos de cables y tubos C3-R1

[c3-recorridos.json](c3-recorridos.json) enlaza mediante SHA-256 la mecánica M8 y referencias E6. Asigna provisionalmente cuatro canales LED y cinco de tubo; conserva cuatro posiciones libres. Nueve polilíneas, diámetro nominal y tres radios por ruta, interfaces conocidas/desconocidas y criterios de holgura explícitos. Los radios son objetivos de diseño y no valores de fabricante. [Guía](../docs/23-recorridos-cables-y-tubos-c3.md) · [Visor](../outputs/c3-recorridos-20261006/visor-recorridos.html).

El generador rechaza fuentes cambiadas y radios que no caben; no reduce curvas automáticamente. Cuatro rutas LED libres frente a piezas/referencias, cinco candidatos de tubo con choques. Las longitudes no incluyen interiores, conectores ni bucles, y `longitud_corte_mm` queda vacía/nula. Los orígenes de los tubos representan un distribuidor hipotético, no conexiones existentes. M8, datos aerodinámicos, registros de ensayos y firmware se conservan.

## Simulación y pruebas A8-C3

[simulacion-humo-a8.json](simulacion-humo-a8.json) se genera con `cad/preparar_simulacion_proyecto.py --revision A8-C3` desde M6/catálogo/secciones y A6. Registra cámara 349×225×117, origen CAD [25,5;7,5;90], cinco puntas, reserva y 18 condiciones. Sus fuentes y las referencias A7 conservan SHA-256. [Simulador](../outputs/simulacion-humo-a8-20261005/simulador-humo.html) · [Guía](../docs/aerodinamica/README.md).

El cuaderno local almacena medidas/repeticiones con instantáneas y se exporta como CSV/JSON. No cambia este JSON ni el CSV físico del proyecto. No hay medidas precargadas; ejemplos explícitamente sintéticos. Registro físico existente se conserva al regenerar. Caja/coche supuestos; no simula servicios o ventilador completos. A4–A7 y sus registros se conservan; un registro M5 no se renombra M6. [Datos A7](simulacion-humo-a7.json) · [Guía histórica A7](../docs/aerodinamica/historico-a7-c3.md).

## Aerodinámica histórica A3-C3

[aerodinamica-a3.json](aerodinamica-a3.json) continúa A2 con cámara 350 × 208 × 110 mm, ángulos horizontal/vertical de boquilla y nueve orientaciones de ensayo. Genera el [calculador A3](../outputs/aerodinamica-a3-20261004/calculador-aerodinamica.html) y 43 condiciones propuestas. Las medidas y coeficientes siguen pendientes. La comparativa del navegador no sincroniza este archivo ni el registro CSV. [Guía A3](../docs/aerodinamica/historico-a3-c3.md).

## Aerodinámica histórica A1/C2

[aerodinamica-coches.json](aerodinamica-coches.json) configura el nuevo [calculador por coche](../outputs/aerodinamica-20261004/calculador-aerodinamica.html). Contiene la cámara C2-D1, propiedades supuestas del aire, posición del coche y de la boquilla, sensibilidad del trazador y primera ficha Huracán GT18-006. Los campos de dimensiones medidas y coeficientes de ensayo siguen en `null`; no se sustituyen con coeficientes del vehículo real.

Para añadir coches, conservar el ID de la base, la escala 18 y la procedencia de las medidas. Tres dimensiones positivas sustituyen la estimación; las medidas parciales no forman una envolvente completa. Las posiciones de ensayo y los resultados físicos son datos distintos. Exportar una configuración desde el visor no reescribe este archivo ni el catálogo histórico. [Guía A1](../docs/aerodinamica/historico-a1-c2.md).

`python3 cad/analizar_aerodinamica.py` genera cálculos y escenarios en `outputs/aerodinamica-20261004`, y conserva el registro editable de resultados existente. El caudal y las velocidades son objetivos hasta medirlos. Las vistas representan colocación geométrica, sin resolver el humo alrededor de la carrocería.

## Catálogo de investigación inicial

Consulta: 3 de octubre de 2026. Contiene 14 candidatos, 39 referencias de fuente y campos pendientes de medición. Es una selección de investigación; no pretende contener todos los coches 1:18 existentes.

## Formatos

- `coches-1-18.csv`: tabla de 14 filas, separador coma y UTF-8 con BOM. Elegir estos ajustes al importar en Excel en español.
- `coches-1-18.json`: registros completos, fuentes, metadatos y supuestos del proyecto.
- `coches-1-18.sqlite`: tablas `coches`, `fuentes` y `metadatos`; `id` identifica de forma estable cada modelo.
- [Excel editable](../outputs/coches-1-18-20261003/base-coches-1-18.xlsx): pestañas Impacto, Catalogo y Aerodinamica.
- [Análisis del proyecto](../docs/03-base-coches-1-18.md): selección, limitaciones y efecto en cabina, aire y presupuesto.

Los formatos son una misma fotografía inicial. Editar Excel no actualiza automáticamente JSON, CSV o SQLite. Al actualizar, conservar los ID, documentar fecha y fuente, y sincronizar explícitamente las copias necesarias. Añadir nuevas filas requiere ampliar las tablas y rangos de cálculo del Excel; el archivo actual calcula los 14 candidatos.

## Campos y unidades

| Grupo | Contenido |
| --- | --- |
| Identidad | ID, marca/modelo del real, fabricante y referencia de miniatura, denominador de escala, color y condición |
| Comercial | Precio EUR de ficha, vendedor, disponibilidad, impuestos/envíos por confirmar, fecha y URLs |
| Réplica | Material y aperturas según ficha; L/W/H, masa, Cd y área frontal pendientes de medición; bajos, conductos, ala, fijación y niebla pendientes |
| Vehículo real | Dimensiones mm, ancho con espejos cuando está disponible, Cd sin unidad, área y CdA m², carga kgf equivalente, velocidad km/h y configuración |
| Uso en GTWIND | Prioridad orientativa, ensayo cualitativo propuesto, alcance de correspondencia y fuentes técnicas |

`null` en JSON/SQLite y campo vacío en CSV/Excel significan **dato desconocido**, no cero. Los 14 coches carecen de Cd medido de miniatura. El F40 tampoco tiene dimensiones primarias verificadas en esta investigación. La masa y la compatibilidad con niebla permanecen pendientes.

La disponibilidad describe la ficha consultada. «Añadir al carrito» no garantiza existencias futuras ni entrega. El precio del Solido agotado no se considera una oferta disponible. No se han aplicado descuentos ni convertido divisas. La base no contiene compras realizadas.

## Fórmulas del Excel

En Impacto, C5 fija la escala 18; C6:C20 contienen cabina, margen, velocidades, viscosidad y referencias de presupuesto B0 histórico. C18 = presupuesto B0 − coche incluido en B0. C21 es el coste del resto de C1, excluyendo coche: queda vacío hasta cotizarlo. El presupuesto actual de ensayos es flexible; 250 € es solo referencia histórica. En Catalogo M:O se introducen las medidas físicas completas, incluyendo espejos y ala.

- L/H estimados = dimensión real / 18.
- W estimado = ancho real con espejos / 18; si falta, ancho carrocería / 18 + 20 mm de margen total supuesto.
- Tres medidas positivas de miniatura sustituyen las tres estimaciones. Una medida parcial deja el cálculo geométrico pendiente.
- Espacio superior = altura de cabina − H.
- Estela disponible = largo de cabina − distancia previa − L.
- Largo mínimo de cabina = distancia previa + L + estela objetivo.
- Ocupación rectangular = (W × H + área frontal del soporte) / (ancho × alto de cabina). No equivale a bloqueo por área frontal medida.
- Re = V × (L en mm / 1000) / ν. Usa longitud como referencia, aire ambiente supuesto y velocidad objetivo, no medida.
- Q en m³/h = ancho_mm × alto_mm / 10⁶ × V_m/s × 3600.
- Coste B0 histórico = 318,17 − 59,99 + precio de coche. Mantiene sus envíos y reserva; no estima C1.
- Coste C1 = resto de C1 cotizado en C21 + precio de coche. Si falta el resto, el resultado queda pendiente; un cero explícito se conserva como cero.

La asociación entre pestañas utiliza ID mediante búsquedas exactas. Las URLs están junto a los datos fuente. Los coeficientes reales no alimentan cálculos de fuerza de miniatura.

## Actualización antes de comprar

Comprobar referencia, versión y precio entregado; medir o solicitar L/W/H completos; inspeccionar bajos, huecos y ala; confirmar fijación; validar niebla en el primer prototipo. Mantener notas de discrepancias de año/configuración: Ford Heritage, GT3 RS, GT3 Touring, GT2 RS y Bolide requieren especial atención.

## Configuraciones del soporte de ensayo

El antecedente de conjunto completo es `c2-vitrina-digital.json`, revisión C2-D1. Define carcasa de 660 × 432 × 260 mm, reserva del coche, ventanas y referencias comerciales; las dimensiones medidas siguen siendo `null`. Ver [guía de fabricación completa](../docs/06-vitrina-completa-digital.md). Los generadores no son paramétricos universales: cambios globales exigen revisar uniones y pruebas. La configuración mecánica vigente de 40 cm es C3-M9, descrita al final de esta guía.

`c1-huracan.json` conserva el soporte inicial C1-E1. `c1-huracan-e1b.json` conserva su revisión con retención M3 y base de 12 mm; genera en una carpeta separada. Ambas mantienen las dimensiones del coche como estimaciones y los campos físicos desconocidos. Ver [montaje C1-E1b](../docs/05-impresion-montaje-c1.md).

La ficha `outputs/c1-impresion-20261003/ficha-impresion.json` recoge impresora, laminado, ajustes y futuras mediciones. Rellenarla no sincroniza automáticamente las configuraciones ni el cuaderno Excel: introducir las medidas verificadas explícitamente al realizar el ensayo y conservar la revisión utilizada.

## Datos de aprovisionamiento C2-E2

`c2-aprovisionamiento.json` conserva la revisión C2-E2 para presupuesto, conectores y cable candidato. Conserva las 20 partidas eléctricas C2-E1 y añade ocho reservas del conjunto. Los cuatro precios son observaciones públicas con fuente/fecha, sin pedido ni coste total cerrado. Los valores `null` son pendientes, no cero. Incluye redes lógicas, tres parejas JST SM y cálculo ideal de caída de tensión.

Las cotizaciones originales de la hoja se conservan en «Referencias»; las cantidades y precios de «Presupuesto» son editables y no reescriben este JSON automáticamente. Para regenerar con otros datos se debe actualizar el generador y su lista de observaciones. [Guía C2-E2](../docs/08-aprovisionamiento-y-cableado-c2.md).

## Antecedente de alimentación C2-E3

`c2-alimentacion.json` conserva el antecedente C2-E3 de alimentación, protecciones y señal SIG. Se genera con `cad/preparar_alimentacion_c2.py` desde la revisión histórica C2-E2 y las decisiones explícitas del generador. Tiene 34 partidas, elimina PS5 externa y añade siete líneas. Los tres precios restantes son históricos, no una nueva cotización. Incluye fuentes, redes lógicas, fichas, protecciones candidatas y límites pendientes. [Guía C2-E3](../docs/09-alimentacion-y-protecciones-c2.md).

Los cálculos y seis pruebas futuras se guardan en `outputs/c2-alimentacion-20261003`. El generador no sobrescribe un registro de ensayos existente y no actualiza la hoja histórica C2-E2. Para cambiar decisiones de C2-E3, actualizar el generador antes de regenerar; editar solo el JSON no las conserva en la siguiente ejecución.

## Antecedente de interfaz y protección C2-E4

`c2-interfaz.json` prevalece en conexiones y componentes sobre C2-E3. Se genera desde ese antecedente con `cad/preparar_interfaz_c2.py`; tiene 41 partidas, sustituye FMIST por TPS2553DBVR-1 y cambia PWM a ISO7710D/AO3400A. Masas comunes, positivos USB/cargas separados. Retirar el fusible de niebla deja cuatro portafusibles. Precios heredados y total pendiente; el Excel histórico no se actualiza automáticamente. [Guía C2-E4](../docs/10-interfaz-y-proteccion-c2.md).

`outputs/c2-interfaz-20261003` incluye 54 escenarios de caída, 12 estados estáticos, conexiones, esquema y cinco pruebas futuras pendientes. Las fichas nuevas descargadas tienen URL/fecha/SHA-256. El estado del ventilador sin buck, el rango Grove y el PCB siguen abiertos. El generador conserva cualquier registro físico existente, firmware y entregas anteriores.

## Antecedente de supervisión C2-E5

`c2-supervision.json` se genera desde E4 con `cad/preparar_supervision_c2.py` y prevalece en redes/lista. Contiene 62 partidas, corte candidato fan, divisor supervisor, recepción Schmitt y ruta del firmware independiente E5. Los 48 estados y los márgenes DC no equivalen a ensayos eléctricos. Umbral de supervisión no valida tensión Grove; salida/pulsos del tacómetro, brownout, PCB, arnés y cotizaciones siguen abiertos. [Guía C2-E5](../docs/11-supervision-y-tacometro-c2.md).

Las pruebas/compilación y el registro físico pendiente quedan en `outputs/c2-supervision-20261003`. El generador conserva el registro y las revisiones anteriores. Editar únicamente el JSON no cambia decisiones persistidas en el generador.

## Placa y arnés vigentes C2-E6

`c2-placa-arnes.json` se genera desde E5 con `cad/preparar_placa_arnes_c2.py` y prevalece en redes/lista de 64 partidas. Añade USUPUSB/CUSB y señala el firmware E6 y la placa 85×30 mm sin pistas. La captura por interrupción y los márgenes de supervisión son propuestas comprobadas en software/modelos, sin ensayo eléctrico.

`outputs/c2-placa-arnes-20261003/arnes.json` conserva coordenadas, longitudes y reservas; `electronica/c2-e6/colocacion.json` conserva courtyards/pads de placa. La verificación mecánica usa las mallas D1 sin sobrescribirlas y añade tres sustituciones candidatas C2-D2. Registros físicos permanecen vacíos; presupuesto sin total. [Guía E6](../docs/12-placa-arnes-y-fallos-c2.md).

## Sujeciones mecánicas C2-M1

`c2-sujeciones.json` se genera con `cad/generar_sujeciones_c2.py`. Define bandeja, repisas, apoyos PCB, ranuras, seis tornillos/tuercas candidatos y nueve correas candidatas. Complementa las redes E6 sin modificarlas. La caja sustituye la anterior y la bandeja añade una pieza: 112 en el conjunto, más cupón de calibración separado.

La salida `outputs/c2-sujeciones-20261004` conserva catálogo/transformaciones, barrido de extracción y cinco ensayos pendientes. Regenerar no borra resultados físicos existentes. Editar sólo JSON no persiste cambios del generador. [Guía M1](../docs/13-caja-desmontable-c2.md).

## Rediseño C3 de 40 cm

`c3-vitrina-compacta.json` define 400 × 240 × 210 mm y cámara 350 × 208 × 110 mm. `aerodinamica-c3.json` lleva esa cámara al calculador A2-C3 y su registro separado. Las configuraciones C2 y A1 se conservan como fuentes históricas; no copiar sus coordenadas de arnés al compacto. Caja M1: traslación (-87, 0, 0) mm, sin escalar.

## Montaje inferior C3-M1

`c3-montaje.json` conserva las dimensiones de C3 y define 46 fijaciones nuevas: 18 M3×10, 20 M3×12, 4 M3×16 avellanados y 4 M3×35 cilíndricos. El catálogo exporta sus posiciones y estados de acceso. Hay 69 mallas de montaje y un cupón separado; las rutas de arnés y retención superior siguen pendientes.

## Antecedente de montaje C3-M2

`c3-superior.json` continúa M1, con 400 × 240 × 210 mm y 24 M3×12/tuercas adicionales para marcos y techo. Total desde D1: 18 M3×10, 44 M3×12, 4 M3×16 avellanados y 4 M3×35 cilíndricos; 70 tuercas y cuatro arandelas. Se exportan 77 piezas de montaje, cupón general y cuatro muestras de interfaz separadas. Los laterales cambian a 349 × 110,5 mm y el techo baja a Z=203–206, con bridas hasta Z=210. Usar cortes, marcos y suelos M2 juntos. [Guía M2](../docs/16-marcos-techo-vitrina-40cm.md).

Los generadores fijan los detalles geométricos de cada revisión y el catálogo registra las posiciones reales. Cambios globales de configuración requieren revisar generador y comprobaciones. Extremos, luces, juntas, arnés, impresión y ensayos físicos permanecen pendientes; E6 sigue seco.

## Distribuidor paramétrico candidato C3-P5

[distribuidor-parametrico-p5.json](distribuidor-parametrico-p5.json) fija cotas y fuentes históricas del módulo conservado en M12. Integra diez nuevas piezas analíticas con P1/P2: 16 sólidos en total, 81 mallas conservadas, 18 servicios y seis puertos. Los diámetros de boquilla se heredan mediante `cad/proyecto.py`; todas las autorizaciones permanecen OFF. [Guía P5](../docs/40-distribuidor-parametrico-c3-p5.md).

## Conjunto paramétrico candidato C3-P4

[conjunto-parametrico-p4.json](conjunto-parametrico-p4.json) fija las fuentes P1/P2 y M12 para integrar simultáneamente seis piezas analíticas. Hereda los diámetros de `cad-parametrico.json` mediante `cad/proyecto.py`; las otras 91 piezas siguen como mallas de referencia. Mantiene 18 servicios, seis operaciones de mantenimiento y permisos OFF. [Guía P4](../docs/39-conjunto-parametrico-c3-p4.md).

## Antecedente C3-M3 sin marcos

`c3-minimal.json` conserva 400 × 240 × 210 mm, sin postes ni bridas en el vidrio. Vidrio candidato de 3 mm: dos laterales 349 × 120 y techo 349 × 231, unidos como cubierta en U. Los seis zócalos quedan bajo Z=90 y añaden doce M3×8 al montaje inferior M1: 58 tornillos/tuercas nuevos desde D1 y cuatro arandelas. Se exportan 69 piezas y dos muestras separadas. No mezclar suelos ni cortes de revisiones anteriores.

La cámara libre entre cristales es 349 × 225 × 117 mm. La cámara nominal conservadora de 350 × 208 × 110 representa el paso de entrada; A3 no se sincroniza automáticamente. `secciones-y-caudales.json` de M3 deriva ambos balances del CAD. La unión transparente, juntas, rigidez y transporte permanecen pendientes; no hay cierre vertical positivo. [Guía M3](../docs/17-vitrina-sin-marcos-40cm.md).

## Antecedente C3-M4: extremos y juntas

[c3-extremos.json](c3-extremos.json) conserva los tres cortes y la sección visible M3. Cambia la fuente geométrica a M3 y define 78 fijaciones nominales, extremos unidos al suelo, enderezadores integrados y alojamientos de juntas. El espesor instalado de junta 1 mm, el libre 1,2 mm y la compresión calculada 16,7 % son hipótesis, sin material confirmado ni simulación de deformación. Las once ranuras de rejilla tienen 7.392 mm² nominales tras reforzar sus bordes; las pérdidas siguen pendientes. [Guía M4](../docs/18-extremos-y-juntas-vitrina-40cm.md).

## Antecedente C3-M5: servicios

[c3-servicios.json](c3-servicios.json) conserva exterior, cámara, vidrio y extremos M4. Declara 97 fijaciones nominales y pasos de cable Ø4,5 mm/tubo Ø5 mm. El catálogo exportado contiene coordenadas, alturas y elementos atravesados de los nueve pasos; las reservas de mazo Ø2,4 mm y tubo 4/2 mm son locales. No representan arnés, radios de curvatura, conectores, distribución de niebla ni sellado. [Guía M5](../docs/19-luces-boquillas-y-pasos-40cm.md).

## Antecedente C3-M6: módulos inferiores

[c3-modulos.json](c3-modulos.json) toma M5 como fuente y declara 113 pares desde D1, cuatro anclajes por módulo y cuatro tornillos por tapa. Caja con apoyos 130×122×64 mm, campana 80×80×10 mm; bandeja y cuna unidas. El depósito nominal se desplaza 14 mm hacia el centro para librar el apoyo posterior. Los 2 mm radiales y 3 mm superiores del vaso Ø50×70 no validan el vaso real, su pico ni la reserva anterior 64×64×75. Fondo de contención sin taladros, sin ensayo de estanqueidad. [Guía M6](../docs/20-caja-y-deposito-vitrina-40cm.md).

## Antecedente C3-M7: retención y acceso

[c3-retencion.json](c3-retencion.json) toma M6 como fuente y declara 126 pares desde D1: añade ocho M3×6 de retenedores LED y cinco M3×12 de tapas de guía. Retenedores nominales con abertura 86,5×5,2 y 0,15 mm sobre la tira de referencia; emisores y temperatura reales sin validar. Guías Ø4,3 para tubo nominal Ø4, sin apriete, retención axial ni alimentación completa. Canales, suelos y guías M7 deben usarse juntos; bases/módulos M6 se conservan. [Guía M7](../docs/21-tiras-led-y-guias-desmontables-40cm.md).

## Antecedente C3-M8: organización interior

[c3-organizacion.json](c3-organizacion.json) toma M7 como fuente y mantiene exterior 400×240×210 mm y vidrio sin marcos. Tres peines partidos, tres tapas, 13 referencias locales sin redes/conexiones asignadas. 79 piezas, siete muestras y 138 pares desde D1; añade cuatro M3×16, dos M3×25 y seis M3×10. Conserva 66 piezas M7 byte a byte. Los peines se retiran del suelo y se abren en banco. Arnés, conectores, radios de curva, aislamiento, alivio de tracción y piezas reales pendientes. [Guía M8](../docs/22-organizacion-interior-vitrina-40cm.md).

## Soportes paramétricos candidatos C3-P6

[soportes-parametricos-p6.json](soportes-parametricos-p6.json) conserva las cotas de [soportes-m12-referencia.json](soportes-m12-referencia.json) y fuentes históricas fijadas por SHA-256. Añade cuna, marco, cinco guías y cinco tapas al candidato P5: 28 sólidos y 69 mallas M12. Las cotas son nominales; las medidas físicas siguen pendientes. [Guía P6](../docs/41-soportes-parametricos-c3-p6.md). No sustituye M12/E1 y conserva permisos OFF.

## Mástiles paramétricos candidatos C3-P7

[mastiles-parametricos-p7.json](mastiles-parametricos-p7.json) conserva las cotas de [mastiles-m12-referencia.json](mastiles-m12-referencia.json) y fuentes históricas fijadas por SHA-256. Añade los tres mástiles de boquillas al candidato P6: 31 sólidos y 66 mallas M12. Las cotas son nominales; las medidas físicas siguen pendientes. [Guía P7](../docs/48-mastiles-parametricos-c3-p7.md). No sustituye M12/E1 y conserva permisos OFF.

## Extremos de aire paramétricos candidatos C3-P8

[extremos-parametricos-p8.json](extremos-parametricos-p8.json) conserva las cotas de [extremos-m12-referencia.json](extremos-m12-referencia.json) y fuentes históricas fijadas por SHA-256. Declara quince piezas de entrada y salida de aire como cajas, patrones y alojamientos, sus 38 fijaciones, nueve pasos de aire y cinco retiradas: 46 sólidos y 51 mallas M12. Dos grupos de fijación llevan una incidencia heredada de M12. Las cotas son nominales; las medidas físicas siguen pendientes. [Guía P8](../docs/49-extremos-parametricos-c3-p8.md). No sustituye M12/E1 y conserva permisos OFF.

## Base y suelo paramétricos candidatos C3-P9

[base-suelo-parametricos-p9.json](base-suelo-parametricos-p9.json) conserva las cotas de [base-suelo-m12-referencia.json](base-suelo-m12-referencia.json) y fuentes históricas fijadas por SHA-256. Declara base y suelo como dos cuerpos con sus etapas D1–M12, el despiece en seis módulos, 17 grupos de unión, doce resaltes, doce aberturas, seis huecos heredados y dos operaciones: 58 sólidos y 39 mallas M12. Un grupo de fijación, cuatro resaltes y dos apoyos de tornillo llevan una incidencia heredada de M12. Las cotas son nominales; las medidas físicas siguen pendientes. [Guía P9](../docs/50-base-y-suelo-parametricos-c3-p9.md). No sustituye M12/E1 y conserva permisos OFF.

## Diagnóstico A12-C3

Circuito A12 y ficha de Maisto 31391 con dimensiones comerciales discrepantes. [Guía A12](../docs/45-circuito-aire-a12.md). La aprobación depende del registro de comprobaciones actual; M12/N4 y E1 siguen vigentes, fabricación sin liberar y niebla OFF.

## Revisión candidata A13-C3

[revision-circuito-a13.json](revision-circuito-a13.json) declara las cuatro variantes (envolventes de paso, recortes y elementos en mm), la condición de cribado y sus criterios; hereda física, malla y numérica de `circuito-aire-a12.json`, fijado por huella, y toma del proyecto las dos cifras nominales del ventilador. Medidas reales en `null`. [Guía A13](../docs/47-revision-circuito-aire-a13.md). Vale lo que diga el registro de comprobaciones actual; M12/N4 y E1 siguen vigentes, sin diseño seleccionado, fabricación sin liberar y niebla OFF.
