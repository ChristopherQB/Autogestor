from hashlib import sha256
from secrets import token_urlsafe

from fastapi import HTTPException
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import models
from Repository import usuarios as repo
from security import ahora, crear_sesion, hash_password, verify_password

VENTANA_LOGIN = 300
HASH_FICTICIO = hash_password(token_urlsafe(32))


def crear_usuario(db, usuario):
    nuevo = models.Usuario(
        nombre=usuario.nombre,
        email=str(usuario.email).strip().lower(),
        contraseña=hash_password(usuario.contraseña),
        rol=usuario.rol,
        activo=True,
    )
    try:
        return repo.crear_usuario(db, nuevo)
    except IntegrityError:
        db.rollback()
        if repo.obtener_usuario_por_email(db, nuevo.email):
            return None
        raise


def reservar_intentos(db: Session, cliente: str, email: str) -> None:
    instante = ahora()
    ventana = instante // VENTANA_LOGIN
    insert = pg_insert if db.get_bind().dialect.name == "postgresql" else sqlite_insert
    tabla = models.IntentosLogin
    db.execute(delete(tabla).where(tabla.ventana < ventana - 1))
    for identidad, limite in ((cliente, 40), (f"{cliente}|{email}", 5)):
        clave = sha256(f"{ventana}|{identidad}".encode()).hexdigest()
        registro = insert(tabla).values(clave=clave, ventana=ventana, cantidad=1)
        cantidad = db.scalar(
            registro.on_conflict_do_update(
                index_elements=[tabla.clave],
                set_={"cantidad": tabla.cantidad + 1},
                where=tabla.cantidad < limite,
            ).returning(tabla.cantidad)
        )
        if cantidad is None:
            db.rollback()
            raise HTTPException(
                429,
                "Demasiados intentos de inicio de sesión",
                headers={"Retry-After": str(VENTANA_LOGIN - instante % VENTANA_LOGIN)},
            )
    db.commit()


def iniciar_sesion(db: Session, email: str, contraseña: str, cliente: str) -> str:
    email = str(email).strip().lower()
    reservar_intentos(db, cliente, email)
    usuario = repo.obtener_usuario_por_email(db, email)
    correcta = verify_password(contraseña, usuario.contraseña if usuario else HASH_FICTICIO)
    if not usuario or not usuario.activo or not correcta:
        raise HTTPException(401, "Correo o contraseña incorrectos")
    activo = db.scalar(select(models.Usuario.activo).where(models.Usuario.id == usuario.id).with_for_update())
    if not activo:
        raise HTTPException(401, "Correo o contraseña incorrectos")
    return crear_sesion(db, usuario.id)


def actualizar_usuario(db: Session, usuario_id: int, cambios: dict, admin_id: int):
    cuentas = db.scalars(
        select(models.Usuario)
        .where(
            models.Usuario.id.in_((admin_id, usuario_id)),
        )
        .order_by(models.Usuario.id)
        .with_for_update()
    ).all()
    cuentas = {cuenta.id: cuenta for cuenta in cuentas}
    admin = cuentas.get(admin_id)
    if not admin or not admin.activo or admin.rol != "admin":
        raise HTTPException(403, "No tienes permisos para realizar esta acción")
    usuario = cuentas.get(usuario_id)
    if not usuario:
        raise HTTPException(404, "Usuario no encontrado")
    if not cambios:
        raise HTTPException(400, "No se enviaron cambios")
    if any(valor is None for valor in cambios.values()):
        raise HTTPException(422, "Los campos no pueden ser nulos")
    if usuario.id == admin_id and (cambios.get("activo") is False or cambios.get("rol", "admin") != "admin"):
        raise HTTPException(403, "No puedes desactivar tu cuenta ni quitarte el rol de administrador")
    if cambios.get("activo") is False:
        db.execute(delete(models.Sesion).where(models.Sesion.usuario_id == usuario_id))
    return repo.actualizar_usuario(db, usuario, cambios)
