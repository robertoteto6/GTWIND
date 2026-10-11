# Ventilador, carga seca y latido coordinados · C3-Q5

9 de octubre de 2026. Candidato de firmware independiente, continuación de Q3/Q4. M12/N4 y C3-E1 conservan sus fuentes y entregas. Q5 no modifica esquemas ni placa, no implementa el corte externo Q4 ni cambia el arnés. Fabricación no liberada; niebla, carga seca y salida WDI deshabilitadas.

## Mejora del control

En Q3 el botón gobierna dos máquinas de estado separadas: la prueba Grove de un segundo puede empezar durante los tres segundos de arranque del ventilador. Su escritura final no consulta giro ni fallo de ControlC3. Q5 reúne ambos en un coordinador: arranque de ventilador de 3 s, ventana seca de hasta 1 s sólo con tacómetro válido, y despejado de 7 s. Los límites de pulsos/s, tiempos y ajuste 20–80 % son supuestos de prueba heredados, no caudal, RPM ni límites físicos comprobados.

Fallo de giro, alimentación, `/FAULT` o pausa de control impide la petición y termina el ciclo. Un fallo capturado entre lecturas también se conserva. La escritura final vuelve a consultar las señales y eventos dentro del mismo bloqueo usado por las ISR. La recuperación de señales no reinicia el ciclo: exige 100 ms de PG y `/FAULT` válidos, una nueva pulsación para reconocer el fallo y otra para arrancar. El botón usa antirrebote y no acepta mantenerse pulsado durante el arranque. Retirar permiso seco durante un ciclo autorizado enclava fallo; habilitarlo a mitad de un ciclo de sólo ventilador no energiza la carga.

El permiso seco entregado es `false` y MIST se escribe siempre bajo. El estado interno heredado llamado NIEBLA representa aquí la ventana seca, sin activación de atomizador. El fan y las luces conservan su control local, sin radios iniciadas. No se carga ningún binario en una placa.

## Latido ligado al trabajo completado

`LatidoQ5` sólo se completa después de leer entradas, actualizar la supervisión, escribir salidas bajo bloqueo y alimentar con éxito el watchdog de tarea. No se alimenta desde ISR, PWM, temporizador ni otra tarea. Una pausa entre completados superior a 10 ms enclava fallo hasta reset y deja de cambiar WDI; al volver a ejecutar se fuerzan salidas bajas. Este presupuesto estricto es una hipótesis sin latencia medida y podría producir disparos molestos en el hardware.

El semiperiodo supuesto es 15 ms; con muestreo entero y pausas de como máximo 10 ms los flancos descendentes calculados quedan a ≤48 ms. Las pruebas cubren pasos de 1/7/10 ms, bloqueo y rollover. Esto es una propiedad del algoritmo, no un ancho de pulso ni intervalo medidos. El modelo Q4 exige latido de hasta 50 ms. El latido demuestra progreso del ciclo; las señales de fallo siguen actuando por sus caminos de corte propios.

La interfaz candidata reserva **GPIO4 / A3** del Nano ESP32, contrastado con el [pinout oficial](https://docs.arduino.cc/resources/pinouts/ABX00083-full-pinout.pdf) y [numeración GPIO](https://support.arduino.cc/hc/en-us/articles/10483225565980-Select-pin-numbering-for-Nano-ESP32-in-Arduino-IDE). No colisiona con los diez GPIO de Q3. El carrier N16R8 sigue sin identificar: GPIO4 es una propuesta por número, sin posición física validada. **WDI se entrega deshabilitado y no se configura ese pin como salida.** Faltan cable, circuito externo, supervisor de rails, cualificador de rearme y puerta de permiso de Q4; un latido software no protege por sí solo contra MCU detenido. TPS3431 observa flancos descendentes según su [ficha de fabricante](https://www.ti.com/lit/ds/symlink/tps3431.pdf).

## Evidencia y reproducción

```sh
python3 gtwind.py control-coordinado --reproducir
python3 gtwind.py estado
```

Las fuentes editables son `data/control-coordinado-q5.json` y `firmware/gtwind_c3_q5/`. Los ajustes se contrastan con JSON en cada ejecución. El flujo comprueba historias de control, puerta final, botón, rollover y latido; compila los perfiles Nano ESP32 y S3 N16R8 con Arduino CLI y core existentes, sin modificar Python global ni instalar herramientas. Conserva los binarios, logs y huellas en `outputs/control-coordinado-q5-20261009/`, con ZIP de fuentes suficientes.

El ZIP se puede extraer en una carpeta vacía y ejecutar con `python3 cad/control_coordinado_q5.py --reproducir`, usando las mismas herramientas de compilación existentes. La reproducción extrae el ZIP en una carpeta temporal, borra los resultados, vuelve a ejecutar las pruebas y recompila ambos perfiles. Compara los resultados lógicos deterministas; binarios y logs contienen metadatos de ruta y no se declaran idénticos. Una modificación de permisos o de fuentes debe retirar el paquete y las aprobaciones actuales, registrar fallo y conservar la entrega anterior con SHA-256. Registros con `null`/cero de las pruebas sólo existen en carpetas temporales.

Q5 comprueba software y compilación, sin ERC/DRC nuevo porque no cambia circuito. No acredita brownout, tiempo total de corte, giro real, caudal o control externo. Estos datos permanecen desconocidos. El siguiente trabajo eléctrico es resolver y comprobar los bloques hardware de Q4 antes de integrar WDI en placa y arnés o preparar una carga seca autorizada.
