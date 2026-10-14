# Alojamiento del arnés modular en la caja seca: candidato C3-P11

14 de octubre de 2026. Continúa [C3-Q8](55-electronica-modular-c3-q8.md): decide dónde va cada módulo dentro de la base y, con ello, **qué tamaño máximo puede tener cada pieza que se compre**. **M12/N4 y C3-E1 siguen vigentes.** P11 es un candidato: propone vaciar el interior de la caja seca de M12 y montar los módulos en una bandeja de dos niveles hecha con una placa perforada y separadores comerciales. Las medidas de los módulos son supuestas, las de Q8; nada está impreso ni comprado. Fabricación no liberada; niebla OFF.

[Plano de los dos niveles](../outputs/alojamiento-modular-p11-20261014/plano-alojamiento.svg) · [Análisis](../outputs/alojamiento-modular-p11-20261014/analisis-alojamiento.json)

## Lo que hay en M12

La caja seca mide por dentro 107 × 116 mm y 60 mm de alto, del suelo a la tapa. Su envolvente no puede crecer hacia arriba: el peine de cables queda a 1 mm de la tapa y el suelo de la cámara a 8 mm. Por dentro lleva lo que necesitaba C3-E1: apoyos de la placa y del Nano hasta 6 mm sobre el suelo, cuatro estantes y una pared para los conectores de las luces, y repisas para la bandeja de fusibles a media altura. La tapa tiene además cuatro resaltes de 8 mm bajo el registro.

Con ese interior el arnés de Q8 no entra: las dos placas y cinco de los seis huecos chocan con esos apoyos, estantes y repisas.

## Qué propone

| Elemento | Qué es | Estado |
| --- | --- | --- |
| Caja con el interior vacío | La malla de M12 sin sus apoyos, estantes y repisas, del suelo a z = 47 mm. Exterior, fijaciones a la base, resaltes de la tapa y aberturas no cambian | Malla derivada; no es un sólido paramétrico |
| Placa perforada, dos unidades | 100 × 114 × 2,4 mm, con 155 taladros de Ø3,4 mm cada 8 mm, más los cuatro de las columnas, y cuatro muescas para pasar entre los resaltes de la tapa | Sólido paramétrico con STEP y STL |
| Columnas | Cuatro separadores hexagonales M3 de 25 mm entre las dos placas | Comerciales |
| Fijación de los módulos | Separadores M3 de 3 mm o bridas por los taladros de la rejilla | Comerciales |

La bandeja de fusibles y el soporte del Nano de M12 no se montan. Tapa, registro y el resto de la base no cambian.

La bandeja se arma y se prueba en la mesa, con todos los módulos cableados, y después baja entera a la caja. Para programar o revisar se saca del mismo modo.

## Dónde va cada módulo

| Hueco | Nivel | Medida máxima (largo × ancho × alto) | Altura disponible | Supuesto de Q8 |
| --- | --- | --- | --- | --- |
| KREL, módulo de relés | Inferior, sobre separadores de 3 mm | 80 × 57 × 21 mm | 21,0 mm | 75 × 55 × 20 |
| F12, portafusibles | Inferior | 70 × 16 × 16 mm | 24,0 mm | 65 × 14 × 14 |
| U5, convertidor | Inferior | 50 × 29 × 16 mm | 24,0 mm | 46 × 27 × 14 |
| ADP, adaptador con el Nano | Superior, sobre separadores de 3 mm | 74 × 54 × 26 mm | 26,0 mm | 70 × 50,5 × 25 |
| FMIST, portafusibles del atomizador | Superior | 70 × 16 × 16 mm | 29,0 mm | 65 × 14 × 14 |
| VSEN, divisor | Superior | 32 × 16 × 16 mm | 29,0 mm | 27 × 14 × 12 |

Estas medidas máximas son las que la [lista de compra de Q8](../outputs/electronica-modular-q8-20261013/lista-compra.md) da ahora a cada pieza; el flujo exige que coincidan.

Relés y adaptador llevan 11 mm libres a cada lado largo para que los cables entren en sus bornas. Los empalmes de palanca no tienen hueco propio: van en dos zonas, una por nivel, y el diodo entre dos de ellos. Junto al extremo del Nano quedan 22 mm para el conector USB-C: con un cable recto va justo, mejor acodado.

Los cables suben de un nivel a otro por el pasillo de 6 mm que queda entre las placas y la pared, y salen por la abertura de servicio que M12 ya tiene en esa pared.

## La altura es lo que manda

