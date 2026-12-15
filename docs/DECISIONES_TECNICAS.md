# Decisiones técnicas de AutoGestor

## FastAPI y límites del monolito

FastAPI permite declarar parámetros, esquemas y dependencias de permisos en cada ruta y publicar la descripción OpenAPI desde esas declaraciones. Una solicitud pasa por los límites de tamaño, el enrutamiento y la validación. En las rutas privadas, las dependencias verifican la sesión y el rol antes de ejecutar la operación. Pydantic valida la entrada y selecciona los campos públicos de la respuesta.

Se conservó el monolito por capas. Las rutas manejan HTTP. Los servicios ejecutan reglas y coordinan las transacciones. Los repositorios contienen las consultas SQLAlchemy que vale la pena reutilizar. La aplicación sirve su propio frontend y eso simplifica la autenticación web y el despliegue. Mantener el directorio histórico `Repository/` evitó cambiar las importaciones por un cambio cosmético.

## PostgreSQL y SQLAlchemy

PostgreSQL ofrece transacciones, relaciones, bloqueos por fila e índices parciales. SQLAlchemy mapea las filas a objetos y entrega una sesión por solicitud. La sesión envía cambios a la base con `flush`, hace la operación visible con `commit` y permite `rollback` si falla. En los listados, `selectinload` carga las fotos de una página de vehículos en conjunto y evita una consulta de imágenes por tarjeta.

El precio se valida como `Decimal` y se guarda en `NUMERIC(14,2)`. La API representa el decimal mediante una cadena. Al migrar precios históricos en coma flotante, PostgreSQL redondea a centavos. La migración rechaza datos que quedarían fuera de rango y deja los IDs y relaciones existentes intactos. La base impone también las reglas de precio, año, kilometraje, estado y portada única.

## Identidad, roles y cierre de sesión

La contraseña se verifica con Argon2. El JWT HS256 contiene emisor, ID de usuario, emisión, expiración e ID de sesión. La autorización valida la firma y los campos obligatorios y consulta la cuenta y su sesión en PostgreSQL. Los roles se leen de la cuenta vigente, por lo que un cambio entra en vigor con los tokens existentes. Desactivar una cuenta elimina sus sesiones en la transacción de actualización. La revocación por cierre de sesión elimina la fila del JWT.

El navegador usa una cookie HttpOnly, SameSite Strict y Secure en HTTPS. Para escrituras con cookie, se exige un encabezado personalizado que un origen externo no puede agregar desde un formulario y que necesita una autorización CORS para una petición JavaScript externa. AutoGestor sirve la aplicación y la API en el mismo origen. Los clientes de Swagger y de la API conservan Bearer. Los modelos de salida y el tratamiento de errores de validación mantienen los hashes y los valores de entrada descartados fuera de las respuestas.

Se eligió persistir sesiones y el límite de login en PostgreSQL para compartirlos entre instancias del mismo monolito. El límite cuenta cinco intentos por par IP-correo y cuarenta por IP en cinco minutos, incluidos intentos correctos. Detrás de un proxy, la precisión por IP depende de que el servidor confíe únicamente en el proxy administrado. No se leen directamente encabezados de IP enviados por el cliente. [Gestión de sesiones según OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)

## Fotografías y transacciones

La carga valida bytes, dimensiones, formato y contenido decodificado. Las diez fotos se controlan al bloquear la fila del vehículo y contar sus fotos dentro de la transacción. Dos escrituras del mismo vehículo esperan su turno. El índice parcial admite una sola foto marcada como principal. Si se borra la portada, el borrado y la promoción de su reemplazo se confirman juntos.

Una transacción de PostgreSQL no puede confirmar una llamada a Cloudinary. Antes de guardar un archivo se registra una reserva de limpieza con su identificador. Al confirmar la foto se elimina esa reserva en la misma transacción. Al borrar una foto se registra su limpieza junto con el cambio del catálogo. El proceso intenta eliminar el objeto inmediatamente y conserva la tarea si el proveedor falla. `python limpiar_imagenes.py` reintenta tareas disponibles. El almacenamiento local usa los mismos flujos y Cloudinary devuelve un `public_id` que se guarda junto a la URL. Las fotos heredadas en Cloudinary usan la ruta histórica para recuperar su identificador.

Las imágenes de catálogo son públicas por URL, incluso cuando la ficha exige sesión. Es una decisión de alcance para fotografía comercial. Imágenes con datos personales o material interno requerirían otro requisito, un proveedor privado y URLs firmadas.

## Paginación y estadísticas

El panel consulta un resumen de PostgreSQL. El inventario obtiene una página y las búsquedas envían filtros a la API. `X-Total-Count` permite mostrar la paginación conservando el arreglo JSON del contrato anterior. Se eligió desplazamiento porque permite saltar entre páginas sin introducir cursores. En catálogos con mucha escritura, los registros pueden moverse entre páginas. La búsqueda parcial puede necesitar un índice especializado si mediciones con datos reales lo justifican.

## Docker, migraciones y CI

Docker instala dependencias fijadas y arranca como un usuario sin privilegios. Compose proporciona volúmenes para PostgreSQL y fotos locales y espera comprobaciones de salud. Alembic aplica cambios versionados antes de arrancar la aplicación. En PostgreSQL un bloqueo transaccional evita migraciones simultáneas. Las pruebas de integración usan PostgreSQL aislado y hacen una instalación limpia y una actualización con datos históricos. SQLite permite pruebas rápidas de los contratos de la API.

GitHub Actions ejecuta Ruff, pruebas, auditoría de dependencias y construcción de la imagen. La protección de rama y el modo de despliegue se configuran en GitHub y Render. El modo de producción usa Cloudinary para conservar fotos fuera del contenedor. El reintento periódico de limpieza necesita una configuración operativa. Las pruebas locales usan un proveedor simulado para evitar credenciales de producción.
