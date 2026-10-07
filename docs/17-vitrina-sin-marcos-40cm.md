# C3-M3 · Vitrina sin marcos en el cristal

4 de octubre de 2026. C3-M3 define el concepto sin marcos que continúa la revisión actual [C3-M4](18-extremos-y-juntas-vitrina-40cm.md). Se mantiene el exterior **400 × 240 × 210 mm** y el coche a escala 1:18; se eliminan los postes laterales, carriles superiores y bridas del techo. La propuesta combina base negra, vidrio continuo y luz baja. La guía M4 incorpora cambios posteriores en extremos y suelo. **Propuesta digital; unión del vidrio, juntas y pruebas físicas pendientes.**

[Visor sin marcos](../outputs/c3-minimal-20261004/visor-vitrina.html) · [Paquete de estudio](../outputs/c3-minimal-20261004/estudio-minimal-c3-m3.zip) · [Cortes de panel](../outputs/c3-minimal-20261004/paneles-c3-m3.svg) · [Comprobación](../outputs/c3-minimal-20261004/verificacion-montaje.json).

![Nuevo aspecto](../outputs/c3-minimal-20261004/vista-minimal.png)

## Aspecto y construcción

Los dos laterales y el techo forman una **cubierta transparente en U**, mediante dos uniones a canto. No hay postes, marcos ni herrajes sobre el vidrio. Los cuatro canales de luz bajan desde Z=195–200 hasta Z=90–95 mm, junto al suelo. El acabado negro de piezas y tornillería es candidato visual; las referencias comerciales de acabado siguen pendientes.

Los extremos de 25 mm conservan sus plenums de entrada y salida de aire. Son los dos bloques técnicos opacos de los extremos, separados de las caras transparentes. Su fijación definitiva aún no está resuelta; esta revisión se centra en despejar el cristal.

La cubierta entra **3 mm en la base**. Seis zócalos impresos quedan entre Z=82,5 y 90 mm; su parte superior está a ras del suelo. Cada zócalo tiene dos fijaciones ocultas M3×8 hacia una tuerca lateral. Las ranuras de 3,8 mm guían los paneles de 3 mm, y su fondo está en Z=87. Los zócalos se interrumpen 6 mm en las juntas del suelo; la ranura continúa en el suelo, conservando puentes inferiores de material entre sus módulos.

La cubierta tiene **apoyo por peso propio y guiado lateral**, sin cierre que impida levantarla. Esto permite retirarla sin herrajes visibles, pero no demuestra retención para transporte. No levantar la vitrina por la cubierta. Un cierre de transporte, si se requiere, deberá resolverse dentro de la base.

## Paneles y unión transparente

| Panel M3 | Cantidad | Corte nominal mm | Espesor nominal |
| --- | ---: | --- | ---: |
| Lateral | 2 | 349 × 120 | 3 mm |
| Techo | 1 | 349 × 231 | 3 mm |

Los laterales van de Z=87 a 207; el techo de Z=207 a 210. Su cubierta exterior ocupa X=25,5–374,5 y Y=4,5–235,5. **No reutilizar los cortes D1/M1/M2**: cambian altura de laterales y ancho de techo. El [DXF](../outputs/c3-minimal-20261004/paneles-c3-m3.dxf) contiene tres contornos cerrados en mm, sin compensación de corte.

