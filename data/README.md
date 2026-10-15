# Datos de GTWIND

`proyecto-activo.json` es el registro de referencias vigentes y estudios; cada estudio tiene su configuración aquí con sus fuentes fijadas por SHA-256. Los `*-referencia.json` conservan cotas extraídas de M12, los `ficha*.json` datos de fabricante y `fuentes/` sus PDF. La base de miniaturas 1:18 se describe desde [Catálogo de investigación inicial](#catálogo-de-investigación-inicial). Las secciones van de la revisión más reciente a la más antigua.


## Correcciones estructurales de M12 · C3-P13

`data/correcciones-estructurales-p13.json` declara seis correcciones, una por cada defecto de M12 que P8, P9 y P10 dejaron declarado. Cada una lleva su texto (defecto y corrección), las piezas que cambia con las zonas donde puede cambiarlas y sus parches: ruta dentro de la configuración de P8, P9 o P10, valor nuevo o borrado de la declaración; la de los zócalos mueve además sus tuercas en una copia del catálogo. Declara también la única muesca abierta, con su motivo, y un testigo de cierre que sustituye al de P9 donde éste cae en la junta entre módulos. Fija por huella el mismo cierre de fuentes que P10 y la configuración de P10. [Guía P13](../docs/58-correcciones-estructurales-c3-p13.md). Sin ensayos; fabricación sin liberar.

## Recorridos y longitudes del arnés modular · C3-P12

`data/arnes-modular-p12.json` declara, en las coordenadas locales de la caja de P11, la orientación de cada módulo y la posición supuesta de sus bornas, el orden de las del adaptador según su ficha, la cara de entrada y la capa de cada empalme, el diodo entre N12B y NVIN, las salidas de la caja y las rutas de M12 que siguen fuera, las reglas del trazado y de las longitudes y los requisitos de latiguillo que tenía Q8 antes del estudio. Fija por huella las configuraciones de P11 y Q8, las fichas de Q8, la del 1N5819 y el catálogo y dos mallas de M12. Las longitudes que calcula son las que pide la lista de compra de Q8. [Guía P12](../docs/57-arnes-modular-c3-p12.md). Bornas, latiguillos y diámetros supuestos.

## Alojamiento del arnés modular · C3-P11

`data/alojamiento-modular-p11.json` declara, en coordenadas locales de la caja seca de M12, el volumen que se vacía, los mandos del frente con su taladro de M12, su cuerpo reservado y el paso que abren en la pared de la caja, las dos placas de la bandeja, sus columnas, el hueco de cada módulo de Q8 con sus márgenes de cables y la zona de cada empalme. Fija por huella `data/electronica-modular-q8.json` y `data/fichas-modular-q8.json`: las medidas máximas de la lista de compra son las de estos huecos y mandos, y los taladros del adaptador en la placa superior son los de su ficha. [Guía P11](../docs/56-alojamiento-modular-c3-p11.md). Medidas de módulos y de mandos supuestas; fabricación sin liberar.

## Electrónica modular sin soldadura · C3-Q8

`python3 gtwind.py electronica-modular --reproducir` comprueba el candidato que el usuario eligió para construir la electrónica. `data/electronica-modular-q8.json` es la fuente editable: módulos con sus requisitos de compra y comprobaciones, terminales, montaje en panel de jack, potenciómetro y pulsador, empalmes, redes, conductores, cargas, ventana del bus y medidas pendientes (todas `null`). Datos de fabricante en `data/fichas-modular-q8.json` y fichas con huella en `data/fuentes/c3-q8/`; los módulos genéricos no tienen ficha y figuran como supuestos. Las lecturas del montaje van a un registro nuevo, no a esta configuración. [Guía Q8](../docs/55-electronica-modular-c3-q8.md). Sin compras ni hardware; niebla OFF.

## Protección de potencia · C3-Q7

`python3 gtwind.py proteccion-potencia --reproducir` genera esquemas y placa de cuatro capas sobre Q6 y comprueba ERC, DRC, netlist, márgenes, cobre, planos y compilación. Configuración en `data/proteccion-potencia-q7.json`, datos de fabricante en `data/fichas-proteccion-q7.json` y fichas con huella en `data/fuentes/c3-q7/`. `data/c3-electronica-q7-resuelta.json` es un resultado generado. [Guía Q7](../docs/54-proteccion-potencia-c3-q7.md). Fabricación sin liberar; niebla, carga seca y WDI OFF.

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

[c3-conexiones.json](c3-conexiones.json) registra las interfaces nominales del módulo, cinco puertos a 12 mm y entrada trasera X=95,5. Fuentes M9 con SHA-256; diez piezas, cinco pares M3 y tubos propuestos 6/4. La espiga reduce el paso a 3,2 mm durante 8 mm. [Guía](../docs/26-conexiones-desmontables-c3.md). Candidato independiente, sin nuevas rutas completas ni anclajes: no sustituye M9.

## Reparto de niebla C3-N1

[c3-reparto-niebla.json](c3-reparto-niebla.json) configura una red de aire seco sobre longitudes verificadas M9, con cinco boquillas simultáneas. Presiones y variantes son supuestas; no sustituyen medidas. [Guía](../docs/25-reparto-de-niebla-c3.md). `analizar_reparto_c3.py` conserva el registro físico existente al regenerar. Los STL y el paquete M9 se conservan como entrega anterior; N1 se entrega separado.

## Antecedente C3-M9: distribuidor y boquillas

[c3-distribucion.json](../data/c3-distribucion.json) define cinco ramales y alimentación común, conserva cuatro rutas LED R1 y modifica campana, pasos y guías. Diez recorridos nominalmente libres con galga radial de 0,2 mm frente a piezas y entre galgas. 79 piezas, siete muestras, 138 pares; 56 STL M8 idénticos. [Guía M9](../docs/24-distribuidor-y-boquillas-c3.md). Conexiones reales, sellado y arnés completo pendientes.

Radios nominales LED/ramales R8 y común R10; 30 escenarios, 24 construibles. Longitudes entre puntos de servicio, sin cortes liberados. La referencia aerodinámica M9 se entrega separada: A8 continúa M6 y E6 no cambia. Material, radios comerciales, conexión axial y mantenimiento completo no confirmados.


## Recorridos de cables y tubos C3-R1

[c3-recorridos.json](c3-recorridos.json) enlaza mediante SHA-256 la mecánica M8 y referencias E6. Asigna provisionalmente cuatro canales LED y cinco de tubo; conserva cuatro posiciones libres. Nueve polilíneas, diámetro nominal y tres radios por ruta, interfaces conocidas/desconocidas y criterios de holgura explícitos. Los radios son objetivos de diseño y no valores de fabricante. [Guía](../docs/23-recorridos-cables-y-tubos-c3.md).

El generador rechaza fuentes cambiadas y radios que no caben; no reduce curvas automáticamente. Cuatro rutas LED libres frente a piezas/referencias, cinco candidatos de tubo con choques. Las longitudes no incluyen interiores, conectores ni bucles, y `longitud_corte_mm` queda vacía/nula. Los orígenes de los tubos representan un distribuidor hipotético, no conexiones existentes. M8, datos aerodinámicos, registros de ensayos y firmware se conservan.

## Simulación y pruebas A8-C3

[simulacion-humo-a8.json](simulacion-humo-a8.json) se genera con `cad/preparar_simulacion_proyecto.py --revision A8-C3` desde M6/catálogo/secciones y A6. Registra cámara 349×225×117, origen CAD [25,5;7,5;90], cinco puntas, reserva y 18 condiciones. Sus fuentes y las referencias A7 conservan SHA-256. [Simulador](../outputs/simulacion-humo-a8-20261005/simulador-humo.html) · [Guía](../docs/aerodinamica/README.md).

El cuaderno local almacena medidas/repeticiones con instantáneas y se exporta como CSV/JSON. No cambia este JSON ni el CSV físico del proyecto. No hay medidas precargadas; ejemplos explícitamente sintéticos. Registro físico existente se conserva al regenerar. Caja/coche supuestos; no simula servicios o ventilador completos. A4–A7 y sus registros se conservan; un registro M5 no se renombra M6. [Datos A7](simulacion-humo-a7.json) · [Guía histórica A7](../docs/aerodinamica/historico-a7-c3.md).

## Catálogo de investigación inicial

Consulta: 3 de octubre de 2026. Contiene 14 candidatos, 39 referencias de fuente y campos pendientes de medición. Es una selección de investigación; no pretende contener todos los coches 1:18 existentes.

## Formatos

- `coches-1-18.csv`: tabla de 14 filas, separador coma y UTF-8 con BOM. Elegir estos ajustes al importar en Excel en español.
- `coches-1-18.json`: registros completos, fuentes, metadatos y supuestos del proyecto.
- `coches-1-18.sqlite`: tablas `coches`, `fuentes` y `metadatos`; `id` identifica de forma estable cada modelo.
- [coches-1-18.xlsx](coches-1-18.xlsx): hoja Excel editable con las pestañas Impacto, Catalogo y Aerodinamica. Antes estaba en `outputs/coches-1-18-20261003/base-coches-1-18.xlsx`.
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

## Antecedente de supervisión C2-E5

`c2-supervision.json` conserva las 62 partidas, las redes y la ruta del firmware independiente E5. Su generador y su entrega se retiraron; el archivo sigue porque `cad/preparar_placa_arnes_c2.py` lo cita como origen de E6. Los 48 estados y los márgenes DC que describe no equivalen a ensayos eléctricos.

## Antecedente C2-E6: placa y arnés

`c2-placa-arnes.json` conserva las redes y la lista de 64 partidas de C2-E6, con el firmware E6 y la placa de 85×30 mm sin pistas; `electronica/c2-e6/colocacion.json` conserva courtyards y pads. Están fijados por huella porque E1, Q3 y Q6 parten de sus huellas KiCad. La entrega se retiró: de ella quedan sólo las ocho huellas de `outputs/c2-placa-arnes-20261003/fuentes`. [Guía E6](../docs/12-placa-arnes-y-fallos-c2.md).

## Sujeciones mecánicas C2-M1

`c2-sujeciones.json` define bandeja, repisas, apoyos de PCB, ranuras, seis tornillos y nueve correas candidatas de la caja de control. Su generador y su entrega se retiraron; el archivo sigue porque `cad/generar_compacta.py` (C3-D1) lo lee al trasladar la caja M1 al compacto. [Guía M1](../docs/13-caja-desmontable-c2.md).

## Rediseño C3 de 40 cm

`c3-vitrina-compacta.json` define 400 × 240 × 210 mm y cámara 350 × 208 × 110 mm. No copiar al compacto las coordenadas de arnés de C2. Caja M1: traslación (-87, 0, 0) mm, sin escalar.

## Montaje inferior C3-M1

`c3-montaje.json` conserva las dimensiones de C3 y define 46 fijaciones nuevas: 18 M3×10, 20 M3×12, 4 M3×16 avellanados y 4 M3×35 cilíndricos. El catálogo exporta sus posiciones y estados de acceso. Hay 69 mallas de montaje y un cupón separado; las rutas de arnés y retención superior siguen pendientes.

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

## Estructura bajo el suelo paramétrica candidata C3-P10

[estructura-parametrica-p10.json](estructura-parametrica-p10.json) conserva las cotas de [estructura-m12-referencia.json](estructura-m12-referencia.json) y fuentes históricas fijadas por SHA-256. Declara diecisiete piezas con sus etapas M1–M11 —seis placas de unión, cuatro puentes, seis zócalos y la tapa del registro—, seis grupos de unión con 46 fijaciones, diez empalmes, los pasos por los puentes, doce cuellos y dos asientos del vidrio: 75 sólidos y 22 mallas M12. Cuatro pasos y un grupo de fijación llevan una incidencia heredada de M12. Las cotas son nominales; las medidas físicas siguen pendientes. [Guía P10](../docs/51-estructura-parametrica-c3-p10.md). No sustituye M12/E1 y conserva permisos OFF.

## Diagnóstico A12-C3

Circuito A12 y ficha de Maisto 31391 con dimensiones comerciales discrepantes. [Guía A12](../docs/45-circuito-aire-a12.md). La aprobación depende del registro de comprobaciones actual; M12/N4 y E1 siguen vigentes, fabricación sin liberar y niebla OFF.

## Coche real A15-C3

[huracan-performante-malla.json](huracan-performante-malla.json) fija por huella la malla y la nota de prensa de `Miniatura-Geometria/huracan/`, las cotas nominales del fabricante, los grupos de ruedas y espejos, los límites admitidos entre malla y ficha y los pasos de la reconstrucción por vóxeles; autor, licencia y medidas de la miniatura en `null`. [coche-real-a15.json](coche-real-a15.json) declara las cuatro variantes (soporte de A14 y coche), la zona fina alrededor del coche y las huellas de los dominios con el coche supuesto que deben reproducirse; hereda salidas, sondas y lectura de trazas de `peine-trazas-a14.json`. Recoge la decisión del usuario del 12 de octubre de 2026. [Guía A15](../docs/53-coche-real-a15.md). Vale lo que diga el registro de comprobaciones actual; M12/N4 y E1 siguen vigentes, sin diseño seleccionado, fabricación sin liberar y niebla OFF.

## Peine de trazas A14-C3

[peine-trazas-a14.json](peine-trazas-a14.json) declara las cuatro variantes de soporte (piezas M12 retiradas, cajas y prismas candidatos y celdas abiertas del panal, en mm), las cinco salidas activas, las nueve añadidas, las seis sondas de aire libre y los supuestos de lectura de trazas; hereda circuito, condición y criterios de `revision-circuito-a13.json`, fijado por huella, y declara la huella del dominio E1S1 que A13 registró, que el control debe reproducir. Recoge la decisión del usuario del 12 de octubre de 2026. Medidas reales en `null`. [Guía A14](../docs/52-peine-de-trazas-a14.md). Vale lo que diga el registro de comprobaciones actual; M12/N4 y E1 siguen vigentes, sin diseño seleccionado, fabricación sin liberar y niebla OFF.

## Revisión candidata A13-C3

[revision-circuito-a13.json](revision-circuito-a13.json) declara las cuatro variantes (envolventes de paso, recortes y elementos en mm), la condición de cribado y sus criterios; hereda física, malla y numérica de `circuito-aire-a12.json`, fijado por huella, y toma del proyecto las dos cifras nominales del ventilador. Medidas reales en `null`. [Guía A13](../docs/47-revision-circuito-aire-a13.md). Vale lo que diga el registro de comprobaciones actual; M12/N4 y E1 siguen vigentes, sin diseño seleccionado, fabricación sin liberar y niebla OFF.

## Entrada con agujas CELDA C3-P15

[entrada-celdas-p15.json](entrada-celdas-p15.json) define en mm del mundo el extremo de entrada (ventana de E1, que se comprueba contra A13), la retícula del panal, los cartuchos con la columna, el lado de la lámina, la fila y la X de cada aguja, la aguja comercial supuesta, las celdas macizas de los tornillos de las tapas, los parches a la copia de la configuración de P9 y los recorridos de los tubos. Fija por huella el catálogo y el GLB de M12, P9, A13, A14 y la red N4; al cambiar una entrada hay que revisar las huellas y repetir `entrada-celdas`. Medidas reales en `null`: las lecturas van a un registro nuevo. [Guía P15](../docs/60-entrada-celdas-c3-p15.md). No sustituye M12/E1, fabricación sin liberar y niebla OFF.

## Caja modular paramétrica C3-P14

[caja-modular-p14.json](caja-modular-p14.json) define carcasa, tapa y refuerzos del registro en coordenadas locales de la caja M12. Fija por huella P11, P12, Q8, fichas, generadores y las mallas M12 que consume; al cambiar una entrada hay que revisar las huellas y repetir `caja-modular`. Conserva las medidas reales como `null`: las lecturas van a un registro nuevo. [Guía P14](../docs/59-caja-modular-c3-p14.md). Módulos y bornas supuestos; no sustituye M12/E1, fabricación sin liberar y niebla OFF.
