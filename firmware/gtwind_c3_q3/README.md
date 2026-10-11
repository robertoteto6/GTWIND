# C3-Q3: supervisor Grove candidato

Firmware independiente para Nano ESP32 y S3 N16R8 de banco. [Guía Q3](../../docs/36-electronica-grove-c3-q3.md). Requiere la placa candidata Q3 y dos señales adicionales: petición GPIO9/D6 y /FAULT acondicionado GPIO2/A1. Las posiciones del carrier N16R8 siguen sin medir.

`supervisor_grove.h` porta el contrato Q2; `ajustes_grove.h` se genera desde `data/electronica-grove-q3.json`. `HABILITAR_BANCO_SECO=false`, `HABILITAR_NIEBLA=false` y SIG bajo en los binarios entregados. No se carga ninguna placa.

El sketch captura /FAULT y PG mediante ISR, comparte exclusión mutua con la escritura final y conserva el watchdog de tarea. No proporciona enclavamiento ni watchdog externo. Latencia, brownout, retroalimentación y descarga requieren pruebas físicas.

```sh
python3 gtwind.py electronica-grove --reproducir
```

El flujo comprueba ambos esquemas y placa y compila ambos perfiles con las mismas opciones de memoria que E1. El Nano usa numeración GPIO. E1/M12 permanecen como referencias; Q3 no tiene integración de arnés en la vitrina.
