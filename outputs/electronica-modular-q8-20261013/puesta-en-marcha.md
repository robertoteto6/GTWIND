# Puesta en marcha · C3-Q8

**Hoja sin ejecutar: no contiene lecturas.** Las tuyas van en una copia de `plantilla-comprobaciones.json`, con fecha e instrumento, nunca en este archivo. Nada de lo que sigue se ha probado en hardware.

## Reglas

1. Cada cambio de cableado se hace con la fuente desenchufada y el USB desconectado.
2. No se une ningún hilo a una borna del Nano sin haber medido antes lo que trae. Las entradas del Nano sólo admiten 3,3 V.
3. La rama de niebla no se instala: quedan fuera los conductores C43, C44, C45, C46, C47, C48, el fusible FMIST y el kit MIST.
4. Se pelan 11 mm para los empalmes de palanca y unos 6 mm para las bornas. Tira suave de cada hilo después de apretarlo.
5. Si una lectura no entra en el margen, se para ahí.

## Recepción · comprobar cada pieza antes de montar

**PS12 · Fuente de 12 V**

- En vacío: entre 11,4 y 12,6 V
- Polaridad: positivo en el contacto central

**JDC · Jack hembra de panel con cables**

- Continuidad entre el contacto central del jack y uno de sus dos cables: ese es el positivo; marcarlo, sin fiarse del color
- Con la fuente enchufada, el multímetro marca tensión positiva con la punta roja en el cable marcado como positivo

**F12 · Portafusibles en línea y fusible de entrada**

- Continuidad de punta a punta con el fusible puesto

**DCTRL · Diodo de la alimentación del Nano**

- En la escala de diodos: entre 0,15 y 0,45 V en un sentido y sin paso en el otro
- La banda marca el cátodo (K), que va hacia VIN del Nano

**U5 · Convertidor de 12 V a 5 V**

- Identificar entrada y salida por la etiqueta, no por el color
- Continuidad entre el negativo de entrada y el de salida
- La tensión de salida se mide en la etapa A, antes de conectar nada a los 5 V

**MCU · Arduino Nano ESP32 con pines**

- Enchufado en el adaptador y conectado por USB al ordenador: 3,3 V entre las bornas 3V3 y GND

**ADP · Adaptador de bornas para Nano**

- Enchufar el Nano con el USB hacia el lado que marca la serigrafía
- No usar las bornas VUSB, AREF ni el RST del lado analógico: en el Nano ESP32 esas posiciones son VBUS, BOOT0 y BOOT1

**KREL · Módulo de cuatro relés**

- Puentes de disparo en H (nivel alto) en los cuatro canales
- La prueba con 3,3 V se hace en la etapa C, antes de conectar ninguna carga
- Si algún relé actúa con la entrada al aire o no actúa con 3,3 V, el módulo no sirve

**VSEN · Módulo divisor de tensión**

- Unos 37,5 kΩ entre las bornas VCC y GND y unos 7,5 kΩ entre el pin S y GND
- La tensión del pin S se mide en la etapa D, antes de unirlo al Nano: más de 3,3 V dañaría la entrada

**FAN · Ventilador y alargador de cuatro pines**

- Marcar los cuatro hilos del alargador: pin 1 GND, pin 2 +12 V, pin 3 tacómetro, pin 4 PWM
- Alimentarlo sólo por los pines 1 y 2, desde el jack y con el portafusibles en el positivo: gira a máxima velocidad
- Con el ventilador girando: tensión del pin 4 respecto a GND, anotarla; debe ser de 5,25 V o menos
- Con el ventilador girando: tensión del pin 3 respecto a GND; si supera 3,3 V no se conecta al Nano

**LED · Tira LED de 12 V y conectores de clip**

- Cada tramo enciende con 12 V en su clip, desde el jack y con el portafusibles en el positivo
- Marcar en cada clip qué hilo es el positivo

**POT · Potenciómetro de panel con cables**

- Unos 10 kΩ entre los dos cables de los extremos
- Entre un extremo y el cable central, la resistencia cambia al girar: el central es el cursor
- Marcar los tres cables: GND, cursor y 3V3
- Si trae pestaña antigiro, se dobla o se quita con unos alicates para que asiente plano en la pared

