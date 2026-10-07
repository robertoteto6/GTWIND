# Aerodinámica y orientación del humo — GTWIND A3-C3

4 de octubre de 2026. Estudio A3 para la vitrina compacta C3, con envolvente de referencia **400 × 240 × 210 mm**, cámara **350 × 208 × 110 mm** y coche **Huracán Performante 1:18**. Es un cálculo histórico ligado a la geometría de C3-D1; no se ha actualizado para C3-M3/M4. Miniatura, velocidades y trazas todavía sin medir.

[Abrir calculador A3](../../outputs/aerodinamica-a3-20261004/calculador-aerodinamica.html) · [Configuración editable](../../data/aerodinamica-a3.json) · [43 condiciones propuestas](../../outputs/aerodinamica-a3-20261004/matriz-ensayos.csv) · [Registro físico](../../outputs/aerodinamica-a3-20261004/registro-ensayos.csv) · [Verificación del visor](../../outputs/aerodinamica-a3-20261004/verificacion-visor.json).

## Qué se ha añadido

- Orientación horizontal y vertical de la boquilla entre −60° y +60°, independiente del giro del coche.
- Eje de apuntado en planta y perfil: termina en la envolvente orientada del coche o en la pared de la cámara. Un punto ámbar indica la entrada geométrica en la envolvente.
- Coordenadas de entrada y aviso si la punta está dentro de la envolvente. El cálculo usa la caja girada con el coche, evitando confundir su rectángulo proyectado con el volumen real reservado.
- Componentes de velocidad de salida y diferencia vectorial frente a la corriente de la cámara. Un V/U igual a uno puede seguir teniendo diferencia vectorial al inclinar la salida.
- Hasta doce fichas para comparar configuraciones, con recuperación de ajustes, medidas propias, notas, evidencia declarada y descarga de la comparativa en JSON.
- Nueve orientaciones propuestas (horizontal −15/0/+15° y vertical −15/0/+15°), sumadas a las 27 condiciones de velocidad/giro y los siete preajustes. **43 condiciones sin ensayos realizados.**

