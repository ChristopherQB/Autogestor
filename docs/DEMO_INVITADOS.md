# AutoGestor · Recorrido de la demo para invitados

## Como visitante

1. Abre la [demo en Render](https://autogestor-lkvy.onrender.com/) y usa el correo y la contraseña de la sección [Acceso para visitantes](../README.md#acceso-para-visitantes).
2. En **Catálogo de vehículos**, abre la ficha de demostración y prueba los filtros en **Buscar vehículos**.
3. Sal de la demo con **Salir** cuando termines.

El catálogo de invitado incluye vehículos publicados y con estado **Disponible** o **Apartado**. La cuenta es de solo lectura. La gestión de inventario, la lista de usuarios y las estadísticas internas se reservan a los roles que tienen esos permisos.

## Como administrador

- Para compartir una ficha ficticia, abre **Inventario de vehículos**, pulsa **Publicar en catálogo** en su tarjeta y confirma.
- Para retirarla del catálogo, pulsa **Quitar del catálogo** en la misma tarjeta. La unidad sigue en el inventario interno.
- Para suspender el acceso de una cuenta de prueba, usa **Usuarios → Desactivar**. Esta acción revoca sus sesiones.

Usa fichas y fotografías de demostración al compartir la aplicación. Las fotos guardadas por AutoGestor son accesibles mediante su URL. [Diseño de almacenamiento](DECISIONES_TECNICAS.md)

## Cómo verificar los permisos sin tocar la demo publicada

En una copia local con las dependencias de desarrollo instaladas, ejecuta:

```sh
python -m pytest -q tests/test_invitado.py
```

La [prueba del invitado](../tests/test_invitado.py) crea datos ficticios y comprueba que el catálogo muestra la ficha publicada, omite las fichas privadas o vendidas y rechaza las escrituras del rol invitado.
