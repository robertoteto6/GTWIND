# GTWIND — Impresión y montaje C1-E1b

**Estado histórico:** este documento describe el soporte de ensayo C1-E1b. La vitrina compacta C3-M4 es el objetivo mecánico actual; las piezas, dimensiones y conexiones de luz de C1 no definen su montaje.

3 de octubre de 2026 · Soporte de una boquilla para el Huracán Performante 1:18

La revisión **C1-E1b** añade una fijación transversal M3 para retener el mástil, aumenta la base de 8 a 12 mm de alto y añade una probeta de encaje. Esta era la revisión propuesta para imprimir el soporte independiente. El kit C1-E1 anterior se conserva como histórico. No hay impresión ni ensayos físicos realizados.

![Piezas y montaje de referencia](../outputs/c1-impresion-20261003/soporte-boquilla.png)

Los [cinco STL y el montaje GLB](../outputs/c1-impresion-20261003/3d/) se generan con [esta configuración](../data/c1-huracan-e1b.json). Las tres piezas del soporte son base, mástil y carro; las otras dos son probetas. El GLB incluye representaciones lisas de los tornillos y del tubo para identificar sus posiciones; no representa roscas, cabezas, arandelas ni tuercas y no se utiliza para imprimir el conjunto.

## Qué preparar

| Elemento | Cantidad | Uso |
| --- | ---: | --- |
| Base, mástil y carro C1-E1b | 1 de cada | Soporte definitivo de este ensayo. |
| Probetas de taladros y encaje | 1 de cada | Ajuste del tubo, tornillo y alojamiento. |
| Tornillo M3 × 45 mm | 1 | Atraviesa los 36 mm de ancho de la base y el pie del mástil. |
| Tornillo M3 × 35 mm | 1 | Atraviesa mástil de 8 mm y carro de 20 mm; regula la altura. |
| Tuercas M3 | 2 | Una para cada unión anterior. Preferir una tuerca manual en el carro si se va a mover con frecuencia. |
| Arandelas M3 de diámetro exterior máximo 7 mm | 4 | Dos por unión; repartir carga sobre el plástico. |
| Fijaciones al banco | 2 | Agujeros verticales de 3,4 mm; longitud según espesor del banco, base de 12 mm y herrajes. Se pueden usar sargentos en la prueba inicial. |
| Tubo rígido Ø4 mm exterior / Ø2 mm interior | 1 tramo | Boquilla comercial, longitud inicial a registrar; retención desmontable fuera del aire útil. |
| Cinta desmontable, calibre y herramienta para M3 | Según disponibilidad | Retención del tubo y comprobación de ajuste. |

Las longitudes M3 se miden bajo la cabeza. Comprobar que los tornillos sobresalen de la tuerca sin impedir el movimiento del carro y que las arandelas apoyan completamente. La base necesita dos fijaciones al banco aunque el mástil ya esté retenido. Esta lista cubre la mecánica del soporte; el ventilador, atomizador y control se describen en el [plan de ensayo](04-preparacion-ensayo-c1.md).

## Orden de impresión

1. **Probeta de taladros:** imprimir `calibracion.stl`. Desde el extremo con el primer centro a x = 5 mm, los agujeros son 3,1 / 3,3 / 3,5 / 4,1 / 4,3 / 4,5 mm, en orden. Usar el STL o el calibre para identificar la orientación, porque la pieza no lleva cifras grabadas. Probar el tornillo y el tubo reales. Los taladros del soporte usan 3,4 y 4,3 mm respectivamente. Esta probeta tiene agujeros verticales: no demuestra el acabado de los horizontales del soporte.
2. **Probeta de encaje y mástil:** imprimir `calibracion_encaje.stl` y `mastil.stl`. Insertar el pie del mástil hasta el fondo de la probeta; verificar que el M3 pasa por ambos agujeros. El alojamiento tiene 14,4 × 8,4 mm frente a un mástil de 14 × 8 mm: 0,4 mm de holgura total, aproximadamente 0,2 mm por lado. Comprobar inserción manual, asiento y juego antes de imprimir la base mayor.
3. **Base y carro:** imprimirlos cuando las probetas encajen. Revisar los taladros horizontales en el laminador antes de enviar la impresión. No cambiar la escala para corregir una holgura: modificar solo el parámetro correspondiente y volver a generar las piezas.

| STL | Envolvente entregada, mm | Orientación de partida |
| --- | --- | --- |
| `calibracion.stl` | 60 × 20 × 4 | Plana, agujeros verticales. |
| `calibracion_encaje.stl` | 44 × 28 × 12 | Fondo sobre cama, alojamiento abierto arriba. |
| `mastil.stl` | 14 × 125 × 8 | Tumbado sobre la cara de 14 × 125; ranura vertical respecto a cama. |
| `base.stl` | 90 × 36 × 12 | Fondo sobre cama, alojamiento abierto arriba. |
| `carro.stl` | 28 × 20 × 18 | Cara de 28 × 20 sobre cama; ambos agujeros horizontales. |

Las cinco piezas caben individualmente en 180 mm por eje. No se presupone que quepan juntas en una sola impresión. Mantener la importación en milímetros y al 100 %.

## Ajustes de partida y qué depende de la impresora

