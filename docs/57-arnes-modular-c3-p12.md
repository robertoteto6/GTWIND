# Recorridos y longitudes del arnés modular: candidato C3-P12

14 de octubre de 2026. Continúa [C3-P11](56-alojamiento-modular-c3-p11.md) y [C3-Q8](55-electronica-modular-c3-q8.md). P11 decidió dónde va cada módulo dentro de la caja seca; P12 traza por dónde va **cada cable**, cuánto mide y si cabe. De ahí salen dos cosas que la lista de compra no tenía: la longitud mínima de los cables que traen las piezas compradas y la medida a la que se corta cada cable AWG22. **M12/N4 y C3-E1 siguen vigentes.** Las bornas de los módulos están supuestas y nada se ha comprado ni montado. Fabricación no liberada; niebla OFF.

[Plano de recorridos](../outputs/arnes-modular-p12-20261014/plano-recorridos.svg) · [Lista de cortes y latiguillos](../outputs/arnes-modular-p12-20261014/lista-cortes.md) · [Análisis](../outputs/arnes-modular-p12-20261014/analisis-arnes.json)

## Lo que cambia en la compra

Sin soldar, un cable que se queda corto no tiene arreglo: o se compra otra pieza o hace falta un empalme más, y P11 dejó las zonas de empalmes llenas. Por eso la longitud de los latiguillos es un requisito de compra como la medida máxima de cada módulo.

| Pieza | Hilo más largo | Recorrido | Pedía Q8 | Pide ahora |
| --- | --- | --- | --- | --- |
| Jack de 12 V | Negativo hasta el empalme NGA | 23,4 cm | 15 cm | **35 cm** |
| Portafusibles de entrada | Salida hasta el empalme N12A | 15,0 cm | — | **25 cm** |
| Convertidor de 5 V | Negativo de entrada hasta NGA | 18,5 cm | — | **30 cm** |
| Potenciómetro | Masa hasta el adaptador | 8,0 cm | 15 cm | 15 cm |
| Pulsador | Masa hasta el adaptador | 6,9 cm | 15 cm | 15 cm |
| Alargador del ventilador | PWM hasta D9, 17 cm fuera de la caja | 36,5 cm | 30 cm | **50 cm** |
| Conectores de la tira LED | Tramo trasero 2 hasta NGL, 51 cm fuera | 70,4 cm | — | **90 cm** |
| Puente del divisor | Pin S hasta A1 | 24,9 cm | 20 cm | **40 cm** |

**El alargador de 30 cm y el jack con 15 cm de cable no llegaban.** Los conectores de clip de las luces suelen venderse con 15 cm de cable; si no se encuentran con 90 cm, la alternativa sin soldar es un conector de clip a cable suelto y un cable de dos hilos cortado a esa medida. Lo que sale de la caja debe caber además en el paso que M12 dibujó para cada cable: 2,4 mm por pareja de luz y 4 mm para el alargador, que entra por el taladro de 5,2 mm de la pared.

Los quince cables AWG22 suman 3,2 m cortados. Con un 50 % de repuesto bastan 2,5 m de rojo, 1,5 m de negro, 1 m de naranja y medio metro de azul y de amarillo: la lista de Q8, con 5 m de rojo y de negro y 2 m de los demás, sobra.

La lista de compra de Q8 ya pide estas longitudes y el flujo exige que coincidan con las que calcula P12.

## Revisión de C3-P11

Al trazar los cables aparecieron tres salidas sin sitio para doblar el cable, con las envolventes supuestas de Q8. Todas eran de P11 original:

- **Portafusibles:** su latiguillo delantero salía a 5,5 mm de la pared, y un cable de 0,5 mm² necesita 6.
- **Convertidor:** su extremo de entrada quedaba a 4 mm de los empalmes inferiores.
- **Divisor:** sus bornas de entrada quedaban a 4,5 mm de los empalmes superiores.

Además, la columna de la bandeja del lado derecho quedaba justo delante de las entradas del empalme N5.

P11 se revisa con cuatro desplazamientos pequeños y ninguna pieza nueva:

