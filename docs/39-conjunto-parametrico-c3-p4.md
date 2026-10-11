# Conjunto paramétrico candidato C3-P4

9 de octubre de 2026. P4 reúne simultáneamente las cinco boquillas P1 y la campana P2 en el montaje nominal M12. **M12/N4 y C3-E1 siguen vigentes.** Es un candidato de integración digital, con niebla OFF y fabricación no liberada.

## Fuentes editables y uso

```sh
python3 gtwind.py estado
python3 gtwind.py conjunto-parametrico --navegador --reproducir
python3 gtwind.py piloto --reproducir
```

El lanzador emplea `.venv-cad` y `cad/requirements-piloto.lock.txt`. No cambia Python global. Los diámetros se resuelven mediante `cad/proyecto.py`: `data/cad-parametrico.json` hereda M12 salvo cambio explícito; CAD y cálculo comparten el orden T1–T5. P4 conserva las cotas exteriores de P1/P2, el margen radial de servicios de 0,2 mm y el muestreo de mantenimiento de 0,25 mm. Son criterios digitales heredados, no tolerancias de fabricación.

`data/conjunto-parametrico-p4.json` fija las fuentes consumidas por SHA-256. El código Python y JSON contienen el historial paramétrico. La carpeta propia `outputs/conjunto-parametrico-p4-20261009/` contiene seis STEP individuales, STL, un STEP de las seis piezas colocadas, un GLB del conjunto, catálogo, análisis de aire seco, visor y comprobaciones. STEP/STL usan mm; GLB usa m y se contrasta convirtiendo explícitamente.

El **STEP del subconjunto contiene sólo seis sólidos analíticos**. Las otras 91 piezas impresas conservan las mallas M12 idénticas y sus transformaciones; no se presentan como CAD paramétrico. El GLB reúne las 97 piezas y todas las referencias de componentes, tornillería, vidrio y recorridos de M12. El catálogo distingue ambos tipos. El visor omite pequeñas fijaciones para facilitar la lectura; el GLB y las comprobaciones las conservan.

## Comprobaciones del candidato

Se recalculan sólidos válidos, STEP recargado, dimensiones, paredes testigo y pasos interiores P1/P2. Se conserva la comparación geométrica frente a M12: límite digital 2,5 % para boquillas de interior igual y 0,5 % para campana. Un cambio explícito de interiores se declara como variante; no acredita el equilibrado anterior.

Se comprueba todo el conjunto simultáneo: pares de piezas impresas, referencias físicas frente a piezas, 18 rutas de servicio con margen radial de 0,2 mm y sondas interiores de las cinco boquillas frente al montaje completo. Los terminales eléctricos declarados se excluyen sólo en su propia ruta, igual que en M12. No se sustituyen boquillas una por una durante la comprobación de coexistencia.

La brida de cada boquilla debe quedar retenida por su guía: un desplazamiento axial testigo de ±0,5 mm debe producir interferencia. Las cinco tapas de guía se comprueban en banco, con tornillo retirado, en 61 posiciones de 0 a 15 mm. La campana se comprueba instalada en el mismo estado de servicio declarado en M12/P2, en 81 posiciones de 0 a 20 mm: suelo, puentes, zócalos y enlaces retirados, fijaciones propias fuera; vaso, bandeja, base y electrónica permanecen. Estos muestreos no son barridos continuos ni validan la desconexión inicial, flexión o mantenimiento físico.

El GLB exportado se recarga y se cotejan identidad de nodos, dimensiones y volúmenes de cada elemento. Se conservan exterior 400 × 240 × 210 mm, 155 fijaciones y cubierta sin marcos superiores. El coche continúa siendo una reserva de espacio, pendiente de medir.

La red recalculada usa cinco salidas simultáneas y las rutas nominales N4/M12. Es aire seco con pérdidas sintéticas: presión disponible medida, aerosol, nivel operativo, condensado y sellado siguen desconocidos. La integración CAD no incorpora a Q3/Q4 ni resuelve sus circuitos pendientes.

## Historial, fallos y reproducción

El paquete ZIP incluye fuentes e inputs suficientes para extraer en una carpeta nueva y ejecutar el mismo comando con el entorno CAD. La reconstrucción borra sus resultados temporales y vuelve a generar sólidos, montaje, interfaces y red; compara el informe geométrico completo y cálculo de aire. STEP puede incluir metadatos variables: se coteja su geometría recargada, no se promete identidad binaria del fichero.

Antes de regenerar se archiva el ZIP anterior con huella. Un fallo durante generación, pruebas, visor o empaquetado elimina paquete y aprobaciones actuales y registra `resultado=fallido`. Una fuente o configuración rechazada antes de resolver la salida segura termina sin alterar entregas anteriores; ninguna prueba antigua acredita el cambio rechazado.

La prueba de reproducción inyecta un fallo únicamente en el generador de una copia temporal, verifica que desaparecen las aprobaciones y conserva el ZIP previo. Los registros reales del proyecto y entradas históricas se contrastan por huella; cero y `null` se conservan en una prueba temporal. No se añaden lecturas ficticias a la entrega.

## Continuación

P4 cierra la coexistencia nominal de las seis reconstrucciones. Para ampliar el CAD editable, migrar distribuidor, guías y piezas restantes manteniendo sus interfaces y evidencias. Para cerrar el módulo húmedo hacen falta medidas de vaso, mecha y transductor, nivel operativo y cable original; después diseñar soporte/deflector y evaluar condensado. Q4 requiere todavía implementar supervisor de rails y cualificador de rearme en un circuito independiente antes de banco. La fabricación y la niebla permanecen sin liberar.
