# GTWIND · Índice de guías

Todas las guías del proyecto, agrupadas por lo que resuelven. Dentro de cada grupo, de la más reciente a la más antigua. El número de cada guía sólo indica el orden en que se escribió.

- **Estado del proyecto y cómo empezar:** [README](../README.md).
- **Qué significa cada código y qué es compatible con qué:** [versiones y nomenclatura](00-versiones-y-nomenclatura.md).
- **Cómo se llegó hasta aquí y decisiones del usuario:** [historia del proyecto](historia-del-proyecto.md).
- **Reglas de trabajo:** [AGENTS.md](../AGENTS.md).

«Entrega» es la carpeta de `outputs/` con los resultados; «Acción» es lo que la regenera y comprueba con `python3 gtwind.py <acción>`. Ninguna guía libera fabricación ni habilita la niebla.

## Para construir

| Guía | Código | Qué resuelve | Entrega | Acción |
| --- | --- | --- | --- | --- |
| [55](55-electronica-modular-c3-q8.md) | C3-Q8 | Electrónica con módulos comerciales, sin placa propia y sin soldar: qué comprar, cómo se cablea y qué programa lleva. **Camino de construcción elegido.** | [carpeta](../outputs/electronica-modular-q8-20261013/) | `electronica-modular` |
| [57](57-arnes-modular-c3-p12.md) | C3-P12 | Por dónde va cada cable en la caja y fuera de ella, a qué medida se corta y cuánto cable deben traer las piezas que se compran. | [carpeta](../outputs/arnes-modular-p12-20261014/) | `arnes-modular` |
| [56](56-alojamiento-modular-c3-p11.md) | C3-P11 | Dónde va cada módulo y cada empalme de Q8 en la caja seca, dónde quedan los mandos del frente y qué medida máxima puede tener cada pieza al comprarla. | [carpeta](../outputs/alojamiento-modular-p11-20261014/) | `alojamiento-modular` |

## Referencia vigente

| Guía | Código | Qué resuelve | Entrega | Acción |
| --- | --- | --- | --- | --- |
| [30](30-entrada-aire-y-boquillas-c3.md) | C3-M12 | Montaje mecánico vigente y cálculo N4: entrada de aire trasera y boquillas con colas candidatas. | [carpeta](../outputs/c3-entrada-boquillas-20261007/) | `verificar-m12` |
| [28](28-electronica-compacta-c3.md) | C3-E1 | Electrónica de referencia con Nano ESP32 y placa propia; montaje M11 del que parte M12. | [carpeta](../outputs/c3-electronica-20261006/) | — |
| [29](29-niebla-y-equilibrado-c3.md) | C3-N3 | Alimentación, reparto y arranque de la niebla con cinco salidas simultáneas. | [carpeta](../outputs/c3-niebla-20261007/) | — |

## Aire y trazas

| Guía | Código | Qué resuelve | Entrega | Acción |
| --- | --- | --- | --- | --- |
| [53](53-coche-real-a15.md) | A15-C3 | El mismo aire con el coche supuesto y con la carrocería del Huracán reconstruida de malla. | [carpeta](../outputs/coche-real-a15-20261012/) | `coche-real` |
| [52](52-peine-de-trazas-a14.md) | A14-C3 | Cuatro formas de sujetar y repartir las salidas de humo sobre E1S1; agujas en el panal. | [carpeta](../outputs/peine-trazas-a14-20261012/) | `peine-trazas` |
| [47](47-revision-circuito-aire-a13.md) | A13-C3 | Entrada frontal directa y salida a todo el ancho: el circuito E1S1 elegido por el usuario. | [carpeta](../outputs/revision-circuito-a13-20261011/) | `revision-circuito` |
| [45](45-circuito-aire-a12.md) | A12-C3 | Diagnóstico del circuito completo de aire de M12 con OpenFOAM; sin resultado aprobado. | [carpeta](../outputs/circuito-aire-a12-20261010/) | `circuito-aire` |
| [43](43-orientacion-trazas-a11.md) | A11-C3 | Altura e inclinación de la boquilla T2. | [carpeta](../outputs/orientacion-trazas-a11-20261009/) | `orientacion-trazas` |
| [42](42-mejora-aire-y-trazas-a10.md) | A10-C3 | Ocho posiciones de T2 y del coche antes de seguir con el CAD. | [carpeta](../outputs/mejora-trazas-a10-20261009/) | `mejora-trazas` |
| [38](38-flujo-m12-cinco-boquillas-a9.md) | A9-C3 | Flujo exploratorio en la cámara de M12 con las cinco salidas. | [carpeta](../outputs/simulacion-m12-a9-20261009/) | `simulacion-m12` |
| [A8](aerodinamica/README.md) | A8-C3 | Simulador exploratorio sobre M6 y pruebas del proyecto; históricos A1–A7 en la misma carpeta. | — | — |