**Propuesta para el primer ensayo**, sin perfil validado: PETG; boquilla de 0,4 mm si la impresora la admite; capa de 0,2 mm; cuatro perímetros; cinco capas de suelo y techo; relleno del 25 %. Son elecciones de este proyecto, no garantía de resistencia. Usar un perfil existente para la combinación real de impresora, material y boquilla; registrar sus valores en [la ficha](../outputs/c1-impresion-20261003/ficha-impresion.json).

Temperaturas, velocidad, retracción, ventilación y adhesión deben seguir al fabricante del filamento y de la impresora. La [guía oficial de PETG de Prusa](https://help.prusa3d.com/article/petg_2059) destaca su uso en piezas mecánicas, la adhesión fuerte a la superficie y la dificultad de retirar soportes; comprobar la superficie compatible con tu máquina. Esa guía no valida nuestro soporte.

Inspeccionar los puentes de los agujeros horizontales M3 de base y probeta, y Ø4,3/M3 del carro. Evitar soportes encerrados que impidan introducir el tubo. Si el taladro del tubo sale mal, probar el carro girado para dejar ese eje vertical y revisar de nuevo el laminado y el agujero M3. Registrar cualquier giro; la imagen muestra la orientación del STL entregado.

El mástil puede necesitar un borde de adhesión si se levantan sus extremos. Comprobar la primera capa y retirar rebabas sin cambiar la forma del encaje. Si se modifica la holgura del mástil, regenerar base y probeta con el mismo valor. El tiempo y los gramos se obtienen del laminador con ese perfil; todavía no se han calculado. Los volúmenes CAD del informe no equivalen al consumo de filamento.

## Montaje paso a paso

1. **Fijar la base al banco.** Apoyar su fondo plano, dejar accesibles ambas caras para el tornillo transversal y sujetar sus dos extremos. No apoyar el conjunto sobre el coche.
2. **Insertar el mástil.** La punta con el taladro redondo pequeño entra en el alojamiento; la ranura larga queda arriba. Asentarlo sobre el fondo, a 3 mm del plano inferior de la base. La cara ancha con la ranura mira hacia el carro.
3. **Retener el mástil.** Pasar M3 × 45 con una arandela por el agujero lateral de la base, atravesar el pie del mástil y colocar arandela y tuerca al otro lado. El eje está a 7,5 mm del banco. Ajustar a mano hasta eliminar juego; no fijar un par de apriete sin ensayo. La fijación impide que el mástil salga del alojamiento; la rigidez debe comprobarse físicamente.
4. **Montar el carro.** Colocar su cara de 28 × 18 contra la cara ancha del mástil, con el agujero M3 por debajo del tubo. Pasar M3 × 35 y una arandela desde la cara posterior del mástil, atravesar la ranura y el carro y colocar arandela y tuerca. La unión usa presión entre caras planas: no tiene guía contra giro. Sujetar el carro mientras se aprieta y comprobar que no gira en uso.
5. **Insertar y retener el tubo.** Pasarlo por la guía Ø4,3 mm, dejar el extremo deseado y retenerlo externamente sin aplastar el tubo. La guía no sella ni conecta una manguera de forma estanca. Añadir la conexión comercial adecuada al circuito de niebla fuera del paso útil.
6. **Ajustar altura y posición.** La referencia visual tiene el eje a 70 mm; el rango CAD es 29–123 mm desde el banco. Colocar base y mástil fuera del paso útil de la cámara. El extremo de inyección parte a 30 mm de la entrada y el morro a 60 mm; verificar ambos sobre el montaje real. Corregir altura y posición con las medidas físicas del coche. Este soporte no regula inclinación.

Base y mástil C1-E1b deben utilizarse juntos. El mástil anterior no tiene el taladro de retención y la base anterior no permite esta unión. Carro y probeta de taladros conservan su geometría, por lo que pueden reutilizarse si ya están impresos y encajan.

## Aceptación del montaje y siguiente ensayo

- [ ] El pie del mástil asienta sin forzarlo y el M3 cruza los dos agujeros.
- [ ] Base fija al banco y mástil retenido; sin movimiento apreciable durante el manejo previsto.
- [ ] El carro se desplaza por la ranura sin rozar la base y mantiene altura y orientación al apretar.
- [ ] El tubo pasa sin obstrucción, no se deforma y permanece sujeto al conectarlo.
- [ ] Electrónica y cables se montan en seco según el plan; botón, cancelación y PWM se comprueban antes de añadir agua.
- [ ] Medidas del coche registradas; tres ciclos de una salida con ≥15 s útiles anotados en el cuaderno.

No cerrar paneles ni multiplicar boquillas hasta documentar el transporte y visibilidad. El soporte no valida el sistema de niebla ni la aerodinámica de la miniatura. Si faltan medidas o pruebas, su estado sigue siendo pendiente.

## Verificación digital de esta revisión

El [informe geométrico](../outputs/c1-impresion-20261003/3d/verificacion.json) comprueba cinco mallas cerradas de un sólido, volumen positivo, dimensiones y orientación, ausencia de intersecciones entre las tres piezas, extremos del recorrido del carro y paso libre del tornillo de retención. Incluye GLB e imagen de referencia. Estas comprobaciones no prueban el ajuste impreso, resistencia, laminado, estanqueidad ni funcionamiento físico.
