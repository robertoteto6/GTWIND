# Electrónica y niebla: estudio conjunto C3-Q1

7 de octubre de 2026. Q1 cruza C3-E1, C3-M12/N4 y las medidas pendientes de P3. Es un estudio independiente: no revisa la placa, el firmware ni las piezas. M12/N4 y E1 siguen vigentes; A8 conserva M6.

## Entrega y uso

Desde la raíz del proyecto:

```sh
python3 gtwind.py estado
python3 gtwind.py control-niebla --navegador --reproducir
```

El estudio usa la biblioteca estándar de Python. No necesita instalar dependencias ni conectarse a hardware. El visor se abre localmente en `outputs/control-niebla-q1-20261007/visor-control-niebla.html`; ofrece escenarios eléctricos, reparto de aire y cobertura de fallos. El ZIP incluye las fuentes y entradas fijadas con SHA-256. Después de extraerlo en una carpeta nueva se reconstruye con:

```sh
python3 cad/control_niebla_q1.py --reproducir
```

`--navegador` usa Playwright y Chrome existentes; admite `GTWIND_NODE`, `GTWIND_NODE_PACKAGES` y `GTWIND_CHROME`. El informe declara explícitamente si se ha comprobado el visor. La reconstrucción elimina primero los generados en una carpeta temporal y compara cuatro artefactos byte a byte. La configuración `data/control-niebla-q1.json` y Python son las fuentes editables.

## Alimentación calculada sobre el recorrido vigente

Se distingue **GROVE_DRIVER**, alimentación/señal a baja tensión, de **GROVE_ORIGINAL**, cable de excitación original entre driver y transductor. Se usa el eje calculado de 106,62 mm de M11, conservado en M12, y se compara la reserva de servicio propuesta de 25 mm. Son recorridos nominales, sin longitudes de corte liberadas.

Los escenarios suponen cobre ideal de 0,33 mm² a 20/60 °C, ida y retorno, y una carga de 2 W constantes más 2 mA de reserva para el buffer. Esa carga matemática no caracteriza al driver real. Se resuelve la raíz de tensión alta de `V = Vbuck − R × (P/V + Iaux)` y se comprueba que la corriente queda por debajo de la envolvente inferior de protección. Fuera de ese dominio no se declara una tensión útil predicha. No se modelan contactos, cobre de PCB, limitación de corriente, transitorios ni temperatura del convertidor.

La [ficha TRACO TSR 1](https://www.tracopower.com/tsr1-datasheet), consultada el 7 de octubre de 2026, aporta ajuste ±2 %, regulación de línea 0,2 % y de carga 0,4 %. Se suman sobre 5 V como envolvente de estudio para obtener 4,87 V antes del mazo. Sus condiciones de ficha no se convierten en una garantía para el conjunto; el rizado publicado es típico. La resistencia típica del interruptor a temperaturas de cobre distintas de 25 °C es sólo una sensibilidad.

La [ficha TI TPS2553](https://www.ti.com/lit/ds/symlink/tps2553.pdf) permite recalcular la selección RILIM de E1 con tolerancia de resistor. Se conserva por separado la tabla para 49,9 kΩ y la envolvente obtenida por ecuaciones. Los valores R_on se usan únicamente antes de limitación. La corriente de arranque real sigue desconocida; el margen calculado no acredita arranque.

La [guía Seeed del Grove](https://wiki.seeedstudio.com/Grove-Water_Atomization/) publica 5 V nominales, 2 W máximos y rizado ≤100 mV. No publica allí un rango de tensión admisible: permanece `null`, por lo que Q1 no etiqueta una tensión menor que 5 V como válida o inválida. Las cifras consultadas y su atribución se conservan en `data/fichas-control-niebla-q1.json`, sin sustituir las fuentes históricas.

## Aire y efecto visible

Q1 vuelve a resolver la red con **entrada Ø4 × 30 mm**, colas M12 de 1,8/2,0/2,2/2,5/3,2 mm y orden T1–T5. Compara presiones y los cinco caudales con `comparacion-aire.json` de M12 para los tres escenarios de pérdidas locales; una divergencia detiene la entrega. Después calcula siete presiones hipotéticas, de 0 a 12 Pa, en cada escenario. A presión cero hay flujo cero y reparto indefinido (`null`), no división por cero ni caudal medido.

Los 6,614 Pa del caso K2 corresponden a una velocidad mínima **supuesta** de 0,30 m/s. Ni esa presión ni la velocidad se prescriben como ajuste real del ventilador. Q1 no deriva presión de PWM o tacómetro y no simula aerosol. La presión disponible, el transporte de gotas, la visibilidad y la acumulación real siguen sin medir. Se conservan las medidas desconocidas de P3 como `null`.

## Cobertura y continuación eléctrica

E1 detecta PG, giro y pausa de control; sus comprobaciones digitales se conservan como antecedentes. **UMIST:4 (/FAULT) está NC** y el permiso de ese interruptor está conectado a su alimentación, según el contrato E1. Un bloqueo de la protección puede dejar la rama Grove sin servicio con PG válido. El botón del firmware no rearma esa protección. Agua/mecha insuficiente, condensado, fuga y obstrucción tampoco tienen detección propia; tacómetro no mide aire en boquillas.

La siguiente propuesta eléctrica debe estudiar una entrada de fallo Grove y un corte de alimentación controlado, con pull-downs, secuencia de reset y comportamiento ante alimentación parcial. No se asignan GPIO ni se añaden componentes por deducción: antes de integrar hacen falta contrato de alimentación, esquema, ERC/DRC y compilaciones de ambos perfiles. Q1 identifica esta necesidad, sin afirmar que la resuelve por hardware.

El visor ordena las comprobaciones: arnés sin tensión; caracterización seca de la rama con carga de banco; ciclo y fallos E1 sin atomización; presión y reparto con las cinco boquillas abiertas; medidas de vaso/transductor/mecha/cable. Son una preparación de pruebas futuras, no ensayos realizados. No se aplican 12 V/VIN a la N16R8 de banco.

## Evidencia y conservación

`plantilla-ensayo-seco.json` es una hoja **no ejecutada** con campos de fecha, operador, instrumentos, evidencia y lecturas vacíos. No es un registro de ensayo y no se ingiere como evidencia física. Guardar futuras lecturas reales en un archivo nuevo y conservar registros anteriores. Los datos sintéticos de comprobación viven en carpetas temporales.

Antes de regenerar se archiva el ZIP previo con huella. Las fuentes inválidas se rechazan antes de tocar entregas; una carpeta ocupada no se reutiliza. Si falla cálculo, pruebas, visor o reconstrucción durante el flujo, se elimina el ZIP y las aprobaciones actuales y se escribe `resultado: fallido`. Una comprobación digital superada coexiste con resultado físico pendiente. Fabricación no liberada y niebla OFF; no se programan placas, realizan compras ni ejecutan ensayos físicos.
