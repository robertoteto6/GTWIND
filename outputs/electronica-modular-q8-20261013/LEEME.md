# Electrónica modular sin soldadura: candidato C3-Q8

13 de octubre de 2026. El usuario decidió ese día construir la electrónica con **módulos comerciales, sin placa propia y sin soldar**, para montarla una sola persona comprando en AliExpress o tiendas parecidas. Q8 es ese camino: define qué comprar, cómo se cablea y qué programa lleva. **M12/N4 y C3-E1 siguen vigentes** como referencia registrada; Q8 es un candidato y no las sustituye hasta tener alojamiento en M12 y comprobaciones propias. Las placas de Q3 a Q7 se conservan íntegras, pero dejan de ser el camino de construcción. No se ha comprado, montado ni programado nada. Niebla deshabilitada; fabricación no liberada.

Revisado el 14 de octubre de 2026: jack, potenciómetro y pulsador pasan a ser piezas de panel con sus cables ya montados, para los taladros que M12 tiene en el frente de la base. El circuito no cambia. Más tarde, el mismo día, [C3-P12](57-arnes-modular-c3-p12.md) trazó cada cable en la caja: la lista de compra pide desde entonces la longitud mínima del cable de siete piezas y un puente de 40 cm en lugar de 20.

[Lista de compra](../outputs/electronica-modular-q8-20261013/lista-compra.md) · [Conexiones](../outputs/electronica-modular-q8-20261013/conexiones.md) · [Esquema de cableado](../outputs/electronica-modular-q8-20261013/esquema-cableado.svg) · [Puesta en marcha](../outputs/electronica-modular-q8-20261013/puesta-en-marcha.md)

## Qué se monta

```
Fuente 12 V → jack de panel → fusible 2 A → bus de 12 V   ─┬─ relé 1 → ventilador (PWM y tacómetro directos al Nano)
                                                           ├─ relé 2 → cuatro tramos de tira LED
                                                           ├─ convertidor fijo 12→5 V ─┬─ bobinas de los relés
                                                           │                           └─ relé 3 → fusible 1 A → atomizador (no instalar)
                                                           ├─ diodo 1N5819 → VIN del Nano ESP32
                                                           └─ divisor 5:1 → entrada A1 del Nano
```

| Pieza | Qué es | Cómo se conecta |
| --- | --- | --- |
| MCU + ADP | Arduino Nano ESP32 con pines, enchufado en el adaptador de bornas de Arduino | Zócalo y bornas de tornillo |
| KREL | Módulo de cuatro relés de 5 V, disparo a nivel alto | Bornas |
| U5 | Convertidor encapsulado de 12 V a 5 V fijos | Sus cuatro cables, a empalmes |
| VSEN | Módulo divisor de tensión de 0 a 25 V | Bornas y un pin |
| JDC, F12 | Jack hembra de panel con sus cables y portafusibles en línea | Sus cables, a empalmes |
| DCTRL | Diodo 1N5819 | Sus patillas, entre dos empalmes |
| FAN | ARCTIC P12 Pro PST con un alargador de 4 pines cortado y pelado | Hilos del alargador |
| LED | Tira de 12 V en cuatro tramos con conectores de clip | Hilos de los clips |
| POT, BUTTON | Potenciómetro y pulsador de panel, con sus cables | Sus cables, a las bornas del adaptador |
| MIST, FMIST | Kit Grove de Seeed y su fusible | No se instalan |

Las uniones entre varios hilos se hacen con diez empalmes de palanca WAGO 221; el resto del cable es de 0,33 mm² (AWG22) entre bornas. En total, 49 conductores y 18 redes, de los que 32 son los cables o patillas que las piezas ya traen. Sólo queda un puente hembra-macho, el de la lectura del bus.

## Mandos de panel

Jack, potenciómetro y pulsador van en la pared frontal de la base, en los taladros que M12 ya tiene: dos de 8,3 mm y uno de 16,2 mm. Sueltas, las tres piezas de panel traen patillas para soldar; por eso se piden **con sus cables ya montados**, de la longitud que calcula C3-P12, y el flujo rechaza cualquier otro terminal en ellas.

