# CAD de GTWIND

## Mapa de la carpeta

La carpeta es plana a propósito: las rutas figuran en huellas SHA-256, manifiestos y paquetes ZIP entregados, así que un archivo no se mueve ni se renombra sin recalcular lo que lo fija. El sufijo del nombre indica la revisión.

| Área | Archivos |
| --- | --- |
| Común | `proyecto.py` (parámetros, huellas y `estado`; fijado por Q6), `recorridos_c3.py`, `requirements*.txt`. Punto de entrada: `../gtwind.py`. |
| Alojamiento y arnés P11–P12 | `alojamiento_modular_p11.py` (caja de M12 vaciada, placa de la bandeja y huecos de Q8 por ocupación de mallas); `arnes_modular_p12.py` (recorridos y longitudes de cada cable de Q8 sobre la bandeja) |
| Correcciones P13 | `correcciones_estructurales_p13.py` (parches sobre copias de P8–P10, reconstrucción antes y después, comprobaciones de P8–P10 sin incidencias M12, muesca declarada y secciones) |
| Paramétrico P1–P10 (CadQuery) | `boquillas_parametricas.py`, `preparar_piloto.py`, `campana_parametrica.py`, `humedo_p3.py`, `conjunto_parametrico_p4.py`, `distribuidor_parametrico_p5.py`, `soportes_parametricos_p6.py`, `mastiles_parametricos_p7.py`, `extremos_parametricos_p8.py`, `base_suelo_parametricos_p9.py`, `estructura_parametrica_p10.py` |
| Montaje C3 M11–M12 (mallas) | `generar_niebla_m12.py`, `preparar_niebla_m12.py`, `empaquetar_niebla_m12.py` (M12); `generar_electromontaje_c3.py` (M11) |
| Niebla N3–N4 | `analizar_niebla_n3.py`, `preparar_niebla_n3.py`, `empaquetar_niebla_n3.py`, `niebla_n3.html`; `analizar_reparto_c3.py` (red N1 que reutilizan N3 y P1) |
| Simulador A8 | `generar_simulacion_humo.py`, `preparar_simulacion_proyecto.py`, `flujo3d.js`, `*_humo*.js`, `simulador_humo.html` |
| Aire A9–A15 | `simulacion_m12_a9.py`, `mejora_trazas_a10.py`, `orientacion_trazas_a11.py`, sus `calcular_*.cjs` y `flujo3d_a*.js`; `circuito_aire_a12.py`, `geometria_cfd_a12.py`, `openfoam_a12.py`, `postproceso_cfd_a12.py`, `instalar_cfd_a12.py`; `revision_circuito_a13.py` (A13, reutiliza los módulos de A12 sin modificarlos); `peine_trazas_a14.py` (A14, reutiliza los de A12 y A13); `carroceria_huracan_malla.py` y `coche_real_a15.py` (A15, reutiliza los de A12–A14) |
| Electrónica C3-E1 | `*_electronica_c3.py`, `preparar_contrato_electrico_c3.py`, `compilar_control_c3.py`, `preparar_entrega_c3_e1.py`, `reproducir_c3_e1.py` |
| Electrónica modular Q8 | `electronica_modular_q8.py` (flujo, documentos y esquema), `cableado_modular_q8.py` (contrato y análisis del cableado) |
| Control Q1–Q7 | `control_niebla_q1.py`, `supervision_grove_q2.py`, `grove_q3.py` y `*_grove_q3.py`, `corte_independiente_q4.py`, `control_coordinado_q5.py`, `compilar_control_q5.py`, `corte_circuito_q6.py` y `*_corte_q6.py`, `electronica_q*_base.py`, `huellas_q6/`, `proteccion_potencia_q7.py` y `*_proteccion_q7.py`, `huellas_q7/` |
| Antecedentes fijados por huella | `generar_compacta.py` y `generar_*_c3.py` de D1–M10, `preparar_recorridos_c3.py`, `preparar_placa_arnes_c2.py`, `verificar_espacio_e6.py`. No son ejecutables: ver [antecedentes](#antecedentes-c3-d1-a-m10-r1-n1-y-n2). |
| Visores | `visor_*.html`, `visor_humo.js`; cada entrega lleva su copia generada en `outputs/` |

Las secciones siguientes describen cada revisión, de la más reciente a la más antigua.


## Correcciones estructurales de M12 · C3-P13

`python3 gtwind.py correcciones-estructurales --reproducir` aplica los parches de `data/correcciones-estructurales-p13.json` a copias de las configuraciones de P8, P9 y P10 y del catálogo de M12, y reconstruye con el código de esos candidatos, sin modificarlo, las 44 piezas antes y después. Exige que sólo cambien las 15 piezas declaradas y sólo dentro de sus zonas (diferencia simétrica con manifold3d), que no quede ninguna incidencia M12 declarada y que el montaje completo pase las comprobaciones de P4 a P10. Añade la comprobación de la muesca abierta del puente central y la del cierre de los huecos heredados. Exporta STEP y STL de las piezas corregidas y dibuja sus secciones antes y después. Usa `.venv-cad`. [Guía P13](../docs/58-correcciones-estructurales-c3-p13.md). Sin ensayos; fabricación sin liberar.

## Recorridos y longitudes del arnés modular · C3-P12

`python3 gtwind.py arnes-modular --reproducir` traza cada conductor seco de Q8 por la bandeja de P11 con un Dijkstra sobre celdas de 1 mm de los dos niveles: rodea, ensanchados 1 mm, cuerpos de módulos y mandos, zonas de empalmes y del USB, columnas y paredes; sólo pasa por encima de convertidor y portafusibles, contando lo que sube, y cambia de nivel donde la placa superior deja una abertura de 3 mm o más. Suma las rutas eléctricas de M12 fuera de la caja y comprueba en su malla la ventana de servicio y el taladro del ventilador. Calcula la longitud de corte y la de cada latiguillo, la ocupación de cada paso y el sitio para doblar en cada salida, y exige que la lista de compra de Q8 pida esas longitudes. Usa numpy y trimesh de `.venv-cad`. [Guía P12](../docs/57-arnes-modular-c3-p12.md). Bornas supuestas; fabricación sin liberar.

## Alojamiento del arnés modular · C3-P11

`python3 gtwind.py alojamiento-modular --reproducir` vacía el interior de la caja seca de M12 y abre dos pasos en su pared frontal (malla derivada con trimesh y manifold3d), genera las dos placas perforadas de la bandeja como sólidos CadQuery y comprueba placas, columnas, huecos de los módulos y zonas de empalmes de Q8 sobre la ocupación de las mallas en celdas de 1 mm. Los taladros del frente de la base y el cuerpo de pulsador, potenciómetro y jack, más finos que una celda, se miden con rectas que atraviesan las mallas. Es independiente de la cadena P1–P10. [Guía P11](../docs/56-alojamiento-modular-c3-p11.md). Medidas de módulos y de mandos supuestas; fabricación sin liberar.

## Electrónica modular sin soldadura · C3-Q8

`python3 gtwind.py electronica-modular --reproducir` comprueba el cableado declarado, genera lista de compra, conexiones, esquema y puesta en marcha, ejecuta las pruebas de lógica y compila los dos perfiles. `cad/cableado_modular_q8.py` resuelve la configuración y analiza redes, tensiones, corrientes, ventana del bus, fases y mandos de panel; `cad/electronica_modular_q8.py` escribe los documentos y conduce el flujo. Sólo biblioteca estándar; no necesita KiCad ni el entorno CAD. [Guía Q8](../docs/55-electronica-modular-c3-q8.md). Sin compras ni hardware; niebla OFF.

## Protección de potencia · C3-Q7

`python3 gtwind.py proteccion-potencia --reproducir` parte de la configuración de Q6 y añade la protección de entrada, de 5 V y del tacómetro. Generadores en `cad/preparar_proteccion_q7.py`, `cad/contrato_proteccion_q7.py` y `cad/proteccion_potencia_q7.py`; huellas nuevas en `cad/huellas_q7/`. `cad/rutear_proteccion_q7.py` rutea con ancho por corriente y enlaces declarados, `cad/analisis_proteccion_q7.py` calcula márgenes, calentamiento del cobre y paso de los planos, y `cad/normalizar_proteccion_q7.py` se ejecuta con el Python de KiCad. [Guía Q7](../docs/54-proteccion-potencia-c3-q7.md). Fabricación sin liberar.

## Circuito de corte · C3-Q6

`python3 gtwind.py corte-circuito --reproducir` genera esquemas y placa de cuatro capas, comprueba ERC, DRC, netlist, modelo frente a Q4 y compilación. Generadores en `cad/preparar_corte_q6.py`, `cad/contrato_corte_q6.py`, `cad/modelo_corte_q6.py` y `cad/corte_circuito_q6.py`; huellas nuevas en `cad/huellas_q6/`. `cad/rutear_corte_q6.py` rutea la placa con retirada y reruteo; `cad/normalizar_corte_q6.py` se ejecuta con el Python de KiCad. [Guía Q6](../docs/46-circuito-corte-c3-q6.md). Fabricación sin liberar; niebla, carga seca y WDI OFF.

## Continuación de diseño y control · A11 / Q5

`python3 gtwind.py orientacion-trazas --navegador --reproducir` compara orientación/altura de T2 en 27 condiciones con cinco fuentes simultáneas. Configuración en `data/orientacion-trazas-a11.json`; solver nuevo conserva A8/A9/A10. [Guía A11](../docs/43-orientacion-trazas-a11.md).

`python3 gtwind.py control-coordinado --reproducir` comprueba la secuencia común ventilador/carga seca y latido ligado al trabajo completado. Configuración en `data/control-coordinado-q5.json`; firmware candidato Q5, niebla/carga seca/WDI OFF. Recompila Nano y N16R8 con herramientas existentes, sin circuito Q4 implementado. [Guía Q5](../docs/44-control-coordinado-c3-q5.md).

M12/N4 y C3-E1 permanecen vigentes, sin fabricación liberada ni nuevas medidas físicas.

## Prioridad: mejora de aire y trazas A10

La migración adicional de mástiles se aplaza para comparar el efecto antes de consolidar geometría. `python3 gtwind.py mejora-trazas --navegador --reproducir` recalcula ocho propuestas y sensibilidad, conservando M12/N4, E1 y las entregas anteriores. Fuentes `mejora_trazas_a10.py`, `calcular_mejora_trazas_a10.cjs` y `data/mejora-trazas-a10.json`. Las posiciones propuestas todavía requieren medidas y encaje CAD. [Guía A10](../docs/42-mejora-aire-y-trazas-a10.md).

## Estructura bajo el suelo C3-P10

`python3 gtwind.py estructura-parametrica --navegador --reproducir` reconstruye sobre P9 las seis placas de unión de la base, los cuatro puentes del suelo, los seis zócalos de la cubierta y la tapa del registro, con las etapas M1–M11 de cada pieza. 75 sólidos STEP y 22 mallas M12 con huellas; montaje, 18 servicios, las comprobaciones de P9, diez empalmes, cinco pasos por los puentes, 46 asientos, seis apoyos de avellanado, 34 trayectorias de tuerca y sus paredes, doce cuellos y dos asientos del vidrio comprobados. Cuatro pasos y doce labios de tuerca quedan declarados como incidencias de M12. [Guía P10](../docs/51-estructura-parametrica-c3-p10.md). Python/JSON editables, paquete independiente y permisos OFF.

## Base y suelo C3-P9

`python3 gtwind.py base-suelo-parametricos --navegador --reproducir` reconstruye los seis módulos de la base y los seis del suelo sobre P8, etapa a etapa desde D1 hasta M12. 58 sólidos STEP y 39 mallas M12 con huellas; montaje, 18 servicios, nueve pasos de servicio, doce aberturas, 94 asientos, 88 apoyos de avellanado, diez trayectorias de tuerca, doce uniones de resalte y dos operaciones comprobados. El registro del suelo, dos apoyos de tornillo y seis huecos heredados quedan declarados como incidencias de M12. [Guía P9](../docs/50-base-y-suelo-parametricos-c3-p9.md). Python/JSON editables, paquete independiente y permisos OFF.

## Extremos de aire C3-P8

`python3 gtwind.py extremos-parametricos --navegador --reproducir` reconstruye las quince piezas de entrada y salida de aire sobre P7. 46 sólidos STEP y 51 mallas M12 con huellas; montaje, 18 servicios, nueve pasos de aire, 38 asientos, 34 trayectorias de tuerca y cinco retiradas comprobados. Seis tuercas de la descarga quedan declaradas sin trayectoria de carga en M12. [Guía P8](../docs/49-extremos-parametricos-c3-p8.md). Python/JSON editables, paquete independiente y permisos OFF.

## Mástiles C3-P7

`python3 gtwind.py mastiles-parametricos --navegador --reproducir` reconstruye los tres mástiles de boquillas sobre P6. 31 sólidos STEP y 66 mallas M12 con huellas; montaje, 18 servicios, cinco pasos de tubo, once trayectorias de tuerca y tres despegues comprobados. [Guía P7](../docs/48-mastiles-parametricos-c3-p7.md). Python/JSON editables, paquete independiente y permisos OFF.

## Soportes y guías C3-P6

`python3 gtwind.py soportes-parametricos --navegador --reproducir` reconstruye cuna, marco y diez piezas de guía/tapa, integrando P1/P2/P5. 28 sólidos STEP y 69 mallas M12 con huellas; montaje, 18 servicios, seis puertos, 17 operaciones locales y cuatro trayectorias de tuerca comprobadas. [Guía P6](../docs/41-soportes-parametricos-c3-p6.md). Python/JSON editables, paquete independiente y permisos OFF.

## Corte independiente candidato C3-Q4

`python3 gtwind.py corte-independiente --navegador --reproducir` comprueba el contrato de vigilancia externa, memoria y rearme físico, genera visor y prepara siete ensayos secos sin ejecutar. Fuentes `cad/corte_independiente_q4.py` y `data/corte-independiente-q4.json`; biblioteca estándar. Circuito, cualificador y supervisor de rails pendientes; Q3, M12/E1 y registros conservados. [Guía Q4](../docs/37-corte-independiente-c3-q4.md). Niebla/banco OFF.

## Candidato eléctrico Grove C3-Q3

`python3 gtwind.py electronica-grove --reproducir` genera una placa y dos esquemas nativos, comprueba ERC/DRC y compila los perfiles Nano/N16R8. Fuentes independientes, niebla y prueba seca OFF; M12/E1 conservados. [Guía Q3](../docs/36-electronica-grove-c3-q3.md). `data/electronica-grove-q3.json` fija fuentes y supuestos; las medidas permanecen desconocidas.


## Supervisión Grove C3-Q2

`python3 gtwind.py supervision-grove --navegador --reproducir` comprueba un contrato lógico independiente de detección, corte y rearme. Fuentes en `cad/supervision_grove_q2.py` y `data/supervision-grove-q2.json`; visor de secuencias y ZIP reproducible. Sin GPIO, piezas nuevas ni cambios de firmware. [Guía Q2](../docs/35-supervision-grove-c3-q2.md). M12/E1 siguen vigentes; niebla OFF.

## Electrónica y niebla C3-Q1

`python3 gtwind.py control-niebla --navegador --reproducir` cruza el mazo Grove E1 y la red de aire M12. Fuentes editables en `cad/control_niebla_q1.py` y `data/control-niebla-q1.json`; visor local y ZIP independiente. No genera sólidos ni modifica firmware. [Guía y límites](../docs/34-control-electronica-y-niebla-c3-q1.md).

## Estudio del módulo húmedo C3-P3

`data/humedo-p3.json` y `cad/humedo_p3.py` separan referencias nominales, supuestos, medidas pendientes y resultados. `python3 gtwind.py humedo --navegador --reproducir` genera análisis, visor sin red y ZIP reproducible independiente. No calcula capacidad útil ni fija nivel operativo; conserva M12/E1, P1/P2, registros y niebla OFF. [Guía P3](../docs/33-modulo-humedo-c3-p3.md).

## Flujo común y piloto C3-P1

`python3 gtwind.py estado` comprueba referencias y distingue M12/E1 del simulador A8 sobre M6. `python3 gtwind.py piloto` genera cinco sólidos CadQuery con sus STEP/STL y recalcula la red de aire con la misma lista de diámetros; compara las piezas con M12 y prepara visor y paquete. [Guía de uso](../docs/31-flujo-codex-y-cad-parametrico.md). Entorno independiente `.venv-cad` y versiones en `requirements-piloto.lock.txt`. El piloto no sustituye M12 ni modifica registros físicos.

## Campana paramétrica C3-P2

`python3 gtwind.py campana --navegador --reproducir` reconstruye la campana M12 como sólido CadQuery, comprueba exportaciones, pasos e interfaces y prepara un ZIP reproducible en su propia carpeta. Configuración `data/cad-campana-p2.json`; cotas de referencia `data/campana-m12-referencia.json`. [Guía P2](../docs/32-campana-parametrica-c3-p2.md). M12/E1 siguen vigentes; fabricación no liberada y niebla OFF.

## Montaje vigente C3-M12 / N4

`generar_niebla_m12.py` integra entrada de aire Ø4 × 30 mm y colas candidatas, conservando 91 STL M11 y la electrónica E1. `niebla_m12_test.py` comprueba sólidos exportados, pasos interiores, 18 galgas y mantenimiento. `preparar_niebla_m12.py` prepara cortes 3D sin red, recalcula tres casos de aire seco y señala puntos bajos; conserva registros N4 existentes. `empaquetar_niebla_m12.py` y la prueba de reconstrucción entregan fuentes e inputs suficientes. [Guía](../docs/30-entrada-aire-y-boquillas-c3.md). Sin nivel de agua, aerosol, sellado ni fabricación validados.

## Niebla y reparto C3-N3 sobre M11

`analizar_niebla_n3.py` comprueba entradas M10/M11 y calcula una red de aire seco con entrada equivalente y pérdidas locales sintéticas. Compara colas sustituibles de boquilla durante 13 mm, conservando salida Ø2, y prepara nueve ensayos vacíos. `preparar_niebla_n3.py` crea un visor sin red; `empaquetar_niebla_n3.py` entrega las fuentes y entradas necesarias, comprobadas por reconstrucción. [Guía](../docs/29-niebla-y-equilibrado-c3.md) · [Visor](../outputs/c3-niebla-20261007/visor-niebla.html). Python estándar; prueba de interfaz con Playwright/Chrome. No modifica los STL M11 ni activa niebla.

```sh
python3 cad/analizar_niebla_n3.py
python3 tests/niebla_n3_test.py
python3 cad/preparar_niebla_n3.py
node tests/niebla_n3_visor_test.cjs
python3 cad/empaquetar_niebla_n3.py
python3 tests/niebla_n3_reproduccion_test.py
```

## Vigente: C3-E1 y C3-M11

[c3-electronica.json](../data/c3-electronica.json) registra Nano desmontable, perfil N16R8 de banco, redes y interfaces; [c3-electromontaje.json](../data/c3-electromontaje.json) contiene doce rutas eléctricas sobre M10. Placa nativa ruteada, dos esquemas y bibliotecas locales; 97 STL y 155 pares M3. [Guía](../docs/28-electronica-compacta-c3.md) · [Visor](../outputs/c3-electromontaje-20261006/visor-vitrina.html).

Reconstruir en una carpeta nueva con `python cad/reproducir_c3_e1.py`, herramientas indicadas en la guía. Las verificaciones nativas no ocultan reglas. Geometría/galga y mantenimiento rígido pasan en estados explícitos; flexión, retirada inicial, radios comerciales y pruebas físicas pendientes. E6 y M10 se conservan. Sin fabricación liberada.


## Antecedentes C3-D1 a M10, R1, N1 y N2

Sus entregas se retiraron de `outputs/` el 11 de octubre de 2026, y con ellas sus empaquetadores, planos, visores y pruebas (último commit que los contiene: `a2ebf9d`). Quedan el generador y la configuración de cada revisión porque P8, P9, P10 y A13 fijan su huella —P9 reconstruye base y suelo siguiendo las etapas D1–M12— y porque flujos vigentes importan `recorridos_c3.py` y `analizar_reparto_c3.py`. **No se ejecutan:** cada generador parte de la entrega de la revisión anterior, que ya no existe. No editarlos ni moverlos: cambia su huella y `estado` falla.

| Revisión | Fuente conservada en `cad/` | Configuración en `data/` | Guía |
| --- | --- | --- | --- |
| C3-D1 | `generar_compacta.py` | `c3-vitrina-compacta.json` | [14](../docs/14-vitrina-40cm.md) |
| C3-M1 | `generar_montaje_c3.py` | `c3-montaje.json` | [15](../docs/15-montaje-vitrina-40cm.md) |
| C3-M2 | — (retirada entera) | — | [16](../docs/16-marcos-techo-vitrina-40cm.md) |
| C3-M3 | `generar_minimal_c3.py` | `c3-minimal.json` | [17](../docs/17-vitrina-sin-marcos-40cm.md) |
| C3-M4 | `generar_extremos_c3.py` | `c3-extremos.json` | [18](../docs/18-extremos-y-juntas-vitrina-40cm.md) |
| C3-M5 | `generar_servicios_c3.py` | `c3-servicios.json` | [19](../docs/19-luces-boquillas-y-pasos-40cm.md) |
| C3-M6 | `generar_modulos_c3.py` | `c3-modulos.json` | [20](../docs/20-caja-y-deposito-vitrina-40cm.md) |
| C3-M7 | `generar_retencion_c3.py` | `c3-retencion.json` | [21](../docs/21-tiras-led-y-guias-desmontables-40cm.md) |
| C3-M8 | `generar_organizacion_c3.py` | `c3-organizacion.json` | [22](../docs/22-organizacion-interior-vitrina-40cm.md) |
| C3-R1 | `recorridos_c3.py`, `preparar_recorridos_c3.py` | `c3-recorridos.json` | [23](../docs/23-recorridos-cables-y-tubos-c3.md) |
| C3-M9 | `generar_distribucion_c3.py` | `c3-distribucion.json` | [24](../docs/24-distribuidor-y-boquillas-c3.md) |
| C3-N1 | `analizar_reparto_c3.py` | `c3-reparto-niebla.json` | [25](../docs/25-reparto-de-niebla-c3.md) |
| C3-N2 | `generar_conexiones_c3.py` | `c3-conexiones.json` | [26](../docs/26-conexiones-desmontables-c3.md) |
| C3-M10 | `generar_integracion_c3.py` | `c3-integracion.json` | [27](../docs/27-integracion-conexiones-c3.md) |

De M10 quedan además en `outputs/c3-integracion-20261006` el catálogo, las comprobaciones y el GLB que E1, M11 y N3 fijan por huella.

## Simulación y cuaderno de pruebas A8-C3

[Simulador](../outputs/simulacion-humo-a8-20261005/simulador-humo.html) · [Guía](../docs/aerodinamica/README.md). `preparar_simulacion_proyecto.py` registra cámara, reserva y cinco puntas desde M6/catálogo/secciones; conserva huellas y referencias A7 para importar registros M5. `proyecto_humo*.js` prepara condiciones y fichas; `cuaderno_humo.js` valida/importa/exporta medidas y compara velocidades; `cuaderno_humo_ui.js` guarda repeticiones localmente y prepara cálculos con medidas enlazadas. Cálculo y firmware conservados.

```sh
python3 cad/preparar_simulacion_proyecto.py --revision A8-C3
python3 cad/generar_simulacion_humo.py
python3 tests/humo_cuaderno_test.py
node tests/flujo3d_test.cjs
node tests/humo_inspeccion_test.cjs
GTWIND_TEST_OUTPUT="$PWD/outputs/simulacion-humo-a8-20261005" node tests/humo_proyecto_test.cjs
GTWIND_TEST_OUTPUT="$PWD/outputs/simulacion-humo-a8-20261005" node tests/humo_visor_test.cjs
```

Python estándar; navegador Playwright/Chrome (`GTWIND_NODE_PACKAGES`, `GTWIND_CHROME`). Salida `outputs/simulacion-humo-a8-20261005`; configuración `data/simulacion-humo-a8.json`. Fuente cambiada exige rehacer enlace. CSV físico existente nunca se sobrescribe; la matriz/configuración sí se regeneran. Cuaderno local se comparte por exportación, no escribe archivos del proyecto. Las entregas A4–A7 se retiraron y con ellas las pruebas que comparaban contra sus archivos; sin `GTWIND_TEST_OUTPUT` las pruebas no escriben informe. [A7 histórico](../docs/aerodinamica/historico-a7-c3.md).

## Antecedente C2-E6: placa y arnés

`preparar_placa_arnes_c2.py` y `verificar_espacio_e6.py` se conservan porque la electrónica E1 y los candidatos Q3 y Q6 importan del primero el lector de archivos KiCad (`parse`, `sexpr`, `child`, `bounds`, `intersects`) y fijan su huella. Como generadores de C2-E6 ya no se ejecutan: leen entregas C2 retiradas. De esa revisión quedan también `electronica/c2-e6/`, `firmware/gtwind_c2_e5` y `firmware/gtwind_c2_e6` con sus pruebas, `data/c2-placa-arnes.json`, `data/c2-supervision.json`, `data/c2-sujeciones.json` y las ocho huellas de `outputs/c2-placa-arnes-20261003/fuentes`. [Guía E6](../docs/12-placa-arnes-y-fallos-c2.md).

## Antecedentes C1 y C2 retirados

El soporte C1, la vitrina completa C2-D1, la caja C2-M1, las revisiones eléctricas C2-E1 a E5, el calculador de aerodinámica A1–A3 y el montaje C3-M2 ya no tienen generador, configuración ni pruebas en el repositorio. Sus guías siguen en `docs/` como historia del diseño; el código está en el historial de Git (`git show a2ebf9d:cad/<archivo>`).

## Otros candidatos: P5, P4 y A9

Para el distribuidor paramétrico integrado P5: `python3 gtwind.py distribuidor-parametrico --navegador --reproducir`. Reúne 16 sólidos analíticos y 81 mallas M12 conservadas; comprueba seis puertos, 18 servicios y mantenimiento local. Python + JSON son la fuente editable; STEP contiene sólo los 16 sólidos reconstruidos. [Guía P5](../docs/40-distribuidor-parametrico-c3-p5.md). M12/E1 siguen vigentes, niebla OFF.

Para el conjunto paramétrico candidato P4: `python3 gtwind.py conjunto-parametrico --navegador --reproducir`, con `.venv-cad` y el archivo de dependencias fijadas del piloto. Reúne seis sólidos P1/P2, conserva 91 mallas M12 y comprueba coexistencia, rutas y mantenimiento. [Guía P4](../docs/39-conjunto-parametrico-c3-p4.md). STEP de seis piezas y GLB completo; no sustituye M12/E1.

Para el estudio actual de cinco fuentes M12: `python3 gtwind.py simulacion-m12 --navegador --reproducir`. `simulacion_m12_a9.py` registra geometría/caudales y `flujo3d_a9.js` extiende el solver histórico sin editar A8. No genera CAD ni sustituye M12. [Guía A9](../docs/38-flujo-m12-cinco-boquillas-a9.md).

## Diagnóstico A12-C3

Generación del dominio, casos nativos y controles del diagnóstico CFD A12. [Guía A12](../docs/45-circuito-aire-a12.md). La aprobación depende del registro de comprobaciones actual; M12/N4 y E1 siguen vigentes, fabricación sin liberar y niebla OFF.

## Coche real A15-C3

`carroceria_huracan_malla.py` lee la malla aportada, la alinea sobre sus neumáticos, la escala al largo publicado, la compara con la ficha del fabricante y la reconstruye por vóxeles como un sólido cerrado en mm de miniatura. `coche_real_a15.py` monta dos soportes de A14 con el coche supuesto y con ese sólido, añade la zona fina alrededor del coche, calcula con las funciones de A13 y compara las trazas coche contra coche; `visor_coche_a15.html` es la plantilla del visor local. [Guía A15](../docs/53-coche-real-a15.md). Vale lo que diga el registro de comprobaciones actual; M12/N4 y E1 siguen vigentes, sin diseño seleccionado, fabricación sin liberar y niebla OFF.

## Peine de trazas A14-C3

`peine_trazas_a14.py` monta sobre el dominio E1S1 de A13 los soportes y salidas de cada variante, calcula sus casos con las funciones de A13 y lee del campo medio el recorrido de cada traza; `visor_peine_a14.html` es la plantilla del visor local. [Guía A14](../docs/52-peine-de-trazas-a14.md). Vale lo que diga el registro de comprobaciones actual; M12/N4 y E1 siguen vigentes, sin diseño seleccionado, fabricación sin liberar y niebla OFF.

## Revisión candidata A13-C3

`revision_circuito_a13.py` construye las variantes de paso sobre el dominio de A12, prepara y calcula sus casos con caudal impuesto en la descarga y compara presión y reparto; `visor_revision_a13.html` es la plantilla del comparador local. [Guía A13](../docs/47-revision-circuito-aire-a13.md). Vale lo que diga el registro de comprobaciones actual; M12/N4 y E1 siguen vigentes, sin diseño seleccionado, fabricación sin liberar y niebla OFF.

## Entrada con agujas CELDA C3-P15

`entrada_celdas_p15.py` construye como sólidos analíticos las dos mitades del extremo de entrada de E1S1, sus tapas y los tres cartuchos de agujas, y reconstruye con `base_suelo_parametricos_p9.py` las dos losas delanteras del suelo a partir de una copia parcheada de la configuración de P9. Calcula con las funciones de N3 los taladros que equilibran las cinco salidas y comprueba exportación, encaje contra el GLB de M12 y sus cables, celdas, paredes, conductos, tuercas, tubos y extracción de tapas y cartuchos. `python3 gtwind.py entrada-celdas --reproducir` ejecuta pruebas de fallos y reconstrucción en carpetas temporales. [Guía P15](../docs/60-entrada-celdas-c3-p15.md). Agujas y tubos supuestos, miniatura sin medir; no sustituye M12/E1, fabricación sin liberar y niebla OFF.

## Caja modular paramétrica C3-P14

`caja_modular_p14.py` reconstruye carcasa, tapa y registro como sólidos analíticos y exporta también las placas P11. Comprueba recarga STEP/STL, paridad GLB, refuerzos, doce trayectorias de tuerca, encaje M12, mantenimiento local y recálculos completos de alojamiento y arnés. `python3 gtwind.py caja-modular --reproducir` ejecuta pruebas de fallos y reconstrucción en carpetas temporales. [Guía P14](../docs/59-caja-modular-c3-p14.md). Módulos y bornas supuestos; no sustituye M12/E1, fabricación sin liberar y niebla OFF.
