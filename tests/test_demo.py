def test_demo_usa_solo_datos_ficticios_y_permite_filtros(cliente, admin, datos_vehiculo):
    privado = cliente.post("/vehiculos", headers=admin, json=datos_vehiculo)
    assert privado.status_code == 201
    r = cliente.get("/demo/vehiculos", params={"marca": "toyota", "limite": 1})
    assert r.status_code == 200
    assert r.headers["X-Total-Count"] == "2"
    assert r.json()[0]["modelo"] == "Corolla"
    assert cliente.get("/demo/vehiculos/4").json()["modelo"] == "Corolla"
    assert cliente.get("/demo/vehiculos/99999").status_code == 404
    assert cliente.get("/demo/vehiculos", params={"marca": datos_vehiculo["marca"]}).json() == []
    assert cliente.get("/demo/vehiculos/estadisticas").json()["total"] == 6


def test_demo_no_abre_sesion_ni_habilita_escrituras(cliente, datos_vehiculo):
    r = cliente.get("/demo/vehiculos")
    assert r.status_code == 200
    assert "set-cookie" not in r.headers
    assert cliente.get("/vehiculos").status_code == 401
    assert cliente.get("/usuarios/me").status_code == 401
    assert cliente.post("/vehiculos", json=datos_vehiculo).status_code == 401
    assert cliente.post("/demo/vehiculos", json=datos_vehiculo).status_code == 405
    assert cliente.put("/demo/vehiculos/4", json=datos_vehiculo).status_code == 405
    assert cliente.delete("/demo/vehiculos/4").status_code == 405
