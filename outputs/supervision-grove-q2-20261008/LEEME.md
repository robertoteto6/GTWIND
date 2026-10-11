# Supervisión de la rama Grove: contrato candidato C3-Q2

8 de octubre de 2026. Continúa el hallazgo Q1 de protección sin lectura de fallo ni corte controlado. M12/N4 y C3-E1 siguen vigentes; Q2 no sustituye montaje ni electrónica. A8 conserva M6.

## Entrega y reproducción

```sh
python3 gtwind.py estado
python3 gtwind.py supervision-grove --navegador --reproducir
```

Python + JSON son las fuentes editables. La biblioteca estándar basta; no se instala nada ni se conecta hardware. El visor local de `outputs/supervision-grove-q2-20261008/` permite recorrer pruebas lógicas y observar EN, señal Grove y atomización por separado. Los escenarios no son lecturas de ensayo. Las medidas instaladas permanecen `null`.

El ZIP incluye fuentes, entradas fijadas por SHA-256, análisis, visor y pruebas. Tras extraerlo en una carpeta nueva, ejecutar `python3 cad/supervision_grove_q2.py --reproducir`. La reconstrucción elimina los generados temporales y compara cuatro artefactos byte a byte. `--navegador` usa Chrome y Playwright existentes con las mismas variables `GTWIND_NODE`, `GTWIND_NODE_PACKAGES` y `GTWIND_CHROME` de Q1. Sin esa opción, el informe declara el visor sin comprobar.

Una fuente alterada se rechaza antes de escribir salidas. Antes de regenerar se conserva el ZIP anterior con su huella. Un fallo de análisis, pruebas, navegador o reproducción elimina el ZIP y las aprobaciones actuales y escribe un resultado fallido. Se comprueba conservación de los registros de ensayo existentes. Las pruebas de fallo y datos sintéticos se escriben sólo en carpetas temporales.

## Punto de partida y datos de fabricante

E1 usa TPS2553DBVR-1: EN permanece ligado a su alimentación y `/FAULT` (`UMIST:4`) figura NC. El firmware E1 no rearma esa protección. El nuevo contrato propone separar una petición de alimentación de la señal Grove y leer el fallo en el dominio lógico de 3,3 V; GPIO, componentes y circuito concreto permanecen sin asignar.

La [ficha oficial TI SLVS841F](https://www.ti.com/lit/ds/symlink/tps2553.pdf), consultada el 8 de octubre de 2026, describe EN activo alto y `/FAULT` de drenador abierto. La variante -1 enclava por sobrecorriente y tensión inversa; EN o alimentación permiten resetearla. La protección térmica puede ciclar al enfriarse, por lo que el contrato añade enclavamiento lógico y no presupone retención del fallo térmico dentro del interruptor. Referencias y condiciones se conservan en `data/ficha-supervision-q2.json`.

No exigir que `/FAULT` esté alto antes de reconocer un enclavamiento: primero se ordena EN bajo. Tampoco interpretar `/FAULT` alto tras el corte como ausencia de cortocircuito o eliminación de su causa. Una lectura alta sólo permite acabar el reconocimiento lógico; un nuevo arranque requiere otra pulsación y, si el fallo reaparece, vuelve a enclavar.

## Contrato ejecutable

El modelo consume lógica disponible, buck disponible, PG y `/FAULT` como entradas ternarias `true` / `false` / `null`. Son estados abstractos: no se derivan voltajes ni umbrales nuevos. Añade confirmación de carga seca, botón ya filtrado, un evento de fallo capturado y reset. El evento capturado representa una futura captura de un pulso entre muestras; su implementación y latencia siguen pendientes.

| Estado | Permiso EN modelado | Salida posible |
| --- | --- | --- |
| Sin alimentación / estabilizando | Bajo | Espera después de alimentación estable. |
| Espera | Bajo | Una nueva pulsación permite arranque seco con entradas conocidas y carga de banco confirmada. |
| Arranque seco / listo seco | Alto | Fallo, cancelación, reset o duración máxima cortan el permiso. «Listo» sólo significa que pasó la ventana lógica. |
| Fallo | Bajo | Una nueva pulsación reconoce el fallo e inicia rearme con EN bajo. |
| Rearme | Bajo | Confirmación de `/FAULT` alto vuelve a espera; vencimiento vuelve a fallo. |

Una pulsación durante la aparición del fallo no lo reconoce. Mantener el botón al energizar, después de reset o durante reconocimiento no inicia otro ciclo. Cortar y recuperar alimentación no reinicia automáticamente el ciclo. El modelo vivo conserva el fallo durante un reset modelado; **no acredita persistencia de RAM o registro de causa después de un reset real del MCU**. Una instancia nueva también arranca con EN bajo y exige soltar y pulsar.

Señal Grove y atomización permanecen siempre falsas. EN alto es exclusivamente un permiso hipotético para carga seca; no se ejecuta, no valida la tensión del driver y no modifica `HABILITAR_NIEBLA=false` en E1. PG/tacómetro actuales no se convierten en sensores de caudal, agua o condensado.

Los tiempos de configuración son supuestos de exploración: estabilidad 100 ms, EN bajo 20 ms, confirmación de fallo alto 20 ms, rearme máximo 500 ms, observación inicial 50 ms y ciclo seco máximo 1000 ms. No son valores liberados para firmware ni mínimos garantizados del interruptor. La ficha no establece aquí un pulso EN mínimo validado para GTWIND. Hay que medir descarga, arranque y retardo instalado antes de integrar. Las pruebas exploran límites temporales y variantes.

## Comprobaciones y siguiente incremento

La matriz de 243 combinaciones ternarias especifica el permiso requerido al futuro circuito. No demuestra que un AND físico corte durante alimentación parcial, GPIO flotante o MCU detenido. Las pruebas del modelo verifican fallos concurrentes, botonera mantenida, corte por tiempo, causa recurrente, recuperación sin arranque y preservación de `null`.

El siguiente incremento es una propuesta eléctrica independiente: seleccionar GPIO contrastados en ambos perfiles, resolver interfaces `/FAULT` y EN con estado bajo por defecto, captura de eventos y aislamiento de alimentación parcial, actualizar dos esquemas y placa, ejecutar ERC/DRC nativos y compilar ambos perfiles con niebla OFF. E1 permanece como referencia hasta completar esa integración. Después se necesita caracterización seca de arranque, fallos, descarga y retroalimentación.

Medidas del vaso, transductor, mecha y cable original P3, presión disponible y condensado real siguen pendientes. No se asigna capacidad, nivel de agua ni permiso de atomización. Fabricación no liberada y cero ensayos físicos realizados por Q2.

## Resultado digital de la entrega

Diecinueve pruebas superadas: incluyen límites de tiempo, una variante de tiempos mínimos, captura durante alimentación parcial, 2401 secuencias de cuatro eventos (9604 pasos), rechazo de fuentes alteradas y limpieza de aprobaciones ante un fallo inyectado en carpeta temporal. Los quince escenarios del visor pasan en anchos de 320, 390, 768 y 1360 px, cotejando cada paso con el análisis, sin errores ni solicitudes de red. La reconstrucción desde ZIP reproduce los cuatro artefactos comparados.

Se conservan catorce registros de ensayo y las fuentes E1/M12. El piloto P1 se regenera, comprueba en navegador y reconstruye también desde su propio ZIP. Estos resultados acreditan el modelo y las entregas digitales; circuito, ejecución en MCU y respuesta física siguen pendientes. Los informes completos están junto al visor.
