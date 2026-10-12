# A14-C3 · Peine de trazas sobre E1S1

12 de octubre de 2026. Estudio independiente sobre el circuito candidato **E1S1 de A13**. Compara en igualdad de condiciones cuatro formas de sujetar y repartir las salidas de humo delante del coche. **M12/N4 y C3-E1 siguen vigentes**; fabricación sin liberar y niebla OFF. No selecciona diseño y no contiene piezas: los soportes son volúmenes candidatos.

## Por qué

El usuario eligió E1S1 el 11 de octubre porque quiere el mejor efecto visual de las trazas sobre el coche. El 12 de octubre admitió rediseñar mástiles, conductos o lo necesario, y añadir boquillas, siempre que no aumente el exterior de 400 × 240 × 210 mm.

E1S1 corrige el aire que llega al coche, pero conserva los tres mástiles de M12. Cada mástil es un poste plano de 24 × 92 mm puesto de cara al aire a 3 mm del panal; cuatro de las cinco boquillas sueltan el humo 20 mm detrás de un poste. A13 ya situaba ahí el retroceso que quedaba. El coche supuesto empieza 30 mm después del panal: no hay distancia para que una estela se cierre antes de llegar a él.

## Variantes

Todas parten del dominio E1S1 de A13. El control debe reproducirlo bit a bit —la configuración declara su huella, volumen y áreas de puerto—; si no, la preparación falla.

| Id | Soporte | Dónde quedan las salidas |
| --- | --- | --- |
| **M12** | Ninguno nuevo: tres postes y cinco boquillas registrados. Es el control. | X = 53 mm; las tres centrales en Y = 110, 120 y 129,5 mm. |
| **FINO** | Peine exento. Tres perfiles verticales de 4 mm de espesor sobre el suelo, de canto al aire: uno central de 20 mm de cuerda y dos laterales de 14 mm. | X = 50 mm; las centrales alineadas en el plano medio. |
| **PANAL** | Peine integrado. Una carena de 12 mm prolonga el nervio central de 7,1 mm que el panal ya tiene donde se unen sus dos mitades; dos nervios laterales de 4 mm dentro del panal llevan su propia carena. | X = 40 mm, 15 mm después del panal. |
| **CELDA** | Ninguno en la cámara. El nervio central del panal se abre en una columna de once celdas de 4,9 mm, y cada salida es una aguja de Ø2 mm que corre por dentro de una celda abierta, apoyada en su pared. | X = 27 mm: asoman 2 mm del panal, dentro del aire que sale de su propia celda. |

FINO, PANAL y CELDA retiran los tres mástiles, las cinco guías, sus cinco tapas, las cinco boquillas y sus 32 herrajes. FINO sigue trayendo los tubos por el suelo, como M12. PANAL y CELDA los traen por la pared frontal, por el hueco que E1 deja libre al anular la subida inferior, y obligan a diseñar el peine junto con las piezas de entrada de E1. En CELDA la alimentación de cada aguja dentro de la pared no está diseñada: el cálculo sólo ocupa el aire con las agujas.

Ningún soporte puede salir del exterior de la vitrina ni entrar en la reserva del coche; la configuración que lo intente se rechaza.

## Salidas y sondas

Las cinco salidas activas llevan los caudales N4 y bocas de Ø2 mm, como en A12 y A13. En FINO y PANAL ocupan las mismas posiciones: flancos a 45 mm del suelo en Y = 50 y 190 mm, y plano medio a 25, 55 y 80 mm.

Nueve salidas añadidas se leen sin chorro: en el plano medio a 15, 35, 45, 65 y 92 mm del suelo, y en cada flanco a 25 y 62 mm. Con ellas el peine suma catorce salidas: ocho en el plano medio, de 15 a 92 mm, y tres por flanco. Es un reparto candidato; el caudal de niebla disponible es desconocido y el reparto entre catorce salidas no se ha calculado.

En CELDA las catorce salidas siguen la retícula del panal, de 9,5 mm de paso: plano medio en Y = 119,45 mm a 13, 22, 32, 41, 51, 60, 79 y 89 mm del suelo, y flancos en Y = 52,75 y 186,15 mm a 22, 41 y 60 mm.

