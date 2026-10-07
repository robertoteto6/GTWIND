# C3-N3 · Alimentación, reparto y arranque de la niebla

Continuación posterior: [N4/M12](30-entrada-aire-y-boquillas-c3.md) convierte las colas y una entrada de 30 mm en CAD. Este documento conserva el estudio N3 con entrada equivalente de 20 mm.

7 de octubre de 2026. Estudio digital sobre **C3-M11**, con cinco boquillas simultáneas y coche Huracán Performante 1:18. M11 es la base de cálculo conservada de este estudio N3. N3 propone cambios internos de boquilla y una entrada de aire; todavía no modifica sus STL ni libera fabricación.

[Visor de reparto](../outputs/c3-niebla-20261007/visor-niebla.html) · [Resultados completos](../outputs/c3-niebla-20261007/analisis-niebla.json) · [Comparación CSV](../outputs/c3-niebla-20261007/comparacion.csv) · [Registro de ensayo](../outputs/c3-niebla-20261007/registro-ensayos.json) · [Paquete reproducible](../outputs/c3-niebla-20261007/estudio-niebla-c3-n3.zip).

## Propuesta que merece ensayarse

Conservar los tubos **6/4 mm**, los cinco codos y salidas interiores **Ø2 mm**, y equilibrar mediante el paso interior de los **13 mm rectos de cola** de cada boquilla sustituible. La boquilla completa se retiraría para limpiar o sustituir ese paso: no se propone un tapón suelto dentro del tubo. Mantener las bridas y el exterior es una intención de diseño; N3 no entrega ni verifica una geometría modificada.

| Ramal | Punta CAD XYZ, mm | Altura sobre suelo | Tubo de eje, mm | Interior de cola propuesto, mm |
| --- | --- | ---: | ---: | ---: |
| T1 | 53; 50; 135 | 45 mm | 62,57 | 1,80 |
| T2 | 53; 110; 115 | 25 mm | 179,83 | 2,00 |
| T3 | 53; 120; 145 | 55 mm | 241,83 | 2,20 |
| T4 | 53; 129,5; 170 | 80 mm | 298,33 | 2,50 |
| T5 | 53; 190; 135 | 45 mm | 351,25 | 3,20, conservado |

Los diámetros se redondean a 0,05 mm como **serie matemática de comparación**, sin atribuir esa precisión a una impresora. Los tubos siguen teniendo las mismas longitudes; ninguna fila es una medida de corte. Las puntas conservan dirección +X, dos laterales a 45 mm y tres centrales a 25/55/80 mm. Sus posiciones se toman del catálogo M11. La miniatura no está medida: esos niveles aún no se pueden identificar con capó, techo o alerón reales.

No se igualan las longitudes de tubo: añadir tubo al ramal corto aumentaría volumen, espacio ocupado y superficies de depósito. Tampoco se estrecha el transporte entero. Se concentra el ajuste en un tramo desmontable, con el inconveniente de un paso mínimo menor y transiciones nuevas todavía sin caracterizar.

## Qué mejora el cálculo y qué sigue abierto

Se reproduce primero la comparación M10 conservada en M11: **1,431× mayor/menor caudal** y 6,246 Pa para alcanzar 0,30 m/s en la salida más lenta, omitiendo entrada y pérdidas locales. Esta coincidencia se comprueba, no se toma de una tabla sin contrastar.

La referencia N3 añade una entrada hipotética Ø4 × 20 mm y pérdidas locales sintéticas K2. En ella:

| Configuración | Mayor/menor caudal | Presión exterior–puntas necesaria | Aire portador total |
| --- | ---: | ---: | ---: |
| Boquillas actuales, cola Ø3,2 | 1,380× | 7,068 Pa | 0,325 L/min |
| Colas equilibradas sin redondear | 1,000× | 6,451 Pa | 0,283 L/min |
| Colas propuestas redondeadas | **1,009×** | **6,477 Pa** | **0,284 L/min** |

La velocidad mínima de comparación, **0,30 m/s**, es ilustrativa. Se conserva el mismo diámetro de salida, por lo que igualar caudal también iguala velocidad en este modelo. No se han igualado intensidad óptica ni concentración de gotas. Al frenar los ramales cortos baja el caudal total requerido y, con él, la pérdida del tramo común; el ajuste no aumenta la capacidad del ramal largo.

Con errores de interior **independientes y supuestos** de −0,1/0/+0,1 mm, los 243 casos llegan a **1,121×** de diferencia y una velocidad mínima de 0,281 m/s a la misma presión. Son sensibilidades, no tolerancias comerciales. Con presiones de punta distintas, una T5 a +0,5 Pa respecto a las otras devuelve aire en los casos de suministro de 0,5 y 1 Pa. El solver conserva ese flujo inverso.

