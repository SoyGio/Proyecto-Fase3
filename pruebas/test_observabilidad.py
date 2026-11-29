from fastapi.testclient import TestClient

from app.main import app

cliente = TestClient(app)


def test_endpoint_observabilidad():

    respuesta = cliente.get("/observability")

    assert respuesta.status_code == 200

    datos = respuesta.json()

    assert set(datos) == {
        "metricas",
        "slo",
        "auditoria",
        "drift",
        "disponibilidad"
    }


def test_consistencia_metricas_slo():

    respuesta = cliente.get("/observability")

    assert respuesta.status_code == 200

    datos = respuesta.json()

    for indicador in datos["slo"]["indicadores"]:

        nombre = indicador["indicador"]

        assert datos["metricas"][nombre] == (
            indicador["valor"]
        )


def test_trazabilidad_observabilidad():

    datos = cliente.get(
        "/observability"
    ).json()

    version = datos["metricas"]["version_modelo"]

    assert version == datos["drift"]["version_modelo"]
    assert version == datos["auditoria"]["version_modelo"]

    assert len(
        datos["metricas"]["sha256_modelo"]
    ) == 64

    assert len(
        datos["auditoria"]["registros"]
    ) <= 10


def test_dashboard_disponible():

    respuesta = cliente.get("/dashboard")

    assert respuesta.status_code == 200
    assert "text/html" in respuesta.headers[
        "content-type"
    ]

    assert "/observability" in respuesta.text
    assert "Data Drift" in respuesta.text
    assert "Disponibilidad" in respuesta.text
