# GTWIND: reglas de trabajo

## Objetivo y decisiones del usuario
- Desarrollar el proyecto digital con Codex, manteniendo fuentes editables y resultados reproducibles.
- Vitrina para Lamborghini Huracán Performante a escala **1:18**. Exterior de referencia 400 × 240 × 210 mm, base negra, vidrio sin marcos superiores y boquillas simultáneas: cinco en M12.
- Prioridad del usuario (12-oct-2026): que el efecto de niebla sobre el coche sea el mejor visualmente. Para ello se pueden rediseñar mástiles, conductos o lo necesario y añadir boquillas, siempre que no aumente el exterior de la vitrina.
- Electrónica (decisión del usuario, 13-oct-2026): se construye con módulos comerciales, sin placa propia y **sin soldar**; la monta el usuario solo, comprando en AliExpress o tiendas parecidas. El candidato es C3-Q8 (`python gtwind.py electronica-modular`). No proponer piezas que obliguen a soldar ni placas a medida salvo que el usuario lo pida.
- Presupuesto de pruebas flexible. No realizar compras ni habilitar niebla por deducción.

## Referencia y continuidad
- Consultar `data/proyecto-activo.json` y `docs/00-versiones-y-nomenclatura.md` al empezar.
- M12/N4 y C3-E1 son las referencias vigentes. El piloto P1 de CadQuery es un candidato independiente; no sustituye piezas del montaje.
- C3-Q8 es el camino de construcción de la electrónica y sigue siendo un candidato: E1 no se sustituye hasta que Q8 tenga alojamiento en M12 y comprobaciones propias. C3-P11 plantea ese alojamiento con medidas de módulos supuestas y fija las medidas máximas de la lista de compra, también las de pulsador, potenciómetro y jack, que van en los taladros que M12 ya tiene en el frente de la base: fija por huella la configuración y las fichas de Q8, así que al cambiarlas hay que actualizar esas huellas y repetir `alojamiento-modular`. C3-P12 traza el arnés de Q8 sobre la bandeja de P11 y fija la longitud mínima de los latiguillos que pide la lista de compra: al cambiar Q8, P11 o la posición supuesta de las bornas, repetir también `arnes-modular`. Módulos, cableado y pines de Q8 se cambian en `data/electronica-modular-q8.json`; los documentos de `outputs/` se regeneran, no se editan. La rama del atomizador no se instala y las lecturas del usuario van a un registro nuevo, nunca a la configuración. Q3–Q7 se conservan sin ser el camino de construcción.
- C3-P13 corrige, con parches a copias de las configuraciones de P8–P10, los defectos de M12 que esos candidatos declararon (decisión del usuario, 14-oct-2026). Es un candidato: las correcciones se llevan a la próxima revisión mecánica, no sustituyen M12. Al cambiar P8, P9 o P10 hay que actualizar las huellas de `data/correcciones-estructurales-p13.json` y repetir `correcciones-estructurales`. El defecto del registro de `tapa_control` se conserva en M12; C3-P14 propone corregirlo al migrar la caja seca.
- Continuación solicitada por el usuario (14-oct-2026): mejorar caja y electrónica sin cambiar el camino modular. C3-P14 diseña caja seca, tapa y registro paramétricos para Q8, con refuerzos y recálculo de P11/P12. Es candidato: no sustituye M12 ni integra aún P13/E1S1. Fija por huella P11, P12, Q8, fichas, generadores y mallas M12; tras cambiar entradas, revisar las huellas de `data/caja-modular-p14.json` y repetir `caja-modular`.
- Salidas de humo (decisión del usuario, 15-oct-2026): se desarrolla la variante CELDA de A14, agujas dentro de las celdas del panal sin soportes en la cámara. C3-P15 diseña la entrada de E1S1 con tres cartuchos extraíbles y cinco agujas; es candidato y no sustituye M12. Fija por huella P9, A13, A14, N4 y el GLB de M12: al cambiarlos, actualizar `data/entrada-celdas-p15.json` y repetir `entrada-celdas`. La salida S1 sigue sin diseñar.
- El usuario eligió el circuito de aire E1S1 de A13 como base a desarrollar (11-oct-2026). Sigue siendo un candidato: M12 no se sustituye hasta que exista una revisión de montaje con piezas, encaje y comprobaciones propias.
- Coche de los estudios de aire nuevos (decisión del usuario, 12-oct-2026, tras A15): la carrocería que `cad/carroceria_huracan_malla.py` reconstruye de `Miniatura-Geometria/huracan/huracan.obj`. Es una malla de terceros escalada al largo publicado, no una medición: la miniatura sigue sin medir. A12–A14 conservan el coche supuesto de A6.
- A8 conserva M6. No presentar sus trayectorias como resultados del montaje M12 ni cambiar su etiqueta sin recalcular su geometría y comprobarla.
- `outputs/` guarda sólo lo vigente: las referencias M12/N4 y E1/M11, los estudios registrados en `data/proyecto-activo.json` y las entradas de entregas anteriores fijadas por huella. Por decisión del usuario (11-oct-2026) las entregas superadas no se conservan en disco ni en GitHub; su historial son las fuentes en Git.
- No mover ni reescribir lo que queda en `outputs/`: también son entradas de revisiones posteriores. De las revisiones anteriores a M12 quedan las guías y las fuentes fijadas por huella, que sin sus entregas no son ejecutables; el resto se retiró y está en el historial de Git (commit `a2ebf9d`).

