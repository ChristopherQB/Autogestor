from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy import delete
from sqlalchemy.orm import Session

from config import COOKIE_SECURE, COOKIE_SESION
from database import get_db
from models import Sesion
from Repository import usuarios as usuarios_repository
from schemas.usuarios import (
    LoginRequest,
    PerfilResponse,
    TokenResponse,
    UsuarioActualizar,
    UsuarioCreate,
    UsuarioResponse,
)
from security import DURACION_SESION, exigir_peticion_web, obtener_usuario_actual, verificar_admin
from services import usuarios as usuarios_service

router = APIRouter(tags=["Usuarios y sesiones"])
Db = Annotated[Session, Depends(get_db)]
Admin = Annotated[dict, Depends(verificar_admin)]
Identidad = Annotated[dict, Depends(obtener_usuario_actual)]


@router.post("/login", response_model=TokenResponse, summary="Obtener un token para clientes API")
def iniciar_sesion(datos: LoginRequest, request: Request, db: Db):
    cliente = request.client.host if request.client else "desconocido"
    token = usuarios_service.iniciar_sesion(db, datos.email, datos.contraseña, cliente)
    return TokenResponse(access_token=token)


@router.post("/sesion", status_code=204, dependencies=[Depends(exigir_peticion_web)])
def iniciar_sesion_web(datos: LoginRequest, request: Request, db: Db):
    cliente = request.client.host if request.client else "desconocido"
    token = usuarios_service.iniciar_sesion(db, datos.email, datos.contraseña, cliente)
    respuesta = Response(status_code=204)
    respuesta.set_cookie(
        COOKIE_SESION,
        token,
        max_age=DURACION_SESION,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="strict",
    )
    return respuesta


@router.post("/logout", status_code=204)
def cerrar_sesion(usuario_actual: Identidad, db: Db):
    db.execute(delete(Sesion).where(Sesion.id == usuario_actual["sesion_id"]))
    db.commit()
    respuesta = Response(status_code=204)
    respuesta.delete_cookie(COOKIE_SESION, httponly=True, secure=COOKIE_SECURE, samesite="strict")
    return respuesta


@router.get("/usuarios/me", response_model=PerfilResponse)
def obtener_perfil(usuario_actual: Identidad):
    return usuario_actual


@router.get("/usuarios", response_model=list[UsuarioResponse])
def listar_usuarios(
    response: Response,
    db: Db,
    admin: Admin,
    pagina: int = Query(1, ge=1, le=1_000_000),
    limite: int = Query(20, ge=1, le=100),
):
    usuarios, total = usuarios_repository.listar_usuarios(db, pagina, limite)
    response.headers["X-Total-Count"] = str(total)
    return usuarios


@router.post("/usuarios", response_model=UsuarioResponse, status_code=201)
def crear_usuario(usuario: UsuarioCreate, db: Db, admin: Admin):
    nuevo_usuario = usuarios_service.crear_usuario(db, usuario)
    if not nuevo_usuario:
        raise HTTPException(409, "El correo ya está registrado")
    return nuevo_usuario


@router.patch("/usuarios/{usuario_id}", response_model=UsuarioResponse)
def actualizar_usuario(usuario_id: int, cambios: UsuarioActualizar, db: Db, admin: Admin):
    return usuarios_service.actualizar_usuario(
        db,
        usuario_id,
        cambios.model_dump(exclude_unset=True),
        admin["id"],
    )
