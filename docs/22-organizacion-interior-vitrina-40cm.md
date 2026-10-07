# GTWIND · C3-M8: organización interior bajo el suelo

5 de octubre de 2026. Referencia mecánica vigente: **400 × 240 × 210 mm**, largo × ancho × alto, Huracán Performante **1:18**, vidrio sin marcos. Continúa [M7](21-tiras-led-y-guias-desmontables-40cm.md) con tres peines partidos desmontables bajo el suelo. La electrónica E6 continúa seca; este avance corresponde al montaje mecánico.

[Visor M8](../outputs/c3-organizacion-20261005/visor-vitrina.html) · [Plano de organización](../outputs/c3-organizacion-20261005/organizacion-interior.svg) · [Paquete M8](../outputs/c3-organizacion-20261005/estudio-organizacion-c3-m8.zip).

## Qué incorpora

Dos peines para cuatro reservas de mazo cada uno y un peine para cinco tubos. Cada peine tiene cuerpo, tapa, dos anclajes al suelo y dos tornillos de tapa. Son reservas locales para ordenar elementos dentro del peine: todavía no representan cables desde la electrónica, conexiones a boquillas o recorridos con sus radios de curvatura.

| Peine | Referencias del plano | Paso / reserva nominal | Eje de paso | Centro local Z |
| --- | --- | --- | --- | ---: |
| Cables frontal | C-F1–4 | Ø3 / Ø2,4 mm | X, 32 mm de longitud local | 76 mm |
| Cables trasero | C-R1–4 | Ø3 / Ø2,4 mm | X, 32 mm de longitud local | 76 mm |
| Tubos | T1–5 | Ø4,6 / Ø4 exterior y Ø2 interior | Y, 36 mm de longitud local | 66 mm |

Holgura radial nominal: **0,3 mm**. Las tapas contienen la salida radial de las reservas; no aprietan ni proporcionan retención axial validada. Los números son identificadores de posición, sin asignar señales eléctricas ni destinos de tubo.

Los peines de cable comienzan en Z=71, a 1 mm nominal sobre la tapa de la caja. El de tubos deja 2 mm nominales respecto a la campana y la caja. Se sujetan al suelo y a su puente central, sin taladrar el fondo de goteo. Su forma y posición se verifican con las piezas M7 exportadas; impresiones, cables y tubos reales pueden exigir ajustes.

![Peines abiertos, reservas locales de cable en naranja y tubo en azul](../outputs/c3-organizacion-20261005/vista-peines-abiertos.png)

## Montaje y mantenimiento en banco

1. Cargar primero las tuercas de los apoyos ocultos del vidrio, antes de instalar los peines. Las entradas laterales de esos apoyos comparten espacio de preparación con los peines de cable.
2. Preparar cada peine suelto, con tapa fuera y sin cables/tubos: insertar sus cuatro tuercas por las entradas laterales. El catálogo registra los 12 recorridos nominales.
3. Montar las reservas en su cuerpo y cerrar la tapa con dos M3×10 avellanados. La holgura deja el elemento libre axialmente; no apretar el cable o tubo como si fuese una abrazadera.
4. Con el suelo fuera de la base y sobre la mesa, fijar los peines de cable mediante cuatro M3×16 avellanados. El peine de tubos usa dos M3×25 desde la cara superior, atravesando suelo y puente central. Retirar antes el mástil central y sus tubos: uno de los anclajes queda bajo su pie.
5. Para mantenimiento, retirar la cubierta y el suelo completo según las guías previas, desconectando todos los enlaces reales. Quitar los dos tornillos de anclaje del peine y separarlo 20 mm hacia abajo con el suelo en banco. Las tuercas de anclaje quedan en el peine.
6. **Abrir la tapa únicamente con el peine retirado del suelo y en banco.** Quitar los dos M3×10 y elevar la tapa 15 mm. Las reservas nominales pueden permanecer colocadas. Con tapa fuera, las reservas salen 10 mm hacia arriba; sus enlaces reales deben estar desconectados.

El barrido hacia abajo de un peine no se presenta como operación con la caja/depósito todavía debajo: esa prueba se realiza con el suelo ya separado de la base. Tampoco se afirma acceso vertical a los tornillos de tapa con el peine aún sujeto al suelo, que cubre su aproximación.

## Archivos y comprobación digital

**79 STL de montaje, siete muestras separadas y un GLB.** Seis piezas nuevas —tres cuerpos y tres tapas—; seis suelos y un puente central reciben los taladros nuevos. **66 piezas M7** se conservan byte a byte, incluidos los módulos inferiores, luces y guías. Las fuentes M7/M6/M5/M4/M3/M1/D1 permanecen en el paquete; los paquetes anteriores se conservan.

M8 añade cuatro pares M3×16, dos M3×25 y seis M3×10. Total desde D1: **138 tornillos y 138 tuercas**, cuatro arandelas y seis pares internos antiguos C2-M1, contados aparte. Las referencias de vidrio, componentes, cable, tubo y herraje no se imprimen.

La muestra nueva `cupon_peine_tubos.stl` es el cuerpo completo real del peine de tubos, normalizado para impresión, con pasos, pies y alojamientos. Está fuera del montaje y todavía no se ha ensayado. Para comprobar el ajuste cerrado necesita su tapa y herrajes complementarios.

Verificación sobre STL recargados: sólidos cerrados de una pieza, envolvente de impresión de hasta 180 mm por eje, solapes nominales, siete ventanas de aire, vástagos/asientos/accesos de las 138 fijaciones, 12 inserciones nuevas, 13 galgas y 19 operaciones locales —tres retiradas, tres aperturas y 13 extracciones de reserva—. Los barridos de tapas se particionan conservando volumen para no rellenar artificialmente pasos y rebajes. Se mantienen las comprobaciones anteriores de suelo, cubierta, fusibles, extremos, servicios, módulos y retención.

El visor permite elegir **«Cables y tubos»** y ocultar **«Mostrar tapas de peines»**. Ese control muestra el alojamiento, no simula una operación de mantenimiento físico. El plano identifica 13 posiciones y nueve pasos existentes del suelo; no traza conexiones completas. Comprobación del visor: ocho vistas, controles visibles, imágenes WebGL, anchos de 390/768/1360 píxeles y funcionamiento local sin solicitudes de red.

El paquete se comprueba por CRC/SHA-256 y se reconstruye en una carpeta temporal eliminando primero su salida M8: catálogo y **87 archivos 3D** —86 STL y GLB— deben coincidir byte a byte. Requiere un entorno CAD compatible, no incluido en el ZIP.

## Próximo avance

**Continuación realizada el 6 de octubre:** [C3-R1](23-recorridos-cables-y-tubos-c3.md) comprueba nueve candidatos curvos sobre M8 conservado. Cuatro rutas LED nominalmente libres; cinco de tubo con interferencias. Define asignación provisional y requisitos de distribuidor, conectores y mantenimiento, manteniendo las medidas reales y conexiones completas como pendientes.

Definir mazos, cables, tubos, conectores, pasamuros y radios de curvatura con dimensiones reales; asignar cada canal a su función y verificar recorridos completos y desconexión. Después, comprobar alivio de tracción, separación de humedad y ensayo impreso. Siguen pendientes vaso/transductor, LED reales y temperatura, unión del vidrio, juntas, rigidez, estanqueidad y comportamiento de aire/niebla. Los estudios aerodinámicos llevan su propia geometría declarada. Sin compras, fabricación liberada, G-code ni pruebas físicas.
