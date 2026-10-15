# Caja seca paramétrica para la electrónica modular: C3-P14

14 de octubre de 2026. Candidato que continúa [P11](56-alojamiento-modular-c3-p11.md), [P12](57-arnes-modular-c3-p12.md) y el trabajo pendiente del registro que declaró [P13](58-correcciones-estructurales-c3-p13.md). **M12/N4 y E1 siguen vigentes.** Q8 sigue siendo la electrónica elegida para construir, con módulos comerciales y sin soldar. Fabricación no liberada; niebla OFF; ningún módulo medido ni comprado.

## Cambio de diseño

La caja vaciada de P11 era una malla, sin un sólido editable propio. P14 diseña su carcasa en Python y JSON y entrega tres sólidos analíticos: caja seca, tapa y registro. Reproduce además las dos placas perforadas de P11. Conserva el interior útil de 107 × 116 × 60 mm, el exterior de la caja de 130 × 122 × 64 mm con sus orejas, los ocho anclajes a base y tapa, y las posiciones de pulsador, potenciómetro y jack. Las cotas son locales de la caja M12: para el montaje se suma [112, 3,2, 3] mm.

La carcasa deja un fondo continuo de 3 mm bajo la bandeja y retira los apoyos que eran para la placa E1. Conserva la ventana lateral para las luces y el taladro del ventilador; las antiguas muescas accesorias del arnés E1 se sustituyen por estos pasos definidos. Es un rediseño candidato: el informe cuantifica material añadido y retirado respecto a M12, sin afirmar identidad geométrica.

Los cuatro resaltes que sujetan el registro crecen bajo la losa de la tapa, hacia fuera de la abertura. Los de la izquierda se limitan a x = 32 mm para dejar libres los empalmes. Sus ranuras de carga llegan a las nuevas caras, con entrada comprobada para las cuatro tuercas M3. Se conservan abertura, tapa del registro, ejes de tornillos y altura inferior z = 56 mm: las bornas del adaptador siguen pasando por debajo y el Nano entre los dos pares.

## Electrónica y mantenimiento

Se recalculan los huecos de los cinco módulos y los tres mandos con las mallas exportadas de la nueva caja y tapa. Se repite el cálculo de los **41 conductores secos trazados** de Q8 sobre la bandeja P11 con las bornas supuestas de P12. Las medidas máximas de compra y las longitudes mínimas de los latiguillos siguen siendo las de Q8; no hace falta cambiar su configuración ni sus entregas.

El registro y la tapa se retiran verticalmente con el suelo de la cámara y la cubierta fuera, y con sus tornillos retirados. Se comprueba el recorrido local frente a la caja; el encaje inicial de módulos, mandos y placas se comprueba con P11. La bandeja sigue entrando antes de montar los mandos: P14 no resuelve su extracción con los mandos y todos los cables conectados.

## Entrega y reproducción

```sh
python3 gtwind.py estado
python3 gtwind.py caja-modular --reproducir
```

Usa `.venv-cad` con las dependencias fijadas del piloto. [Entrega](../outputs/caja-modular-p14-20261014/): cinco STEP y STL, GLB en metros, [plano de alojamiento](../outputs/caja-modular-p14-20261014/plano-alojamiento.svg), [verificación](../outputs/caja-modular-p14-20261014/verificacion-caja.json), recálculos del alojamiento y arnés, manifest y ZIP reproducible. Los STL de P14 usan coordenadas locales de la caja, excepto las dos placas que conservan su z = 0 de pieza; el GLB las coloca en sus dos niveles.

El flujo recarga STEP y STL y compara validez, volumen y dimensiones; comprueba paridad GLB, las doce trayectorias de tuerca, la unión de los cuatro resaltes, encaje con el resto de las piezas M12 y dos retiradas. Reconstruye las alturas de las rutas P12 y comprueba las envolventes de los 41 cables contra caja, tapa y registro: el índice de nivel del plano no se interpreta como una cota z. P11 conserva todos sus criterios de encaje; los dos criterios que describían retirar material de una malla se reemplazan por una comparación explícita antes/después. El recálculo completo de P12 debe pasar, sin omitir ningún criterio. Las [secciones del registro](../outputs/caja-modular-p14-20261014/secciones-registro.svg) comparan la unión antes y después.

Las pruebas inyectan, en copias temporales, una fuente alterada, permisos de fabricación, una lectura en configuración, la ventana cerrada, un resalte débil y una ranura que no alcanza la cara. Un fallo elimina la geometría y los informes aprobados de la entrega actual, escribe una verificación fallida y conserva los registros. `--reproducir` extrae el paquete, borra lo generado y repite las comprobaciones; compara cinco artefactos deterministas. No reescribe entregas anteriores.

## Límites y trabajo siguiente

Las cotas de módulos, bornas y mandos siguen siendo supuestas. Faltan impresora/material, medidas reales, sujeción de módulos genéricos y empalmes, bridas del mazo, sellado y condensación. El encaje se comprueba contra M12; P14 y las correcciones P13 aún deben reunirse con las piezas del circuito E1S1 en una futura revisión de montaje. No certifica temperaturas, resistencia mecánica, montaje real ni funcionamiento eléctrico. La rama del atomizador continúa sin instalar.
