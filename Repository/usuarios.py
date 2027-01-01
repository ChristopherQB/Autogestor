from sqlalchemy.orm import Session

import models


def crear_usuario(db: Session, nuevo_usuario: models.Usuario) -> models.Usuario:
    db.add(nuevo_usuario)
    db.commit()
    db.refresh(nuevo_usuario)
    return nuevo_usuario


def obtener_usuario_por_email(db: Session, email: str) -> models.Usuario | None:
    return db.query(models.Usuario).filter(models.Usuario.email == email).first()


def obtener_usuario_por_id(db: Session, id: int) -> models.Usuario | None:
    return db.query(models.Usuario).filter(models.Usuario.id == id).first()


def listar_usuarios(db: Session, pagina: int, limite: int) -> tuple[list[models.Usuario], int]:
    consulta = db.query(models.Usuario)
    total = consulta.count()
    return consulta.order_by(models.Usuario.id).offset((pagina - 1) * limite).limit(limite).all(), total


def actualizar_usuario(db, usuario, cambios):
    for campo, valor in cambios.items():
        setattr(usuario, campo, valor)

    db.commit()
    db.refresh(usuario)

    return usuario
