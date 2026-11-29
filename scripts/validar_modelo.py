import json
import sys
import math
from pathlib import Path

# Cargar configuración de calidad
with open("config/quality_gates.json") as archivo:
    umbrales = json.load(archivo)

# Cargar resultados del entrenamiento
with open("modelo/metadatos_candidato.json") as archivo:
    metadatos = json.load(archivo)

metricas = metadatos["metricas"]

resultados = {}
aprobado = True

print("VALIDACION DE CALIDAD DEL MODELO")
print("-" * 50)

for nombre, minimo in umbrales.items():
    valor = metricas.get(nombre)

    cumple = (
        isinstance(valor, (int, float))
        and math.isfinite(valor)
        and minimo <= valor <= 1
    )

    resultados[nombre] = {
        "valor": valor,
        "minimo": minimo,
        "cumple": cumple
    }

    estado = "APROBADO" if cumple else "RECHAZADO"

    print(f"{nombre}: {valor} | Minimo: {minimo} | {estado}")

    if not cumple:
        aprobado = False

# Guardar evidencia de validación
informe = {
    "modelo_aprobado": aprobado,
    "resultados": resultados
}

Path("modelo").mkdir(exist_ok=True)

with open("modelo/validacion_candidato.json", "w") as archivo:
    json.dump(informe, archivo, indent=4)

print("-" * 50)

if aprobado:
    print("MODELO APROBADO")
    sys.exit(0)
else:
    print("MODELO RECHAZADO")
    sys.exit(1)
