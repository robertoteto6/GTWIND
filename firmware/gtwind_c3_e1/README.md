# Control C3-E1 · ESP32-S3

Programa seco independiente de E6. Nano ESP32 definitivo; ESP32-S3 N16R8 de banco externo. [Guía y conexiones](../../docs/28-electronica-compacta-c3.md).

`control.h` contiene el ciclo; `boton.h` el antirrebote; `alimentacion.h` el registro de fallo; `perfil.h` los GPIO nativos. El sketch usa LEDC 25 kHz/10 bits, GPIO ISR de tacómetro/PG, exclusión mutua en escritura de salidas y watchdog de tarea de 1 s. Niebla siempre deshabilitada; no inicia Wi-Fi ni Bluetooth.

Compilación verificada: Arduino CLI 1.5.1, core esp32:esp32 3.3.11, ESP-IDF 5.5.5. Ambos perfiles 16 MB de flash y 8 MB PSRAM OPI. En Nano es obligatorio `PinNumbers=byGPIONumber`, pues el ajuste utiliza `analogRead` con GPIO1. Las posiciones físicas del carrier N16R8 no se conocen; los GPIO se documentan por número.

```sh
arduino-cli compile --fqbn 'esp32:esp32:nano_nora:PinNumbers=byGPIONumber' firmware/gtwind_c3_e1
arduino-cli compile --fqbn 'esp32:esp32:esp32s3:FlashSize=16M,PSRAM=opi,PartitionScheme=app3M_fat9M_16MB,FlashMode=qio,CDCOnBoot=cdc' firmware/gtwind_c3_e1
python cad/compilar_control_c3.py
```

El último comando guarda los binarios y opciones efectivas de memoria en `outputs/c3-electronica-20261006`. No carga una placa. El test `tests/control_c3_e1_test.cpp` comprueba secuencia, cancelación, giro, PG, carrera modelada y reset sin ejecutar controladores reales. Las ISR, watchdog y alimentación parcial quedan pendientes de banco.

Tras PG recuperado, una pulsación reconoce el fallo y otra inicia. Reinicio queda en espera. No modificar `HABILITAR_NIEBLA=false` en esta entrega.
