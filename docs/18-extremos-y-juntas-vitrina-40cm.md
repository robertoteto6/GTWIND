# C3-M4 · Extremos sujetos y alojamientos de juntas

4 de octubre de 2026. Continuación mecánica de la cubierta sin marcos C3-M3.
Exterior **400 × 240 × 210 mm**, coche Lamborghini Huracán Performante **1:18**.

Esta es la **revisión mecánica vigente**. Para interpretar códigos y saber qué archivos de revisiones anteriores son compatibles, consulta [Versiones, nomenclatura y compatibilidad](00-versiones-y-nomenclatura.md). La electrónica C2-E6 y la caja de control C2-M1 requieren validación específica en este montaje.

El vidrio conserva los tres paneles de M3, sin postes ni bridas superiores. Los dos extremos negros que conducen el aire quedan unidos al suelo, sus tapas se atornillan y la rejilla posterior se puede desmontar. La revisión prepara alojamientos para juntas junto al cristal; aún no demuestra estanqueidad ni resistencia de la cubierta.

Abrir el [visor M4](../outputs/c3-extremos-20261004/visor-vitrina.html), consultar [piezas y fijaciones](../outputs/c3-extremos-20261004/piezas-y-fijaciones.md) o descargar el [paquete completo](../outputs/c3-extremos-20261004/estudio-extremos-c3-m4.zip).

## Cambios del montaje

| Elemento | Solución nominal M4 |
| --- | --- |
| Entrada superior | Dos plenums impresos; cada uno integra pared frontal, pared lateral y medio enderezador. Sustituyen seis piezas M3 por dos. |
| Entrada y salida al suelo | Ocho M3×12 avellanados, dos por mitad. Se aprietan desde el reverso del suelo, antes de instalarlo en la base. Tuercas introducidas por los laterales exteriores de los extremos. |
| Cuatro tapas superiores | Ocho M3×20 avellanados. Tuercas cargadas por la cara frontal o posterior del extremo, con la tapa retirada. Prolongaciones de las tapas cubren las ocho entradas, sin aumentar la envolvente. |
| Rejilla posterior | Cuatro M3×12 avellanados y receptores unidos a las paredes de salida. Tuercas cargadas desde el interior del plenum, antes de colocar la rejilla. |
| Encuentros con el vidrio | Dos alojamientos en U, rebajados 0,5 mm en los extremos. Referencias flexibles representadas en estado instalado. |

**65 STL de montaje**, más los dos cupones conservados fuera del montaje. **78 pares nuevos de tornillo y tuerca desde D1**, cuatro arandelas; además permanecen los seis pares internos antiguos de la caja C2-M1. El incremento M4 suma veinte pares: doce M3×12 y ocho M3×20. Taladro de paso 3,6 mm y cavidad AF 5,9 × 2,6 mm; geometrías de herraje lisas, sin rosca simulada ni par de apriete definido.

Las cabezas superiores están en los extremos técnicos; las inferiores se alojan en el reverso del suelo. Los zócalos laterales siguen enterrados a Z≤90 mm. Ninguna fijación atraviesa los cristales. Las piezas de luces y boquillas aún requieren sujeciones.

## Vidrio y juntas

Dos laterales **349 × 120 × 3 mm**, techo **349 × 231 × 3 mm**, sin cambio respecto a M3. Son cotas nominales: no encargar el corte antes de confirmar el vidrio, cantos, tolerancias y proceso de unión transparente con la cristalería. Los paneles aparecen en el GLB como referencias comerciales, no como STL para imprimir.

Hay 0,5 mm entre cada canto extremo del cristal y el plenum. Una tira de 3 mm de ancho ocupa el rebaje de 0,5 mm y esa separación de 0,5 mm: **1 mm instalado**. El dato de espesor libre 1,2 mm y su compresión calculada del 16,7 % son hipótesis geométricas para estudiar el ajuste; no especifican todavía un producto, dureza, fuerza de cierre ni espesor de adhesivo. La referencia CAD ya está comprimida y no simula deformación ni rozamiento al levantar el vidrio.

Las patas de las juntas van de Z=90 a Z=207; la tira del techo ocupa Z=207–210. Sus esquinas, el tramo del vidrio enterrado Z=87–90, los encuentros con la base y las juntas de las piezas impresas siguen pendientes de resolver. Estas dos U no hacen estanco el conjunto por sí solas. Las prolongaciones de las tapas tienen holgura de montaje de 0,2 mm: cubren las entradas de tuerca, pero sus encuentros aún requieren sellado. La continuidad entre tapa y pared requiere una instalación que permita separar esos elementos o renovar la junta; no se ha validado su reutilización.