Seis sondas de aire libre, a 35 mm del plano medio y lejos de cualquier soporte, dan en cada variante la referencia de lo que haría una traza sin soporte en ese mismo campo.

## Ejecución

```sh
python gtwind.py estado
python gtwind.py peine-trazas --navegador --reproducir
```

Usa la máquina `gtwind-cfd-a12` y OpenFOAM Foundation 14 de A12, sin modificar Python global ni `.venv-cad`. La primera ejecución tarda alrededor de hora y media: cuatro mallas, de dos en dos, y cuatro soluciones seguidas con seis núcleos. El equipo no debe entrar en reposo mientras calcula.

Una malla o una solución se reutilizan únicamente si coinciden las huellas de todas sus entradas; `checkMesh`, los criterios y las lecturas se evalúan siempre de nuevo. Una comprobación fallida produce salida no nula, informe fallido y paquete `cribado-fallido-a14.zip`, nunca un paquete aprobado.

## Método

**Dominio y cálculo.** `cad/peine_trazas_a14.py` reutiliza sin modificarlos los módulos de A12 y A13: mismas piezas registradas, mismo coche supuesto, misma física, esquemas, caudal impuesto en la descarga, 800 iteraciones y criterios de malla, balance y estabilidad. Sólo cambia una cosa común a las cuatro variantes: la zona fina del panal, de 1,4 mm, se prolonga hasta X = 58 mm para resolver soportes de 4 mm donde nacen las trazas. Por eso el control no es numéricamente idéntico a A13-E1S1, aunque su geometría sí lo es; el informe da su presión para contrastarla.

**Sección ocupada.** Parte de la sección de cámara que tapan soportes y salidas en su tramo más cerrado entre el panal y el coche. Se mide en CAD, sin coche.

**Trazas.** Cada traza es el recorrido del campo medio calculado desde 1 mm por delante de una salida. De cada una se lee:

- *Velocidad inicial*: media en sus primeros 20 mm respecto a los 0,30 m/s equivalentes.
- *Alcance* y si llega a la cola del coche, si retrocede antes de llegar a ella y dónde cruza las alturas de capó, techo y cola.
- *Longitud junto al coche*: tramo a menos de 10 mm de la carrocería supuesta.
- *Índice de dispersión*: viscosidad turbulenta modelada acumulada sobre el tiempo de recorrido, dividida por la de un recorrido recto a la velocidad equivalente con la turbulencia supuesta en la entrada. Vale 1 en aire sin perturbar a esa velocidad, baja en aire más rápido y crece con la turbulencia que cruza la traza y con el tiempo que pasa en aire lento.
- *Estabilidad*: el recorrido se repite en los tres campos guardados y debe coincidir dentro de 5 mm a la altura del techo.

Con eso cada traza recibe una clase, que es una ayuda de lectura con umbrales supuestos declarados en `data/peine-trazas-a14.json`, no un criterio de aprobación:

- *Limpia*: índice hasta 2, sin retroceso y con recorrido estable.
- *Agitada*: llega al techo, pero retrocede, cambia de recorrido o tiene un índice intermedio.
- *Revuelta*: índice desde 10.
- *Impacta*: termina sobre la carrocería antes del techo. Es una línea de remanso: el cálculo se detiene ahí; el humo real se repartiría sobre la superficie.
- *No llega*: se queda en una zona de aire parado o en retroceso.

## Entrega

`outputs/peine-trazas-a14-20261012/` contiene geometría comparada, casos con registros y series, último campo completo de cada variante, `comparacion.json`, `INFORME.md`, visor local sin red y paquete con fuentes y huellas. El [visor](../outputs/peine-trazas-a14-20261012/visor-peine-a14.html) dibuja en perfil y en planta el recorrido de cada traza con su clase, los soportes y las zonas de aire parado o en retroceso.

`--reproducir` extrae el paquete en una carpeta temporal, comprueba todas las huellas, reconstruye superficies y diccionarios con las fuentes empaquetadas, relee secciones y trazas de los campos empaquetados y verifica el visor. No recalcula mallas ni soluciones: eso lo hace el mismo comando desde las fuentes.

