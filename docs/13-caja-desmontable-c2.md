# C2-M1 · Caja con bandeja desmontable

**Estado de compatibilidad:** esta caja de control C2-M1 es una pieza separada de la vitrina compacta [C3-M4](18-extremos-y-juntas-vitrina-40cm.md). El diseño C3 la reutiliza sin escalar y la traslada 87 mm, pero las coordenadas, arnés, accesos y flujo de C2 no quedan validados para C3. Consulta la [nomenclatura y compatibilidad](00-versiones-y-nomenclatura.md).
4 de octubre de 2026. Continúa la mecánica C2-D2 y el circuito C2-E6. El avance convierte las reservas de placa y fusibles en una propuesta con apoyos, tornillería y bandeja extraíble. **Es diseño digital: no hay impresión, montaje ni pruebas de carga, temperatura o estanqueidad.**

El [kit M1](../outputs/c2-sujeciones-20261004/kit-sujeciones-c2-m1.zip) incluye tres STL, fuentes editables, datos, comprobaciones y un [visor local de la caja](../outputs/c2-sujeciones-20261004/visor-caja.html). Completa los kits D1/E6 de C2; no contiene todas las piezas de la vitrina. La lista eléctrica y el programa seco E6 son las últimas propuestas de esa rama; no se han modificado ni trazado pistas y aún no están adaptados a C3.

![Caja instalada y bandeja levantada](../outputs/c2-sujeciones-20261004/vista-caja.png)

## Piezas y compatibilidad

| Archivo | Función | Cantidad |
| --- | --- | ---: |
| [caja_control_seca-m1.stl](../outputs/c2-sujeciones-20261004/3d/caja_control_seca-m1.stl) | Sustituye la caja E6/D1; añade cuatro apoyos PCB, dos repisas de bandeja y dos ojales de guía | 1 |
| [bandeja_fusibles-m1.stl](../outputs/c2-sujeciones-20261004/3d/bandeja_fusibles-m1.stl) | Bandeja nueva de 94,5 × 68 × 3 mm con fijación desmontable y ranuras para correas | 1 |
| [cupon_sujeciones-m1.stl](../outputs/c2-sujeciones-20261004/3d/cupon_sujeciones-m1.stl) | Probeta de cavidad de tuerca, paso de tornillo y correa; no va en la vitrina | 1 de calibración |

La caja mantiene la envolvente 113 × 122 × 63 mm y el paso de servicio Ø14,3 mm de E6. Se conservan los dos suelos alternativos E6 para las luces, la tapa de caja y el resto del conjunto D1. No montar ambas cajas. La bandeja aumenta el montaje de **111 a 112 piezas impresas**, más el cupón opcional fuera del conjunto. Los 72 STL originales D1 y las fuentes E6 permanecen iguales.

Los STL están en milímetros, apoyados en Z=0 para el estudio de impresión, con mallas cerradas de un sólido y menos de 180 mm por eje. [Catálogo y transformaciones](../outputs/c2-sujeciones-20261004/catalogo-sujeciones.json). GLB en metros. No hay laminado ni G-code, y los puentes de cavidades/ojales requieren revisar el perfil de impresión.

## Placa y bandeja

La placa E6 sigue en `(211,10,13)` mm y mide 85 × 30 × 1,6 mm. Sus cuatro agujeros se apoyan en bloques integrados en la caja, de 8 × 8 mm y 6 mm de altura sobre el fondo interior. Los centros son `(214,13)`, `(214,37)`, `(288,13)` y `(288,37)`. Las tuercas se introducen lateralmente antes de colocar la placa. Estos agujeros corresponden a la placa propia E6; no se atribuyen a Arduino Uno ni al driver Grove.

La bandeja se coloca en `(208,5;42;40)` mm. Descansa en dos repisas integradas, entre Z=34 y 40 mm; dos tornillos en el lado izquierdo impiden que se levante. Los portafusibles conservan las reservas E6, con cuerpos en Z=43 mm. Se reservan ocho correas desmontables, dos por cuerpo, mediante ranuras de 6 × 1,8 mm; no hay clips elásticos ni retención probada.

La esquina posterior derecha de bandeja y repisa tiene un rebaje para el cable original del transductor. No corta la pared exterior de caja. Los tornillos de bandeja se sitúan en X=211,5 mm para respetar las reservas axiales de cable de los fusibles. Quedan **0,75 mm nominales** entre sus cabezas y esas reservas: un margen pequeño que debe revisarse con portafusibles, cable y tornillo reales antes de fabricar.

El margen vertical entre la reserva Uno y la cara inferior de la bandeja es de **3 mm**; entre el lado de Uno y la repisa derecha, **3,4 mm**. Las reservas no incluyen todas las conexiones, cables ni tolerancias del equipo real. Uno y Grove conservan la fijación universal prevista anteriormente; aquí no se diseñan agujeros de montaje para placas aún sin medir. La bandeja se retira para acceder a esos módulos.

## Tornillería y guía de cable

