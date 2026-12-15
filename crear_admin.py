"""Crea el primer administrador desde la consola del servidor."""

from argparse import ArgumentParser
from getpass import getpass

from pydantic import ValidationError
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError

from database import SessionLocal
from models import Usuario
from schemas.usuarios import UsuarioCreate
from services.usuarios import crear_usuario


def main() -> int:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--nombre", required=True)
    parser.add_argument("--email", required=True)
    args = parser.parse_args()

    password = getpass("Contraseña del administrador: ")
    if password != getpass("Confirma la contraseña: "):
        parser.exit(1, "Las contraseñas no coinciden.\n")

    try:
        admin = UsuarioCreate(nombre=args.nombre.strip(), email=args.email, contraseña=password, rol="admin")
    except ValidationError as error:
        campos = ", ".join(str(item["loc"][0]) for item in error.errors())
        parser.exit(1, f"Revisa estos campos: {campos}.\n")

    try:
        with SessionLocal() as db:
            # Serializa ejecuciones simultáneas en el PostgreSQL de la aplicación.
            if db.get_bind().dialect.name == "postgresql":
                db.execute(text("LOCK TABLE usuarios IN SHARE ROW EXCLUSIVE MODE"))

            if db.scalar(select(Usuario.id).where(Usuario.rol == "admin").limit(1)) is not None:
                parser.exit(1, "Ya existe un administrador. Usa la gestión de usuarios.\n")

            if crear_usuario(db, admin) is None:
                parser.exit(1, "Ese correo ya existe o la base rechazó el alta.\n")
    except SQLAlchemyError:
        parser.exit(1, "Verifica la conexión y aplica las migraciones con alembic upgrade head.\n")

    print("Administrador creado. Ya puedes iniciar sesión en AutoGestor.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
