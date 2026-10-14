# Conexiones · C3-Q8

Generado desde `data/electronica-modular-q8.json`; el esquema está en `esquema-cableado.svg`. Cada fila es un conductor con sus dos extremos. «Hilo propio» es el cable o la patilla que la pieza ya trae: se pela y va directo a la borna o al empalme; en un puente hembra-macho el lado hembra va al pin. Las corrientes son nominales calculadas, no medidas.

## Piezas

| Id | Pieza |
| --- | --- |
| JDC | Jack hembra de panel con cables |
| F12 | Portafusibles en línea y fusible de entrada |
| DCTRL | Diodo de la alimentación del Nano |
| U5 | Convertidor de 12 V a 5 V |
| ADP | Adaptador de bornas para Nano |
| KREL | Módulo de cuatro relés |
| VSEN | Módulo divisor de tensión |
| FAN | Ventilador y alargador de cuatro pines |
| LED | Tira LED de 12 V y conectores de clip |
| POT | Potenciómetro de panel con cables |
| BUTTON | Pulsador con cables |
| MIST | Kit de atomización Grove |
| FMIST | Portafusibles en línea y fusible del atomizador |

## Etapa A · Entrada de 12 V y convertidor de 5 V

| Cable | De | A | Tipo | Color | Red | Corriente |
| --- | --- | --- | --- | --- | --- | --- |
| C49 | JDC · latiguillo + | Empalme NENT (WAGO 221-412) | Hilo propio | — | +12V_ENTRADA | 1,13 A |
| C01 | F12 · latiguillo A | Empalme NENT (WAGO 221-412) | Hilo propio | — | +12V_ENTRADA | 1,13 A |
| C02 | F12 · latiguillo B | Empalme N12A (WAGO 221-415) | Hilo propio | — | +12V_BUS | 1,13 A |
| C03 | U5 · latiguillo IN+ | Empalme N12A (WAGO 221-415) | Hilo propio | — | +12V_BUS | 0,37 A |
| C11 | JDC · latiguillo - | Empalme NGA (WAGO 221-415) | Hilo propio | — | GND | 1,13 A |
| C12 | U5 · latiguillo IN- | Empalme NGA (WAGO 221-415) | Hilo propio | — | GND | 0,37 A |
| C13 | U5 · latiguillo OUT- | Empalme NGA (WAGO 221-415) | Hilo propio | — | GND | 0,65 A |
| C26 | U5 · latiguillo OUT+ | Empalme N5 (WAGO 221-413) | Hilo propio | — | +5V | 0,65 A |

## Etapa B · Alimentación del Nano

| Cable | De | A | Tipo | Color | Red | Corriente |
| --- | --- | --- | --- | --- | --- | --- |
| C06 | Empalme N12A (WAGO 221-415) | Empalme N12B (WAGO 221-413) | Cable AWG22 | rojo | +12V_BUS | 0,10 A |
| C08 | DCTRL · patilla A | Empalme N12B (WAGO 221-413) | Hilo propio | — | +12V_BUS | 0,10 A |
| C09 | DCTRL · patilla K | Empalme NVIN (WAGO 221-412) | Hilo propio | — | VIN_CTRL | 0,10 A |
| C10 | Empalme NVIN (WAGO 221-412) | ADP · borna VIN | Cable AWG22 | rojo | VIN_CTRL | 0,10 A |
| C14 | Empalme NGA (WAGO 221-415) | ADP · borna GND1 | Cable AWG22 | negro | GND | 0,10 A |

## Etapa C · Módulo de relés

| Cable | De | A | Tipo | Color | Red | Corriente |
| --- | --- | --- | --- | --- | --- | --- |
| C15 | Empalme NGA (WAGO 221-415) | Empalme NGB (WAGO 221-415) | Cable AWG22 | negro | GND | 1,31 A |
| C16 | Empalme NGB (WAGO 221-415) | KREL · borna DC- | Cable AWG22 | negro | GND | 0,25 A |
| C27 | Empalme N5 (WAGO 221-413) | KREL · borna DC+ | Cable AWG22 | naranja | +5V | 0,25 A |
| C28 | Empalme N5 (WAGO 221-413) | KREL · borna COM3 | Cable AWG22 | naranja | +5V | 0,40 A |
| C04 | Empalme N12A (WAGO 221-415) | KREL · borna COM1 | Cable AWG22 | rojo | +12V_BUS | 0,33 A |
| C05 | Empalme N12A (WAGO 221-415) | KREL · borna COM2 | Cable AWG22 | rojo | +12V_BUS | 0,33 A |

