import logging

from fastapi import HTTPException, UploadFile
from sqlalchemy import delete, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from models import BorradoImagenPendiente, VehiculoImagen
from Repository import vehiculos as repositorio
from security import ahora
from services import almacenamiento

MAX_IMAGENES = 10
VIGENCIA_RESERVA_CARGA_SEGUNDOS = 60 * 60
logger = logging.getLogger(__name__)


def registrar_borrado(db: Session, url: str, public_id: str | None, disponible_en: int = 0):
    pendiente = BorradoImagenPendiente(url=url, public_id=public_id, disponible_en=disponible_en)
    db.add(pendiente)
    db.flush()
    return pendiente.id


def procesar_borrado(db: Session, pendiente_id: int) -> bool:
    try:
        pendiente = db.scalar(
            select(BorradoImagenPendiente)
            .where(
                BorradoImagenPendiente.id == pendiente_id,
            )
            .with_for_update()
        )
        if pendiente:
            almacenamiento.borrar_imagen(pendiente.url, pendiente.public_id)
            db.delete(pendiente)
        db.commit()
        return True
    except (almacenamiento.ErrorAlmacenamiento, SQLAlchemyError):
        db.rollback()
        logger.warning("Borrado de imagen pendiente, id=%d", pendiente_id)
        return False


def subir_imagen(db: Session, vehiculo_id: int, archivo: UploadFile):
    contenido, extension = almacenamiento.leer_imagen(archivo)
    url, public_id = almacenamiento.destino_imagen(extension)
    pendiente_id = registrar_borrado(db, url, public_id, ahora() + VIGENCIA_RESERVA_CARGA_SEGUNDOS)
    db.commit()

    intento_almacenamiento = False
    try:
        pendiente = db.scalar(
            select(BorradoImagenPendiente)
            .where(
                BorradoImagenPendiente.id == pendiente_id,
            )
            .with_for_update()
        )
        if pendiente is None:
            raise HTTPException(503, "La reserva de carga expiró")
        if repositorio.bloquear_vehiculo(db, vehiculo_id) is None:
            raise HTTPException(404, "Vehículo no encontrado")
        cantidad = repositorio.contar_imagenes(db, vehiculo_id)
        if cantidad >= MAX_IMAGENES:
            raise HTTPException(409, f"Máximo {MAX_IMAGENES} fotografías por vehículo")
        intento_almacenamiento = True
        url = almacenamiento.guardar_imagen(contenido, url, public_id)
        imagen = VehiculoImagen(
            vehiculo_id=vehiculo_id,
            url=url,
            principal=cantidad == 0,
            public_id=public_id,
        )
        db.add(imagen)
        db.delete(pendiente)
        db.commit()
        return imagen
    except (HTTPException, almacenamiento.ErrorAlmacenamiento, SQLAlchemyError) as error:
        db.rollback()
        if intento_almacenamiento:
            procesar_borrado(db, pendiente_id)
        elif isinstance(error, HTTPException):
            db.execute(delete(BorradoImagenPendiente).where(BorradoImagenPendiente.id == pendiente_id))
            db.commit()
        if isinstance(error, almacenamiento.ErrorAlmacenamiento):
            logger.warning("Fallo al guardar fotografía del vehículo id=%d", vehiculo_id)
            raise HTTPException(502, "No se pudo guardar la imagen. Intenta nuevamente.") from None
        raise


def eliminar_vehiculo(db: Session, vehiculo_id: int):
    vehiculo = repositorio.bloquear_vehiculo(db, vehiculo_id)
    if vehiculo is None:
        raise HTTPException(404, "Vehículo no encontrado")
    pendientes = [registrar_borrado(db, imagen.url, imagen.public_id) for imagen in vehiculo.imagenes]
    db.delete(vehiculo)
    db.commit()
    for pendiente in pendientes:
        procesar_borrado(db, pendiente)


def bloquear_y_buscar_imagen(db: Session, vehiculo_id: int, imagen_id: int):
    if repositorio.bloquear_vehiculo(db, vehiculo_id) is None:
        raise HTTPException(404, "Vehículo no encontrado")
    imagen = repositorio.imagen_del_vehiculo(db, vehiculo_id, imagen_id)
    if imagen is None:
        raise HTTPException(404, "Imagen no encontrada")
    return imagen


def eliminar_imagen(db: Session, vehiculo_id: int, imagen_id: int):
    imagen = bloquear_y_buscar_imagen(db, vehiculo_id, imagen_id)
    pendiente = registrar_borrado(db, imagen.url, imagen.public_id)
    db.delete(imagen)
    db.flush()
    if imagen.principal:
        reemplazo = db.scalar(
            select(VehiculoImagen)
            .where(
                VehiculoImagen.vehiculo_id == vehiculo_id,
            )
            .order_by(VehiculoImagen.id)
            .limit(1)
        )
        if reemplazo:
            reemplazo.principal = True
    db.commit()
    procesar_borrado(db, pendiente)


def cambiar_portada(db: Session, vehiculo_id: int, imagen_id: int):
    imagen = bloquear_y_buscar_imagen(db, vehiculo_id, imagen_id)
    if not imagen.principal:
        repositorio.establecer_imagen_principal(db, imagen)
    db.commit()
    return imagen
