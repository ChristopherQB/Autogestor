from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator

Nombre = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
Rol = Literal["admin", "usuario", "invitado"]


class UsuarioCreate(BaseModel):
    nombre: Nombre
    email: EmailStr
    contraseña: str = Field(min_length=8, max_length=100)
    rol: Rol = "usuario"

    @field_validator("contraseña")
    @classmethod
    def rechazar_contraseña_en_blanco(cls, valor: str) -> str:
        if not valor.strip():
            raise ValueError("La contraseña debe contener caracteres distintos de espacios")
        return valor


class UsuarioResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    email: EmailStr
    rol: Rol
    activo: bool


class PerfilResponse(BaseModel):
    id: int
    sub: str
    email: EmailStr
    nombre: str
    rol: Rol


class UsuarioActualizar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rol: Rol | None = None
    activo: bool | None = None


class LoginRequest(BaseModel):
    email: EmailStr
    contraseña: str = Field(min_length=1, max_length=100)


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
