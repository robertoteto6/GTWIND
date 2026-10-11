# Distribuidor paramétrico e integración C3-P5

9 de octubre de 2026. P5 reconstruye diez piezas del módulo de distribución conservado en M12 e incorpora simultáneamente las cinco boquillas P1 y la campana P2. **M12/N4 y C3-E1 permanecen vigentes.** Candidato digital independiente, fabricación sin liberar y niebla OFF.

## Fuentes editables y reproducción

```sh
python3 gtwind.py estado
python3 gtwind.py distribuidor-parametrico --navegador --reproducir
python3 gtwind.py piloto --reproducir
```

El lanzador utiliza `.venv-cad` con `cad/requirements-piloto.lock.txt`. Python + JSON conservan los parámetros y las operaciones; STEP intercambia sólidos, sin sustituir esas fuentes. `data/distribuidor-parametrico-p5.json` fija las fuentes históricas mediante SHA-256 y documenta cámara, bridas, espigas, juntas y pilotos de marco. Los cinco diámetros de boquilla se resuelven por `cad/proyecto.py`, en el mismo orden T1–T5 que el cálculo de aire.

El candidato contiene **16 sólidos paramétricos y 81 piezas impresas conservadas como mallas M12**: cinco boquillas, campana, cuerpo de distribuidor, tapa, dos retenedores y seis cartuchos. El STEP del subconjunto contiene únicamente esos 16 sólidos analíticos. No representa como sólidos paramétricos las otras piezas. Los 97 elementos impresos, 155 fijaciones, vidrio y recorridos aparecen en el GLB completo; CAD/STL en mm, GLB en m con conversión explícita. Se conserva el exterior 400 × 240 × 210 mm y el vidrio sin marcos superiores.

Cada reconstrucción del distribuidor conserva las operaciones de N2 y los dos pilotos de marco añadidos en M10. Las ranuras laterales de tuercas y sus avellanados se reconstruyen mediante geometría analítica. El cálculo sigue usando la red seca N4, con pérdidas sintéticas y puertos nominales heredados; no calcula transporte de gotas ni sellado.

## Comprobaciones digitales

Se generan y recargan STEP individuales y el subconjunto colocado. Se comprueban validez, número de sólidos, volumen y posición; una traslación errónea se rechaza aunque el volumen sea correcto. Los STL deben ser cerrados, de una sola componente y concordantes con STEP. Los límites digitales son 0,025 mm para envolventes, 0,5 % para paridad STL/STEP y 2,5 % para diferencia simétrica frente a M12. Son criterios de migración digital, **no tolerancias de fabricación**.

Se comprueban colisiones de todas las piezas simultáneas y de las referencias físicas contra ellas, además de los 18 recorridos con 0,2 mm de margen radial. Las cinco boquillas conservan sondas de paso y captura axial con las guías. La campana vuelve a comprobarse con el conjunto candidato actual, en su estado declarado de mantenimiento.

Una sonda de Ø3,04 mm conecta los seis puertos con una cámara común: debe formar un sólido continuo y permanecer libre frente al montaje completo. Incluye 0,08 mm de margen radial respecto a la espiga nominal Ø3,2 mm. Un testigo Ø3,6 mm debe detectar pared en cada espiga; un tapón o un interior ensanchado indebidamente producen fallo. La sonda acredita paso nominal, no sección hidráulica medida. Se comprueba también que las cinco cavidades completas de tuerca no comuniquen con el volumen nominal de cámara y pasos; no prueba estanqueidad de juntas, porosidad o material.

Las seis bridas deben interferir con su retenedor al intentar salir 0,5 mm. Se muestrean extracción de cartuchos 24 mm, retenedores 8 mm y tapa 20 mm cada 0,25 mm: nueve operaciones locales del distribuidor. El módulo está **en banco**, con marco, tubos, juntas y fijaciones retirados según la operación. No se acredita su extracción inicial de la vitrina ni flexión de tubos. Con las cinco tapas de guía y la campana se comprueban **15 operaciones** en estados declarados. El muestreo no es un barrido continuo ni una prueba de mantenimiento físico.

El GLB se recarga y se cotejan nodos, dimensiones y volúmenes con el conjunto calculado. El visor funciona sin red y distingue las 16 piezas editables de las 81 referencias conservadas. La reserva del coche sigue siendo un volumen supuesto, pendiente de medir.

## Historial y rechazo de fallos

La salida propia es `outputs/distribuidor-parametrico-p5-20261009/`. No se regeneran entregas P4, N2, M12 o E1. Un ZIP previo de P5 se archiva con huella antes de regenerar. Si falla generación, comprobación, prueba o visor, se eliminan el paquete y aprobaciones actuales y se escribe `resultado=fallido`.

El ZIP contiene código, configuraciones, entradas históricas consumidas, exportaciones y manifiesto. La reconstrucción se realiza en carpeta temporal, elimina sus salidas y vuelve a calcular geometría, encaje, mantenimiento y aire seco. Se comparan resultados geométricos y de cálculo, sin exigir identidad binaria de metadatos STEP. Una segunda ejecución temporal inyecta un fallo para verificar retirada de aprobaciones y conservación del paquete anterior. Un registro temporal comprueba preservación de `null` y cero; no se incorporan lecturas ficticias al proyecto.

## Continuación pendiente

El módulo de distribución queda editable junto a P1/P2. Guías, cuna, marco y demás piezas conservan las mallas históricas y pueden migrarse en incrementos posteriores. Q4 sigue necesitando circuito independiente, supervisor de rails y cualificador físico de rearme. El cierre húmedo requiere medidas de vaso, transductor, mecha y cable, nivel operativo y ensayos de condensado/salpicaduras. No se añade banco físico, compra ni autorización de niebla.