| Adición de montaje M1 | Cantidad candidata | Definición |
| --- | ---: | --- |
| Tornillo M3 × 8 | 6 | Cuatro para PCB, dos para bandeja; cabeza cilíndrica nominal Ø5,5 × 3 mm, sin arandela en este modelo |
| Tuerca M3 DIN 934 | 6 | Nominal 5,5 mm entre caras y 2,4 mm de altura; cavidades impresas de 5,7 × 2,6 mm |
| Correa reutilizable para fusible | 8 | Ancho ≤5 mm y espesor ≤1 mm; referencia y fuerza pendientes |
| Correa suelta de guía para salida | 1 | Mismo límite de sección; no sustituye un pasamuros ni un alivio de tracción probado |

Son adiciones mecánicas a cotizar; no se ha actualizado el total eléctrico ni comprado componentes. Los datos nominales de cabeza proceden de [Bossard, tornillo M3 ISO 4762](https://nederland.bossard.com/en-us/standard-fastening-elements/screws/screws-and-bolts-with-internal-drive/912000a20030030); esa ficha muestra otra longitud y se usa sólo para la cabeza. Las dimensiones de tuerca corresponden al [catálogo Bossard BN 116, M3 DIN 934](https://bossard.partcommunity.com/3d-cad-models/?info=bossard%2F01%2F01_100%2F01_100_200%2F01_100_200_10%2Fbn_115_116_117_20237_20539_20540_118_82415_119%2Fbn_116.prj). No se extrapolan a toda tuerca rotulada ISO 4032 ni se ha seleccionado proveedor/material final.

Los taladros del soporte impreso son Ø3,4 mm; los de PCB siguen siendo Ø3,2 mm. El modelo considera roscas lisas y cotas nominales, sin par de apriete, arandela o cabeza alternativa. Bajo el taladro ciego de PCB quedan 2,4 mm de fondo y bajo la punta nominal del M3×8, 2,6 mm. Un tornillo más largo exige revisar esas cotas. El cupón sirve para comprobar ajuste y puente del alojamiento antes de imprimir la caja; no prueba su resistencia completa.

La salida incorpora dos ojales integrados, a los lados y por encima del grupo de cables. Una correa suelta permite guiarlos y desmontarlos. **No aporta sellado ni retención bajo tirón verificados.** Se conserva el agujero E6 de 14,3 mm y sus cuatro rutas. El pasamuros comercial y su diámetro libre de al menos 9,5 mm siguen por seleccionar; la futura pieza puede exigir cambios en esta guía. No se debe apretar la correa hasta deformar cables ni dar por resuelto el contacto con el borde impreso.

## Acceso para mantenimiento

1. Retirar el suelo frontal central `suelo_camara_2_1` y la tapa de la caja. La variante E6 del suelo conserva esa ubicación.
2. Liberar la correa de guía y desconectar/soltar las ramas de los fusibles para retirar la bandeja. Sus recorridos individuales y conexiones aún no están modelados; no tirar del cable original del transductor.
3. Retirar los dos tornillos de bandeja. Levantarla verticalmente: el estudio verifica un recorrido de **75 mm** hasta dejarla por encima del borde de la caja.
4. Con bandeja retirada, acceder a la placa E6 y a los módulos. Retirar la placa sólo después de sus cuatro tornillos y de liberar sus cables.
5. Reponer bandeja, cables y fijaciones tras la intervención, verificando que ninguna correa o conductor queda entre apoyos y superficies de cierre.

El acceso considera una herramienta recta de Ø6 mm sobre los tornillos. No valida la ergonomía de manos, una herramienta acodada ni conexiones debajo de la bandeja. La tapa original sigue requiriendo retención desmontable exterior; no se transforma en una caja estanca certificada.

## Comprobaciones y siguientes trabajos

El [informe geométrico](../outputs/c2-sujeciones-20261004/verificacion-sujeciones.json) compara caja/bandeja nuevas, 54 envolventes E6, doce referencias de herrajes y los cuatro recorridos de cable con el conjunto existente. No detecta intersecciones positivas superiores a 0,02 mm³ en el montaje estudiado. Comprueba el acceso recto a los seis tornillos sin la bandeja cuando corresponde.

Para extracción se ha calculado un **barrido continuo** del volumen de bandeja y reservas de fusibles durante los 75 mm, conservando el recorte y las ranuras de la bandeja. Además se contrastan 76 posiciones a intervalos de 1 mm. No se detectan choques con las piezas restantes, módulos ni cables E6. El resultado depende de retirar tapa y suelo indicados. Las correas, ramas individuales de fusibles, curvas reales y extremos de conectores no participan en esa comprobación.

El [registro físico](../outputs/c2-sujeciones-20261004/registro-validacion.json) deja cinco grupos de ensayos pendientes. No se deduce rigidez, resistencia a calor, aislamiento, sellado ni encaje real a partir de la ausencia de choques.

El siguiente avance digital es cerrar esquema nativo y trazado de la placa E6 con revisión eléctrica, y completar las ramas internas y el pasamuros antes de declarar el arnés cerrado. Permanecen pendientes la longitud del transductor (~69 cm de recorrido), la interfaz de mecha/niebla y los componentes reales. La niebla sigue deshabilitada y las pruebas físicas esperan a que haya equipo.
