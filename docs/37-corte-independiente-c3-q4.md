# Corte independiente del controlador: contrato C3-Q4

8 de octubre de 2026. Continúa la limitación identificada en Q3: petición Grove alta con MCU detenido puede mantener EN. **M12/N4 y C3-E1 siguen vigentes.** Q4 especifica bloques externos y comprueba su contrato; no implementa circuito, placa, firmware, arnés ni protección física. Q3 se conserva íntegro. Niebla OFF, banco seco deshabilitado y fabricación no liberada.

## Propuesta y alcance

Un vigilante externo observa flancos descendentes de WDI. Su fallo y `/FAULT` deben borrar de forma asíncrona una memoria de permiso; la liberación posterior del fallo no devuelve el permiso. La puerta final exige memoria, rails válidos, PG de hardware, reset inactivo, `/FAULT` y `/WDO` altos y petición activa. Ninguna lectura o ISR del MCU participa en el camino de corte propuesto.

El núcleo candidato es TPS3431 más SN74LVC1G74, con D alto, `/PRE` alto y `/CLR` usado para borrar permiso. El reloj CLK recibe únicamente un pulso de rearme cualificado. **Estos dos componentes no implementan por sí solos el contrato completo.** Faltan supervisor de rails/reset, cualificador temporal y de flancos, antirrebote y puerta final sin glitches. No se asignan GPIO nuevos ni se modifica el botón/circuito Q3; se propone una entrada física de rearme separada del control de ciclo. Es una propuesta pendiente de evaluación de interfaz.

El contrato exige dos flancos recientes de WDI antes de rearmar, petición baja durante 20 ms, `/FAULT` alto durante 20 ms y condiciones válidas durante 100 ms. Exige soltar y pulsar rearme; sostenerlo durante arranque o recuperación no funciona. El rearme sólo memoriza permiso con EN bajo. Después se necesita una petición nueva. Si petición queda alta, rearme queda bloqueado. Un fallo coincidente domina el rearme. Estos tiempos y el latido de hasta 50 ms son **supuestos de exploración**, no especificaciones liberadas.

Un cualificador que genere CLK al cambiar la validez mientras rearme sigue alto incumpliría este contrato. Debe generar un solo flanco por nueva pulsación y respetar setup/hold/recovery/removal del latch. El modelo prioriza CLEAR, pero esa prioridad no demuestra ausencia de carreras en un circuito real.

## Datos de fabricante y tiempo total

Se conservan las fichas consultadas y sus SHA-256 en `data/fuentes/c3-q4/`; los valores seleccionados están en `data/fichas-corte-q4.json`.

