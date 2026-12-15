import os
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

TEMPORAL = TemporaryDirectory(prefix="autogestor-qa-")
RUTA_TEMP = Path(TEMPORAL.name)
URL_POSTGRES = os.getenv("AUTOGESTOR_TEST_DATABASE_URL")
if URL_POSTGRES:
    url = make_url(URL_POSTGRES)
    if (
        url.get_backend_name() != "postgresql"
        or url.host not in {"127.0.0.1", "localhost"}
        or url.database != "autogestor_test"
    ):
        raise RuntimeError("Las pruebas PostgreSQL requieren una base aislada autogestor_test en localhost")
    esquema = "qa_" + uuid4().hex
    motor_preparacion = create_engine(url)
    with motor_preparacion.begin() as conexion:
        conexion.execute(text(f"CREATE SCHEMA {esquema}"))
    motor_preparacion.dispose()
    os.environ["DATABASE_URL"] = url.update_query_dict(
        {"options": f"-csearch_path={esquema}"}
    ).render_as_string(
        hide_password=False,
    )
else:
    os.environ["DATABASE_URL"] = f"sqlite:///{(RUTA_TEMP / 'pruebas.db').as_posix()}"
os.environ["SECRET_KEY"] = "clave-aleatoria-ficticia-exclusiva-para-pytest"
os.environ["IMAGE_STORAGE"] = "local"
os.environ["UPLOAD_DIR"] = str(RUTA_TEMP / "fotos")
os.environ["COOKIE_SECURE"] = "false"


def pytest_sessionstart(session):
    import models  # noqa: F401
    from database import Base, engine

    if URL_POSTGRES:
        from alembic.config import Config

        from alembic import command

        command.upgrade(Config("alembic.ini"), "head")
    else:
        Base.metadata.create_all(engine)


def pytest_sessionfinish(session, exitstatus):
    from database import engine

    engine.dispose()
    TEMPORAL.cleanup()


@pytest.fixture
def cliente():
    from fastapi.testclient import TestClient

    from main import app

    with TestClient(app, client=(str(uuid4()), 12345)) as cliente_http:
        yield cliente_http


@pytest.fixture
def credenciales():
    from database import SessionLocal
    from models import Usuario
    from security import hash_password

    def crear(rol="usuario", activo=True):
        email = f"qa-{uuid4().hex}@example.com"
        contraseña = "contraseña-ficticia"
        with SessionLocal() as db:
            usuario = Usuario(
                nombre="Cuenta QA", email=email, contraseña=hash_password(contraseña), rol=rol, activo=activo
            )
            db.add(usuario)
            db.commit()
            usuario_id = usuario.id
        return usuario_id, {"email": email, "contraseña": contraseña}

    return crear


@pytest.fixture
def admin(cliente, credenciales):
    _, datos = credenciales("admin")
    token = cliente.post("/login", json=datos).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def datos_vehiculo():
    return {"marca": "Marca QA", "modelo": "Prueba", "año": 2025, "precio": "245000.49"}
