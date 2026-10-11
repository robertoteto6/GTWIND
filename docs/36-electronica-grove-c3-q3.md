# Supervisión eléctrica Grove: candidato C3-Q3

8 de octubre de 2026. Continúa el contrato Q2 con placa, dos esquemas nativos y firmware independientes. **M12/N4 y C3-E1 siguen vigentes.** Q3 es un candidato de banco: no se instala en el montaje ni sustituye E1. Niebla OFF y prueba seca deshabilitada en los binarios entregados.

## Qué concreta

El TPS2553DBVR-1 conserva su limitación candidata y su alimentación desde el buck. EN deja de estar unido a 5 V; recibe la AND de petición GPIO9 y PG existente, a través de SN74LVC1G08 alimentado a 3,3 V. La petición y EN tienen resistencias de 10 kΩ a GND: durante reset o GPIO flotante no se solicita alimentación. En el caso VCC=0 V, Ioff máximo de 10 µA más 0,5 µA del pin EN y resistencia 10 kΩ +1 % dan una cota estática de 0,10605 V, inferior a VIL 0,66 V. Es una inferencia de ficha bajo esas condiciones; no valida una rampa de brownout ni fugas de placa.

/FAULT tiene pull-up de 10 kΩ al buck y entra en SN74LVC1G17, alimentado a 3,3 V. Su salida hacia GPIO2 tiene pull-down de 10 kΩ. El buffer admite entrada de hasta 5,5 V y contempla alimentación lógica ausente; el GPIO recibe el dominio de 3,3 V. Los 5 V nominales no autorizan sobretensión del buck. Las fichas y condiciones consultadas quedan en `data/fichas-grove-q3.json`.

La señal Grove pasa ahora por SN74LVC1T45: VCCA=3,3 V, VCCB=+5V_MIST, DIR=VCCA, A a GPIO6 y B a SIG. Hay desacoplo de ambos dominios y pull-downs heredados en mando/SIG. Su función de aislamiento contempla uno de los rails a GND; no se interpreta como prueba de apagado durante toda la descarga. El firmware mantiene SIG bajo siempre. La masa es común.

