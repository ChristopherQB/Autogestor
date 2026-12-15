"""Adopta o crea el esquema original sin borrar datos."""

import sqlalchemy as sa

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

COLUMNAS_ORIGINALES = {
    "usuarios": {"id", "nombre", "email", "contraseña", "rol"},
    "vehiculos": {
        "id",
        "marca",
        "modelo",
        "año",
        "precio",
        "kilometraje",
        "color",
        "descripcion",
        "estado",
        "usuario_id",
    },
    "vehiculo_imagenes": {"id", "vehiculo_id", "url", "principal"},
}


def upgrade():
    inspector = sa.inspect(op.get_bind())
    existentes = set(inspector.get_table_names()).intersection(COLUMNAS_ORIGINALES)
    if existentes:
        if existentes != COLUMNAS_ORIGINALES.keys():
            raise RuntimeError("Esquema parcial de AutoGestor. Revisa la estructura antes de migrar.")
        for tabla, requeridas in COLUMNAS_ORIGINALES.items():
            columnas = {columna["name"] for columna in inspector.get_columns(tabla)}
            if not requeridas <= columnas:
                raise RuntimeError(f"El esquema de {tabla} difiere de la versión original")
            if tabla == "usuarios" and "activo" not in columnas:
                op.add_column(
                    "usuarios", sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true())
                )
        return

    op.create_table(
        "usuarios",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nombre", sa.String(50), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("contraseña", sa.String(), nullable=False),
        sa.Column("rol", sa.String(20), nullable=False),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.create_index("ix_usuarios_id", "usuarios", ["id"])
    op.create_index("ix_usuarios_email", "usuarios", ["email"], unique=True)
    op.create_table(
        "vehiculos",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("marca", sa.String(50), nullable=False),
        sa.Column("modelo", sa.String(50), nullable=False),
        sa.Column("año", sa.Integer(), nullable=False),
        sa.Column("precio", sa.Float(), nullable=False),
        sa.Column("kilometraje", sa.Integer(), nullable=False),
        sa.Column("color", sa.String(50), nullable=False),
        sa.Column("descripcion", sa.Text()),
        sa.Column("estado", sa.String(20), nullable=False),
        sa.Column("usuario_id", sa.Integer(), sa.ForeignKey("usuarios.id"), nullable=False),
    )
    op.create_index("ix_vehiculos_id", "vehiculos", ["id"])
    op.create_table(
        "vehiculo_imagenes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "vehiculo_id", sa.Integer(), sa.ForeignKey("vehiculos.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("url", sa.String(500), nullable=False),
        sa.Column("principal", sa.Boolean(), nullable=False),
    )
    op.create_index("ix_vehiculo_imagenes_id", "vehiculo_imagenes", ["id"])
    op.create_index("ix_vehiculo_imagenes_vehiculo_id", "vehiculo_imagenes", ["vehiculo_id"])


def downgrade():
    raise RuntimeError("La reversión del esquema original requiere revisión manual")
