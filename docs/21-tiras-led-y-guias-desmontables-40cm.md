# C3-M7 · Tiras LED y guías desmontables

5 de octubre de 2026. Estudio mecánico nominal para el Huracán Performante **1:18**, exterior **400 × 240 × 210 mm** y vidrio continuo sin marcos.

## Mejora

Cuatro retenedores atornillados cubren los bordes de las tiras LED, dejando una abertura central. Cada uno lleva dos tornillos y se desmonta para sustituir la tira sin despegarla del soporte. Los canales mantienen su altura máxima de 95 mm; los nuevos apoyos bajan a 87 mm y encajan en huecos del suelo. No se añaden marcos ni fijaciones sobre el cristal.

Las cinco guías de tubo pasan a tener cuerpo y tapa separados. Cada tapa se fija con un tornillo y una llave frontal que ayuda a colocarla. El conducto mantiene Ø4,3 mm para el tubo nominal Ø4 mm: hay holgura, sin compresión prevista. La guía se retira del mástil para trabajar en banco; después se puede abrir y levantar el tubo, sin desmontar el mástil. La sujeción axial del tubo sigue pendiente.

| Entrega | Cantidad / alcance |
| --- | --- |
| Piezas de montaje | 73 STL en mm: 64 anteriores más cuatro retenedores y cinco tapas. |
| Muestras separadas | Seis: cuatro anteriores, receptor de retenedor LED y cuerpo de guía partida. No pertenecen al conjunto. |
| Herrajes añadidos en M7 | Ocho pares M3×6 avellanados y cinco pares M3×12 avellanados. |
| Total desde D1 | 126 pares nuevos, cuatro arandelas y seis pares internos antiguos C2-M1. |
| Componentes conservados | Vidrio, extremos, mástiles, puentes, módulos inferiores y reservas comerciales M6. |
| Archivos M6 idénticos | 49 piezas conservadas byte a byte; no se sobrescribe la entrega M6. |

## Luces

El retenedor se diseña sobre la reserva anterior de tira **87,5 × 6 × 1,8 mm**. Su abertura central mide **86,5 × 5,2 mm**, con solape nominal de 0,4 mm sobre los bordes y 0,5 mm sobre los extremos. Quedan 0,15 mm entre la cara superior de la tira de referencia y el retenedor; el modelo no aplica presión a los componentes.

Se comprueba que la tira nominal queda contenida, que la reserva óptica central tiene salida libre y que retenedor y tira se pueden retirar por arriba. Esto no confirma la posición de los LED, contactos de soldadura, espesor, altura, refrigeración ni resultado óptico de una tira real. Antes de imprimir el conjunto se debe contrastar el retenedor con la tira elegida. Las conexiones y su alivio de tracción siguen pendientes.

Los receptores de tuerca bajan por debajo del canal. Sus tuercas se cargan con el canal fuera del suelo. No intentar introducirlas atravesando el suelo montado: montar primero la tira y el retenedor en banco y después fijar el canal al suelo con los dos tornillos inferiores M5.

## Boquillas

Las referencias cortas de tubo **4/2 mm** y sus puntas X=45 mm se conservan. Una galga sólida Ø4,2 mm comprueba la sección continua a través de mástil y guía. La tapa limita el escape radial del tubo nominal con 0,15 mm de holgura; no impide que deslice longitudinalmente. Tubo real, dureza, tolerancias, alimentación, curvatura, sujeción axial y sellado requieren desarrollo y ensayo.

Cada guía conserva su tornillo horizontal al mástil. Para abrirla: retirar cubierta y coche, desconectar la alimentación de ese tubo y quitar el tornillo horizontal. La guía sale 10 mm hacia la cámara y se apoya en banco; entonces se retira el tornillo superior de la tapa. Este acceso evita que la guía superior estorbe al destornillador en el mástil central. El modelo permite subir la tapa 15 mm con el tubo nominal todavía colocado, y sacar el tubo 10 mm hacia arriba con la tapa retirada. Sujetar el tubo al desmontar: sus conexiones reales no están modeladas.

## Montaje y mantenimiento

| Operación | Estado previo | Recorrido nominal comprobado |
| --- | --- | --- |
| Retirar canal completo | Suelo en banco, luz desconectada y dos tornillos inferiores retirados. | +20 mm vertical; viajan tira, retenedor y sus herrajes. |
| Abrir retenedor LED | Canal en banco y dos tornillos superiores retirados. | +20 mm vertical; la tira permanece en el canal. |
| Sustituir tira LED | Cables desconectados y retenedor retirado. | +10 mm vertical. |
| Retirar guía completa | Cubierta/coche retirados, tubo desconectado y tornillo horizontal retirado. | +10 mm hacia la cámara; cuerpo, tapa y herrajes superiores viajan juntos. |
| Abrir guía | Guía en banco y tornillo de tapa retirado. | +15 mm vertical; conserva el tubo nominal en el cuerpo. |
| Sacar tubo | Guía en banco, tapa retirada y alimentación desconectada. | +10 mm vertical. |

El suelo sigue saliendo como conjunto con extremos, luces y mástiles, tras desconectar enlaces inferiores y retirar los seis tornillos de suelo a base y cuatro de colector. Los módulos M6 conservan sus recorridos: caja/tapa deslizan 15 mm antes de elevarse, y el depósito sale verticalmente. La geometría de retirada se comprueba con envolventes continuas; las cavidades se particionan conservando su volumen para no rellenarlas artificialmente.

## Visor y paquete

El [visor M7](../outputs/c3-retencion-20261005/visor-vitrina.html) añade «Tiras y guías». «Mostrar sujeciones» permite ocultar retenedores y tapas con sus herrajes para inspeccionar los alojamientos. Se conservan las vistas del vidrio, servicios y módulos inferiores. Las casillas ocultan elementos para inspección; no representan una simulación de desmontaje físico.

El [paquete M7](../outputs/c3-retencion-20261005/estudio-retencion-c3-m7.zip) contiene 73 piezas, seis muestras, montaje GLB en metros, visor sin conexión, planos nominales de vidrio, guías y fuentes editables. Incluye las entradas M6/M5/M4/M3/M1/D1 para regenerar sin archivos externos de geometría. Ver [lista de piezas y fijaciones](../outputs/c3-retencion-20261005/piezas-y-fijaciones.md) e [instrucciones de regeneración](../cad/README.md).

Comprobaciones: sólidos de los STL recargados, choques, coche, siete pasos de aire, 126 vástagos/asientos/accesos, 13 inserciones nuevas, cuatro tiras contenidas, cinco guías partidas y 18 operaciones locales. Se conservan las pruebas de cubierta, suelo, extremos, juntas, servicios y módulos. La reproducción desde ZIP elimina la salida M7 extraída y contrasta catálogo, 79 STL y GLB tras regenerar.

## Compatibilidad y siguiente cierre

M7 sustituye las seis piezas de suelo, cuatro canales y cinco cuerpos de guía; añade nueve piezas. Usar suelo, canales, retenedores y guías M7 juntos. Mantiene las bases y módulos M6, los puentes con pasos M5 y el vidrio M3; no mezclar la nueva retención LED con suelos anteriores sin sus huecos.

Pendientes: tira real y temperatura, retención axial y alimentación completa de tubos, arnés compacto, conectores/pasamuros, alivio de tracción, vaso/transductor, sellado, vidrio, impresión y resistencia. Los estudios de aerodinámica siguen siendo independientes de este incremento. E6 se conserva seco, sin niebla habilitada. No hay compras, G-code ni pruebas físicas; fabricación no liberada.