```
64,0  cara inferior de la tapa
62,8  techo del hueco del adaptador      ← 1,2 mm de holgura
36,8  base del adaptador                 ← separador de 3 mm
33,8  placa superior
31,4
30,4  techo del hueco de los relés       ← 1,0 mm de holgura
 9,4  base del módulo de relés           ← separador de 3 mm
 6,4  placa inferior
 4,0  suelo de la caja
```

**Los dos huecos altos no tienen margen:** con un módulo de relés de más de 21 mm o un adaptador con el Nano de más de 26 mm, la bandeja no cierra. Son las dos medidas que más importa comprobar en el anuncio y medir al recibir. Los 25 mm supuestos para el adaptador con el Nano son una estimación propia: Arduino no publica esa altura.

El adaptador va girado y adelantado para no quedar bajo los resaltes del registro, que bajan hasta z = 56; queda a 1,6 mm del más cercano.

## Qué comprueba el flujo

Todo se mide sobre la ocupación de las mallas en celdas de 1 mm y capas de 0,2 mm, no sobre cotas escritas a mano. Como una celda de 1 mm no ve una interferencia más fina, cada hueco se comprueba ensanchado 1,5 mm en planta, lo que asegura al menos 1 mm de separación real.

- **Caja.** Lo retirado, 21,6 cm³ de 146,6, queda dentro del volumen vaciado; fuera de él la malla es la de M12 celda a celda, sigue cerrada y con la misma envolvente. Las ocho fijaciones de la caja y de la tapa quedan fuera del vaciado.
- **Placa.** Sólido válido, con el volumen que da su dibujo, igual tras recargar el STEP. En los dos niveles baja desde arriba sin tocar la caja, con 1 mm de holgura a las paredes.
- **Huecos.** Cada uno sobre la placa, sin solaparse con otro ni con sus márgenes de cables, lejos de las columnas, libre de caja y placas, y capaz de bajar con la bandeja. Los del nivel superior, además, bajo la tapa y el registro.
- **Cables.** Abertura de servicio abierta y pasillo libre.
- **Coherencia con Q8.** Un hueco por cada módulo con medida máxima, igual a la de la lista de compra, y capaz de alojar su envolvente supuesta; el resto de módulos, declarados fuera de la caja.

Diez inyecciones en carpetas temporales deben fallar: columnas cortas, caja sin vaciar del todo, placa contra los resaltes de la tapa, adaptador bajo el registro, huecos solapados, hueco distinto del de la lista de compra, columna dentro de un módulo, fuente alterada, fabricación liberada y una lectura escrita en la configuración.

## Límites

- **Medidas supuestas.** Ningún módulo está medido. Un anuncio con otras medidas obliga a mover huecos y repetir el flujo.
- **Taladros de los módulos.** La rejilla es genérica: cada módulo se sujeta con los taladros que coincidan o con bridas. Con las piezas en la mano se pueden añadir sus taladros exactos.
- **Caja derivada de una malla.** Sirve para comprobar el espacio; no tiene STEP ni historial paramétrico. Su reconstrucción como sólido queda para la migración de la caja seca.
- **Fuera de la caja.** La entrada de 12 V y el potenciómetro siguen sin sitio en la base, como en C3-E1. Los recorridos de M12 hasta ventilador, luces y pulsador se dibujaron para el arnés de E1 y no se han revisado.
- **Mantenimiento.** Sólo se comprueba que la bandeja baja y sube en vertical con la tapa quitada. No se ha estudiado el acceso con el suelo de la cámara puesto ni el paso de los cables al sacarla.
- **Sin térmica.** El convertidor y los relés quedan en una caja cerrada; no se ha estimado su calentamiento.
- **Circuito de aire.** La revisión E1S1 elegida para el aire cambiará la base; este alojamiento se plantea sobre M12.

## Generación y comprobaciones

```sh
python3 gtwind.py estado
python3 gtwind.py alojamiento-modular --reproducir
```

Usa `.venv-cad` (CadQuery, trimesh y manifold3d). Las mallas de M12 se leen por su huella del catálogo y no se modifican. `--reproducir` extrae el ZIP, borra lo generado, repite todo y compara tres artefactos deterministas.

## Próximos pasos

1. Comprar respetando las medidas máximas y medir cada pieza al recibirla.
2. Con esas medidas, recolocar huecos, añadir los taladros de cada módulo y decidir el material de las placas.
3. Dar sitio en la base a la entrada de 12 V y al potenciómetro y revisar los recorridos de cables.
4. Reconstruir la caja como sólido paramétrico cuando se revise la base para el circuito de aire.
