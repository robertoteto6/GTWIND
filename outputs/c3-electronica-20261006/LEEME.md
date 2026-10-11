# C3-E1 · Electrónica compacta

[Guía completa](../../docs/28-electronica-compacta-c3.md) · [Conexiones y polaridad](conexiones.md) · [Alimentación](arquitectura.svg) · [Visor M11](../c3-electromontaje-20261006/visor-vitrina.html) · [Paquete editable](gtwind-c3-e1-m11.zip).

Nano ESP32 desmontable por VIN protegido de 12 V. N16R8 por USB propio fuera de la vitrina, sin asignar posiciones físicas ni conectar 12 V a su carrier desconocido. VBUS no alimenta cargas; DCTRL externo impide el retorno de potencia de VIN al bus de 12 V. Banda del diodo hacia Nano VIN.

Placa nativa 85 × 30 mm, dos caras, 47 componentes y 151 pads. KiCad 10.0.6: ERC de placa y sistema y DRC con paridad sin errores, advertencias, conexiones pendientes ni comprobaciones ocultadas. Bibliotecas locales y archivos editables en `../../electronica/c3-e1`.

Programa compilado para ambos perfiles con Arduino CLI 1.5.1, core ESP32 3.3.11 y PSRAM OPI. Conserva ciclo 3/20/7 s, cancelación y fallo enclavado con reconocimiento separado del arranque. Niebla OFF y radios sin iniciar. BIN, ELF, mapas, bootloader y particiones en `firmware/nano` y `firmware/n16r8`. No se ha cargado hardware.

`bom-placa.csv` es la lista de referencias individuales colocadas; `componentes.csv` incluye componentes y grupos del sistema. Los dos CSV de conexiones y ambos esquemas describen redes y terminales. Las comprobaciones digitales no certifican comportamiento analógico, transitorios, disipación ni componentes reales.

Consulte `verificacion-reproduccion.json`, `manifest-c3-e1.json` y `antecedentes.json` para reconstrucción, huellas y entradas conservadas. Sin Gerber ni fabricación liberada.
