"""Versiona importes, portadas, sesiones y la cola de fotografías."""

import sqlalchemy as sa

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def validar_datos_existentes():
    comprobaciones = {
        "vehiculos": """precio::text IN ('NaN', 'Infinity', '-Infinity')
            OR CASE WHEN precio::text NOT IN ('NaN', 'Infinity', '-Infinity')
                THEN round(precio::numeric, 2) NOT BETWEEN 0.01 AND 999999999999.99 END
            OR kilometraje < 0 OR año NOT BETWEEN 1901 AND 2100
            OR estado NOT IN ('disponible', 'apartado', 'vendido')
            OR trim(marca) = '' OR trim(modelo) = '' OR trim(color) = ''""",
        "usuarios": "rol NOT IN ('admin', 'usuario') OR trim(nombre) = ''",
        "vehiculo_imagenes": """vehiculo_id IN (
            SELECT vehiculo_id FROM vehiculo_imagenes GROUP BY vehiculo_id HAVING count(*) > 10
        )""",
    }
    con = op.get_bind()
    for tabla, condicion in comprobaciones.items():
        cantidad = con.scalar(sa.text(f"SELECT count(*) FROM {tabla} WHERE {condicion}"))
        if cantidad:
            raise RuntimeError(
                f"Hay {cantidad} registros incompatibles en {tabla}. Revísalos antes de migrar."
            )


def upgrade():
    validar_datos_existentes()
    op.alter_column(
        "vehiculos", "precio", type_=sa.Numeric(14, 2), postgresql_using="round(precio::numeric, 2)"
    )
    for nombre in ("creado_en", "actualizado_en"):
        op.add_column(
            "vehiculos",
            sa.Column(nombre, sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
    op.create_check_constraint(
        "ck_vehiculos_precio_positivo", "vehiculos", "precio BETWEEN 0.01 AND 999999999999.99"
    )
    op.create_check_constraint("ck_vehiculos_kilometraje", "vehiculos", "kilometraje >= 0")
    op.create_check_constraint("ck_vehiculos_anio", "vehiculos", "año BETWEEN 1901 AND 2100")
    op.create_check_constraint(
        "ck_vehiculos_estado", "vehiculos", "estado IN ('disponible', 'apartado', 'vendido')"
    )
    op.create_check_constraint(
        "ck_vehiculos_texto",
        "vehiculos",
        "trim(marca) <> '' AND trim(modelo) <> '' AND trim(color) <> ''",
    )
    op.create_check_constraint("ck_usuarios_rol", "usuarios", "rol IN ('admin', 'usuario')")
    op.create_check_constraint("ck_usuarios_nombre", "usuarios", "trim(nombre) <> ''")

    op.add_column("vehiculo_imagenes", sa.Column("public_id", sa.String(255)))
    op.execute("""WITH ordenadas AS (
        SELECT id, row_number() OVER (PARTITION BY vehiculo_id ORDER BY principal DESC, id) AS orden
        FROM vehiculo_imagenes
    )
    UPDATE vehiculo_imagenes AS imagen SET principal = (ordenadas.orden = 1)
    FROM ordenadas WHERE imagen.id = ordenadas.id AND imagen.principal <> (ordenadas.orden = 1)""")
    op.create_index(
        "uq_vehiculo_imagen_principal",
        "vehiculo_imagenes",
        ["vehiculo_id"],
        unique=True,
        postgresql_where=sa.text("principal IS true"),
    )
    op.create_table(
        "sesiones",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "usuario_id", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("expira", sa.BigInteger(), nullable=False),
    )
    op.create_index("ix_sesiones_usuario_id", "sesiones", ["usuario_id"])
    op.create_index("ix_sesiones_expira", "sesiones", ["expira"])
    op.create_table(
        "intentos_login",
        sa.Column("clave", sa.String(64), primary_key=True),
        sa.Column("ventana", sa.BigInteger(), nullable=False),
        sa.Column("cantidad", sa.Integer(), nullable=False),
    )
    op.create_index("ix_intentos_login_ventana", "intentos_login", ["ventana"])
    op.create_table(
        "borrados_imagen_pendientes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("url", sa.String(500), nullable=False),
        sa.Column("public_id", sa.String(255)),
        sa.Column("disponible_en", sa.BigInteger(), nullable=False),
    )
    op.create_index(
        "ix_borrados_imagen_pendientes_disponible_en", "borrados_imagen_pendientes", ["disponible_en"]
    )


def downgrade():
    raise RuntimeError("La reversión de esta migración requiere revisión manual")
