# Auditoría técnica de AutoGestor

Revisión local del 14 de diciembre de 2026. Rama `refactor/portfolio-ready` creada desde `02c9c90`, que incorporaba la documentación de pruebas y el código de `origin/main` disponible localmente. La línea base fue de seis pruebas aprobadas. El proyecto ya tenía separación por capas, Argon2, permisos en el servidor, Docker Compose, integración con Cloudinary, volúmenes locales y un workflow básico para PR.

## Hallazgos y prioridades

| Severidad | Estado | Evidencia y corrección |
| --- | --- | --- |
| Alta | Corregido | El listado y la edición administrativa devolvían el objeto ORM con el hash. Ahora usan `UsuarioResponse`. Las pruebas verifican los campos exactos de las respuestas. |
| Alta | Corregido | FastAPI podía reflejar datos de entrada en errores de validación. Se devuelve el campo, el tipo y el mensaje de validación. Se comprobó que el valor descartado no aparece en la respuesta. Los errores de base de datos se registran por tipo de excepción, con un mensaje externo genérico. |
| Alta | Corregido | JWT en localStorage, salida exclusivamente local y ausencia de revocación. La web usa una cookie HttpOnly con encabezado de verificación para escrituras y una configuración del mismo origen. El JWT exige campos de identidad y vigencia. Cerrar sesión o desactivar una cuenta revoca las sesiones en PostgreSQL. |
| Alta | Corregido | Ausencia de límite de intentos de login. Una actualización atómica en base cuenta cinco intentos por IP y correo y cuarenta por IP en una ventana de cinco minutos. Responde con `429` y `Retry-After`. |
| Alta | Corregido | Dos transacciones podían designar dos portadas o exceder el límite de diez fotos. La aplicación bloquea la fila del vehículo, cuenta las fotos bajo el bloqueo y protege la portada única con un índice parcial. El reemplazo de portada y el borrado se confirman juntos. Se probó concurrencia en PostgreSQL. |
| Alta | Corregido | El inventario aceptaba imágenes por contenido y tamaño, pero sin límite explícito de dimensiones ni verificación completa de decodificación. Ahora también valida dimensiones, carga el contenido para detectar archivos dañados y acota el tamaño de la solicitud. |
| Alta | Corregido | La auditoría inicial reportó 44 avisos en `Pillow 12.3.0` y `dnspython 2.8.0`. Se instaló `Pillow 13.0.0` y `dnspython 2.9.2`. El nuevo análisis de las dependencias fijadas no reportó avisos conocidos. |
| Media | Corregido | Una falla de Cloudinary podía dejar objetos sin registro para reintentar. Se guarda `public_id` y se persisten las tareas de limpieza. Se probó un fallo del proveedor y un reintento exitoso con un servicio simulado. |
| Media | Corregido | El arranque usaba `create_all()` como sustituto de migraciones y el precio se guardaba en coma flotante. Alembic versiona el esquema, valida los datos anteriores y cambia el precio a `NUMERIC(14,2)`. Se comprobó una instalación nueva y una actualización con registros existentes. |
| Media | Corregido | Campos compuestos por espacios y rangos invertidos de precio podían llegar a persistencia o a una búsqueda vacía. Se validan nombre, campos de vehículo, escala del precio, kilometraje, estados y rangos. Un email duplicado devuelve `409` y un recurso inexistente devuelve `404`. |
| Media | Corregido | La interfaz descargaba y filtraba hasta 10 000 vehículos al iniciar sesión. El servidor pagina inventario y usuarios, entrega el total filtrado y agrega las estadísticas. `selectinload` carga las fotos de una página de vehículos en conjunto. |
| Media | Corregido | La sección de administración permanecía en el DOM después del cierre de sesión y los botones de fotos podían enviar un formulario. El cierre limpia perfil, listados, detalles y formularios. Los botones llevan tipo explícito. Las solicitudes obsoletas no vuelven a poblar la interfaz. |
| Media | Corregido | Una caída de red podía aparecer como expiración de sesión. La interfaz distingue ambos casos y deja reintentar el cierre si el servidor no lo confirmó. Los envíos se bloquean mientras está pendiente la acción. |
| Media | Corregido | La ruta de fotos mezclaba validación, red y SQL síncrono dentro de un controlador asíncrono. Las rutas se redujeron a HTTP y los controladores síncronos delegan en servicios de almacenamiento y transacciones. |
| Media | Corregido | La configuración inicial del contenedor ejecutaba la app como root y el estado del sistema era estático. Compose ahora verifica `/health`, la aplicación ejecuta con UID 10001 y el panel informa el resultado de la consulta de estadísticas. |
| Media | Pendiente | Falta verificar con una cuenta de staging de Cloudinary y con el proxy de Render. Esto incluye la IP efectiva del limitador, la cookie sobre HTTPS y la ejecución periódica de la limpieza. |
| Media | Pendiente | Las comprobaciones de la rama local aún no han corrido en GitHub Actions ni están verificadas como protección de `main`. Hace falta publicar la rama con autorización y observar el PR y Render antes de considerarla lista para producción. |
| Baja | No aplica | No se habilitó CORS porque la aplicación y la API comparten origen. El acceso de lectura entre usuarios autenticados al inventario común es deliberado. El cambio o borrado de una imagen sí comprueba que pertenezca al vehículo indicado. |
| Baja | No aplica | La gestión de cuentas usa desactivación. Borrar físicamente usuarios que registraron vehículos requeriría otra regla de negocio. |
| Baja | No aplica | No existe una licencia declarada en el repositorio. No se asignó una sin indicación del autor. |

