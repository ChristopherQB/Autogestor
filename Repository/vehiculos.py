from decimal import Decimal
from typing import Sequence

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, selectinload

from models import Vehiculo, VehiculoImagen


def obtener_vehiculo_por_id(db: Session, vehiculo_id: int) -> Vehiculo | None:
    return db.get(Vehiculo, vehiculo_id)


def bloquear_vehiculo(db: Session, vehiculo_id: int) -> Vehiculo | None:
    # SQLite serializa escrituras. PostgreSQL bloquea únicamente el vehículo.
    if db.get_bind().dialect.name == "sqlite":
        db.execute(update(Vehiculo).where(Vehiculo.id == vehiculo_id).values(id=Vehiculo.id))
        return db.get(Vehiculo, vehiculo_id)
    return db.scalar(select(Vehiculo).where(Vehiculo.id == vehiculo_id).with_for_update())


def obtener_vehiculos(
    db: Session,
    pagina: int,
    limite: int,
    *,
    marca: str | None,
    modelo: str | None,
    precio_min: Decimal | None,
    precio_max: Decimal | None,
    estado: str | None,
    solo_publicados: bool = False,
) -> tuple[Sequence[Vehiculo], int | None]:
    consulta = select(Vehiculo)
    if solo_publicados:
        consulta = consulta.where(Vehiculo.publicado.is_(True), Vehiculo.estado != "vendido")
    if marca:
        consulta = consulta.where(Vehiculo.marca.icontains(marca, autoescape=True))
    if modelo:
        consulta = consulta.where(Vehiculo.modelo.icontains(modelo, autoescape=True))
    if precio_min is not None:
        consulta = consulta.where(Vehiculo.precio >= precio_min)
    if precio_max is not None:
        consulta = consulta.where(Vehiculo.precio <= precio_max)
    if estado:
        consulta = consulta.where(Vehiculo.estado == estado)

    total = db.scalar(select(func.count()).select_from(consulta.order_by(None).subquery()))
    vehiculos = db.scalars(
        consulta.options(selectinload(Vehiculo.imagenes))
        .order_by(Vehiculo.id.desc())
        .offset((pagina - 1) * limite)
        .limit(limite),
    ).all()
    return vehiculos, total


def obtener_estadisticas(db: Session):
    marcas = db.execute(
        select(Vehiculo.marca, func.count().label("cantidad"))
        .group_by(Vehiculo.marca)
        .order_by(Vehiculo.marca),
    ).all()
    total, valor, promedio = db.execute(
        select(func.count(Vehiculo.id), func.sum(Vehiculo.precio), func.avg(Vehiculo.precio)),
    ).one()
    recientes = db.scalars(select(Vehiculo).order_by(Vehiculo.id.desc()).limit(5)).all()
    return {
        "total": total,
        "valor": valor or 0,
        "precio_promedio": round(promedio or 0, 2),
        "marcas": [{"marca": marca, "cantidad": cantidad} for marca, cantidad in marcas],
        "recientes": recientes,
    }


def imagen_del_vehiculo(db: Session, vehiculo_id: int, imagen_id: int):
    return db.scalar(
        select(VehiculoImagen).where(
            VehiculoImagen.id == imagen_id,
            VehiculoImagen.vehiculo_id == vehiculo_id,
        )
    )


def contar_imagenes(db: Session, vehiculo_id: int) -> int:
    return db.scalar(select(func.count(VehiculoImagen.id)).where(VehiculoImagen.vehiculo_id == vehiculo_id))


def obtener_imagen_mas_antigua(db: Session, vehiculo_id: int) -> VehiculoImagen | None:
    return db.scalar(
        select(VehiculoImagen)
        .where(VehiculoImagen.vehiculo_id == vehiculo_id)
        .order_by(VehiculoImagen.id)
        .limit(1)
    )


def establecer_imagen_principal(db: Session, imagen: VehiculoImagen) -> None:
    db.execute(
        update(VehiculoImagen)
        .where(
            VehiculoImagen.vehiculo_id == imagen.vehiculo_id,
            VehiculoImagen.principal.is_(True),
        )
        .values(principal=False)
    )
    imagen.principal = True
