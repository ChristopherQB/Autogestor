from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile
from sqlalchemy.orm import Session

from database import get_db
from Repository import vehiculos as repo
from schemas.vehiculos import (
    EstadisticasInventario,
    EstadoVehiculo,
    MensajeResponse,
    PrecioFiltro,
    PublicacionVehiculo,
    Vehiculo,
    VehiculoCatalogo,
    VehiculoImagenResponse,
    VehiculoResponse,
)
from security import obtener_usuario_actual, verificar_admin
from services import fotografias, vehiculos

router = APIRouter(prefix="/vehiculos", tags=["Vehículos y fotografías"])
Db = Annotated[Session, Depends(get_db)]
Admin = Annotated[dict, Depends(verificar_admin)]
Identidad = Annotated[dict, Depends(obtener_usuario_actual)]
PAGINA_MAXIMA = 1_000_000
VEHICULOS_POR_PAGINA = 10
MAX_VEHICULOS_POR_PAGINA = 100


@router.get("", response_model=list[VehiculoResponse | VehiculoCatalogo])
def listar_vehiculos(
    response: Response,
    db: Db,
    identidad: Identidad,
    marca: str | None = Query(None, max_length=50),
    modelo: str | None = Query(None, max_length=50),
    precio_min: PrecioFiltro | None = None,
    precio_max: PrecioFiltro | None = None,
    estado: EstadoVehiculo | None = None,
    pagina: int = Query(1, ge=1, le=PAGINA_MAXIMA),
    limite: int = Query(VEHICULOS_POR_PAGINA, ge=1, le=MAX_VEHICULOS_POR_PAGINA),
):
    """Lista vehículos del más reciente al más antiguo. X-Total-Count incluye todos los resultados filtrados."""
    if precio_min is not None and precio_max is not None and precio_min > precio_max:
        raise HTTPException(422, "El precio mínimo debe ser menor o igual al máximo")
    es_invitado = identidad["rol"] == "invitado"
    resultados, total = repo.obtener_vehiculos(
        db,
        pagina,
        limite,
        marca=marca.strip() if marca else None,
        modelo=modelo.strip() if modelo else None,
        precio_min=precio_min,
        precio_max=precio_max,
        estado=estado,
        solo_publicados=es_invitado,
    )
    response.headers["X-Total-Count"] = str(total)
    if es_invitado:
        return [VehiculoCatalogo.model_validate(v) for v in resultados]
    return resultados


@router.get("/estadisticas", response_model=EstadisticasInventario)
def estadisticas(db: Db, identidad: Identidad):
    """Devuelve totales, distribución por marca y cinco vehículos recientes."""
    if identidad["rol"] == "invitado":
        raise HTTPException(403, "Las estadísticas son internas")
    return repo.obtener_estadisticas(db)


@router.get("/{id}", response_model=VehiculoResponse | VehiculoCatalogo)
def obtener_vehiculo(id: int, db: Db, identidad: Identidad):
    vehiculo = vehiculos.obtener_vehiculo(db, id)
    if identidad["rol"] == "invitado":
        if not vehiculo.publicado or vehiculo.estado == "vendido":
            raise HTTPException(404, "Vehículo no encontrado")
        return VehiculoCatalogo.model_validate(vehiculo)
    return vehiculo


@router.put("/{id}/publicacion", response_model=VehiculoResponse, dependencies=[Depends(verificar_admin)])
def editar_publicacion(id: int, datos: PublicacionVehiculo, db: Db):
    vehiculo = repo.bloquear_vehiculo(db, id)
    if vehiculo is None:
        raise HTTPException(404, "Vehículo no encontrado")
    vehiculo.publicado = datos.publicado
    db.commit()
    return vehiculo


@router.post("", status_code=201, response_model=VehiculoResponse)
def crear_vehiculo(datos: Vehiculo, db: Db, admin: Admin):
    return vehiculos.crear_vehiculo(db, datos, admin["id"])


@router.put("/{id}", response_model=VehiculoResponse, dependencies=[Depends(verificar_admin)])
def actualizar_vehiculo(id: int, datos: Vehiculo, db: Db):
    return vehiculos.actualizar_vehiculo(db, id, datos)


@router.delete("/{id}", response_model=MensajeResponse, dependencies=[Depends(verificar_admin)])
def eliminar_vehiculo(id: int, db: Db):
    fotografias.eliminar_vehiculo(db, id)
    return {"mensaje": "Vehículo eliminado correctamente"}


@router.post(
    "/{id}/imagenes",
    status_code=201,
    response_model=VehiculoImagenResponse,
    dependencies=[Depends(verificar_admin)],
)
def subir_imagen(id: int, db: Db, archivo: Annotated[UploadFile, File()]):
    """Sube una fotografía JPG, PNG o WebP de hasta 5 MB. La primera se usa como portada."""
    return fotografias.subir_imagen(db, id, archivo)


@router.delete(
    "/{id}/imagenes/{imagen_id}",
    response_model=MensajeResponse,
    dependencies=[Depends(verificar_admin)],
)
def eliminar_imagen(id: int, imagen_id: int, db: Db):
    fotografias.eliminar_imagen(db, id, imagen_id)
    return {"mensaje": "Imagen eliminada correctamente"}


@router.put(
    "/{id}/imagenes/{imagen_id}/principal",
    response_model=MensajeResponse,
    dependencies=[Depends(verificar_admin)],
)
def cambiar_imagen_principal(id: int, imagen_id: int, db: Db):
    fotografias.cambiar_portada(db, id, imagen_id)
    return {"mensaje": "Portada actualizada correctamente"}