## Etapa D · Lectura del bus de 12 V

| Cable | De | A | Tipo | Color | Red | Corriente |
| --- | --- | --- | --- | --- | --- | --- |
| C07 | Empalme N12B (WAGO 221-413) | VSEN · borna VCC | Cable AWG22 | rojo | +12V_BUS | señal |
| C23 | VSEN · borna GND | ADP · borna GND4 | Cable AWG22 | negro | GND | señal |
| C42 | VSEN · pin S | ADP · borna A1 | Puente hembra-macho | blanco | BUS_SENSE | señal |

## Etapa E · Mandos: relés, pulsador y ajuste

| Cable | De | A | Tipo | Color | Red | Corriente |
| --- | --- | --- | --- | --- | --- | --- |
| C35 | ADP · borna D5 | KREL · borna IN1 | Cable AWG22 | azul | PERMISO_FAN | señal |
| C36 | ADP · borna D4 | KREL · borna IN2 | Cable AWG22 | amarillo | LUZ_MANDO | señal |
| C39 | BUTTON · latiguillo 1 | ADP · borna D2 | Hilo propio | — | PULSADOR | señal |
| C25 | BUTTON · latiguillo 2 | ADP · borna GND3 | Hilo propio | — | GND | señal |
| C24 | POT · latiguillo GND | ADP · borna GND2 | Hilo propio | — | GND | señal |
| C40 | POT · latiguillo OUT | ADP · borna A0 | Hilo propio | — | AJUSTE | señal |
| C41 | POT · latiguillo VCC | ADP · borna 3V3 | Hilo propio | — | +3V3 | señal |

## Etapa F · Ventilador

| Cable | De | A | Tipo | Color | Red | Corriente |
| --- | --- | --- | --- | --- | --- | --- |
| C29 | FAN · latiguillo 2_12V | KREL · borna NO1 | Hilo propio | — | +12V_FAN | 0,33 A |
| C17 | FAN · latiguillo 1_GND | Empalme NGB (WAGO 221-415) | Hilo propio | — | GND | 0,33 A |
| C37 | FAN · latiguillo 4_PWM | ADP · borna D9 | Hilo propio | — | PWM_FAN | señal |
| C38 | FAN · latiguillo 3_TACH | ADP · borna D7 | Hilo propio | — | TACH | señal |

## Etapa G · Luces

| Cable | De | A | Tipo | Color | Red | Corriente |
| --- | --- | --- | --- | --- | --- | --- |
| C18 | Empalme NGB (WAGO 221-415) | Empalme NGL (WAGO 221-415) | Cable AWG22 | negro | GND | 0,33 A |
| C30 | KREL · borna NO2 | Empalme NLED (WAGO 221-415) | Cable AWG22 | rojo | +12V_LED | 0,33 A |
| C31 | LED · latiguillo 1+ | Empalme NLED (WAGO 221-415) | Hilo propio | — | +12V_LED | 0,08 A |
| C32 | LED · latiguillo 2+ | Empalme NLED (WAGO 221-415) | Hilo propio | — | +12V_LED | 0,08 A |
| C33 | LED · latiguillo 3+ | Empalme NLED (WAGO 221-415) | Hilo propio | — | +12V_LED | 0,08 A |
| C34 | LED · latiguillo 4+ | Empalme NLED (WAGO 221-415) | Hilo propio | — | +12V_LED | 0,08 A |
| C19 | LED · latiguillo 1- | Empalme NGL (WAGO 221-415) | Hilo propio | — | GND | 0,08 A |
| C20 | LED · latiguillo 2- | Empalme NGL (WAGO 221-415) | Hilo propio | — | GND | 0,08 A |
| C21 | LED · latiguillo 3- | Empalme NGL (WAGO 221-415) | Hilo propio | — | GND | 0,08 A |
| C22 | LED · latiguillo 4- | Empalme NGL (WAGO 221-415) | Hilo propio | — | GND | 0,08 A |

