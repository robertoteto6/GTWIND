# A13-C3 · Revisión candidata del circuito de aire

11 de octubre de 2026. Estudio independiente sobre el circuito seco **C3-M12/N4**. Compara en igualdad de condiciones el montaje registrado con tres revisiones de la entrada y la salida de aire. **M12/N4 y C3-E1 siguen vigentes**; fabricación sin liberar y niebla OFF. No selecciona diseño y no contiene piezas: las variantes son volúmenes de paso candidatos.

## Por qué

Las sondas de A12 del 10 de octubre apuntaban a dos problemas del circuito M12: una necesidad de presión muy superior a la estimada y retroceso amplio en la cámara. A13 mide sobre la geometría registrada dónde se estrecha el paso y comprueba con el mismo cálculo si dos cambios acotados lo corrigen.

Medido sobre el dominio seco de A12, sin coche: la cámara libre tiene 263 cm²; la subida de entrada baja a 34 cm² y desemboca en un colector frontal de 10 mm de fondo y 21 cm² que alimenta desde abajo un panal de 111 mm de alto; tras la rejilla (76 cm² abiertos) el aire baja por 22 cm², cruza un colector de 32 cm² sobre el ventilador y sale por 25 cm². Entre la boca de entrada y la descarga el aire gira 90° seis veces.

## Variantes

| Id | Cambio | Qué conserva |
| --- | --- | --- |
| **REF** | Ninguno: dominio M12 de A12. Es el control. | Todo. |
| **E1** | Entrada frontal directa: abre la pared frontal del extremo de entrada (208 × 110 mm) y prolonga el panal registrado de 12 a 24 mm, a todo el espesor de la pared. Anula boca y subida inferiores. | Cámara, boquillas, mástiles y todo el extremo de salida. |
| **S1** | Salida a todo el ancho: rejilla y plenum pasan de 128 a 208 mm; descenso, colector y descarga, a 192 mm, usando el espacio libre a ambos lados del ventilador desde X = 290 mm. | Ventilador, placa, garganta Ø112 y todo el extremo de entrada. No toca los zócalos del vidrio. |
| **E1S1** | E1 y S1 juntas, sin más cambios. | Cámara, boquillas, ventilador. |

E1 cambia el aspecto del frente: la toma deja de estar oculta en la base y el extremo de entrada muestra un panal. Es una decisión estética que corresponde al usuario; aquí sólo se calcula su efecto.

La configuración editable es `data/revision-circuito-a13.json`. Cada variante declara envolventes de paso retiradas y añadidas, cajas donde se recorta material impreso, piezas y herrajes retirados y elementos generados (rejilla de lamas con el mismo paso que la registrada; panal extruido desde la sección registrada, que falla si no es prismática). Cotas en mm; cálculo en SI.

## Ejecución

```sh
python gtwind.py estado
python gtwind.py revision-circuito --navegador --reproducir
```

Usa la máquina `gtwind-cfd-a12` y OpenFOAM Foundation 14 instalados para A12 (`python cad/instalar_cfd_a12.py`); no modifica Python global ni `.venv-cad`. La primera ejecución tarda alrededor de una hora: cuatro mallas, de dos en dos, y cuatro soluciones seguidas con seis núcleos. El equipo no debe entrar en reposo mientras calcula.

Una malla o una solución se reutilizan únicamente si coinciden las huellas de todas sus entradas y archivos; `checkMesh`, los criterios y el diagnóstico se evalúan siempre de nuevo. Cada cálculo parte de una copia limpia del caso en la máquina. Una comprobación fallida produce salida no nula, informe fallido y paquete `cribado-fallido-a13.zip`, nunca un paquete aprobado.

## Método

**Dominio.** Se reutilizan sin cambios las funciones de A12: 97 STL registrados con sus matrices, vidrio, juntas, herrajes y LED del GLB, relleno del interior de las boquillas hasta sus bocas Ø2 y coche de forma supuesta A6 con las dimensiones históricas. El control debe reproducir el volumen y las áreas de puerto del dominio que A12 registró; si no, la preparación falla. Las envolventes cierran idealmente juntas y huecos fuera del circuito, como en A12. Un herraje cuyo material anfitrión se recorta se conserva como obstáculo y se cuenta; sólo se retiran los cuatro pares de la rejilla sustituida.

**Lo que cambiaría en el montaje.** Para cada variante se listan las piezas M12 recortadas o retiradas con su volumen, los herrajes que quedarían dentro del paso y la intersección de los pasos nuevos con las reservas de recorridos, conectores, control y módulos del catálogo. Es una comprobación de espacio a nivel de volumen: no hay uniones, juntas, impresión ni mantenimiento comprobados.

**Cálculo.** Física, pasos de malla, niveles de refinamiento, esquemas y solucionadores son los de A12, leídos de su configuración fijada por huella. A13 sólo cambia tres cosas:

- Impulsión: caudal impuesto en la descarga y presión total ambiente en la entrada, sin zona de fuerza. Es la decisión del usuario del 10 de octubre para A12, aplicada aquí en el módulo de A13; `cad/openfoam_a12.py` no se modifica y A12 sigue pendiente de incorporarla.
- Alcance: una condición (0,30 m/s equivalentes, SST, coche histórico), malla gruesa de A12 y 800 iteraciones.
- Refinamiento local: las zonas de panal y rejilla se extienden a la geometría de cada variante.

