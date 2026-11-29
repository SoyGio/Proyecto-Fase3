import json
import joblib
from pathlib import Path

from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score
)

datos = load_breast_cancer(as_frame=True)
X = datos.data
y = (datos.target == 0).astype(int)

_, X_test, _, y_test = train_test_split(
    X, y,
    test_size=0.20,
    stratify=y,
    random_state=42
)

modelo = joblib.load("modelo/candidato.joblib") if Path(
    "modelo/candidato.joblib"
).exists() else joblib.load("modelo/modelo_candidato.joblib")

umbrales = json.loads(
    Path("config/quality_gates.json").read_text()
)

probabilidades = modelo.predict_proba(X_test)[:, 1]
predicciones = (probabilidades >= 0.5).astype(int)


def test_clases_modelo():
    assert list(modelo.classes_) == [0, 1]


def test_accuracy():
    assert accuracy_score(
        y_test, predicciones
    ) >= umbrales["accuracy"]


def test_precision():
    assert precision_score(
        y_test, predicciones
    ) >= umbrales["precision_maligno"]


def test_recall():
    assert recall_score(
        y_test, predicciones
    ) >= umbrales["recall_maligno"]


def test_f1():
    assert f1_score(
        y_test, predicciones
    ) >= umbrales["f1_maligno"]


def test_roc_auc():
    assert roc_auc_score(
        y_test, probabilidades
    ) >= umbrales["roc_auc"]
