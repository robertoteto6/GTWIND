# C3-P13 · correcciones estructurales de M12

Generado por `python3 gtwind.py correcciones-estructurales`; no se edita a mano. M12/N4 y C3-E1 siguen vigentes; fabricación no liberada; niebla OFF.

## Tuercas de la descarga del ventilador (C3-P8)

**Defecto.** Las cuatro tuercas M3 de la caja de descarga y las dos del conducto de descarga no pueden colocarse: su alojamiento es un hexágono abierto hacia arriba con el centro a 1 mm de la cara interior de la pared, que sigue hasta el borde superior y tapa entre 1,75 y 2,2 mm de la tuerca. Viene de C3-M1.

**Corrección.** Cada tuerca entra de lado, por una ranura que atraviesa la pared exterior a su altura, como los receptores de los puentes y zócalos. El tornillo y la tuerca no se mueven: no cambian la base ni el catálogo. La orejeta conserva 3,4 mm de material sobre la tuerca, que es lo que carga al apretar.

| Elemento | Antes (P10) | Después (P13) |
| --- | --- | --- |
| caja_fan_261_61 | bloqueada a 3,73 mm de entrar | entra libre |
| caja_fan_261_179 | bloqueada a 3,73 mm de entrar | entra libre |
| caja_fan_379_61 | bloqueada a 3,73 mm de entrar | entra libre |
| caja_fan_379_179 | bloqueada a 3,73 mm de entrar | entra libre |
| descarga_61 | bloqueada a 3,73 mm de entrar | entra libre |
| descarga_179 | bloqueada a 3,73 mm de entrar | entra libre |

## Resaltes del registro del suelo (C3-P9)

**Defecto.** Los cuatro resaltes de 8,4 mm que llevan las tuercas de la tapa del registro quedan bajo la abertura y sólo comparten con la losa un labio en L de 0,2 mm (5,5 % de su sección). La ranura de carga de cada tuerca termina 0,1 mm antes de la cara del resalte. Viene de C3-M11.

**Corrección.** Cada resalte crece bajo la losa hacia fuera de la abertura y su ranura llega a la nueva cara. Hacia X llega hasta 233,2 mm o hasta la junta del módulo, en X = 133,53 mm; hacia Y, 8,2 mm por delante y sólo 1,2 mm por detrás, para dejar 0,8 mm libres hasta el puente central. La abertura del registro, la tapa y los tornillos no cambian.

| Elemento | Antes (P10) | Después (P13) |
| --- | --- | --- |
| resalte_registro_1 | 5,5 % de unión | 64,2 % de unión |
| resalte_registro_2 | 5,5 % de unión | 70,5 % de unión |
| resalte_registro_3 | 5,5 % de unión | 51,8 % de unión |
| resalte_registro_4 | 5,5 % de unión | 60,4 % de unión |
| m11_registro_suelo_1 | bloqueada a 1,00 mm de entrar | entra libre |
| m11_registro_suelo_2 | bloqueada a 1,00 mm de entrar | entra libre |
| m11_registro_suelo_3 | bloqueada a 1,00 mm de entrar | entra libre |
| m11_registro_suelo_4 | bloqueada a 1,00 mm de entrar | entra libre |

## Huecos heredados en la losa del suelo (C3-P9)

**Defecto.** La losa del suelo conserva seis huecos que ya no sirven: tres pasos de tubo de D1 en X = 32 mm, dos pasos de LED de D1 en X = 200 mm y la corona del avellanado del peine de tubos que M9 retiró. Los dos de X = 200 mm comunican la cámara con el volumen bajo el suelo y quitan el apoyo a los dos tornillos centrales del suelo a la base, que conservan el 54 % frente al 95 % de los otros cuatro.

**Corrección.** Se dejan de cortar: los cinco taladros de D1 y el avellanado de M8 desaparecen de la historia de la losa. Los pasos de tubo de M10 en X = 38 mm, los de cable de M5 y los asientos de los tornillos no cambian.

| Elemento | Antes (P10) | Después (P13) |
| --- | --- | --- |
| taladro_d1_32_50 | 88 % abierto | cerrado: testigo lleno al 100,0 % |
| taladro_d1_32_120 | 90 % abierto | cerrado: testigo lleno al 100,0 % |
| taladro_d1_32_190 | 88 % abierto | cerrado: testigo lleno al 100,0 % |
| taladro_d1_200_12 | 100 % abierto | cerrado: testigo lleno al 100,0 % |
| taladro_d1_200_228 | 100 % abierto | cerrado: testigo lleno al 100,0 % |
| avellanado_m8_36_114 | 27 % abierto | cerrado: testigo lleno al 99,8 % |
| suelo_base_2_1 | apoyo de la cabeza al 54 % | apoyo de la cabeza al 95 % |
| suelo_base_2_2 | apoyo de la cabeza al 54 % | apoyo de la cabeza al 95 % |

## Pasos de tubo del puente central (C3-P10)

