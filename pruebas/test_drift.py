import importlib
import numpy as np
import pytest

from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import train_test_split

from app import drift


@pytest.fixture
def motor():
    return importlib.reload(drift)


@pytest.fixture
def entrenamiento():

    datos = load_breast_cancer(as_frame=True)

    y = (datos.target == 0).astype(int)

    X_train, _, _, _ = train_test_split(
        datos.data,
        y,
        test_size=0.20,
        stratify=y,
        random_state=42
    )

    return X_train


def test_psi_distribuciones_identicas(motor):

    esperado = [0.2, 0.3, 0.5]

    psi = motor.calcular_psi(
        esperado, esperado
    )

    assert psi == pytest.approx(0)


def test_drift_datos_insuficientes(motor):

    resultado = motor.obtener_drift()

    assert resultado["muestras_ventana"] == 0
    assert resultado["estado_general"] == (
        "DATOS_INSUFICIENTES"
    )


def test_distribucion_estable(
    motor, entrenamiento
):

    for muestra in entrenamiento.to_numpy():
        motor.registrar_drift(muestra)

    resultado = motor.obtener_drift()

    assert resultado["estado_general"] == "ESTABLE"
    assert resultado["variables_estables"] == 30


def test_distribucion_alterada(
    motor, entrenamiento
):

    muestras = entrenamiento.to_numpy().copy()

    variables = [
        "mean radius",
        "mean texture",
        "mean perimeter",
        "mean area"
    ]

    for variable in variables:

        indice = entrenamiento.columns.get_loc(
            variable
        )

        muestras[:, indice] *= 1.5

    for muestra in muestras:
        motor.registrar_drift(muestra)

    resultado = motor.obtener_drift()

    assert resultado["estado_general"] == (
        "DRIFT_SIGNIFICATIVO"
    )

    detectadas = {
        r["variable"]
        for r in resultado["resultados"]
        if r["estado"] == "SIGNIFICATIVO"
    }

    assert detectadas == set(variables)


def test_ventana_movil_y_recuperacion(
    motor, entrenamiento
):

    originales = np.tile(
        entrenamiento.to_numpy(), (3, 1)
    )[:1000]

    alteradas = originales.copy()
    alteradas[:, :4] *= 1.5

    for muestra in alteradas:
        motor.registrar_drift(muestra)

    assert motor.obtener_drift()[
        "estado_general"
    ] == "DRIFT_SIGNIFICATIVO"

    for muestra in originales:
        motor.registrar_drift(muestra)

    resultado = motor.obtener_drift()

    assert resultado["muestras_ventana"] == 1000
    assert resultado["observaciones_acumuladas"] == 2000
    assert resultado["estado_general"] == "ESTABLE"
