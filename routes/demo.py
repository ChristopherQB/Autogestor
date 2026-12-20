from collections import Counter
from decimal import Decimal

from fastapi import APIRouter, HTTPException, Query, Response

from schemas.vehiculos import EstadisticasInventario, EstadoVehiculo, PrecioFiltro, VehiculoResponse

router = APIRouter(prefix="/demo/vehiculos", tags=["Demo de solo lectura"])

# Registros sintéticos independientes de la base de datos y de las cuentas.
_INVENTARIO = tuple(
    VehiculoResponse(
        id=identificador,
        usuario_id=0,
        marca=marca,
        modelo=modelo,
        año=año,
        precio=Decimal(precio),
        kilometraje=kilometraje,
        color=color,
        estado=estado,
        descripcion="Unidad ficticia para explorar el inventario de AutoGestor.",
    )
    for identificador, marca, modelo, año, precio, kilometraje, color, estado in (
        (6, "Mazda", "CX-30", 2023, "395000.00", 29000, "Gris", "disponible"),
        (5, "Nissan", "Versa", 2022, "248500.50", 41000, "Blanco", "apartado"),
        (4, "Toyota", "Corolla", 2021, "319900.00", 38000, "Azul", "disponible"),
        (3, "Volkswagen", "Jetta", 2020, "276000.00", 56000, "Plata", "vendido"),
        (2, "Kia", "Rio", 2023, "268000.00", 23000, "Rojo", "disponible"),
        (1, "Toyota", "RAV4", 2022, "498000.00", 34000, "Negro", "apartado"),
    )
)


@router.get("", response_model=list[VehiculoResponse])
def listar(
    response: Response,
    marca: str | None = Query(None, max_length=50),
    modelo: str | None = Query(None, max_length=50),
    precio_min: PrecioFiltro | None = None,
    precio_max: PrecioFiltro | None = None,
    estado: EstadoVehiculo | None = None,
    pagina: int = Query(1, ge=1, le=1_000_000),
    limite: int = Query(10, ge=1, le=100),
):
    if precio_min is not None and precio_max is not None and precio_min > precio_max:
        raise HTTPException(422, "El precio mínimo debe ser menor o igual al máximo")
    resultados = [
        v
        for v in _INVENTARIO
        if (not marca or marca.strip().casefold() in v.marca.casefold())
        and (not modelo or modelo.strip().casefold() in v.modelo.casefold())
        and (precio_min is None or v.precio >= precio_min)
        and (precio_max is None or v.precio <= precio_max)
        and (estado is None or v.estado == estado)
    ]
    response.headers["X-Total-Count"] = str(len(resultados))
    inicio = (pagina - 1) * limite
    return resultados[inicio : inicio + limite]


@router.get("/estadisticas", response_model=EstadisticasInventario)
def estadisticas():
    total = len(_INVENTARIO)
    valor = sum(v.precio for v in _INVENTARIO)
    marcas = Counter(v.marca for v in _INVENTARIO)
    return {
        "total": total,
        "valor": valor,
        "precio_promedio": (valor / total).quantize(Decimal("0.01")),
        "marcas": [{"marca": marca, "cantidad": cantidad} for marca, cantidad in sorted(marcas.items())],
        "recientes": _INVENTARIO[:5],
    }


@router.get("/{vehiculo_id}", response_model=VehiculoResponse)
def detalle(vehiculo_id: int):
    for vehiculo in _INVENTARIO:
        if vehiculo.id == vehiculo_id:
            return vehiculo
    raise HTTPException(404, "Vehículo de demostración no encontrado")
