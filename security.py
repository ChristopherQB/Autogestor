from datetime import datetime, timezone
from uuid import uuid4

import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

import models
from config import COOKIE_SESION, SECRET_KEY
from database import get_db

if not SECRET_KEY or len(SECRET_KEY.encode()) < 32:
    raise RuntimeError("Configura SECRET_KEY con al menos 32 bytes aleatorios")

ALGORITHM = "HS256"
ISSUER = "autogestor"
DURACION_SESION = 30 * 60
password_hash = PasswordHash.recommended()
security = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    return password_hash.verify(password, hashed_password)


def ahora() -> int:
    return int(datetime.now(timezone.utc).timestamp())


def crear_sesion(db: Session, usuario_id: int) -> str:
    inicio = ahora()
    expira = inicio + DURACION_SESION
    sesion_id = str(uuid4())
    token = jwt.encode(
        {"iss": ISSUER, "sub": str(usuario_id), "iat": inicio, "exp": expira, "jti": sesion_id},
        SECRET_KEY,
        algorithm=ALGORITHM,
    )
    db.execute(delete(models.Sesion).where(models.Sesion.expira <= inicio))
    db.add(models.Sesion(id=sesion_id, usuario_id=usuario_id, expira=expira))
    db.commit()
    return token


def exigir_peticion_web(request: Request) -> None:
    if request.headers.get("X-AutoGestor-Request") != "1":
        raise HTTPException(403, "Solicitud web sin encabezado de verificación")


def obtener_usuario_actual(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    db: Session = Depends(get_db),
) -> dict:
    token = credentials.credentials if credentials else request.cookies.get(COOKIE_SESION)
    error = HTTPException(401, "Sesión inválida o expirada", headers={"WWW-Authenticate": "Bearer"})
    if not token:
        raise error
    if not credentials and request.method not in {"GET", "HEAD", "OPTIONS"}:
        exigir_peticion_web(request)
    try:
        datos = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            issuer=ISSUER,
            options={"require": ["iss", "sub", "iat", "exp", "jti"]},
        )
        usuario_id = int(datos["sub"])
        if not 1 <= usuario_id <= 2_147_483_647:
            raise ValueError
    except (InvalidTokenError, ValueError):
        raise error from None

    usuario = db.scalar(
        select(models.Usuario)
        .join(models.Sesion, models.Sesion.usuario_id == models.Usuario.id)
        .where(
            models.Sesion.id == datos["jti"],
            models.Sesion.expira > ahora(),
            models.Usuario.id == usuario_id,
            models.Usuario.activo.is_(True),
        )
    )
    if usuario is None:
        raise error
    return {
        "sub": usuario.email,
        "email": usuario.email,
        "rol": usuario.rol,
        "id": usuario.id,
        "nombre": usuario.nombre,
        "sesion_id": datos["jti"],
    }


def verificar_admin(usuario_actual: dict = Depends(obtener_usuario_actual)) -> dict:
    if usuario_actual["rol"] != "admin":
        raise HTTPException(403, "No tienes permisos para realizar esta acción")
    return usuario_actual
