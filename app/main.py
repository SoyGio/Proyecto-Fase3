
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import json
import hashlib
from app.disponibilidad import obtener_disponibilidad

from app.drift import (
    registrar_drift,
    obtener_drift,
    VARIABLES
)
from app.slo import evaluar_slo
import time

from app.monitorizacion import (
    registrar_solicitud,
    obtener_metricas,
    obtener_auditoria
)
from fastapi import FastAPI, HTTPException, Request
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

        registrar_drift(datos.valores)

        return {
            "prediccion": prediccion,
            "clasificacion": "Maligno" if prediccion == 1 else "Benigno",
            "probabilidad_maligno": round(probabilidad, 4),
            "umbral": umbral,
            "version_modelo": VERSION_MODELO,
            "advertencia": "Resultado de uso exclusivamente academico. No constituye un diagnostico medico."
        }

    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))


# Monitorizacion de solicitudes de inferencia
@app.middleware("http")
async def monitorizar_solicitudes(request: Request, call_next):

    if request.url.path != "/predict":
        return await call_next(request)

    inicio = time.perf_counter()
    estado = 500

    try:
        respuesta = await call_next(request)
        estado = respuesta.status_code
        return respuesta

    finally:
        latencia = (time.perf_counter() - inicio) * 1000

        registrar_solicitud(
            latencia,
            estado,
            VERSION_MODELO
        )


@app.get("/metrics")
def metricas_operativas():
    return {
        "version_modelo": VERSION_MODELO,
        "sha256_modelo": HASH_MODELO,
        **obtener_metricas()
    }


@app.get("/audit")
def auditoria_operativa():
    return {
        "version_modelo": VERSION_MODELO,
        "registros": obtener_auditoria()
    }


@app.get("/slo")
def estado_slo():
    return evaluar_slo(obtener_metricas())


@app.get("/dashboard")
def dashboard():
    ruta = Path(__file__).resolve().parent / "static" / "dashboard.html"
    return FileResponse(ruta)


# Verificar orden de variables de la referencia
if COLUMNAS != VARIABLES:
    raise RuntimeError("Orden de variables de drift incorrecto")


@app.get("/drift")
def estado_drift():
    return {
        "version_modelo": VERSION_MODELO,
        **obtener_drift()
    }


@app.get("/availability")
def disponibilidad_historica():
    return obtener_disponibilidad()


@app.get("/observability")
def observabilidad():

    metricas = {
        "version_modelo": VERSION_MODELO,
        "sha256_modelo": HASH_MODELO,
        **obtener_metricas()
    }

    return {
        "metricas": metricas,
        "slo": evaluar_slo(metricas),
        "auditoria": {
            "version_modelo": VERSION_MODELO,
            "registros": obtener_auditoria()[:10]
        },
        "drift": {
            "version_modelo": VERSION_MODELO,
            **obtener_drift()
        },
        "disponibilidad": obtener_disponibilidad()
    }
