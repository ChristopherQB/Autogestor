from contextlib import nullcontext

import models  # noqa: F401
from alembic import context
from database import Base, engine


def ejecutar_migraciones():
    existente = context.config.attributes.get("connection")
    with nullcontext(existente) if existente is not None else engine.connect() as conexion:
        if conexion.dialect.name != "postgresql":
            raise RuntimeError("Las migraciones de AutoGestor requieren PostgreSQL")
        context.configure(connection=conexion, target_metadata=Base.metadata, compare_type=True)
        with context.begin_transaction():
            # Evita ejecuciones simultáneas contra la misma base.
            conexion.exec_driver_sql("SELECT pg_advisory_xact_lock(157204761)")
            context.run_migrations()


if context.is_offline_mode():
    raise RuntimeError("Usa una conexión de PostgreSQL. La adopción inicial verifica el esquema existente.")
ejecutar_migraciones()
