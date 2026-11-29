import json
import hashlib
from pathlib import Path

from fastapi.testclient import TestClient
from sklearn.datasets import load_breast_cancer
from app.main import app

cliente = TestClient(app)

configuracion = json.loads(
    Path("config/modelo_activo.json").read_text()
)

registro = json.loads(
    Path("config/registro_modelos.json").read_text()
)

version = configuracion["version"]


def test_version_registrada():
    assert version in registro


def test_integridad_modelos():
    for informacion in registro.values():
        ruta = Path(informacion["archivo"])
        assert ruta.exists()

        hash_actual = hashlib.sha256(
            ruta.read_bytes()
        ).hexdigest()

        assert hash_actual == informacion["sha256"]


def test_version_activa():
    respuesta = cliente.get("/health")

    assert respuesta.status_code == 200
    assert respuesta.json()["version"] == version
    assert respuesta.json()["integridad"] == "verificada"


def test_informacion_modelo():
    respuesta = cliente.get("/model/info")

    assert respuesta.status_code == 200
    assert respuesta.json()["version"] == version
    assert respuesta.json()["sha256"] == registro[version]["sha256"]


def test_trazabilidad_prediccion():
    datos = load_breast_cancer()

    respuesta = cliente.post(
        "/predict",
        json={"valores": datos.data[0].tolist()}
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["version_modelo"] == version
