import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from starlette.types import ASGIApp, Receive, Scope, Send

from config import UPLOAD_DIR
from database import SessionLocal
from routes import demo, usuarios, vehiculos

app = FastAPI(
    title="AutoGestor API",
    description="Gestión de inventario automotriz. Usa POST /login para obtener un token Bearer.",
    version="1.1.0",
)
logger = logging.getLogger(__name__)


class LimiteSolicitud:
    def __init__(self, app: ASGIApp, max_bytes: int):
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        if scope["type"] != "http" or scope.get("method") not in {"POST", "PUT", "PATCH"}:
            return await self.app(scope, receive, send)

        longitud = dict(scope["headers"]).get(b"content-length")
        if longitud and longitud.isdigit() and int(longitud) > self.max_bytes:
            respuesta = JSONResponse({"detail": "La solicitud es demasiado grande"}, status_code=413)
            return await respuesta(scope, receive, send)

        leidos = 0

        async def recibir():
            nonlocal leidos
            mensaje = await receive()
            leidos += len(mensaje.get("body", b""))
            if leidos > self.max_bytes:
                raise HTTPException(413, "La solicitud es demasiado grande")
            return mensaje

        return await self.app(scope, recibir, send)


app.add_middleware(LimiteSolicitud, max_bytes=6 * 1024 * 1024)


@app.exception_handler(SQLAlchemyError)
async def error_base_de_datos(request: Request, exc: SQLAlchemyError):
    logger.error("Falló una operación de base de datos (%s)", type(exc).__name__)
    return JSONResponse(status_code=503, content={"detail": "Base de datos no disponible"})


@app.exception_handler(RequestValidationError)
async def error_validacion(request: Request, exc: RequestValidationError):
    # El serializador por defecto puede devolver el valor de entrada rechazado.
    errores = [{"loc": error["loc"], "type": error["type"], "msg": error["msg"]} for error in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": errores})


@app.middleware("http")
async def encabezados(request: Request, call_next):
    respuesta = await call_next(request)
    respuesta.headers["X-Content-Type-Options"] = "nosniff"
    respuesta.headers["X-Frame-Options"] = "DENY"
    respuesta.headers["Referrer-Policy"] = "same-origin"
    if not request.url.path.startswith("/static/"):
        respuesta.headers["Cache-Control"] = "no-store"
    return respuesta


Path(UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
app.mount("/static/uploads/vehiculos", StaticFiles(directory=UPLOAD_DIR), name="fotografias")
app.mount("/static", StaticFiles(directory="static"), name="static")
app.include_router(usuarios.router)
app.include_router(vehiculos.router)
app.include_router(demo.router)


@app.get("/", include_in_schema=False)
def interfaz_principal():
    return FileResponse(
        "templates/index.html",
        headers={
            "Content-Security-Policy": (
                "script-src 'self'; img-src 'self' https://res.cloudinary.com; object-src 'none'; "
                "base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
            ),
        },
    )


@app.get("/health", tags=["Operación"], response_model=dict[str, str])
def health():
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(503, "Base de datos no disponible") from None
    return {"status": "ok"}
