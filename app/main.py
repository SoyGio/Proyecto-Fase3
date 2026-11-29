
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import json
import hashlib
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

# Crear la aplicación
app = FastAPI(title="Clasificación de tumores - Proyecto Fase III")


# Cargar la version activa del modelo
RUTA_BASE = Path(__file__).resolve().parent.parent

with open(RUTA_BASE / "config/modelo_activo.json") as archivo:
    configuracion = json.load(archivo)

VERSION_MODELO = configuracion["version"]

with open(RUTA_BASE / "config/registro_modelos.json") as archivo:
    registro = json.load(archivo)

informacion_modelo = registro[VERSION_MODELO]

RUTA_MODELO = RUTA_BASE / informacion_modelo["archivo"]

# Verificar integridad del modelo
HASH_MODELO = hashlib.sha256(
    RUTA_MODELO.read_bytes()
).hexdigest()

if HASH_MODELO != informacion_modelo["sha256"]:
    raise RuntimeError("Error de integridad del modelo")

modelo = joblib.load(RUTA_MODELO)

if list(modelo.classes_) != [0, 1]:
    raise RuntimeError("Clases del modelo incorrectas")


# Ubicación del frontend
RUTA_HTML = Path(__file__).resolve().parent / "static" / "index.html"

# Orden original de las variables del entrenamiento
COLUMNAS = [
    "mean radius", "mean texture", "mean perimeter",
    "mean area", "mean smoothness", "mean compactness",
    "mean concavity", "mean concave points", "mean symmetry",
    "mean fractal dimension", "radius error", "texture error",
    "perimeter error", "area error", "smoothness error",
    "compactness error", "concavity error",
    "concave points error", "symmetry error",
    "fractal dimension error", "worst radius",
    "worst texture", "worst perimeter", "worst area",
    "worst smoothness", "worst compactness",
    "worst concavity", "worst concave points",
    "worst symmetry", "worst fractal dimension"
]

class DatosEntrada(BaseModel):
    valores: list[float] = Field(min_length=30, max_length=30)


@app.get("/")
def inicio():
    return FileResponse(RUTA_HTML)



@app.get("/health")
def salud():
    return {
        "estado": "activo",
        "modelo": "regresion_logistica",
        "version": VERSION_MODELO,
        "integridad": "verificada"
    }


@app.get("/model/info")
def informacion():
    return {
        "modelo": "regresion_logistica",
        "version": VERSION_MODELO,
        "sha256": HASH_MODELO
    }

@app.post("/predict")
def predecir(datos: DatosEntrada):
    try:
        valores = pd.DataFrame([datos.valores], columns=COLUMNAS)

        if not np.isfinite(valores.to_numpy()).all():
            raise ValueError("Los valores deben ser finitos.")

        probabilidad = float(modelo.predict_proba(valores)[0][1])
        umbral = 0.5
        prediccion = int(probabilidad >= umbral)

        return {
            "prediccion": prediccion,
            "clasificacion": "Maligno" if prediccion == 1 else "Benigno",
            "probabilidad_maligno": round(probabilidad, 4),
            "umbral": umbral,
            "version_modelo": VERSION_MODELO,
            "advertencia": "Resultado generado exclusivamente para esta fase III."
        }

    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))
