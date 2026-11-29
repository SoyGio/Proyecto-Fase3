import json
from pathlib import Path

RUTA_CONFIG = (
    Path(__file__).resolve().parent.parent
    / "config"
    / "slo.json"
)


def evaluar_slo(metricas):

    configuracion = json.loads(
        RUTA_CONFIG.read_text()
    )

    resultados = []

    indicadores = [
        (
            "latencia_p95_ms",
            "latencia_p95_max_ms",
            "P2",
            "Revisar latencia y concurrencia"
        ),
        (
            "tasa_errores_servidor_pct",
            "tasa_errores_servidor_max_pct",
            "P1",
            "Revisar logs y estado del servicio"
        ),
        (
            "cpu_proceso_pct",
            "cpu_proceso_max_pct",
            "P2",
            "Revisar saturacion de CPU"
        ),
        (
            "memoria_proceso_mib",
            "memoria_proceso_max_mib",
            "P2",
            "Revisar consumo de memoria"
        )
    ]

    for nombre, limite, prioridad, accion in indicadores:

        valor = metricas.get(nombre)
        umbral = configuracion[limite]

        requiere_muestra = nombre in [
            "latencia_p95_ms",
            "tasa_errores_servidor_pct"
        ]

        muestras = (
            metricas.get("muestras_latencia", 0)
            if nombre == "latencia_p95_ms"
            else metricas.get("solicitudes_total", 0)
        )

        if valor is None or (
            requiere_muestra
            and muestras < configuracion["minimo_solicitudes"]
        ):
            estado = "DATOS_INSUFICIENTES"

        elif valor > umbral:
            estado = "ALERTA"

        else:
            estado = "CUMPLE"

        resultados.append({
            "indicador": nombre,
            "valor": valor,
            "umbral": umbral,
            "estado": estado,
            "prioridad": prioridad,
            "accion_recomendada": accion
        })

    alertas = [
        resultado for resultado in resultados
        if resultado["estado"] == "ALERTA"
    ]

    if alertas:
        estado_general = "ALERTA"
    elif all(
        r["estado"] == "CUMPLE"
        for r in resultados
    ):
        estado_general = "OPERATIVO"
    else:
        estado_general = "DATOS_INSUFICIENTES"

    return {
        "estado_general": estado_general,
        "indicadores": resultados,
        "alertas_activas": alertas,
        "total_alertas": len(alertas)
    }