## Seguridad comprobada y alcance

La revisión defensiva incluyó el contrato de respuestas, autenticación, roles, SQL parametrizado, pertenencia de fotos, cookies, escritura entre orígenes y renderizado de valores del inventario. La interfaz escapa los valores interpolados, limita las URLs de fotos y la página tiene una política de contenido para scripts, imágenes y formularios. Esta revisión se centró en el código local y los flujos cubiertos. No reemplaza una auditoría del despliegue.

El recorrido del historial local alcanzable revisó 13 commits y 33 pares únicos de ruta y contenido de texto para patrones comunes de claves, tokens y DSN. Las coincidencias en Compose correspondían a referencias a variables del servicio interno. No aparecieron archivos de credenciales en el historial local consultado. Los valores de archivos de entorno locales y del script personal previo quedan fuera de este análisis. El script no se modificó y quedó excluido de Git y del contexto Docker. Las pruebas y el navegador usaron datos ficticios.

Las fotos son públicas por URL, por decisión de alcance, de acuerdo con el uso anterior de imágenes de catálogo. Los metadatos de la imagen se conservan. Para material interno o fotografías con datos personales haría falta cambiar ese contrato y revisar el almacenamiento privado antes de subirlas.

## Cambios y archivos

| Área | Archivos |
| --- | --- |
| Nuevos de persistencia | `alembic.ini`, `alembic/env.py`, `alembic/script.py.mako`, `alembic/versions/0001_esquema_original.py`, `alembic/versions/0002_integridad_y_sesiones.py` |
| Nuevos de configuración y servicios | `.env.example`, `config.py`, `services/almacenamiento.py`, `services/fotografias.py`, `limpiar_imagenes.py` |
| Nuevos de calidad | `pyproject.toml`, `requirements-dev.txt`, `tests/conftest.py`, `tests/test_portafolio.py`, `tests/test_migraciones.py` |
| Nuevos de documentación | `CHANGELOG.md`, `docs/AUDITORIA_TECNICA.md`, `docs/DECISIONES_TECNICAS.md`, `docs/ENTREVISTA_TECNICA.md`, `docs/capturas/` |
| Modificados de datos y API | `database.py`, `models.py`, `main.py`, `security.py`, `crear_admin.py`, `routes/usuarios.py`, `routes/vehiculos.py`, `schemas/usuarios.py`, `schemas/vehiculos.py`, `services/usuarios.py`, `services/vehiculos.py`, `Repository/usuarios.py`, `Repository/vehiculos.py` |
| Modificados de interfaz | `templates/index.html`, `static/js/app.js`, `static/css/style.css` |
| Modificados de infraestructura y documentación | `.gitignore`, `.dockerignore`, `.env.docker.example`, `.github/workflows/pruebas.yml`, `Dockerfile`, `docker-compose.yml`, `requirements.txt`, `tests/test_seguridad.py`, `README.md`, `INSTRUCCIONES.txt` |

No se eliminaron archivos versionados. `INSTRUCCIONES.txt` remite al README para mantener una sola guía actualizada. Se conservaron el framework, el diseño, las rutas existentes del frontend y los recursos gráficos originales. La respuesta de precio cambia a una cadena decimal y el listado de usuarios aplica paginación por defecto. El frontend se ajustó junto con esos cambios de contrato.

## Verificación