## Mecánica paramétrica

| Guía | Código | Qué resuelve | Entrega | Acción |
| --- | --- | --- | --- | --- |
| [60](60-entrada-celdas-c3-p15.md) | C3-P15 | Entrada de E1S1 con las agujas CELDA de A14: panal a todo el fondo, tres cartuchos extraíbles con cinco agujas, tubos nuevos, suelo delantero ampliado y reparto de caudal recalculado. | [carpeta](../outputs/entrada-celdas-p15-20261015/) | `entrada-celdas` |
| [59](59-caja-modular-c3-p14.md) | C3-P14 | Caja seca, tapa y registro como sólidos paramétricos para Q8; refuerzos del registro, encaje y arnés recalculados. | [carpeta](../outputs/caja-modular-p14-20261014/) | `caja-modular` |
| [58](58-correcciones-estructurales-c3-p13.md) | C3-P13 | Corrige los defectos de M12 que P8, P9 y P10 dejaron declarados: tuercas que no entran, resaltes sin unión, huecos sobrantes, pasos que casi cortan los puentes y labios de 0,4 mm. Cambian 15 piezas. | [carpeta](../outputs/correcciones-estructurales-p13-20261014/) | `correcciones-estructurales` |
| [51](51-estructura-parametrica-c3-p10.md) | C3-P10 | Estructura bajo el suelo: 75 de las 97 piezas de M12 ya son sólidos paramétricos. | [carpeta](../outputs/estructura-parametrica-p10-20261011/) | `estructura-parametrica` |
| [50](50-base-y-suelo-parametricos-c3-p9.md) | C3-P9 | Seis módulos de la base y seis del suelo de la cámara. | [carpeta](../outputs/base-suelo-parametricos-p9-20261011/) | `base-suelo-parametricos` |
| [49](49-extremos-parametricos-c3-p8.md) | C3-P8 | Quince piezas de entrada y salida de aire. | [carpeta](../outputs/extremos-parametricos-p8-20261011/) | `extremos-parametricos` |
| [48](48-mastiles-parametricos-c3-p7.md) | C3-P7 | Los tres mástiles de boquillas. | [carpeta](../outputs/mastiles-parametricos-p7-20261011/) | `mastiles-parametricos` |
| [41](41-soportes-parametricos-c3-p6.md) | C3-P6 | Cuna, marco y guías de tubo con sus tapas. | [carpeta](../outputs/soportes-parametricos-p6-20261009/) | `soportes-parametricos` |
| [40](40-distribuidor-parametrico-c3-p5.md) | C3-P5 | Distribuidor de niebla y su integración. | [carpeta](../outputs/distribuidor-parametrico-p5-20261009/) | `distribuidor-parametrico` |
| [39](39-conjunto-parametrico-c3-p4.md) | C3-P4 | Boquillas y campana integradas con el resto de M12. | [carpeta](../outputs/conjunto-parametrico-p4-20261009/) | `conjunto-parametrico` |
| [33](33-modulo-humedo-c3-p3.md) | C3-P3 | Cotas de agua, transductor y puntos bajos; estudio sin piezas. | [carpeta](../outputs/modulo-humedo-p3-20261007/) | `humedo` |
| [32](32-campana-parametrica-c3-p2.md) | C3-P2 | Campana del depósito. | [carpeta](../outputs/cad-campana-p2-20261007/) | `campana` |
| [31](31-flujo-codex-y-cad-parametrico.md) | C3-P1 | Cómo se trabaja en el proyecto y piloto de las cinco boquillas. | [carpeta](../outputs/cad-parametrico-p1-20261007/) | `piloto` |

## Electrónica y control con placa propia

| Guía | Código | Qué resuelve | Entrega | Acción |
| --- | --- | --- | --- | --- |
| [54](54-proteccion-potencia-c3-q7.md) | C3-Q7 | Protección de entrada, de 5 V y del tacómetro sobre la placa de Q6. | [carpeta](../outputs/proteccion-potencia-q7-20261012/) | `proteccion-potencia` |
| [46](46-circuito-corte-c3-q6.md) | C3-Q6 | Corte de niebla independiente del programa, en esquema y placa de cuatro capas. | [carpeta](../outputs/corte-circuito-q6-20261010/) | `corte-circuito` |
| [44](44-control-coordinado-c3-q5.md) | C3-Q5 | Programa que coordina ventilador, carga seca y latido. | [carpeta](../outputs/control-coordinado-q5-20261009/) | `control-coordinado` |
| [37](37-corte-independiente-c3-q4.md) | C3-Q4 | Contrato del corte independiente. | [carpeta](../outputs/corte-independiente-q4-20261008/) | `corte-independiente` |
| [36](36-electronica-grove-c3-q3.md) | C3-Q3 | Supervisión eléctrica de la rama del atomizador. | [carpeta](../outputs/electronica-grove-q3-20261008/) | `electronica-grove` |
| [35](35-supervision-grove-c3-q2.md) | C3-Q2 | Contrato lógico de esa supervisión. | — | `supervision-grove` |
| [34](34-control-electronica-y-niebla-c3-q1.md) | C3-Q1 | Estudio conjunto de electrónica E1 y niebla M12. | — | `control-niebla` |

