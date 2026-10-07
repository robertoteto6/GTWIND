# GTWIND · Versiones, nomenclatura y compatibilidad

## Referencia vigente

La **vitrina compacta C3-M12 / N4** continúa M11: 400 × 240 × 210 mm, entrada de aire trasera Ø4 × 30 mm y cuatro boquillas con colas candidatas. Conserva 91 STL de M11, cinco salidas simultáneas, seis tubos y doce rutas eléctricas; 97 STL y 155 pares M3. Geometría, galgas, pasos internos y mantenimiento en estados declarados comprobados. Nivel de agua, salpicaduras, sellado, condensado, flexión y ensayos reales pendientes. [Guía M12](30-entrada-aire-y-boquillas-c3.md). La entrega E1/M11 se conserva como fuente eléctrica y mecánica anterior.

La electrónica vigente **C3-E1** usa Nano ESP32 definitivo y ESP32-S3 N16R8 de banco externo, una fuente de 12 V y lógica de 3,3 V. Dos esquemas y placa ruteada pasan ERC/DRC nativos; los dos perfiles compilan con niebla OFF y radios sin iniciar. **C2-E6** y **C3-M10** son antecedentes conservados, con sus paquetes y huellas; no deben mezclarse sus asignaciones eléctricas de 5 V/Uno con C3-E1.

El antecedente **C3-R1** estudia nueve recorridos curvos sobre M8 sin cambiar piezas. Cuatro candidatos LED quedan nominalmente libres; cinco candidatos de tubo tienen interferencias. No sustituye M8 ni cierra el arnés o sus conexiones. Consulta la [guía de recorridos](23-recorridos-cables-y-tubos-c3.md).

## Cómo leer los códigos

**C3-N4** identifica el desarrollo CAD de las propuestas N3, integrado como **C3-M12**. Sus registros y cálculos con entrada de 30 mm son independientes de N3. [Guía N4/M12](30-entrada-aire-y-boquillas-c3.md).

**C3-N3** continúa el estudio de niebla sobre M11: propone colas equilibradas y entrada de aire, compara pérdidas sintéticas y prepara nueve ensayos. No modifica STL ni simula aerosol. [Guía N3](29-niebla-y-equilibrado-c3.md).

**C3-N1** identifica el estudio de alimentación/reparto de niebla sobre M9: es una rama de cálculo, sin revisión de STL. El usuario confirma cinco boquillas simultáneas y desarrollo solo digital. [Guía N1](25-reparto-de-niebla-c3.md).

**C3-N2** desarrolla un módulo candidato de conexiones desmontables: diez STL con seis cartuchos de brida y cinco pares M3. Se comprueba espacio en M9 retirando distribuidor y tubos anteriores; su integración con anclajes y rutas anchas se entrega en M10. Se conserva como antecedente independiente; ventilación y sellado pendientes. [Guía N2](26-conexiones-desmontables-c3.md).

| Código | Significado en este proyecto | Estado y relación |
| --- | --- | --- |
| **B0** | Banco de pruebas inicial | Histórico; sirve como referencia para ensayos y costes. |
| **C1** | Concepto compacto y pruebas iniciales | Histórico; no es la vitrina compacta actual. |
| **C2** | Generación anterior de vitrina completa, de unos 66 cm | Antecedente mecánico sustituido por C3; varias decisiones eléctricas siguen como referencia. |
| **C3** | Generación compacta de la vitrina completa | Objetivo actual, con exterior de 400 × 240 × 210 mm. |
| **D1 / D2** | Revisiones mecánicas base y cambios de piezas dentro de C2 o C3, según el documento | No indican electrónica. C3-D1 es la base dimensional; su montaje evolucionó en C3-M1–M12. |
| **C2-E1–E6 / C3-E1** | Revisiones eléctricas, con numeración local por familia | C3-E1 es la referencia vigente ESP32-S3; E6 se conserva como antecedente AVR. |
| **M1, M2…** | Incrementos mecánicos | El contexto importa: C2-M1 actualiza la caja de control; C3-M1–M12 revisan el montaje de la vitrina compacta. |
| **A1–A8** | Estudios de aerodinámica y simulación | A8 registra cámara, salidas y reserva de M6 y conserva pruebas con medidas y antecedentes M5. Cada cálculo declara su geometría; no incluye automáticamente las piezas nuevas ni sustituye ensayos físicos. |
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
| **C3-M9** | Distribuidor y salida lateral; pasos y boquillas revisados, diez recorridos libres. | Antecedente de M10; conservar sus paquetes y registros. |
| **C3-M10** | Integra N2 con cuna, marco, seis tubos anchos y cinco boquillas rígidas. | Antecedente conservado de M11; niebla y vidrio se preservan. |
| **C3-M11** | Nano desmontable, quinta rama protegida, registros y doce rutas eléctricas. | Fuente conservada de M12 y entrega eléctrica C3-E1. |
| **C3-M12 / N4** | Entrada trasera y colas de boquilla candidatas integradas. | Vigente con C3-E1; nivel de agua, salpicaduras, sellado, condensado y ensayos pendientes. |

Para reconstruir el montaje vigente, usa las referencias y paquetes indicados en la guía M12/N4 y la entrega eléctrica C3-E1/M11. No combines suelos, paneles, cortes ni paquetes M1/M2/M3 por el mero hecho de compartir las dimensiones exteriores.

## Qué significan las etiquetas de entrega

- Una fecha como `20261004` indica cuándo se preparó el paquete; no sustituye el código de revisión.
- Un `README` o documento con número de versión propio identifica la revisión editorial de ese documento, no una versión de hardware.
- Un paquete con sufijo como `c3-m4` contiene una entrega de esa revisión. Puede depender de archivos de base que se enlazan en su guía; no implica que sea un conjunto liberado para fabricar.

## Documentos principales

- [Resumen y estado del proyecto](../README.md).
- [Base dimensional C3-D1](14-vitrina-40cm.md).
- [Entrada y boquillas C3-M12/N4](30-entrada-aire-y-boquillas-c3.md).
- [Electrónica y montaje C3-E1/M11](28-electronica-compacta-c3.md).
- [Niebla, equilibrio y arranque C3-N3](29-niebla-y-equilibrado-c3.md).
- [Antecedente mecánico C3-M10](27-integracion-conexiones-c3.md).
- [Antecedente mecánico C3-M9](24-distribuidor-y-boquillas-c3.md).
- [Reparto de niebla C3-N1](25-reparto-de-niebla-c3.md).
- [Conexiones desmontables candidatas C3-N2](26-conexiones-desmontables-c3.md).
- [Antecedente C3-M8](22-organizacion-interior-vitrina-40cm.md).
- [Recorridos de cables y tubos C3-R1](23-recorridos-cables-y-tubos-c3.md).
- [Retención C3-M7](21-tiras-led-y-guias-desmontables-40cm.md).
- [Módulos C3-M6](20-caja-y-deposito-vitrina-40cm.md).
- [Servicios C3-M5](19-luces-boquillas-y-pasos-40cm.md).
- [Extremos C3-M4](18-extremos-y-juntas-vitrina-40cm.md).
- [Caja de control C2-M1](13-caja-desmontable-c2.md).
- [Electrónica C2-E6](12-placa-arnes-y-fallos-c2.md).
- [Aerodinámica y pruebas del proyecto A8-C3](aerodinamica/README.md).
