# C3-M5 · Luces, boquillas y pasos de servicio

4 de octubre de 2026. Exterior **400 × 240 × 210 mm**, Lamborghini Huracán Performante **1:18**. La cubierta de vidrio sin marcos y sus cortes M3 permanecen iguales; los extremos M4 conservan sus fijaciones y alojamientos de juntas.

El avance sujeta los cuatro canales de luz, los tres mástiles y las cinco guías de tubo. Prepara cuatro pasos de cable y cinco de alimentación de tubos en el suelo. Las conexiones completas, la retención de las tiras LED y tubos, el alivio de tracción y el sellado siguen pendientes.

[Visor actualizado](../outputs/c3-servicios-20261004/visor-vitrina.html), con vista «Luces y boquillas» y suelo transparente para revisar los pasos. [Lista de piezas y fijaciones](../outputs/c3-servicios-20261004/piezas-y-fijaciones.md) y [paquete M5](../outputs/c3-servicios-20261004/estudio-servicios-c3-m5.zip).

## Fijaciones añadidas

| Elemento | Solución M5 |
| --- | --- |
| Cuatro canales LED | Dos pies integrados por canal; ocho M3×8 desde el reverso del suelo. Tuercas cargadas desde el borde interior de cada pie. Canal conservado a Z=90–95 mm. |
| Dos mástiles laterales | Pies de 28×20×6 mm; cuatro M3×10 desde debajo del suelo. |
| Mástil central | Dos M3×20 desde debajo del puente central, atravesando puente y suelo. Evita añadir receptores que choquen con ese puente. |
| Cinco guías de tubo | Cinco M3×16 desde la cara de salida X=42 hacia los receptores del mástil. Tuercas cargadas lateralmente con guía y tornillo retirados. |

**65 piezas impresas de montaje**, sin añadir piezas independientes para los pies. **97 pares nuevos de tornillo y tuerca desde D1**, cuatro arandelas y los seis pares internos antiguos C2-M1 conservados. M5 añade diecinueve pares. Referencias de herraje lisas, sin rosca real, par de apriete ni resistencia verificados.

Las cabezas de canales y mástiles quedan debajo. El apriete de estas piezas requiere el suelo en banco. Las guías conservan posiciones nominales, con salida a X=45 mm y alturas sobre suelo 45 mm laterales, 25/55/80 mm centrales. El nuevo receptor no incorpora ajuste continuo de altura: no forzar una guía a otra posición sin revisar el diseño. Tornillos y pies no atraviesan el vidrio ni añaden marcos.

Las tiras candidatas siguen reservando 87,5×6×1,8 mm en cada canal. **Atornillar el canal no fija la tira a él**: su adhesivo o retención, conexiones, aislamiento de soldaduras y disipación deben elegirse y probarse con la tira real.

## Pasos preparados

Coordenadas globales en mm. X sigue el sentido del aire, Y el ancho y Z la altura; la cara superior del suelo está en Z=90.

| Paso | Centro X,Y | Diámetro impreso | Referencia local | Tramo Z representado |
| --- | --- | ---: | --- | --- |
| Cable luz 1/1 | 38; 19,75 | 4,5 mm | Reserva de mazo Ø2,4 mm | 86–92 |
| Cable luz 1/2 | 271; 19,75 | 4,5 mm | Reserva de mazo Ø2,4 mm | 76–92 |
| Cable luz 2/1 | 38; 220,25 | 4,5 mm | Reserva de mazo Ø2,4 mm | 86–92 |
| Cable luz 2/2 | 271; 220,25 | 4,5 mm | Reserva de mazo Ø2,4 mm | 76–92 |
| Tubo lateral 1, salida 45 mm | 51,5; 50 | 5 mm | Tubo nominal 4/2 mm | 83–96 |
| Tubo central, salida 25 mm | 51,5; 114 | 5 mm | Tubo nominal 4/2 mm | 76–96 |
| Tubo central, salida 55 mm | 51,5; 120 | 5 mm | Tubo nominal 4/2 mm | 76–96 |
| Tubo central, salida 80 mm | 51,5; 126 | 5 mm | Tubo nominal 4/2 mm | 76–96 |
| Tubo lateral 3, salida 45 mm | 51,5; 190 | 5 mm | Tubo nominal 4/2 mm | 83–96 |

Los pasos de cables posteriores atraviesan sus puentes laterales; los tres tubos centrales atraviesan el primer puente central. Los demás taladros quedan en el suelo y pieza correspondiente. El paso central Y=120 coincide con la junta entre mitades del suelo: debe ajustarse y sellarse con ambas mitades montadas. No se supone estanca esa junta.

