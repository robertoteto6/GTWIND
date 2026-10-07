# C3-M11 · Montaje y cableado

Nano ESP32 desmontable dentro de la caja seca; N16R8 externa para banco. Exterior, vidrio, cinco boquillas y seis tubos M10 conservados.

[Abrir visor sin conexión](visor-vitrina.html) · [Guía completa](../../docs/28-electronica-compacta-c3.md) · [Conexiones](../c3-electronica-20261006/conexiones.md) · [Paquete](../c3-electronica-20261006/gtwind-c3-e1-m11.zip).

97 STL de montaje, 155 pares M3 y 89 STL idénticos a M10. Doce rutas eléctricas y seis tubos pasan espacio nominal y galga radial adicional de 0,2 mm. Dos tapas de registro, extracción rígida del Nano y acceso de herramienta a cuatro cierres LED se comprueban en estados de servicio explícitos. No están comprobadas la desconexión inicial del arnés, su flexión, las fuerzas ni los radios comerciales mínimos.

El visor abre inicialmente el detalle del control con las tapas de acceso ocultas. «Mostrar tapas de acceso» y «Mostrar fusibles» cambian la vista; son controles de visualización, no una secuencia automática de mantenimiento. La tabla permite seleccionar cada ruta y consultar longitudes de eje. Los mazos ramificados suman varios tramos y no son un único hilo.

- `3d/*.stl`: unidades mm; montaje y colocaciones en `catalogo.json`.
- `3d/vitrina-ensamblada.glb`: unidades m, incluye referencias y cableado.
- `piezas.csv` y `fijaciones.csv`: cantidades y herrajes.
- `recorridos.csv`: longitudes calculadas y reservas propuestas; columna de corte vacía.
- `verificacion-montaje.json`: interferencias, contactos terminales y precondiciones de servicio.
- `verificacion-visor.json`: navegador sin red, controles y tamaños.

Retirada del Nano: equipo sin tensión ni USB, vidrio/coche fuera; primero registros abiertos, después bandeja/fusibles, USB, DCTRL y mazos declarados fuera/apartados. Movimiento rígido +Z22, +X20, +Y35, +Z70 mm. No se ha validado cómo se apartan inicialmente esos mazos.

Las envolventes de conectores, zócalos y cables son candidatas y requieren medición. Se mantiene intacto el cable original del transductor Grove. Sin cortes de cable, impresión ni fabricación liberados.
