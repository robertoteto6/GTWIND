# Alojamiento del arnés modular en la caja seca: candidato C3-P11

14 de octubre de 2026. Continúa [C3-Q8](55-electronica-modular-c3-q8.md): decide dónde va cada módulo dentro de la base y, con ello, **qué tamaño máximo puede tener cada pieza que se compre**. **M12/N4 y C3-E1 siguen vigentes.** P11 es un candidato: propone vaciar el interior de la caja seca de M12 y montar los módulos en una bandeja de dos niveles hecha con dos placas perforadas y separadores comerciales. Las medidas de los módulos y de los mandos son supuestas, las de Q8; nada está impreso ni comprado. Fabricación no liberada; niebla OFF.

Revisado el mismo día: la primera versión no reservaba sitio al pulsador, al potenciómetro ni al jack, que M12 ya sitúa en la pared frontal y cuyos cuerpos caen justo donde iban el adaptador del Nano y la placa superior. Esta versión les da ese sitio y rehace con ello el nivel superior.

Revisado otra vez el mismo día con [C3-P12](57-arnes-modular-c3-p12.md). Al trazar los cables aparecieron salidas sin sitio para doblarlos:

- el latiguillo delantero del portafusibles, a 5,5 mm de la pared;
- la entrada del convertidor, a 4 mm de los empalmes inferiores;
- las bornas del divisor, a 4,5 mm de los empalmes superiores;
- y la columna derecha, justo delante de las entradas del empalme N5.

La zona de empalmes inferior pasa 2 mm a la derecha (x 76–110) y recibe ahora los cables por el fondo. El portafusibles (y 7–77) y la columna derecha, en (103, 81), pasan 1 mm atrás, y la zona superior pasa 1 mm al fondo (y 40–102). Las medidas máximas de compra no cambian.

[Plano de los dos niveles](../outputs/alojamiento-modular-p11-20261014/plano-alojamiento.svg) · [Análisis](../outputs/alojamiento-modular-p11-20261014/analisis-alojamiento.json)

## Lo que hay en M12

La caja seca mide por dentro 107 × 116 mm y 60 mm de alto, del suelo a la tapa. Su envolvente no puede crecer hacia arriba: el peine de cables queda a 1 mm de la tapa y el suelo de la cámara a 8 mm. Por dentro lleva lo que necesitaba C3-E1: apoyos de la placa y del Nano hasta 6 mm sobre el suelo, cuatro estantes y una pared para los conectores de las luces, y repisas para la bandeja de fusibles a media altura. La tapa tiene además cuatro resaltes de 8 mm bajo el registro.

Con ese interior el arnés de Q8 no entra: las dos placas y los dos huecos delanteros del nivel inferior chocan con esos apoyos, estantes y repisas.

En el frente, M12 ya tiene tres taladros que atraviesan la pared de la base y la de la caja: uno de 16,2 mm para el pulsador y dos de 8,3 mm, uno sobre otro, para el potenciómetro y la entrada de 12 V. Las dos paredes miden 3 mm cada una y dejan 0,2 mm entre ellas: **6,2 mm en total**, medidos sobre las mallas.

## Qué propone

| Elemento | Qué es | Estado |
| --- | --- | --- |
| Caja con el interior vacío | La malla de M12 sin sus apoyos, estantes y repisas, del suelo a z = 47 mm, y con dos pasos de 19 y 16 mm en su pared frontal, alrededor de los taladros del potenciómetro y del jack. Exterior, fijaciones a la base, resaltes de la tapa y aberturas no cambian | Malla derivada; no es un sólido paramétrico |
| Placa inferior | 100 × 114 × 2,4 mm, con 157 taladros de Ø3,4 mm cada 8 mm, los cuatro de las columnas y cuatro muescas para pasar entre los postes de la caja | Sólido paramétrico con STEP y STL |
| Placa superior | La misma, con una muesca delante a la derecha para el jack y los cuatro taladros de fijación del adaptador del Nano, tomados de su ficha | Sólido paramétrico con STEP y STL |
| Columnas | Cuatro separadores hexagonales M3 de 25 mm entre las dos placas | Comerciales |
| Fijación de los módulos | Separadores M3 de 3 mm o bridas por los taladros de la rejilla | Comerciales |