El [TPS3431, SNVSB66A, §6.6 y §8.1.1.1](https://www.ti.com/lit/ds/symlink/tps3431.pdf) ofrece 170/200/230 ms con CWD mediante 10 kΩ a VDD y SET1 alto. `/WDO` es drenador abierto y su pulso dura 170/200/230 ms; WDI usa flancos descendentes y se ignora durante el fallo. Por ello hace falta memoria externa. EN y SET1 del vigilante se proponen fijados activos, fuera del control del MCU. La ficha deja WDO indefinido bajo POR; Q4 no lo usa como prueba de alimentación válida durante rampas.

El [SN74LVC1G74, SCES794G, §8](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf) dispone de borrado asíncrono y captura por flanco ascendente. No usar PRE y CLR simultáneamente activos. Ioff a alimentación ausente no demuestra funcionamiento de brownout ni inicialización segura de una placa completa; el supervisor externo debe mantener borrado durante arranque y alimentación parcial.

Con latido supuesto de 50 ms hay 120 ms de margen frente a timeout mínimo. Los 230 ms máximos describen **detección por el vigilante en condiciones de ficha**, desde el último flanco válido. Después se suman propagación lógica, corte del interruptor y descarga de la carga. Estas tres contribuciones y el límite total aceptable siguen desconocidos; el informe conserva `null`. No se anuncia «alimentación cortada en 230 ms» ni un tiempo de seguridad validado.

## Modelo comprobado y límites

Python + JSON son las fuentes editables. Las entradas son cambios lógicos fechados, persistentes entre eventos; `null` se conserva y nunca habilita EN. `vigilante_listo=true` presupone dominio de alimentación e inicialización ya válidos, **sin emular rampas, tINIT ni voltajes**. El reloj es monótono en ms; no es el reloj de firmware Q3 ni su rollover. Los flancos/pulsos digitales no acreditan ancho capturable físico.

El vigilante modelado se activa incluso si el MCU no progresa. La memoria detecta también un pulso watchdog que terminó entre dos observaciones. La prueba del caso «WDI continúa por temporizador/ISR» muestra una limitación: el vigilante no descubre que el trabajo supervisado se ha detenido. La futura señal WDI debe emitirse sólo tras completar ese trabajo, sin PWM ni alimentación automática desde otra tarea. Fallos de vigilante, interruptor cortocircuitado y energía almacenada quedan fuera del contrato.

Se exploran bloqueo con WDI alto, bajo o desconocido, alimentación parcial, reset, solicitud desconocida, recuperación sin reintento, botón mantenido, rearme simultáneo con fallo y fallo recurrente. La matriz CSV cubre 1458 combinaciones de puerta con valores ternarios y memoria booleana. Las pruebas recorren además historias de cambios, límites mínimo/típico/máximo y detección entre observaciones. Los archivos de verificación de la ejecución actual son la evidencia; no se reutiliza un informe previo.

## Generación, revisión y reproducción

```sh
python3 gtwind.py estado
python3 gtwind.py corte-independiente --navegador --reproducir
python3 gtwind.py piloto --reproducir
```

Q4 usa sólo la biblioteca estándar. El visor local permite elegir escenario y paso, y distingue la puerta estática Q3 (sin simular su firmware) de la memoria Q4 requerida. `--navegador` verifica Chrome/Playwright existentes, sin instalar dependencias. Respeta las variables `GTWIND_NODE`, `GTWIND_NODE_PACKAGES` y `GTWIND_CHROME` de Q2.

El ZIP incluye fuentes editables, fichas, referencias fijadas y seis resultados deterministas. Extraerlo en carpeta nueva y ejecutar `python3 cad/corte_independiente_q4.py --reproducir`. La reconstrucción elimina las salidas y vuelve a calcularlas, ejecuta las pruebas y coteja seis archivos byte a byte. No requiere los 97 STL ni modificar Python global.

Antes de regenerar se archiva el ZIP anterior con huella. Un JSON, fuente, prueba o visor fallidos eliminan el paquete y aprobaciones actuales y producen `resultado=fallido`. Las inyecciones de fallo se realizan exclusivamente en copias temporales. Se comprueba que registros reales y árboles E1/Q3 siguen idénticos. Q4 no recalcula CAD, ERC/DRC ni compila firmware: no hay cambios de esas fuentes.

## Banco preparado y continuación

`plantilla-banco-seco.json` define siete ensayos sin ejecutar, con instrumentos, capturas y tiempos desconocidos. No contiene lecturas sintéticas ni autoriza carga seca. El banco sólo tendrá sentido después de implementar y comprobar el circuito candidato y definir el tiempo total permitido. Se requiere carga seca, sin atomizador, y captura simultánea WDI, WDO, `/FAULT`, permiso, EN y tensión de carga. Observar WDO alto tras apagar no demuestra que desapareció la causa del fallo.

La siguiente entrega eléctrica debe resolver los bloques pendientes, contrastar GPIO en ambos perfiles, generar dos esquemas y placa independientes, pasar ERC/DRC y compilar manteniendo permisos OFF. Después se podrán medir latencias, descarga y alimentación parcial. En paralelo siguen pendientes dimensiones del atomizador/mecha/vaso, nivel operativo y condensado; A8 conserva M6. No se sustituyen M12/E1 ni se liberan impresión, placa o niebla por este contrato.
