"""Habilita el rol invitado y la publicación de vehículos en el catálogo."""

import sqlalchemy as sa

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("usuarios") as tabla:
        tabla.drop_constraint("ck_usuarios_rol", type_="check")
        tabla.create_check_constraint("ck_usuarios_rol", "rol IN ('admin', 'usuario', 'invitado')")
    op.add_column(
        "vehiculos", sa.Column("publicado", sa.Boolean(), server_default=sa.false(), nullable=False)
    )


def downgrade():
    usuario = sa.table("usuarios", sa.column("rol"), sa.column("activo"))
    op.execute(usuario.update().where(usuario.c.rol == "invitado").values(rol="usuario", activo=False))
    op.drop_column("vehiculos", "publicado")
    with op.batch_alter_table("usuarios") as tabla:
        tabla.drop_constraint("ck_usuarios_rol", type_="check")
        tabla.create_check_constraint("ck_usuarios_rol", "rol IN ('admin', 'usuario')")
