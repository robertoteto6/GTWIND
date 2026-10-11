# CAD de GTWIND

## Mapa de la carpeta

La carpeta es plana a propósito: las rutas figuran en huellas SHA-256, manifiestos y paquetes ZIP entregados, así que un archivo no se mueve ni se renombra sin recalcular lo que lo fija. El sufijo del nombre indica la revisión.

| Área | Archivos |
| --- | --- |
| Común | `proyecto.py` (parámetros, huellas y `estado`; fijado por Q6), `recorridos_c3.py`, `requirements*.txt`. Punto de entrada: `../gtwind.py`. |
| Paramétrico P1–P9 (CadQuery) | `boquillas_parametricas.py`, `preparar_piloto.py`, `campana_parametrica.py`, `humedo_p3.py`, `conjunto_parametrico_p4.py`, `distribuidor_parametrico_p5.py`, `soportes_parametricos_p6.py`, `mastiles_parametricos_p7.py`, `extremos_parametricos_p8.py`, `base_suelo_parametricos_p9.py` |
| Montaje C3 D1–M12 (mallas) | `generar_*_c3.py`, `generar_compacta.py`, `generar_niebla_m12.py`, `preparar_*_c3.py`, `preparar_niebla_m12.py`, `planos_*`, `renderizar_vitrina.py`, `empaquetar_*` |
| Niebla N1–N4 | `analizar_reparto_c3.py`, `analizar_niebla_n3.py`, `preparar_niebla_n3.py`, `niebla_n3.html` |
| Aire A1–A8 | `analizar_aerodinamica.py`, `generar_simulacion_humo.py`, `preparar_simulacion_proyecto.py`, `flujo3d.js`, `*_humo*.js`, `simulador_humo.html` |
| Aire A9–A12 | `simulacion_m12_a9.py`, `mejora_trazas_a10.py`, `orientacion_trazas_a11.py`, sus `calcular_*.cjs` y `flujo3d_a*.js`; `circuito_aire_a12.py`, `geometria_cfd_a12.py`, `openfoam_a12.py`, `postproceso_cfd_a12.py`, `instalar_cfd_a12.py`; `revision_circuito_a13.py` (A13, reutiliza los módulos de A12 sin modificarlos) |
| Electrónica C3-E1 | `*_electronica_c3.py`, `preparar_contrato_electrico_c3.py`, `compilar_control_c3.py`, `preparar_entrega_c3_e1.py`, `reproducir_c3_e1.py` |
| Control Q1–Q6 | `control_niebla_q1.py`, `supervision_grove_q2.py`, `grove_q3.py` y `*_grove_q3.py`, `corte_independiente_q4.py`, `control_coordinado_q5.py`, `compilar_control_q5.py`, `corte_circuito_q6.py` y `*_corte_q6.py`, `electronica_q*_base.py`, `huellas_q6/` |
| Antecedentes C1/C2 | `generar_soporte.py`, `renderizar_soporte.py`, `generar_vitrina.py`, `preparar_fabricacion_vitrina.py`, `generar_sujeciones_c2.py`, `*_c2.py`, `verificar_espacio_e6.py`, `generar_aprovisionamiento_c2.mjs` |
| Visores | `visor_*.html`, `visor_humo.js`; cada entrega lleva su copia generada en `outputs/` |

Las secciones siguientes describen cada revisión, de la más reciente a la más antigua.


## Circuito de corte · C3-Q6

`python3 gtwind.py corte-circuito --reproducir` genera esquemas y placa de cuatro capas, comprueba ERC, DRC, netlist, modelo frente a Q4 y compilación. Generadores en `cad/preparar_corte_q6.py`, `cad/contrato_corte_q6.py`, `cad/modelo_corte_q6.py` y `cad/corte_circuito_q6.py`; huellas nuevas en `cad/huellas_q6/`. `cad/rutear_corte_q6.py` rutea la placa con retirada y reruteo; `cad/normalizar_corte_q6.py` se ejecuta con el Python de KiCad. [Guía Q6](../docs/46-circuito-corte-c3-q6.md). Fabricación sin liberar; niebla, carga seca y WDI OFF.

## Continuación de diseño y control · A11 / Q5

`python3 gtwind.py orientacion-trazas --navegador --reproducir` compara orientación/altura de T2 en 27 condiciones con cinco fuentes simultáneas. Configuración en `data/orientacion-trazas-a11.json`; solver nuevo conserva A8/A9/A10. [Guía A11](../docs/43-orientacion-trazas-a11.md).

`python3 gtwind.py control-coordinado --reproducir` comprueba la secuencia común ventilador/carga seca y latido ligado al trabajo completado. Configuración en `data/control-coordinado-q5.json`; firmware candidato Q5, niebla/carga seca/WDI OFF. Recompila Nano y N16R8 con herramientas existentes, sin circuito Q4 implementado. [Guía Q5](../docs/44-control-coordinado-c3-q5.md).

