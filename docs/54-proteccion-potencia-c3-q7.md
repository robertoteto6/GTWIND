# Protección de potencia y fabricabilidad: candidato C3-Q7

12 de octubre de 2026. Añade a la placa de Q6 la protección que la electrónica declaraba pendiente —entrada de 12 V, rail de 5 V y tacómetro— y corrige los límites de fabricación que Q6 dejó anotados. **M12/N4 y C3-E1 siguen vigentes.** Q7 es un candidato independiente: conserva íntegros Q3–Q6, no cambia el circuito de corte ni el firmware y no conecta hardware. Niebla, carga seca y salida WDI deshabilitadas; fabricación no liberada.

## Qué cambia respecto a Q6

| Pendiente declarado | Solución candidata |
| --- | --- |
| Entrada sin protección de inversión | TPS26600 entre F12 y los fusibles de rama: bloquea hasta −60 V sin componentes añadidos. |
| Adaptador equivocado o sobretensión | El mismo interruptor corta por encima de 14,9 V nominales y por debajo de 9,2 V. |
| Sin límite electrónico ni arranque suave | Límite de 1,99 A nominales con enclavamiento térmico y rampa de salida de 2,2 ms. |
| Sin TVS | SMAJ26CA bidireccional entre el pad de entrada y GND. |
| Sobretensión del convertidor hacia Grove y lógica de 5 V | TPS25200 entre el TSR 1-2450 y `+5V_BUCK`: limita a 5,4 V y corta por encima de 7,6 V. |
| Tacómetro sin protección frente a 12 V | Serie de 10 kΩ (antes 1 kΩ) y zener BZX84-C5V1 en la entrada del Schmitt. |
| Planos unidos macizos a los pads pasantes | Alivio térmico en todos los pads pasantes; las vías siguen macizas. |
| Estrechamientos de los planos sin medir | Paso de cobre garantizado entre todos los terminales: 0,7 mm en GND y 0,8 mm en 3,3 V. |
| Corriente de las pistas sin comprobar | Ancho por corriente declarada; `LED_NEG_CONMUTADO` pasa de 0,18 a 0,5 mm. |
| Medidas sobre pads de resistencias | Ocho puntos de prueba nuevos, entre ellos GND, 5 V y la corriente total. |

El resto de la placa es el de Q6: sus 80 componentes siguen en la placa y sus 56 redes se conservan terminal a terminal, salvo los traslados y añadidos declarados; 46 no cambian en nada, entre ellas todas las del circuito de corte que Q6 comprobó contra el contrato Q4, a las que sólo se añaden puntos de prueba. Cambian de valor `RTACHS` y de sitio `RILIM`; nada más.

```
ENTRADA12 → F12 → J8 → TPS26600 → J9 → FFAN / FLED / FBUCK / FCTRL
FBUCK → TSR 1-2450 → TPS25200 → +5V_BUCK → TPS2553 → Grove
                                        └→ aislador PWM, puerta LED, supervisor de 5 V
```

## Entrada de 12 V

La placa no veía la entrada: recibía tres ramas ya fusibladas. Q7 hace pasar la corriente total por dos pads nuevos, **J8** (desde F12) y **J9** (hacia los cuatro fusibles de rama). F12 sigue aguas arriba y protege el cable hasta la placa.

| Función | Componentes | Valor calculado (mín / nom / máx) |
| --- | --- | --- |
| Corte por sobretensión, subida | 100 kΩ, 4,42 kΩ, 9,09 kΩ al 1 % | 14,34 / 14,86 / 15,58 V |
| Vuelta tras sobretensión | mismo divisor | 13,30 / 13,74 / 14,31 V |
| Arranque por subtensión | mismo divisor | 9,70 / 10,00 / 10,48 V |
| Corte por subtensión | mismo divisor | 8,92 / 9,24 / 9,62 V |
| Límite de corriente | 6,04 kΩ | 1,86 / 1,99 / 2,12 A |
| Rampa de salida | 22 nF | 2,2 ms; arranca hasta 328 µF sin llegar al límite |
| Monitor de corriente | 10 kΩ a RTN, TPIMON | 0,72 / 0,78 / 0,85 V/A |

Los umbrales combinan los extremos de ficha del comparador con la tolerancia de las resistencias. El rail estudiado (11–12,36 V) queda dentro con margen: no corta a 12,36 V y se recupera sola al volver a ese valor. El corte llega antes de 20 V, que es lo que soporta la entrada del TPS25200 si el convertidor falla en corto, y antes de los 21 V del Nano y los 24 V en que la puerta de `QFAN` alcanzaría su límite. **Las tensiones máximas del ventilador y de las tiras LED no están registradas: el corte no se contrasta con ellas.**

`MODE` va a RTN por 402 kΩ: ante una sobrecarga sostenida el interruptor limita la corriente y, si llega a su corte térmico, queda enclavado hasta retirar la alimentación. `SHDN` y `FLT` quedan sin conectar; la ficha lo admite y pide cautela al llevar `FLT` a lógica con la entrada invertida.

