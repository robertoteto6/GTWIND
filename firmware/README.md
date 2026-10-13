# Control GTWIND

## Vigente: C3-E1

[Nano ESP32 y ESP32-S3 N16R8](gtwind_c3_e1/README.md), con perfiles separados, GPIO a 3,3 V, PWM ESP32 a 25 kHz, ISR PG/tacómetro y watchdog. Ciclo 3/20/7 s; cancelación y fallo enclavado con reconocimiento separado. Niebla OFF y radios sin iniciar. Ambos perfiles compilados, sin carga de hardware. [Guía completa](../docs/28-electronica-compacta-c3.md).


## Candidato de construcción: C3-Q8

[Electrónica modular sin soldadura](gtwind_c3_q8/README.md): mismo ciclo que C3-E1, con relés de disparo a nivel alto, PWM sin invertir, tacómetro con la resistencia interna y vigilancia del bus de 12 V por el ADC en lugar de la señal PG. No es intercambiable con las placas de E1 ni de Q3–Q7. Niebla OFF; compilado para Nano ESP32 y N16R8, sin carga de hardware. [Guía Q8](../docs/55-electronica-modular-c3-q8.md).

## Antecedente: C2-E6

Abrir [gtwind_c2_e6/gtwind_c2_e6.ino](gtwind_c2_e6/gtwind_c2_e6.ino) para Uno R3. Usa cuatro archivos de esa carpeta. [Redes y límites E6](../docs/12-placa-arnes-y-fallos-c2.md). Añade captura de PG bajo por PCINT0 en D8, indicador enclavado mientras el ciclo está armado y corte de D5/D3 en la interrupción. La escritura final vuelve a comprobar PG/indicador en una sección atómica, evitando reactivar con una lectura anterior.

Niebla deshabilitada, tacómetro D7, PWM D9 y watchdog conservados. PG se recupera sin borrar el fallo; una pulsación reconoce y otra inicia. No se garantiza captura de todos los pulsos ni comportamiento ante brownout. No se cambian fusibles de CPU ni se carga una placa. E5 y E1 permanecen sin cambios.

```sh
clang++ -std=c++11 -Wall -Wextra -Werror tests/control_c2_e6_test.cpp -o /tmp/gtwind-control-c2-e6-test
/tmp/gtwind-control-c2-e6-test
arduino-cli compile --fqbn arduino:avr:uno firmware/gtwind_c2_e6
```

El HEX seco y la compilación están en `outputs/c2-placa-arnes-20261003`.

## Antecedente: C2-E5

Abrir [gtwind_c2_e5/gtwind_c2_e5.ino](gtwind_c2_e5/gtwind_c2_e5.ino) para Uno R3. Consultar [las redes y límites C2-E5](../docs/11-supervision-y-tacometro-c2.md): añade D5 permiso de alimentación fan y D8 PG del buck; D7 recibe salida Schmitt. No conectar con el arnés E1/E4 sin actualizarlo. Los tres archivos de esta carpeta forman un sketch independiente.

Mantiene niebla deshabilitada, secuencia temporal, tacómetro por flancos y watchdog. Una pérdida de PG observada durante el ciclo produce fallo enclavado; la recuperación requiere reconocer y pulsar de nuevo para iniciar. El corte por hardware es candidato y el supervisor rearma automáticamente: no se garantiza registro de un pulso breve que escape al programa, brownout ni parada física inmediata.

```sh
clang++ -std=c++11 -Wall -Wextra -Werror tests/control_c2_e5_test.cpp -o /tmp/gtwind-control-c2-e5-test
/tmp/gtwind-control-c2-e5-test
arduino-cli compile --fqbn arduino:avr:uno firmware/gtwind_c2_e5
```

La entrega incluye pruebas y HEX seco compilado en `outputs/c2-supervision-20261003/`. No se ha cargado una placa. C2-E1 se conserva sin modificar.

## Retirado: C2-E1 y C1-E1

Los sketches `gtwind_c2` (C2-E1) y `gtwind_c1` (C1-E1, primer soporte de ensayo) y sus pruebas se retiraron el 11 de octubre de 2026 con el resto de fuentes de esas revisiones. Siguen en el historial de Git (`git show a2ebf9d:firmware/gtwind_c1/gtwind_c1.ino`) y sus conexiones en las guías [C2](../docs/06-vitrina-completa-digital.md) y [C1](../docs/05-impresion-montaje-c1.md).
