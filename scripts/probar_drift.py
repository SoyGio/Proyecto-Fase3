import argparse
import json
import urllib.request
import numpy as np

from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import train_test_split

parser = argparse.ArgumentParser()

parser.add_argument(
    "--escenario",
    choices=["estable", "alterado"],
    required=True
)

args = parser.parse_args()

datos = load_breast_cancer(as_frame=True)

X = datos.data
y = (datos.target == 0).astype(int)

X_train, _, _, _ = train_test_split(
    X, y,
    test_size=0.20,
    stratify=y,
    random_state=42
)

muestras = X_train.to_numpy().copy()

if args.escenario == "alterado":

    # Alteracion sintetica de cuatro variables
    variables = [
        "mean radius",
        "mean texture",
        "mean perimeter",
        "mean area"
    ]

    for variable in variables:
        indice = X_train.columns.get_loc(variable)
        muestras[:, indice] *= 1.5

    # Llenar completamente la ventana movil
    muestras = np.tile(muestras, (3, 1))[:1000]

print("PRUEBA CONTROLADA DE DATA DRIFT")
print("Escenario:", args.escenario.upper())
print("Muestras:", len(muestras))
print("-" * 60)

exitosas = 0

for muestra in muestras:

    payload = json.dumps({
        "valores": muestra.tolist()
    }).encode()

    solicitud = urllib.request.Request(
        "http://localhost:8000/predict",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(
        solicitud, timeout=10
    ) as respuesta:
        assert respuesta.status == 200
        respuesta.read()
        exitosas += 1

print("Solicitudes exitosas:", exitosas)

with urllib.request.urlopen(
    "http://localhost:8000/drift",
    timeout=10
) as respuesta:

    resultado = json.loads(respuesta.read())

print("Estado:", resultado["estado_general"])
print("Muestras en ventana:", resultado["muestras_ventana"])
print("Variables estables:", resultado["variables_estables"])
print("Variables moderadas:", resultado["variables_moderadas"])
print("Variables significativas:",
      resultado["variables_significativas"])

print("\nTOP 10 VARIABLES POR PSI")
print("-" * 60)

for variable in resultado["resultados"][:10]:
    print(
        f'{variable["variable"]:25s} '
        f'PSI: {variable["psi"]:8.4f} '
        f'{variable["estado"]}'
    )

if args.escenario == "estable":
    assert resultado["estado_general"] == "ESTABLE"
else:
    assert resultado["estado_general"] == "DRIFT_SIGNIFICATIVO"

print("\nPRUEBA SUPERADA")
