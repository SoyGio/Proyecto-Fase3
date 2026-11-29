import json
import joblib
import numpy as np
from pathlib import Path
from datetime import datetime, timezone

from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    confusion_matrix
)

# Cargar datos
datos = load_breast_cancer(as_frame=True)
X = datos.data
y = (datos.target == 0).astype(int)

# Validar datos
assert X.shape[1] == 30
assert not X.isnull().any().any()
assert np.isfinite(X.to_numpy()).all()
assert set(y.unique()) == {0, 1}

# Dividir datos
X_train, X_test, y_train, y_test = train_test_split(
    X, y,
    test_size=0.20,
    stratify=y,
    random_state=42
)

# Entrenar modelo
modelo = make_pipeline(
    StandardScaler(),
    LogisticRegression(
        C=0.1,
        max_iter=2000,
        random_state=42
    )
)

modelo.fit(X_train, y_train)

# Evaluar modelo
probabilidades = modelo.predict_proba(X_test)[:, 1]
predicciones = (probabilidades >= 0.5).astype(int)

metricas = {
    "accuracy": float(accuracy_score(y_test, predicciones)),
    "precision_maligno": float(precision_score(y_test, predicciones)),
    "recall_maligno": float(recall_score(y_test, predicciones)),
    "f1_maligno": float(f1_score(y_test, predicciones)),
    "roc_auc": float(roc_auc_score(y_test, probabilidades)),
    "matriz_confusion": confusion_matrix(
        y_test, predicciones, labels=[0, 1]
    ).tolist()
}

# Metadatos del entrenamiento
metadatos = {
    "modelo": "regresion_logistica",
    "fecha_entrenamiento": datetime.now(timezone.utc).isoformat(),
    "dataset": "Breast Cancer Wisconsin",
    "registros": len(X),
    "variables": X.shape[1],
    "registros_entrenamiento": len(X_train),
    "registros_evaluacion": len(X_test),
    "semilla": 42,
    "umbral": 0.5,
    "clase_positiva": "Maligno",
    "hiperparametros": {
        "C": 0.1,
        "max_iter": 2000
    },
    "metricas": metricas
}

# Guardar modelo candidato sin reemplazar el original
ruta = Path("modelo")
ruta.mkdir(exist_ok=True)

joblib.dump(modelo, ruta / "modelo_candidato.joblib")

with open(ruta / "metadatos_candidato.json", "w") as archivo:
    json.dump(metadatos, archivo, indent=4)

print("Entrenamiento completado")
print("Registros de entrenamiento:", len(X_train))
print("Registros de evaluación:", len(X_test))
print(json.dumps(metricas, indent=4))
print("Modelo candidato guardado correctamente")