| Comprobación | Resultado local |
| --- | --- |
| Línea base | 6 pruebas aprobadas con SQLite antes de la refactorización |
| Suite SQLite temporal | 25 pruebas aprobadas y 2 omitidas que requieren PostgreSQL |
| Suite PostgreSQL 18 aislado | 27 pruebas aprobadas, incluida la concurrencia y la actualización de una base anterior |
| Cobertura medida con la suite PostgreSQL | 90 % en módulos de aplicación, con ramas incluidas. La métrica no incluye JavaScript, configuración de Compose ni servicios externos. |
| Migraciones | Instalación desde cero, adopción de tablas anteriores, redondeo a centavos, conservación de IDs y portadas, y `alembic check` sin cambios pendientes |
| Calidad | Ruff, formato de Python, sintaxis JavaScript y `git diff --check` |
| Dependencias | `pip-audit --no-deps --disable-pip -r requirements.txt` no reportó avisos conocidos en los paquetes fijados |
| Docker y navegador | Construcción e instalación limpias, contenedores saludables y UID 10001. Edge comprobó alta, filtro, paginación, detalle, edición, fotos, eliminación, gestión de usuarios y cierre. Tres capturas reales con datos ficticios. La sesión y la foto persistieron después de reiniciar solo el contenedor web. |
| CI y producción | Verificación pendiente en GitHub Actions, Render, Neon y Cloudinary reales para esta rama |

Las pruebas nuevas cubren login y límites, cookie, cierre y revocación, no exposición de valores, permisos, validaciones, duplicados, edición y desactivación de usuarios, operaciones de vehículos, filtros, paginación, tamaño y decodificación de fotos, portada y borrado, simulación de Cloudinary y migraciones. La suite de PostgreSQL comprueba que una serie de doce solicitudes concurrentes produzca diez fotos con una sola portada. El entorno de dependencias emitió un aviso de deprecación entre AnyIO y pytest.

## Instalación, actualización y despliegue

La instalación limpia en Docker o Python está en el [README](../README.md). Docker usa dos volúmenes y aplica `alembic upgrade head` antes de servir la aplicación. En una instalación previa, comprueba la versión de PostgreSQL y toma una copia antes de actualizar. Prueba la migración en una copia aislada. Si Alembic detecta importes, nombres, estados o cantidades de imágenes históricos incompatibles, corrige esos registros mediante una operación explícita de datos antes de reintentar. El cambio de tipo y la creación de restricciones pueden bloquear escrituras mientras se aplican. Los tokens emitidos por la versión anterior requieren volver a iniciar sesión.

Si utilizas fotos locales con un volumen creado por la imagen anterior, revisa sus permisos. Si pertenece a root y la nueva aplicación no puede escribir, el operador puede reasignar el volumen al UID y GID 10001 con `docker compose --env-file .env.docker run --rm --no-deps --user 0 web chown -R 10001:10001 /app/static/uploads/vehiculos`. El comando se limita a ese volumen. Verifica el resultado con una foto de prueba en un entorno de staging.

Para Render, confirma los dos checks como obligatorios y selecciona **After CI Checks Pass**. Configura el DSN de Neon con TLS, variables de Cloudinary y `COOKIE_SECURE=true`. Usa `/health` y conserva un procedimiento de reintento para `python limpiar_imagenes.py`. Valida los flujos de inicio y salida, la ficha con fotos y los permisos después del despliegue. Ante una regresión, prioriza diagnosticar en staging y conservar el respaldo. Las migraciones no incluyen un downgrade que quite tablas o columnas. [Configuración de despliegues en Render](https://render.com/docs/deploys)

## Preparación para entrevista y publicación

Los cambios más defendibles son filtrar el hash mediante el contrato de API, explicar la diferencia entre firma y revocación de JWT, justificar los bloqueos de PostgreSQL y mostrar cuándo una transacción necesita una compensación en Cloudinary. [Decisiones técnicas](DECISIONES_TECNICAS.md) · [Preguntas de entrevista](ENTREVISTA_TECNICA.md)

El proyecto es apto para una revisión de portafolio backend junior con evidencia local. La publicación final está condicionada a revisar el diff, observar CI en un PR, verificar los servicios reales de staging y configurar el despliegue. Quedan como límites la paginación por desplazamiento, la caducidad fija de sesión, la ausencia de recuperación de contraseña y la limpieza de archivos mediante un comando operativo. Las cifras de esta auditoría describen el estado local y el alcance de las pruebas ejecutadas.