**BUTTON · Pulsador con cables**

- Continuidad entre los dos hilos sólo mientras se pulsa

**MIST · Kit de atomización Grove**

- No se conecta ni se alimenta hasta que la niebla esté autorizada
- Contrastar el orden de los hilos con la serigrafía del driver: SIG, NC, VCC, GND

**FMIST · Portafusibles en línea y fusible del atomizador**

- Continuidad de punta a punta con el fusible puesto

| Qué medir | Esperado | Clave | Lectura |
| --- | --- | --- | --- |
| Fuente de 12 V en vacío, medida entre los dos cables del jack | 11,4 a 12,6 V, positivo en la borna + | `fuente_en_vacio_v` |  |
| Pin 4 (PWM) del ventilador respecto a GND, con 12 V sólo en los pines 1 y 2 | 5,25 V o menos | `pwm_en_vacio_v` |  |
| Pin 3 (tacómetro) del ventilador respecto a GND, girando y con el pin al aire | 3,3 V o menos; si es más, no montar C38 | `tach_en_vacio_v` |  |
| Sección de los hilos del convertidor, portafusibles, alargador, clips LED y cable Grove | Anotar; 0,14 mm² o más para los empalmes | `hilos_propios_seccion_mm2` |  |
| Largo, ancho y alto de cada módulo | Anotar: hacen falta para diseñar la bandeja | `envolventes_reales_mm` |  |

## Etapa A · Entrada de 12 V y convertidor de 5 V

Conductores: C49 (JDC · latiguillo + → Empalme NENT (WAGO 221-412)), C01 (F12 · latiguillo A → Empalme NENT (WAGO 221-412)), C02 (F12 · latiguillo B → Empalme N12A (WAGO 221-415)), C03 (U5 · latiguillo IN+ → Empalme N12A (WAGO 221-415)), C11 (JDC · latiguillo - → Empalme NGA (WAGO 221-415)), C12 (U5 · latiguillo IN- → Empalme NGA (WAGO 221-415)), C13 (U5 · latiguillo OUT- → Empalme NGA (WAGO 221-415)), C26 (U5 · latiguillo OUT+ → Empalme N5 (WAGO 221-413)).

1. Pon el fusible T2A en el portafusibles F12.
2. El cable positivo del jack, ya marcado, y un cable del portafusibles se unen en el empalme NENT; el negativo del jack va al empalme NGA.
3. Monta los ocho conductores de la tabla. El positivo de salida del convertidor queda solo en el empalme N5.
4. Enchufa la fuente y mide. Los empalmes WAGO tienen un orificio de prueba para la punta del multímetro.

| Qué medir | Esperado | Clave | Lectura |
| --- | --- | --- | --- |
| Empalme N12A respecto a NGA | 11,4 a 12,6 V | `bus_12v_v` |  |
| Empalme N5 respecto a NGA | 4,9 a 5,2 V | `rail_5v_v` |  |

## Etapa B · Alimentación del Nano

Conductores: C06 (Empalme N12A (WAGO 221-415) → Empalme N12B (WAGO 221-413)), C08 (DCTRL · patilla A → Empalme N12B (WAGO 221-413)), C09 (DCTRL · patilla K → Empalme NVIN (WAGO 221-412)), C10 (Empalme NVIN (WAGO 221-412) → ADP · borna VIN), C14 (Empalme NGA (WAGO 221-415) → ADP · borna GND1).

1. Sujeta el diodo por sus patillas entre los empalmes N12B y NVIN, con la banda hacia NVIN, y fija los dos empalmes juntos para que el diodo no cargue peso.
2. Monta C06, C08, C09 y C14. Deja C10 conectado sólo en NVIN.
3. Enchufa la fuente y mide NVIN. Desenchufa, conecta C10 a la borna VIN, enchufa el Nano en el adaptador y vuelve a medir.
4. Por último desenchufa la fuente, conecta sólo el USB y comprueba que el bus de 12 V sigue sin tensión.