La bandeja de fusibles y el soporte del Nano de M12 no se montan. Tapa, registro y el resto de la base no cambian.

La bandeja se arma y se prueba en la mesa, con todos los módulos cableados, y después baja entera a la caja.

## El frente de mandos

| Mando | Taladro de M12 | Cómo se sujeta | Cuerpo máximo | Fondo máximo |
| --- | --- | --- | --- | --- |
| Pulsador | 16,2 mm | A través de las dos paredes, con su tuerca por dentro | Ø22 mm, tuerca incluida | 38 mm |
| Potenciómetro | 8,3 mm | Sólo a la pared de la base, con la tuerca por fuera; el cuerpo entra por el paso de 19 mm de la caja | Ø16,5 mm | 30 mm |
| Jack de 12 V | 8,3 mm | Sólo a la pared de la base, con la tuerca dentro del paso de 16 mm de la caja | Ø13 mm, tuerca incluida | 30 mm |

El fondo se cuenta desde la cara exterior de la base e incluye los cables ya doblados. Son las medidas que la [lista de compra de Q8](../outputs/electronica-modular-q8-20261013/lista-compra.md) da ahora a estas tres piezas; el flujo exige que coincidan.

**Por qué los dos pasos.** El casquillo roscado de un potenciómetro de panel y la rosca de un jack miden unos 7 a 9 mm: con 6,2 mm de pared no queda rosca para la tuerca. Con el paso, cada uno aprieta sólo los 3 mm de la pared de la base. El pulsador de 16 mm sí trae rosca para las dos paredes. Estas longitudes de rosca son las habituales de esas piezas, no datos de una ficha: por eso la lista de compra pide a cada una el espesor de panel que debe admitir.

**El potenciómetro va justo.** Su taladro queda a 9 mm del poste de la tapa: con un cuerpo de 16,5 mm se comprueba medio milímetro de holgura; con uno de 18,5 mm ya toca.

**Orden de montaje.** La bandeja baja primero y los mandos se montan después: la placa inferior pasa por donde luego quedan sus cuerpos. Para volver a sacarla hay que soltar antes los cables del pulsador y del jack, que quedan cautivos en la pared, o retirar los mandos. Por eso se piden con cables de 15 cm o más.

## Dónde va cada módulo

| Hueco | Nivel | Medida máxima (largo × ancho × alto) | Altura disponible | Supuesto de Q8 |
| --- | --- | --- | --- | --- |
| KREL, módulo de relés | Inferior, sobre separadores de 3 mm | 80 × 57 × 21 mm | 21,0 mm | 75 × 55 × 20 |
| F12, portafusibles | Inferior | 70 × 16 × 16 mm | 24,0 mm | 65 × 14 × 14 |
| U5, convertidor | Inferior | 50 × 29 × 16 mm | 24,0 mm | 46 × 27 × 14 |
| ADP, adaptador con el Nano | Superior, sobre separadores de 3 mm | 74 × 54 × 26 mm, con las bornas de 15 mm como máximo | 26,0 mm | 70 × 50,5 × 25 |
| VSEN, divisor | Superior | 32 × 16 × 16 mm | 29,0 mm | 27 × 14 × 12 |

El nivel inferior no cambia. En el superior, el adaptador va detrás de los mandos y girado, con el lado largo de delante atrás y el USB hacia el frente. Así la fila de bornas digitales queda a la izquierda, del lado del pulsador, y la analógica a la derecha, del lado del potenciómetro y del jack.

El contorno del adaptador ya no es un supuesto: su ficha publica 70 × 50,5 mm y la posición de sus cuatro taladros de Ø3,2 mm, que la placa superior lleva hechos. Las alturas siguen sin publicar.

Relés y adaptador llevan 11 mm libres a cada lado largo para que los cables entren en sus bornas. Entre el hueco del adaptador y la pared frontal quedan 35 mm para el conector USB-C y su cable.

