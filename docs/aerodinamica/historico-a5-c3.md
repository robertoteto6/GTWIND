# Aerodinámica y simulación de humo — GTWIND A5-C3

4 de octubre de 2026. [Abrir simulador A5](../../outputs/simulacion-humo-a5-20261004/simulador-humo.html) · [Ajustes editables](../../data/simulacion-humo-a5.json) · [Pruebas numéricas](../../outputs/simulacion-humo-a5-20261004/verificacion-comparacion.json) · [Pruebas de biblioteca](../../outputs/simulacion-humo-a5-20261004/verificacion-biblioteca.json) · [Pruebas del visor](../../outputs/simulacion-humo-a5-20261004/verificacion-visor.json).

A5 mejora la repetibilidad de los recorridos y permite **conservar, recuperar y comparar cálculos completos**. Continúa el motor 3D de [A4](historico-a4-c3.md), con aire incompresible, presión, partículas con gravedad y contacto con sólidos. Las entregas A1–A4 se conservan.

## Usarlo

1. Preparar corriente, posición del coche, punta, dirección, gotas y duración. Calcular y revisar 3D, perfil o planta; los cortes pasan por la boquilla y las trazas son proyecciones de recorridos 3D.
2. Dar un nombre al ensayo y **Guardar ensayo actual**. La biblioteca conserva hasta ocho resultados: ajustes, STL si existe, máscara de sólidos, velocidades, presión, diagnóstico y trazas finales/activas.
3. **Ver ensayo** recupera el campo final. Los cuadros intermedios de reproducción no se guardan; se pueden volver a calcular con los ajustes recuperados. Cambiar un ajuste prepara otra ejecución.
4. Para conservar una copia portátil, descargar JSON. **Recuperar resultado JSON** admite A4 y A5 (máximo 20 MB), comprueba dimensiones, datos finitos, tiempos y recuentos antes de sustituir la vista. Un archivo rechazado deja intacto el resultado actual.
5. Elegir ensayos A y B. La tabla muestra cargas Fx/Fy/Fz de presión en mN, porcentajes de muestras que contactan/salen/permanecen activas y velocidades en sondas comunes. Δ significa B − A; en porcentajes de muestras, Δ se expresa en puntos porcentuales. Se puede exportar la comparación.

