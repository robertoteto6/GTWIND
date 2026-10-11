# C3-Q3: placa de interfaces candidata

[Guía y alcance](../../docs/36-electronica-grove-c3-q3.md). Fuentes nativas de KiCad, bibliotecas locales, pads/redes y colocación. Candidato independiente a M12/E1; fabricación no liberada y sin Gerber.

J6 pin 1 recibe GPIO9/D6; J6 pin 2 entrega /FAULT a GPIO2/A1. El firmware entregado deshabilita niebla y carga seca. Los dos hilos adicionales no tienen encaje o mantenimiento comprobados en M12.

```sh
python3 gtwind.py electronica-grove --reproducir
```

El generador rehace placa, esquemas y bibliotecas y ejecuta ERC/DRC con paridad. Los informes de la ejecución actual se encuentran en `outputs/electronica-grove-q3-20261008`; `resultado=fallido` impide el paquete.