El portafusibles del atomizador ya no tiene hueco en la bandeja: va en línea en el conductor que sale del relé 3, y su sitio se fija cuando se defina esa rama. No se instala.

Los cables suben de un nivel a otro por el pasillo de 6 mm que queda entre las placas y la pared, y salen por la abertura de servicio que M12 ya tiene en esa pared.

## Los empalmes

Cada uno de los nueve empalmes de palanca del montaje seco tiene ahora zona asignada, y el flujo comprueba que caben tumbados y apilados dentro de la altura de su nivel.

| Zona | Nivel | Empalmes | Pilas usadas |
| --- | --- | --- | --- |
| Detrás, a la derecha | Inferior | N12A, NENT, N5: la entrada de 12 V tras el fusible y los 5 V, junto al portafusibles, el convertidor y los relés; los cables entran por el fondo | 2 de 2 |
| Tira izquierda | Superior | NGA, NGB, NGL, NLED, N12B, NVIN: masas, luces y alimentación del Nano, con el diodo entre N12B y NVIN | 3 de 3 |

Las dos zonas quedan llenas: no hay sitio para un empalme más sin mover algo. El empalme del atomizador va con su rama, fuera de la bandeja.

## La altura es lo que manda

```
64,0  cara inferior de la tapa
62,8  techo del hueco del adaptador      ← 1,2 mm de holgura
56,0  resaltes bajo el registro
51,8  techo de las bornas del adaptador
36,8  base del adaptador                 ← separador de 3 mm
33,8  placa superior
31,4
30,4  techo del hueco de los relés       ← 1,0 mm de holgura
 9,4  base del módulo de relés           ← separador de 3 mm
 6,4  placa inferior
 4,0  suelo de la caja
```

**Los dos huecos altos no tienen margen:** con un módulo de relés de más de 21 mm o un adaptador con el Nano de más de 26 mm, la bandeja no cierra. Son las dos medidas que más importa comprobar en el anuncio y medir al recibir. Los 25 mm supuestos para el adaptador con el Nano son una estimación propia: Arduino no publica esa altura.

Detrás de los mandos no hay sitio para el adaptador que no quede bajo los cuatro resaltes del registro, que bajan hasta z = 56. Se resuelve por su forma: sólo el Nano, en el centro, llega arriba, y pasa entre los dos pares de resaltes; las bornas de los lados quedan 4 mm por debajo de ellos. Por eso la lista de compra limita también la altura de las bornas.

## Qué comprueba el flujo

La ocupación se mide sobre las mallas en celdas de 1 mm y capas de 0,2 mm, no sobre cotas escritas a mano. Como una celda de 1 mm no ve una interferencia más fina, cada hueco se comprueba ensanchado 1,5 mm en planta, lo que asegura al menos 1 mm de separación real. Los taladros de las paredes y la holgura de los mandos, que son más finos que una celda, se miden con rectas que atraviesan las mallas.

- **Caja.** Lo retirado, 22,7 cm³ de 146,6, queda dentro del volumen vaciado y de los dos pasos; fuera de ellos la malla es la de M12 celda a celda, sigue cerrada y con la misma envolvente. Las ocho fijaciones de la caja y de la tapa quedan fuera, y entre los dos pasos quedan 2,5 mm de pared.
- **Placas.** Cada una es un sólido válido, con el volumen que da su dibujo, igual tras recargar el STEP. Las dos bajan desde arriba sin tocar la caja, con 1 mm de holgura a las paredes.
- **Huecos.** Cada uno sobre su placa, sin solaparse con otro ni con sus márgenes de cables, lejos de las columnas, libre de caja y placas, y capaz de bajar con la bandeja. Los del nivel superior, además, bajo la tapa y el registro; el adaptador, por partes: el Nano hasta arriba y las bornas hasta su altura.
- **Mandos.** Los tres taladros existen en la pared de la base y en la de la caja con el diámetro declarado; los espesores de pared son los medidos; los pasos están abiertos y son mayores que el cuerpo; el cuerpo de cada mando queda libre de caja, tapa, placas, huecos, márgenes de cables, zonas de empalmes y columnas.
- **Empalmes.** Cada empalme seco de Q8 en una zona y una sola; cada zona sobre su placa, libre, y con largo para sus empalmes apilados.
- **Cables.** Abertura de servicio abierta y pasillo libre.
- **Coherencia con Q8.** Un hueco por cada módulo con medida máxima, igual a la de la lista de compra, y capaz de alojar su envolvente supuesta; los tres mandos con el taladro, el cuerpo, el fondo y el panel de la lista de compra; el resto de módulos, declarados fuera de la bandeja.