Fuentes primarias: [TPS2553](https://www.ti.com/lit/ds/symlink/tps2553.pdf), [AND](https://www.ti.com/lit/ds/symlink/sn74lvc1g08.pdf), [buffer de fallo](https://www.ti.com/lit/ds/symlink/sn74lvc1g17.pdf), [traductor](https://www.ti.com/lit/ds/symlink/sn74lvc1t45.pdf).

## Terminales y placa

| Función nueva | Nano | GPIO nativo | Terminal Nano | Pad de placa |
| --- | --- | --- | --- | --- |
| Petición de alimentación Grove | D6 | 9 | JP2 posición 9 | J6 pin 1 |
| /FAULT acondicionado | A1 | 2 | JP1 posición 5 | J6 pin 2 |

Se conservan los ocho GPIO E1. GPIO2 y GPIO9 se contrastan con el [pinout Nano](https://docs.arduino.cc/resources/pinouts/ABX00083-full-pinout.pdf) y no son strapping, USB ni los pines reservados de memoria del S3. La N16R8 de banco se describe por GPIO nativo; su carrier y posiciones físicas siguen sin identificar. No conectar VIN/12 V a esa placa de banco.

La placa candidata tiene 85 × 30 × 1,6 mm, dos caras y los cuatro anclajes E1 conservados. Cuenta con 56 componentes colocados y 178 pads eléctricos. J1–J5 conservan sus interfaces; J6 añade petición y fallo. Los dos hilos nuevos no tienen recorrido, longitud de corte ni extracción flexible comprobados en M12. Conservar la envolvente de PCB no demuestra encaje completo del arnés. No se generan Gerber.

Fuentes nativas en `electronica/c3-q3/`. `conexiones-placa.csv` indica coordenadas y correspondencias; `conexiones-sistema.csv` indica terminales por red. J6 es una pareja de pads candidatos, sin conector comercial certificado.

## Firmware y captura

`firmware/gtwind_c3_q3/` continúa el control seco E1 con el supervisor Grove en C++. Sus tiempos se generan desde el mismo JSON que declara los supuestos Q2: estabilidad 100 ms, EN bajo 20 ms, confirmación /FAULT alto 20 ms, rearme máximo 500 ms, observación 50 ms y ciclo seco máximo 1000 ms. Son tiempos de exploración, pendientes de caracterización instalada.

La interrupción de /FAULT guarda un evento en RAM y baja la petición. La interrupción PG también la corta. La lectura del evento y la escritura final comparten la exclusión mutua; una lectura actual de PG y /FAULT y un nuevo evento impiden una escritura energizante antigua. El bucle conserva el fallo y exige reconocer con EN bajo, confirmar /FAULT y pulsar de nuevo. Mantener el botón y recuperar alimentación no reinician. Una instancia nueva tras reset arranca sin permiso y exige liberación y pulsación; no se acredita persistencia de RAM o causa de fallo entre resets reales.

No se conecta /FAULT directamente a una AND con EN: su liberación después del corte podría volver a habilitar y producir reintentos. El candidato enclava en software. **No hay enclavamiento ni watchdog externo independientes del MCU.** Si el MCU se detiene con petición alta, PG nominal permite mantener EN hasta el reset del watchdog de tarea; ese intervalo y el comportamiento físico no están medidos. La matriz instantánea ideal Q2 no se declara demostrada por este circuito. Captura GPIO, ISR y latencia requieren banco; no se garantiza captura de cualquier pulso arbitrariamente corto.

La única confirmación de carga seca en esta entrega es la constante `HABILITAR_BANCO_SECO=false`: ambos binarios mantienen petición baja. También se conserva `HABILITAR_NIEBLA=false`, SIG bajo y radios sin iniciar. No se conecta, energiza ni programa hardware.

## Generación y comprobaciones

```sh
python3 gtwind.py estado
python3 gtwind.py electronica-grove --reproducir
python3 gtwind.py piloto --navegador --reproducir
```

El flujo usa `.venv-cad` y dependencias fijadas en `cad/requirements-piloto.lock.txt`. Usa KiCad y Arduino CLI existentes; admite `GTWIND_KICAD_CLI`, `GTWIND_KICAD_PYTHON`, `GTWIND_ARDUINO_CLI` y `GTWIND_CXX`. No modifica Python global ni descarga herramientas. En este equipo detecta también las herramientas conservadas del proyecto. El navegador corresponde al piloto P1; Q3 entrega esquemas y plano de cobre sin nuevo visor.

Los exportadores Q3 son copias editables de las fuentes E1, adaptadas a la rama independiente. Sus antecedentes quedan fijados por SHA-256; se reutilizan las huellas y footprints conservados. El flujo rechaza fuentes alteradas, archiva el ZIP anterior con huella y borra las aprobaciones actuales antes de regenerar. Un fallo impide el paquete y registra `resultado=fallido`. Los registros físicos existentes y E1 se contrastan al acabar. Tres pruebas en carpetas temporales rechazan una fuente alterada, JSON inválido y una herramienta inexistente, eliminando aprobaciones antiguas.

Se comprueban membresía de redes/pads, GPIO sin conflictos, dos ERC y DRC nativos con paridad esquema/placa, sin exclusiones ni conexiones pendientes; se compilan Nano y N16R8. La prueba C++ coteja 2717 secuencias y 26821 pasos con Q2, incluidos fallo recurrente, recuperación, botón retenido, evento entre muestras y rollover del reloj; 32 combinaciones prueban la puerta de escritura final. Estos ensayos son pruebas de software, sin lecturas físicas. Los informes actuales determinan si la ejecución concreta pasó.

El ZIP `outputs/electronica-grove-q3-20261008/electronica-grove-c3-q3.zip` conserva código, configuraciones, fuentes de referencia necesarias, KiCad editable, firmware/binarios, conexiones y resultados. Extraer a una carpeta nueva, preparar un entorno con el lock y ejecutar `python cad/grove_q3.py --reproducir`. La reconstrucción borra primero placa, salidas y configuración resuelta; recalcula ERC/DRC, recompila ambos perfiles y compara siete artefactos de topología, contrato y lógica. Los UUID/fechas normalizados de KiCad y metadatos de compilación no se presentan como identidad binaria.

## Próximos pasos

Resolver un corte y enclavamiento independiente del MCU si se exige cubrir controlador detenido; caracterizar con carga seca latencia, fallos, descarga y alimentación parcial; medir carrier N16R8, componentes y cable original Grove. Después estudiar las rutas de los dos hilos nuevos y mantenimiento en M12. Capacidad, nivel operativo, presión disponible, condensado y aerosol permanecen desconocidos. Fabricación no liberada y niebla OFF.
