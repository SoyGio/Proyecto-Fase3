from app.slo import evaluar_slo


def metricas_base():

    return {
        "solicitudes_total": 100,
        "muestras_latencia": 100,
        "latencia_p95_ms": 20,
        "tasa_errores_servidor_pct": 0,
        "cpu_proceso_pct": 40,
        "memoria_proceso_mib": 200
    }


def test_slo_operacion_normal():

    resultado = evaluar_slo(metricas_base())

    assert resultado["estado_general"] == "OPERATIVO"
    assert resultado["total_alertas"] == 0


def test_slo_datos_insuficientes():

    metricas = metricas_base()
    metricas["solicitudes_total"] = 0
    metricas["muestras_latencia"] = 0
    metricas["latencia_p95_ms"] = None
    metricas["tasa_errores_servidor_pct"] = None

    resultado = evaluar_slo(metricas)

    assert resultado["estado_general"] == (
        "DATOS_INSUFICIENTES"
    )


def test_alerta_p1_errores_servidor():

    metricas = metricas_base()
    metricas["tasa_errores_servidor_pct"] = 5

    resultado = evaluar_slo(metricas)

    assert resultado["estado_general"] == "ALERTA"
    assert resultado["total_alertas"] == 1
    assert resultado["alertas_activas"][0][
        "prioridad"
    ] == "P1"


def test_alerta_p2_latencia():

    metricas = metricas_base()
    metricas["latencia_p95_ms"] = 250

    resultado = evaluar_slo(metricas)

    assert resultado["total_alertas"] == 1
    assert resultado["alertas_activas"][0][
        "prioridad"
    ] == "P2"


def test_alertas_recursos():

    metricas = metricas_base()
    metricas["cpu_proceso_pct"] = 98
    metricas["memoria_proceso_mib"] = 450

    resultado = evaluar_slo(metricas)

    assert resultado["estado_general"] == "ALERTA"
    assert resultado["total_alertas"] == 2
