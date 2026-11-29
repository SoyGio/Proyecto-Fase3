import argparse
import json
import time
import urllib.request

import numpy as np

from concurrent.futures import ThreadPoolExecutor
from sklearn.datasets import load_breast_cancer

parser = argparse.ArgumentParser()
parser.add_argument("--clientes", type=int, default=1)
parser.add_argument("--duracion", type=int, default=30)
args = parser.parse_args()

datos = load_breast_cancer()

payloads = [
    json.dumps({
        "valores": muestra.tolist()
    }).encode()
    for muestra in datos.data
]

URL = "http://localhost:8000/predict"


def ejecutar_cliente(cliente, limite):

    latencias = []
    errores = 0
    indice = cliente

    while time.perf_counter() < limite:

        solicitud = urllib.request.Request(
            URL,
            data=payloads[indice % len(payloads)],
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        inicio = time.perf_counter()

        try:

            with urllib.request.urlopen(
                solicitud, timeout=10
            ) as respuesta:

                respuesta.read()

                if respuesta.status == 200:
                    latencias.append(
                        (time.perf_counter() - inicio) * 1000
                    )
                else:
                    errores += 1

        except Exception:
            errores += 1

        indice += 1

    return latencias, errores


inicio = time.perf_counter()
limite = inicio + args.duracion

with ThreadPoolExecutor(
    max_workers=args.clientes
) as ejecutor:

    futuros = [
        ejecutor.submit(ejecutar_cliente, i, limite)
        for i in range(args.clientes)
    ]

    resultados = [f.result() for f in futuros]

duracion = time.perf_counter() - inicio

latencias = [
    latencia
    for resultado, _ in resultados
    for latencia in resultado
]

errores = sum(
    error for _, error in resultados
)

exitosas = len(latencias)
total = exitosas + errores

print("PRUEBA DE RENDIMIENTO - FASE III")
print("=" * 55)
print("Clientes simultaneos:", args.clientes)
print("Solicitudes:", total)
print("Exitosas:", exitosas)
print("Errores:", errores)
print(f"Duracion: {duracion:.2f} s")

if latencias:
    print(f"Latencia promedio: {np.mean(latencias):.2f} ms")
    print(f"Latencia p95: {np.percentile(latencias, 95):.2f} ms")
    print(f"Latencia maxima: {max(latencias):.2f} ms")

print(f"Throughput: {total / duracion:.2f} req/s")
print(f"Throughput exitoso: {exitosas / duracion:.2f} req/s")
