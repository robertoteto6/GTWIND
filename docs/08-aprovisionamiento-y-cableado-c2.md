# C2-E2 · Presupuesto, arnés y recorrido de niebla

Revisión digital · 3 de octubre de 2026 · Base geométrica C2-D1 y control C2-E1.

Esta continuación añade un presupuesto editable del conjunto, una lista de conexiones y el cálculo de tubo ancho con punta corta. Corrige la sección candidata del cable en los conectores elegidos. No se ha comprado, impreso, montado ni probado equipo físico. El firmware conserva la niebla deshabilitada.

## Presupuesto editable

La [hoja de presupuesto](../outputs/01a1015c-b590-73d0-8893-10f483f62665/presupuesto-c2-e2.xlsx) contiene 28 partidas: las 20 eléctricas y ocho reservas para coche, ventanas, impresión, tornillería, tubos, vaso, juntas y ajustes. Es el presupuesto vigente para completar, sin sustituir el histórico B0 por un total incompleto. Mano de obra propia y herramientas quedan fuera de este alcance.

Se han registrado cuatro precios unitarios públicos con impuestos: las dos fuentes, Uno y el kit Grove. Suman **68,47 € como subtotal de esas cuatro partidas**. Faltan 24 partidas y los portes: **el coste total sigue pendiente**. El precio alemán del Grove puede cambiar para entrega a España. Precio, stock y condiciones se conservan en la hoja «Referencias», con fecha y enlaces; no son una oferta final ni disponibilidad garantizada.

En «Presupuesto», las cantidades y precios azules son editables. Una celda vacía mantiene pendiente la partida. Un precio cero es un coste cero explícito; cantidad cero excluye una partida. Los portes deben rellenarse, incluido cero cuando estén confirmados. El total aparece únicamente si todas las líneas tienen importe válido y los portes son válidos. Cambiar una referencia requiere actualizar su fuente; editar un precio no convierte la pieza en técnicamente validada.

El arnés incluye sus carcasas/contactos, portafusibles, interfaz Grove, conexión del ventilador y adaptaciones de entrada. Los fusibles y metros de cable se cotizan en líneas propias, para evitar contarlos dos veces. Las ocho reservas mecánicas son lotes por desglosar: «111 piezas impresas» no define peso de material ni horas de máquina. Los 134 recorridos M3 verificados en CAD tampoco son una cantidad de tornillos.