Las cinco reservas de tubo terminan en Z=96, al nivel superior del pie del mástil, antes de la reserva del coche X≥55. Los tubos horizontales de las boquillas siguen siendo referencias independientes. **No hay continuidad modelada entre esas reservas y las salidas, ni hasta el depósito**. Faltan radios de curva, distribución, retención y ensayo de suministro; los cinco pasos no demuestran cinco trazas simultáneas. Empezar la puesta en marcha con una salida, cuando se haya completado su alimentación real.

Los pasos no modelan conectores, soldaduras, pasamuros ni alivio de tracción. Los pequeños diámetros admiten sólo las reservas indicadas, no el paso de un conector montado. No se ha definido todavía cómo mantener secos esos encuentros ni un arnés completo bajo el suelo. Las geometrías de referencia son de servicio y no se imprimen.

## Montaje y mantenimiento

1. Cuando exista impresora: revisar laminado, orientación y tolerancias con el cupón general, el zócalo y el nuevo `cupon_pie_mastil.stl`. Esta tercera muestra se recorta de un pie real y comprueba entrada de tuerca y paso de tubo. No hay ensayo físico ni perfil/G-code liberado.
2. Montar el suelo, puentes y zócalos; cargar las ocho tuercas de canales y colocar canales con sus M3×8 desde abajo. Completar la fijación de las tiras con el sistema que se valide en banco.
3. Cargar las seis tuercas de pies desde sus caras laterales; colocar los tres mástiles. Atornillar laterales desde el suelo y central desde el puente. Cargar las cinco tuercas de guías, presentar guías y colocar M3×16. Comprobar los pasos de tubo después del apriete.
4. Montar extremos M4 sobre este suelo M5. Preparar las conexiones por los nueve pasos y confirmar aislamiento, retención y sellado antes de instalar el conjunto en la base. Las conexiones completas aún se deben diseñar.

Para acceder a la electrónica: retirar cubierta y coche/apoyos; desconectar todos los enlaces de luz/tubo por debajo y desmontar cualquier enlace real que lo impida. Soltar los seis tornillos de suelo a base y cuatro de colector a suelo. **Luces, mástiles, guías y extremos se levantan con el suelo**, conservando sus tornillos. El barrido digital de 60 mm se comprueba con los tramos locales de servicio incluidos; no garantiza desconexión de cables/tubos todavía sin modelar.

En banco se pueden soltar los dos tornillos de cada canal o mástil y levantarlo 20 mm. El mástil sale con sus guías fijadas, después de retirar los tubos. Para separar una guía: retirar cubierta, coche, tubo de esa salida y su tornillo; dispone de recorrido nominal de 10 mm hacia la cámara. Para acceder a tornillos de zócalo hay que retirar primero los canales de luz; sus tornillos se alcanzan por debajo con el suelo fuera.

Las tapas y rejilla conservan los pasos de M4. La bandeja de fusibles mantiene retirada nominal de 75 mm tras retirar suelo completo y tapa de caja, desconectar los cables y quitar sus dos tornillos antiguos.

## Comprobaciones

El [informe geométrico](../outputs/c3-servicios-20261004/verificacion-digital.json) comprueba 65 sólidos cerrados, un volumen por STL, envolventes ≤180 mm por eje, tamaño exterior, reserva del coche y 755 pares candidatos a solape. No hay intersecciones positivas >0,02 mm³ fuera de las penetraciones nominales de rosca excluidas. Siete ventanas del recorrido del aire siguen libres; eso no mide pérdidas o uniformidad.

El [informe de montaje](../outputs/c3-servicios-20261004/verificacion-montaje.json) comprueba 97 vástagos, asientos y accesos de herramienta según desmontaje; conexión de canales/mástiles/guías al suelo; diecinueve inserciones continuas de tuercas nuevas y doce desmontajes de servicio. Los nueve pasos se comprueban con galgas sólidas de Ø2,6 mm para cable y Ø4,2 mm para tubo, no sólo con la pared hueca de la referencia de tubo. Conserva verificaciones de vidrio sin marcos, juntas/extremos, retirada de cubierta, suelo y bandeja.

El visor funciona sin red, con cinco vistas y elevación del vidrio. Los cortes nominales de vidrio coinciden con el GLB. La sección visible y los balances ideales M4 permanecen iguales. [A8-C3](aerodinamica/README.md) registra desde M6 esta cámara, las cinco puntas de salida y la reserva del coche conservadas de M5 para preparar condiciones, exportar fichas y conservar pruebas medidas; no incorpora los sólidos de los servicios al cálculo del flujo. No se han simulado pérdidas en estos pasos, suministro de niebla o resistencia mecánica.

## Próximo avance

Completar la retención de caja seca y depósito y después el recorrido del arnés compacto y la alimentación seleccionable de las boquillas. Para fabricación: confirmar miniatura, unión del vidrio, impresión real, fijación de tiras, tubos, pasamuros y juntas. Firmware E6 seco conservado; sin compras ni ensayos físicos.