M12/N4 y C3-E1 permanecen vigentes, sin fabricación liberada ni nuevas medidas físicas.

## Prioridad: mejora de aire y trazas A10

La migración adicional de mástiles se aplaza para comparar el efecto antes de consolidar geometría. `python3 gtwind.py mejora-trazas --navegador --reproducir` recalcula ocho propuestas y sensibilidad, conservando M12/N4, E1 y las entregas anteriores. Fuentes `mejora_trazas_a10.py`, `calcular_mejora_trazas_a10.cjs` y `data/mejora-trazas-a10.json`. Las posiciones propuestas todavía requieren medidas y encaje CAD. [Guía A10](../docs/42-mejora-aire-y-trazas-a10.md).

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


## C3-N2: módulo candidato de conexiones desmontables

[Guía](../docs/26-conexiones-desmontables-c3.md) · [Visor](../outputs/c3-conexiones-20261006/visor-conexiones.html). Diez STL para seis conexiones de brida, dos retenedores y tapa. Cinco pares M3; captura axial geométrica, sondas y mantenimiento local en banco. Se conserva contexto M9 con rutas LED; se retiran distribuidor y seis tubos viejos solo del estudio. Anclajes, rutas anchas, ventilación y sellado pendientes; M9 sigue vigente.

```sh
python cad/generar_conexiones_c3.py
python tests/conexiones_c3_test.py
python cad/preparar_conexiones_c3.py
node tests/conexiones_c3_visor_test.cjs
python cad/empaquetar_conexiones_c3.py
python tests/conexiones_c3_reproduccion_test.py
```

Entorno CAD y navegador descritos abajo. Paquete independiente con sus entradas; reproducción temporal tras borrar la salida N2, sin modificar M9.

## C3-N1: reparto de aire sobre rutas M9

[Guía N1](../docs/25-reparto-de-niebla-c3.md) · [Informe](../outputs/c3-reparto-20261006/LEEME.md). Red de resistencias de aire seco: común y cinco ramales con longitudes verificadas M9. Cuatro alternativas, sensibilidad y plan de ensayo vacío. Python estándar; no cambia STL ni simula aerosol. Primer efecto con cinco boquillas juntas.

```sh
python3 cad/analizar_reparto_c3.py
python3 tests/reparto_c3_test.py
```

La regeneración conserva medidas existentes en `registro-reparto.json`; los cálculos se regeneran con huellas de fuente. El paquete M9 conserva su instantánea de entrega anterior a N1.

## Antecedente C3-M9: distribuidor y boquillas

[c3-distribucion.json](../data/c3-distribucion.json) define cinco ramales y alimentación común, conserva cuatro rutas LED R1 y modifica campana, pasos y guías. Diez recorridos nominalmente libres con galga radial de 0,2 mm frente a piezas y entre galgas. 79 piezas, siete muestras, 138 pares; 56 STL M8 idénticos. [Guía M9](../docs/24-distribuidor-y-boquillas-c3.md) · [Visor](../outputs/c3-distribucion-20261006/visor-vitrina.html). Conexiones reales, sellado y arnés completo pendientes.

```sh
python cad/generar_distribucion_c3.py
python tests/distribucion_c3_test.py
python cad/preparar_distribucion_c3.py
node tests/distribucion_c3_visor_test.cjs
python cad/empaquetar_distribucion_c3.py
python tests/distribucion_c3_reproduccion_test.py
python cad/empaquetar_distribucion_c3.py
```

Entorno de `cad/requirements.txt`, Playwright/Chrome para el visor. El paquete incluye M8 de entrada y los catálogos de arranque de módulos compartidos. Reproducción temporal desde ZIP con salida M9 borrada y comparación de geometría e informes byte a byte. Siete aperturas/retiradas locales verificadas en banco; no se valida extracción inicial con enlaces.


## Continuación C3-R1: recorridos sobre M8

[Guía R1](../docs/23-recorridos-cables-y-tubos-c3.md). Recarga los 79 STL M8, verifica fuentes y traza nueve candidatos con arcos tangentes. Cuatro rutas LED nominalmente libres, también con galga radial de 0,2 mm frente a piezas/referencias; cinco candidatos de tubo rechazados. 27 radios estudiados, 18 construibles y nueve rechazados sin reducir radio. Las longitudes excluyen interiores, conectores y bucles; CSV sin cortes definitivos. No modifica M8, firmware ni registros físicos.

