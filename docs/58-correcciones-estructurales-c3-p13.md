# Correcciones estructurales de M12: candidato C3-P13

14 de octubre de 2026. El usuario pidió mejorar el diseño de la caja M12 y eligió empezar por los defectos estructurales que [C3-P8](49-extremos-parametricos-c3-p8.md), [C3-P9](50-base-y-suelo-parametricos-c3-p9.md) y [C3-P10](51-estructura-parametrica-c3-p10.md) dejaron declarados al reconstruir sus piezas. P13 los corrige todos sobre esas piezas paramétricas y repite con ellas cada comprobación de P8, P9 y P10, ahora sin ninguna incidencia declarada. **M12/N4 y C3-E1 siguen vigentes.** P13 es un candidato: nada está impreso ni ensayado. Fabricación no liberada; niebla OFF.

[Secciones antes y después](../outputs/correcciones-estructurales-p13-20261014/secciones-correcciones.svg) · [Informe con las medidas](../outputs/correcciones-estructurales-p13-20261014/correcciones.md) · [Piezas corregidas, STEP y STL](../outputs/correcciones-estructurales-p13-20261014/piezas)

## Qué corrige

| Defecto | Lo declaró | Corrección | Antes → después |
| --- | --- | --- | --- |
| Las cuatro tuercas de la caja de descarga del ventilador y las dos del conducto de descarga no se pueden colocar: la pared de la propia pieza tapa su alojamiento | P8 | Cada tuerca entra de lado, por una ranura que atraviesa la pared exterior a su altura. Tornillos y tuercas no se mueven | Bloqueadas a 3,7 mm → entran libres |
| Los cuatro resaltes del registro del suelo cuelgan bajo la abertura unidos a la losa por un labio de 0,2 mm, y sus tuercas no pueden entrar | P9 | Los resaltes crecen bajo la losa, hacia fuera de la abertura, y la ranura de cada tuerca llega a la nueva cara | 5,5 % de unión → 52 a 71 %; tuercas bloqueadas → libres |
| Seis huecos que ya no sirven en la losa del suelo; dos de ellos quitan apoyo a dos tornillos del suelo a la base y comunican la cámara con el hueco de debajo | P9 | Se dejan de cortar | Abiertos → cerrados; apoyo de esas dos cabezas del 54 al 95 % |
| Los pasos de tubo casi cortan el puente central: uno sobresale del canto y otro deja una piel de 0,1 mm | P10 | El puente crece 2 mm por delante sólo junto a los pasos; detrás, la piel se convierte en una muesca abierta | Pared de 0 y 0,1 mm → 1,4 mm y muesca con 1 mm de pared; sección de 60 → 75 mm² |
| Los pasos de cable de los puentes laterales quedan a 0,5 mm del canto, y en el del lado 2 el paso entra en la ranura de una tuerca | P10 | Los dos puentes crecen 1 mm por fuera y las ranuras del lado 2 se abren en espejo de las del lado 1 | Pared de 0,5 y 0 mm → 1,5 mm |
| En los doce zócalos que sujetan el vidrio, el labio entre la tuerca y el suelo mide 0,4 mm | P10 | La pestaña crece 0,6 mm hacia abajo y la tuerca baja lo mismo | 0,4 → 1 mm |

Cambian 15 piezas impresas: la caja y el conducto de descarga, los cuatro módulos del suelo de la cámara, los tres puentes que tienen pasos y los seis zócalos. El exterior sigue siendo de 400 × 240 × 210 mm, ningún tornillo cambia de sitio y sólo las doce tuercas de los zócalos bajan 0,6 mm. Las otras 60 piezas paramétricas y las 22 mallas de M12 no cambian.

## Cómo se hace

Las configuraciones de P8, P9 y P10 no se tocan. Cada corrección de `data/correcciones-estructurales-p13.json` es una lista de parches —qué cota, de qué configuración, pasa a qué valor— que se aplica a una copia. Las que mueven tuercas las mueven en una copia del catálogo de M12. Con esas copias, el mismo código de P8, P9 y P10 reconstruye las 44 piezas de esos tres candidatos.

Cada corrección retira la declaración del defecto que corrige. Si después queda alguna incidencia de M12 declarada en las copias, el flujo se detiene; y si un defecto sigue presente, las comprobaciones de P8, P9 y P10, que ahora no lo encuentran declarado, lo rechazan.

Además, cada corrección declara qué piezas cambia y en qué zonas. El flujo reconstruye las 44 piezas antes y después y exige tres cosas: que ninguna pieza no declarada cambie, que cada pieza declarada cambie, y que la diferencia entre antes y después quede dentro de sus zonas.

### Las decisiones de diseño

- **Tuercas de la descarga.** El tornillo entra desde la base, por debajo; la tuerca carga contra los 3,4 mm de orejeta que tiene encima. En M12 el alojamiento se abría hacia arriba, pero la pared de la pieza sigue por encima de él. P13 cambia la entrada a una ranura lateral, como la de los receptores de puentes y zócalos de M1. La ranura atraviesa la pared exterior; con la tuerca puesta, ésta tapa la ventana a 1,15 mm de la cara.
- **Resaltes del registro.** Pueden crecer por los lados exteriores de la abertura, pero no libremente: por detrás está el puente central, a 2 mm, y por el lado izquierdo, la junta con el módulo vecino del suelo, en X = 133,53 mm. Los resaltes delanteros crecen 8,2 mm bajo la losa; los traseros, sólo 1,2 mm, y quedan a 0,8 mm del puente. El trasero izquierdo es el más limitado, con un 52 % de unión frente al 50 % que pide el criterio de P9.
- **Huecos heredados.** Los taladros de D1 servían a tubos y luces que M5 y M10 llevaron a otros pasos, y el avellanado era de un peine que M9 retiró. Ninguno de los 18 servicios ni de los pasos registrados los usa: se comprueba con el montaje completo.
- **Puente central y campana.** El puente no puede crecer por detrás: la campana del depósito empieza en su mismo canto, en Y = 133 mm. Una piel de 0,1 mm no se imprime, así que el paso de Y = 129,5 mm pasa a ser una muesca abierta del ancho del paso, con 1 mm de pared como mínimo a su alrededor. Es la única muesca: está declarada en la configuración y se comprueba aparte, con su sonda hasta el canto y sus dos paredes.
- **Zócalos.** Bajo las pestañas no hay nada en el primer milímetro, salvo sus propios tornillos. El tornillo de 8 mm sigue atravesando la tuerca y asoma 0,5 mm por debajo de ella.

