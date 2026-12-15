from fastapi.testclient import TestClient

from main import app


# PRUEBA 1: Consultar vehículos sin iniciar sesión.
def test_consultar_vehiculos_sin_token():
    with TestClient(app) as cliente:
        respuesta = cliente.get("/vehiculos")

    assert respuesta.status_code == 401


# PRUEBA 2: Crear vehículo sin iniciar sesión.
def test_crear_vehiculo_sin_token():
    with TestClient(app) as cliente:
        respuesta = cliente.post("/vehiculos", json={})

    assert respuesta.status_code == 401


# PRUEBA 3: Consultar usuarios sin iniciar sesión.
def test_consultar_usuarios_sin_token():
    with TestClient(app) as cliente:
        respuesta = cliente.get("/usuarios")

    assert respuesta.status_code == 401


# PRUEBA 4: Consultar perfil sin iniciar sesión.
def test_consultar_perfil_sin_token():
    with TestClient(app) as cliente:
        respuesta = cliente.get("/usuarios/me")

    assert respuesta.status_code == 401


def test_usuario_sin_permiso_no_puede_crear_vehiculo():
    from uuid import uuid4

    from database import SessionLocal
    from models import Usuario
    from security import hash_password

    correo = f"lector-{uuid4().hex}@example.com"
    contrasena = "contrasena-ficticia-de-prueba"

    with SessionLocal() as db:
        db.add(
            Usuario(
                nombre="Lector de prueba",
                email=correo,
                contraseña=hash_password(contrasena),
                rol="usuario",
                activo=True,
            )
        )
        db.commit()

    with TestClient(app) as cliente:
        login = cliente.post(
            "/login",
            json={
                "email": correo,
                "contraseña": contrasena,
            },
        )
        assert login.status_code == 200

        respuesta = cliente.post(
            "/vehiculos",
            headers={"Authorization": f"Bearer {login.json()['access_token']}"},
            json={"marca": "Marca QA", "modelo": "Modelo QA", "año": 2024, "precio": 100},
        )
        assert respuesta.status_code == 403


def test_admin_puede_crear_y_consultar_vehiculo():
    from uuid import uuid4

    from database import SessionLocal
    from models import Usuario
    from security import hash_password

    correo = f"admin-{uuid4().hex}@example.com"
    contrasena = "contrasena-ficticia-de-prueba"

    with SessionLocal() as db:
        db.add(
            Usuario(
                nombre="Admin de prueba",
                email=correo,
                contraseña=hash_password(contrasena),
                rol="admin",
                activo=True,
            )
        )
        db.commit()

    with TestClient(app) as cliente:
        login = cliente.post(
            "/login",
            json={
                "email": correo,
                "contraseña": contrasena,
            },
        )
        assert login.status_code == 200
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        datos = {"marca": "Marca QA", "modelo": "Modelo QA", "año": 2024, "precio": 100}
        alta = cliente.post("/vehiculos", headers=headers, json=datos)
        assert alta.status_code == 201
        vehiculo_id = alta.json()["id"]

        consulta = cliente.get(f"/vehiculos/{vehiculo_id}", headers=headers)
        assert consulta.status_code == 200
        assert consulta.json()["modelo"] == datos["modelo"]
