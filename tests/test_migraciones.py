from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text

from database import engine


@pytest.mark.postgres
def test_adoptar_base_original_con_datos_y_preservar_registros():
    if engine.dialect.name != "postgresql":
        pytest.skip("Requiere PostgreSQL")
    from alembic.config import Config

    from alembic import command

    esquema = "legacy_" + uuid4().hex
    with engine.begin() as conexion:
        conexion.execute(text(f"CREATE SCHEMA {esquema}"))
    motor = create_engine(engine.url.update_query_dict({"options": f"-csearch_path={esquema}"}))
    try:
        with motor.connect() as conexion:
            configuracion = Config("alembic.ini", attributes={"connection": conexion})
            command.upgrade(configuracion, "0001")
            with conexion.begin():
                conexion.execute(
                    text(
                        """INSERT INTO usuarios (nombre,email,contraseña,rol)
                       VALUES ('QA','migracion@example.com','valor-ficticio','admin')""",
                    )
                )
                conexion.execute(
                    text(
                        """INSERT INTO vehiculos (marca,modelo,año,precio,kilometraje,color,estado,usuario_id)
                       VALUES ('QA','A',2025,99.995,0,'Azul','disponible',1)""",
                    )
                )
                conexion.execute(
                    text(
                        """INSERT INTO vehiculo_imagenes (vehiculo_id,url,principal)
                       VALUES (1,'foto-uno',true),(1,'foto-dos',true)""",
                    )
                )
            command.stamp(configuracion, "base")
            command.upgrade(configuracion, "head")
            command.check(configuracion)
            fila = conexion.execute(text("SELECT id, precio, creado_en FROM vehiculos")).one()
            assert fila.id == 1
            assert str(fila.precio) == "100.00"
            assert fila.creado_en is not None
            assert conexion.execute(
                text(
                    "SELECT url, principal FROM vehiculo_imagenes ORDER BY id",
                )
            ).all() == [("foto-uno", True), ("foto-dos", False)]
            assert conexion.scalar(text("SELECT count(*) FROM usuarios")) == 1
    finally:
        motor.dispose()