La cubierta sigue apoyada por peso y guiada por ranuras. Su unión adhesiva, rigidez, manipulación y transporte no están validados; no hay cierre vertical positivo.

## Secuencia de montaje propuesta

1. Calibrar taladros, alojamiento de tuerca y ranura con los dos cupones, cuando exista impresora y herraje. Revisar el laminado y la orientación de cada pieza; no hay G-code preparado.
2. Montar base, conductos y extractor según M1. Ensamblar las seis placas del suelo con los cuatro puentes y los seis zócalos ocultos M3.
3. Cargar las ocho tuercas de los extremos desde sus caras laterales. Presentar los plenums sobre el suelo y fijarlos con ocho M3×12 desde abajo, con el conjunto fuera de la base.
4. Cargar las cuatro tuercas de rejilla desde el interior, colocar rejilla y cuatro M3×12. Cargar las ocho tuercas de tapas por las caras frontal/posterior y colocar tapas con ocho M3×20.
5. Instalar el conjunto suelo/extremos en la base, con los seis tornillos de suelo a base y cuatro de colector a suelo. Preparar luces, boquillas, tubos y cables antes de cerrar; sus retenciones y el arnés compacto continúan pendientes.
6. Instalar las juntas tras seleccionar material y adhesivo y comprobar su ajuste real. Colocar la cubierta únicamente después de validar sus uniones transparentes. Medir fugas, asiento y esfuerzo de retirada antes de ensayar el flujo.

## Acceso para mantenimiento

Para el coche, se propone elevar la cubierta completa; su barrido nominal de **130 mm** queda libre incluso con las juntas en su posición instalada. Es una comprobación de geometría, no de fuerza, seguridad de agarre o resistencia de la unión.

Para acceder a la electrónica: retirar cubierta, coche/apoyos, luces y boquillas; desconectar tubos y cables. Soltar los seis tornillos de suelo a base y los cuatro de colector a suelo. **Conservar los tornillos de puentes, zócalos, extremos, tapas y rejilla** y levantar el suelo con los extremos sujetos. El barrido de 60 mm permite levantarlo de su asiento y acceder; para separarlo completamente habrá que manejar el conjunto y desconectar todos sus enlaces reales. Los anclajes por debajo se alcanzan en banco.

Para desmontar tapas: quitar cubierta, despegar o separar la junta en la unión tapa/pared y retirar sus tornillos. El desplazamiento nominal de 20 mm hacia arriba está comprobado con la junta retirada. Para la rejilla, retirar cubierta y cuatro tornillos; hay recorrido nominal de 15 mm hacia la cámara. La bandeja de fusibles conserva extracción de 75 mm tras retirar suelo completo y tapa de caja seca, soltar cables y quitar sus dos tornillos antiguos.

## Verificación digital y límites

El [informe geométrico](../outputs/c3-extremos-20261004/verificacion-digital.json) comprueba 65 sólidos cerrados de una pieza, envolventes de impresión ≤180 mm por eje, exterior, referencias comerciales, 639 pares candidatos a intersección y siete ventanas del recorrido del aire. No se detectaron solapes positivos mayores de 0,02 mm³ fuera de las penetraciones nominales de rosca excluidas.

El [informe de montaje](../outputs/c3-extremos-20261004/verificacion-montaje.json) comprueba los 78 vástagos, apoyos de cabeza y tuerca, acceso recto de herramienta según desmontaje, conexión de extremos al suelo, veinte inserciones continuas de tuercas nuevas y doce de zócalos. Comprueba los barridos de cubierta, suelo/extremos, tapas, rejilla y bandeja. Los alojamientos de las juntas tienen respaldo impreso y la zona del vidrio permanece libre de marcos.

Los refuerzos de la rejilla ensanchan sus bordes: sus once ranuras nominales pasan de 120 a 112 mm de ancho y conservan 6 mm de alto. Área abierta de ranuras **7.392 mm²**, frente a 7.920 mm² de M3, un 6,67 % menos. No es una estimación de pérdida de carga ni de rendimiento instalado. La sección visible sigue siendo 225 × 117 mm: 0,30 m/s requiere un caudal ideal de 28,43 m³/h.

El trabajo A4 de simulación se conserva independiente. Este incremento mecánico no ha calculado el flujo sobre los nuevos refuerzos o juntas, ni valida uniformidad, trazas de humo o pérdidas. Faltan ensayos de vidrio, impresión, fijaciones, juntas y funcionamiento; firmware E6 seco conservado.

## Siguiente avance

Diseñar la retención desmontable de luces y boquillas y sus pasos de cable/tubo bajo el suelo; después adaptar el arnés compacto. En paralelo al primer montaje real habrá que cerrar el proceso de unión del vidrio y el material de junta. La fabricación completa continúa pendiente.