| Elemento | P11 original | Revisado |
| --- | --- | --- |
| Zona de empalmes inferior | x 74–108 | x 76–110, con los hilos entrando por detrás |
| Portafusibles | y 6–76 | y 7–77 |
| Columna derecha | (103, 80) | (103, 81) |
| Zona de empalmes superior | y 39–101 | y 40–102 |

P11 repite con ellos todas sus comprobaciones: huecos, placas, mandos y empalmes siguen superados y cada placa conserva sus taladros. Los empalmes inferiores reciben ahora los cables por la cara del fondo, donde quedan 10 mm hasta la pared y no hay ninguna columna delante.

## Cómo se trazan

En cada nivel de la bandeja, la planta se divide en celdas de 1 mm. Cada cable sigue el recorrido ortogonal más corto entre sus dos extremos y rodea, con 1 mm de holgura, todo lo que no puede atravesar:

- los cuerpos de los módulos y de los mandos del frente;
- las zonas de empalmes y la del USB;
- las columnas y las paredes.

Sólo pasa por encima del convertidor y del portafusibles, que dejan 9 mm libres hasta la placa superior, y cuenta lo que sube y baja para hacerlo. Por encima del adaptador y de los empalmes no pasa, porque taparía tornillos y palancas.

Para cambiar de nivel usa las aberturas que la placa superior deja de 3 mm o más: el pasillo de la derecha, las muescas de las esquinas y la del jack.

Fuera de la caja, ventilador y luces suman la longitud de las rutas eléctricas de M12 desde la pared: 17 cm hasta el conector reservado del ventilador y de 36 a 51 cm hasta el principio de cada tramo de luz. El cable propio del ventilador, de 400 mm según su ficha, llega hasta ese conector.

**Longitud pedida** = recorrido × 1,15, más 10 mm por extremo porque las bornas no están medidas, 30 mm de reserva para poder volver a pelar y el pelado de los dos extremos: 11 mm en un empalme de palanca, según WAGO, y 6 mm supuestos en una borna. Los cortes se redondean a 5 mm y los latiguillos a 5 cm.

### Posiciones supuestas

Cada borna tiene una posición supuesta con una orientación declarada de su módulo. La lista de cortes la explica en palabras de montaje: por ejemplo, el módulo de relés va con el relé 1 al fondo y los contactos hacia el pasillo. Las bornas del adaptador siguen el orden de su ficha desde el extremo del USB. El paso de 3,5 mm entre bornas y el sitio de las dos masas adicionales también son supuestos.

### Empalmes y diodo

Cada empalme tiene ahora cara de entrada y capa dentro de su zona de P11. Las patillas del diodo, de 25,4 mm como mínimo según la ficha de Vishay, unen N12B y NVIN: sus entradas están a 16,9 mm y hacen falta 44,9 mm de los 50,8 disponibles.

## Si cabe

**Ocupación.** En cada celda por la que pasa un cable se cuentan los cables que cruzan la sección libre del paso: su ancho por el alto que queda sobre la placa o sobre el módulo bajo. Ningún paso supera el 40 % de su sección.

| Paso | Cables | Ocupación |
| --- | --- | --- |
| Pasillo detrás del adaptador, nivel superior | 17 | 17 % |
| Entre relés y portafusibles, nivel inferior | 5 | 10 % |
| Muesca trasera izquierda, entre niveles | 3 | 12 % |
| Ventana de servicio | 8 | 1 % |

El pasillo de 7 mm detrás del adaptador lleva casi todo lo que cruza de un lado a otro: las ocho luces, el ventilador y la alimentación del Nano.

**Sitio para doblar.** Cada cable sale recto de su borna o entra recto en su empalme. Hasta el primer obstáculo necesita su radio de curva, que se toma como dos diámetros, más un diámetro.

- Portafusibles delante: 6,5 mm libres, de 6,0 necesarios.
- Divisor: 5,5 mm libres, de 4,8 necesarios.
- Convertidor: 6,0 mm libres en los dos extremos, de 4,8 necesarios.

Las distancias se miden desde la cara de la pieza con su envolvente supuesta centrada en su hueco.

**Puente del divisor.** Su pin S está a 2 mm de la pared del frente, así que el puente se enchufa desde arriba y vuelve sobre el módulo. Cabe bajo la tapa, 2 mm por debajo de la altura libre, y la malla de la tapa no tiene resaltes encima.

