# GTWIND — Vitrina a escala 1:18 con visualización del aire

Una vitrina de sobremesa con un coche deportivo **a escala 1:18** dentro y trazas de niebla que dejan ver cómo pasa el aire real alrededor de su carrocería. Se pulsa un botón en la base, el aire recorre la cámara durante medio minuto y las trazas dibujan su camino sobre el coche. Es primero un prototipo personal, con la posibilidad de convertirlo después en producto. GTWIND es el nombre provisional.

> **Estado, 15 de octubre de 2026.** El proyecto es todavía un diseño digital: no se ha comprado, impreso, montado ni programado nada. La fabricación no está liberada y la niebla está deshabilitada en todos los programas.

## Estado de un vistazo

| Parte | Qué rige hoy | Guía |
| --- | --- | --- |
| Vitrina y mecánica | **C3-M12 / N4**, referencia vigente: 400 × 240 × 210 mm, base negra, vidrio sin marcos, cinco boquillas simultáneas, 97 piezas impresas | [30](docs/30-entrada-aire-y-boquillas-c3.md) |
| Electrónica de referencia | **C3-E1**: Arduino Nano ESP32 y placa propia | [28](docs/28-electronica-compacta-c3.md) |
| Electrónica que se va a construir | **C3-Q8**, candidato elegido por el usuario: módulos comerciales, sin placa propia y sin soldar | [55](docs/55-electronica-modular-c3-q8.md) |
| Dónde va esa electrónica | **C3-P11**, candidato: bandeja de dos niveles en la caja seca y mandos en el frente de la base; fija la medida máxima de cada módulo y de cada mando. **C3-P12** traza en ella cada cable y fija cuánto deben medir | [56](docs/56-alojamiento-modular-c3-p11.md) · [57](docs/57-arnes-modular-c3-p12.md) |
| Circuito de aire | **E1S1** de A13, elegido para desarrollar: entrada frontal directa y salida a todo el ancho. A14 sitúa las salidas de humo como agujas en el panal; A15 usa la carrocería real. **C3-P15**, candidato: piezas de la entrada con las agujas; la salida sigue sin piezas | [47](docs/47-revision-circuito-aire-a13.md) · [52](docs/52-peine-de-trazas-a14.md) · [53](docs/53-coche-real-a15.md) · [60](docs/60-entrada-celdas-c3-p15.md) |
| CAD paramétrico | P1–P10: 75 de las 97 piezas de M12 reconstruidas como sólidos, con los defectos de M12 que han aparecido declarados | [51](docs/51-estructura-parametrica-c3-p10.md) |
| Miniatura | Lamborghini Huracán Performante 1:18, referencia Maisto 31391; sin medir | [03](docs/03-base-coches-1-18.md) |

Un **candidato** no sustituye a la referencia hasta tener piezas, encaje y comprobaciones propias. Todos los estudios y candidatos, con su entrega y la acción que los regenera, están en el [índice de guías](docs/README.md).

La [caja modular paramétrica C3-P14](docs/59-caja-modular-c3-p14.md) desarrolla el alojamiento de Q8 y corrige el registro de la tapa como candidato; su entrega se regenera con `python3 gtwind.py caja-modular --reproducir`.

## Si vas a construirlo

Lo que hoy se puede empezar es la electrónica, en la mesa y sin soldar:

1. **[Lista de compra](outputs/electronica-modular-q8-20261013/lista-compra.md):** quince piezas con su texto de búsqueda, los requisitos para elegir cada anuncio, la medida máxima que puede tener cada módulo y cada mando del frente y cuánto cable deben traer las piezas que lo traen. No tiene precios.
2. **[Conexiones](outputs/electronica-modular-q8-20261013/conexiones.md)** y **[esquema de cableado](outputs/electronica-modular-q8-20261013/esquema-cableado.svg):** los 49 cables, uno por fila, ordenados por etapas de montaje.
3. **[Puesta en marcha](outputs/electronica-modular-q8-20261013/puesta-en-marcha.md):** qué medir con el multímetro en cada etapa antes de seguir y cómo cargar el programa.
4. **[Plano del alojamiento](outputs/alojamiento-modular-p11-20261014/plano-alojamiento.svg):** en qué nivel de la bandeja va cada módulo y cada empalme, y dónde quedan pulsador, potenciómetro y jack.
5. **[Lista de cortes](outputs/arnes-modular-p12-20261014/lista-cortes.md)** y **[plano de recorridos](outputs/arnes-modular-p12-20261014/plano-recorridos.svg):** a qué medida se corta cada cable, cómo se orienta cada módulo y por dónde pasa cada cable.

La rama del atomizador no se instala hasta que la niebla esté autorizada. La vitrina en sí —piezas impresas, vidrio, circuito de aire y módulo húmedo— sigue sin liberar para fabricar.

## Lo que está definido

| Aspecto | Decisión |
| --- | --- |
| Escala | **1:18, fija para todo el proyecto.** Cada vitrina se ajusta a un coche concreto. |
| Coche | **Lamborghini Huracán Performante**; referencia de trabajo Maisto 31391, pendiente de medir. |
| Tamaño | **400 × 240 × 210 mm** de exterior, que no debe aumentar. Cámara entre cristales de 34,9 × 22,5 × 11,7 cm. |
| Apariencia | Minimalista: base negra y cubierta de vidrio en U, sin postes, marcos ni bridas superiores. Luz baja. |
| Efecto | Flujo de aire real alrededor del coche, visible con trazas de niebla. **Que el efecto sobre el coche sea el mejor visualmente es la prioridad**: se admite rediseñar mástiles y conductos y añadir boquillas. |
| Activación | Un botón en la base. Ciclo de 30 s: 3 de arranque, 20 de efecto y 7 de despejado. |
| Trazas | Primer efecto con las cinco boquillas a la vez. |
| Electrónica | La monta el usuario solo, con módulos comerciales y sin soldar, comprando en AliExpress o tiendas parecidas. |
| Presupuesto | Flexible en la fase de pruebas; se optimizará pensando en una posible producción. |