## Qué comprueba el flujo

Sobre el montaje completo de 97 piezas, con las 15 corregidas:

- **Montaje.** Ninguna pieza ni componente de referencia choca con otro. Los 18 servicios pasan con su margen; también las cinco boquillas, la captura de sus guías, la campana y el mantenimiento de P4 a P9.
- **P8.** Nueve pasos de aire, 38 asientos y las 34 tuercas de los extremos, que ahora entran todas.
- **P9.** Nueve pasos de servicio, doce aberturas, 94 asientos, 88 apoyos de cabeza completos, diez tuercas libres, doce resaltes unidos, la retirada del registro y de la cubierta, y los seis huecos cerrados. Un testigo dentro de cada hueco debe encontrar material. El de Y = 120 mm se desplaza 2 mm: el de P9 cae en la junta de 0,4 mm entre módulos.
- **P10.** Cuatro pasos por puentes con pared completa y la muesca, diez empalmes, 46 asientos, seis apoyos, 34 tuercas, 34 paredes sobre tuerca de 1 mm o más, doce cuellos de pestaña y los dos asientos del vidrio.
- **Cambios.** Las 15 piezas declaradas cambian sólo dentro de sus zonas; las otras 29 de P8–P10, nada.
- **Exportación.** Cada pieza corregida tiene su STEP, que se recarga como un único sólido válido con el mismo volumen y los mismos límites, y su STL cerrado.

Los criterios son los de P9 y P10, fijados en el código: 0,8 mm de pared (dos líneas de extrusión de 0,4 mm supuestas mientras no haya impresora elegida), 50 % de unión de resalte, 90 % de apoyo de cabeza y 50 % en su propia pieza. Son criterios de cribado digital, no tolerancias de fabricación.

Las pruebas (`tests/correcciones_p13_test.py`) repiten las medidas principales con rayos sobre los STL exportados, sin el código del flujo. Con `--fallos` comprueban además que se rechace cada uno de estos casos, aplicado en una copia temporal:

- un parche sin efecto o con ruta inexistente;
- una declaración que no se retira;
- un labio sin corregir;
- un resalte que no crece;
- ranuras sin espejo;
- un hueco abierto;
- una muesca tapada;
- una tuerca de la descarga sin ranura hasta la cara;
- un cambio fuera de su zona;
- una pieza cambiada sin declarar;
- una fuente alterada;
- y fabricación liberada, que además debe dejar el flujo fallido, sin aprobaciones y con el registro intacto.

## Límites

- **Sólo digital.** Ni rigidez, ni resistencia, ni impresión, ni acceso de herramientas, ni ensayos. Que un labio mida 1 mm no dice que aguante el peso de la cubierta, que sigue sin conocerse.
- **La muesca del puente central.** El tubo pasa por ella sin tocar; que el puente sin la piel trabaje igual no se ha calculado. El tramo de puente a ese lado no sujeta ningún tornillo.
- **Fuga en la descarga.** Las ranuras de las tuercas atraviesan la pared de la caja y del conducto de descarga. La tuerca tapa cada ventana, pero la fuga por sus holguras no se ha evaluado.
- **La caja seca.** `tapa_control` lleva bajo su registro los mismos resaltes sin unión que el registro del suelo, pero sigue siendo una malla M12: se corregirá al migrar la caja seca, como ya pide [P11](56-alojamiento-modular-c3-p11.md).
- **Circuito de aire.** La revisión E1S1 elegida para el aire cambiará la base y las piezas de descarga; P13 corrige las de M12, y lo que enseña sirve para diseñar las nuevas.

## Generación y comprobaciones

```sh
python3 gtwind.py estado
python3 gtwind.py correcciones-estructurales --reproducir
```

Usa `.venv-cad` (CadQuery, trimesh y manifold3d). Las fuentes de P8, P9 y P10 se leen por su huella y no se modifican. `--reproducir` extrae el ZIP en una carpeta temporal, borra lo generado, repite todo y compara el informe, la verificación y las secciones byte a byte.

La entrega deja en `outputs/correcciones-estructurales-p13-20261014/`:

- las 15 piezas corregidas, en STEP y STL;
- las copias corregidas de las configuraciones (`configuraciones-corregidas.json`);
- el informe (`correcciones.md` y `correcciones.json`);
- las secciones antes y después;
- la verificación completa.

## Próximos pasos

1. Llevar estas correcciones a la próxima revisión mecánica de la vitrina, junto con el circuito de aire E1S1.
2. Migrar la caja seca y su tapa como sólidos paramétricos y corregir con ella el registro de `tapa_control`.
3. Con impresora elegida, imprimir cupones de los tres detalles más finos: el labio de 1 mm del zócalo, el resalte trasero izquierdo del registro y la muesca del puente central.
