# Lista de compra · C3-Q8

Generada desde `data/electronica-modular-q8.json`. **No es un pedido ni un presupuesto:** no se ha comprado nada ni hay precios cotizados. Todo se conecta con bornas, pines o empalmes de palanca; ninguna pieza de esta lista se suelda.

## Piezas

| Id | Pieza | Cant. | Qué pedir | Texto de búsqueda | Tipo | Fase |
| --- | --- | --- | --- | --- | --- | --- |
| PS12 | Fuente de 12 V | 1 | MEAN WELL GST25E12-P1J o adaptador 12 V CC ≥ 2 A con clavija 5,5 × 2,1 mm y positivo en el centro | `adaptador 12V 2A 5.5x2.1 positivo central` | Marca | Seca |
| JDC | Jack hembra de panel con cables | 1 | Jack hembra de panel 5,5 × 2,1 mm con rosca M8 y tuerca (tipo DC-022B), con sus dos cables ya montados | `DC-022B 5.5x2.1 panel mount DC jack with wire` | Genérico | Seca |
| F12 | Portafusibles en línea y fusible de entrada | 1 | Portafusibles en línea 5 × 20 mm con latiguillos y fusible lento T2A | `inline fuse holder 5x20 with wire + fusible 5x20 T2A lento` | Genérico | Seca |
| DCTRL | Diodo de la alimentación del Nano | 1 | 1N5819, diodo Schottky axial de 1 A y 40 V | `1N5819 diodo schottky` | Marca | Seca |
| U5 | Convertidor de 12 V a 5 V | 1 | Convertidor reductor encapsulado 12 V → 5 V fijos, 3 A, con cuatro latiguillos | `convertidor DC DC 12V a 5V 3A encapsulado con cables` | Genérico | Seca |
| MCU | Arduino Nano ESP32 con pines | 1 | Arduino Nano ESP32 ABX00083, versión «with headers» | `Arduino Nano ESP32 with headers ABX00083` | Marca | Seca |
| ADP | Adaptador de bornas para Nano | 1 | Arduino Nano Screw Terminal Adapter ASX00037 | `Arduino Nano Screw Terminal Adapter ASX00037 (o «Nano terminal adapter» con zócalo y bornas)` | Marca | Seca |
| KREL | Módulo de cuatro relés | 1 | Módulo de 4 relés con bobina de 5 V, optoacoplado, disparo seleccionable alto/bajo y bornas en alimentación, entradas y contactos | `4 channel relay module 5V optocoupler high low level trigger screw terminal` | Genérico | Seca |
| VSEN | Módulo divisor de tensión | 1 | Módulo sensor de tensión de 0 a 25 V (divisor 30 kΩ / 7,5 kΩ) con bornas de entrada y tres pines | `voltage sensor module 0-25V arduino` | Genérico | Seca |
| FAN | Ventilador y alargador de cuatro pines | 1 | ARCTIC P12 Pro PST ACFAN00306A y un alargador de ventilador PWM de 4 pines | `ARCTIC P12 Pro PST + cable alargador ventilador PWM 4 pin 50 cm` | Marca | Seca |
| LED | Tira LED de 12 V y conectores de clip | 1 | Tira LED blanca analógica de 12 V cortada en cuatro tramos de 87,5 mm, cada uno con un conector de clip de dos hilos | `tira LED 12V blanco frio + conector rapido 2 pin sin soldadura del mismo ancho` | Genérico | Seca |
| POT | Potenciómetro de panel con cables | 1 | Potenciómetro giratorio lineal de 10 kΩ de panel (tipo WH148 o RV16), con eje de 6 mm, casquillo roscado M7 con tuerca y sus tres cables ya montados | `WH148 B10K potentiometer with wire 3 pin cable + knob 6mm` | Genérico | Seca |
| BUTTON | Pulsador con cables | 1 | Pulsador momentáneo normalmente abierto de panel de 16 mm, con latiguillos | `pulsador momentaneo 16mm con cable normalmente abierto` | Genérico | Seca |
| MIST | Kit de atomización Grove | 1 | Seeed Grove - Water Atomization 101020090: driver, transductor y cable Grove | `Seeed Grove Water Atomization 101020090` | Marca | Niebla |
| FMIST | Portafusibles en línea y fusible del atomizador | 1 | Portafusibles en línea 5 × 20 mm con latiguillos y fusible lento T1A | `inline fuse holder 5x20 with wire + fusible 5x20 T1A lento` | Genérico | Niebla |

