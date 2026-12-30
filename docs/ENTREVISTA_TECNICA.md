# Entrevista técnica de AutoGestor

## ¿Qué problema resuelve el proyecto?

Centraliza vehículos, estados, precios y fotografías. Los invitados consultan las unidades publicadas y los administradores gestionan el inventario y las cuentas. Para enseñar la aplicación, abre el catálogo público, aplica un filtro y revisa una ficha. [Recorrido de la demo para invitados](DEMO_INVITADOS.md)

## ¿Qué sucede al listar los vehículos?

FastAPI valida los filtros y la paginación. La dependencia de autenticación resuelve la identidad desde el token y PostgreSQL. El repositorio aplica filtros con parámetros, cuenta las coincidencias y recupera la página ordenada por ID descendente. Carga sus fotografías en conjunto. FastAPI serializa el arreglo y devuelve el total en `X-Total-Count`.

## ¿Qué significa que una consulta sea N+1?

La aplicación puede ejecutar una consulta para los vehículos y después otra por cada colección de fotos. Con `selectinload` el ORM obtiene las imágenes de todos los vehículos de esa página en una consulta agrupada. Cuenta también las consultas de autenticación y del total cuando midas un listado.

## ¿Por qué usar Decimal para dinero?

Un flotante binario aproxima muchas fracciones decimales. Los montos de inventario tienen dos decimales y PostgreSQL los guarda con escala fija. El cambio en Alembic redondea importes históricos para conservarlos en centavos y rechaza valores que no caben. JavaScript convierte los montos a número únicamente para la presentación y el backend calcula los totales.

## ¿Cómo lees y revocas un JWT?

La firma, el emisor, la expiración y los campos obligatorios se validan. `sub` identifica al usuario; `jti` identifica la sesión. PostgreSQL verifica que las dos filas sigan vigentes. Al cerrar sesión se elimina el registro. Al desactivar un usuario se eliminan sus sesiones y un token anterior sigue revocado después de reactivar la cuenta.

## ¿Por qué cambiar localStorage por una cookie?

Una cookie HttpOnly evita que JavaScript lea el contenido de la credencial. Como el navegador adjunta la cookie automáticamente, las escrituras también requieren el encabezado de verificación del mismo origen. En producción la cookie se transmite por HTTPS. Para la API sigue disponible el encabezado Bearer.

## ¿Cómo sabes que el hash no sale en JSON?

Las rutas que devuelven un usuario declaran `UsuarioResponse`. Solo incluye identificador, nombre, email, rol y estado. Las pruebas revisan las claves del alta, listado y actualización. La contraseña se usa únicamente en la validación de entrada y el hash en persistencia y autenticación.

## ¿Qué ocurre si dos administradores suben fotos a la vez?

Ambas operaciones necesitan el bloqueo de la fila del vehículo. La primera comprueba el número de fotos y confirma. La segunda lee el conteo actualizado antes de insertar. Un índice único parcial garantiza que no haya dos portadas aunque se intente escribir fuera del flujo de la aplicación. La prueba PostgreSQL sube doce fotos con un grupo de solicitudes concurrentes.

## ¿Y si Cloudinary falla después de un borrado?

La transacción del catálogo deja guardada una tarea de limpieza. Si la llamada falla, la tarea permanece para reintentar. El borrado del objeto acepta que ya no exista, de modo que un reintento puede terminar correctamente. Para la carga se registra primero una reserva que permite reclamar un archivo si el proceso se interrumpe antes de confirmar la foto.

## ¿Cómo actualizarías una base existente?

Aplicaría Alembic a una copia aislada, confirmaría los precios convertidos y probaría el inventario y las fotos. El arranque aplica `upgrade head` y el flujo anterior no debe servir una versión incompatible mientras cambia el tipo del precio. Antes de actualizar producción revisaría la copia de seguridad y el modo de despliegue. Los tests de integración ya simulan una base con usuarios, importes y portadas históricas.

## ¿Qué significa que CI esté en verde?

Significa que pasaron los trabajos configurados para ese commit. En AutoGestor cubren Ruff, Pytest, PostgreSQL, avisos de dependencias y construcción de la imagen. Un resultado de CI no certifica servicios externos ni sustituye un despliegue de prueba. En Render se puede exigir que CI haya terminado correctamente antes del despliegue automático.

## ¿Qué mejorarías después y cómo lo decidirías?

Mediría primero latencia de listados y fotos, frecuencia de borrados pendientes y fallos de arranque. Si las búsquedas parciales son lentas con datos representativos, revisaría `EXPLAIN` antes de agregar índices. Si un catálogo necesita fotos privadas, incorporaría URLs firmadas. Ya hay una demo de lectura. Una prueba en un entorno de staging permitiría comprobar la integración con Cloudinary.
