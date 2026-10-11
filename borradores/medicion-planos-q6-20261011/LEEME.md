# Borrador: cuellos de los planos interiores de la placa C3-Q6

11 de octubre de 2026. Medición independiente y sin registrar. No modifica Q6 ni su entrega; C3-E1 sigue vigente, fabricación no liberada.

La [guía Q6](../../docs/46-circuito-corte-c3-q6.md) dejó sin medir los estrechamientos del cobre entre antipads en los dos planos interiores. `medir_planos_q6.py` los mide sobre el relleno que KiCad guardó tras el DRC nativo, sin abrir KiCad y sin escribir en `electronica/`:

```sh
.venv-cad/bin/python borradores/medicion-planos-q6-20261011/medir_planos_q6.py
```

## Resultado

| Plano | Vías al plano | Cuello mínimo | Dónde |
| --- | ---: | ---: | --- |
| In1.Cu · GND | 47 | 1,54 mm | vía en X = 30,0 · Y = 16,5 mm |
| In2.Cu · +3V3_LOGICA | 31 | 1,62 mm | vía en X = 64,9 · Y = 17,9 mm |

Ningún terminal depende de un paso de cobre más estrecho que 1,5 mm; 49 de los 53 terminales de GND y 21 de los 32 de 3,3 V llegan al tope de 2 mm de la medición. Detalle y huellas de las fuentes en `resultado.json`.

Siete pads pasantes se unen macizos a un plano, que es lo que dificulta soldarlos a mano: `DCDC:2`, `JFAN:1`, `JMCU:1`, `JMIST:1`, `JPOWER:1` y `QLED:S` en GND, y `JMCU:2` en 3,3 V. Son los únicos a los que afectaría un alivio térmico.

## Método y límites

El relleno de cada plano se convierte en una imagen de 0,02 mm por píxel. Para cada vía o pad pasante se busca el corredor de cobre más ancho que todavía lo une con el cuerpo principal del plano, erosionando el cobre y comprobando la conexión. El punto de partida es el mejor situado dentro de su propia isla de 0,3 mm de radio.

Mide continuidad geométrica del cobre nominal. No mide corriente, temperatura, registro entre capas ni las tolerancias de grabado de un fabricante, y no sustituye la revisión del apilado. No detecta astillas de cobre que no estén en el camino de ningún terminal; el relleno ya impone 0,2 mm de espesor mínimo.

## Continuidad

Para incorporarlo a la electrónica haría falta una revisión nueva: añadir la medida como comprobación del flujo con un umbral acordado y decidir si los siete pads pasantes llevan alivio térmico. Ambas cosas cambian fuentes fijadas por Q6.