La biblioteca usa [IndexedDB y transacciones](https://developer.mozilla.org/en-US/docs/Web/API/IndexedDB_API/Using_IndexedDB). Es local al navegador y su origen; no sincroniza ordenadores ni envía datos. Cambiar de origen, borrar datos del navegador o usar navegación privada puede dejarla inaccesible. Si el almacenamiento no está disponible se informa de que solo se guarda en memoria durante la sesión. La descarga JSON permite conservar resultados fuera del navegador.

## Comprobar malla y tiempo

**Comparar mallas 32 / 48** ejecuta dos ensayos consecutivos con los mismos parámetros y tiempo final. Solo cambia la resolución; el radio de la fuente permanece fijo. **Comparar paso normal / mitad** conserva la malla y reduce a la mitad el límite de paso de transporte/difusión. Los dos casos completos se guardan y seleccionan para comparar. Se necesitan dos plazas libres. Al detener se conserva el caso completo anterior y el resultado parcial actual puede descargarse o guardarse; no arranca el siguiente cálculo.

La comparación informa de todos los ajustes distintos. Marca como no emparejados los casos parciales, tiempos finales diferentes, cámaras diferentes o radios de fuente diferentes. Dos ensayos con condiciones distintas pueden compararse descriptivamente; no aíslan el efecto de una sola variable. Las sondas están en x = 25 %, 50 % y 85 % del largo, y = centro, z = 85 % de altura. Interpolan trilinealmente el campo centrado; si algún centro con peso positivo es sólido, la sonda queda sin dato. No se interpolan velocidades a través de la carrocería.

Un acuerdo entre dos mallas **no demuestra convergencia espacial**. Cambian también el escalonado de los sólidos, su ocupación y los detalles resueltos del ala. Presión y caudal informan de la solución discreta; no acreditan el flujo real. La comparación JSON contiene coordenadas, valores de sondas, diferencias de cargas, parámetros cambiados y estado de emparejamiento; no asigna Cd/Cl físicos ni certificación de convergencia.

## Cambios del cálculo

La fuente sigue introduciendo Q = VπD²/4 con normalización conservativa. A5 añade `sourceRadiusMM`, por defecto **12 mm**, independiente de la resolución. Es el radio del volumen de regularización, **no el radio físico de la boquilla**. El chorro de 2 mm queda sin resolver. Debe revisarse también la sensibilidad a ese radio; mantenerlo fijo solo permite separar esa variable de la malla. Las configuraciones antiguas sin ese campo siguen usando 1,6 veces la mayor celda, como A4.

`dtScale` multiplica el límite de paso por 1, 0,5 o 0,25 antes de recortarlo al tiempo restante. Cada partícula nace ahora en `warmup + id/180` segundos y solo se integra durante la fracción de paso posterior a su nacimiento. El disco y la semilla determinista mantienen las mismas muestras entre estudios temporales. El campo de aire permanece congelado durante cada paso de partículas; la discretización temporal todavía afecta su recorrido.

Se transfieren los búferes copiados de campo entre Worker e interfaz, sin copiar de nuevo el STL y los ajustes en cada cuadro. Se mantienen hasta 64 cuadros por ejecución y 80 puntos por traza (81 cuando se añade un contacto terminal). La biblioteca conserva únicamente el campo final y las trazas, reduciendo el tamaño de los ensayos guardados.

El motor continúa usando malla MAC, proyección PCG, advección semilagrangiana y viscosidad molecular. El arrastre de Stokes para gotas es una aproximación; se avisa si el Reynolds relativo supera 1. Consulte [método y referencias físicas A4](historico-a4-c3.md) para ecuaciones, fronteras, importación STL y limitaciones.

## Evidencia y límites

Las cinco nuevas pruebas numéricas cubren radio/caudal, nacimiento y transporte analítico bajo distintas particiones temporales, importación A4 y rechazo de datos corruptos, interpolación de un campo lineal y clasificación de comparaciones. Se añade un cálculo real a 32/48 celdas y otro a 48 con paso mitad, todos hasta 0,30 s y con radio de 12 mm. Error relativo de caudal < 10⁻⁵ y residuo de presión < 2×10⁻⁵. La suite anterior de diez grupos también pasa con el motor actualizado.

En ese ensayo breve, Fx cambia aproximadamente **13,55 % respecto a la malla 32** al pasar a 48; a 48, reducir el paso cambia Fx aproximadamente **0,35 % respecto al paso normal**. Son sensibilidades de ese caso y tiempo, sin extrapolación a ensayos largos ni validación física. Los componentes verticales y la geometría también requieren revisión. [Resultados numéricos](../../outputs/simulacion-humo-a5-20261004/verificacion-comparacion.json).

Las pruebas del navegador comprueban ejecución en Worker, STL cerrado/abierto, exportación, reproducción, biblioteca tras recarga y borrado, importación A4/A5, rechazo conservando la vista, estudios automáticos, cancelación y parciales. Pantallas 360–1440 px sin desbordamiento, errores ni peticiones de red. [Ejemplo de campo calculado](../../outputs/simulacion-humo-a5-20261004/ejemplo-resultado-calculado.json) · [Trazas CSV](../../outputs/simulacion-humo-a5-20261004/ejemplo-trazas-calculadas.csv) · [Ejemplo de comparación](../../outputs/simulacion-humo-a5-20261004/ejemplo-comparacion-malla.json).

Se conserva la cámara **nominal de 350 × 208 × 110 mm** de C3, no una reconstrucción de los cambios mecánicos M3/M4: la luz entre cristales es diferente y las pérdidas/entrada reales siguen pendientes. Antes de contrastar vídeo hay que usar medidas y geometría del montaje físico concreto. La carrocería inicial es una hipótesis paramétrica del Huracán 1:18, no un escaneo de Maisto. No hay modelo de turbulencia, evaporación, coalescencia, concentración óptica, interacción bidireccional, rebote, ruedas giratorias o conductos ALA. Las cargas solo integran presión sobre sólidos voxelizados. Un STL cerrado no acredita fidelidad de forma.

El avance hacia el recorrido real requiere geometría medida, velocidades de entrada y características del aerosol, junto con vídeo del mismo ensayo. A5 permite organizar y repetir esa comparación; todavía no contiene esas medidas.

## Regenerar y verificar

```sh
python3 cad/generar_simulacion_humo.py
node tests/humo_comparacion_test.cjs
GTWIND_TEST_OUTPUT=/tmp/gtwind-a5-compat node tests/flujo3d_test.cjs
GTWIND_TEST_OUTPUT="$PWD/outputs/simulacion-humo-a5-20261004" node tests/humo_visor_test.cjs
node tests/humo_biblioteca_test.cjs
```

La prueba de biblioteca usa el ejemplo creado por la prueba del visor y el ejemplo histórico A4. Indicar `GTWIND_NODE_PACKAGES` y `GTWIND_CHROME` si Playwright/Chrome no están en las rutas habituales. El generador predeterminado usa `data/simulacion-humo-a5.json`; incorpora `flujo3d.js`, `comparador_humo.js`, `biblioteca_humo.js` y `simulador_humo.html` en un HTML autónomo. Cambiar el JSON y regenerar crea un nuevo campo de partida; no calcula ni modifica mediciones físicas. Las carpetas históricas permanecen intactas; generar expresamente con `--config` antiguo utiliza las fuentes de software actuales.
