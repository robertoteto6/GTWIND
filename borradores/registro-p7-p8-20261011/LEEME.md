# Registro de C3-P7 y C3-P8: aplicado

11 de octubre de 2026. Esta carpeta es un antecedente. El registro que preparaba **ya se aplicó** ese mismo día, al terminar el cálculo A13, y las dos entregas están en `outputs/mastiles-parametricos-p7-20261011/` y `outputs/extremos-parametricos-p8-20261011/`. M12/N4 y C3-E1 siguen vigentes; fabricación no liberada y niebla OFF.

## Por qué existió

Registrar un candidato modifica `gtwind.py`, `data/proyecto-activo.json` y `docs/00-versiones-y-nomenclatura.md`. Los estudios de aire A12 y A13 fijan esos tres archivos por huella y fallan si cambian durante su ejecución. Mientras A13 calculaba, P7 y P8 se desarrollaron como archivos nuevos y el registro se dejó en `registrar.py`.

## Qué contiene

- `registrar.py`: las ediciones aplicadas. Cada paso busca un ancla exacta y repetirlo no duplica nada; ejecutarlo ahora sólo informa de que todo estaba hecho.
- `evidencia-copia/`: informes y vistas del ensayo previo en una copia aislada del repositorio. No son la entrega.

## Qué pasó al aplicarlo

Los dos flujos se generaron y comprobaron en el proyecto con visor y reconstrucción desde ZIP. `estado` marcó A13 como desactualizado, porque habían cambiado justo los tres archivos anteriores. Se repitió `revision-circuito`: reutilizó por huella las cuatro mallas y soluciones, dio la misma comparación y archivó el paquete anterior en `outputs/historico/`. A12 ya estaba desactualizado y sigue sin resultado aprobado.

Guías: [P7](../../docs/48-mastiles-parametricos-c3-p7.md) · [P8](../../docs/49-extremos-parametricos-c3-p8.md).
