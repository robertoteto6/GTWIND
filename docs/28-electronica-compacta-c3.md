# GTWIND · C3-E1 y C3-M11

Continuación mecánica: [M12/N4](30-entrada-aire-y-boquillas-c3.md) integra entrada de aire y boquillas candidatas; C3-E1 no cambia. Esta guía y su paquete conservan la entrega original E1/M11.

Entrega digital cerrada el 7 de octubre de 2026. El directorio conserva la fecha de inicio `20261006`.

El control definitivo es un **Arduino Nano ESP32 ABX00083 desmontable**. La **ESP32-S3 N16R8 del usuario** es la plataforma de banco, fuera de la vitrina. Se conserva el exterior de 400 × 240 × 210 mm, el vidrio, las cinco boquillas simultáneas y los seis tubos de M10. C2-E6 y C3-M10 permanecen como antecedentes independientes.

[Visor sin conexión](../outputs/c3-electromontaje-20261006/visor-vitrina.html) · [Conexiones](../outputs/c3-electronica-20261006/conexiones.md) · [Esquema de placa](../outputs/c3-electronica-20261006/esquema-placa.pdf) · [Esquema del sistema](../outputs/c3-electronica-20261006/esquema-sistema.pdf) · [Paquete completo](../outputs/c3-electronica-20261006/gtwind-c3-e1-m11.zip).

## Alimentación y estados

Una fuente externa candidata de 12 V alimenta F12 y cuatro ramas protegidas: ventilador, cuatro LED en paralelo, convertidor independiente de 5 V y Nano. F12 es 2 A; FFAN 0,5 A; FLED 1 A; FBUCK 1,5 A; FCTRL 1 A. Son valores candidatos heredados/adaptados: los consumos transitorios y la selección de fusibles requieren pruebas físicas.

