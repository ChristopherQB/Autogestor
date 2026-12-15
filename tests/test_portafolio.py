import io
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from PIL import Image
from sqlalchemy import func, select

from config import COOKIE_SESION
from database import SessionLocal, engine
from models import BorradoImagenPendiente
from security import DURACION_SESION, ahora
from services import almacenamiento, fotografias

WEB = {"X-AutoGestor-Request": "1"}


def test_health(cliente):
    assert cliente.get("/health").json() == {"status": "ok"}


def test_sesion_cookie_y_cierre(cliente, credenciales):
    _, datos = credenciales("admin")
    assert cliente.post("/sesion", json=datos).status_code == 403
    respuesta = cliente.post("/sesion", json=datos, headers=WEB)
    assert respuesta.status_code == 204
    assert "HttpOnly" in respuesta.headers["Set-Cookie"]
    assert "SameSite=strict" in respuesta.headers["Set-Cookie"]
    cookie = cliente.cookies.get(COOKIE_SESION)
    assert cliente.get("/usuarios/me").json()["email"] == datos["email"]
    assert cliente.post("/logout").status_code == 403
    assert cliente.post("/logout", headers=WEB).status_code == 204
    assert cliente.get("/usuarios/me", headers={"Authorization": f"Bearer {cookie}"}).status_code == 401


