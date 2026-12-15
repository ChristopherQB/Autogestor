"""Reintenta el borrado de archivos pendientes con el almacenamiento configurado."""

from argparse import ArgumentParser

from sqlalchemy import select

from database import SessionLocal
from models import BorradoImagenPendiente
from security import ahora
from services.fotografias import procesar_borrado


def main() -> int:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--limite", type=int, default=100)
    args = parser.parse_args()
    if not 1 <= args.limite <= 1000:
        parser.error("--limite debe estar entre 1 y 1000")

    with SessionLocal() as db:
        ids = db.scalars(
            select(BorradoImagenPendiente.id)
            .where(
                BorradoImagenPendiente.disponible_en <= ahora(),
            )
            .order_by(BorradoImagenPendiente.id)
            .limit(args.limite)
        ).all()
        completados = sum(procesar_borrado(db, id_pendiente) for id_pendiente in ids)
    print(f"Borrados completados: {completados} de {len(ids)}")
    return int(completados != len(ids))


if __name__ == "__main__":
    raise SystemExit(main())
