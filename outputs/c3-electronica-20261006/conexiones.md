# C3-E1 · Conexiones y polaridad

[Guía completa](../../docs/28-electronica-compacta-c3.md) · [Placa](esquema-placa.pdf) · [Sistema](esquema-sistema.pdf) · [Alimentación](arquitectura.svg)

## Pads de placa

Vista desde componentes: X hacia la derecha, Y hacia abajo; origen local (0,0). Coordenadas en mm. J1–J5 son pads cableables, no conectores comerciales certificados. Pin 1 por coordenada, nunca por color del hilo. El arnés H tiene otra nomenclatura.

| Grupo | Ref. KiCad | Pad | Red | X | Y | Destino lógico |
| --- | --- | --- | --- | --- | --- | --- |
| JMCU | J1 | 1 | GND | 82.00 | 4.00 | MCU:GND |
| JMCU | J1 | 2 | +3V3_LOGICA | 82.00 | 6.54 | MCU:3V3 |
| JMCU | J1 | 3 | MIST_MANDO | 82.00 | 9.08 | MCU:D3 |
| JMCU | J1 | 4 | LED_MANDO | 82.00 | 11.62 | MCU:D4 |
| JMCU | J1 | 5 | FAN_PERMISO | 82.00 | 14.16 | MCU:D5 |
| JMCU | J1 | 6 | TACH_LOGICA | 82.00 | 16.70 | MCU:D7 |
| JMCU | J1 | 7 | PG_LOGICA | 82.00 | 19.24 | MCU:D8 |
| JMCU | J1 | 8 | PWM_MANDO_INVERTIDO | 82.00 | 21.78 | MCU:D9 |
| JFAN | J2 | 1 | GND | 52.00 | 27.00 | FAN:1 |
| JFAN | J2 | 2 | +12V_FAN | 54.54 | 27.00 | FAN:2 |
| JFAN | J2 | 3 | TACH_RAW | 57.08 | 27.00 | FAN:3 |
| JFAN | J2 | 4 | PWM_FAN | 59.62 | 27.00 | FAN:4 |
| JMIST | J3 | 1 | GND | 24.00 | 27.00 | GROVE:GND |
| JMIST | J3 | 2 | +5V_MIST | 26.54 | 27.00 | GROVE:VCC |
| JMIST | J3 | 3 | MIST_SIG | 29.08 | 27.00 | GROVE:SIG |
| JPOWER | J4 | 1 | GND | 3.00 | 15.00 | ENTRADA12:- |
| JPOWER | J4 | 2 | +12V_FAN_PRE_CORTE | 3.00 | 17.54 | FFAN:salida |
| JPOWER | J4 | 3 | +12V_BUCK | 3.00 | 20.08 | FBUCK:salida |
| JPOWER | J4 | 4 | +12V_LED | 3.00 | 22.62 | FLED:salida |
| JLEDPCB | J5 | 1 | +12V_LED | 9.00 | 27.00 | HLEDSTAR:2 |
| JLEDPCB | J5 | 2 | LED_NEG_CONMUTADO | 11.54 | 27.00 | HLEDSTAR:1 |

## Interfaces del arnés

Asignaciones lógicas del diseño. Los alojamientos, contactos, llaves, numeración física y colores comerciales quedan pendientes de identificar/medir. HMCU se corresponde uno a uno con J1; HPOWER con J4. HCTRL, potenciómetro y pulsador van directamente al controlador.

| Interfaz | Terminal lógico | Red / polaridad |
| --- | --- | --- |
| H12 | 1 | GND |
| H12 | 2 | +12V_PRE_F12 |
| HGROVE | 1 | GND |
| HGROVE | 2 | +5V_MIST |
| HGROVE | 3 | MIST_SIG |
| HGROVE | 4 | NC |
| HLED1 | 1 | LED_NEG_CONMUTADO |
| HLED1 | 2 | +12V_LED |
| HLED1 | 3 | NC |
| HLED1 | 4 | NC |
| HLED2 | 1 | LED_NEG_CONMUTADO |
| HLED2 | 2 | +12V_LED |
| HLED2 | 3 | NC |
| HLED2 | 4 | NC |
| HLED3 | 1 | LED_NEG_CONMUTADO |
| HLED3 | 2 | +12V_LED |
| HLED3 | 3 | NC |
| HLED3 | 4 | NC |
| HLED4 | 1 | LED_NEG_CONMUTADO |
| HLED4 | 2 | +12V_LED |
| HLED4 | 3 | NC |
| HLED4 | 4 | NC |
| HMCU | 1 | GND |
| HMCU | 2 | +3V3_LOGICA |
| HMCU | 3 | MIST_MANDO |
| HMCU | 4 | LED_MANDO |
| HMCU | 5 | FAN_PERMISO |
| HMCU | 6 | TACH_LOGICA |
| HMCU | 7 | PG_LOGICA |
| HMCU | 8 | PWM_MANDO_INVERTIDO |
| HPOWER | 1 | GND |
| HPOWER | 2 | +12V_FAN_PRE_CORTE |
| HPOWER | 3 | +12V_BUCK |
| HPOWER | 4 | +12V_LED |
| HCTRL | 1 | GND |
| HCTRL | 2 | VIN_CTRL |
| HPOT | 1 | GND |
| HPOT | 2 | +3V3_LOGICA |
| HPOT | 3 | AJUSTE |
| HBUTTON | 1 | GND |
| HBUTTON | 2 | BUTTON_SIGNAL |