## Qué comprueba el flujo

- **Paredes de M12.** La ventana de servicio y el taladro de 5,2 mm del ventilador están abiertos en la malla de la caja. Las rutas exteriores de M12 empiezan en ellos.
- **Bornas.** Cada borna está en el borde de su hueco de P11 y dentro de su altura. Las del adaptador siguen el orden de la ficha. Hay cuatro masas.
- **Empalmes.** Cada empalme seco de Q8 está dentro de su zona, en su capa, con la entrada en el borde y sin solaparse con otro.
- **Trazado.** Cada uno de los 41 conductores tiene recorrido. Las dos patillas del diodo alcanzan y la rama de niebla queda sin trazar.
- **Holguras.** Cada salida tiene sitio para doblar, ningún paso supera la ocupación máxima y el puente vertical cabe bajo la tapa.
- **Coherencia con Q8.** Cada latiguillo y el diámetro de cada cable exterior coinciden con la lista de compra. El puente de 40 cm alcanza.

La prueba independiente recalcula aparte:

- las longitudes exteriores sobre el catálogo de M12;
- los dos huecos de la pared de M12, con rectas a través de la malla;
- que los recorridos son ortogonales, sólo cambian de nivel donde la placa superior está abierta y no atraviesan ningún cuerpo;
- la fórmula de cada longitud y el redondeo de cada corte y de cada latiguillo;
- el sitio de las cinco salidas más justas, calculado a mano.

Dieciséis inyecciones en carpetas temporales deben fallar:

- fuente alterada, fabricación liberada y una lectura en la configuración;
- un empalme fuera de su zona, dos empalmes solapados y un empalme con la entrada contra la columna;
- una borna fuera de su hueco y el adaptador fuera de orden;
- un diodo que no alcanza y el puente vertical contra la tapa;
- los niveles sin paso entre ellos, un taladro que M12 no tiene y una luz por el taladro del ventilador;
- un latiguillo distinto del de la lista, un puente corto y una ocupación excesiva.

## Límites

- **Bornas y latiguillos supuestos.** Ningún módulo está medido. Con las piezas en la mano cambia la posición de las bornas y, con ella, cada longitud: el margen de 10 mm por extremo cubre un error pequeño, no un módulo distinto.
- **Recorrido ideal.** El cable sigue el camino más corto por la planta. El 15 % de holgura cubre curvas y que los hilos no van por el eje; no cubre un mazo mal ordenado.
- **Diámetros supuestos.** Se toman 1,6 mm por hilo y 2,0 mm en los de 0,5 mm² de jack y portafusibles. Que las parejas de luz quepan en 2,4 mm depende del cable que traigan los conectores.
- **Fuera de la caja.** Se miden las rutas de M12, dibujadas para el arnés de E1; no se han vuelto a comprobar con estos cables. No se ha situado el sobrante del cable del ventilador.
- **Sin sujeción.** No se han dibujado bridas ni el orden del mazo, y sólo se ha estudiado el montaje con la tapa quitada.
- **Mismas zonas de empalmes.** Las masas siguen arriba a la izquierda, lejos del jack y del convertidor; de ahí salen los latiguillos más largos. Llevarlas abajo exigiría sitio para otro empalme de cinco vías, que P11 no tiene.

## Generación y comprobaciones

```sh
python3 gtwind.py estado
python3 gtwind.py arnes-modular --reproducir
```

Usa `.venv-cad` (numpy y trimesh). Las mallas de M12 se leen por su huella del catálogo y no se modifican. `--reproducir` extrae el ZIP, borra lo generado, repite todo y compara cinco artefactos deterministas.

## Próximos pasos

1. **Comprar** con las longitudes nuevas. Es decisión y acción del usuario.
2. **Al recibir cada pieza**, medir sus latiguillos y la posición de sus bornas y apuntarlo en un registro nuevo. Con esas medidas se repiten P11 y P12.
3. **Montaje seco** en la mesa, cortando los cables con la lista y comprobando cada longitud antes de pelar.
4. **Sujeción del mazo** y revisión de los recorridos exteriores de M12 con los cables reales.