```sh
python cad/preparar_recorridos_c3.py
python tests/recorridos_c3_test.py
node tests/recorridos_c3_visor_test.cjs
python cad/empaquetar_recorridos_c3.py
python tests/recorridos_c3_reproduccion_test.py
python cad/empaquetar_recorridos_c3.py
```

Usar entorno CAD y Playwright/Chrome descritos abajo; `GTWIND_NODE_PACKAGES`/`GTWIND_CHROME` para navegador. El ZIP incluye entradas M8 y las fuentes necesarias; reproducción tras eliminar salida R1 extraída, seis archivos idénticos byte a byte. Sin nuevas piezas, dimensiones comerciales confirmadas ni fabricación liberada.

## Antecedente C3-M8: organización bajo el suelo

[Guía M8](../docs/22-organizacion-interior-vitrina-40cm.md). Fuente M7: dos peines de cuatro mazos y uno de cinco tubos, cuerpos/tapas desmontables sujetos al suelo. 79 piezas, siete muestras y 138 pares desde D1. Reservas Ø2,4 en pasos Ø3 y tubos 4/2 en pasos Ø4,6; holgura radial nominal 0,3. Son referencias locales sin funciones/conexiones asignadas ni alivio de tracción validado.

```sh
python cad/generar_organizacion_c3.py
python tests/compacta_test.py --config data/c3-organizacion.json
python tests/organizacion_c3_test.py
python cad/planos_minimal_c3.py --config data/c3-organizacion.json
python cad/planos_organizacion_c3.py
python cad/renderizar_vitrina.py --config data/c3-organizacion.json
node tests/minimal_c3_visor_test.cjs data/c3-organizacion.json
python cad/empaquetar_organizacion_c3.py
python tests/organizacion_c3_reproduccion_test.py
python cad/empaquetar_organizacion_c3.py
```

Conserva 66 piezas M7 byte a byte y las fuentes previas. Cargar apoyos del vidrio antes de instalar peines; retirar el mástil central para acceder al anclaje del peine de tubos. Retirar suelo completo a banco antes de separar peines; abrir sus tapas sólo con el peine fuera del suelo. Reproducción: elimina la salida M8 extraída y contrasta catálogo, 86 STL y GLB. Requiere entorno CAD/Playwright/Chrome descritos abajo. Sin fabricación ni ensayos físicos.

## Antecedente C3-M7: tiras y guías desmontables

[Guía M7](../docs/21-tiras-led-y-guias-desmontables-40cm.md). Fuente M6: cuatro canales con retenedor de bordes, seis suelos con huecos para receptores y cinco guías con tapas. 73 piezas, seis muestras y 126 pares desde D1. Tira nominal 87,5×6×1,8, abertura 86,5×5,2; no valida emisores/temperatura reales. Guías Ø4,3 para tubo Ø4, sin compresión ni retención axial comprobada.

```sh
python cad/generar_retencion_c3.py
python tests/compacta_test.py --config data/c3-retencion.json
python tests/retencion_c3_test.py
python cad/planos_minimal_c3.py --config data/c3-retencion.json
python cad/renderizar_vitrina.py --config data/c3-retencion.json
node tests/minimal_c3_visor_test.cjs data/c3-retencion.json
python cad/empaquetar_retencion_c3.py
python tests/retencion_c3_reproduccion_test.py
python cad/empaquetar_retencion_c3.py
```

El paquete incluye M6/M5/M4/M3/M1/D1. Reproducción: elimina la salida M7 extraída, regenera y contrasta catálogo, 79 STL y GLB. 49 piezas M6 se conservan byte a byte; las fuentes previas no se sobrescriben. Canales y guías se abren en banco. Requiere el entorno CAD y Playwright/Chrome descritos más abajo. Sin impresión, agua/niebla ni fabricación liberada.


## Antecedente C3-M6: caja y depósito

[Guía M6](../docs/20-caja-y-deposito-vitrina-40cm.md). La fuente es M5: seis bases modificadas, caja y tapa con anclajes, bandeja/cuna unidas, columnas y campana atornillada. 64 piezas, cuatro muestras y 113 pares desde D1. El módulo húmedo se desplaza 14 mm hacia el centro. Caja y tapa se deslizan 15 mm antes de subirlas. Fondo de contención sin taladros; vaso real, transductor y sellado sin validar.

```sh
python cad/generar_modulos_c3.py
python tests/compacta_test.py --config data/c3-modulos.json
python tests/modulos_c3_test.py
python cad/planos_minimal_c3.py --config data/c3-modulos.json
python cad/renderizar_vitrina.py --config data/c3-modulos.json
node tests/minimal_c3_visor_test.cjs data/c3-modulos.json
python cad/empaquetar_modulos_c3.py
python tests/modulos_c3_reproduccion_test.py
python cad/empaquetar_modulos_c3.py
```