def test_autenticaciones_rechazadas(cliente, credenciales, monkeypatch):
    import security

    _, datos = credenciales()
    assert cliente.post("/login", json={**datos, "contraseña": "incorrecta"}).status_code == 401
    assert cliente.post("/login", json={**datos, "email": "ausente@example.com"}).status_code == 401
    _, inactivo = credenciales(activo=False)
    assert cliente.post("/login", json=inactivo).status_code == 401
    assert cliente.get("/usuarios/me", headers={"Authorization": "Bearer invalido"}).status_code == 401
    with monkeypatch.context() as contexto:
        instante = ahora() - DURACION_SESION - 2
        contexto.setattr(security, "ahora", lambda: instante)
        token = cliente.post("/login", json=datos).json()["access_token"]
    assert cliente.get("/usuarios/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_limite_de_login(cliente, credenciales, monkeypatch):
    from services import usuarios

    instante = ahora()
    monkeypatch.setattr(usuarios, "ahora", lambda: instante)
    _, datos = credenciales()
    for _ in range(5):
        assert cliente.post("/login", json={**datos, "contraseña": "incorrecta"}).status_code == 401
    respuesta = cliente.post("/login", json=datos)
    assert respuesta.status_code == 429
    assert 0 < int(respuesta.headers["Retry-After"]) <= 300


def test_limite_total_de_solicitud(cliente):
    respuesta = cliente.post("/login", content=b" " * (6 * 1024 * 1024 + 1))
    assert respuesta.status_code == 413
    assert respuesta.headers["Cache-Control"] == "no-store"


def test_validacion_no_devuelve_la_entrada(cliente):
    datos = {"email": "cadena-privada-de-prueba", "contraseña": "s" * 101}
    r = cliente.post("/login", json=datos)
    assert r.status_code == 422
    assert all(valor not in r.text for valor in datos.values())
    assert all(set(error) == {"loc", "msg", "type"} for error in r.json()["detail"])


def test_crud_usuarios_sin_hashes_y_revocacion(cliente, admin):
    email = f"alta-{uuid4().hex}@example.com"
    datos = {"nombre": "   Empleado QA   ", "email": email, "contraseña": "contraseña-ficticia"}
    r = cliente.post("/usuarios", headers=admin, json=datos)
    assert r.status_code == 201
    usuario = r.json()
    campos = {"id", "nombre", "email", "rol", "activo"}
    assert set(usuario) == campos
    assert usuario["nombre"] == "Empleado QA"
    assert cliente.post("/usuarios", headers=admin, json=datos).status_code == 409
    assert cliente.post("/usuarios", headers=admin, json={**datos, "nombre": "   "}).status_code == 422
    assert cliente.post("/usuarios", headers=admin, json={**datos, "contraseña": " " * 8}).status_code == 422

    listado = cliente.get("/usuarios?pagina=1&limite=1", headers=admin)
    assert listado.status_code == 200
    assert len(listado.json()) == 1
    assert set(listado.json()[0]) == campos
    assert int(listado.headers["X-Total-Count"]) >= 2

    token = cliente.post("/login", json={"email": email, "contraseña": datos["contraseña"]}).json()[
        "access_token"
    ]
    lector = {"Authorization": f"Bearer {token}"}
    ruta = f"/usuarios/{usuario['id']}"
    assert cliente.get("/usuarios", headers=lector).status_code == 403
    assert cliente.patch(ruta, headers=lector, json={"rol": "admin"}).status_code == 403
    r = cliente.patch(ruta, headers=admin, json={"rol": "admin"})
    assert r.status_code == 200 and set(r.json()) == campos
    assert cliente.get("/usuarios", headers=lector).status_code == 200
    assert cliente.patch(ruta, headers=lector, json={"activo": False}).status_code == 403
    assert cliente.patch(ruta, headers=admin, json={"activo": False}).json()["activo"] is False
    assert cliente.get("/usuarios/me", headers=lector).status_code == 401
    assert cliente.patch(ruta, headers=admin, json={"activo": True}).status_code == 200
    assert cliente.get("/usuarios/me", headers=lector).status_code == 401


def test_crud_vehiculos_y_busqueda(cliente, admin, datos_vehiculo):
    marca = "QA%_" + uuid4().hex[:8]
    original = {**datos_vehiculo, "marca": marca}
    r = cliente.post("/vehiculos", headers=admin, json=original)
    assert r.status_code == 201
    assert r.json()["precio"] == "245000.49"
    ruta = f"/vehiculos/{r.json()['id']}"
    assert cliente.get(ruta, headers=admin).json()["marca"] == marca
    r = cliente.put(ruta, headers=admin, json={**original, "estado": "apartado", "precio": "330.20"})
    assert r.json()["precio"] == "330.20"

    filtros = {
        "marca": marca,
        "modelo": original["modelo"],
        "precio_min": "330.20",
        "estado": "apartado",
        "limite": 1,
    }
    r = cliente.get("/vehiculos", headers=admin, params=filtros)
    assert r.status_code == 200
    assert r.headers["X-Total-Count"] == "1"
    assert r.json()[0]["estado"] == "apartado"
    assert cliente.get("/vehiculos", headers=admin, params={**filtros, "pagina": 2}).json() == []
    assert cliente.get("/vehiculos?precio_min=10&precio_max=9", headers=admin).status_code == 422
    assert cliente.get("/vehiculos?estado=invalido", headers=admin).status_code == 422
    assert cliente.get("/vehiculos/estadisticas", headers=admin).json()["total"] >= 1
    assert cliente.delete(ruta, headers=admin).status_code == 200
    assert cliente.get(ruta, headers=admin).status_code == 404
    assert cliente.delete(ruta, headers=admin).status_code == 404


@pytest.mark.parametrize(
    "cambio",
    [
        {"marca": "   "},
        {"modelo": ""},
        {"precio": "NaN"},
        {"precio": "0.00"},
        {"precio": "1.999"},
        {"kilometraje": -1},
        {"kilometraje": True},
        {"estado": "invalidado"},
    ],
)
def test_vehiculo_invalido(cliente, admin, datos_vehiculo, cambio):
    assert cliente.post("/vehiculos", headers=admin, json={**datos_vehiculo, **cambio}).status_code == 422


def generar_png(tamaño=(16, 16)):
    contenido = io.BytesIO()
    Image.new("RGB", tamaño, "blue").save(contenido, "PNG")
    return contenido.getvalue()


def ruta_fotos(cliente, admin, datos_vehiculo):
    vehiculo = cliente.post("/vehiculos", headers=admin, json=datos_vehiculo).json()
    return f"/vehiculos/{vehiculo['id']}/imagenes"


def adjuntar(cliente, admin, ruta, contenido):
    return cliente.post(ruta, headers=admin, files={"archivo": ("foto.png", contenido, "image/png")})


def test_carga_portada_eliminacion_y_limites(cliente, admin, datos_vehiculo):
    ruta = ruta_fotos(cliente, admin, datos_vehiculo)
    assert adjuntar(cliente, admin, ruta, b"archivo de prueba").status_code == 422
    assert adjuntar(cliente, admin, ruta, b"a" * (almacenamiento.MAX_BYTES + 1)).status_code == 413
    assert adjuntar(cliente, admin, ruta, generar_png((6001, 1))).status_code == 422
    png = generar_png()
    primera = adjuntar(cliente, admin, ruta, png).json()
    segunda = adjuntar(cliente, admin, ruta, png).json()
    assert primera["principal"] and not segunda["principal"]
    assert cliente.get(primera["url"]).content == png
    assert cliente.put(f"{ruta}/{segunda['id']}/principal", headers=admin).status_code == 200
    assert cliente.delete(f"{ruta}/{segunda['id']}", headers=admin).status_code == 200
    assert cliente.get(segunda["url"]).status_code == 404
    vehiculo = ruta.removesuffix("/imagenes")
    assert cliente.get(vehiculo, headers=admin).json()["imagenes"] == [primera]
    otro = ruta_fotos(cliente, admin, datos_vehiculo)
    assert cliente.delete(f"{otro}/{primera['id']}", headers=admin).status_code == 404
    for _ in range(9):
        assert adjuntar(cliente, admin, ruta, png).status_code == 201
    assert adjuntar(cliente, admin, ruta, png).status_code == 409
    assert cliente.delete(vehiculo, headers=admin).status_code == 200
    assert cliente.get(primera["url"]).status_code == 404


def test_error_cloudinary_con_limpieza_reintentable(cliente, admin, datos_vehiculo, monkeypatch):
    def fallar(*args, **kwargs):
        raise almacenamiento.CloudinaryError("fallo ficticio")

    monkeypatch.setattr(almacenamiento, "IMAGE_STORAGE", "cloudinary")
    monkeypatch.setattr(almacenamiento, "configurar_cloudinary", lambda: None)
    monkeypatch.setattr(almacenamiento.cloudinary.uploader, "upload", fallar)
    monkeypatch.setattr(almacenamiento.cloudinary.uploader, "destroy", fallar)
    ruta = ruta_fotos(cliente, admin, datos_vehiculo)
    assert adjuntar(cliente, admin, ruta, generar_png()).status_code == 502
    assert cliente.get(ruta.removesuffix("/imagenes"), headers=admin).json()["imagenes"] == []
    with SessionLocal() as db:
        pendientes = select(BorradoImagenPendiente).where(BorradoImagenPendiente.public_id.is_not(None))
        pendiente = db.scalars(pendientes).one()
        assert pendiente.public_id.startswith(almacenamiento.PREFIJO_NUBE)
        monkeypatch.setattr(
            almacenamiento.cloudinary.uploader, "destroy", lambda *a, **kw: {"result": "not found"}
        )
        assert fotografias.procesar_borrado(db, pendiente.id)
        assert db.scalar(select(func.count()).select_from(pendientes.subquery())) == 0


def test_cloudinary_conserva_public_id_y_borra_por_identificador(cliente, admin, datos_vehiculo, monkeypatch):
    def subir(_contenido, public_id, **_kwargs):
        return {"public_id": public_id, "secure_url": "https://res.cloudinary.com/qa/image/upload/foto.png"}

    destruidos = []

    def borrar(public_id, **_kwargs):
        destruidos.append(public_id)
        return {"result": "ok"}

    monkeypatch.setattr(almacenamiento, "IMAGE_STORAGE", "cloudinary")
    monkeypatch.setattr(almacenamiento, "configurar_cloudinary", lambda: None)
    monkeypatch.setattr(almacenamiento.cloudinary.uploader, "upload", subir)
    monkeypatch.setattr(almacenamiento.cloudinary.uploader, "destroy", borrar)
    ruta = ruta_fotos(cliente, admin, datos_vehiculo)
    foto = adjuntar(cliente, admin, ruta, generar_png()).json()
    assert set(foto) == {"id", "url", "principal"}
    assert cliente.delete(f"{ruta}/{foto['id']}", headers=admin).status_code == 200
    assert len(destruidos) == 1 and destruidos[0].startswith(almacenamiento.PREFIJO_NUBE)


@pytest.mark.postgres
def test_cargas_concurrentes(cliente, admin, datos_vehiculo):
    if engine.dialect.name != "postgresql":
        pytest.skip("Requiere PostgreSQL para verificar SELECT FOR UPDATE")
    ruta = ruta_fotos(cliente, admin, datos_vehiculo)
    png = generar_png()

    def subir(_):
        return adjuntar(cliente, admin, ruta, png).status_code

    with ThreadPoolExecutor(max_workers=4) as pool:
        codigos = list(pool.map(subir, range(12)))
    assert codigos.count(201) == 10
    assert codigos.count(409) == 2
    imagenes = cliente.get(ruta.removesuffix("/imagenes"), headers=admin).json()["imagenes"]
    assert len(imagenes) == 10
    assert sum(img["principal"] for img in imagenes) == 1