## Parámetros, formatos y unidades
- Para el piloto, resolver parámetros mediante `cad/proyecto.py`. Los diámetros se heredan de M12 salvo modificación explícita en `data/cad-parametrico.json`; CAD y cálculo deben usar la misma lista ordenada T1–T5.
- La fuente editable es Python + JSON. STEP intercambia sólidos; STL/GLB son exportaciones, no sustitutos del historial paramétrico.
- CAD/STL en mm; GLB en m; cálculo de red en SI. Convertir unidades explícitamente en los límites.
- Distinguir datos medidos, nominales de fabricante, supuestos y resultados calculados. `null` significa desconocido; no reemplazarlo por cero.

## Comprobaciones
- Ejecutar `python gtwind.py estado` (o `resumen`, en tabla) para revisar referencias y `python gtwind.py piloto` con el entorno CAD para generar, recalcular, comprobar y empaquetar el candidato.
- No confundir comprobación de sólidos, huecos o ERC/DRC con validación física. Mantener fabricación no liberada y niebla OFF hasta evidencia y autorización específicas.
- Para CAD comprobar sólidos, STEP recargado, dimensiones, pasos interiores, paridad de exportaciones y diferencias respecto a la referencia. Si cambia el montaje, añadir comprobaciones de encaje y mantenimiento pertinentes.
- Preservar todos los registros de ensayos existentes. Nunca introducir lecturas ficticias en las entregas; los datos de prueba pertenecen a carpetas temporales.
- Una comprobación fallida debe detener la entrega y producir un resultado fallido; no usar un informe antiguo como prueba del cambio actual.

## Documentación
- `README.md` es la entrada del proyecto: estado, cómo construir y mapa del repositorio. No lleva el detalle de cada estudio ni la historia.
- Al registrar un estudio o candidato: su guía `docs/NN-…`, una fila en `docs/README.md`, su párrafo en `docs/00-versiones-y-nomenclatura.md` y su sección en `cad/README.md` y `data/README.md`. La tabla de estado del `README.md` sólo cambia si cambia lo vigente o el camino de construcción.
- Las decisiones del usuario se anotan aquí y, con su fecha, en `docs/historia-del-proyecto.md`.
- Las guías anteriores a M11 son historia: no se corrigen sus enlaces a entregas retiradas.

## Entorno e historial
- Instalar dependencias en `.venv-cad`, usando `cad/requirements-piloto.lock.txt`. No modificar Python global.
- Un único repositorio Git en la raíz, con `origin` en GitHub (privado). Commits en `main`; ver la guía de flujo.
- `outputs/` se versiona para que un clon baste. `.gitignore` deja fuera lo que cada acción regenera (ZIP y visores pesados de los estudios, mallas y campos CFD) y `outputs/historico/`, copia local de paquetes anteriores que se puede vaciar. No añadir archivos de más de 50 MB.
- No subir archivos, publicar ni contactar a terceros sin instrucciones del usuario.