El paquete incluye entradas M5/M4/M3/M1/D1. La reproducción elimina la salida M6 extraída y contrasta catálogo, 68 STL y GLB byte a byte. Requiere el entorno CAD y Playwright/Chrome descritos más abajo. No mezclar bases M5 con nuevos anclajes M6. Las pruebas nominales no liberan fabricación, cableado ni agua/niebla.


## Antecedente C3-M5: luces, boquillas y servicios

[Guía M5](../docs/19-luces-boquillas-y-pasos-40cm.md). `data/c3-servicios.json` toma M4 como fuente: añade ocho anclajes de canales LED, seis de mástiles y cinco de guías, sin piezas de pies independientes. Cuatro pasos de cables y cinco de tubos atraviesan suelo y puentes correspondientes. 65 STL de montaje, tres muestras y 97 pares nuevos desde D1. Las referencias de paso son tramos locales, no conexiones completas.

```sh
python cad/generar_servicios_c3.py
python tests/compacta_test.py --config data/c3-servicios.json
python tests/servicios_c3_test.py
python cad/planos_minimal_c3.py --config data/c3-servicios.json
python cad/renderizar_vitrina.py --config data/c3-servicios.json
node tests/minimal_c3_visor_test.cjs data/c3-servicios.json
python cad/empaquetar_servicios_c3.py
python tests/servicios_c3_reproduccion_test.py
python cad/empaquetar_servicios_c3.py
```

El paquete incluye geometrías de entrada M4/M3/M1/D1 y fuentes. Requiere el entorno CAD y Playwright/Chrome descritos abajo; la reproducción elimina la salida M5 extraída antes de generar, sin usar su exportación como entrada. El suelo sale con luces, mástiles y extremos montados, tras desconectar enlaces inferiores. No mezclar suelos, puentes con pasos y componentes de servicio M4/M5. Tiras, tubos completos, pasamuros, vidrio y juntas siguen sin ensayos físicos.

## Antecedente C3-M4: extremos y juntas

[Guía M4](../docs/18-extremos-y-juntas-vitrina-40cm.md). `data/c3-extremos.json` toma M3 como fuente, integra los enderezadores en dos plenums delanteros, fija extremos por el reverso del suelo y añade tapas/rejilla atornilladas. Prepara rebajes de juntas y referencias nominales ya comprimidas. 65 STL y dos muestras, 78 pares nuevos desde D1. Paneles M3 conservados; sustituir suelo y extremos juntos.

```sh
python cad/generar_extremos_c3.py
python tests/compacta_test.py --config data/c3-extremos.json
python tests/extremos_c3_test.py
python cad/planos_minimal_c3.py --config data/c3-extremos.json
python cad/renderizar_vitrina.py --config data/c3-extremos.json
node tests/minimal_c3_visor_test.cjs data/c3-extremos.json
python cad/empaquetar_extremos_c3.py
```

El paquete incluye entradas M3/M1/D1 con catálogos y mallas. Se verifica geometría real, asientos, inserción de tuercas, herramienta y desmontaje; no resistencia, compresión, fugas ni manipulación del vidrio. El suelo ahora se retira con los extremos sujetos. Para tapas, retirar primero la junta de su encuentro con la pared. El generador fija cotas de esta revisión; editar el JSON no transforma arbitrariamente toda la geometría.

## Antecedente C3-M3 sin marcos

[Guía de vidrio sin marcos](../docs/17-vitrina-sin-marcos-40cm.md). `data/c3-minimal.json`, usando la geometría inferior M1. Sustituye los seis marcos por seis zócalos a ras de suelo, traslada las luces y propone una cubierta transparente en U. Produce 69 STL de montaje, cupón general y muestra de zócalo; 58 fijaciones nominales, cortes actualizados y visor con elevación de cubierta.

```sh
python cad/generar_minimal_c3.py
python tests/compacta_test.py --config data/c3-minimal.json
python tests/minimal_c3_test.py
python cad/planos_minimal_c3.py
python cad/renderizar_vitrina.py --config data/c3-minimal.json
node tests/minimal_c3_visor_test.cjs
python cad/empaquetar_minimal_c3.py
```

El montaje comprueba vidrio sin postes, zonas laterales despejadas, guía/apoyo, inserción de tuercas y retirada continua de cubierta, suelo y fusibles. La cubierta se apoya por peso, sin retención vertical positiva; uniones y transporte no validados. Sección entre cristales: 225 × 117; los balances A3 de entrada 208 × 110 necesitan adaptación. No mezclar cortes ni suelos anteriores. Usar entorno CAD y Playwright/Chrome indicados abajo.

## Antecedente C3-M2 con marcos