- El jack sustituye al adaptador de jack a bornas: no tenía dónde sujetarse. Su cable positivo se une al del portafusibles en un empalme nuevo de dos vías, NENT, y el negativo va directo al empalme de masa.
- El potenciómetro deja de ser un módulo con pines: sus tres cables van a las bornas 3V3, A0 y GND del adaptador.
- El pulsador no cambia de conexión.

La lista de compra da a cada uno la rosca, el taladro, el espesor de panel que debe admitir el cuerpo y el fondo máximos que [C3-P11](56-alojamiento-modular-c3-p11.md) le reserva tras la pared y la longitud de cable que pide su recorrido: 35 cm el jack y 15 cm el potenciómetro y el pulsador.

## Qué cambia respecto a C3-E1

**Se conserva** el fusible de entrada de 2 A, el diodo entre el bus y VIN del Nano, el convertidor de 5 V independiente, el corte del positivo del ventilador y el ciclo del programa con su cancelación y su fallo enclavado. Los siete GPIO que comparten las dos revisiones no se mueven.

**Cambia:**

- Ventilador, luz y atomizador se conmutan con relés. Sus entradas se activan a nivel alto, así que con el Nano apagado, en reinicio o sin programa los tres quedan abiertos.
- El PWM y el tacómetro del ventilador van directos al Nano. El PWM deja de estar invertido y el tacómetro usa la resistencia interna a 3,3 V.
- No hay supervisores: el programa lee el bus de 12 V por un divisor y sólo permite el ciclo dentro de una ventana.
- El atomizador se gobierna cortando sus 5 V con el relé 3, con la señal unida a la alimentación. Así no depende del umbral lógico de su entrada, que Seeed no publica.

**Se pierde**, y conviene saberlo antes de elegir este camino:

- Los fusibles por rama: queda el de entrada, que protege todo el cable de 0,33 mm².
- El limitador de corriente del atomizador; en su lugar hay un fusible de 1 A.
- El corte por hardware cuando falla una tensión: ahora lo decide el programa.
- El filtro y el Schmitt del tacómetro.
- El corte de niebla independiente del programa de Q6 y la protección de inversión, sobretensión y transitorios de Q7. Un adaptador con la polaridad invertida daña el convertidor: se comprueba con el multímetro antes de conectar nada.

## Programa

`firmware/gtwind_c3_q8/` parte del programa vigente. `control.h`, `boton.h` y `alimentacion.h` son los de C3-E1 byte a byte, y el flujo lo comprueba: el ciclo de 3 s de arranque, 20 s de efecto y 7 s de despejado, la cancelación y el reconocimiento de fallos no cambian. `HABILITAR_NIEBLA` sigue en `false`.

| Función | Borna | GPIO | Va a |
| --- | --- | --- | --- |
| Pulsador a GND | D2 | 5 | Pulsador |
| Mando de niebla | D3 | 6 | Entrada 3 de los relés; sin cable |
| Luz | D4 | 7 | Entrada 2 de los relés |
| Permiso del ventilador | D5 | 8 | Entrada 1 de los relés |
| Tacómetro | D7 | 10 | Pin 3 del ventilador |
| PWM a 25 kHz | D9 | 18 | Pin 4 del ventilador |
| Ajuste | A0 | 1 | Cursor del potenciómetro |
| Lectura del bus | A1 | 2 | Salida del divisor |

D8/GPIO17, que en E1 recibía la señal de alimentación válida, queda libre. Lo nuevo está en `modular.h`:

- **Ventana del bus.** El bus vale entre 9,5 y 14,5 V calculados. Tres lecturas seguidas fuera, unos 3 ms, lo dan por malo; hacen falta cien seguidas dentro para darlo otra vez por bueno. Un bus fuera de ventana durante el ciclo abre los relés y enclava el fallo, igual que la señal de alimentación de E1.
- **PWM sin invertir**, con los extremos de 0 y 100 % como niveles fijos.
- **LED de la placa** como indicador: destello corto en reposo, fijo durante el ciclo y dos, tres o cuatro destellos tras un fallo de giro, de control o de alimentación.

Wi-Fi y Bluetooth no se inician. El adaptador de bornas rotula tres posiciones con un nombre que en el Nano ESP32 es otra cosa (AREF es BOOT0, VUSB es VBUS y el RST del lado analógico es BOOT1): no se usan.

## La ventana del bus