Diecinueve inyecciones en carpetas temporales deben fallar: columnas cortas, caja sin vaciar del todo, placa contra los postes, el Nano bajo un resalte, bornas demasiado altas, huecos solapados, hueco distinto del de la lista de compra, columna dentro de un módulo, el adaptador contra el pulsador, la placa superior sin la muesca del jack, un paso más estrecho que el potenciómetro, un potenciómetro grande junto al poste, un mando distinto del de la lista de compra, un taladro que M12 no tiene, un empalme sin zona, empalmes que no caben, fuente alterada, fabricación liberada y una lectura escrita en la configuración.

## Límites

- **Medidas supuestas.** Ningún módulo ni mando está medido. Un anuncio con otras medidas obliga a mover huecos y repetir el flujo.
- **Roscas de los mandos.** Que un potenciómetro o un jack no alcancen a sujetar 6,2 mm es lo habitual en esas piezas, no un dato medido. Con las piezas en la mano puede sobrar algún paso.
- **Tuerca del jack.** Queda dentro de un paso de 16 mm, bajo el potenciómetro: se aprieta con una llave de vaso fina o sujetándola mientras se gira el jack. No se ha comprobado el acceso de la herramienta.
- **Taladros de los módulos.** Sólo el adaptador tiene los suyos. Relés, convertidor y divisor se sujetan con los taladros de la rejilla que coincidan o con bridas.
- **Empalmes apilados.** Se comprueba que caben por largo y por altura, tumbados; no el volumen de sus hilos ni cómo se sujetan. Las zonas quedan llenas.
- **Caja derivada de una malla.** Sirve para comprobar el espacio; no tiene STEP ni historial paramétrico. Su reconstrucción como sólido queda para la migración de la caja seca.
- **Rama del atomizador.** Su portafusibles y su empalme no tienen sitio hasta que se defina esa rama y la posición del driver.
- **Fuera de la caja.** Los recorridos de M12 hasta ventilador y luces se dibujaron para el arnés de E1; C3-P12 mide su longitud, pero no los vuelve a comprobar con estos cables. Junto a la abertura de servicio, entre la caja y la descarga del ventilador, hay unos 26 mm libres que no se han aprovechado.
- **Mantenimiento.** Sólo se comprueba que la bandeja baja y sube en vertical con la tapa quitada y sin los mandos. No se ha estudiado el acceso con el suelo de la cámara puesto ni el paso de los cables al sacarla.
- **Sin térmica.** El convertidor y los relés quedan en una caja cerrada; no se ha estimado su calentamiento.
- **Circuito de aire.** La revisión E1S1 elegida para el aire cambiará la base; este alojamiento se plantea sobre M12.

## Generación y comprobaciones

```sh
python3 gtwind.py estado
python3 gtwind.py alojamiento-modular --reproducir
```

Usa `.venv-cad` (CadQuery, trimesh y manifold3d). Las mallas de M12 se leen por su huella del catálogo y no se modifican. `--reproducir` extrae el ZIP, borra lo generado, repite todo y compara tres artefactos deterministas.

## Próximos pasos

1. Comprar respetando las medidas máximas y medir cada pieza al recibirla, también el fondo de los tres mandos y la altura de las bornas del adaptador.
2. Con esas medidas, recolocar huecos, añadir los taladros de relés, convertidor y divisor y decidir el material de las placas.
3. Con esas medidas, repetir los recorridos de C3-P12 y decidir si los empalmes de las luces se quedan en la bandeja: sus cables cruzan el nivel superior por detrás del adaptador.
4. Reconstruir la caja como sólido paramétrico cuando se revise la base para el circuito de aire.