**RTN no es GND.** Es la referencia interna del interruptor; unirla a masa anula la protección de inversión y destruye el dispositivo con la entrada invertida. Las resistencias de ajuste, el condensador de rampa y la almohadilla térmica van a RTN; el pin GND y los condensadores de desacoplo, a masa. Las pruebas rechazan cualquier terminal común entre ambas redes.

El TVS no conduce hasta 26 V, por encima del corte, y limita a 42,1 V con 9,5 A (onda 10/1000 µs), dentro de los ±60 V del interruptor en ambos sentidos. No se ha definido qué sobretensión debe soportar la entrada.

## Rail de 5 V

El TPS25200 se añade aguas arriba; el TPS2553DBVR-1 de la rama Grove y su comportamiento, que Q2–Q6 analizan, no cambian. Con el convertidor sano (5,13 V como máximo calculado) no actúa. Si la salida sube, la limita entre 5,25 y 5,55 V; por encima de 6,8–8,45 V corta. Su límite de corriente, 1,11–1,30 A con 80,6 kΩ, queda por encima del de la rama Grove (0,565 A máx.), de modo que no interfiere con ella.

`EN` va a `+3V3_LOGICA`: no puede unirse a la entrada, que alcanzaría 12 V en el fallo que se quiere cubrir. El rail de 5 V sólo existe con la lógica alimentada, y el supervisor de 5 V existente, que mide después de la protección, baja PG cuando ésta corta. `FAULT` queda sin conectar. Las tensiones máximas de las cargas de 5 V no están registradas en las fichas del proyecto; no se afirma margen frente a ellas.

## Tacómetro

Una línea de tacómetro forzada a 12 V llegaba al Schmitt a través de 1 kΩ, por encima de los 5,5 V que admite su entrada. Con 10 kΩ y el zener la entrada queda en 5,4 V como máximo, con 0,76 mA. El nivel alto normal (3,88–4,36 V) no cambia en vacío. La ficha del zener sólo garantiza su fuga a 2 V: con ese dato el nivel supera el umbral de 2,0 V del Schmitt a 3,0 V de alimentación, pero el nivel alto real queda por medir. El filtro pasa de 1 a 10 µs.

## Placa

Se mantienen 85 × 30 mm, cuatro capas, la colocación de Q6 y sus reglas. 103 componentes y 321 pads; 2749 segmentos y 250 vías, nueve de ellas térmicas.

**Ancho por corriente.** Cada red de alimentación declara su corriente y su ancho; el calentamiento se calcula con IPC-2221 para cobre exterior de 35 µm supuestos, con 20 °C de criterio.

| Red | Corriente | Ancho | Calentamiento |
| --- | --- | --- | --- |
| `+12V_ENTRADA`, `+12V_PROTEGIDO` | 2,35 A | 1,0 mm | 9,6 °C |
| `+12V_BUCK` | 1,5 A | 0,5 mm | 10,9 °C |
| `+12V_LED`, `LED_NEG_CONMUTADO` | 1,0 A | 0,5 mm | 4,3 °C |
| `+12V_FAN_PRE_CORTE`, `+12V_FAN` | 0,5 A | 0,5 mm | 0,9 °C |
| `+5V_BUCK_BRUTO` | 1,3 A | 0,5 mm | 7,8 °C |
| `+5V_BUCK` | 1,3 A | 0,4 mm | 11,3 °C |
| `+5V_MIST` | 0,565 A | 0,3 mm | 2,7 °C |

Los dos caminos de carga del interruptor de entrada son cobre superior de 1 mm, sin vías, de menos de 4 mm de largo. Las derivaciones sin corriente de carga y los puentes de 0,7 mm entre pines contiguos pueden ser más finos; el análisis comprueba que los terminales de carga de cada red quedan unidos sin depender de ellos. Dos cuellos de 0,3 mm hasta pines de paso 0,65 mm del TPS25200 sí llevan carga: 18,2 °C calculados a 1,3 A.

**Planos.** KiCad une ahora cada pad pasante a su plano por radios de 0,4 mm con 0,3 mm de separación; las vías siguen macizas. Sobre el relleno real se estrecha el cobre hasta que algún terminal queda aislado: todos los terminales siguen unidos con pasos de 0,7 mm en GND y 0,8 mm en 3,3 V, frente a 0,3 mm de criterio. Cada pad pasante conserva al menos tres radios.

**Térmica del interruptor de entrada** (revisión del 13 de octubre). La almohadilla expuesta baja por nueve vías, a 1,1 mm como en el ejemplo de huella de la ficha, a un área de cobre RTN de 41,5 mm² en la cara inferior, bajo el integrado. Vías y área se reservan antes de rutear: ninguna pista ni vía ajena entra en ellas. Ese cobre es RTN, no masa. Una estimación de orden de magnitud —dieléctrico de 0,2 mm hasta los planos, FR-4 a 0,3 W/m·K y 10 W/m²·K al aire, todo supuesto— da 82 °C/W sin vías ni cobre y 43 °C/W con ellos: unos 11 °C a 1 A y 48 °C en el límite máximo de 2,12 A, frente a 21 y 92 °C. No es una medida ni sustituye a la resistencia térmica de la ficha.