Las uniones se representan como contacto nominal entre cantos, sin capa de adhesivo ni cálculo de resistencia. Henkel describe [LOCTITE AA 349](https://next.henkel-adhesives.com/us/en/products/industrial-adhesives/central-pdp.html/loctite-aa-349/BP000000153570.html) como adhesivo transparente de curado UV para vidrio con vidrio. DELO ofrece [PHOTOBOND para unión de vidrio](https://www.delo-adhesives.com/products/adhesives/detail/delo-photobond) con opciones ópticamente transparentes. Estas fuentes confirman una vía de fabricación; **no validan esta cubierta ni seleccionan todavía un adhesivo**. Confirmar con la cristalería tipo/espesor del vidrio, preparación de canto, espesor de junta y proceso antes de encargar los cortes finales.

El cupón general y un **cupón de zócalo separado** permiten estudiar ranura, entrada de tuerca y asiento en la futura impresora. El labio inferior de tuerca tiene 0,5 mm; impresión y resistencia pendientes. Hay 69 STL de montaje y dos muestras externas. El vidrio y los herrajes son referencias comerciales que no se imprimen.

| Tornillo nominal | Cantidad total nueva desde D1 | Uso |
| --- | ---: | --- |
| M3×8 avellanado | 12 | Zócalos al suelo |
| M3×10 avellanado | 18 | Estructura inferior M1 |
| M3×12 avellanado | 20 | Estructura inferior M1 |
| M3×16 avellanado | 4 | Colector |
| M3×35 cilíndrico | 4 | Ventilador |

Total: 58 tuercas y cuatro arandelas nuevas, más los seis pares internos de la caja C2-M1. Las 24 fijaciones superiores M2 se eliminan. La base inferior M1 se conserva; usar los suelos, zócalos y paneles M3 juntos.

## Acceso y comprobaciones

La cubierta completa puede subir **130 mm** sin choques en el modelo. Los tres paneles se trasladan juntos, suponiendo que las uniones estén curadas y sean aptas; la prueba no demuestra esa rigidez. El control «Levantar cubierta» del visor muestra una elevación de 30 mm para ver el apoyo oculto.

Para retirar el suelo, sacar la cubierta, coche y apoyos; retirar luces, boquillas y extremos y desconectar tubos/cables. Soltar los seis tornillos de suelo a base y los cuatro de colector a suelo. Mantener los diez de puentes y los doce de zócalos. Suelo, puentes y zócalos suben como conjunto 60 mm. Para fusibles, quitar también la tapa seca, desconectar su cableado y retirar los dos tornillos de bandeja; bandeja y cuatro reservas de portafusible tienen un recorrido libre de 75 mm.

Las comprobaciones verifican 69 mallas cerradas de un solo sólido, piezas de máximo 180 mm por eje y envolvente exterior. No hay solapes superiores a 0,02 mm³ entre las piezas y reservas evaluadas; los siete pasos de aire sondeados siguen libres. Se prueban 58 vástagos/asientos/accesos, doce inserciones continuas de tuerca, guiado lateral/inferior del vidrio y los barridos completos indicados. Las zonas donde estaban los marcos, por encima de la luz baja, quedan libres de piezas opacas.

El visor no contiene marcos ocultos por una opción: **han desaparecido de la geometría**. El bloque de reserva del coche se muestra opcionalmente; no se ha añadido una carrocería ficticia. Las funciones de elevación y reserva cambian la imagen WebGL y vuelven al estado inicial. Se comprueban las cuatro vistas, ausencia de red/errores y anchuras de 390, 768 y 1360 px.

## Sección de aire actualizada

Entre cristales queda una cámara visible de **349 × 225 × 117 mm** por encima del suelo. El paso nominal de entrada conserva **208 × 110 mm**. La [ficha de secciones y caudales](../outputs/c3-minimal-20261004/secciones-y-caudales.json) distingue ambas magnitudes y deriva la sección visible de los paneles entregados.

Para una media ideal de 0,30 m/s entre cristales, el balance Q=A·v exige **28,43 m³/h**; la media ideal correspondiente en el paso nominal de entrada sería 0,345 m/s. Son balances geométricos, sin pérdidas, fugas, rejilla, reparto de velocidad ni CFD. El calculador A3 conserva la sección nominal anterior: sus velocidades no describen automáticamente esta nueva cámara. La uniformidad, el humo real y las juntas de los extremos deben volver a comprobarse.

Quedan unión del vidrio, rigidez, sellado, cierre de transporte, fijaciones de extremos/luces/boquillas, depósito, caja seca y arnés compacto. E6 sigue seco y sin cambios. No se entrega laminado, G-code ni fabricación completa liberada.
