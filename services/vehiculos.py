from fastapi import HTTPException
from sqlalchemy.orm import Session

from models import Vehiculo
from Repository import vehiculos as repo


def obtener_vehiculo(db: Session, vehiculo_id: int):
    vehiculo = repo.obtener_vehiculo_por_id(db, vehiculo_id)
    if vehiculo is None:
        raise HTTPException(404, "Vehículo no encontrado")
    return vehiculo


def crear_vehiculo(db: Session, datos, usuario_id: int):
    vehiculo = Vehiculo(**datos.model_dump(), usuario_id=usuario_id)
    db.add(vehiculo)
    db.commit()
    return vehiculo


def actualizar_vehiculo(db: Session, vehiculo_id: int, datos):
    vehiculo = obtener_vehiculo(db, vehiculo_id)
    for campo, valor in datos.model_dump().items():
        setattr(vehiculo, campo, valor)
    db.commit()
    return vehiculo
