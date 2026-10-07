# Aerodinámica y simulación de humo — GTWIND A6-C3

4 de octubre de 2026. [Abrir simulador A6](../../outputs/simulacion-humo-a6-20261004/simulador-humo.html) · [Configuración](../../data/simulacion-humo-a6.json) · [Pruebas de inspección](../../outputs/simulacion-humo-a6-20261004/verificacion-inspeccion.json) · [Pruebas de cortes/sonda](../../outputs/simulacion-humo-a6-20261004/verificacion-cortes-visor.json) · [Pruebas del visor](../../outputs/simulacion-humo-a6-20261004/verificacion-visor.json) · [Pruebas de biblioteca](../../outputs/simulacion-humo-a6-20261004/verificacion-biblioteca.json).

A6 permite **inspeccionar dónde pasan y dónde terminan los recorridos calculados**. Recupera en pantalla las trazas finalizadas que A5 conservaba únicamente en sus archivos, añade cortes móviles en los tres ejes y una sonda del campo. El solver de aire y gotas permanece igual que en [A5](historico-a5-c3.md); no se añade turbulencia ni una apariencia de humo artificial.

## Seguir las muestras

Las muestras activas se dibujan en blanco. Las trazas finalizadas se muestran en ámbar al contactar con el coche, rosa al contactar con una pared y azul al salir. **Conservar trazas finalizadas** mantiene visibles los recorridos ya retirados; **Destino de las muestras** permite aislar un tipo. **Mostrar recorridos** oculta las líneas y conserva los marcadores disponibles.

Al recorrer el tiempo solo aparecen contactos/salidas que ya ocurrieron en ese cuadro. Un evento posterior no se muestra adelantado. Los conteos visibles indican recorridos con algún tramo o marcador en la vista; no equivalen necesariamente a partículas que están dentro de esa franja en ese instante. Los contadores de la simulación siguen siendo los totales de su cuadro, independientes del filtro.

El color de una traza completa indica su destino conocido en el instante seleccionado, no la temperatura, concentración o presión del humo. Las líneas corresponden a muestras numéricas de gotas/trazador, sin densidad óptica real. Al dejar visibles muchas trazas puede haber solapamiento.

## Explorar cortes

- **Perfil:** plano y constante, ejes x/z.
- **Planta:** plano z constante, ejes x/y.
- **Frontal:** plano x constante, ejes y/z; el aire atraviesa el plano en +x.

El deslizador selecciona una capa de celdas y muestra su **centro real en mm**. El mapa no se interpola entre capas. **Plano de la boquilla** vuelve a la celda que contiene su punta. Mover el corte no cambia ajustes ni inicia otro cálculo. En 3D los controles de corte quedan desactivados.

Por defecto, **Solo trazas dentro del corte** recorta cada segmento a una franja de una celda alrededor del plano. Se puede ampliar a tres o cinco celdas. El **mapa sigue siendo la capa central**; no es un promedio sobre ese espesor. Cada cruce se recorta analíticamente, interpolando posiciones y tiempos dentro del segmento. Los tramos separados por una salida de la franja se dibujan separados, sin unirlos a través de la región excluida. Este recorte no recupera detalle de integración que no esté en las muestras guardadas.

Al desactivar el filtro espacial se proyectan todas las trazas sobre el plano. La leyenda lo indica: una línea que cruza la carrocería en proyección puede pasar por encima o por el otro lado. La vista 3D también es una proyección de los recorridos y del sólido, no un cálculo de visibilidad óptica.

## Consultar el campo

**Sonda del campo** acepta x/y/z en mm. En un corte, hacer clic sitúa la sonda en ese plano. Muestra tiempo, módulo y componentes de velocidad en m/s, y presión relativa a la salida en Pa. Los valores proceden del campo centrado de ese cuadro, con interpolación trilineal; no calcula un campo nuevo.

Si algún centro con peso positivo es sólido, o el punto sale del dominio cubierto por centros de celda, se muestra **sin dato**. No se interpolan valores a través del coche. Las coordenadas incompletas o fuera de la cámara se rechazan. El marcador violeta se dibuja cuando cae dentro de la franja visible; el panel puede consultar un punto fuera del corte sin proyectarlo en modo filtrado.

La escala del mapa de velocidad usa el máximo del **módulo completo del vector en la capa**, corrigiendo la escala anterior basada en la mayor componente. La presión usa una escala simétrica ±máximo absoluto de la capa, con cero como referencia. La vorticidad del mapa se obtiene del campo centrado: diferencias centrales con dos vecinos fluidos, o unilaterales con uno. No se diferencian valores cero de sólidos como si fueran aire; si falta un vecino necesario para el curl se deja esa celda sin dato y se informa del número de celdas afectadas. El máximo de esta capa puede diferir del diagnóstico del solver, que muestrea velocidades MAC cada dos celdas. Las escalas se adaptan a la capa/instante; comparar colores entre dos vistas requiere leer sus números.

