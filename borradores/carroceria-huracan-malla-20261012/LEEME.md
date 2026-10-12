# Carrocería del Huracán Performante a partir de la malla aportada (12-oct-2026)

Borrador. No está registrado en `data/proyecto-activo.json` ni sustituye el coche supuesto de A12–A14.

## Qué es

- Entrada: `Miniatura-Geometria/huracan/huracan.obj` (malla de terceros del coche real, exportada de Roblox Studio; autor y licencia desconocidos) y la nota de prensa de Lamborghini `Doc6574.pdf`, de donde salen las cotas nominales. Ambas fijadas por huella en `data/huracan-performante-malla.json`.
- Fuente: `cad/carroceria_huracan_malla.py`. Pruebas: `tests/carroceria_huracan_malla_test.py`.
- Salida de esta carpeta: `informe.json`, `silueta.json`, `vistas.png` y el sólido `huracan-performante-1-18.stl` (mm de miniatura; fuera de Git, se regenera).

```bash
.venv-cad/bin/python cad/carroceria_huracan_malla.py borradores/carroceria-huracan-malla-20261012
.venv-cad/bin/python borradores/carroceria-huracan-malla-20261012/vistas.py
.venv-cad/bin/python -m unittest tests.carroceria_huracan_malla_test
```

## Cómo se obtiene el sólido

1. Se descartan las cuatro esferas invisibles de las ruedas (material con opacidad 0,004).
2. La malla viene girada 1,4° y en unidades de juego: se alinea con sus propios neumáticos y se apoya en el suelo.
3. Un único factor de escala iguala su largo al publicado (4506 mm). Ancho y alto no se fuerzan: se comparan.
4. Las 135 superficies abiertas se convierten en un sólido cerrado por vóxeles de 0,4 mm de miniatura: habitáculo y vano motor quedan macizos; pasos de rueda, hueco bajo el alerón y bajos quedan abiertos.
5. Cada rueda apoya en una huella plana (aplastamiento supuesto de 9 mm reales).

## Lo que no es

- No es una medición del coche ni de la miniatura Maisto 31391: `medidas` sigue en `null`.
- La malla se aparta de la ficha del fabricante en el alto (−3,8 %: la carrocería va unos 45 mm reales más baja), la vía delantera (−3,9 %) y el ancho del neumático delantero (igual que el trasero, +25 %). El resto queda dentro del ±1,5 %.
- El sólido engorda hasta 0,4 mm las piezas finas (borde del alerón, espejos) y tiene pequeños resaltes de décimas de milímetro en algunas aristas.
- Comprobación de sólido y de resta del volumen de aire, no validación física.
