# Lista de cortes y latiguillos · C3-P12

Generada desde `data/arnes-modular-p12.json` sobre la bandeja de C3-P11. **Son longitudes estimadas, no medidas:** las bornas de los módulos están supuestas y los recorridos son los más cortos por la planta de cada nivel. Cada longitud es el recorrido × 1,15, más 10 mm de incertidumbre por extremo, 30 mm de reserva para conectar y el pelado de los dos extremos (11 mm en un empalme de palanca y 6 mm en una borna).

## Cables que deben traer las piezas

Medidos desde el cuerpo de la pieza hasta la punta. Si el anuncio no dice la longitud, preguntar o elegir otro.

| Pieza | Hilo más largo | Recorrido | Fuera de la caja | Necesario | Pedir |
| --- | --- | --- | --- | --- | --- |
| JDC · Jack hembra de panel con cables | C11: JDC · - → Empalme NGA | 23,4 cm | — | 33 cm | **35 cm o más** |
| F12 · Portafusibles en línea y fusible de entrada | C02: F12 · B → Empalme N12A | 15 cm | — | 23,3 cm | **25 cm o más** |
| U5 · Convertidor de 12 V a 5 V | C12: U5 · IN- → Empalme NGA | 18,5 cm | — | 27,3 cm | **30 cm o más** |
| POT · Potenciómetro de panel con cables | C24: POT · GND → ADP · GND2 | 8 cm | — | 14,8 cm | **15 cm o más** |
| BUTTON · Pulsador con cables | C25: BUTTON · 2 → ADP · GND3 | 6,9 cm | — | 13,6 cm | **15 cm o más** |
| FAN · Ventilador y alargador de cuatro pines | C37: FAN · 4_PWM → ADP · D9 | 36,5 cm | 17,1 cm | 47,6 cm | **50 cm o más** |
| LED · Tira LED de 12 V y conectores de clip | C22: LED · 4- → Empalme NGL | 70,4 cm | 50,7 cm | 87 cm | **90 cm o más** |

## Cable AWG22 por colores

| Color | Conductores | Suma de cortes | Comprar, con un 50 % de repuesto |
| --- | --- | --- | --- |
| amarillo | 1 | 24,5 cm | 0,5 m |
| azul | 1 | 24 cm | 0,5 m |
| naranja | 2 | 46,5 cm | 1 m |
| negro | 5 | 91 cm | 1,5 m |
| rojo | 6 | 136,5 cm | 2,5 m |

## Cortes de cable AWG22 y puente

| Cable | Color | De | A | Recorrido | Cortar a |
| --- | --- | --- | --- | --- | --- |
| C04 | rojo | Empalme N12A | KREL · COM1 | 10 cm | 18,5 cm |
| C05 | rojo | Empalme N12A | KREL · COM2 | 11,8 cm | 20,5 cm |
| C06 | rojo | Empalme N12A | Empalme N12B | 20,6 cm | 31 cm |
| C07 | rojo | Empalme N12B | VSEN · VCC | 3,6 cm | 11 cm |
| C10 | rojo | Empalme NVIN | ADP · VIN | 14,2 cm | 23 cm |
| C14 | negro | Empalme NGA | ADP · GND1 | 7,3 cm | 15,5 cm |
| C15 | negro | Empalme NGA | Empalme NGB | 5 cm | 13 cm |
| C16 | negro | Empalme NGB | KREL · DC- | 15,6 cm | 25 cm |
| C18 | negro | Empalme NGB | Empalme NGL | 4,2 cm | 12,5 cm |
| C23 | negro | VSEN · GND | ADP · GND4 | 15,9 cm | 25 cm |
| C27 | naranja | Empalme N5 | KREL · DC+ | 16,3 cm | 25,5 cm |
| C28 | naranja | Empalme N5 | KREL · COM3 | 12,2 cm | 21 cm |
| C30 | rojo | KREL · NO2 | Empalme NLED | 22,3 cm | 32,5 cm |
| C35 | azul | ADP · D5 | KREL · IN1 | 15,4 cm | 24 cm |
| C36 | amarillo | ADP · D4 | KREL · IN2 | 15,8 cm | 24,5 cm |
| C42 | blanco | VSEN · S | ADP · A1 | 24,9 cm | puente de 40 cm |

Las patillas del diodo DCTRL unen N12B y NVIN: entre sus entradas hay 16,9 mm y la ficha garantiza 25,4 mm por patilla.

## Cómo se colocan los módulos

- **KREL:** Relés en fila de delante atrás, con el relé 1 al fondo; las bornas de los contactos miran a la derecha, hacia el pasillo, y las de alimentación y entradas a la izquierda.
- **F12:** De delante atrás: el latiguillo A, que viene del jack, sale por el fondo y el B, hacia el bus, por delante.
- **U5:** De izquierda a derecha: entrada a la derecha y salida a la izquierda.
- **VSEN:** De delante atrás: bornas de entrada al fondo; los pines S, + y − son verticales, en el extremo de delante, y el puente hembra se enchufa desde arriba.
- **ADP:** La de C3-P11: USB al frente, fila digital a la izquierda y analógica a la derecha.

## Dónde va cada empalme

| Empalme | Zona de P11 | Capa | Los hilos entran por |
| --- | --- | --- | --- |
| N12A | empalmes inferior | 1 | la cara que mira al fondo, a la pared trasera |
| N12B | empalmes superior | 3 | la cara que mira a la derecha, hacia el adaptador |
| N5 | empalmes inferior | 2 | la cara que mira al fondo, a la pared trasera |
| NENT | empalmes inferior | 2 | la cara que mira al fondo, a la pared trasera |
| NGA | empalmes superior | 1 | la cara que mira a la derecha, hacia el adaptador |
| NGB | empalmes superior | 1 | la cara que mira a la derecha, hacia el adaptador |
| NGL | empalmes superior | 2 | la cara que mira a la derecha, hacia el adaptador |
| NLED | empalmes superior | 2 | la cara que mira a la derecha, hacia el adaptador |
| NVIN | empalmes superior | 3 | la cara que mira a la derecha, hacia el adaptador |

La rama del atomizador (C43, C44, C45, C46, C47, C48) no se instala y no tiene recorrido.
