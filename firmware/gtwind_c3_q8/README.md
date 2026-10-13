# Control modular C3-Q8 · ESP32-S3

Programa del candidato de electrónica sin soldadura: Nano ESP32 sobre adaptador de bornas, relés de disparo a nivel alto y ventilador conectado directamente. [Alcance, cableado y límites](../../docs/55-electronica-modular-c3-q8.md).

`control.h`, `boton.h` y `alimentacion.h` son los de C3-E1 byte a byte: mismo ciclo 3/20/7 s, cancelación y fallo enclavado. `perfil.h` conserva los GPIO compartidos y añade la lectura del bus en GPIO2/A1 y el LED de la placa en GPIO48; GPIO17 queda libre. `modular.h` contiene la ventana del bus de 12 V que sustituye a la señal PG, el PWM sin invertir y los códigos del LED. `ajustes_q8.h` se contrasta con `data/electronica-modular-q8.json` en cada ejecución.

Niebla siempre deshabilitada; no inicia Wi-Fi ni Bluetooth. No cargar sobre una placa C3-E1 o Q3–Q7: allí el PWM está invertido y GPIO17 espera PG. En Nano es obligatorio `PinNumbers=byGPIONumber`.

`python3 gtwind.py electronica-modular --reproducir` comprueba el cableado declarado, ejecuta `tests/control_modular_q8_test.cpp` y compila los perfiles Nano ESP32 y N16R8, sin subir nada a una placa. La compilación no acredita el ADC, los relés, el tacómetro ni el watchdog reales.