## Rama de niebla · NO INSTALAR

**Estos conductores no se montan.** La niebla está deshabilitada y sin autorizar: el mando D3 → IN3 queda sin cable, de modo que el relé 3 no puede cerrar aunque el programa fallara.

| Cable | De | A | Tipo | Color | Red | Corriente |
| --- | --- | --- | --- | --- | --- | --- |
| C43 | ADP · borna D3 | KREL · borna IN3 | Cable AWG22 | blanco | NIEBLA_MANDO | señal |
| C44 | FMIST · latiguillo A | KREL · borna NO3 | Hilo propio | — | +5V_MIST_FUS | 0,40 A |
| C45 | FMIST · latiguillo B | Empalme NMIST (WAGO 221-413) | Hilo propio | — | +5V_MIST | 0,40 A |
| C46 | MIST · latiguillo VCC | Empalme NMIST (WAGO 221-413) | Hilo propio | — | +5V_MIST | 0,40 A |
| C47 | MIST · latiguillo SIG | Empalme NMIST (WAGO 221-413) | Hilo propio | — | +5V_MIST | señal |
| C48 | MIST · latiguillo GND | Empalme NGB (WAGO 221-415) | Hilo propio | — | GND | 0,40 A |

## Empalmes

| Empalme | Modelo | Red | Posiciones | Conductores |
| --- | --- | --- | --- | --- |
| NENT | 221-412 | +12V_ENTRADA | 2 de 2 | C01, C49 |
| N12A | 221-415 | +12V_BUS | 5 de 5 | C02, C03, C04, C05, C06 |
| N12B | 221-413 | +12V_BUS | 3 de 3 | C06, C07, C08 |
| NVIN | 221-412 | VIN_CTRL | 2 de 2 | C09, C10 |
| NGA | 221-415 | GND | 5 de 5 | C11, C12, C13, C14, C15 |
| NGB | 221-415 | GND | 5 de 5 | C15, C16, C17, C18, C48 |
| NGL | 221-415 | GND | 5 de 5 | C18, C19, C20, C21, C22 |
| N5 | 221-413 | +5V | 3 de 3 | C26, C27, C28 |
| NLED | 221-415 | +12V_LED | 5 de 5 | C30, C31, C32, C33, C34 |
| NMIST | 221-413 | +5V_MIST | 3 de 3 | C45, C46, C47 |

## Bornas del Nano

| Función | Borna del adaptador | GPIO | Red | Va a |
| --- | --- | --- | --- | --- |
| Pulsador | D2 | 5 | PULSADOR | BUTTON · latiguillo 1 |
| Niebla | D3 | 6 | NIEBLA_MANDO | KREL · borna IN3 |
| Luz | D4 | 7 | LUZ_MANDO | KREL · borna IN2 |
| Permiso fan | D5 | 8 | PERMISO_FAN | KREL · borna IN1 |
| Tacometro | D7 | 10 | TACH | FAN · latiguillo 3_TACH |
| Pwm | D9 | 18 | PWM_FAN | FAN · latiguillo 4_PWM |
| Ajuste | A0 | 1 | AJUSTE | POT · latiguillo OUT |
| Bus | A1 | 2 | BUS_SENSE | VSEN · pin S |

No usar las bornas que en el Nano ESP32 tienen otra función que la serigrafiada: AREF (posición 3) es BOOT0, VUSB (posición 12) es VBUS, RST (posición 13) es BOOT1. El RST del lado digital sí es el reinicio.

## Terminales que quedan sin conectar

| Pieza | Terminales |
| --- | --- |
| KREL | IN4, COM4, NO4, NC1, NC2, NC3, NC4 |
| VSEN | +, - |
| MIST | NC |
