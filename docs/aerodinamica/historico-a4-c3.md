# Aerodinámica y simulación de humo — GTWIND A4-C3

4 de octubre de 2026. [Abrir simulador 3D](../../outputs/simulacion-humo-a4-20261004/simulador-humo.html) · [Datos editables](../../data/simulacion-humo-a4.json) · [Pruebas numéricas](../../outputs/simulacion-humo-a4-20261004/verificacion-numerica.json) · [Pruebas del navegador](../../outputs/simulacion-humo-a4-20261004/verificacion-visor.json).

A4 continúa la sección con un **campo numérico tridimensional de aire y partículas** para una cámara de referencia de 350 × 208 × 110 mm. Es una simulación separada de la revisión mecánica vigente [C3-M4](../18-extremos-y-juntas-vitrina-40cm.md); no incorpora automáticamente sus cambios ni valida el flujo real. Se mantiene [A3: colocación y comparación de configuraciones](historico-a3-c3.md) en su carpeta independiente. Consulta también la [nomenclatura y compatibilidad del proyecto](../00-versiones-y-nomenclatura.md).

## Qué se puede hacer

- Calcular desvío del aire y recorridos alrededor de una carrocería paramétrica aproximada: perfil, ruedas, espejos y ala opcional.
- Comparar cámara vacía, coche y coche sin ala; mover/girar el coche, orientar la boquilla y variar U, V y diámetro.
- Ver geometría voxelizada y trazas en 3D, o cortes de velocidad, presión relativa y vorticidad en perfil/planta.
- Variar tamaño de gota supuesto entre 2–30 µm o usar 0 µm como trazador ideal, con relajación por arrastre y sedimentación gravitatoria.
- Recorrer instantes calculados, reproducir los últimos cuadros conservados y detener una ejecución sin perder su resultado parcial.
- Importar un STL cerrado con dimensiones propias y escala uniforme para reemplazar el proxy.
- Exportar campo final, diagnóstico, ajustes y geometría en JSON; trazas activas y finalizadas en CSV con identificador y tiempo; guardar una vista PNG.

La geometría inicial **no es un modelo fiel del Huracán Performante ni de Maisto 31391**. El perfil y los elementos añadidos son hipótesis normalizadas en [el JSON](../../data/simulacion-humo-a4.json). El aire y las partículas se calculan sobre esa geometría; el resultado todavía no está validado para la miniatura física. Las líneas son recorridos numéricos, sujetos a malla y condiciones, y no una predicción certificada del humo real.

## Motor de aire

`cad/flujo3d.js` funciona en Node para comprobarlo y en un Web Worker en el navegador. Usa unidades SI internamente. El HTML generado incorpora motor y datos; no necesita servidor, librerías de red ni conexión.

Se resuelven advección y viscosidad de aire incompresible en una malla MAC 3D: velocidades en caras y presión en centros. La corrección de presión emplea gradientes y divergencia compatibles, con gradiente conjugado precondicionado por la diagonal. La advección es semilagrangiana de primer orden con retrotrazado de punto medio; la difusión molecular se integra explícitamente. El paso se limita por transporte, difusión y tiempo restante. No se añade confinamiento artificial de vorticidad ni ruido para inventar turbulencia.

```text
∂u/∂t + (u·∇)u = −∇p/ρ + ν∇²u + S (V d − u)
∇·u = S
ν = μ/ρ
Q_boquilla = V π D²/4
∑ S_celda ΔVol = Q_boquilla
```

S representa el aire introducido por una boquilla interna. Se reparte en celdas fluidas cercanas con radio de regularización de 1,6 veces el mayor tamaño de celda y normalización exacta del caudal. La adición de momento se aproxima por S(Vd−u). **No se resuelve el núcleo del chorro de 2 mm** con celdas de 5,5–11 mm; la regularización y su sensibilidad están declaradas. No se interpreta la velocidad inicial de las gotas como un chorro fino ya resuelto.

