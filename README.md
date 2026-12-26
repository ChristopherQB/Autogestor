# AutoGestor

![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-18-4169E1?logo=postgresql)
[![CI en main](https://github.com/ChristopherQB/Autogestor/actions/workflows/pruebas.yml/badge.svg?branch=main)](https://github.com/ChristopherQB/Autogestor/actions/workflows/pruebas.yml)

AutoGestor centraliza el inventario de vehículos de un negocio. El equipo puede consultar unidades, filtrar por estado y precio y ver sus fotografías. Los administradores pueden cambiar el inventario y gestionar el acceso de los empleados.

*AutoGestor is a vehicle inventory web application built with FastAPI and PostgreSQL. It provides role-based access, searchable inventory, image management, and automated tests.*

[Abrir AutoGestor en Render](https://autogestor-lkvy.onrender.com/) · [Ver la API en Swagger](https://autogestor-lkvy.onrender.com/docs) · [Ver capturas](#capturas)

AutoGestor está desplegado en **Render**, con **Neon** para la base de datos PostgreSQL y **Cloudinary** para las fotos. La primera visita puede tardar alrededor de un minuto si Render está reactivando el servicio. Para consultar el inventario se requiere una cuenta. Las capturas se tomaron en local con datos ficticios.

## Acceso para visitantes

Abre [la demo de AutoGestor](https://autogestor-lkvy.onrender.com/) e inicia sesión con esta cuenta de solo lectura.

| Campo | Datos de acceso |
| --- | --- |
| Correo | `invitado@christopherqb.github.io` |
| Contraseña | `AutoDemo2026` |

AutoGestor admite cuentas de **invitado** desde el formulario habitual de inicio de sesión. Una cuenta de invitado puede buscar y abrir vehículos compartidos por administración. Las estadísticas internas, los usuarios y las escrituras quedan reservados a los roles correspondientes.

Para habilitar el acceso en tu instalación, aplica las migraciones, crea la cuenta con rol **Invitado (catálogo)** en **Usuarios** y pulsa **Publicar en catálogo** en los vehículos que quieras compartir. El catálogo incluye unidades publicadas disponibles o apartadas.

## Capturas

![Panel de AutoGestor con estadísticas calculadas sobre datos ficticios](docs/capturas/panel.png)

![Inventario de AutoGestor con controles de paginación](docs/capturas/inventario.png)

[Ver inventario en pantalla móvil](docs/capturas/inventario-movil.png)

## Funcionalidades

- Consulta de vehículos y fotografías, filtros combinados, paginación y estadísticas del inventario.
- Alta, edición y eliminación de vehículos. Hasta diez fotos por unidad y selección de portada.
- Alta, cambio de rol y activación o desactivación de cuentas. El rol usuario permite consultar y el rol administrador permite gestionar el sistema.
- Interfaz HTML, CSS y JavaScript. API FastAPI con Swagger, validación Pydantic, persistencia SQLAlchemy, migraciones Alembic y pruebas Pytest.
- PostgreSQL local o Neon. Fotografías en un volumen local o en Cloudinary. Empaquetado con Docker y despliegue compatible con Render.

## Arquitectura

```mermaid
flowchart LR
    Web["Navegador · HTML, CSS y JS"] --> Routes["FastAPI · rutas y esquemas"]
    API["Cliente API · Bearer"] --> Routes
    Routes --> Security["Autenticación y autorización"]
    Routes --> Services["Servicios · reglas y transacciones"]
    Security --> PG[("PostgreSQL / Neon")]
    Services --> Repo["Repositorios · SQLAlchemy"]
    Repo --> PG
    Services --> Fotos["Almacenamiento local / Cloudinary"]
    Alembic["Alembic · migraciones"] --> PG
```

```mermaid
erDiagram
    USUARIOS ||--o{ VEHICULOS : registra
    USUARIOS ||--o{ SESIONES : abre
    VEHICULOS ||--o{ VEHICULO_IMAGENES : contiene
    USUARIOS {
        int id PK
        string email UK
        string rol
        bool activo
    }
    VEHICULOS {
        int id PK
        int usuario_id FK
        decimal precio
        string estado
    }
    VEHICULO_IMAGENES {
        int id PK
        int vehiculo_id FK
        string public_id
        bool principal
    }
    SESIONES {
        string id PK
        int usuario_id FK
        bigint expira
    }
    INTENTOS_LOGIN {
        string clave PK
        bigint ventana
        int cantidad
    }
    BORRADOS_IMAGEN_PENDIENTES {
        int id PK
        string url
        string public_id
        bigint disponible_en
    }
```

| Ruta del repositorio | Responsabilidad |
| --- | --- |
| `main.py`, `config.py`, `database.py`, `security.py` | Arranque, configuración, sesiones SQLAlchemy y autorización |
| `routes/`, `schemas/` | Contrato HTTP y validación |
| `services/`, `Repository/` | Reglas de negocio, persistencia y almacenamiento |
| `models.py`, `alembic/` | Modelos y evolución del esquema |
| `templates/`, `static/` | Interfaz y recursos |
| `tests/`, `.github/workflows/` | Pruebas y comprobaciones de CI |
| `docs/` | Decisiones, auditoría y preparación para entrevistas |

## Inicio con Docker

Necesitas Git, Docker y Docker Compose v2.

1. Copia `.env.docker.example` a `.env.docker`. Define una contraseña de PostgreSQL y una clave aleatoria de al menos 32 bytes. Puedes generar la clave localmente con `python -c "import secrets; print(secrets.token_hex(32))"`. El almacenamiento local no requiere Cloudinary.
2. Construye y arranca los servicios. La aplicación aplica las migraciones al iniciar.
3. Crea el primer administrador desde la consola. El comando solicita y confirma la contraseña de forma interactiva.

```bash
docker compose --env-file .env.docker up --build -d --wait
docker compose --env-file .env.docker exec web python crear_admin.py --nombre "Admin local" --email admin@example.com
```

[Aplicación local](http://127.0.0.1:8000/) · [Swagger local](http://127.0.0.1:8000/docs) · [Estado del servicio](http://127.0.0.1:8000/health)

Usa `docker compose --env-file .env.docker down` para detener los servicios conservando los volúmenes. En una instalación existente con almacenamiento local comprueba que el volumen de fotos permita escritura al UID `10001`, que usa el contenedor. [Actualización de una instalación existente](docs/AUDITORIA_TECNICA.md#instalación-actualización-y-despliegue)

## Inicio con Python

Necesitas Python 3.13 y un PostgreSQL local o de desarrollo accesible. Crea un entorno virtual, actívalo y copia `.env.example` a `.env`. Ajusta la conexión y la clave JWT. Usa una base local dedicada para desarrollo.

```bash
python -m venv .venv
# Activa el entorno. PowerShell usa .venv\Scripts\Activate.ps1 y Bash usa source .venv/bin/activate.
python -m pip install -r requirements.txt
python -m alembic upgrade head
python crear_admin.py --nombre "Admin local" --email admin@example.com
python -m uvicorn main:app --reload
```

### Configuración

| Variable | Uso |
| --- | --- |
| `DATABASE_URL` | DSN de PostgreSQL. Ejemplo de formato `postgresql+psycopg://usuario:CAMBIAR@127.0.0.1:5432/backend`. Compose usa `POSTGRES_HOST`, `POSTGRES_DB`, `POSTGRES_USER` y `POSTGRES_PASSWORD`. |
| `SECRET_KEY` | Clave de firma aleatoria de al menos 32 bytes. Mantén una clave por entorno. |
| `COOKIE_SECURE` | `false` en HTTP de desarrollo. Configura `true` cuando sirvas la aplicación con HTTPS. |
| `IMAGE_STORAGE` | `local` para el volumen de desarrollo o `cloudinary` para almacenamiento externo. |
| `UPLOAD_DIR` | Ruta opcional de las fotografías locales. |
| `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET` | Configuración del proveedor cuando se activa Cloudinary. |
| `APP_PORT` | Puerto local que publica Docker Compose. El predeterminado es `8000`. |

## API y permisos

| Endpoint | Acceso y uso |
| --- | --- |
| `GET /health` | Público. Comprueba la conexión a la base de datos. |
| `POST /login` | Obtiene un token Bearer para clientes de la API. |
| `POST /sesion` | Inicia sesión web con cookie HttpOnly. |
| `GET /usuarios/me`, `POST /logout` | Consulta el perfil o revoca la sesión actual. |
| `GET /vehiculos`, `GET /vehiculos/{id}`, `GET /vehiculos/estadisticas` | Consulta autenticada. El listado acepta `marca`, `modelo`, `precio_min`, `precio_max`, `estado`, `pagina` y `limite`. |
| `POST /vehiculos`, `PUT /vehiculos/{id}`, `DELETE /vehiculos/{id}` | Alta, edición y baja de vehículos para administradores. |
| `POST /vehiculos/{id}/imagenes`, `DELETE /vehiculos/{id}/imagenes/{imagen_id}`, `PUT /vehiculos/{id}/imagenes/{imagen_id}/principal` | Gestiona fotografías y portada. Requiere administrador. |
| `GET /usuarios`, `POST /usuarios`, `PATCH /usuarios/{id}` | Lista, crea o modifica cuentas. Requiere administrador. |

Los listados devuelven un arreglo y el encabezado `X-Total-Count` con el total filtrado. Los precios en las respuestas son cadenas decimales con precisión monetaria. Las lecturas del navegador y la API comparten los mismos permisos. Las escrituras autenticadas por cookie requieren el encabezado `X-AutoGestor-Request: 1` y se sirven desde el mismo origen.

Para ver la primera página de vehículos disponibles de una marca, consulta `GET /vehiculos?marca=Toyota&estado=disponible&pagina=1&limite=12` con una sesión válida.

## Pruebas y CI

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m pip_audit --no-deps --disable-pip -r requirements.txt
```

Para verificar migraciones y concurrencia, configura `AUTOGESTOR_TEST_DATABASE_URL` con un PostgreSQL de prueba en localhost y una base llamada `autogestor_test`. Pytest usa un esquema independiente por corrida.

```bash
python -m pytest -q --cov --cov-report=term-missing
```

La verificación local dio **27 pruebas aprobadas en PostgreSQL 18 y 90 % de cobertura** del backend, con ramas incluidas. SQLite aprobó 25 pruebas y omitió dos que requieren PostgreSQL. GitHub Actions ejecuta las comprobaciones en PR y cambios a `main`. El badge muestra el estado del workflow publicado en esa rama. [Pruebas y revisión técnica](docs/AUDITORIA_TECNICA.md#verificación)

## Migraciones y Render

Alembic adopta el esquema de la versión anterior, verifica datos antes de cambiar el tipo de precio y conserva las fotografías. Para una actualización, haz una copia y prueba `alembic upgrade head` en esa copia antes de ejecutar el despliegue. El primer inicio con esta versión requiere volver a autenticar a los usuarios.

En Render configura `DATABASE_URL` de Neon con TLS, `SECRET_KEY`, `COOKIE_SECURE=true` e `IMAGE_STORAGE=cloudinary` con las variables correspondientes. Usa `/health` como ruta de salud. Si usas el runtime Python, instala con `pip install -r requirements.txt` y usa el comando de inicio siguiente. La imagen Docker ya contiene esa secuencia.

```bash
alembic upgrade head && uvicorn main:app --host 0.0.0.0 --port "$PORT"
```

Configura los checks `calidad` y `postgres` como requeridos para integrar a `main` y selecciona **After CI Checks Pass** en Render cuando el workflow esté publicado. [Despliegues en Render](https://render.com/docs/deploys) · [Health checks en Render](https://render.com/docs/health-checks)

## Decisiones y límites

Las fotos de inventario son públicas por URL. Usa fotografías de catálogo sin datos personales. Las altas y las bajas requieren administración. PostgreSQL decide el estado del catálogo y los borrados del proveedor se reintentan con `python limpiar_imagenes.py`. Configura una ejecución periódica en el entorno que tenga acceso a la base y al almacenamiento.

El catálogo usa paginación por desplazamiento. Las sesiones duran 30 minutos y no se renuevan en segundo plano. Entre las siguientes mejoras están una demo de solo lectura con datos ficticios, recuperación de contraseña y una prueba de Cloudinary en un entorno de staging. [Decisiones técnicas](docs/DECISIONES_TECNICAS.md) · [Guía de entrevista](docs/ENTREVISTA_TECNICA.md)

**Autor.** Christopher, Ingeniería en Sistemas Computacionales. [GitHub](https://github.com/ChristopherQB)