| Qué medir | Esperado | Clave | Lectura |
| --- | --- | --- | --- |
| Empalme NVIN respecto a NGA, antes de conectar C10 al Nano | Entre 0,15 y 0,6 V menos que el bus | `vin_ctrl_v` |  |
| Bornas 3V3 y GND del adaptador, con el Nano enchufado | 3,2 a 3,4 V | `rail_3v3_v` |  |
| Empalme N12A respecto a NGA con la fuente desenchufada y el Nano conectado por USB | Menos de 0,5 V | `retorno_usb_al_bus_v` |  |

## Etapa C · Módulo de relés

Conductores: C15 (Empalme NGA (WAGO 221-415) → Empalme NGB (WAGO 221-415)), C16 (Empalme NGB (WAGO 221-415) → KREL · borna DC-), C27 (Empalme N5 (WAGO 221-413) → KREL · borna DC+), C28 (Empalme N5 (WAGO 221-413) → KREL · borna COM3), C04 (Empalme N12A (WAGO 221-415) → KREL · borna COM1), C05 (Empalme N12A (WAGO 221-415) → KREL · borna COM2).

1. Puentes del módulo en disparo a nivel alto (H) en los cuatro canales.
2. Monta los seis conductores. Las bornas NO siguen vacías: todavía no hay ninguna carga.
3. Enchufa la fuente: ningún relé debe actuar.
4. Con un cable suelto desde la borna 3V3 del adaptador toca IN1, IN2, IN3 e IN4, de una en una: cada relé debe actuar y soltar.

| Qué medir | Esperado | Clave | Lectura |
| --- | --- | --- | --- |
| Al dar tensión, con las entradas IN al aire | Ningún relé actúa | `reles_en_reposo_con_entrada_al_aire` |  |
| Tocando cada entrada IN con un cable desde la borna 3V3 | Actúan los cuatro y sueltan al retirar | `reles_actuan_con_3v3` |  |

## Etapa D · Lectura del bus de 12 V

Conductores: C07 (Empalme N12B (WAGO 221-413) → VSEN · borna VCC), C23 (VSEN · borna GND → ADP · borna GND4), C42 (VSEN · pin S → ADP · borna A1).

1. Monta C07 y C23. Deja C42 enchufado sólo en el pin S.
2. Enchufa la fuente y mide la tensión del extremo libre de C42 respecto a GND.
3. Sólo si está en el margen, desenchufa y conecta C42 a la borna A1.

| Qué medir | Esperado | Clave | Lectura |
| --- | --- | --- | --- |
| Extremo libre de C42 (pin S) respecto a GND, antes de conectarlo a A1 | La quinta parte del bus: 2,28 a 2,52 V | `divisor_salida_v` |  |

## Programa · antes de conectar mandos y cargas

El flujo de este candidato compila el programa; **no lo carga**. Cargarlo es una acción tuya, y se hace ahora para que ningún otro programa llegue a gobernar los relés:

1. En Arduino IDE 2, instala en el gestor de placas el paquete «esp32» de Espressif Systems.
2. Abre `firmware/gtwind_c3_q8/gtwind_c3_q8.ino`.
3. Herramientas → Placa → esp32 → «Arduino Nano ESP32».
4. Herramientas → Pin Numbering → «By GPIO number (legacy)». Con la otra opción el programa se niega a compilar.
5. Conecta el Nano por USB-C, elige su puerto y pulsa Subir.
6. Al terminar, el LED de la placa da un destello corto cada 2 s.

Con sólo el USB conectado el bus de 12 V no tiene tensión: si más adelante pulsas así, el LED da 4 destellos. Es lo esperado.

## Etapa E · Mandos: relés, pulsador y ajuste

Conductores: C35 (ADP · borna D5 → KREL · borna IN1), C36 (ADP · borna D4 → KREL · borna IN2), C39 (BUTTON · latiguillo 1 → ADP · borna D2), C25 (BUTTON · latiguillo 2 → ADP · borna GND3), C24 (POT · latiguillo GND → ADP · borna GND2), C40 (POT · latiguillo OUT → ADP · borna A0), C41 (POT · latiguillo VCC → ADP · borna 3V3).

