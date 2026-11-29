import json
import numpy as np

from pathlib import Path
from datetime import datetime, timezone
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import train_test_split

datos = load_breast_cancer(as_frame=True)

X = datos.data
y = (datos.target == 0).astype(int)

X_train, _, _, _ = train_test_split(
    X, y,
    test_size=0.20,
    stratify=y,
    random_state=42
)

referencia = {
    "dataset": "Breast Cancer Wisconsin",
    "fecha_generacion": datetime.now(timezone.utc).isoformat(),
    "registros_entrenamiento": len(X_train),
    "semilla": 42,
    "metodo": "Population Stability Index",
    "minimo_muestras": 100,
    "umbral_moderado": 0.10,
    "umbral_significativo": 0.25,
    "variables": {}
}

for columna in X_train.columns:

    valores = X_train[columna].to_numpy()

    cortes = np.unique(
        np.quantile(valores, np.linspace(0, 1, 11)[1:-1])
    )

    intervalos = np.concatenate((
        [-np.inf], cortes, [np.inf]
    ))

    frecuencias, _ = np.histogram(
        valores, bins=intervalos
    )

    proporciones = frecuencias / len(valores)

    referencia["variables"][columna] = {
        "cortes": cortes.tolist(),
        "proporciones": proporciones.tolist()
    }

ruta = Path("config/referencia_drift.json")

ruta.write_text(
    json.dumps(referencia, indent=4)
)

print("REFERENCIA DE DATA DRIFT GENERADA")
print("Dataset:", referencia["dataset"])
print("Registros:", len(X_train))
print("Variables:", len(referencia["variables"]))
print("Metodo: PSI")
print("Muestra minima:", referencia["minimo_muestras"])
print("Archivo:", ruta)
