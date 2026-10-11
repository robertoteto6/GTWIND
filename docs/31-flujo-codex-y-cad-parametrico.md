# Flujo Codex y piloto CAD C3-P1

7 de octubre de 2026. Referencia mecánica M12/N4, electrónica C3-E1.

El proyecto empieza una migración gradual a sólidos paramétricos. C3-P1 reconstruye las cinco boquillas con CadQuery y prepara un STEP y STL por variante, un GLB de piezas superpuestas para inspección, un visor sin red, un CSV y un cálculo de aire seco. No sustituye piezas de M12 ni constituye un montaje completo validado.

## Una configuración para CAD y cálculo

`data/proyecto-activo.json` identifica referencias y huellas de entrada. `data/cad-parametrico.json` gobierna el piloto. `colas_mm: null` hereda los cinco interiores de M12; para estudiar una variante, introducir cinco valores positivos de hasta 3,2 mm, orden T1–T5. Se propagan al sólido y a la resistencia de la misma rama. Los demás parámetros describen el exterior nominal heredado; cambiarlos requiere otro estudio de encaje y no está incluido en P1.

Las cotas exteriores se guardan una sola vez en `data/boquilla-m12-referencia.json`, con huella en el índice activo. La configuración libre contiene diámetros y precisión de exportación; no admite cambiar accidentalmente cotas exteriores sin revisar la referencia.

Los diámetros del catálogo M12 se contrastan con su configuración. El codo y las longitudes nominales se conservan; el codo se reconstruye con arco circular exacto en lugar de anillos triangulados. CAD y STL en mm, GLB en m; red hidráulica en SI. STEP no guarda el historial paramétrico: conservar código y configuración.

El simulador A8 sigue ligado a M6 y figura como exploratorio histórico. El flujo P1 recalcula el modelo de aire seco N4 sobre rutas conservadas M12; no actualiza ni presenta A8 como simulación del montaje vigente. Las pérdidas son sintéticas; presión real y aerosol no medidos.

## Preparación y uso

Desde la raíz del proyecto, crear un entorno independiente e instalar versiones fijadas:

```sh
python3 -m venv .venv-cad
.venv-cad/bin/python -m pip install -r cad/requirements-piloto.lock.txt
python3 gtwind.py estado
python3 gtwind.py piloto
```

Python 3.14 y macOS ARM64 comprobados en este equipo. En otras plataformas puede ser necesario resolver ruedas compatibles; la lista de requisitos principales está en `cad/requirements-piloto.txt`. El lanzador encuentra el entorno local sin activación. Las dependencias globales y `cad/requirements.txt` histórico no se modifican.

El flujo genera sólidos y red, recarga STEP/STL, comprueba pasos, compara con M12, prueba propagación de un diámetro, prepara el visor y empaqueta fuentes y entradas suficientes. Falla antes de generar si una referencia tiene otra huella. Un fallo de comprobación impide crear el ZIP y se registra como fallido; un informe anterior no sirve como aprobación.

Comprobación de navegador con Playwright y Chrome disponibles:

```sh
python3 gtwind.py piloto --navegador
```

Admite `GTWIND_NODE`, `GTWIND_NODE_PACKAGES` (carpeta node_modules) y `GTWIND_CHROME`. No instala navegadores. Sin `--navegador`, el informe marca expresamente la interfaz como no comprobada.

Para comprobar además que la entrega se reproduce en una carpeta vacía, usar `python3 gtwind.py piloto --navegador --reproducir`. Se valida el manifiesto, se comparan volúmenes STEP y el cálculo, se conserva un registro temporal con cero y se comprueba que una fuente alterada se rechaza sin sobrescribir salidas. Cada ejecución conserva el ZIP anterior con su SHA-256 en `outputs/historico/` y elimina informes anteriores de este piloto antes de generar; no conserva aprobaciones antiguas para parámetros nuevos.

`python3 gtwind.py verificar-m12` ejecuta la comprobación de reconstrucción existente desde el ZIP M12 en una carpeta temporal; actualiza su informe de reconstrucción, pero no cambia piezas ni registros físicos.

## Qué se comprueba y qué falta

- Cinco STEP válidos de un sólido cada uno y STL cerrados, con volumen concordante dentro de 0,5 %.
- Paso continuo mediante una sonda con 0,08 mm de margen radial; una sonda mayor detecta la pared de cada cola.
- Envolvente exterior dentro de 0,025 mm respecto a la malla M12. La diferencia simétrica de volumen se mide; para interiores iguales se admite hasta 2,5 %, como umbral digital de comparación, no tolerancia de fabricación.
- Conservación de referencias y registros con nombre `registro` en JSON/CSV bajo `outputs/`.
- Regeneración y prueba de variantes sin escribir medidas ficticias en las entregas.

Faltan encaje en el montaje completo de las boquillas, juntas, flexión, fabricación, diámetro impreso, presión instalada y niebla. P1 conserva fabricación no liberada y no habilita firmware. El siguiente incremento se desarrolla como [C3-P2, campana paramétrica](32-campana-parametrica-c3-p2.md): comprueba las interfaces nominales de esa pieza sin integrar P1 ni sustituir M12.

### Resultado de esta entrega

Las cinco variantes pasan las comprobaciones. Diferencia simétrica con M12: T1 1,20 %, T2 1,23 %, T3 1,25 %, T4 1,29 %, T5 1,42 %. La red de aire seco reproduce los tres escenarios originales N4; K2 requiere 6,613758523 Pa supuestos. No representa presión medida ni predice niebla visible.

El visor pasa las cuatro vistas y las cinco selecciones en pantallas de 320, 390, 768 y 1360 px, sin errores ni solicitudes de red. Se conservan catorce archivos de registro del proyecto. La reconstrucción desde ZIP reproduce volúmenes de sólidos y cálculos; rechaza una fuente alterada sin modificar salidas. M12 también pasa su comprobación existente de reconstrucción, con 108 archivos idénticos. Los informes detallados están en la carpeta de salida correspondiente.

## Entrega e historial

`outputs/cad-parametrico-p1-20261007/` contiene modelos, vista, cálculo, comprobaciones y `cad-parametrico-p1.zip`. Su manifiesto registra huellas de fuentes y archivos. El ZIP incluye las entradas históricas que este piloto consume; puede extraerse en una carpeta vacía y ejecutar el mismo flujo con el entorno CAD. No contiene el archivo de todos los montajes antiguos ni cambia M12.

Git en la raíz registra código, configuraciones, documentación y pruebas. Es el único repositorio del proyecto y su remoto es `github.com/robertoteto6/GTWIND`, privado; la subcarpeta `GTWIND/` con un repositorio anidado se retiró el 11 de octubre de 2026, con su único commit ya incluido en este historial. Desde ese mismo día `outputs/` también se versiona, reducido a las entregas vigentes y a las entradas fijadas por huella: **un clon basta para comprobar referencias y regenerar los candidatos**, no para reconstruir revisiones anteriores a M12, cuyas entregas se retiraron. Quedan fuera de Git los ZIP y visores pesados que cada acción regenera, las mallas y campos CFD y `outputs/historico/`; el detalle está en [versiones y nomenclatura](00-versiones-y-nomenclatura.md#qué-contiene-outputs). Los ZIP de M12, N3 y E1 sí se versionan porque sus pruebas de reconstrucción parten de ellos.

Las decisiones persistentes de trabajo se guardan en `AGENTS.md`. Cada cambio debe relacionar revisión, parámetros, archivos generados y evidencia de comprobación.