**Marca:** el diseño usa datos de su ficha; cómprala original, en la tienda del fabricante o en un distribuidor. **Genérico:** vale cualquier vendedor que cumpla los requisitos de abajo; no tiene ficha y se comprueba al recibirlo. Las dos piezas de la fase de niebla se pueden pedir ya, pero no se instalan hasta que la niebla esté autorizada.

## Requisitos al elegir cada anuncio

**PS12 · Fuente de 12 V**

- 12 V de continua regulados, 2 A o más
- Clavija 5,5 × 2,1 mm con positivo en el centro
- Marcado CE y protección contra cortocircuito

**JDC · Jack hembra de panel con cables**

- Mismo tamaño de clavija que la fuente
- Con sus dos cables ya montados, de 0,5 mm² (AWG20) o más: el jack de panel suelto trae patillas para soldar y no sirve
- Rosca M8 con tuerca, para el taladro de 8,3 mm que la base ya tiene; debe admitir un panel de 3 mm
- Cuerpo de 13 mm de diámetro como máximo, tuerca incluida, y 30 mm de fondo como máximo tras la cara exterior de la base, con los cables ya doblados
- Cables de 35 cm o más, medidos desde el cuerpo de la pieza: es lo que pide su recorrido más largo hasta su borna o su empalme (C3-P12)

**F12 · Portafusibles en línea y fusible de entrada**

- Latiguillos de 0,5 mm² (AWG20) o más
- Fusibles de vidrio 5 × 20 mm de 2 A lentos (marcados T2A); comprar varios
- Equivalente documentado en C3-E1: Littelfuse 0229002.MXP
- No mayor de 70 × 16 × 16 mm de largo, ancho y alto: es el hueco que tiene reservado en la caja
- Cables de 25 cm o más, medidos desde el cuerpo de la pieza: es lo que pide su recorrido más largo hasta su borna o su empalme (C3-P12)

**DCTRL · Diodo de la alimentación del Nano**

- Encapsulado axial DO-41 con patillas sin cortar
- Se sujeta por las patillas entre dos conectores de palanca: no se suelda

**U5 · Convertidor de 12 V a 5 V**

- Salida fija de 5 V: no ajustable, sin potenciómetro
- 1 A o más de salida
- Entrada admisible de 20 V o más
- No aislado: negativo de entrada y de salida unidos
- Con latiguillos o con bornas; nunca con pads para soldar
- No mayor de 50 × 29 × 16 mm de largo, ancho y alto: es el hueco que tiene reservado en la caja
- Cables de 30 cm o más, medidos desde el cuerpo de la pieza: es lo que pide su recorrido más largo hasta su borna o su empalme (C3-P12)

**MCU · Arduino Nano ESP32 con pines**

- Con los pines ya montados; la versión sin pines obliga a soldar
- Original: el perfil de programa y los GPIO se han contrastado con su ficha

**ADP · Adaptador de bornas para Nano**

- Zócalo para enchufar el Nano y una borna por pin, ya montados
- Si es un adaptador genérico: comprobar que no trae los componentes sueltos
- El original mide 70 × 50,5 mm y la placa superior de la bandeja lleva sus cuatro taladros de fijación; uno genérico se sujeta con bridas
- No mayor de 74 × 54 × 26 mm de largo, ancho y alto: es el hueco que tiene reservado en la caja
- Bornas de 15 mm de alto como máximo sobre la base de la placa: quedan bajo los resaltes de la tapa

**KREL · Módulo de cuatro relés**

- Bobinas de 5 V
- Disparo a nivel alto, con los puentes en H si es seleccionable
- El vendedor declara que se activa con 3,3 V
- Bornas de tornillo también para DC+, DC− y las entradas IN
- No mayor de 80 × 57 × 21 mm de largo, ancho y alto: es el hueco que tiene reservado en la caja

**VSEN · Módulo divisor de tensión**

- Divisor resistivo de relación 5:1
- Bornas VCC y GND y pines S, + y −
- No mayor de 32 × 16 × 16 mm de largo, ancho y alto: es el hueco que tiene reservado en la caja

**FAN · Ventilador y alargador de cuatro pines**

