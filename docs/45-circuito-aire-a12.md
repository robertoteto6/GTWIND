# A12-C3 · Diagnóstico del circuito completo de aire

Estudio independiente del circuito seco **C3-M12/N4**. Conserva **C3-E1**, fabricación sin liberar y niebla OFF. No selecciona un diseño ni adelanta la comparación CAD de T2 elevada 10 mm.

La configuración editable es `data/circuito-aire-a12.json`; la ficha identificada de Maisto 31391 está en `data/miniatura-maisto-31391.json`. Las medidas exactas permanecen desconocidas. Target declara aproximadamente 241,3 × 127 × 63,5 mm; Lima declara 250 × 95 × 65 mm. El alcance de los espejos se desconoce. Se reconstruye el perfil supuesto A6 en tres variantes dimensionales y un control sin coche; ninguna es una digitalización medida.

## Ejecución

```sh
python cad/instalar_cfd_a12.py
python gtwind.py estado
python gtwind.py circuito-aire --navegador --reproducir
```

Multipass requiere instalación inicial mediante el instalador oficial y autorización local de macOS. La máquina `gtwind-cfd-a12` usa Ubuntu 24.04 ARM64, seis núcleos, 12 GB y 40 GB (ampliada desde 4 núcleos/8 GB por decisión del usuario el 10 de octubre de 2026). OpenFOAM **Foundation 14** se instala desde el repositorio oficial y se fija con `apt-mark hold`; su versión de paquete y arquitectura se registran en cada ejecución. No se modifica Python global ni `.venv-cad` ni su lista fijada. Los archivos se transfieren mediante carpetas temporales, y el cálculo trabaja en el disco nativo de Ubuntu para evitar restricciones de privacidad de Documents y coste de I/O compartido.

La ejecución reconstruye geometría, genera nueve casos y contrasta un conducto periódico cuadrado con la serie analítica de Poiseuille. Después calcula las mallas y el campo estacionario, verifica balance y estabilización, resuelve cinco trazadores pasivos sobre el campo estacionario congelado y compara las dos mallas más finas. La solución de M12 utiliza los seis núcleos mediante descomposición y reconstrucción nativas. Una malla puede reutilizarse únicamente si coinciden las huellas de todos sus archivos y de las tres entradas de generación; la comprobación de calidad se ejecuta siempre de nuevo. Una comprobación fallida produce salida no nula, informe y paquete **diagnostico-fallido-a12.zip**; nunca un paquete aerodinámico aprobado. Los registros fallidos se conservan como evidencia.

## Dominio y supuestos

Se aplican las matrices del catálogo a sus 97 STL; se incorporan vidrio, juntas nominales, herrajes de rosca lisa y tiras LED del GLB con su transformación completa. CAD y todos los STL en mm; OpenFOAM aplica explícitamente `scale .001` al leer las superficies, con mallas y campos de cálculo en SI; presión resuelta cinemática multiplicada por densidad para obtener Pa. Se verifican sólidos, matrices rígidas, límites y huellas antes de calcular. Las cajas ficticias de coche/ventilador y las galgas no son obstáculos.

El dominio funcional nominal une entrada inferior, subida, plenum, enderezador real, cámara, rejilla real, colector, garganta ideal Ø112 y descarga. Se restan los materiales registrados. Los límites funcionales cierran idealmente juntas y huecos fuera del circuito; no predicen las fugas del montaje real. Las cavidades desconectadas sin puertos y restos numéricos de las operaciones booleanas se excluyen del volumen de aire conectado, registrando su volumen. Si alguno de los siete puertos no pertenece al volumen principal, la preparación falla.

El interior de las boquillas aguas arriba de sus bocas no vuelve a resolverse: se imponen los cinco caudales N4/K2 en orden T1–T5. Depósito y gotas quedan fuera. El paso nominal de la placa del ventilador conserva Ø112 y una zona de impulsión ideal de 15 mm hacia −Z. No se inventan palas, giro, remolino ni curva. El caudal se contrasta con el flujo calculado en descarga y se permite reajustar la velocidad media de impulsión hasta tres veces, sin alterar N4. La presión necesaria procede del gradiente de fuerza calculado; el punto de funcionamiento real permanece desconocido.

## Campaña y comprobaciones

