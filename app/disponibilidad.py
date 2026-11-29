import os
import sqlite3

from pathlib import Path


RUTA_DB = Path(
    os.getenv(
        "DISPONIBILIDAD_DB",
        "/app/almacenamiento/disponibilidad_8001.db"
    )
)


def obtener_disponibilidad():

    resultado = {
        "estado": "DATOS_INSUFICIENTES",
        "comprobaciones": 0,
        "exitosas": 0,
        "fallidas": 0,
        "disponibilidad_pct": None,
        "latencia_promedio_ms": None,
        "interrupciones_detectadas": 0,
        "recuperaciones_detectadas": 0,
        "primera_comprobacion": None,
        "ultima_comprobacion": None,
        "historial_reciente": []
    }

    if not RUTA_DB.exists():
        return resultado

    conexion = sqlite3.connect(
        RUTA_DB.resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=5
    )

    conexion.row_factory = sqlite3.Row

    try:

        resumen = conexion.execute("""
            SELECT
                COUNT(*) AS total,
                SUM(disponible) AS exitosas,
                AVG(
                    CASE WHEN disponible = 1
                    THEN latencia_ms END
                ) AS latencia,
                MIN(fecha) AS primera,
                MAX(fecha) AS ultima
            FROM comprobaciones
        """).fetchone()

        if resumen["total"] == 0:
            return resultado

        total = resumen["total"]
        exitosas = resumen["exitosas"]

        transiciones = conexion.execute("""
            WITH historial AS (
                SELECT
                    disponible,
                    LAG(disponible) OVER (
                        ORDER BY id
                    ) AS anterior
                FROM comprobaciones
            )
            SELECT
                SUM(
                    CASE WHEN anterior = 1
                    AND disponible = 0
                    THEN 1 ELSE 0 END
                ) AS interrupciones,
                SUM(
                    CASE WHEN anterior = 0
                    AND disponible = 1
                    THEN 1 ELSE 0 END
                ) AS recuperaciones
            FROM historial
        """).fetchone()

        recientes = conexion.execute("""
            SELECT
                fecha,
                disponible,
                latencia_ms,
                estado_http,
                version_modelo
            FROM comprobaciones
            ORDER BY id DESC
            LIMIT 20
        """).fetchall()

        resultado.update({
            "estado": (
                "DISPONIBLE"
                if recientes[0]["disponible"]
                else "NO_DISPONIBLE"
            ),
            "comprobaciones": total,
            "exitosas": exitosas,
            "fallidas": total - exitosas,
            "disponibilidad_pct": round(
                exitosas / total * 100, 4
            ),
            "latencia_promedio_ms": (
                round(resumen["latencia"], 2)
                if resumen["latencia"] is not None
                else None
            ),
            "interrupciones_detectadas":
                transiciones["interrupciones"],
            "recuperaciones_detectadas":
                transiciones["recuperaciones"],
            "primera_comprobacion": resumen["primera"],
            "ultima_comprobacion": resumen["ultima"],
            "historial_reciente": [
                dict(fila) for fila in recientes
            ]
        })

        return resultado

    finally:

        conexion.close()