El Nano recibe `F12 → FCTRL → DCTRL:A → DCTRL:K → VIN`. La **banda del 1N5819 marca K y queda hacia VIN**. DCTRL se instala en el arnés, enfundado, fuera de la placa de interfaces. El [esquema oficial del Nano](https://docs.arduino.cc/resources/schematics/ABX00083-schematics.pdf) contiene un diodo D2 de VUSB a VIN: con USB conectado puede existir tensión en VIN. DCTRL bloquea el retorno de potencia desde VIN al bus de 12 V y sus cargas. El [1N5819 candidato](https://www.vishay.com/docs/88525/1n5817.pdf) tiene fuga y caída directa; no se interpreta como aislamiento perfecto. La convivencia USB/12 V, disipación y tensiones residuales están pendientes de ensayo. VBUS no se conecta a ninguna carga.

El [Nano admite VIN de 6–21 V y GPIO de 3,3 V](https://docs.arduino.cc/resources/datasheets/ABX00083-datasheet.pdf). No se traslada ese rango al carrier desconocido de la N16R8: en banco se propone su USB propio y únicamente GND, 3V3 y señales. **No conectar 12 V ni VIN_CTRL a la N16R8.** Su referencia N16R8 define memoria, no un pinout físico ni una protección de alimentación.

El TSR 1-2450 conserva una salida de 5 V independiente. TPS2553 limita la rama Grove; niebla permanece deshabilitada por programa. No se corta ni alarga el cable original del transductor. El recorrido calculado para ese cable es 202,85 mm; su longitud disponible y extremos reales no están medidos.

La supervisión TPS3808 combina buck y rail de 3,3 V mediante salidas de drenador abierto. Umbrales nominales: 4,455 V y 3,03345 V. PG pasa por Schmitt y una AND con el permiso del controlador antes del corte positivo del ventilador. Se conservan pull-downs, retorno común y descarga compatibles de E6. No existe un enclavamiento de fallo por hardware independiente del firmware.

Tacómetro con divisor 33k/18k y SN74LVC2G17 a 3,3 V; salida hacia GPIO de 3,3 V. Las interfaces de niebla y gate LED utilizan SN74AHCT1G125 a 5 V: su [VIH mínimo de 2 V](https://www.ti.com/lit/ds/symlink/sn74ahct1g125.pdf) permite el mando de 3,3 V. El IRLZ44N recibe gate a 5 V. El ISO7710 usa 3,3 V en entrada y 5 V en salida; las masas son comunes, por lo que no proporciona aislamiento galvánico al sistema completo.

Las comprobaciones de estados son booleanas: no simulan alimentación parcial, sobretensión del buck, fugas, transitorios o brownout analógico. El diseño no incorpora protección adicional contra inversión de la entrada. La verificación de cobre declara 35 µm supuestos y una cota de resistencia por longitud en serie, sin validar térmica ni capacidad real de corriente.

## Programa y terminales

La lógica temporal reside en `control.h`, el botón en `boton.h`, el registro enclavado en `alimentacion.h` y los GPIO en `perfil.h`. El sketch contiene los controladores ESP32. Las etiquetas del Nano se contrastan con el [pinout oficial](https://docs.arduino.cc/resources/pinouts/ABX00083-full-pinout.pdf).

| Función | Nano | GPIO nativo | Banco N16R8 |
| --- | --- | --- | --- |
| Pulsador a GND | D2 | 5 | GPIO5 |
| Mando de niebla, OFF | D3 | 6 | GPIO6 |
| Luz común | D4 | 7 | GPIO7 |
| Permiso ventilador | D5 | 8 | GPIO8 |
| Tacómetro acondicionado | D7 | 10 | GPIO10 |
| Alimentación válida PG | D8 | 17 | GPIO17 |
| PWM invertido de entrada | D9 | 18 | GPIO18 |
| Cursor del ajuste | A0 | 1 | GPIO1 |

En Nano se compila con **numeración por GPIO**. Las señales se acceden mediante GPIO nativos; el modo evita que `analogRead(1)` se traduzca a otro terminal. En banco las etiquetas físicas deben contrastarse con la placa del usuario antes de conectar. Potenciómetro entre 3V3 y GND; cursor a A0/GPIO1. No aplicar 5 V a entradas del ESP32.

El ciclo conserva 3 s de arranque, 20 s de efecto y 7 s de despejado. Impulso inicial de 100 % durante 1 s y ajuste candidato de 20–80 %. Segunda pulsación durante arranque/efecto cancela y pasa al despejado. Ausencia de giro, pausa de control o PG bajo producen fallo enclavado. La recuperación de PG no reinicia: una pulsación reconoce y otra inicia. Reinicio deja el control en espera; pulsador retenido exige liberación. Los umbrales del tacómetro son de pulsos/s, sin inferir RPM ni caudal.

PWM a 25 kHz con LEDC de 10 bits; salida invertida por el transistor de drenador abierto. Los extremos 0/100 % usan estados explícitos. ISR de tacómetro y alimentación, mutex común entre ISR y escritura final, lectura actual de PG y registro enclavado impiden que una petición antigua reactive permiso, luz o niebla después de detectar el fallo. La escritura PWM queda separada del permiso de potencia. Watchdog de tarea de 1 s. La prueba host comprueba la lógica/modelo de esa carrera; no ejecuta las ISR ni verifica tiempo real o watchdog sobre silicio.

**Niebla OFF, Wi-Fi y Bluetooth sin iniciar en ambos perfiles.** No se ha programado ninguna placa.

Arduino CLI 1.5.1, core ESP32 3.3.11, ESP-IDF 5.5.5. Ambos perfiles seleccionan flash de 16 MB y PSRAM de 8 MB OPI; se inspecciona el `sdkconfig.h` efectivo de `qio_opi/include`, no el fichero genérico copiado al build.

| Perfil | Tamaño de programa | RAM estática | FQBN |
| --- | --- | --- | --- |
| Nano | 359.434 B | 55.308 B | `esp32:esp32:nano_nora:PinNumbers=byGPIONumber` |
| N16R8 | 322.191 B | 23.252 B | `esp32:esp32:esp32s3:FlashSize=16M,PSRAM=opi,PartitionScheme=app3M_fat9M_16MB,FlashMode=qio,CDCOnBoot=cdc` |

Fuentes, opciones y huellas de binarios en [compilaciones.json](../outputs/c3-electronica-20261006/compilaciones.json). BIN, bootloader, particiones, ELF y mapas se entregan por perfil. No se incluyen instrucciones de carga como comprobación de esta etapa.

## Placa y arnés

Proyecto nativo en [electronica/c3-e1](../electronica/c3-e1/gtwind-c3-e1.kicad_pro), con esquema interno, esquema completo del sistema, bibliotecas locales y placa ruteada de dos caras. Reserva de 85 × 30 × 1,6 mm; cuatro anclajes conservados. 47 componentes colocados y 151 pads eléctricos. La [BOM de placa](../outputs/c3-electronica-20261006/bom-placa.csv) enumera cada referencia; la lista de componentes del sistema incluye módulos y grupos, por lo que no reemplaza esa BOM.

J1–J5 son pads de conexión de la **placa**; HMCU/HPOWER/HCTRL/HGROVE/HLED son interfaces lógicas del **arnés**; JP1/JP2 y D/A son terminales del **Nano**. No representan el mismo tipo de conector. [conexiones-placa.csv](../outputs/c3-electronica-20261006/conexiones-placa.csv) define red y coordenada de cada pad. [conexiones-sistema.csv](../outputs/c3-electronica-20261006/conexiones-sistema.csv) define la membresía de cada terminal en la red. El paso de pads no certifica compatibilidad con un conector comercial.

KiCad 10.0.6 ejecuta ERC de ambos esquemas y DRC con paridad esquema/placa: **cero errores, cero advertencias, cero conexiones pendientes y cero comprobaciones ocultadas**. Los pads NC están declarados como NC; no son conexiones olvidadas. No hay exclusiones. No se generan Gerber ni se libera fabricación.

## Mecánica M11 y mantenimiento

M11 contiene 97 STL de montaje y 155 pares M3. Conserva **89 STL de M10 idénticos byte a byte**; cambia caja seca, tapa, suelo 2_1, bandeja de fusibles y únicamente el paso del cable de la campana. Añade soporte de Nano y dos tapas de registro. La nueva referencia del Nano incluye placa, componentes y dos zócalos candidatos; altura y carcasa USB requieren medición del producto real. Se conserva el circuito de niebla M10 y su vidrio.

La bandeja aloja cinco portafusibles y dos ranuras de sujeción por portafusible. Cuatro pares candidatos JST SM de cuatro vías ocupan estantes con pasos de brida; solo se utilizan pines 1 y 2. Las dimensiones de envolvente son reservas conservadoras, sin certificación de forma, retención o llave comercial.

Hay doce rutas eléctricas interiores/exteriores y seis tubos de M10 conservados. Se comprueban piezas impresas, referencias de componentes/herrajes, mazos y tubos, con galga radial de 0,2 mm. Los contactos se permiten solo dentro de sus componentes terminales declarados; el abanico final de cables hasta cada contacto comercial no está medido. Los mazos ramificados son envolventes de varios hilos aislados: un cruce geométrico interno no representa una unión eléctrica.

Los radios indicados son objetivos geométricos. Los 2–3,5 mm interiores requieren confirmar el cable elegido; **radio comercial mínimo y flexión no verificados**. [recorridos.csv](../outputs/c3-electromontaje-20261006/recorridos.csv) distingue longitud calculada, suma de tramos ramificados y reserva de servicio propuesta. Ninguna es longitud de corte liberada. Reservas propuestas: LED 25 mm, MCU/ajuste/control 25 mm, alimentación 30 mm y ventilador 40 mm. El cable original Grove no tiene reserva cuantificada.

Los estados de mantenimiento comprobados son explícitos, sin tensión ni USB, vidrio y miniatura retirados:

1. Retirar tornillos propios y elevar el registro del suelo 15 mm.
2. Con el registro del suelo fuera, retirar tornillos propios y elevar el registro de caja 35 mm.
3. Comprobar acceso de herramienta nominal Ø6 a las cuatro pestañas LED, manteniendo los otros mazos estacionarios. No constituye una prueba de mano, fuerza o desconexión del conector real.
4. Para retirar el Nano, las tapas, bandeja/fusibles, USB, DCTRL y los mazos de alimentación, LED interior y driver Grove ya están retirados/apartados. Elevar 22 mm, desplazar +X 20 mm, +Y 35 mm y elevar 70 mm. Los zócalos y soporte permanecen en la caja.

Los recorridos rígidos se muestrean cada 0,25 mm. **La desconexión inicial y el apartamiento flexible del arnés aún no están comprobados.** Ese estado se declara como precondición, no como operación superada. Sin cables/conectores comerciales medidos no se puede cerrar el mantenimiento completo.

## Verificación y reconstrucción

| Comprobación | Evidencia | Estado |
| --- | --- | --- |
| Ciclo, cancelación, giro, pérdida/recuperación, carrera de escritura, reset | `verificacion-control.json` y prueba C++ | Superada en host; silicio pendiente |
| Nano y banco N16R8 | `compilaciones.json` | Ambos compilados; sin carga |
| ERC interno y sistema, DRC/paridad | `erc.json`, `erc-sistema.json`, `drc.json` | Superada nativamente, sin exclusiones |
| Correspondencia 151 pads/redes y 32 estados | `verificacion-electrica.json` | Superada digitalmente |
| Espacio y galga, doce mazos y seis tubos | `verificacion-montaje.json` | Superada con envolventes nominales |
| Tapas, acceso de herramienta y Nano en estados descritos | mismo informe | Superada como movimiento rígido muestreado |
| Flexión y retirada inicial de arnés | campos explícitos del informe | Pendiente de medidas/prueba física |
| Visor file://, controles, tamaños y ausencia de red | `verificacion-visor.json` | Superada en navegador |
| ZIP, SHA-256 y reconstrucción con salidas borradas | `verificacion-reproduccion.json` | Consultar informe de ejecución incluido |

El paquete contiene fuentes CAD, configuración, KiCad editable, firmware/binarios, modelos, informes y antecedentes necesarios. `manifest-c3-e1.json` registra hashes; `antecedentes.json` identifica entradas conservadas. Las bibliotecas CAD se fijan en `cad/requirements.txt`. Se requieren Python con esas dependencias, KiCad CLI y su Python con `pcbnew`, Arduino CLI con el core indicado, compilador C++ y Node/Playwright/Chrome para validar el visor.

Desde la raíz extraída, configurar `GTWIND_KICAD_CLI`, `GTWIND_KICAD_PYTHON`, `GTWIND_ARDUINO_CLI` y, para el navegador, `GTWIND_NODE`, `GTWIND_NODE_PACKAGES`, `GTWIND_CHROME`; ejecutar:

```sh
python cad/reproducir_c3_e1.py
```

Ese proceso regenera C3-E1/M11 y ejecuta sus verificaciones; nunca carga hardware. Antes de sobrescribir una entrega editada, usar un directorio nuevo. `tests/electronica_c3_reproduccion_test.py` extrae el ZIP a un directorio temporal, elimina las salidas generadas y reconstruye. Compara contratos eléctricos, geometría/piezas y rutas; los UUID normalizados por KiCad, fechas de informes, metadatos GLB/PDF y binarios con rutas de compilación no se interpretan como identidad byte a byte.

No se han comprado, fabricado ni energizado componentes. Ventilación del depósito, sellado, aerosol y actualización del simulador permanecen en la siguiente etapa. Los resultados digitales no liberan el conjunto para fabricar.
