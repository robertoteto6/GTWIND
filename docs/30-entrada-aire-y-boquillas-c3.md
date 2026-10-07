# C3-M12 / N4 · Entrada de aire y boquillas candidatas

7 de octubre de 2026 · continuación digital de C3-E1/M11 y del estudio N3.

El montaje incorpora una entrada desde el exterior hasta la campana y cuatro boquillas con colas distintas. Conserva el exterior **400 × 240 × 210 mm**, el vidrio sin marcos, el coche 1:18, las cinco salidas simultáneas, los seis tubos 6/4 y las doce rutas eléctricas. No habilita niebla ni modifica C3-E1.

[Visor con cortes](../outputs/c3-entrada-boquillas-20261007/visor-vitrina.html) · [Montaje GLB](../outputs/c3-entrada-boquillas-20261007/3d/vitrina-ensamblada.glb) · [Paquete editable](../outputs/c3-entrada-boquillas-20261007/entrada-boquillas-c3-m12.zip).

## Cambios y compatibilidad

Son **97 STL de montaje y 155 pares M3**, sin tornillos adicionales. **91 STL son idénticos a M11**. Cambian `base_1_2`, `campana_deposito` y cuatro boquillas; T5 conserva su STL. Se entrega también el cupón general conservado fuera del montaje. Las otras muestras históricas no forman parte de esta entrega.

Usar la base y campana M12 juntas. La campana nueva incorpora un conducto hasta la pared posterior: la base M11 impediría su encaje y elevación. La base M12 tiene una ranura abierta hacia arriba para liberarlo tras retirar el conjunto de suelo. El hueco no incorpora junta, filtro ni tapón. No se declara estanqueidad exterior de la base.

Los suelos, puentes, zócalos del vidrio, soportes y guías de las boquillas se conservan. Los componentes comerciales siguen siendo envolventes nominales. Las huellas del firmware y la placa C3-E1 se comprueban, sin cambiar sus programas ni redes. La entrega E1/M11 completa se conserva como antecedente y fuente eléctrica; este ZIP es una entrega mecánica.

## Entrada de aire

El conducto recto es parte de la campana, con **interior Ø4, exterior Ø8 y longitud nominal de 30 mm** entre la cara interior de la pared y el exterior. Su eje va de **[90, 210, 77] a [90, 240, 77] mm**. La perforación se prolonga 3,1 mm hacia la cavidad y 0,1 mm hacia fuera para evitar tapas residuales de las operaciones geométricas; esos excesos no añaden tubo recto a la red hidráulica.

La ranura en la base empieza en [85,8; 234; 72,8] mm y mide 8,4 × 6,2 × 17,4 mm. La boca queda enrasada con la cara posterior Y=240. El conducto queda bajo el suelo y separado de la reserva del vaso, los herrajes y los servicios en las comprobaciones nominales. No aumenta las dimensiones exteriores ni requiere un tubo externo.

El borde inferior del paso interior está a **Z=75 mm**. **No se ha fijado ni medido un nivel máximo de agua**: esta geometría no permite afirmar que la toma esté siempre seca. Antes de fabricar se deberán cotejar vaso, borde, transductor y nivel, y determinar si se necesita un deflector desmontable contra salpicaduras. No se supone una posición del atomizador para afirmar ausencia de un atajo directo entre entrada y salida de aerosol. La toma no tiene antirretorno ni protección frente a vuelco.

La toma establece un camino geométrico desde el ambiente. Su capacidad de aspirar niebla depende de la presión instalada y de las pérdidas reales; ninguna se ha medido. Tampoco se ha comprobado si el aire entrante recoge suficiente aerosol sobre el vaso.

## Boquillas sustituibles

Las colas trasladan las propuestas redondeadas de N3 al CAD. El exterior, las espigas, la brida, la posición de salida, el codo R8 y su paso Ø2 se conservan. El usuario puede sustituir la boquilla completa abriendo la guía en banco.

| Ramal | Interior de cola | Longitud de cola | Codo y salida |
| --- | ---: | ---: | ---: |
| T1 | 1,80 mm | 13 mm | Ø2 mm |
| T2 | 2,00 mm | 13 mm | Ø2 mm |
| T3 | 2,20 mm | 13 mm | Ø2 mm |
| T4 | 2,50 mm | 13 mm | Ø2 mm |
| T5 | 3,20 mm | 13 mm | Ø2 mm |

Los interiores conectan la entrada y el codo sin obstáculos en las sondas. Un testigo ligeramente mayor que cada diámetro choca con la pared exportada: así se comprueba también que no se haya conservado por error el antiguo interior Ø3,2. La captura axial ±0,5 mm por las guías se mantiene.

