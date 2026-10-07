# C3-D1 · Vitrina de 40 cm

**Base dimensional histórica:** esta guía presenta C3-D1. La revisión mecánica actual es [C3-M4](18-extremos-y-juntas-vitrina-40cm.md), que mantiene el exterior de 400 × 240 × 210 mm y añade cambios posteriores a M3. Las dimensiones de cámaras y cortes de D1 no deben tomarse como automáticamente vigentes; consulta los documentos y paquetes enlazados en M4.

4 de octubre de 2026. Se reduce el conjunto a **400 × 240 × 210 mm**, en orden largo × ancho × alto. La escala del coche permanece en **1:18**. El alto y el ancho son propuestas de diseño para acompañar el largo solicitado, pendientes de medición de los componentes reales.

[Visor 3D](../outputs/c3-compacta-20261004/visor-vitrina.html) · [Estudio completo](../outputs/c3-compacta-20261004/estudio-vitrina-c3-d1.zip) · [Calculador compacto](../outputs/c3-compacta-20261004/aerodinamica/calculador-aerodinamica.html) · [Configuración editable](../data/c3-vitrina-compacta.json).

![Vitrina compacta](../outputs/c3-compacta-20261004/visor-preview.png)

## Dimensiones y espacio para el coche

| Medida | C2 anterior | C3 compacto | Reducción |
| --- | ---: | ---: | ---: |
| Largo exterior | 660 mm | **400 mm** | 39,4 % |
| Ancho exterior | 432 mm | **240 mm** | 44,4 % |
| Alto exterior | 260 mm | **210 mm** | 19,2 % |
| Superficie ocupada | 285.120 mm² | 96.000 mm² | 66,3 % |
| Volumen de envolvente exterior | 74,13 L | 20,16 L | 72,8 % |
| Cámara nominal | 420 × 400 × 150 mm | **350 × 208 × 110 mm** | — |
| Alto de base | 100 mm | **90 mm** | 10 % |
| Reserva de coche | 280 × 145 × 90 mm | **280 × 145 × 90 mm** | 0 % |
| Margen delante / detrás de reserva | 60 / 80 mm | **30 / 40 mm** | — |
| Margen a cada lado de reserva | 127,5 mm | **31,5 mm** | — |
| Margen sobre reserva, con apoyo de 4 mm | 56 mm | **16 mm** | — |

La carcasa nominal excluye cables y posibles cabezas externas. El volumen exterior es una comparación de tamaño, no capacidad de agua ni consumo de filamento. No se reduce la reserva para forzar el encaje: el Huracán sigue sin medir. Su estimación de 250,33 × 124,22 × 64,72 mm deja 69,67 mm detrás y 41,28 mm encima en posición inicial. Esa holgura extra desaparece parcialmente si la miniatura resulta mayor; los márgenes de la reserva son el criterio más conservador.

![Comparación de tamaño y recorrido propuesto](../outputs/c3-compacta-20261004/comparacion-recorrido.svg)

## Distribución que permite llegar a 400 mm

La entrada y el extractor dejan de ocupar largos módulos delante y detrás de la cámara. El aire entra por X=0 bajo el suelo, sube por el plenum delantero de 25 mm y cruza un enderezador corto de 12 mm. Las cinco puntas están en X=45 global, 20 mm desde la entrada de la cámara; el morro de la reserva queda en X=55. Se conserva la propuesta de una salida activa al comenzar.