La propuesta puede introducir deposición y pérdidas en sus estrechamientos. Una mejora de resistencia ideal no garantiza una mejora de niebla. Hay que medir las cinco ramas abiertas, ajustar con boquillas sustituibles y repetir con niebla antes de cerrar los diámetros. La investigación sobre pérdidas de aerosol considera sedimentación, difusión y deposición en curvas y contracciones; N3 no traslada automáticamente sus correlaciones a gotas de agua sin tamaño medido. [von der Weiden et al., 2009](https://amt.copernicus.org/articles/2/479/2009/amt-2-479-2009.html).

## Entrada de aire y presión disponible

El circuito previsto es **aire exterior → entrada seca del depósito → volumen de atomización → tubo común → distribuidor → cinco boquillas → cámara → extractor**. Para aspiración pasiva debe existir diferencia suficiente entre el exterior y las puntas. La campana cerrada no puede sostener caudal continuo sin una entrada definida.

N3 compara un paso recto equivalente de 20 mm, con interiores de 2/4/6 mm. No es un racor seleccionado ni un taladro autorizado sobre la campana actual. Con las colas propuestas y K2:

| Entrada hipotética | Pérdida solo de entrada | Diferencia total exterior–puntas |
| --- | ---: | ---: |
| Ø2 mm | 7,084 Pa | 13,119 Pa |
| **Ø4 mm** | **0,443 Pa** | **6,477 Pa** |
| Ø6 mm | 0,087 Pa | 6,122 Pa |

Ø4 es un candidato para el próximo diseño por su pérdida menor que Ø2; Ø6 exige más espacio y aporta una reducción adicional relativamente pequeña en este escenario. Si se añade malla, filtro, laberinto, válvula o tubo de entrada, su resistencia se suma: estas cifras no los incluyen.

La próxima integración debe situar la toma en el volumen seco de la campana, por encima del nivel de agua y fuera de la proyección directa del atomizador; evitar un camino directo desde entrada a salida que no recoja aerosol. Nivel máximo, posición del transductor, protección frente a salpicaduras, puerto y accesos requieren cotas reales. No hay ubicación CAD, junta ni integración comprobadas en N3.

La presión disponible permanece **desconocida**. No se sustituye por la presión estática máxima del ventilador. Con apenas 0,5 Pa de diferencia exterior–puntas, el caso propuesto calcula alrededor de 0,025 m/s en la salida; el equilibrio no resuelve falta de presión. Si el banco muestra que la aspiración no basta, estudiar una fuente de aire portador regulable hacia el depósito y su integración, sin dar por cerrados bomba, electrónica o caudal. Una bomba tampoco debe aceptarse por su presión máxima sin conocer el punto de trabajo.

## Arranque, recorrido y condensación

El reparto estacionario no elimina el desfase de llenado. Solo los tubos de T1 y T5 contienen aproximadamente **0,79 y 4,41 mL**. En el caso propuesto, volumen de tubo dividido por caudal da **0,83 y 4,67 s**, más unos 0,52 s del tubo común. Son tiempos característicos de sustitución de aire a régimen, **no llegada de niebla ni un temporizador de precarga**: omiten depósito, colector, conexiones, boquillas, mezcla, gotas y arranque.

En el banco habrá que distinguir cuatro etapas: establecer corriente, introducir niebla y observar llenado, medir el efecto útil con las cinco trazas, y cortar atomización manteniendo el aire hasta despejar. El efecto útil comienza cuando el criterio de visibilidad acordado se cumple en las cinco salidas. La experiencia buscada sigue siendo un ciclo de 15–30 s; si la precarga deja insuficiente tiempo útil dentro de ese ciclo, revisar suministro o recorridos. N3 no cambia temporizadores ni habilita la niebla en el firmware C3-E1.

Los recorridos actuales incluyen puntos bajos y ascensos, especialmente T5. El fondo de goteo no drena automáticamente el interior de un tubo. Antes de modificar pendientes, localizar acumulaciones, decidir si se necesita un punto de vaciado accesible y verificar que no cree fuga de aspiración. No se declara retorno de condensado al vaso por gravedad ni limpieza del circuito instalada. La campana, el distribuidor accesible y las boquillas desmontables deben poder inspeccionarse después de ciclos repetidos.

## Plan de medidas preparado

El registro contiene **nueve ensayos vacíos**, tres repeticiones por fase: aire seco, niebla con cámara vacía y niebla con miniatura. Todos usan cinco salidas abiertas. Las pruebas aisladas N1 siguen como diagnóstico aparte; no se añaden modos de producto.

1. Registrar montaje y cualquier cambio respecto a M11, miniatura/posición, método, ajuste del extractor y vídeo. Medir presión exterior, campana, distribuidor y cada punta con la misma referencia. Medir caudal de cada ramal mediante un método documentado, y U media de sección por separado. Las tomas de medida y conexiones de banco no están diseñadas en N3.
2. Con aire seco, contrastar presión total, pérdida de entrada y reparto. Revisar fugas e inversión de flujo antes de interpretar un ramal débil como un defecto de atomización. Repetir bajo la misma configuración; los cinco instrumentos o conexiones de medida no deben introducir diferencias sin contabilizarlas.
3. Introducir niebla sin coche y registrar llegada por ramal, continuidad visible, goteo y agua acumulada. Igual caudal de aire con distinta visibilidad puede indicar pérdidas o concentración, y requiere diagnóstico independiente.
4. Repetir con la miniatura medida. Anotar si cada nivel describe la carrocería deseada, cuánto tiempo permanece útil el efecto dentro del ciclo completo y cómo despeja al cortar niebla. Repetir tres veces y conservar los vídeos; no obtener esos tiempos del volumen/caudal calculado.

Vacío significa desconocido; cero es una medida. Regenerar conserva cualquier registro existente y sus fuentes originales. La plantilla no se rellena con resultados sintéticos de cálculo.

## Modelo, fuentes y verificación

Para cada tramo recto: R = 128 μ L / (π d⁴). Para cada sensibilidad local: B = K ρ / (2 A²), y Δp = R Q + B Q |Q|. Se invierte cada relación con signo y se resuelve la presión del nodo por continuidad mediante bisección. La entrada y el común están en serie y transportan la suma de caudales, no el caudal de un ramal. μ=1,81×10⁻⁵ Pa·s y ρ=1,2 kg/m³ son hipótesis de aire seco. [OpenStax](https://openstax.org/books/college-physics/pages/12-4-viscosity-and-laminar-flow-poiseuilles-law) · [DOE, pérdidas de carga](https://www.energy.gov/ehss/articles/doe-hdbk-10123-92).

**K0/K2/K8 son sensibilidades sintéticas; no son cotas de incertidumbre ni coeficientes calibrados para este bajo Reynolds.** K2 asigna K=2 referido a la salida Ø2, K=0,5 por curva de transporte referido a Ø4, y K=2 a común y entrada referidos a sus diámetros respectivos. K8 usa 8/2/8/8. El caso K0 elimina esos términos. Las nuevas contracciones/expansiones de las colas no tienen K propio; comparar otros K generales no demuestra que estén acotadas sus pérdidas. Tampoco se resuelve el perfil en desarrollo ni la cámara común.

Se comprueban las huellas de siete entradas, revisiones M10/M11, conservación de tubos y metadatos de boquillas, y los cinco STL de boquilla actuales. Se rechazan entradas cambiadas. Las longitudes provienen del radio R10 comprobado de M10; su preservación y ausencia de interferencias en M11 se contrastan con el informe M11. Esto no verifica geometría de las propuestas.

Ocho pruebas contrastan conservación y presión, red lineal anterior, inversa cuadrática con signo, red en serie, reproducción M10, equilibrio, sensibilidad de diámetros, rechazo de fuentes cambiadas y preservación del registro. El visor recorre 27 combinaciones y se comprueba a 320/390/768/1360 px. El paquete se reconstruye en una carpeta temporal conservando el registro ensayado.

```sh
python3 cad/analizar_niebla_n3.py
python3 tests/niebla_n3_test.py
python3 cad/preparar_niebla_n3.py
node tests/niebla_n3_visor_test.cjs
python3 cad/empaquetar_niebla_n3.py
python3 tests/niebla_n3_reproduccion_test.py
```

Cálculo y preparación usan Python estándar. La prueba visual requiere Playwright y Chrome, con `GTWIND_NODE_PACKAGES`/`GTWIND_CHROME` cuando corresponda. A8 y sus registros siguen asociados a M6; N3 usa posiciones M11 para el visor y el plan, sin convertir A8 en un simulador de cinco trazas ni simular aerosol.

La siguiente revisión mecánica debe integrar la entrada de aire, modelar las boquillas candidatas, comprobar pasos internos y mantenimiento, y definir gestión de condensado. Después se contrastará en banco antes de cerrar diámetros o activar niebla.