El divisor es de un módulo genérico sin ficha y el ADC se usa con su calibración de fábrica: se suponen ±5 % y ±3 %. Con esas tolerancias el corte real cae entre 8,8 y 10,3 V por abajo y entre 13,4 y 15,7 V por arriba. El rail estudiado en E1 (11–12,36 V) queda dentro con 0,7 V de margen inferior y 1,0 V superior. El umbral alto se lee a 2,9 V en el pin, por debajo de los 3,1 V que mide el ADC, y el corte llega antes de los 16,5 V a partir de los cuales el divisor daría más de 3,3 V, y de los 21 V que admite VIN.

**Las tensiones máximas del ventilador y de la tira LED no están registradas: la ventana no se contrasta con ellas.** Tampoco es una protección de entrada: el convertidor y el Nano reciben la tensión de la fuente esté o no en ventana; lo que el programa evita es cerrar los relés.

## Qué comprueba el flujo

**Cableado.** La configuración declara por separado las redes y los conductores. El flujo reconstruye las redes a partir de los conductores y exige que coincidan: cada terminal con un solo conductor, cada empalme dentro de sus posiciones, cada tipo de cable con el tipo de terminal que admite y ninguna red con bucles. Una prueba aparte repite la conectividad por otro método contra una tabla escrita a mano.

**Tensiones.** Ningún terminal queda en una red por encima de lo que tolera, y ninguna borna de señal del Nano comparte red con un terminal de 5 o 12 V. Los dos pines del ventilador que pueden imponer tensión propia quedan declarados con su medida pendiente.

**Corrientes.** Con los consumos nominales declarados, la fuente entrega 0,90 A en el montaje seco y 1,13 A con la rama de niebla: el 57 % del fusible. El rail de 5 V lleva 0,65 A. El conductor más cargado es el puente de masa entre empalmes, con 1,31 A frente a los 3 A admitidos. La corriente que vuelve por masa se calcula aparte y coincide con la de entrada.

**Mandos.** Jack, potenciómetro y pulsador declaran taladro, rosca, cuerpo, fondo y panel, y todos sus terminales son cables propios. El contorno del adaptador de bornas es el de su ficha.

**Fases.** Los seis conductores que llegan al atomizador están marcados como rama de niebla y los documentos los listan aparte con «no instalar».

**Programa.** Los ajustes del sketch se contrastan con la configuración en cada ejecución. 23 historias en el ordenador recorren la ventana del bus, el ciclo seco, la cancelación, la pérdida y vuelta del bus, la falta de giro, la pausa de control, el botón y el indicador. Los perfiles Nano ESP32 y N16R8 compilan.

## Datos de fabricante