La transición entre cola y codo es abrupta. Sus pérdidas y deposición de gotas no están calibradas. Los diámetros pequeños requieren comprobar fabricación, limpieza e interior real; el STL no certifica el diámetro impreso. Se conservan también las boquillas M11 para contrastarlas en banco. No mezclar los registros de ambas configuraciones.

## Comparación de aire seco

N3 suponía una entrada equivalente de 20 mm. **La entrada M12 mide 30 mm**, por lo que se recalcula la red con esa longitud. Se conservan aire, recorridos, cartuchos y sensibilidades sintéticas K0/K2/K8 de N3; la red ideal trata la campana y el distribuidor como nodos, sin resolver sus flujos internos.

Con K2, las cinco colas propuestas requieren **6,614 Pa** para una salida mínima **supuesta** de 0,30 m/s, frente a 6,477 Pa de N3. La pérdida solo de entrada pasa de 0,443 a **0,579 Pa**. El reparto sigue siendo aproximadamente **1,009×**, porque la entrada común no modifica el reparto de ramales bajo esas hipótesis.

Estas cifras son cálculos de aire seco. No predicen presión disponible, humo visible, concentración, llegada ni tiempo útil. Las contracciones nuevas no tienen coeficientes propios y los K generales no acotan sus pérdidas. La electrónica conserva niebla OFF y el ciclo no recibe temporizadores derivados del cálculo.

## Mantenimiento y condensado

La campana con su conducto sube **20 mm** sin choques en las **81 posiciones de 0,25 mm** comprobadas. El estado de servicio retira previamente el suelo completo con puentes, zócalos y piezas montadas, desconecta y retira enlaces de niebla/transductor, y retira los cuatro pares propios de campana. La base, el vaso nominal, la bandeja y la electrónica permanecen como obstáculos. La lista concreta se conserva en el informe. La flexión y la secuencia inicial para retirar los enlaces aún no están validadas.

Las cinco tapas de guía suben 15 mm sin choques en 61 posiciones por tapa, con guía y boquilla en banco y su tornillo retirado. Son posiciones discretas, no certificados de barrido continuo ni ensayos de fuerza de encaje.

La entrada es horizontal y **no se presenta como un drenaje**. El archivo `inspeccion-condensado.json` señala los puntos bajos nominales de los seis recorridos y sus extremos de servicio. No se han modelado comba de tubos flexibles, pendientes medidas ni vaciados instalados. Tras ciclos se deberán inspeccionar entrada, campana, cartuchos y ramales; vaciar y limpiar con el conjunto sin tensión y los módulos accesibles. Un drenaje abierto alteraría la aspiración y requiere rediseñar su sellado. Se conserva intacto el fondo de recogida de la bandeja.

Se añade un registro N4 independiente con **nueve ensayos vacíos**: tres de aire seco, tres de niebla sin coche y tres con miniatura. Incluye nivel de agua, reparto, llegada, tiempo útil y agua acumulada. Se conserva al regenerar y no importa lecturas de N3 como si fueran medidas de M12.

## Verificación y reconstrucción

La prueba recarga los STL, comprueba huellas, sólidos, componentes conectados, dimensiones y paridad con el GLB. Comprueba todas las parejas de piezas impresas, todas las referencias físicas frente a ellas, sondas interiores y los **18 servicios con 0,2 mm adicionales de radio**, además de captura y mantenimiento. Las relaciones entre referencias comerciales heredadas no se recalculan: se conservan y enlazan con el informe M11. No hay impresión, CFD ni ensayos físicos.

El visor usa cortes de las mallas exportadas, no una ilustración del flujo. Permite revisar la toma, cinco interiores, montaje completo y tubos; funciona sin red. Se comprueban las cuatro vistas, controles y seis selecciones de boquilla a 320/390/768/1360 px. El ZIP incluye sus fuentes y las entradas necesarias para reconstruir; se verifica también regenerándolo en una carpeta temporal, conservando el registro existente.

Con el entorno CAD de `cad/requirements.txt`:

```sh
python cad/generar_niebla_m12.py
python tests/niebla_m12_test.py
python cad/preparar_niebla_m12.py
node tests/niebla_m12_visor_test.cjs
python cad/empaquetar_niebla_m12.py
python tests/niebla_m12_reproduccion_test.py
```

La prueba del navegador utiliza Playwright/Chrome existentes; acepta `GTWIND_NODE_PACKAGES` y `GTWIND_CHROME`. La siguiente tarea digital es concretar el nivel de agua y la interfaz del atomizador antes de cerrar protección de la entrada y condensado; las cotas del componente comercial siguen pendientes. M12 es un candidato integrado para esas comprobaciones, sin fabricación liberada.