El punto ámbar identifica un volumen de reserva: **no es un impacto calculado sobre la carrocería**. El coche dibujado es esquemático; faltan forma superficial, altura de techo/ala y geometría de bajos. El eje no cambia al variar U/V porque representa orientación geométrica. El flujo, la mezcla, la separación y el movimiento de gotas necesitan geometría y condiciones medidas antes de simularse. La introducción del trazador debe evitar alterar el flujo según [NASA: visualización con humo](https://www.grc.nasa.gov/www/k-12/airplane/tunvsmoke.html), consultada el 4/10/2026.

## Coordenadas y fórmulas

Origen local en la entrada de la cámara: x sigue el aire, y cruza el ancho, z sube desde el suelo. El morro apunta hacia −x. El centro lateral es y=104 mm. Para CAD global se suma **[25, 16, 90] mm**. Puntas nominales: x=20 mm; centrales y=104 y z=25/55/80; laterales y=34/174 y z=45 mm. Coincidir con una punta nominal no valida una boquilla inclinada ni su montaje.

Con α horizontal y β vertical, ambos desde +x, la dirección unitaria es:

```text
d = [cos(β) cos(α), cos(β) sin(α), sin(β)]
v_salida = V d
Δv = ||v_salida − [U, 0, 0]||
rayo(s) = punta + s d, s ≥ 0 (s en mm)
```

El rayo se transforma al sistema girado del coche y se intersecta con los intervalos de la caja de largo/ancho/alto. Se acepta la entrada solo antes de salir de la cámara. Si la punta ya está dentro, se señala la colocación y se da distancia cero. Una punta fuera de la cámara no produce un eje interior ficticio. Δv es una comparación cinemática de las condiciones nominales; no calcula mezcla, perturbación, fuerza ni un umbral de aceptación.

Se conservan Q=U·A, Re=ρUL/μ, q=½ρU² y el caudal circular de salida Qᵦ=Vπd²/4. [NASA: caudal](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/mass-flow-rate/), consultada el 4/10/2026. La relación (V/U)² compara magnitudes a igual densidad; al inclinar la boquilla no representa una componente de fuerza.

Para el caso base, U=V=0,30 m/s, salida paralela [20,104,25] mm y coche centrado a 30 mm de la entrada: **Q=24,7104 m³/h, Re≈4979, q=0,054 Pa**, entrada geométrica [30,104,25] mm a 10 mm de la punta. Quedan 69,67 mm detrás y 41,28 mm arriba por estimación. La ocupación rectangular desde el suelo es 37,3 %; no es bloqueo frontal real. No se asignan Cd ni fuerzas del vehículo real a la miniatura.

## Comparar pruebas

1. Guarda la configuración inicial con un nombre; fija cámara, coche, luz y trazador.
2. Cambia una variable, por ejemplo horizontal +15° o vertical −15°, y guarda otra ficha. Los preajustes recuperan orientación paralela; las fichas recuperan exactamente la orientación guardada.
3. Compara espacio, caudal, velocidad, diferencia vectorial y cruce de envolvente. Recupera una ficha para revisar sus dos vistas.
4. Al disponer de equipo, mide primero cámara vacía sin niebla; después compara la traza sin coche y con coche al mismo ajuste. Esto ayuda a separar perturbación de inyección y efecto de la miniatura.
5. Registra observación y referencia al vídeo o método de medida. La herramienta guarda declaraciones del usuario y no verifica por sí sola la evidencia ni certifica el ensayo.
6. Descarga la comparativa antes de cerrar o cambiar de navegador. La configuración activa y las fichas tienen almacenamiento local separado; restablecer ajustes no borra las fichas. Si no hay almacenamiento disponible se avisa y la descarga sigue funcionando durante la sesión.

El JSON de comparativa conserva las fichas completas. No se importa automáticamente a los datos maestros ni al CSV; la recuperación de ajustes funciona sobre las fichas guardadas en ese navegador. El registro CSV sigue siendo independiente y el generador nunca sobrescribe sus observaciones. Los campos sin medir permanecen vacíos o `null`. En notas/evidencia no se confunde una declaración con una validación física.

## Regenerar y comprobar

```sh
python3 cad/analizar_aerodinamica.py --config data/aerodinamica-a3.json
python3 tests/aerodinamica_test.py
GTWIND_AERO_OUTPUT="$PWD/outputs/aerodinamica-a3-20261004" node tests/aerodinamica_visor_test.cjs
```

El visor usa Playwright y Chrome ya instalados; si hace falta, indicar `GTWIND_NODE_PACKAGES` y `GTWIND_CHROME` según [guía CAD](../../cad/README.md). A3 tiene su propia salida y registro. Las pruebas numéricas cubren rayos tangentes, cajas giradas, puntas dentro/fuera, salida de cámara y diferencias vectoriales. Las del navegador comprueban paridad de las 43 condiciones, medidas parciales, persistencia, fichas, descarga, recuperación, texto escapado y pantallas de 360–1440 px. No prueban el flujo físico.

## Continuación hacia el recorrido real del aire

Hace falta medir la miniatura y obtener una geometría fiel con derechos de uso: espejos, ala, bajos, ruedas y soportes. Registrar perfil de velocidad, paredes, suelo fijo, salida y tamaño del trazador. Un estudio CFD posterior deberá justificar régimen/transición, calidad y sensibilidad de malla, balance de caudal y convergencia temporal; comparar después con vídeos de la vitrina. Hasta entonces, A3 prepara condiciones y orientación sin presentar líneas inventadas como trayectorias.

Se conservan [A1/C2 y su protocolo original](historico-a1-c2.md), [calculador A1](../../outputs/aerodinamica-20261004/calculador-aerodinamica.html) y [A2/C3](../../outputs/c3-compacta-20261004/aerodinamica/calculador-aerodinamica.html). La ampliación no modifica STL, electrónica ni programa seco.