**Defecto.** Los tres pasos de tubo de M10, de Ø6,8 mm en X = 38 mm, casi cortan el puente central 1, de 26 mm de ancho: el de Y = 110 mm sobresale 0,4 mm del canto y abre una muesca de 3,2 mm, el de Y = 129,5 mm deja una piel de 0,1 mm y en X = 38 mm quedan 60 mm² de sección.

**Corrección.** El puente crece 2 mm por el canto delantero sólo donde están los pasos, de X = 25 a 58 mm: el paso de Y = 110 mm queda cerrado con 1,4 mm de pared. Por detrás no puede crecer porque la campana del depósito empieza justo en el canto, en Y = 133 mm; allí la piel de 0,1 mm, que no se puede imprimir, se sustituye por una muesca abierta del ancho del paso, declarada y comprobada. La sección en X = 38 mm pasa de 60 a 75 mm².

| Elemento | Antes (P10) | Después (P13) |
| --- | --- | --- |
| ref_paso_tubo_2_25 | pared de 0,0 mm | pared de 1,4 mm |
| ref_paso_tubo_2_55 | pared de 1,4 mm | pared de 1,4 mm |
| ref_paso_tubo_2_80 | pared de 0,1 mm | muesca abierta, pared de 1,0 mm |
| sección mínima del puente | 60 mm² | 75 mm² |

## Pasos de cable de los puentes laterales (C3-P10)

**Defecto.** Los pasos de cable de Ø4,5 mm de los dos puentes laterales quedan a 0,5 mm de su canto exterior. En el del lado 2, además, M1 abrió las ranuras de tuerca hacia +Y sin espejo y el paso corta la de la tuerca puente_lateral_2_275 en un hueco de 0,5 × 2,9 × 2,6 mm.

**Corrección.** Cada puente lateral crece 1 mm por su canto exterior, lo que deja 1,5 mm de pared alrededor del paso, y las dos ranuras de tuerca del lado 2 se abren hacia −Y, en espejo de las del lado 1. Tornillos, tuercas y pasos no se mueven.

| Elemento | Antes (P10) | Después (P13) |
| --- | --- | --- |
| ref_paso_cable_1_2 | pared de 0,5 mm | pared de 1,5 mm |
| ref_paso_cable_2_2 | pared de 0,0 mm | pared de 1,5 mm |

## Labios sobre las tuercas de los zócalos (C3-P10)

**Defecto.** En las doce pestañas de los zócalos ocultos que sujetan la cubierta de vidrio, entre la tuerca y el suelo queda un labio de 0,4 mm, menos que dos líneas de extrusión, y debajo un fondo de 0,5 mm. Viene de C3-M3.

**Corrección.** Cada pestaña crece 0,6 mm hacia abajo y su tuerca baja lo mismo: el labio pasa a 1 mm y el fondo sigue en 0,5 mm. El tornillo de 8 mm sigue atravesando la tuerca, 0,5 mm más allá de su cara inferior. Debajo de las pestañas no hay nada en el primer milímetro, salvo sus propios tornillos.

| Elemento | Antes (P10) | Después (P13) |
| --- | --- | --- |
| doce labios sobre tuerca | 0,4 mm | 1,0 mm |

## Piezas que cambian

| Pieza | Añadido mm³ | Retirado mm³ | Corrección |
| --- | ---: | ---: | --- |
| caja_descarga_ventilador | 283,4 | 88,7 | tuercas_descarga |
| conducto_descarga | 140,1 | 44,3 | tuercas_descarga |
| puente_suelo_central_1 | 651,4 | 56,4 | puente_central |
| puente_suelo_lateral_1 | 360,0 | 0,0 | puentes_laterales |
| puente_suelo_lateral_2 | 524,3 | 167,1 | puentes_laterales |
| suelo_camara_1_1 | 159,5 | 0,0 | huecos_d1 |
| suelo_camara_1_2 | 155,7 | 0,0 | huecos_d1 |
| suelo_camara_2_1 | 2871,1 | 6,1 | huecos_d1, registro_suelo |
| suelo_camara_2_2 | 38,2 | 0,0 | huecos_d1 |
| zocalo_oculto_1_1 | 238,2 | 34,4 | labios_zocalos |
| zocalo_oculto_1_2 | 238,2 | 34,4 | labios_zocalos |
| zocalo_oculto_1_3 | 238,2 | 34,4 | labios_zocalos |
| zocalo_oculto_2_1 | 238,2 | 34,4 | labios_zocalos |
| zocalo_oculto_2_2 | 238,2 | 34,4 | labios_zocalos |
| zocalo_oculto_2_3 | 238,2 | 34,4 | labios_zocalos |

Fuera de alcance:

- registro_caja de tapa_control: el mismo defecto que el registro del suelo, en una pieza que sigue siendo malla M12; se corrige al migrar la caja seca.
- Rigidez, resistencia, impresión, acceso de herramienta y ensayos físicos.