- SST con caudales equivalentes a 0,20 / 0,30 / 0,40 m/s en 225 × 117 mm: 0,005265 / 0,0078975 / 0,01053 m³/s, más las cinco fuentes.
- Caso central con tres mallas; control sin coche, sensibilidad Target, sensibilidad Lima y contraste laminar: nueve casos en total.
- Tamaños de fondo 5,6 / 4,0 / 2,8 mm; refinamiento local de nivel 2 en enderezador/rejilla y 5 en puntas. El paso local objetivo más grueso es ≤1,4 mm en rejilla de 6 mm y ≤0,175 mm en diámetro 2 mm. Se exige comprobar la malla real; estos tamaños de configuración no sustituyen la calidad y continuidad calculadas.
- Contraste analítico: error de presión <5 %. Balance global y caudales individuales <0,1 %. Estabilización de caudal, presión y reparto en tres campos estacionarios guardados, además de la ventana completa de series integradas; diferencia entre las dos mallas más finas <5 % en presión y reparto por secciones. Un fallo detiene la campaña.
- Trazadores independientes con transporte transitorio y difusión molecular/turbulenta supuestas; discretización acotada de primer orden. No representan aerosol ni visibilidad.

El visor local contiene cortes calculados, selección de caso/campo y estado explícito; funciona sin servidor ni servicios remotos. Solo muestra resultados aerodinámicos cuando se aprueba la campaña. Se preservan los cuatro últimos campos estacionarios y los dos últimos campos pasivos completos, mallas, entradas, fuentes, versiones y huellas en el paquete. Las series integradas y registros de cálculo se conservan completos. La retención limita el uso del disco nativo de 40 GB; los paquetes anteriores se archivan con su huella antes de recalcular. Un campo estacionario identifica iteraciones, no tiempo físico. El informe propone revisiones justificadas por presión total y retroceso, sin seleccionar automáticamente ninguna.

`--reproducir` extrae el paquete en una carpeta temporal, comprueba todas las huellas, reconstruye las geometrías y diccionarios desde las fuentes empaquetadas, contrastando las huellas de sus entradas generadas, verifica el visor y recalcula el conducto analítico. No duplica silenciosamente las nueve soluciones M12: los campos quedan íntegros en el paquete y su recálculo completo utiliza el mismo comando desde la fuente extraída. Esta distinción aparece en el registro de reproducción.

## Criterio de malla revisado

Decisión del usuario del 10 de octubre de 2026: se exige `checkMesh -allTopology -allGeometry` completo, una sola región y los siete puertos, sin ningún fallo salvo el recuento de **celdas cóncavas**, que se registra como incidencia declarada con su número en `verificacion-malla.json`. Motivo comprobado: esa prueba falla también en la malla solo castellada, sin ajuste ni capas (32 338 celdas en la malla gruesa), por lo que ningún mallado con niveles de refinamiento podía aprobarla. La malla ajustada sin capas de pared da 20 443 celdas cóncavas y ningún otro fallo; las tres capas anteriores causaban los determinantes bajos y los pesos de interpolación insuficientes, y se retiran (`capas_pared: 0`). Estas cifras proceden de pruebas temporales en la VM, no de una ejecución de campaña. Los criterios de conducto, balance, caudales y contraste de mallas no cambian.

La etapa de solución no había llegado a ejecutarse sobre M12: los monitores de caudal usaban una sintaxis que OpenFOAM 14 rechaza y se han corregido. Una sonda temporal midió alrededor de 1,1 s por iteración en la malla gruesa con capas y cuatro núcleos; la campaña completa se estima en decenas de horas y **queda pendiente de ejecutar** en el entorno ampliado. No hay todavía resultados aerodinámicos.

## Sondas de solución del 10 de octubre

Tres sondas temporales en la VM ejecutaron por primera vez la solución sobre la malla gruesa del caso central (670 688 celdas, 20 443 cóncavas declaradas, aprobada con el criterio revisado). **No son ejecuciones de campaña y sus cifras no son resultados aprobados**; viven en una carpeta temporal fuera del proyecto.