## Guardar una inspección

**Descargar inspección JSON** conserva el instante y vista seleccionados, plano y franja, filtro, sonda, conteos visibles y segmentos recortados con sus tiempos. Los recorridos están en metros y segundos; los campos con sufijo `MM` y las coordenadas de sonda están en milímetros. La inspección no contiene el campo completo y no se importa como resultado de simulación.

**Descargar resultado JSON** sigue exportando el campo final de la ejecución aunque se inspeccione un cuadro anterior. CSV conserva las trazas completas disponibles, sin aplicar el filtro visual. Guardar PNG captura el lienzo, con leyenda de destinos, escala de campo y tiempo; controles y lectura detallada de sonda quedan en la página o en la inspección JSON. Los filtros no alteran el resultado ni su biblioteca.

Se mantienen la biblioteca de ocho ensayos, recuperación JSON A4–A6 y los estudios automáticos de malla/paso temporal de [A5](historico-a5-c3.md). A6 reutiliza la misma base IndexedDB para conservar los ensayos A5 cuando se abre bajo el mismo origen. Cambiar origen o borrar almacenamiento puede dejarla inaccesible; descargar JSON conserva una copia portátil. La biblioteca guarda el campo final, sin cuadros de reproducción.

## Evidencia y límites

Las [cinco pruebas puras](../../outputs/simulacion-humo-a6-20261004/verificacion-inspeccion.json) cubren ejes/centros/extremos, recorte analítico con cruces y paralelos, tiempos de terminales y discontinuidades, marcadores/posición activa final, módulo de velocidad y curl de un campo lineal con vecinos sólidos. Las pruebas de navegador verifican sondas mediante clic y coordenadas, ausencia de dato en sólidos, filtros de cuatro destinos, cortes, recorte exportado, preservación del cálculo original y pantallas de 360–1440 px sin desbordamiento.

Un cálculo real del motor en cámara vacía comprueba que los eventos futuros permanecen ocultos al volver al primer cuadro. Los colores de contacto también se verifican con una fixture sintética expresamente identificada, que no se presenta como ensayo físico. La suite del visor sigue pasando con ejecución en Worker, reproducción, STL cerrado/abierto, cancelación y exportación. La suite de biblioteca comprueba recuperación tras recarga, borrado, JSON corrupto, estudios de malla/tiempo y parciales. Sin errores de navegador ni peticiones de red.

[Ejemplo del campo calculado](../../outputs/simulacion-humo-a6-20261004/ejemplo-resultado-calculado.json) · [CSV de trazas](../../outputs/simulacion-humo-a6-20261004/ejemplo-trazas-calculadas.csv) · [Inspección de un corte](../../outputs/simulacion-humo-a6-20261004/ejemplo-inspeccion-corte.json) · [Captura de cortes](../../outputs/simulacion-humo-a6-20261004/vista-corte-contactos.png).

La geometría inicial sigue siendo supuesta. La cámara nominal de 350 × 208 × 110 mm conserva el antecedente C3, no reconstruye los cambios mecánicos M3–M5. No hay escaneo medido, entrada caracterizada, turbulencia resuelta, evaporación, concentración óptica ni validación con vídeo. Contacto no calcula adhesión/rebote o masa depositada. Las cargas solo integran presión; no hay Cd/Cl físicos. Dos resoluciones no demuestran convergencia. El siguiente avance físico requiere geometría, cámara, aerosol y velocidades medidos para el mismo ensayo.

[Método físico y fronteras A4](historico-a4-c3.md) · [Repetibilidad y sensibilidad A5](historico-a5-c3.md). A6 modifica la inspección; las limitaciones del modelo permanecen.

## Regenerar y verificar

```sh
python3 cad/generar_simulacion_humo.py
node tests/humo_inspeccion_test.cjs
GTWIND_TEST_OUTPUT="$PWD/outputs/simulacion-humo-a6-20261004" node tests/humo_visor_test.cjs
node tests/humo_cortes_visor_test.cjs
GTWIND_TEST_OUTPUT="$PWD/outputs/simulacion-humo-a6-20261004" node tests/humo_biblioteca_test.cjs
```

Las pruebas de cortes/biblioteca usan el ejemplo generado por la prueba del visor. Indicar `GTWIND_NODE_PACKAGES` y `GTWIND_CHROME` cuando sea necesario para Playwright/Chrome. Python usa biblioteca estándar. El generador predeterminado usa `data/simulacion-humo-a6.json`, la plantilla y los módulos `flujo3d.js`, `comparador_humo.js`, `inspeccion_humo.js`, `visor_humo.js` y `biblioteca_humo.js`. El HTML autónomo funciona sin red. La documentación y salidas A1–A5 se conservan; no se modifican registros físicos, firmware ni mecánica.
