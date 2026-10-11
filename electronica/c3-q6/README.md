# C3-Q6: esquemas del circuito de corte candidato

[Guía y alcance](../../docs/46-circuito-corte-c3-q6.md). Fuentes nativas de KiCad generadas desde `data/corte-circuito-q6.json`: esquema de placa, esquema de sistema, bibliotecas locales, pads/redes y colocación. Candidato independiente de M12/E1 y de Q3.

**`gtwind-c3-q6.kicad_pcb` contiene sólo la colocación.** No está ruteada, no tiene planos ni DRC, y no sirve para fabricar.

J7 pad 1 recibe el latido de GPIO4/A3; los pads 2 y 3 van al pulsador de rearme. El firmware Q5 entregado mantiene WDI, carga seca y niebla deshabilitados.

```sh
python3 gtwind.py corte-circuito --reproducir
```

Los informes de la ejecución actual están en `outputs/corte-circuito-q6-20261010`; `resultado=fallido` impide el paquete.
