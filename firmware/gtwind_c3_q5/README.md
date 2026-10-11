# Control coordinado C3-Q5

Candidato independiente para Nano ESP32 y S3 N16R8 de banco. Une ventilador y carga seca en una sola secuencia y prepara el latido ligado a trabajo completado. [Alcance, límites y reproducción](../../docs/44-control-coordinado-c3-q5.md).

Niebla, carga seca y salida WDI OFF en los binarios entregados. WDI propuesto en GPIO4/A3; circuito y arnés externos pendientes. No cargar sobre E1/Q3 ni interpretar compilación como validación física.

`python3 gtwind.py control-coordinado --reproducir` comprueba lógica y compila ambos perfiles, sin subir a una placa. Configuración editable en `data/control-coordinado-q5.json`.