- El alargador se corta por el extremo hembra y se pelan sus cuatro hilos: el ventilador no se toca
- Identificar cada hilo por su posición en el conector, no por el color
- La longitud pedida es la del alargador: el cable del ventilador, de 400 mm según su ficha, llega hasta el conector reservado en M12
- Cables de 50 cm o más, medidos desde el cuerpo de la pieza: es lo que pide su recorrido más largo hasta su borna o su empalme (C3-P12)
- Lo que sale de la caja debe caber en 4 mm de diámetro: es el paso que M12 dibujó para este cable

**LED · Tira LED de 12 V y conectores de clip**

- Tira y conectores de clip del mismo ancho, comprados a juego
- Ancho de 6 mm o menos: los retenedores de M12 se dibujaron para una tira de 6 × 1,8 mm
- Referencia de C3-E1: Adafruit 5864; no se ha comprobado que admita conectores de clip
- Seis conectores o más, para tener repuesto
- Si no se encuentran con cable tan largo, conectores de clip a cable suelto sin soldar, con un cable de dos hilos cortado a esa medida
- Cables de 90 cm o más, medidos desde el cuerpo de la pieza: es lo que pide su recorrido más largo hasta su borna o su empalme (C3-P12)
- Lo que sale de la caja debe caber en 2,4 mm de diámetro: es el paso que M12 dibujó para este cable

**POT · Potenciómetro de panel con cables**

- Lineal (B), 10 kΩ
- Con sus tres cables ya montados: el potenciómetro suelto trae patillas para soldar y no sirve
- Un botón de mando para eje de 6 mm
- Rosca M7 con tuerca, para el taladro de 8,3 mm que la base ya tiene; debe admitir un panel de 3 mm
- Cuerpo de 16,5 mm de diámetro como máximo, tuerca incluida, y 30 mm de fondo como máximo tras la cara exterior de la base, con los cables ya doblados
- Cables de 15 cm o más, medidos desde el cuerpo de la pieza: es lo que pide su recorrido más largo hasta su borna o su empalme (C3-P12)

**BUTTON · Pulsador con cables**

- Momentáneo, no enclavado
- Con cables o con zócalo de cables; sin terminales para soldar
- Si trae LED, sus hilos quedan sin conectar y aislados
- Rosca M16 con tuerca, para el taladro de 16,2 mm que la base ya tiene; debe admitir un panel de 6,2 mm
- Cuerpo de 22 mm de diámetro como máximo, tuerca incluida, y 38 mm de fondo como máximo tras la cara exterior de la base, con los cables ya doblados
- Cables de 15 cm o más, medidos desde el cuerpo de la pieza: es lo que pide su recorrido más largo hasta su borna o su empalme (C3-P12)

**MIST · Kit de atomización Grove**

- Kit completo y original
- El cable Grove incluido se corta por la mitad y se pelan sus cuatro hilos

**FMIST · Portafusibles en línea y fusible del atomizador**

- Igual que el de entrada, con fusible lento de 1 A (T1A)

## Cable, empalmes y consumibles

| Material | Cantidad | Texto de búsqueda |
| --- | --- | --- |
| Conectores de palanca WAGO 221 | 221-415 × 5, 221-413 × 3, 221-412 × 2, más repuesto | `WAGO 221-415 221-413 221-412 (originales)` |
| Cable flexible de 0,33 mm² (AWG22) | 5 m de rojo y 5 m de negro; 2 m de otros tres colores | `cable silicona AWG22 colores` |
| Cables puente hembra-macho de 40 cm | 5 | `dupont jumper female male 40cm` |
| Cable USB-C de datos | 1 | `cable USB-C datos` |
| Punteras huecas de 0,34 y 0,5 mm² y su crimpadora | opcional | `ferrule kit 0.34 0.5 crimper` |
| Bridas pequeñas y cinta aislante | un surtido | `bridas 2.5x100` |

El montaje usa 10 empalmes: 5 × 221-415, 3 × 221-413, 2 × 221-412. Todos quedan llenos, así que conviene tener alguno de más.

## Herramientas

- Multímetro con escala de diodos y continuidad
- Destornillador plano de 2 mm y uno de estrella pequeño
- Pelacables para 0,1–1 mm²
- Alicate de corte
- Etiquetas o cinta para marcar hilos