Valores, documento y sección en `data/fichas-modular-q8.json`; PDF con SHA-256 en `data/fuentes/c3-q8/`. Fuentes primarias: [Nano ESP32](https://docs.arduino.cc/resources/datasheets/ABX00083-datasheet.pdf), [adaptador de bornas](https://docs.arduino.cc/resources/datasheets/ASX00037_ASX00037-3P-datasheet.pdf), [ARCTIC P12 Pro PST](https://www.arctic.de/media/2c/de/c6/1750758983/Spec_Sheet_P12_Pro_PST_EN.pdf), [Seeed Grove](https://wiki.seeedstudio.com/Grove-Water_Atomization/), [1N5819](https://www.vishay.com/docs/88525/1n5817.pdf) y [WAGO 221](https://www.wago.com/global/installation-terminal-blocks-and-connectors/splicing-connector-with-levers/p/221-413).

La ficha de ARCTIC da 12 V, 0,33 A, parada por debajo del 5 % de PWM y el orden de los pines; no da el nivel del PWM ni el tipo de salida del tacómetro. La ficha del adaptador no incluye el Nano ESP32 en su tabla de placas compatibles; la correspondencia de bornas se ha contrastado posición a posición con la tabla de pines del Nano. Publica su contorno, 70 × 50,5 mm, y sus cuatro taladros de fijación, pero no su altura. El calibre que admiten sus bornas es dato de distribuidor.

Relés, convertidor, divisor, portafusibles, jack, potenciómetro, pulsador, tira y clips son genéricos sin ficha. Sus requisitos de compra y su comprobación al recibirlos están en la lista de compra y en la puesta en marcha.

## Límites

- **Sin hardware.** Nada de esto se ha montado. Las comprobaciones son de configuración, documentos, lógica en el ordenador y compilación.
- **Relés con 3,3 V.** Muchos módulos de 5 V no se activan con 3,3 V. Se exige en la compra y se prueba antes de cablear las cargas; si falla, el módulo no sirve.
- **Tacómetro.** Sin filtro ni Schmitt, con una resistencia interna débil y al lado del hilo de PWM. Si capta ruido, el programa lo toma por un giro inválido y enclava fallo; no se ha medido.
- **Nivel del PWM.** Se supone el de los ventiladores de cuatro hilos, hasta 5,25 V en vacío. El relé garantiza que el ventilador sólo tiene tensión con el Nano gobernando el pin; la lectura queda pendiente.
- **Hilos propios.** La sección de los cables del convertidor, portafusibles, alargador, clips y cable Grove no se conoce hasta recibirlos. Doce de ellos llevan más de 0,1 A.
- **Tira LED.** No se ha comprobado que la tira de E1 admita conectores de clip. Tira y clips se compran a juego, de 6 mm de ancho o menos.
- **Alojamiento.** Con envolventes supuestas, los módulos ocupan el 97 % de la planta exterior de la caja seca de M12: no caben en un nivel. [C3-P11](56-alojamiento-modular-c3-p11.md) plantea una bandeja de dos niveles en esa caja y da a relés, adaptador, convertidor, divisor y portafusibles de entrada la medida máxima que figura en la lista de compra, y a los tres mandos su cuerpo máximo; relés y adaptador con el Nano quedan sin margen de altura. El portafusibles del atomizador no tiene sitio en la bandeja. [C3-P12](57-arnes-modular-c3-p12.md) traza cada cable por esa bandeja y por las rutas de M12 y fija cuánto deben medir los cables de jack, portafusibles, convertidor, mandos, alargador del ventilador y conectores de la tira LED.
- **Mandos con cables.** Jack y potenciómetro de panel se venden sobre todo con patillas para soldar; no se ha comprobado cuánta oferta hay con los cables montados ni la sección de esos cables. El del jack lleva toda la corriente de entrada y debe medir 35 cm. Tampoco se ha comprobado que haya conectores de clip con 90 cm de cable: la alternativa sin soldar es un conector de clip a cable suelto.
- **Ruido de relés.** Cada ciclo se oye al empezar y al acabar.
- **Banco N16R8.** El perfil compila, pero su placa sigue sin identificar; vale lo dicho en E1.

## Generación y comprobaciones

```sh
python3 gtwind.py estado
python3 gtwind.py electronica-modular --reproducir
```

Usa la biblioteca estándar de Python, el compilador de C++ del sistema y Arduino CLI con el core ESP32 existentes; admite `GTWIND_ARDUINO_CLI` y `GTWIND_CXX`. No instala nada, no enumera puertos y no carga ninguna placa.

El flujo rechaza fuentes alteradas, archiva el ZIP anterior con huella y borra las aprobaciones antes de regenerar. Dieciocho inyecciones en carpetas temporales deben fallar, entre ellas: 12 V llevados a una borna del Nano, un potenciómetro con patillas para soldar, el mando de niebla dentro del montaje seco, un empalme saturado, un puente fino en un conductor de potencia, un fusible mayor que lo que admite el cable, el ventilador sin relé, un terminal para soldar, una ventana que corta dentro del rail, el PWM invertido, un GPIO cambiado y una lectura escrita en la configuración. `--reproducir` extrae el ZIP, borra lo generado, repite todo y compara diez artefactos deterministas.

## Próximos pasos

1. **Comprar**, respetando la medida máxima de cada pieza. Es decisión y acción del usuario; la lista no tiene precios cotizados.
2. **Comprobar cada pieza al recibirla** y apuntar las lecturas en una copia de la plantilla, sobre todo los dos pines del ventilador, la prueba de los relés con 3,3 V y las medidas de cada módulo.
3. **Montaje seco** por etapas y prueba del ciclo sin niebla.
4. **Cerrar el alojamiento de C3-P11 y los recorridos de C3-P12** con las medidas reales de cada pieza.
5. **Niebla**, sólo con autorización expresa: revisión del programa, rama del atomizador y su prueba.