- **Configuración original.** Divergió en torno a la iteración 420: el gradiente de la impulsión ideal creció sin límite y los errores de continuidad pasaron de 10⁻⁴ a más de 1. La campaña habría fallado tras horas de cálculo.
- **Corrección aplicada.** Con presión total en `entrada` y `salida`, gradientes limitados, corrección no ortogonal limitada, convección de k y ω de primer orden y SIMPLE sin la variante consistente, la solución se mantuvo estable durante 800 iteraciones. Estos cambios están ya en `cad/openfoam_a12.py` y sólo afectan a los casos M12; el conducto analítico conserva sus diccionarios byte a byte y su error de 0,375 %.
- **Impulsión ideal.** Al alcanzar la velocidad media pedida en la zona de 15 mm, el caudal real por la descarga fue el 49 % del objetivo. El primer reajuste pediría un factor 2,05, fuera del intervalo 0,5–2 que admite el código: la campaña se detendría ahí.
- **Caudal impuesto en la descarga.** Una variante sin fuerza de volumen, con el caudal fijado en `salida`, cumplió el objetivo y el balance sin reajustes. No está incorporada: cambia el modo de impulsión descrito arriba.
- **Residuos.** En ambas variantes los residuos iniciales se estancaron entre 3·10⁻³ y 10⁻² para la velocidad. El criterio vigente exige 10⁻⁵.

Cifras provisionales de la variante de caudal impuesto, a 0,30 m/s equivalentes: presión estática media en la descarga de unos −71 Pa y retroceso en el 30–45 % del área de las secciones de cámara. La variante con impulsión ideal, a la mitad de caudal, da unos 19 Pa, coherente con una dependencia cuadrática. Los descensos de presión total mayores aparecen entre rejilla, colector y descarga, en el enderezador y a la salida de la subida. La descarga mide 25 cm² y la subida 33 cm². Son indicios para orientar el diseño, sin convergencia, contraste de mallas ni validación; pueden cambiar.

### Decisiones abiertas antes de calcular

1. **Modo de impulsión.** Mantener la zona de fuerza y ampliar el intervalo de reajuste, o imponer el caudal en la descarga y leer la presión necesaria allí. La segunda opción evita hasta tres soluciones completas por caso.
2. **Criterio de residuos.** Con retroceso amplio el flujo puede ser no estacionario y no alcanzar 10⁻⁵ en ninguna malla. Alternativas: conservar el criterio y aceptar un resultado fallido documentado, sustituirlo por estabilidad de integrales en una ventana, o pasar a un cálculo transitorio promediado.
3. **Tiempo por caso.** La sonda midió 0,86 s por iteración en la malla gruesa con seis núcleos. Por extrapolación, 4000 iteraciones de la malla media superarían el límite de dos horas por orden; hay que ampliarlo o detener por convergencia.

La campaña no se ha lanzado: con la configuración actual terminaría en fallo por los puntos 1 y 2.

### Decisiones del usuario del 10 de octubre de 2026, pendientes de incorporar

1. **Impulsión:** imponer el caudal en la descarga y leer la presión necesaria como diferencia de presión total, sin zona de fuerza ni reajustes.
2. **Residuos:** aprobar por estabilidad de caudales, presión y reparto por secciones en la ventana, registrando los residuos reales de cada caso como incidencia declarada. Balance, contraste de mallas y conducto analítico no cambian.

Ninguna de las dos está todavía en `cad/openfoam_a12.py` ni en la configuración; el límite de tiempo por orden sigue sin decidir. Hasta incorporarlas y ejecutar, A12 no tiene resultados aprobados.

## Evidencia de ejecución

El primer contraste real del conducto dio un error de 0,375 %. La exploración inicial previa a incorporar herrajes y LED conservó una región y siete puertos, pero falló tres comprobaciones de calidad: determinante bajo en 28 celdas, 52 528 celdas cóncavas y peso de interpolación insuficiente en 13 caras. Esto es un resultado fallido de malla, sin pérdidas ni trazas aerodinámicas aprobadas. El registro de cada ejecución tiene precedencia sobre esta nota histórica.

Consultar `outputs/circuito-aire-a12-20261010/verificacion-cfd.json`, `estado-ejecucion.json`, `INFORME.md` y los registros originales de cada caso. Un estado fallido no valida pérdidas o trazas; corregir el fallo registrado y repetir la campaña. No sustituir una comprobación actual fallida por evidencia de una ejecución anterior.

Fuentes: [OpenFOAM 14 en macOS](https://openfoam.org/download/14-macos/), [OpenFOAM 14 Ubuntu](https://openfoam.org/download/14-ubuntu/), [Target](https://www.target.com/p/-/A-76196025), [Lima Hobbies](https://www.limahobbies.com.br/miniatura-carro-lamborgini-huracan-performante-1-18-special-edition-verde-maisto-31391/p).
