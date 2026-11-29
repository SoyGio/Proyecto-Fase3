import json
import threading
import numpy as np

from pathlib import Path
from collections import deque

RUTA = (
    Path(__file__).resolve().parent.parent
    / "config"
    / "referencia_drift.json"
)

REFERENCIA = json.loads(RUTA.read_text())

VARIABLES = list(REFERENCIA["variables"])

CORTES = [
    np.array(REFERENCIA["variables"][v]["cortes"])
    for v in VARIABLES
]

CONTEOS = [
    np.zeros(len(cortes) + 1, dtype=np.int64)
    for cortes in CORTES
]

BLOQUEO = threading.Lock()

VENTANA_MAXIMA = 1000
HISTORIAL_INTERVALOS = deque()

TOTAL_OBSERVACIONES = 0


def registrar_drift(valores):

    global TOTAL_OBSERVACIONES

    valores = np.asarray(valores, dtype=float)

    if valores.shape != (len(VARIABLES),):
        return

    if not np.isfinite(valores).all():
        return

    intervalos = tuple(
        int(np.searchsorted(cortes, valor, side="right"))
        for cortes, valor in zip(CORTES, valores)
    )

    with BLOQUEO:

        if len(HISTORIAL_INTERVALOS) >= VENTANA_MAXIMA:

            anteriores = HISTORIAL_INTERVALOS.popleft()

            for indice, intervalo in enumerate(anteriores):
                CONTEOS[indice][intervalo] -= 1

        HISTORIAL_INTERVALOS.append(intervalos)

        for indice, intervalo in enumerate(intervalos):
            CONTEOS[indice][intervalo] += 1

        TOTAL_OBSERVACIONES += 1


def calcular_psi(esperado, observado):

    epsilon = 0.000001

    esperado = np.maximum(
        np.asarray(esperado, dtype=float), epsilon
    )

    observado = np.maximum(
        np.asarray(observado, dtype=float), epsilon
    )

    esperado = esperado / esperado.sum()
    observado = observado / observado.sum()

    return float(np.sum(
        (observado - esperado)
        * np.log(observado / esperado)
    ))


def obtener_drift():

    with BLOQUEO:

        muestras = len(HISTORIAL_INTERVALOS)
        total = TOTAL_OBSERVACIONES
        conteos = [c.copy() for c in CONTEOS]

    resultado = {
        "metodo": "PSI",
        "muestras_ventana": muestras,
        "ventana_maxima": VENTANA_MAXIMA,
        "observaciones_acumuladas": total,
        "minimo_muestras": REFERENCIA["minimo_muestras"],
        "variables_evaluadas": len(VARIABLES),
        "variables_estables": 0,
        "variables_moderadas": 0,
        "variables_significativas": 0,
        "estado_general": "DATOS_INSUFICIENTES",
        "resultados": []
    }

    if muestras < REFERENCIA["minimo_muestras"]:
        return resultado

    for indice, variable in enumerate(VARIABLES):

        esperado = REFERENCIA["variables"][variable][
            "proporciones"
        ]

        observado = conteos[indice] / muestras

        psi = calcular_psi(esperado, observado)

        if psi >= REFERENCIA["umbral_significativo"]:
            estado = "SIGNIFICATIVO"
            resultado["variables_significativas"] += 1

        elif psi >= REFERENCIA["umbral_moderado"]:
            estado = "MODERADO"
            resultado["variables_moderadas"] += 1

        else:
            estado = "ESTABLE"
            resultado["variables_estables"] += 1

        resultado["resultados"].append({
            "variable": variable,
            "psi": round(psi, 4),
            "estado": estado
        })

    resultado["resultados"].sort(
        key=lambda x: x["psi"],
        reverse=True
    )

    if resultado["variables_significativas"]:
        resultado["estado_general"] = "DRIFT_SIGNIFICATIVO"

    elif resultado["variables_moderadas"]:
        resultado["estado_general"] = "DRIFT_MODERADO"

    else:
        resultado["estado_general"] = "ESTABLE"

    return resultado
