import importlib
import pytest

from app import monitorizacion


@pytest.fixture
def monitor():
    return importlib.reload(monitorizacion)


def test_metricas_iniciales(monitor):
    m = monitor.obtener_metricas()

    assert m["solicitudes_total"] == 0
    assert m["latencia_p95_ms"] is None
    assert m["tasa_errores_pct"] is None


def test_registro_solicitudes_exitosas(monitor):

    for latencia in [10, 20, 30]:
        monitor.registrar_solicitud(
            latencia, 200, "v-test"
        )

    m = monitor.obtener_metricas()

    assert m["solicitudes_total"] == 3
    assert m["solicitudes_exitosas"] == 3
    assert m["latencia_promedio_ms"] == 20
    assert m["latencia_p95_ms"] == 29
    assert m["tasa_errores_pct"] == 0


def test_registro_errores(monitor):

    monitor.registrar_solicitud(10, 200, "v-test")
    monitor.registrar_solicitud(15, 422, "v-test")
    monitor.registrar_solicitud(20, 500, "v-test")

    m = monitor.obtener_metricas()

    assert m["solicitudes_total"] == 3
    assert m["errores_cliente"] == 1
    assert m["errores_servidor"] == 1
    assert m["tasa_errores_pct"] == 66.67
    assert m["tasa_errores_servidor_pct"] == 33.33


def test_trazabilidad_auditoria(monitor):

    monitor.registrar_solicitud(10, 200, "v-test")
    monitor.registrar_solicitud(20, 422, "v-test")

    registros = monitor.obtener_auditoria()

    assert len(registros) == 2
    assert registros[0]["id"] != registros[1]["id"]
    assert registros[0]["version_modelo"] == "v-test"
    assert registros[0]["estado_http"] == 422

    assert set(registros[0]) == {
        "id",
        "fecha",
        "endpoint",
        "version_modelo",
        "estado_http",
        "latencia_ms"
    }


def test_limite_historial_auditoria(monitor):

    for _ in range(250):
        monitor.registrar_solicitud(
            10, 200, "v-test"
        )

    assert len(monitor.obtener_auditoria()) == 200

    assert monitor.obtener_metricas()[
        "solicitudes_total"
    ] == 250
