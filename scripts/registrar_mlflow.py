import json
import os
import hashlib
from pathlib import Path

import mlflow

# Configurar almacenamiento de experimentos
mlflow.set_tracking_uri(Path("mlruns").resolve().as_uri())
mlflow.set_experiment("Clasificacion_Tumores")

# Recuperar resultados del entrenamiento
ruta = Path("modelo")

with open(ruta / "metadatos_candidato.json") as archivo:
    metadatos = json.load(archivo)

with open(ruta / "validacion_candidato.json") as archivo:
    validacion = json.load(archivo)

# Comprobar aprobación del candidato
if not validacion["modelo_aprobado"]:
    raise RuntimeError("El modelo no supero los Quality Gates")

# Identificar el artefacto
ruta_modelo = ruta / "modelo_candidato.joblib"

hash_modelo = hashlib.sha256(
    ruta_modelo.read_bytes()
).hexdigest()

# Registrar experimento
with mlflow.start_run(run_name="Regresion_Logistica") as run:

    mlflow.log_params(metadatos["hiperparametros"])

    mlflow.log_param("semilla", metadatos["semilla"])
    mlflow.log_param("umbral", metadatos["umbral"])
    mlflow.log_param("dataset", metadatos["dataset"])
    mlflow.log_param(
        "registros_entrenamiento",
        metadatos["registros_entrenamiento"]
    )
    mlflow.log_param(
        "registros_evaluacion",
        metadatos["registros_evaluacion"]
    )

    # Registrar metricas numericas
    for nombre, valor in metadatos["metricas"].items():
        if isinstance(valor, (int, float)):
            mlflow.log_metric(nombre, valor)

    # Registrar trazabilidad
    mlflow.set_tag("quality_gates", "APROBADO")
    mlflow.set_tag("modelo", metadatos["modelo"])
    mlflow.set_tag("sha256_modelo", hash_modelo)
    mlflow.set_tag(
        "git_commit",
        os.getenv("GIT_COMMIT", "no_disponible")
    )

    # Registrar artefactos
    mlflow.log_artifact(str(ruta_modelo))
    mlflow.log_artifact(
        str(ruta / "metadatos_candidato.json")
    )
    mlflow.log_artifact(
        str(ruta / "validacion_candidato.json")
    )

    print("Experimento registrado correctamente")
    print("Run ID:", run.info.run_id)
    print("Quality Gates: APROBADO")
    print("SHA256:", hash_modelo)
