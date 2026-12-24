def test_invitado_solo_consulta_vehiculos_publicados(cliente, admin, credenciales, datos_vehiculo):
    privado = cliente.post("/vehiculos", headers=admin, json=datos_vehiculo).json()["id"]
    publico = cliente.post("/vehiculos", headers=admin, json=datos_vehiculo).json()["id"]
    vendido = cliente.post("/vehiculos", headers=admin, json={**datos_vehiculo, "estado": "vendido"}).json()[
        "id"
    ]
    for vehiculo_id in (publico, vendido):
        assert (
            cliente.put(
                f"/vehiculos/{vehiculo_id}/publicacion", headers=admin, json={"publicado": True}
            ).status_code
            == 200
        )

    _, datos = credenciales("invitado")
    login = cliente.post("/login", json=datos)
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    assert cliente.get("/usuarios/me", headers=headers).json()["rol"] == "invitado"
    listado = cliente.get("/vehiculos", headers=headers)
    assert listado.headers["X-Total-Count"] == "1"
    assert [v["id"] for v in listado.json()] == [publico]
    assert "usuario_id" not in listado.json()[0]
    detalle = cliente.get(f"/vehiculos/{publico}", headers=headers)
    assert detalle.status_code == 200
    assert "usuario_id" not in detalle.json()
    assert cliente.get(f"/vehiculos/{privado}", headers=headers).status_code == 404
    assert cliente.get(f"/vehiculos/{vendido}", headers=headers).status_code == 404
    assert cliente.get("/vehiculos/estadisticas", headers=headers).status_code == 403
    assert cliente.get("/usuarios", headers=headers).status_code == 403
    assert cliente.post("/vehiculos", headers=headers, json=datos_vehiculo).status_code == 403
    assert cliente.put(f"/vehiculos/{publico}", headers=headers, json=datos_vehiculo).status_code == 403
    assert cliente.delete(f"/vehiculos/{publico}", headers=headers).status_code == 403
    ruta = f"/vehiculos/{publico}/publicacion"
    assert cliente.put(ruta, headers=headers, json={"publicado": False}).status_code == 403
    assert cliente.put(ruta, headers=admin, json={"publicado": False}).status_code == 200
    assert cliente.get(f"/vehiculos/{publico}", headers=headers).status_code == 404

    listado = cliente.get("/vehiculos", headers=headers, params={"pagina": 1, "limite": 1})
    assert listado.status_code == 200
    assert listado.headers["X-Total-Count"] == "0"
    assert listado.json() == []