[Guía de marcos y techo](../docs/16-marcos-techo-vitrina-40cm.md). Configuración `data/c3-superior.json`; fuente geométrica: montaje M1 verificado. Exporta 77 STL de montaje, cupón general y cuatro muestras de interfaz externas, 70 fijaciones nominales desde D1 y cortes de panel M2. Los laterales pasan a 349 × 110,5 mm; no mezclar suelos, marcos y paneles M1/M2.

```sh
python cad/generar_superior_c3.py
python tests/compacta_test.py --config data/c3-superior.json
python tests/superior_c3_test.py
python cad/planos_paneles_c3.py
python cad/renderizar_vitrina.py --config data/c3-superior.json
node tests/superior_c3_visor_test.cjs
python cad/empaquetar_superior_c3.py
```

Se comprueban inserción continua de 24 tuercas, 70 accesos/asientos y retirada de techo, laterales, marcos, suelo y bandeja. El paquete incluye M1/D1 como entradas. Extremos, luces, juntas, arnés y ensayos físicos siguen pendientes. El generador M2 fija la geometría de esta revisión; el JSON no lo convierte en paramétrico universal.

## Antecedente de montaje inferior C3-M1

[Guía de montaje](../docs/15-montaje-vitrina-40cm.md). Configuración `data/c3-montaje.json`. Usa las 59 mallas, catálogo y GLB C3-D1 como fuente de entrada, contrastando huellas antes de modificarlas en una salida nueva. Produce 69 piezas del montaje más cupón separado, 46 fijaciones nuevas y un estudio continuo conservador de mantenimiento.

```sh
python cad/generar_montaje_c3.py
python tests/compacta_test.py --config data/c3-montaje.json
python tests/montaje_c3_test.py
python cad/renderizar_vitrina.py --config data/c3-montaje.json
node tests/montaje_c3_visor_test.cjs
python cad/empaquetar_montaje_c3.py
```

Usar el entorno CAD indicado abajo y Playwright/Chrome suministrados para la comprobación del visor. Las herramientas se comprueban después de retirar lo indicado en la guía. No se liberan aún marcos superiores, juntas, arnés ni fabricación. El ZIP incluye la geometría de entrada para reproducir M1; no hace falta regenerar los kits C2.

## Base dimensional C3-D1: largo 400 mm

[Guía compacta](../docs/14-vitrina-40cm.md). Usa `data/c3-vitrina-compacta.json` y su propio generador: no escala C2. La caja/bandeja M1 se trasladan sin cambiar tamaño; sus STL y GLB fuente deben seguir presentes. Se exportan 59 STL de estudio, GLB en metros y paneles de corte. Las fijaciones globales y juntas de carcasa no están cerradas; no es entrega para fabricar.

```sh
python cad/generar_compacta.py
python tests/compacta_test.py
python cad/renderizar_vitrina.py --config data/c3-vitrina-compacta.json
python cad/analizar_aerodinamica.py --config data/aerodinamica-c3.json
node tests/compacta_visor_test.cjs
python cad/empaquetar_compacta.py
```

Requiere el entorno CAD existente (`/tmp/gtwind-cad-env/bin/python` en esta sesión) y, para la aceptación del visor, Playwright/Chrome suministrados; admite `GTWIND_NODE_PACKAGES` y `GTWIND_CHROME`. Los siete pasos de aire se sondean localmente; no constituyen CFD ni una prueba completa de continuidad/estanqueidad. C2/E6/M1 y A1 permanecen históricos; el firmware seco no cambia.

## Simulación y cuaderno de pruebas A8-C3

[Simulador](../outputs/simulacion-humo-a8-20261005/simulador-humo.html) · [Guía](../docs/aerodinamica/README.md). `preparar_simulacion_proyecto.py` registra cámara, reserva y cinco puntas desde M6/catálogo/secciones; conserva huellas y referencias A7 para importar registros M5. `proyecto_humo*.js` prepara condiciones y fichas; `cuaderno_humo.js` valida/importa/exporta medidas y compara velocidades; `cuaderno_humo_ui.js` guarda repeticiones localmente y prepara cálculos con medidas enlazadas. Cálculo y firmware conservados.

```sh
python3 cad/preparar_simulacion_proyecto.py --revision A8-C3
python3 cad/generar_simulacion_humo.py
python3 tests/humo_cuaderno_test.py
node tests/humo_cuaderno_test.cjs
node tests/humo_cuaderno_visor_test.cjs
GTWIND_TEST_OUTPUT="$PWD/outputs/simulacion-humo-a8-20261005" node tests/humo_visor_test.cjs
GTWIND_TEST_OUTPUT="$PWD/outputs/simulacion-humo-a8-20261005" node tests/humo_biblioteca_test.cjs
```

