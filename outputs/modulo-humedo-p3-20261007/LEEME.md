# Módulo húmedo: estudio independiente C3-P3

7 de octubre de 2026. Referencias vigentes: C3-M12/N4 y C3-E1. P1 y P2 siguen siendo candidatos independientes; P3 no cambia piezas, firmware ni caudales.

## Uso y entrega

```sh
python3 gtwind.py estado
python3 gtwind.py humedo --navegador --reproducir
```

El lanzador utiliza `.venv-cad`, con dependencias fijadas en `cad/requirements-piloto.lock.txt`; no cambia Python global ni instala navegadores. Las opciones `GTWIND_NODE`, `GTWIND_NODE_PACKAGES` y `GTWIND_CHROME` conservan el comportamiento de P1/P2. Sin `--navegador`, el informe declara el visor sin comprobar.

`data/humedo-p3.json` y Python son las fuentes editables. `cad/proyecto.py` resuelve cotas M12 y valida fuentes por SHA-256 antes de escribir salidas. La carpeta propia `outputs/modulo-humedo-p3-20261007/` contiene parámetros resueltos, análisis, catálogo de artefactos con huellas, visor local, guía, verificaciones y ZIP con fuentes e inputs. No se generan nuevos sólidos STEP/STL: el visor muestra referencias existentes, planos y marcadores de estudio. GLB se lee en metros y se convierte explícitamente a milímetros.

La entrega previa se conserva en `outputs/historico/` con huella antes de regenerar. Un fallo durante la generación, comprobaciones o empaquetado elimina el ZIP y las aprobaciones actuales y escribe `resultado: fallido`. Un rechazo de fuentes o configuración antes de resolver una salida segura termina con código no cero sin tocar entregas anteriores; estas no acreditan la petición rechazada. Las comprobaciones actuales son evidencia digital, no ensayos físicos.

## Cotas y planos de estudio

La reserva exterior del vaso nominal Ø50 × 70 ocupa Z=6–76 mm. No describe el fondo interior, el pico/borde real, el volumen útil ni un rango de llenado. El deslizador usa esa envolvente para estudiar planos horizontales; el inicial Z=75 mm es un supuesto gráfico, no un nivel recomendado. La capacidad útil y el rango operativo quedan `null`.

La entrada de aire Ø4, centrada en Z=77, tiene borde inferior en Z=75 mm. El análisis compara la cota elegida con la proyección Z de cuatro pasos de campana: entrada, salida común, paso seco T5 y cable del transductor. En los pasos verticales se incluyen prolongaciones de las perforaciones declaradas; no equivalen a una superficie expuesta al agua. Una distancia positiva al borde inferior sólo expresa separación vertical, sin confirmar estanqueidad, salpicaduras, contacto con agua ni comportamiento frente a inclinación.

El análisis separa `datos_nominales`, `supuestos`, `medidas` y `resultados_calculados`. `null` conserva el significado desconocido. Las medidas aportadas se conservan sin convertirse en validación física; cero sólo se admite donde tiene significado, como una coordenada o una lectura de acumulación. Esta fase no calcula capacidad ni define un soporte incluso si se añaden medidas parciales.

## Interfaz del atomizador

La [guía oficial Seeed](https://wiki.seeedstudio.com/Grove-Water_Atomization/), consultada el 7 de octubre de 2026, indica cara con cavidad hacia abajo, agua en la cara inferior y cara superior fuera del agua. Su ejemplo emplea papel para aportar agua por capilaridad. `data/atomizador-seeed-p3.json` conserva un resumen atribuido con fecha y huella; el material y retención de la mecha GTWIND permanecen por definir.

Para diseñar soporte, cable y deflector faltan diámetro/espesor y posición del transductor, dimensiones de la mecha, fondo/borde/pico del vaso, nivel mínimo/máximo operativo, longitud del cable original y radio admisible. Se conserva driver y cable original C3-E1 sin cortar ni alargar. No se dibuja una envolvente ficticia del transductor ni se afirma ausencia de un atajo directo entre entrada y salida. Sellado, soporte y deflector siguen pendientes.

## Condensado y mantenimiento

Se recalculan los mínimos del eje de T1–T5 y COMUN a partir de sus recorridos con curvas nominales, muestreo máximo de 0,6 mm, y se cotejan los extremos y mínimos de vértices con la inspección M12 conservada. Los marcadores rojos señalan ejes bajos; no representan gotas ni volumen retenido. Se indican desniveles a ambos extremos y si el eje nominal mantiene descenso hacia alguno; no garantiza drenaje físico.

Los extremos nominales de servicio son cartucho/boquilla para cada ramal y campana/cartucho de entrada del distribuidor para COMUN. Se prevé desconectar, vaciar y limpiar en banco, sin tensión y con módulos accesibles; desconexión inicial, flexión y secuencia real siguen pendientes. El fondo de bandeja no vacía los tubos. Un drenaje abierto cambiaría la aspiración y exige un estudio posterior de sellado. Comba instalada y acumulación real por ruta permanecen desconocidas; no hay drenaje instalado validado.

## Verificación y límites

Se comprueban cuatro puertos, seis rutas, las conversiones mm/m y los casos Z=74,9 / 75 / 75,1 mm. Las pruebas rechazan referencias alteradas, unidades incompatibles y salidas reservadas; conservan cero y `null`. El visor se verifica en varios tamaños, cambiando vistas, puertos y plano, sin solicitudes de red. El ZIP se reconstruye en carpeta temporal; allí se comprueban preservación de registros, invalidación ante fallos y regresiones de generación y empaquetado P1/P2, incluidas sus reconstrucciones independientes y estado.

Los registros existentes se conservan byte a byte y no se añaden lecturas ficticias a la entrega. Las pruebas con datos sintéticos viven exclusivamente en carpetas temporales. Un estudio digital correcto puede declarar simultáneamente comprobaciones superadas y completitud física pendiente. Fabricación no liberada, niebla OFF y cero ensayos físicos. A8 conserva su geometría M6.

## Resultados de esta ejecución

- Entrada de aire Ø4: proyección Z=75–79 mm.
- Salida común de aerosol: proyección Z=73.6–80.4 mm.
- Paso seco T5: proyección Z=71–83 mm.
- Paso de cable del transductor: proyección Z=72–84 mm.

| Ruta | Mínimo del eje · mm | Desnivel a inicio/final · mm |
| --- | ---: | --- |
| T1 | 64 | 0 / 36 |
| T2 | 44 | 20 / 36 |
| T3 | 32 | 32 / 78 |
| T4 | 20 | 44 / 115 |
| T5 | 8 | 56 / 92 |
| COMUN | 64 | 13 / 0 |

Estas cotas nominales no predicen volumen de agua, salpicaduras ni vaciado real.
