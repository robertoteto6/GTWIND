# Control GTWIND

## Vigente: C3-E1

[Nano ESP32 y ESP32-S3 N16R8](gtwind_c3_e1/README.md), con perfiles separados, GPIO a 3,3 V, PWM ESP32 a 25 kHz, ISR PG/tacómetro y watchdog. Ciclo 3/20/7 s; cancelación y fallo enclavado con reconocimiento separado. Niebla OFF y radios sin iniciar. Ambos perfiles compilados, sin carga de hardware. [Guía completa](../docs/28-electronica-compacta-c3.md).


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

## Antecedente: C2-E1

Abrir [gtwind_c2/gtwind_c2.ino](gtwind_c2/gtwind_c2.ino) para Uno R3 / ATmega328P. Ver [electrónica y protocolo C2-E1](../docs/07-desarrollo-digital-c2.md): luz a 12 V, tacómetro condicionado a 0–5 V en D7 y gate con 330 Ω. Es un sketch independiente con sus tres archivos; no mezclar su control con C1.

La entrega usa `HABILITAR_NIEBLA = false` en `control.h`. Cuenta flancos de tacómetro antes de permitir niebla, aplica un impulso de 100 % durante el primer segundo, enclava fallos, reconoce sin reiniciar en la misma pulsación y habilita watchdog nominal de 1 s. Umbrales y tiempos son candidatos de ensayo. No hay sensor de nivel ni medición de caudal; verificar señales, circuitos y reset sobre la placa sigue pendiente.

```sh
clang++ -std=c++11 -Wall -Wextra -Werror tests/control_c2_test.cpp -o /tmp/gtwind-control-c2-test
/tmp/gtwind-control-c2-test
arduino-cli compile --fqbn arduino:avr:uno firmware/gtwind_c2
```

La compilación no conecta cargas ni programa una placa. El firmware seco compilado y el informe se guardan en `outputs/c2-desarrollo-digital-20261003/`. La resistencia a fallos del circuito real no se demuestra con pruebas de lógica.

## Histórico: C1-E1

También se conserva como control de puesta en marcha C2-D1. Para C2 usar las [conexiones de vitrina completa](../docs/06-vitrina-completa-digital.md): la tira LED candidata cambia a **12 V**; D4 sigue entregando únicamente señal al MOSFET. El esquema C1 de luz a 5 V es histórico. No hay válvulas ni modos de cinco salidas implementados.

Abrir `gtwind_c1/gtwind_c1.ino` en Arduino IDE y elegir Uno R3 / ATmega328P. El montaje usa lógica de 5 V y Timer1 a 25 kHz; no emplear el mismo cableado en una placa de 3,3 V sin adaptar señales y alimentación.

Consultar el [esquema y las conexiones de ensayo](../docs/04-preparacion-ensayo-c1.md) antes de conectar cargas. Los GPIO solo entregan señales. El circuito de potencia, sus protecciones, polaridad del PWM, alimentación USB y consumos deben verificarse en banco.

Secuencia: 3 s de arranque, 20 s de habilitación, 7 s de despejado. Segunda pulsación durante arranque/niebla cancela generación; durante despejado se ignora. Tras reinicio queda en espera. Botón a GND, rebote de 35 ms y liberación previa si está retenido al iniciar. Un potenciómetro ajusta duty; no calcula velocidad del aire. Modo de una boquilla, sin válvulas ni sensores.

Prueba de lógica, sin placa:

```sh
clang++ -std=c++11 -Wall -Wextra -Werror tests/ciclo_test.cpp -o /tmp/gtwind-ciclo-test
/tmp/gtwind-ciclo-test
```

Compilación de firmware con el CLI de Arduino instalado:

```sh
arduino-cli compile --fqbn arduino:avr:uno firmware/gtwind_c1
```

Los tests simulan tiempo y pulsaciones. No confirman PWM físico, visibilidad ni resistencia a fallos de componentes. El programa no supervisa agua ni giro del ventilador.