Python estándar; navegador Playwright/Chrome (`GTWIND_NODE_PACKAGES`, `GTWIND_CHROME`). Salida `outputs/simulacion-humo-a8-20261005`; configuración `data/simulacion-humo-a8.json`. Fuente cambiada exige rehacer enlace. CSV físico existente nunca se sobrescribe; la matriz/configuración sí se regeneran. Cuaderno local se comparte por exportación, no escribe archivos del proyecto. Preparación por defecto A8; para A7 usar `--revision A7-C3`. [A7 histórico](../docs/aerodinamica/historico-a7-c3.md).

## Aerodinámica histórica A3-C3: boquilla orientable y comparativas

[Calculador vigente](../outputs/aerodinamica-a3-20261004/calculador-aerodinamica.html) · [Guía A3](../docs/aerodinamica/historico-a3-c3.md). `python3 cad/analizar_aerodinamica.py --config data/aerodinamica-a3.json` usa Python estándar y genera 43 condiciones (27 de U/giro/V, siete posiciones y nueve orientaciones). Incluye eje contra caja orientada y paredes, velocidad vectorial y comparación local de fichas. No realiza CFD ni modifica STL o control eléctrico. Conserva registros existentes; no regenera entregas históricas sin indicarlo.

`python3 tests/aerodinamica_test.py` verifica balances, entradas, intersección de rayos, giro y conservación del registro. Para probar esta salida con Playwright/Chrome existentes:

```sh
GTWIND_AERO_OUTPUT="$PWD/outputs/aerodinamica-a3-20261004" node tests/aerodinamica_visor_test.cjs
```

`GTWIND_NODE_PACKAGES` puede indicar una carpeta `node_modules` suministrada y `GTWIND_CHROME` un ejecutable Chrome existente. La prueba comprueba paridad con Python en las 43 condiciones, medidas, persistencia, recuperación/descarga de fichas y pantallas de 360–1440 px. Escribe `verificacion-visor.json` y dos capturas. No instala paquetes ni navegadores.

El comando sin `--config` conserva A1/C2 como salida por defecto para compatibilidad. `data/aerodinamica-c3.json` reproduce A2/C3. La configuración activa y las comparativas se guardan por revisión en el navegador; la descarga no reescribe los datos maestros.

## Placa, arnés y tres alternativas C2-D2: C2-E6

`python cad/preparar_placa_arnes_c2.py` genera 64 partidas, redes, anteproyecto KiCad 85×30 mm con 42 componentes/138 pads, análisis DC y arnés. Comprueba colocación/pads, ejecuta pruebas E6/E5/E1 y compila E6 para Uno. Requiere las ocho huellas oficiales fijadas y sus fuentes descargadas en la salida. No hay pistas, esquema nativo, ERC/DRC ni Gerber. [Guía E6](../docs/12-placa-arnes-y-fallos-c2.md).

Después, con el entorno CAD de `requirements.txt`, ejecutar `python cad/verificar_espacio_e6.py`. Compara 54 envolventes y tubos rectos de cuatro recorridos contra mallas D1. Exporta tres STL alternativos, montaje GLB, visor y PNG. No sobrescribe D1; las modificaciones son dos pasos de suelo y salida lateral seca ampliada. Excluye curvas físicas, sujeciones y dimensiones comerciales no verificadas.

Para empaquetar después de ambos pasos: `python -c "import sys; sys.path.insert(0, 'cad'); from preparar_placa_arnes_c2 import package; package()"`. El registro físico existente se conserva.

## Supervisión y tacómetro C2-E5

`python cad/preparar_supervision_c2.py` genera 62 partidas, redes completas, márgenes DC, 48 estados estáticos y kit complementario. Ejecuta pruebas C++ E5/E1/C1 y compila E5 para Uno cuando encuentra Arduino CLI, conservando el firmware E1, las entregas anteriores y 72 STL. [Guía C2-E5](../docs/11-supervision-y-tacometro-c2.md).

Requiere cuatro fichas y su manifiesto en `outputs/c2-supervision-20261003/fuentes`, el SVG y las guías entregadas. Usa Python estándar y compilador C++; no toca hardware ni produce PCB/Gerber. Conserva el registro de ensayos existente. Cambiar decisiones exige editar el generador antes de regenerar el JSON.

## Antecedente de interfaz y protección C2-E4

`python cad/preparar_interfaz_c2.py` genera 41 partidas, redes de protección 5 V/PWM, 54 escenarios de caída y 12 estados estáticos de alimentación. Contrasta las ecuaciones de límite con una fila publicada de TI y verifica conservación de fuentes, firmware, presupuesto y 72 STL. Usa Python estándar, sin acceso a hardware. [Guía C2-E4](../docs/10-interfaz-y-proteccion-c2.md).

