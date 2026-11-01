
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

# Crear la aplicación
app = FastAPI(title="Clasificación de tumores - Proyecto Fase II")

# Cargar el modelo entrenado en Colab
RUTA_MODELO = Path(__file__).resolve().parent.parent / "modelo" / "modelo_clasificacion.joblib"
modelo = joblib.load(RUTA_MODELO)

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
    return {"estado": "activo", "modelo": "regresion_logistica"}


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
            "advertencia": "Resultado generado exclusivamente para esta fase II."
        }

    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))