Las decisiones del usuario, con su fecha, están en la [historia del proyecto](docs/historia-del-proyecto.md#decisiones-registradas); las que rigen el trabajo, en [AGENTS.md](AGENTS.md).

## Qué falta

**De quien lo construye**

- Comprar los módulos de la electrónica, medirlos al recibirlos y hacer el montaje seco por etapas.
- Medir la miniatura.
- Elegir impresora y material cuando vuelva a haber una disponible.
- Autorizar la niebla, cuando el montaje seco esté probado.

**De diseño**

- Llevar a piezas el circuito de aire E1S1 y las salidas de humo de A14: es una revisión mecánica de la base y de la entrada de la cámara.
- Cerrar el alojamiento y los recorridos de la electrónica con medidas reales, sujetar el mazo y dar sitio a la rama del atomizador.
- Módulo húmedo: nivel de agua, mecha, fijación del transductor, condensado y sellado ([P3](docs/33-modulo-humedo-c3-p3.md)).
- Llevar a la próxima revisión mecánica las correcciones de [C3-P13](docs/58-correcciones-estructurales-c3-p13.md), que resuelven sobre las piezas paramétricas los defectos de M12 que P8, P9 y P10 dejaron declarados, y corregir el registro de la tapa de la caja seca al migrarla.
- Cortes de vidrio, unión transparente y juntas.

## Trabajar con el repositorio

```sh
python3 gtwind.py resumen     # referencias vigentes y estado de cada estudio, en una tabla
python3 gtwind.py estado      # lo mismo con todo el detalle, en JSON; comprueba huellas y permisos
python3 gtwind.py --help      # acciones disponibles y su revisión
```

Cada estudio tiene una acción que lo regenera y lo comprueba, por ejemplo `python3 gtwind.py electronica-modular --reproducir`. Una acción reescribe su entrega en `outputs/`: no sirve como prueba rápida.

| Qué se quiere ejecutar | Qué hace falta |
| --- | --- |
| `estado`, `resumen` | Python 3 |
| Electrónica modular Q8 | Python 3, compilador de C++ y Arduino CLI con el core ESP32 |
| CAD paramétrico, alojamiento, arnés y correcciones (P1–P13) | El entorno `.venv-cad`, descrito en la [guía de flujo](docs/31-flujo-codex-y-cad-parametrico.md) |
| Placas Q3, Q6 y Q7 | Además, KiCad |
| Aire A12–A15 | Además, la máquina virtual con OpenFOAM de la [guía A12](docs/45-circuito-aire-a12.md) |

La fuente editable es siempre Python y JSON: los archivos de `outputs/` se regeneran, no se editan a mano. Muchas rutas están fijadas por huella SHA-256 en las configuraciones, así que **un archivo de `cad/`, `data/` u `outputs/` no se mueve ni se renombra** sin recalcular lo que lo fija.

## Mapa del repositorio

| Ruta | Contenido |
| --- | --- |
| [`gtwind.py`](gtwind.py) | Punto de entrada: estado del proyecto y una acción por estudio. |
| [`AGENTS.md`](AGENTS.md) | Reglas de trabajo y decisiones persistentes del usuario. |
| [`docs/`](docs/README.md) | Guías numeradas, índice, versiones e historia. |
| [`data/`](data/README.md) | Configuraciones editables de cada estudio, datos de fabricante con sus fichas y la base de coches 1:18. |
| [`cad/`](cad/README.md) | Generadores y flujos en Python; carpeta plana a propósito. |
| [`firmware/`](firmware/README.md) | Programas del controlador, uno por revisión. |
| `electronica/` | Proyectos KiCad de las placas E1, Q3, Q6 y Q7. |
| [`tests/`](tests/README.md) | Comprobaciones que lanza cada acción. |
| `outputs/` | Entregas vigentes, una carpeta por estudio. Se versionan para que un clon baste. |
| `Miniatura-Geometria/` | Malla 3D y ficha del coche aportadas por el usuario. |
| `borradores/` | Trabajos intermedios que no forman parte de ninguna entrega. |

## Documentación

- [Índice de guías](docs/README.md): todas, agrupadas por lo que resuelven.
- [Versiones y nomenclatura](docs/00-versiones-y-nomenclatura.md): qué significa cada código y qué es compatible con qué.
- [Historia del proyecto](docs/historia-del-proyecto.md): cómo se llegó a la vitrina actual y registro de decisiones.
- [Flujo de trabajo](docs/31-flujo-codex-y-cad-parametrico.md): entorno, comprobaciones y reproducción.

## Avisos

- El circuito de prueba es abierto y puede expulsar niebla al ambiente. Su comportamiento, la condensación y la limpieza no se han ensayado.
- El driver del atomizador genera hasta 65 V en los pines del transductor.
- Las comprobaciones de este repositorio son digitales: sólidos, huecos, esquemas, cableado, lógica y cálculo. Ninguna es una validación física.
