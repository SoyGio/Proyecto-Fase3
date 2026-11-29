import argparse
import json
import sqlite3
import time
import urllib.request

from pathlib import Path
from datetime import datetime, timezone

parser = argparse.ArgumentParser()

parser.add_argument(
    "--puerto",
    type=int,
    choices=[8001, 8002],
    default=8001
)

args = parser.parse_args()

PUERTO = args.puerto
INTERVALO = 5

RUTA_BASE = Path(__file__).resolve().parent.parent

RUTA_DB = (
    RUTA_BASE / "almacenamiento"
    / f"disponibilidad_{PUERTO}.db"
)

RUTA_DB.parent.mkdir(exist_ok=True)

URL = f"http://127.0.0.1:{PUERTO}/health"

conexion = sqlite3.connect(RUTA_DB, timeout=10)

conexion.execute("PRAGMA journal_mode=WAL")

conexion.execute("""
    CREATE TABLE IF NOT EXISTS comprobaciones (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fecha TEXT NOT NULL,
        disponible INTEGER NOT NULL,
        latencia_ms REAL NOT NULL,
        estado_http INTEGER,
        version_modelo TEXT,
        detalle TEXT
    )
""")

conexion.commit()

anterior = conexion.execute("""
    SELECT disponible
    FROM comprobaciones
    ORDER BY id DESC
    LIMIT 1
""").fetchone()

estado_anterior = anterior[0] if anterior else None

print("MONITOR DE DISPONIBILIDAD INICIADO", flush=True)
print("Servicio:", URL, flush=True)
print("Intervalo:", INTERVALO, "segundos", flush=True)
print("Base de datos:", RUTA_DB, flush=True)

try:

    while True:

        inicio = time.perf_counter()

        disponible = 0
        estado_http = None
        version = None
        detalle = ""

        try:

            with urllib.request.urlopen(
                URL, timeout=3
            ) as respuesta:

                estado_http = respuesta.status

                datos = json.loads(respuesta.read())

                version = datos.get("version")

                disponible = int(
                    estado_http == 200
                    and datos.get("estado") == "activo"
                    and datos.get("integridad") == "verificada"
                )

                detalle = (
                    "Servicio operativo"
                    if disponible
                    else "Respuesta de salud no valida"
                )

        except Exception as error:

            estado_http = getattr(error, "code", None)
            detalle = str(error)

        latencia = round(
            (time.perf_counter() - inicio) * 1000, 2
        )

        fecha = datetime.now(timezone.utc).isoformat()

        conexion.execute("""
            INSERT INTO comprobaciones (
                fecha,
                disponible,
                latencia_ms,
                estado_http,
                version_modelo,
                detalle
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            fecha,
            disponible,
            latencia,
            estado_http,
            version,
            detalle
        ))

        conexion.commit()

        estado = "DISPONIBLE" if disponible else "NO DISPONIBLE"

        print(
            f"[{fecha}] {estado} | "
            f"Latencia: {latencia} ms | "
            f"HTTP: {estado_http} | "
            f"Version: {version}",
            flush=True
        )

        if estado_anterior is not None:

            if estado_anterior == 1 and disponible == 0:
                print(
                    "INCIDENTE: interrupcion detectada",
                    flush=True
                )

            elif estado_anterior == 0 and disponible == 1:
                print(
                    "RECUPERACION: servicio restablecido",
                    flush=True
                )

        estado_anterior = disponible

        time.sleep(max(
            0,
            INTERVALO - (time.perf_counter() - inicio)
        ))

except KeyboardInterrupt:

    print("\nMonitor detenido", flush=True)

finally:

    conexion.close()
