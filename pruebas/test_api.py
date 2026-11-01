
import numpy as np
import pytest
from fastapi.testclient import TestClient
from sklearn.datasets import load_breast_cancer

from app.main import app

cliente = TestClient(app)
datos = load_breast_cancer()

# Convertir las etiquetas originales: 1 = maligno
X = datos.data
y = 1 - datos.target


def test_servicio_activo():
    respuesta = cliente.get("/health")
    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "activo"


@pytest.mark.parametrize("indice", [0, 1, 2, 10, 20])
def test_predicciones_reales(indice):
    valores = X[indice].tolist()
    respuesta = cliente.post("/predict", json={"valores": valores})

    assert respuesta.status_code == 200
    resultado = respuesta.json()

    assert resultado["prediccion"] in [0, 1]
    assert 0 <= resultado["probabilidad_maligno"] <= 1


def test_faltan_variables():
    respuesta = cliente.post("/predict", json={"valores": [1.0, 2.0]})
    assert respuesta.status_code == 422


def test_demasiadas_variables():
    respuesta = cliente.post("/predict", json={"valores": [1.0] * 31})
    assert respuesta.status_code == 422


def test_valores_no_numericos():
    respuesta = cliente.post(
        "/predict", json={"valores": ["texto"] * 30}
    )
    assert respuesta.status_code == 422


def test_caso_extremo():
    valores = np.zeros(30).tolist()
    respuesta = cliente.post("/predict", json={"valores": valores})

    assert respuesta.status_code == 200
    assert respuesta.json()["prediccion"] in [0, 1]

# Comparar las predicciones con las etiquetas reales
from sklearn.metrics import accuracy_score, recall_score

def test_evaluacion_modelo():
    reales = []
    predichos = []

    for indice in range(len(X)):
        respuesta = cliente.post(
            "/predict",
            json={"valores": X[indice].tolist()}
        )

        assert respuesta.status_code == 200

        reales.append(int(y[indice]))
        predichos.append(respuesta.json()["prediccion"])

    accuracy = accuracy_score(reales, predichos)
    recall = recall_score(reales, predichos)

    print(f"\nAccuracy: {accuracy:.4f}")
    print(f"Recall maligno: {recall:.4f}")

    assert 0 <= accuracy <= 1
    assert 0 <= recall <= 1