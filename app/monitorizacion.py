import time
import threading
import uuid
from collections import deque
from datetime import datetime, timezone

import numpy as np
import psutil


INICIO = time.monotonic()
BLOQUEO = threading.Lock()

# Contadores acumulados desde el inicio del proceso
TOTAL = 0
EXITOSAS = 0
ERRORES_CLIENTE = 0
ERRORES_SERVIDOR = 0

# Ventanas acotadas para evitar crecimiento de memoria
LATENCIAS = deque(maxlen=10000)
AUDITORIA = deque(maxlen=200)
SOLICITUDES_RECIENTES = deque(maxlen=100000)

PROCESO = psutil.Process()
PROCESO.cpu_percent(interval=None)


def registrar_solicitud(latencia_ms, estado_http, version):
    global TOTAL, EXITOSAS
    global ERRORES_CLIENTE, ERRORES_SERVIDOR

    ahora = time.monotonic()

    with BLOQUEO:
        TOTAL += 1

        if 200 <= estado_http < 300:
            EXITOSAS += 1
            LATENCIAS.append(latencia_ms)
        elif 400 <= estado_http < 500:
            ERRORES_CLIENTE += 1
        elif estado_http >= 500:
            ERRORES_SERVIDOR += 1

        SOLICITUDES_RECIENTES.append(ahora)

        AUDITORIA.append({
            "id": str(uuid.uuid4()),
            "fecha": datetime.now(timezone.utc).isoformat(),
            "endpoint": "/predict",
            "version_modelo": version,
            "estado_http": estado_http,
            "latencia_ms": round(latencia_ms, 2)
        })


def obtener_metricas():
    ahora = time.monotonic()
    uptime = ahora - INICIO

    with BLOQUEO:
        while (
            SOLICITUDES_RECIENTES
            and SOLICITUDES_RECIENTES[0] < ahora - 60
        ):
            SOLICITUDES_RECIENTES.popleft()

        latencias = list(LATENCIAS)

        errores = ERRORES_CLIENTE + ERRORES_SERVIDOR

        return {
            "fecha": datetime.now(timezone.utc).isoformat(),
            "uptime_segundos": round(uptime, 2),
            "solicitudes_total": TOTAL,
            "solicitudes_exitosas": EXITOSAS,
            "errores_cliente": ERRORES_CLIENTE,
            "errores_servidor": ERRORES_SERVIDOR,
            "tasa_errores_pct": round(
                errores / TOTAL * 100, 2
            ) if TOTAL else None,
            "tasa_errores_servidor_pct": round(
                ERRORES_SERVIDOR / TOTAL * 100, 2
            ) if TOTAL else None,
            "latencia_promedio_ms": round(
                float(np.mean(latencias)), 2
            ) if latencias else None,
            "latencia_p95_ms": round(
                float(np.percentile(latencias, 95)), 2
            ) if latencias else None,
            "latencia_maxima_ms": round(
                max(latencias), 2
            ) if latencias else None,
            "muestras_latencia": len(latencias),
            "throughput_req_s": round(
                len(SOLICITUDES_RECIENTES)
                / max(min(uptime, 60), 0.001), 2
            ),
            "cpu_proceso_pct": round(
                PROCESO.cpu_percent(interval=None), 2
            ),
            "memoria_proceso_mib": round(
                PROCESO.memory_info().rss / 1024**2, 2
            )
        }


def obtener_auditoria():
    with BLOQUEO:
        return list(reversed(AUDITORIA))
