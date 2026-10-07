# C3-M6 · Caja y depósito desmontables

5 de octubre de 2026. Revisión mecánica de estudio; exterior **400 × 240 × 210 mm**, Huracán Performante **1:18**, cubierta transparente sin marcos.

## Cambios respecto a M5

La caja electrónica se sujeta a la base por cuatro apoyos exteriores y su tapa lleva cuatro tornillos. La bandeja de goteo y la cuna del depósito pasan a ser una sola pieza, con cuatro anclajes exteriores a la base, cuatro columnas de esquina y una campana atornillada. El fondo que recoge derrames no tiene nuevos taladros. Esto describe la geometría nominal; la impermeabilidad de una pieza impresa y el aislamiento de la caja seca necesitan pruebas.

El conjunto húmedo se desplaza 14 mm hacia el centro respecto a M5 para librar el apoyo posterior del suelo. El vaso de referencia se desplaza con él; las conexiones de agua/niebla y transductor siguen por desarrollar. La campana mide 80 × 80 × 10 mm. La caja con sus apoyos ocupa 130 × 122 × 64 mm. Todo permanece bajo la cámara; no se añaden sujeciones sobre el vidrio.

| Entrega | Cantidad / alcance |
| --- | --- |
| Piezas de montaje | 64 STL en mm; una menos que M5 al unir bandeja y cuna. |
| Muestras separadas | Cuatro: general, zócalo, pie de mástil y anclaje de módulo. No forman parte del conjunto. |
| Nuevos pares en M6 | 12 M3×12 avellanados y cuatro M3×16 avellanados, con 16 tuercas M3. |
| Total desde D1 | 113 pares de tornillo/tuerca y cuatro arandelas. Se conservan seis pares internos antiguos C2-M1. |
| Vidrio conservado | Dos laterales 349 × 120 × 3 mm y techo 349 × 231 × 3 mm. Unión y corte finales pendientes. |

Las cabezas de los ocho anclajes de módulos quedan bajo la base. Las tuercas se cargan lateralmente en sus alojamientos antes de instalar cada módulo. Las tapas se atornillan desde arriba con el suelo completo retirado. Las piezas se entregan sin generar G-code ni seleccionar una impresora.

## Acceso y mantenimiento

Antes de acceder a la base: retirar la cubierta, el coche y sus apoyos, desconectar todos los enlaces inferiores de luces/tubos y quitar seis tornillos de suelo a base y cuatro de colector a suelo. El suelo se levanta con puentes, zócalos, extremos y servicios sujetos. No tirar de cables ni tubos; los conectores reales todavía no están definidos.

| Operación | Preparación | Recorrido nominal comprobado |
| --- | --- | --- |
| Abrir caja electrónica | Retirar cuatro tornillos de tapa. | Deslizar la tapa 15 mm hacia el depósito y subir 20 mm. El deslizamiento libra la unión frontal de la base. |
| Abrir depósito | Desconectar enlaces del depósito y retirar cuatro tornillos de campana. | Subir la campana 20 mm; paredes y techo se comprueban por separado conservando su volumen real. |
| Sacar conjunto húmedo | Desconectar agua/niebla/transductor y retirar cuatro tornillos inferiores. Sujetar el vaso. | Subir bandeja, campana y vaso de referencia 120 mm. |
| Sacar caja completa | Desconectar el arnés y retirar cuatro tornillos inferiores; conservar tapa y fusibles sujetos. | Deslizar 15 mm hacia el depósito y subir 75 mm. |
| Extraer fusibles | Abrir caja, soltar sus cables y retirar los dos tornillos internos de bandeja. | Subir la bandeja 75 mm. |

Los recorridos se comprueban contra las piezas y referencias entregadas, en cada estado de desmontaje. No representan una maniobra ensayada con componentes físicos o cableado completo. Las tuercas cautivas nominales y los soportes necesitan comprobarse con la impresora elegida antes del montaje final.

## Vaso y contención

La referencia es un cilindro **Ø50 × 70 mm**. La cuna Ø54 deja 2 mm de holgura radial y el techo de la campana deja 3 mm por encima. Se comprueba que el modelo entra y que contactos nominales limitan desplazamientos mayores; no se aprieta el vidrio ni se afirma que un vaso comercial real quede retenido de forma segura. Su pico, borde, forma, altura y apoyos blandos siguen pendientes de medir. La reserva comercial anterior de 64 × 64 × 75 mm tampoco garantiza el encaje bajo esta campana.

La placa de fondo de 74 × 74 mm, con espesor nominal de 3 mm, permanece sólida en la geometría. Los tornillos de anclaje quedan en orejetas exteriores. La bandeja es una medida de contención prevista; la impresión, juntas, pasamuros, derrames, limpieza y separación eléctrica todavía requieren validación. No hay alimentación húmeda ni niebla habilitada; E6 sigue en su estado seco.

## Visor y archivos

Abrir el [visor M6](../outputs/c3-modulos-20261005/visor-vitrina.html). «Caja y depósito» aísla los módulos inferiores con base transparente. «Mostrar tapas interiores» permite ver u ocultar tapa electrónica y campana con sus tornillos. El resto de vistas conserva el vidrio continuo, la cubierta elevada y las luces/boquillas.

El [paquete M6](../outputs/c3-modulos-20261005/estudio-modulos-c3-m6.zip) incluye las piezas, cuatro muestras, montaje GLB en metros, planos de vidrio conservados, visor sin conexión, guías, fuentes editables y entradas M5/M4/M3/M1/D1. La [lista de piezas y fijaciones](../outputs/c3-modulos-20261005/piezas-y-fijaciones.md) distingue piezas impresas de referencias comerciales.

Comprobaciones digitales: mallas recargadas de los STL entregados, choques entre piezas/componentes, siete pasos de aire, 113 vástagos/asientos/accesos, 16 inserciones nuevas de tuerca y cuatro operaciones de módulos. Se conservan las pruebas de M5 para servicios, extremos, juntas, cubierta, suelo y fusibles. La reproducción desde el ZIP elimina la salida M6 extraída y regenera la geometría usando sólo las entradas incluidas.

## Compatibilidad y trabajo pendiente

M6 sustituye las seis piezas de base, la caja, su tapa y el conjunto bandeja/cuna/campana. Usar el catálogo M6 como conjunto: no montar los módulos M6 sobre una base M5 sin sus taladros. Suelo, puentes con pasos, servicios y vidrio permanecen geométricamente iguales a M5; se conservan como antecedentes sin sobrescribirlos.

El siguiente cierre necesita el vaso real y su transductor, conexiones compactas de niebla/agua, fijación propia de las tiras LED, arnés, pasamuros, alivio de tracción y sellado. Siguen pendientes la unión del vidrio, transporte, materiales de juntas, impresión, apriete, rigidez y aire real. [A8-C3](aerodinamica/README.md) registra cámara, puntas y reserva desde el catálogo M6 y añade un cuaderno de medidas para contrastar futuras pruebas. El cálculo sigue limitado a caja y coche: no incorpora las piezas inferiores M6 ni sus conexiones. Sin compras ni ensayos físicos; fabricación completa aún no liberada.