Entrada: U uniforme, sin perfil medido de enderezador. Salida: presión relativa cero a media celda, velocidad corregida por la proyección. Paredes y coche: flujo normal cero en caras bloqueadas; valores fantasma de velocidad tangencial aproximan pared quieta sin deslizamiento. El número de celdas en y/z se redondea hacia arriba para que no sean mayores que la celda objetivo en x. Si la placa del ala no ocupa celdas se avisa que su efecto no está calculado. La frontera de la carrocería sigue los voxeles; no hay celdas cortadas ni capa límite resuelta. Se sellan cavidades fluidas desconectadas de la salida y se informa cuántas.

La metodología de malla escalonada y proyección se apoya en [Brochu/Bridson, sección 5.4.1](https://www.cs.ubc.ca/~rbridson/docs/brochu_phd.pdf). [Fedkiw, Stam y Jensen](https://www-graphics.stanford.edu/~henrik/papers/smoke/) es una referencia de visualización de humo mediante campos de flujo en mallas gruesas; A4 no incorpora su confinamiento de vorticidad ni afirma reproducir su implementación. Referencias consultadas por sus extractos indexados el 4/10/2026.

## Partículas y contacto

Cada muestra se emite sobre el disco de la boquilla con semilla determinista y velocidad inicial Vd. Se toma el aire interpolado y se integra la solución exponencial de relajación de Stokes, incluida la gravedad con corrección de flotación:

```text
τ = ρ_gota d_gota² / (18 μ), ρ_gota = 1000 kg/m³
v_eq = u_aire + τ g (1 − ρ_aire/ρ_gota)
v_nueva = v_eq + (v_anterior − v_eq) exp(−Δt/τ)
Δx = v_eq Δt + (v_anterior − v_eq) τ [1 − exp(−Δt/τ)]
```

La gravedad apunta hacia −z. El límite de 0 µm usa advección de trazador ideal. La interpolación de aire de punto medio y el arrastre analítico evitan inestabilidad por τ mucho menor que el paso del aire. Se registra el mayor Reynolds relativo de partícula; si supera 1 se avisa de que Stokes necesita revisar su aplicabilidad. [OpenFOAM: arrastre de esfera](https://api.openfoam.com/2312/classFoam_1_1SphereDragForce.html) documenta el Reynolds relativo y modelos que amplían el límite de arrastre lineal; A4 conserva ese límite simple y declara la restricción.

Cada segmento se comprueba en subintervalos de como máximo 0,3 veces la menor celda para impedir que una muestra salte a través de un sólido. Al contactar se retira y clasifica como coche, pared o salida. Ese contacto voxelizado no calcula adhesión, rebote, condensación ni masa depositada. Se conservan los últimos 80 puntos por traza, con tiempos, incluidas las trazas finalizadas. Las 180 muestras/s son una elección de muestreo visual, no emisión física de gotas ni concentración óptica.

## Leer las vistas y las cargas

3D muestra sólidos y recorridos. Perfil usa un corte a y de la boquilla; planta a z de la boquilla. **Las trazas superpuestas son proyecciones de recorridos 3D y pueden estar fuera del plano del mapa**: una traza proyectada sobre el techo puede pasar por encima, no a través de él. Los colores incluyen escala y unidades. La vorticidad proviene de diferencias del campo, no de un término añadido; es sensible a malla y al escalonado de los sólidos.

La presión es relativa a la salida. Fx/Fy/Fz son integrales discretas de presión sobre caras de sólido. **Excluyen tensión viscosa, no equivalen a resistencia/carga reales y no generan Cd/Cl validados.** La presión transitoria también incluye arranque y ajuste de la proyección. La ocupación, el flujo de cámara y los Reynolds de A3 siguen siendo balances nominales separados.

## Calidad numérica y límites actuales

La interfaz y el JSON muestran tiempo/pasos, tamaño de celdas, residuo de presión, error de caudal, divergencia y conteos de muestras. El balance comprueba Q_salida contra Q_entrada + Q_boquilla. Un residuo pequeño solo acredita la solución de las ecuaciones discretizadas, no la fidelidad de geometría, régimen o trazador.

La [comprobación numérica](../../outputs/simulacion-humo-a4-20261004/verificacion-numerica.json) contiene diez grupos de pruebas: entradas, caudal de fuente, proyección, impermeabilidad, simetría lateral, giro de ambos signos, solución analítica de gotas, colisión de segmentos, reproducibilidad/contabilidad y STL ASCII/binario. Incluye un barrido breve de 24/32/48 celdas en x con error de caudal inferior a 10⁻⁵ y residuo relativo de presión inferior a 2×10⁻⁵.

Ese barrido cambia Fx aproximadamente **12 % entre 32 y 48 celdas**, y la componente vertical cambia bastante entre mallas. **La convergencia de malla no está demostrada.** La geometría voxelizada también cambia. No se certifica separación, tamaño de vórtices, estela, fuerza o similitud aerodinámica del Huracán con esos resultados.

El [ejemplo calculado](../../outputs/simulacion-humo-a4-20261004/ejemplo-resultado-calculado.json) usa la carrocería aproximada, U=V=0,30 m/s, punta [20,104,55] mm y malla 48 × 29 × 16. Los resultados son numéricos; no hay miniatura ensayada. [CSV de sus trazas](../../outputs/simulacion-humo-a4-20261004/ejemplo-trazas-calculadas.csv). Las pruebas del navegador cubren ejecución en segundo plano, cámara vacía, STL, rechazo de malla abierta, cancelación, exportación, tiempo y pantallas 360–1440 px, sin errores ni solicitudes de red.

Otras limitaciones: sin modelo de turbulencia, evaporación, coalescencia, humedad, distribución de tamaños, interacción bidireccional de gotas con aire, ruedas giratorias, suelo móvil, conductos ALA ni soportes/tubos reales. La viscosidad numérica puede suavizar las estructuras. Antes de dar por útil una estela se necesitan más malla, sensibilidad temporal/espacial, condiciones medidas y comparación experimental.

## Incorporar una geometría fiel

1. Obtener un CAD o escaneo de la miniatura con derechos de uso y dimensiones contrastadas, incluyendo espejos, ala, bajos y ruedas.
2. Reparar y simplificar a STL cerrado, máximo 20.000 triángulos/10 MB; alinear x desde morro a cola y z hacia arriba. El STL no almacena unidades: indicar mm por unidad (1 si está en mm, 1000 si está en metros).
3. Importar: se conserva escala uniforme y largo/ancho/alto propios. La malla se traslada y gira dentro de la cámara; no se deforma para forzar las dimensiones del Huracán estimado.
4. Añadir origen/autor/referencia. El importador comprueba caras no degeneradas, aristas con dos incidencias y dimensiones; no acredita orientación de normales, ausencia de autointersección, fidelidad ni resolución suficiente.
5. Calcular con la geometría importada y revisar que aparezca en la malla. Una geometría que no ocupa celdas se rechaza. La boquilla en un sólido también se rechaza.

El STL queda local y solo sale al descargar un resultado que lo incluya. Los ajustes sin STL se pueden conservar en este navegador; resultados, cuadros y STL deben descargarse antes de cerrar. La reproducción mantiene hasta 64 cuadros y puede omitir instantes intermedios de ejecuciones largas, sin modificar el cálculo.

## Regenerar

```sh
python3 cad/generar_simulacion_humo.py
node tests/flujo3d_test.cjs
node tests/humo_visor_test.cjs
```

Para el navegador indicar `GTWIND_NODE_PACKAGES` y `GTWIND_CHROME` si no están en las rutas habituales. Python usa biblioteca estándar; el solver no requiere paquetes de Node. El generador usa `data/simulacion-humo-a4.json`, `cad/flujo3d.js` y `cad/simulador_humo.html`, y escribe solo A4. A1–A3, registros físicos, STL mecánicos y firmware seco se conservan.

El próximo avance físico es medir/escanear la miniatura, caracterizar entrada y aerosol y grabar una prueba comparable. Puede continuarse el software y refinar su modelo sin esas medidas, conservando la distinción entre cálculo numérico y validación de la vitrina.