Requiere las tres fichas descargadas en `outputs/c2-interfaz-20261003/fuentes` y el esquema SVG entregado allí; no las descarga ni redibuja automáticamente. Produce datos, informe y ZIP, conservando el registro de ensayos si existe. Sin SPICE, PCB, Gerber ni encaje completo de arnés. No cambia C2-E3 ni la hoja histórica C2-E2.

## Alimentación candidata C2-E3

`python cad/preparar_alimentacion_c2.py` genera la lista de 34 partidas, conexiones, 18 balances eléctricos, pérdidas frías de fusibles y un estudio de envolventes 2D. Ver [guía C2-E3](../docs/09-alimentacion-y-protecciones-c2.md). Usa Python estándar; no toca hardware, firmware, STL o la hoja histórica C2-E2. Genera un complemento ZIP y conserva cualquier registro de pruebas físicas ya existente. Las posiciones del estudio no modifican el CAD ni incluyen recorrido de cables, bornes o mantenimiento.

## Aprovisionamiento digital C2-E2

Ver [guía C2-E2](../docs/08-aprovisionamiento-y-cableado-c2.md). `generar_aprovisionamiento_c2.mjs` genera datos y la hoja editable con el entorno de hojas de cálculo de Codex (`@oai/artifact-tool`); requiere que `cad/node_modules` resuelva las dependencias proporcionadas por ese entorno mediante un enlace temporal. No instalar dependencias en el proyecto para reproducir esta entrega.

Después, `python cad/verificar_aprovisionamiento_c2.py` comprueba redes/pines, precios pendientes y fuentes anteriores; calcula 24 escenarios de tramos en serie y genera el complemento ZIP. No modifica las mallas C2-D1 ni el firmware C2-E1. Su salida se guarda en la carpeta de este chat, dentro de `outputs`. El JSON y el presupuesto no se sincronizan automáticamente con ediciones manuales posteriores.

## Desarrollo digital C2-E1

Complemento de electrónica, control y transporte, sin cambios en las 72 mallas C2-D1. Ver [guía C2-E1](../docs/07-desarrollo-digital-c2.md). Para regenerar escenarios y verificar software/entrega:

```sh
python cad/analizar_transporte_c2.py
python cad/verificar_desarrollo_c2.py
```

El segundo comando compila y ejecuta pruebas en el ordenador y compila para Uno si encuentra Arduino CLI; nunca carga una placa. Genera BOM legible, registro inicial si no existe, informe y ZIP complementario. Conserva resultados futuros del registro y los ZIP anteriores. Requiere compilador C++ y Python estándar; el análisis de tubos no usa las dependencias de CAD ni constituye CFD.

## Histórico C2-D1: vitrina completa

Ver [primera fabricación completa](../docs/06-vitrina-completa-digital.md). Configuración `data/c2-vitrina-digital.json`; salida `outputs/c2-vitrina-completa-20261003/`. Son 72 STL y 111 piezas, con marcos y conductos completos; ventanas comerciales cortadas según DXF. El código requiere el entorno de `requirements.txt`.

```sh
python cad/generar_vitrina.py
python tests/vitrina_digital_test.py
python cad/renderizar_vitrina.py
python cad/preparar_fabricacion_vitrina.py
python cad/empaquetar_vitrina.py
```

Los STL se entregan orientados en mm; GLB en metros. El visor HTML usa WebGL y contiene su geometría, sin servicios externos. El renderizador estático usa Arial de macOS. `catalogo.json` conserva cantidades, posiciones y huellas por pieza. Antes de regenerar una revisión que cambie nombres, limpiar los artefactos de esa salida para evitar STL obsoletos; no borrar las entregas C1.

Las dimensiones principales están fijadas en esta revisión: cambiarlas exige revisar interfaces. Las pruebas cubren sólidos, encajes y pasos de vástago concretos, no todas las cabezas ni rigidez. No hay G-code, CFD o pruebas físicas. La capota del recipiente y el montaje del transductor siguen siendo adaptables y pendientes de completar con la referencia comercial real.

## Histórico: soporte C1-E1b

La revisión del soporte independiente es **C1-E1b**. Ver [guía de impresión y montaje](../docs/05-impresion-montaje-c1.md): incorpora retención transversal M3 del mástil y probeta de encaje. Configuración `data/c1-huracan-e1b.json`; salida `outputs/c1-impresion-20261003/3d/`. Usar su base y mástil juntos. Se conserva como alternativa de ensayo; el primer conjunto previsto ahora es C2-D1.

```sh
python cad/generar_soporte.py --config data/c1-huracan-e1b.json
python cad/renderizar_soporte.py --config data/c1-huracan-e1b.json
python tests/soporte_revision_test.py
```

