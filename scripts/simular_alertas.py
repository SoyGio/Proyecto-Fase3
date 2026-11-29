import json

from app.slo import evaluar_slo

# Escenario sintetico de referencia
base = {
    "solicitudes_total": 100,
    "muestras_latencia": 100,
    "latencia_p95_ms": 5.77,
    "tasa_errores_servidor_pct": 0.0,
    "cpu_proceso_pct": 1.2,
    "memoria_proceso_mib": 204.94
}

escenarios = {
    "P1 - Errores del servidor": {
        "tasa_errores_servidor_pct": 5.0
    },
    "P2 - Degradacion de latencia": {
        "latencia_p95_ms": 250
    },
    "P2 - Saturacion de recursos": {
        "cpu_proceso_pct": 98,
        "memoria_proceso_mib": 450
    }
}

print("SIMULACION CONTROLADA DE ALERTAS SLO")
print("Los escenarios son sinteticos")
print("=" * 60)

for nombre, cambios in escenarios.items():

    metricas = {**base, **cambios}
    resultado = evaluar_slo(metricas)

    print("\nESCENARIO:", nombre)
    print("Estado:", resultado["estado_general"])
    print("Alertas:", resultado["total_alertas"])

    assert resultado["estado_general"] == "ALERTA"
    assert resultado["total_alertas"] == len(cambios)

    for alerta in resultado["alertas_activas"]:
        print(json.dumps(
            alerta,
            indent=4,
            ensure_ascii=False
        ))

print("\nTODAS LAS SIMULACIONES SUPERADAS")