1. Con el programa ya cargado, monta los siete conductores con todo desenchufado.
2. El potenciómetro va entre 3V3 y GND; nunca a 5 V ni a 12 V.
3. Enchufa la fuente y pulsa una vez: los relés 1 y 2 cierran y, como todavía no hay ventilador, a los 3 s abren y el LED repite dos destellos. Es lo esperado.
4. Otra pulsación reconoce el fallo y el LED vuelve al destello corto.

## Etapa F · Ventilador

Conductores: C29 (FAN · latiguillo 2_12V → KREL · borna NO1), C17 (FAN · latiguillo 1_GND → Empalme NGB (WAGO 221-415)), C37 (FAN · latiguillo 4_PWM → ADP · borna D9), C38 (FAN · latiguillo 3_TACH → ADP · borna D7).

1. Sólo después de haber medido los pines 3 y 4 en la recepción.
2. Conecta el alargador ya marcado: pin 2 a la borna NO1, pin 1 al empalme NGB, pin 4 a D9 y pin 3 a D7.
3. Los hilos del alargador son finos: dobla el cobre pelado sobre sí mismo antes de apretar.

## Etapa G · Luces

Conductores: C18 (Empalme NGB (WAGO 221-415) → Empalme NGL (WAGO 221-415)), C30 (KREL · borna NO2 → Empalme NLED (WAGO 221-415)), C31 (LED · latiguillo 1+ → Empalme NLED (WAGO 221-415)), C32 (LED · latiguillo 2+ → Empalme NLED (WAGO 221-415)), C33 (LED · latiguillo 3+ → Empalme NLED (WAGO 221-415)), C34 (LED · latiguillo 4+ → Empalme NLED (WAGO 221-415)), C19 (LED · latiguillo 1- → Empalme NGL (WAGO 221-415)), C20 (LED · latiguillo 2- → Empalme NGL (WAGO 221-415)), C21 (LED · latiguillo 3- → Empalme NGL (WAGO 221-415)), C22 (LED · latiguillo 4- → Empalme NGL (WAGO 221-415)).

1. Los cuatro positivos de los clips van al empalme NLED y los cuatro negativos al NGL.
2. C30 une NLED con la borna NO2 y C18 une NGL con NGB.

## Prueba seca

Con la fuente enchufada, la miniatura fuera y la niebla sin instalar:

1. En reposo el LED de la placa del Nano da un destello corto cada 2 s.
2. Una pulsación cierra los relés 1 y 2: se encienden las luces y el ventilador arranca al máximo durante 1 s; después gira a la velocidad del potenciómetro, entre el 20 y el 80 %. El LED queda fijo.
3. A los 30 s (3 de arranque, 20 de efecto y 7 de despejado) todo se apaga solo. Durante el efecto el relé 3 no actúa.
4. Una pulsación durante el arranque o el efecto pasa al despejado de 7 s.
5. Si hay un fallo se apaga todo y el LED repite un código: 2 destellos = el ventilador no da pulsos de giro; 3 destellos = el control se detuvo; 4 destellos = el bus de 12 V salió de la ventana.
6. Tras un fallo, una pulsación lo reconoce y otra arranca de nuevo.

El programa da el bus por bueno entre 9,5 y 14,5 V calculados; con las tolerancias supuestas del divisor y del ADC, el corte real cae entre 8,8 y 10,3 V por abajo y entre 13,4 y 15,7 V por arriba.

| Qué medir | Esperado | Clave | Lectura |
| --- | --- | --- | --- |
| Ciclo de 30 s con ventilador y luces, sin fallo | Sí | `ciclo_seco_completo` |  |
| Corriente de la fuente durante el ciclo, con el multímetro en serie en C01 (opcional) | Menos de 1,5 A | `consumo_total_a` |  |

## Niebla · no instalar

Pendiente de autorización expresa. Cuando llegue harán falta: una revisión del programa (hoy `HABILITAR_NIEBLA = false`), los conductores C43, C44, C45, C46, C47, C48, agua y mecha según el estudio P3, y una prueba propia. El driver genera hasta 65 V en los pines del transductor: no se tocan con tensión.