## Antecedentes

Revisiones superadas. Se conservan como historia del diseño: sus entregas se retiraron de `outputs/` y muchos de sus enlaces ya no resuelven. No mezclar sus piezas ni sus asignaciones eléctricas con las vigentes.

**Producto y primer soporte de ensayo (B0, C1)**

- [01](01-prototipo.md) · Primer prototipo a escala 1:18
- [02](02-vitrina-compacta.md) · Vitrina elegante y mecanismo por ciclos
- [03](03-base-coches-1-18.md) · Base de coches 1:18 y efecto en el prototipo
- [04](04-preparacion-ensayo-c1.md) · Preparación del ensayo C1-E1
- [05](05-impresion-montaje-c1.md) · Impresión y montaje C1-E1b

**Vitrina de 66 cm (C2)**

- [06](06-vitrina-completa-digital.md) · C2-D1 · Primera fabricación completa
- [07](07-desarrollo-digital-c2.md) · C2-E1 · Electrónica, control y transporte de niebla
- [08](08-aprovisionamiento-y-cableado-c2.md) · C2-E2 · Presupuesto, arnés y recorrido de niebla
- [09](09-alimentacion-y-protecciones-c2.md) · C2-E3 · Alimentación y protecciones candidatas
- [10](10-interfaz-y-proteccion-c2.md) · C2-E4 · Protección de niebla e interfaz PWM
- [11](11-supervision-y-tacometro-c2.md) · C2-E5 · Corte del ventilador y recepción del tacómetro
- [12](12-placa-arnes-y-fallos-c2.md) · C2-E6 · Captura de fallos, placa y arnés
- [13](13-caja-desmontable-c2.md) · C2-M1 · Caja con bandeja desmontable

**Vitrina de 40 cm hasta M10 (C3)**

- [14](14-vitrina-40cm.md) · C3-D1 · Vitrina de 40 cm
- [15](15-montaje-vitrina-40cm.md) · C3-M1 · Base desmontable de la vitrina de 40 cm
- [16](16-marcos-techo-vitrina-40cm.md) · C3-M2 · Marcos y techo desmontables en 40 cm
- [17](17-vitrina-sin-marcos-40cm.md) · C3-M3 · Vitrina sin marcos en el cristal
- [18](18-extremos-y-juntas-vitrina-40cm.md) · C3-M4 · Extremos sujetos y alojamientos de juntas
- [19](19-luces-boquillas-y-pasos-40cm.md) · C3-M5 · Luces, boquillas y pasos de servicio
- [20](20-caja-y-deposito-vitrina-40cm.md) · C3-M6 · Caja y depósito desmontables
- [21](21-tiras-led-y-guias-desmontables-40cm.md) · C3-M7 · Tiras LED y guías desmontables
- [22](22-organizacion-interior-vitrina-40cm.md) · C3-M8: organización interior bajo el suelo
- [23](23-recorridos-cables-y-tubos-c3.md) · C3-R1: recorridos de cables y tubos sobre M8
- [24](24-distribuidor-y-boquillas-c3.md) · C3-M9: distribuidor y alimentación de boquillas
- [25](25-reparto-de-niebla-c3.md) · C3-N1: reparto de niebla sobre M9
- [26](26-conexiones-desmontables-c3.md) · C3-N2: conexiones desmontables para alimentación ancha
- [27](27-integracion-conexiones-c3.md) · C3-M10 — Integración de conexiones y cinco boquillas

**Aerodinámica A1–A7:** [A1 sobre C2](aerodinamica/historico-a1-c2.md), [A3](aerodinamica/historico-a3-c3.md), [A4](aerodinamica/historico-a4-c3.md), [A5](aerodinamica/historico-a5-c3.md), [A6](aerodinamica/historico-a6-c3.md) y [A7](aerodinamica/historico-a7-c3.md).

**Copias de entrega de C3-E1:** [electrónica](entrega-c3-e1/electronica-LEEME.md) y [montaje](entrega-c3-e1/montaje-LEEME.md).

## Otros documentos de cada carpeta

- [`cad/README.md`](../cad/README.md): qué hace cada generador y flujo.
- [`data/README.md`](../data/README.md): qué declara cada configuración y de dónde salen los datos.
- [`firmware/README.md`](../firmware/README.md): programas y con qué electrónica vale cada uno.
- [`tests/README.md`](../tests/README.md): qué comprueba cada tipo de prueba y cómo se lanza.