Los STL usan milímetros. El GLB C1-E1b usa metros según glTF e incluye referencias lisas de tornillos y tubo; no usarlas para imprimir. El renderizador usa Pillow y la fuente Arial instalada en macOS; fuera de macOS hay que adaptar la ruta de la fuente. Impresión y rigidez pendientes de verificar.

## Revisión anterior C1-E1

Soporte ajustable de una boquilla para transporte y localización inicial. Ver [plan de ensayo](../docs/04-preparacion-ensayo-c1.md) antes de imprimir o montar.

## Archivos

- Configuración: `data/c1-huracan.json`, unidades mm.
- Generador: `cad/generar_soporte.py`.
- Entrega: `outputs/c1-ensayo-20261003/3d/`, cuatro STL en orientación de impresión, GLB ensamblado y verificación JSON.

## Regeneración

Para el distribuidor paramétrico integrado P5: `python3 gtwind.py distribuidor-parametrico --navegador --reproducir`. Reúne 16 sólidos analíticos y 81 mallas M12 conservadas; comprueba seis puertos, 18 servicios y mantenimiento local. Python + JSON son la fuente editable; STEP contiene sólo los 16 sólidos reconstruidos. [Guía P5](../docs/40-distribuidor-parametrico-c3-p5.md). M12/E1 siguen vigentes, niebla OFF.

Para el conjunto paramétrico candidato P4: `python3 gtwind.py conjunto-parametrico --navegador --reproducir`, con `.venv-cad` y el archivo de dependencias fijadas del piloto. Reúne seis sólidos P1/P2, conserva 91 mallas M12 y comprueba coexistencia, rutas y mantenimiento. [Guía P4](../docs/39-conjunto-parametrico-c3-p4.md). STEP de seis piezas y GLB completo; no sustituye M12/E1.

Para el estudio actual de cinco fuentes M12: `python3 gtwind.py simulacion-m12 --navegador --reproducir`. `simulacion_m12_a9.py` registra geometría/caudales y `flujo3d_a9.js` extiende el solver histórico sin editar A8. No genera CAD ni sustituye M12. [Guía A9](../docs/38-flujo-m12-cinco-boquillas-a9.md).

Crear un entorno Python separado e instalar `cad/requirements.txt`. Ejecutar desde cualquier carpeta:

```sh
python cad/generar_soporte.py
```

Los parámetros de holgura, taladro y tubo permiten ajustar las interfaces. Las posiciones de encajes y la sección del mástil pertenecen a esta revisión; cambiar dimensiones globales exige revisar el generador, que comprueba los tamaños de acoplamiento. No es un generador universal de vitrinas ni un modelo completo de C1.

Empezar por `calibracion.stl`, verificar el tubo y la tornillería y después imprimir base, mástil tumbado y carro. El soporte necesita retención externa del mástil y tubo; no tiene cierres ni racores integrados. El generador requiere Trimesh, Manifold y NetworkX, instalados solo en un entorno de trabajo separado. El informe verifica geometría, no la impresión ni el flujo.

## Caja y bandeja C2-M1

`generar_sujeciones_c2.py` usa la caja alternativa E6 en la transformación D1 y genera una caja con apoyos/ojales, bandeja desmontable y cupón, sin sobrescribir fuentes anteriores. Ejecutar con el entorno CAD:

```sh
python cad/generar_sujeciones_c2.py
```

Verifica los 72 STL D1 y fuentes E6, intersecciones con 54 envolventes, herrajes nominales, rutas, herramienta y barrido continuo +Z de 75 mm. Produce STL en mm, GLB en metros, visor sin servicios externos y una vista PNG. El ZIP se crea después de completar documentación mediante `package()` del mismo módulo. Requiere las salidas D1/E6 para regenerar. No valida rigidez, correas, ramas internas ni sellado; circuito E6 sin cambios. [Guía M1](../docs/13-caja-desmontable-c2.md).

## Diagnóstico A12-C3

Generación del dominio, casos nativos y controles del diagnóstico CFD A12. [Guía A12](../docs/45-circuito-aire-a12.md). La aprobación depende del registro de comprobaciones actual; M12/N4 y E1 siguen vigentes, fabricación sin liberar y niebla OFF.

## Revisión candidata A13-C3

`revision_circuito_a13.py` construye las variantes de paso sobre el dominio de A12, prepara y calcula sus casos con caudal impuesto en la descarga y compara presión y reparto; `visor_revision_a13.html` es la plantilla del comparador local. [Guía A13](../docs/47-revision-circuito-aire-a13.md). Vale lo que diga el registro de comprobaciones actual; M12/N4 y E1 siguen vigentes, sin diseño seleccionado, fabricación sin liberar y niebla OFF.