**Atención a la correspondencia LED:** J5 pad 1 es positivo +12V_LED y pad 2 es negativo conmutado. En HLEDSTAR/HLED1–4, el terminal lógico 1 es negativo conmutado y 2 positivo. No trasladar el número de pad al número del arnés. Los pines 3/4 de los candidatos SM-4 quedan NC. Cuatro ramas en paralelo; no existe selección individual.

Grove de control: HGROVE 1 GND, 2 +5V_MIST, 3 SIG, 4 NC. No confundir con el cable original del transductor, que se conserva completo. Ventilador: 1 GND, 2 +12V_FAN después del corte positivo, 3 tacómetro bruto, 4 PWM de drenador abierto. Su conector original y su sentido físico requieren contraste con la referencia real.

## Nano ESP32 desmontable

[Pinout oficial](https://docs.arduino.cc/resources/pinouts/ABX00083-full-pinout.pdf). Referencias JP1/JP2 según esquema oficial, no según un adaptador. En el CAD candidato USB queda hacia −X: JP1 es la fila analógica (Y=61,62); JP2 la digital (Y=46,38). JP1 pin 1 está al extremo USB; JP2 pin 15 está al extremo USB. Alturas y formato comercial todavía sin medir.

| Función | Etiqueta | GPIO | Header | Pin oficial | Centro CAD candidato mm |
| --- | --- | --- | --- | --- | --- |
| pulsador | D2 | 5 | JP2 | 5 | [168.12, 46.38, 24.5] |
| niebla | D3 | 6 | JP2 | 6 | [165.58, 46.38, 24.5] |
| luz | D4 | 7 | JP2 | 7 | [163.04, 46.38, 24.5] |
| permiso_fan | D5 | 8 | JP2 | 8 | [160.5, 46.38, 24.5] |
| tacometro | D7 | 10 | JP2 | 10 | [155.42, 46.38, 24.5] |
| pg | D8 | 17 | JP2 | 11 | [152.88, 46.38, 24.5] |
| pwm | D9 | 18 | JP2 | 12 | [150.34, 46.38, 24.5] |
| ajuste | A0 | 1 | JP1 | 4 | [150.34, 61.62, 24.5] |
| VIN | VIN | — | JP1 | 15 | [178.28, 61.62, 24.5] |
| GND | GND | — | JP1 | 14 | [175.74, 61.62, 24.5] |
| rail_3v3 | 3V3 | — | JP1 | 2 | [145.26, 61.62, 24.5] |
| VBUS | VBUS | — | JP1 | 12 | [170.66, 61.62, 24.5] |

JP1/12 VBUS queda NC. Potenciómetro: extremos a GND y 3V3, cursor a A0/GPIO1; al invertir extremos cambia el sentido del ajuste. Pulsador: contacto entre D2/GPIO5 y GND; entrada con pull-up. No aplicar 5 V a GPIO.

## Protección VIN y banco N16R8

Nano: entrada 12 V → F12 → FCTRL → **DCTRL A → K (banda) → VIN**. DCTRL externo en serie, enfundado, fuera de la PCB. El diodo D2 interno del Nano permite VUSB→VIN; DCTRL bloquea el retorno de potencia hacia el bus de 12 V. No elimina fugas ni sustituye un ensayo de alimentación parcial. Masa común. VBUS no alimenta cargas.

N16R8: GPIO iguales a la tabla anterior, pero sin asignar posiciones de header de un carrier desconocido. Usar su USB propio en banco, conectar solo GND/3V3/señales compatibles. **No conectar 12 V ni VIN_CTRL a la placa N16R8.**

## Rutas y reservas

[CSV de recorridos](../c3-electromontaje-20261006/recorridos.csv) y [visor](../c3-electromontaje-20261006/visor-vitrina.html). Doce envolventes de cableado; los mazos ramificados suman tramos de varios hilos aislados. Los abanicos finales hasta terminales no están medidos. Distancias de eje y reservas propuestas no son longitudes de corte.

Niebla OFF y radios sin iniciar. ERC/DRC sin exclusiones; comprobaciones digitales de topología y espacio. Componentes, fugas, arranque, radii comerciales, flexión y retirada inicial del arnés pendientes. Sin fabricación liberada.
