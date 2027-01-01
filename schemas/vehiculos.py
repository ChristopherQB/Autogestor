from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

TextoVehiculo = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
EstadoVehiculo = Literal["disponible", "apartado", "vendido"]
PRECISION_PRECIO = 14
DECIMALES_PRECIO = 2
PrecioFiltro = Annotated[Decimal, Field(ge=0, max_digits=PRECISION_PRECIO, decimal_places=DECIMALES_PRECIO)]
Precio = Annotated[Decimal, Field(gt=0, max_digits=PRECISION_PRECIO, decimal_places=DECIMALES_PRECIO)]


class Vehiculo(BaseModel):
    marca: TextoVehiculo
    modelo: TextoVehiculo
    año: int = Field(gt=1900, le=2100, strict=True)
    precio: Precio
    kilometraje: int = Field(default=0, ge=0, le=2_147_483_647, strict=True)
    color: TextoVehiculo = "No especificado"
    descripcion: str | None = Field(default=None, max_length=2000)
    estado: EstadoVehiculo = "disponible"


class VehiculoImagenResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    url: str
    principal: bool


class VehiculoCatalogo(Vehiculo):
    model_config = ConfigDict(from_attributes=True)

    id: int
    imagenes: list[VehiculoImagenResponse] = Field(default_factory=list)


class VehiculoResponse(VehiculoCatalogo):
    usuario_id: int
    publicado: bool = False


class PublicacionVehiculo(BaseModel):
    publicado: bool


class VehiculoReciente(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    marca: str
    modelo: str
    año: int
    precio: Decimal


class ConteoMarca(BaseModel):
    marca: str
    cantidad: int


class EstadisticasInventario(BaseModel):
    total: int
    valor: Decimal
    precio_promedio: Decimal
    marcas: list[ConteoMarca]
    recientes: list[VehiculoReciente]


class MensajeResponse(BaseModel):
    mensaje: str
