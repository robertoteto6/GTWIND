# A13-C3 · Revisión candidata del circuito de aire

Estado: **APROBADO**.

M12/N4 y E1 siguen vigentes. Fabricación sin liberar; niebla OFF. Diseño seleccionado: ninguno. Las variantes son volúmenes de paso candidatos: no hay piezas diseñadas ni encaje comprobado.

Cribado comparativo a 0,3 m/s equivalentes, coche supuesto HISTORICA, kOmegaSST, malla gruesa y 800 iteraciones. Caudal impuesto en la descarga y presión total ambiente en la entrada; sin zona de fuerza. Todas las variantes comparten malla, numérica y caudales N4; sólo se interpretan diferencias.

## Resultado

| Variante | Presión necesaria (Pa) | Respecto a M12 | Retroceso medio junto al coche | Caudal por el tercio inferior | Régimen estimado para 0,30 m/s |
|---|---:|---:|---:|---:|---:|
| REF · M12 registrado | 71,5 ± 1,3 | control | 41 % | -40 % | 114 % |
| E1 · Entrada frontal directa | 51,4 ± 0,91 | 72 % | 6,6 % | 28 % | 99 % |
| S1 · Salida a todo el ancho | 39,4 ± 0,19 | 55 % | 44 % | -34 % | 88 % |
| E1S1 · Entrada frontal y salida ancha | 14,2 ± 0,12 | 20 % | 6,4 % | 29 % | 58 % |

Presión necesaria: presión estática media en la descarga con caudal impuesto, media de la ventana final; ± es media oscilación. Retroceso: fracción del área de seis secciones de cámara con velocidad contraria. Tercio inferior: parte del caudal neto que pasa por el tercio bajo de la cámara, donde está el coche; un valor negativo indica corriente invertida. El régimen del ventilador es una estimación supuesta sobre dos cifras nominales del fabricante, sin curva instalada: por encima del 100 % el objetivo no se alcanza.

## Dónde se pierde la presión

| Variante | Hasta la cámara (Pa) | En la cámara (Pa) | Desde la rejilla (Pa) |
|---|---:|---:|---:|
| REF | 21,8 | 4,72 | 45 |
| E1 | 0,212 | 0,167 | 51 |
| S1 | 21,9 | 4,39 | 13,1 |
| E1S1 | 0,212 | 0,149 | 13,8 |

Descensos de presión total ponderada por caudal entre cortes interpolados; la suma coincide con la presión necesaria por construcción del último tramo. El caudal de esos cortes se aparta hasta un 15 % del impuesto, así que el reparto por tramos es orientativo; la presión necesaria se lee en la frontera de descarga y no depende de ellos. El corte no pudo triangular 97 celdas poliédricas entre todas las lecturas (registro-vtk.log), de unas 700 000 por malla.

## Secciones de paso mínimas (CAD, cm²)

| Variante | subida | colector_frontal | panal | camara | rejilla | descenso | colector | garganta | descarga |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| REF | 34,3 | 20,8 | 163 | 263 | 76 | 22,1 | 31,5 | 98,4 | 24,8 |
| E1 | — | — | 160 | 263 | 76 | 22,1 | 31,5 | 98,4 | 24,8 |
| S1 | 34,3 | 20,8 | 163 | 263 | 126 | 44 | 46,9 | 98,4 | 42,4 |
| E1S1 | — | — | 160 | 263 | 126 | 44 | 46,9 | 98,4 | 42,4 |

La cámara libre mide 263 cm². Un guion indica que la variante no tiene ese tramo.

## Qué cambiaría en el montaje

- **E1 · Entrada frontal directa:** 6 piezas M12 afectadas (conducto_entrada_1, conducto_entrada_2, tapa_entrada_1, tapa_entrada_2, plenum_entrada_1, plenum_entrada_2); 0 herrajes retirados del paso y 8 que quedarían dentro; 0 reservas de recorridos, conectores o módulos atravesadas.
- **S1 · Salida a todo el ancho:** 10 piezas M12 afectadas (base_3_1, base_3_2, suelo_camara_3_1, suelo_camara_3_2, pared_salida_1_1, pared_salida_1_2, rejilla_salida_vertical, cuello_colector_ventilador, caja_descarga_ventilador, conducto_descarga); 8 herrajes retirados del paso y 28 que quedarían dentro; 0 reservas de recorridos, conectores o módulos atravesadas.
- **E1S1 · Entrada frontal y salida ancha:** 16 piezas M12 afectadas (base_3_1, base_3_2, suelo_camara_3_1, suelo_camara_3_2, conducto_entrada_1, conducto_entrada_2, tapa_entrada_1, tapa_entrada_2, pared_salida_1_1, pared_salida_1_2, rejilla_salida_vertical, cuello_colector_ventilador, caja_descarga_ventilador, conducto_descarga, plenum_entrada_1, plenum_entrada_2); 8 herrajes retirados del paso y 36 que quedarían dentro; 0 reservas de recorridos, conectores o módulos atravesadas.

Los herrajes que quedan dentro del paso se conservan como obstáculos en el cálculo. Recortar una pieza en el cálculo no es rediseñarla: uniones, juntas, impresión y mantenimiento siguen sin resolver.

## Alcance

Diferencia de presión declarable frente a M12 (mayor que 5 veces la oscilación observada en los campos guardados): E1, S1, E1S1. Una sola malla gruesa, sin contraste de mallas; residuos registrados sin criterio; juntas cerradas idealmente; ventilador sin palas ni curva; coche de forma supuesta; sin aerosol, gotas ni visibilidad. No sustituye la campaña A12 ni un ensayo.

## Siguiente paso propuesto

Elegir qué variante desarrollar. Después: CAD de las piezas afectadas con comprobación de encaje, servicios y mantenimiento, y repetición del cálculo con contraste de mallas antes de proponer una revisión de montaje.