Después del coche, una rejilla vertical central de 128 mm de ancho conduce al plenum posterior. El aire baja al ventilador horizontal de 120 × 120 × 25 mm, situado dentro de la base en X=320, Y=120, Z=30…55. Sale al ambiente por el extremo X=400. La descarga inferior sigue siendo abierta; no hay recirculación ni filtro de captura validado. El cuerpo y centros de fijación del ventilador se contrastaron con la [ficha ARCTIC](https://www.arctic.de/media/2c/de/c6/1750758983/Spec_Sheet_P12_Pro_PST_EN.pdf) el 4/10/2026.

La caja seca M1 y su bandeja se trasladan **87 mm hacia la entrada**, sin cambiar sus tamaños. Caja: origen (118; 3,2; 4) mm, envolvente 113 × 122 × 63 mm. Placa E6, Uno, Grove, portafusibles y herrajes se incluyen como reservas trasladadas. El vaso nominal Ø50 × 70 mm queda en la zona húmeda opuesta, con bandeja de 80 × 80 mm y capota hasta Z=82. Hay 4 mm nominales entre capota y cara inferior del suelo. Pico, junta y transductor siguen pendientes.

La base y el suelo se dividen en **seis módulos cada uno**, frente a doce de cada uno en C2. Los marcos se dividen en tres tramos por lado, con paneles continuos. La iluminación pasa a cuatro tramos completos de 87,5 mm, sin reducir a escala una tira comercial.

## Aire: consecuencias del tamaño menor

| Velocidad nominal de cámara | Caudal objetivo C2 | Caudal objetivo C3 |
| --- | ---: | ---: |
| 0,20 m/s | 43,20 m³/h | **16,47 m³/h** |
| 0,30 m/s | 64,80 m³/h | **24,71 m³/h** |
| 0,40 m/s | 86,40 m³/h | **32,95 m³/h** |

Se calcula Q = ancho × alto × velocidad, con sección nominal C3 de 0,02288 m². Es caudal requerido, no caudal instalado. Mantener 0,30 m/s conserva Re por longitud ≈4979, pero **no conserva el patrón alrededor del coche**: las paredes están más próximas, la entrada es más corta y el circuito cambia de dirección.

La ocupación rectangular de la miniatura estimada desde el suelo pasa de **14,23 % a 37,31 %** de sección. No es bloqueo frontal medido ni una corrección de pared: señala que el compacto tendrá más interacción con sus límites. El enderezador de 12 mm no hereda la uniformidad del anterior de 58 mm. La rejilla central tampoco garantiza extracción uniforme a lo ancho de la cámara.

A 24,71 m³/h nominales, el paso inferior de subida, de 2 × 18 × 98 mm, exigiría aproximadamente **1,95 m/s** y la boca de descarga de 120 × 21 mm, **2,72 m/s**, suponiendo paso por esas secciones sin fugas. Estas velocidades mayores localizan estrechamientos que podrían introducir pérdidas y ruido. No se ha calculado el punto de trabajo, presión requerida, ruido ni CFD.

La punta queda 10 mm antes del morro de la reserva y del plano inicial estimado. Es una distancia menor que en C2; el ajuste de altura/caudal necesita ensayo. La [guía NASA de visualización](https://www.grc.nasa.gov/www/k-12/airplane/tunvsmoke.html) explica que la inyección debe permitir observar sin alterar el flujo; este rediseño no demuestra que lo consiga.

El [calculador A2-C3](../outputs/c3-compacta-20261004/aerodinamica/calculador-aerodinamica.html) usa origen CAD **(25; 16; 90) mm**, cámara 350 × 208 × 110 mm, centro Y local 104 mm y puntas X local 20 mm. Tiene 27 escenarios y siete posiciones de ensayo, con registro independiente. Sus ejes son geometría de orientación, no trayectorias del humo. Giro ±10° cabe por estimación en la cámara, pero supera la anchura de la reserva CAD; revisar la miniatura, soportes y tubos antes de usarlo.

## Entrega y comprobaciones

El [catálogo](../outputs/c3-compacta-20261004/catalogo.json) contiene **59 STL de estudio y 59 instancias**, con tamaño por eje ≤180 mm, mallas cerradas de un solo sólido y transformaciones en mm. El montaje GLB usa metros. Paneles propuestos: dos laterales **349 × 112,5 × 3 mm** y un techo **349 × 230 × 3 mm**. Los DXF representan contornos nominales; faltan comprobar tolerancias, juntas y retención. No imprimir las referencias comerciales ni el bloque ámbar.

La [verificación digital](../outputs/c3-compacta-20261004/verificacion-digital.json) comprueba piezas, reservas, envolvente y siete ventanas de paso. No detecta choques superiores a 0,02 mm³ en los pares comprobados. Se excluyen los seis pares roscados tornillo/tuerca M1 por su penetración nominal intencionada; los agujeros de montaje de la reserva PCB se abren a Ø3,2 mm. El sondeo local de ventanas de aire no verifica estanqueidad ni una solución del campo de flujo.

El [informe de visores](../outputs/c3-compacta-20261004/verificacion-visor.json) comprueba geometría WebGL visible, modos del visor, anchuras 390/768/1360 px, punta nominal de 20 mm, frente inicial de 30 mm y concordancia de las 34 condiciones con el cálculo Python. Exportación y persistencia se comprueban para C3 sin reutilizar ajustes guardados A1.

**No es un kit liberado para fabricación.** Se han resuelto tamaño y distribución nominal, pero faltan fijaciones entre módulos y del suelo/marcos/ductos, juntas, acceso con herramientas y resistencia. El arnés anterior C2 no corresponde a estas posiciones: hay que rediseñar rutas y longitudes, incluidos alimentación, luces, fan y tubo/transductor. El firmware E6 sigue seco y sin cambios. La extracción de bandeja validada para C2 no se da por validada en C3; primero habría que retirar coche, techo y los módulos de suelo sobre la caja.

Los kits C2, la PCB E6, su programa y los registros de ensayos históricos se conservan. Esta revisión sustituye el objetivo mecánico de 66 cm; la lógica eléctrica continúa como referencia, pendiente de integración.

## Próximo avance sobre este mismo tamaño

1. Cerrar uniones desmontables y soportes del suelo manteniendo 400 × 240 × 210 mm; comprobar fijaciones, herramientas y retirada del depósito/bandeja.
2. Rehacer el arnés y sus pasos para la caja trasladada; reservar curvas y conectores reales.
3. Confirmar medidas de miniatura, vaso y driver al disponer de ellos; revisar los 16 mm sobre reserva y 4 mm sobre capota.
4. Medir reparto de aire en cámara vacía, después con coche y una boquilla. Ajustar entrada/rejilla si las curvas y paredes degradan la traza; registrar ruido y condensación.
