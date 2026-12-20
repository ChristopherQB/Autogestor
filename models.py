from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.orm import relationship

from database import Base


class Vehiculo(Base):
    __tablename__ = "vehiculos"
    __table_args__ = (
        CheckConstraint("precio BETWEEN 0.01 AND 999999999999.99", name="ck_vehiculos_precio_positivo"),
        CheckConstraint("kilometraje >= 0", name="ck_vehiculos_kilometraje"),
        CheckConstraint("año BETWEEN 1901 AND 2100", name="ck_vehiculos_anio"),
        CheckConstraint("estado IN ('disponible', 'apartado', 'vendido')", name="ck_vehiculos_estado"),
        CheckConstraint(
            "trim(marca) <> '' AND trim(modelo) <> '' AND trim(color) <> ''", name="ck_vehiculos_texto"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    marca = Column(String(50), nullable=False)
    modelo = Column(String(50), nullable=False)
    año = Column(Integer, nullable=False)
    precio = Column(Numeric(14, 2), nullable=False)
    kilometraje = Column(Integer, nullable=False, default=0)
    color = Column(String(50), nullable=False, default="No especificado")
    descripcion = Column(Text, nullable=True)
    estado = Column(String(20), nullable=False, default="disponible")
    publicado = Column(Boolean, nullable=False, default=False, server_default=text("false"))
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    creado_en = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    actualizado_en = Column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
    usuario = relationship("Usuario", back_populates="vehiculos")
    imagenes = relationship(
        "VehiculoImagen",
        back_populates="vehiculo",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="VehiculoImagen.id",
    )


class VehiculoImagen(Base):
    __tablename__ = "vehiculo_imagenes"

    id = Column(Integer, primary_key=True, index=True)
    vehiculo_id = Column(Integer, ForeignKey("vehiculos.id", ondelete="CASCADE"), nullable=False, index=True)
    url = Column(String(500), nullable=False)
    principal = Column(Boolean, nullable=False, default=False)
    public_id = Column(String(255), nullable=True)
    vehiculo = relationship("Vehiculo", back_populates="imagenes")


Index(
    "uq_vehiculo_imagen_principal",
    VehiculoImagen.vehiculo_id,
    unique=True,
    postgresql_where=VehiculoImagen.principal.is_(True),
    sqlite_where=VehiculoImagen.principal.is_(True),
)


class Usuario(Base):
    __tablename__ = "usuarios"
    __table_args__ = (
        CheckConstraint("rol IN ('admin', 'usuario', 'invitado')", name="ck_usuarios_rol"),
        CheckConstraint("trim(nombre) <> ''", name="ck_usuarios_nombre"),
    )

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(50), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    contraseña = Column(String, nullable=False)
    rol = Column(String(20), nullable=False, default="usuario")
    activo = Column(Boolean, nullable=False, default=True, server_default=text("true"))
    vehiculos = relationship("Vehiculo", back_populates="usuario")


class Sesion(Base):
    __tablename__ = "sesiones"

    id = Column(String(36), primary_key=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True)
    expira = Column(BigInteger, nullable=False, index=True)


class IntentosLogin(Base):
    __tablename__ = "intentos_login"

    clave = Column(String(64), primary_key=True)
    ventana = Column(BigInteger, nullable=False, index=True)
    cantidad = Column(Integer, nullable=False)


class BorradoImagenPendiente(Base):
    __tablename__ = "borrados_imagen_pendientes"
    __table_args__ = {"sqlite_autoincrement": True}

    id = Column(Integer, primary_key=True)
    url = Column(String(500), nullable=False)
    public_id = Column(String(255), nullable=True)
    disponible_en = Column(BigInteger, nullable=False, index=True)