Los diccionarios del control son idénticos byte a byte a los de la sonda de caudal impuesto del 10 de octubre, salvo el número de subdominios.

**Criterios.** Malla: criterio revisado de A12 (`checkMesh -allTopology -allGeometry`, una región, siete puertos, sólo celdas cóncavas como incidencia declarada). Integrales: balance global y caudales impuestos dentro del 0,1 %; presión estática en la descarga con oscilación menor del 5 % de su media en las últimas 200 iteraciones. Los residuos se registran sin criterio, como incidencia declarada: con retroceso amplio no alcanzan 10⁻⁵. El 5 % se fijó sabiendo que la sonda del 10 de octubre oscilaba un 3 %; se compensa exigiendo que una diferencia entre variantes supere cinco veces la oscilación observada para declararla.

**Magnitudes.**

- *Presión necesaria*: presión estática media en la frontera de descarga, cambiada de signo, con el caudal objetivo impuesto. Incluye la energía del chorro que se pierde al salir.
- *Retroceso junto al coche*: fracción del área con velocidad contraria al avance, media de seis secciones de cámara entre X = 65 y 300 mm.
- *Caudal por el tercio inferior*: parte del caudal neto que cruza el tercio bajo de la cámara, donde está el coche. Con reparto uniforme sería un tercio; negativo significa corriente invertida.
- *Pérdidas por tramos*: diferencias de presión total ponderada por caudal entre cortes. Los cortes interpolan el campo y su caudal se aparta del impuesto; el reparto por tramos es orientativo y la presión necesaria no depende de él.
- *Régimen del ventilador*: estimación supuesta. Circuito cuadrático por el punto calculado frente a una recta entre las dos cifras nominales del fabricante (presión estática máxima y caudal libre, `data/c3-minimal.json`) y leyes de semejanza. La curva instalada es desconocida.

## Entrega

`outputs/revision-circuito-a13-20261011/` contiene geometría comparada, casos con registros y series, último campo completo de cada variante y U/p de los dos anteriores, `comparacion.json`, `INFORME.md`, visor local sin red y paquete con fuentes y huellas. Las superficies STL, reconstruibles bit a bit, figuran en el manifiesto con su huella y no se duplican en el ZIP.

`--reproducir` extrae el paquete en una carpeta temporal, comprueba todas las huellas, reconstruye superficies y diccionarios con las fuentes empaquetadas, relee el diagnóstico de los campos empaquetados y verifica el visor. No recalcula mallas ni soluciones: eso lo hace el mismo comando desde las fuentes.

## Resultado del cribado

Las cuatro variantes cumplen los criterios de malla, balance y estabilidad. A 0,30 m/s equivalentes:

| Variante | Presión necesaria (Pa) | Respecto a M12 | Retroceso junto al coche | Caudal por el tercio inferior | Régimen estimado del ventilador |
| --- | ---: | ---: | ---: | ---: | ---: |
| REF · M12 registrado | 71,5 | control | 41 % | −40 % | 114 % |
| E1 · Entrada frontal directa | 51,4 | 72 % | 7 % | 28 % | 99 % |
| S1 · Salida a todo el ancho | 39,4 | 55 % | 44 % | −34 % | 88 % |
| E1S1 · Ambas | 14,2 | 20 % | 6 % | 29 % | 58 % |

- **M12.** Todo el caudal neto cruza la cámara por el tercio superior y a la altura del coche la corriente media va hacia atrás: el colector frontal lleva el aire a más de 3 m/s hasta lo alto del panal. La presión necesaria supera la estática máxima nominal del ventilador (67,7 Pa), así que con esas cifras el caudal objetivo no se alcanza.
- **E1** corrige el reparto en la cámara, que queda cerca del tercio por franja, y elimina los cerca de 22 Pa que se perdían antes de llegar a ella. El retroceso restante se concentra tras los mástiles y junto a la rejilla.
- **S1** reduce de unos 45 a unos 13 Pa la pérdida desde la rejilla hasta la descarga. No cambia el flujo de la cámara: su diferencia de retroceso frente a M12 no es declarable.
- **E1S1** combina ambos efectos y necesita la quinta parte de la presión de M12.
- Ningún paso nuevo atraviesa reservas de recorridos, conectores, control o módulos. E1 afecta a 6 piezas M12 y S1 a 10; quedan herrajes dentro de los pasos que habría que reubicar.

Las cifras exactas, su oscilación, las pérdidas por tramos y las listas de piezas están en `INFORME.md`, `comparacion.json` y `geometria-comparada.json` de la entrega; el [comparador local](../outputs/revision-circuito-a13-20261011/visor-revision-a13.html) muestra además la velocidad en dos planos verticales. Si este resumen y la entrega difieren, manda la entrega.

## Límites

Una sola malla gruesa, sin contraste de mallas: las cifras absolutas pueden cambiar y sólo se interpretan diferencias entre variantes calculadas igual. Flujo con oscilación residual. Juntas cerradas idealmente; ventilador sin palas, giro ni curva; coche de forma supuesta y dimensiones de la miniatura desconocidas; sin aerosol, gotas ni visibilidad. No es la campaña A12, que conserva sus nueve casos, su contraste de mallas y sus decisiones pendientes, ni sustituye un ensayo.

## Siguiente paso

Elegir qué variante desarrollar. Después, CAD de las piezas afectadas con comprobación de encaje, dieciocho servicios y mantenimiento, y cálculo con contraste de mallas antes de proponer una revisión de montaje.