**DRC nativo** con todas las severidades, paridad con el esquema y sin exclusiones: cero infracciones, cero elementos sin conectar y cero diferencias. Los dos ERC, también a cero.

**Puntos de prueba.** TPGND, TP5V, TPIMON, TPPG, TPWDO, TPVAL, TPCUAL y TPEN, además del TP1 de Q6. J8 y J9 dan la tensión antes y después del interruptor.

El enrutador es el de Q6. Toma el ancho de cada red de la configuración, traza primero los enlaces declarados —que no se retiran— y trata un terminal fino como extremo, nunca como paso hacia otro.

## Datos de fabricante

Fichas y SHA-256 en `data/fuentes/c3-q7/`; valores, documento y sección en `data/fichas-proteccion-q7.json`. Fuentes primarias: [TPS26600](https://www.ti.com/lit/ds/symlink/tps2660.pdf), [TPS25200](https://www.ti.com/lit/ds/symlink/tps25200.pdf), [SMAJ26CA](https://www.vishay.com/docs/88390/smaj50a.pdf), [BZX84-C5V1](https://assets.nexperia.com/documents/data-sheet/BZX84_SER.pdf).

Las huellas HTSSOP-16, WSON-6 y SMA se trazan desde los planos de las fichas. La almohadilla térmica del TPS26600 se simplifica a su abertura expuesta de 3,3 × 3,3 mm.

El límite de corriente con 6,04 kΩ se calcula con la ecuación de la ficha y la tolerancia relativa de su fila de 5,36 kΩ: no es una fila garantizada.

## Límites

- **Térmica del interruptor de entrada.** A 1 A disipa 0,25 W; en el límite máximo, 1,1 W. Las vías y el cobre RTN inferior le dan un camino de calor, pero la cifra es una estimación con apilado supuesto: no incluye el reparto en los planos, la caja cerrada ni el calor de otros componentes, y la resistencia de la ficha (38,6 °C/W) sigue siendo la de su placa de ensayo. Las vías en la almohadilla, de 0,3 mm de taladro, pueden absorber estaño al soldar; hay que tratarlo con el fabricante. El consumo real de las ramas sigue sin medir.
- **Fórmula de pista.** Pista aislada en aire en reposo; no incluye el calor de los componentes ni la caja cerrada. El espesor de cobre y el metalizado de las vías son supuestos.
- **Perfil de fabricación.** Las reglas se contrastan con un perfil genérico supuesto de cuatro capas; no hay fabricante elegido ni apilado.
- **Arnés.** Los dos hilos de 2 A de J8 y J9 no tienen recorrido, conector ni mantenimiento comprobados en M12, igual que los hilos de Q3 y Q6.
- **Transitorios.** No se han modelado rampas, conexión en caliente, alimentación parcial ni la respuesta ante cortocircuito; el condensador de entrada queda a unos 2 mm del pad J8 y el de salida a 12 mm del pin.
- **Reset del controlador.** Sigue sin llegar a la placa, como en Q6.

Son comprobaciones de esquema, placa y cálculo. No acreditan umbrales, tiempos, temperaturas ni funcionamiento real.

## Generación y comprobaciones

```sh
python3 gtwind.py estado
python3 gtwind.py proteccion-potencia --reproducir
```

Usa `.venv-cad`, KiCad y Arduino CLI existentes; admite `GTWIND_KICAD_CLI`, `GTWIND_KICAD_PYTHON` y `GTWIND_ARDUINO_CLI`. No modifica Python global ni descarga herramientas.

El flujo rechaza fuentes alteradas, archiva el ZIP anterior con huella y borra las aprobaciones antes de regenerar. Rutea, normaliza huellas, ejecuta dos ERC y un DRC nativos sin exclusiones, calcula márgenes, cobre y planos, y comprueba la netlist que exporta KiCad frente a la declarada, cada pin frente a la tabla de su ficha y cada red de Q6 frente a Q6. Compila el firmware Q5 sin cambios para Nano y N16R8.

Diez inyecciones en carpetas temporales deben fallar: fuente alterada, JSON inválido, herramienta ausente, WDI habilitado, RTN unido a masa, divisor de sobretensión debilitado, retorno de LED a 0,18 mm, vías térmicas recortadas, planos sin alivio térmico y ruteo sin retiradas. `--reproducir` extrae el ZIP, borra lo generado, repite todo y compara nueve artefactos deterministas.

## Próximos pasos

Decidir si Q7 pasa a ser la base de la electrónica. Antes de cualquier pedido: elegir fabricante y revisar apilado, reglas y vías en almohadilla, y registrar las tensiones máximas de ventilador, LED y cargas de 5 V. Después, y sólo con autorización, medir en banco con carga seca los umbrales, el límite, la rampa, la temperatura del interruptor y el consumo total por TPIMON, junto a los ensayos de corte preparados en Q4. El recorrido de los hilos nuevos en M12 sigue pendiente.