## Resultado del cribado

Las cuatro variantes cumplen los criterios de malla, balance y estabilidad. A 0,30 m/s equivalentes:

| Variante | Sección ocupada donde nacen las trazas | Activas limpias | Velocidad inicial de las activas | Añadidas limpias | Añadidas que llegan a la cola | Presión necesaria (Pa) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| M12 · Mástiles M12 | 27 % | 0 de 5 | 11 % | — | — | 14,0 |
| FINO · Peine exento fino | 4,0 % | 5 de 5 | 60 % | 6 de 9 | 6 de 9 | 13,9 |
| PANAL · Peine integrado en el panal | 4,8 % | 3 de 5 | 39 % | 6 de 9 | 9 de 9 | 14,0 |
| CELDA · Agujas dentro del panal | 0,4 % | 5 de 5 | 57 % | 9 de 9 | 9 de 9 | 13,9 |

- **M12.** Las cinco trazas nacen en aire parado o en retroceso, retroceden antes de la cola y cambian de recorrido entre los campos guardados: ninguna es limpia. Entre los postes el aire va a más del doble de la velocidad equivalente.
- **FINO.** Las cinco activas salen limpias y estables. De las añadidas fallan tres del plano medio, a 15, 65 y 92 mm: sin chorro, el aire lento que dejan el perfil y el nervio central del panal las lleva al suelo o al techo antes de llegar al coche.
- **PANAL.** Los flancos salen limpios. En el plano medio retroceden dos de las tres activas y quedan agitadas tres añadidas: la carena no cierra la estela del nervio central de 7,1 mm.
- **CELDA.** Las catorce salidas son limpias, estables y llegan a la cola. Las añadidas, sin chorro, nacen a la velocidad equivalente (mediana del 99 %): es la única variante sin estela propia en el plano medio.
- El circuito no cambia. La presión necesaria queda en 13,9–14,0 Pa en las cuatro, como en A13-E1S1 (14,2 Pa). Quitar los postes baja el retroceso medio junto al coche del 8,6 % al 5 %.
- En las tres variantes sin postes queda retroceso en torno al 15 % de la sección entre 30 y 52 mm de la entrada. No depende del soporte: es el marco que rodea al panal, cuya ventana es menor que la cámara.
- En CELDA sólo las dos trazas más bajas del plano medio pasan a menos de 10 mm de la carrocería: la de 13 mm recorre 264 mm por debajo del coche y la de 22 mm, 112 mm sobre el morro y el capó. Las demás pasan altas sobre el techo. Depende de la forma supuesta del coche y de una malla gruesa junto a él.

Las cifras exactas, las catorce salidas una por una y las sondas de aire libre están en `INFORME.md` y `comparacion.json` de la entrega. Si este resumen y la entrega difieren, manda la entrega.

## Límites

Una sola malla, sin contraste: sólo se interpretan diferencias entre variantes calculadas igual. Flujo con oscilación residual. La turbulencia es la de un modelo RANS a un Reynolds bajo, con intensidad de entrada supuesta: el índice ordena variantes, no predice milímetros de anchura. Las salidas añadidas no inyectan caudal. Coche de forma supuesta y miniatura sin medir; ventilador sin palas ni curva. Sin aerosol, gotas, evaporación ni visibilidad: el estudio no predice la imagen. No sustituye a A12/A13 ni a un ensayo.

El panal de E1 tiene celdas de 8,7 mm y 24 mm de largo. Una retícula más fina y una malla tras ella son prácticas habituales en túneles de humo, pero esta malla de cálculo no las resuelve y quedan sin evaluar.

## Siguiente paso

Elegir soporte y reparto de salidas; CELDA es la variante mejor situada en este cribado. Después, CAD de las piezas de entrada de E1S1 con el peine dentro del panal —alimentación de cada aguja, desmontaje y limpieza—, comprobación de encaje, servicios y mantenimiento, recálculo del reparto de caudal para el número de salidas elegido y cálculo con contraste de mallas antes de proponer una revisión de montaje. Al rediseñar el panal conviene llevar su ventana hasta el vidrio y decidir su retícula.