Fuentes comerciales consultadas: [12 V en DigiKey](https://www.digikey.es/es/products/detail/mean-well-usa-inc/GST25E12-P1J/7703666), [5 V en DigiKey](https://www.digikey.es/es/products/detail/mean-well-usa-inc/GST25E05-P1J/7703663), [Uno en Farnell](https://es.farnell.com/arduino/a000066/arduino-uno-placa-de-evaluaci/dp/2075382) y [Grove en BerryBase](https://www.berrybase.de/seeed-grove-modul-fuer-vernebelung-von-wasser).

## Referencias que deben conservarse

- Ventilador: **ACFAN00306A**, P12 Pro PST original de la ficha empleada en C2-D1. La página comercial de ARCTIC muestra ahora **P12 Pro PST LN ACFAN00343A**, con otras prestaciones. No se acepta esa sustitución en el balance de C2. [Ficha original](https://www.arctic.de/media/2c/de/c6/1750758983/Spec_Sheet_P12_Pro_PST_EN.pdf), [producto mostrado actualmente](https://www.arctic.de/en/p12-pro-pst/).
- Atomizador: **Seeed 101020090**, con driver, transductor y cable originales. Las medidas suficientes de disco, apoyo y mecha siguen sin publicarse en las fuentes revisadas. Las medidas de embalaje no sirven para diseñar su soporte. [Producto](https://www.seeedstudio.com/Grove-Water-Atomization-v1-0.html), [montaje del fabricante](https://wiki.seeedstudio.com/Grove-Water_Atomization/).
- La oferta de GST25E05-P1J en Mouser restringe su venta a empresas OEM/EMS/diseño; no se toma como opción de compra personal en UE/Reino Unido. Las fuentes conservadas son candidatas, con condiciones por confirmar. [Condición de Mouser](https://www.mouser.es/es/ProductDetail/MEAN-WELL/GST25E05-P1J?qs=drgMNd%252BkGPMvvpaCHD9YYQ%3D%3D).

## Arnés candidato

Se propone JST SM para conexiones entre cables. J5 usa dos vías; J12, tres; JLED, cuatro. Las cavidades sobrantes quedan vacías. El ventilador conserva su conexión de PC y Grove su interfaz original. El número de vías diferencia las tres parejas SM; no reutilizar una pareja para otra función. [Especificación JST SM](https://www.jst-mfg.com/product/pdf/eng/eSM.pdf).

| Conector | Carcasas, una de cada | Contactos utilizados | Señales |
| --- | --- | ---: | --- |
| J5 | SMR-02V-B + SMP-02V-BC | 2 por lado | 1 GND, 2 +5 V cargas |
| J12 | SMR-03V-B + SMP-03V-BC | 2 por lado | 1 GND, 2 +12 V, 3 vacío |
| JLED | SMR-04V-B + SMP-04V-BC | 2 por lado | 1 retorno LED conmutado, 2 +12 V LED, 3/4 vacíos |

Se requieren seis contactos pin SYM-001T-P0.6 y seis socket SHF-001T-0.8BS. El lado alimentado lleva sockets. Se usan los números estampados en las carcasas; aún no hay una vista de montaje con orientación comprobada. JLED:1 se conecta al drain del MOSFET, **no a masa directa**.

La serie admite hasta 3 A y cable de 0,08–0,33 mm², AWG28–22, con aislamiento exterior de 1,2–1,8 mm para estos contactos. Por ello **0,5 mm² deja de ser candidato para crimpado JST SM**: C2-E2 propone cobre flexible de 0,33 mm² en estas conexiones. Falta escoger cable exacto, verificar capacidad térmica, curva de fusibles y retención. La cifra nominal del conector no valida el circuito completo.

**Las dos fuentes conservan clavija P1J idéntica.** Las parejas SM solo diferencian lo que queda después de cada adaptación. Se necesita una adaptación retenida por fuente que no pueda trasladarse a la otra; esa retención está por diseñar. Etiquetas o una pareja SM distinta no resuelven el intercambio aguas arriba. El arnés sigue pendiente de cierre para una futura construcción. Una fuente USB de 5 V sería alternativa a estudiar, con rizado, regulación y conexión documentados.

La [lista lógica de conexiones](../outputs/01a1015c-b590-73d0-8893-10f483f62665/conexiones.md) mantiene los pines de C2-E1. Los grupos de 5 V de cargas y lógica solo comparten masa: el Uno recibe alimentación USB separada. Se usan nombres funcionales de patillas del MOSFET, NPN y Grove; confirmar encapsulado y orientación antes de convertirlo en una placa o cableado físico.

```mermaid
flowchart LR
    P12[Fuente 12 V] --> J12[J12 y F12]
    J12 --> FF[Fusible ventilador]
    FF --> FAN[Ventilador original]
    J12 --> FL[Fusible LED]
    FL --> JL[JLED y luz]
    JL --> Q[MOSFET a masa]
    P5[Fuente 5 V cargas] --> JM[J5 y fusible atomizador]
    JM --> M[Grove y transductor original]
    USB[Fuente USB independiente] --> U[Uno]
    U -->|D4| Q
    U -->|D9 y NPN invertido| FAN
    U -->|D3 SIG| M
    FAN -.->|Tacómetro por confirmar a 0–5 V, D7| U
```

El [manual ARCTIC](https://support.arctic.de/p12-pro-pst/) publica para **entrada PWM** 25 kHz nominal, rango 21–28 kHz, bajo lógico máximo 0,8 V, corriente máxima suministrada 5 mA y tensión máxima en abierto 5,25 V. Apoya el control por colector abierto propuesto. **No publica ahí niveles ni pulsos por vuelta del tacómetro**: D7 continúa condicionado a confirmar/acondicionar esa señal. No aplicar las cifras de PWM al tacómetro.

## Caída de tensión de referencia

Cálculo propio: ΔV = I · ρ · 2L / A, con ρ supuesto de cobre 0,0175 Ω·mm²/m y A = 0,33 mm². L es solo la ida, y se suma un retorno igual. Longitudes elegidas para comparar, no medidas del arnés. Excluye contactos, fusibles, temperatura y regulación de fuente; no calcula capacidad térmica del cable.

| Rama | I nominal (A) | Ida supuesta (m) | Caída ideal (V) | Porcentaje de tensión nominal |
| --- | ---: | ---: | ---: | ---: |
| Entrada 12 V interna | 0,829 | 0,50 | 0,044 | 0,37 % |
| Ventilador | 0,330 | 0,50 | 0,018 | 0,15 % |
| LED agregado | 0,499 | 0,50 | 0,026 | 0,22 % |
| Atomizador | 0,400 | 0,50 | 0,021 | 0,42 % |
| Atomizador, ida de 1 m | 0,400 | 1,00 | 0,042 | 0,85 % |

Son tramos independientes. Una carga detrás del tramo de entrada también sufre su caída; no tomar cada fila como caída total de extremo a extremo. El cable integrado de los adaptadores no está incluido. Conservamos las corrientes nominales de C2-E1 y la comprobación futura de tensión en el Grove.

## Alimentación ancha y punta corta

El [nuevo análisis](../outputs/01a1015c-b590-73d0-8893-10f483f62665/analisis-rutas.md) compara 24 recorridos: alimentación de 300 mm con interior de 4/6 mm, punta Ø2 mm de 20/40 mm, caudales elegidos de 0,05/0,10/0,30 L/min por salida y una/cinco salidas. Se añade una entrada común Ø3,2 mm de longitud **supuesta** 10 mm, con caudal total. La distribución igual es una hipótesis.

Para una salida a 0,10 L/min, Ø4 mm de alimentación y 40 mm de punta Ø2 mm, los tramos rectos suman unos **4,63 Pa ideales**, frente a 23,05 Pa del tubo Ø2 mm de 300 mm sin entrada de C2-E1. La velocidad de salida sigue siendo 0,53 m/s. Esto mantiene Ø4 mm interior más punta corta como candidato; no demuestra transporte de aerosol, reparto ni presión disponible.

El modelo omite entrada/salida, cambios de sección, mecha, racores, codos, desarrollo del flujo en puntas cortas y gotas. La presión máxima estática del ventilador no es la presión entre entrada de capota y boquilla. No se añade bomba, no se cambia la capota y no se declara una solución física probada.

## Verificación digital y pendientes

Se comprobaron recalculación de la hoja, entradas vacías/cero/negativas, portes y restauración del presupuesto. Se revisó visualmente cada hoja. No se verificó su funcionamiento en Excel nativo. La lista de conexiones concuerda con los pines del firmware; no es una simulación eléctrica ni un diseño de PCB. Se verificaron los 24 escenarios y las huellas de las fuentes C2-E1 y 72 STL C2-D1, sin modificarlos. Resultados en el [informe](../outputs/01a1015c-b590-73d0-8893-10f483f62665/verificacion-aprovisionamiento.json).

El [complemento C2-E2](../outputs/01a1015c-b590-73d0-8893-10f483f62665/kit-aprovisionamiento-c2-e2.zip) se añade a los kits C2-D1 y C2-E1. Sus documentos históricos se conservan; C2-E2 prevalece en presupuesto, arnés y cable candidato. Los registros de ensayos físicos siguen pendientes.

Los siguientes avances digitales concretos son cerrar una alimentación de 5 V que resuelva el intercambio de fuentes, seleccionar protecciones con fichas y completar cotizaciones. La capota solo puede cerrarse al conseguir cotas suficientes de disco, vaso y apoyo: sus 2 mm nominales sobre el borde siguen sin validar. El laminado queda condicionado a conocer impresora y perfil de material.
