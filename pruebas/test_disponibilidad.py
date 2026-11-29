import sqlite3
import pytest

from app import disponibilidad


@pytest.fixture
def base_temporal(tmp_path, monkeypatch):

    ruta = tmp_path / "disponibilidad_test.db"

    monkeypatch.setattr(
        disponibilidad,
        "RUTA_DB",
        ruta
    )

    with sqlite3.connect(ruta) as conexion:

        conexion.execute("""
            CREATE TABLE comprobaciones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fecha TEXT NOT NULL,
                disponible INTEGER NOT NULL,
                latencia_ms REAL NOT NULL,
                estado_http INTEGER,
                version_modelo TEXT,
                detalle TEXT
            )
        """)

    return ruta


def insertar(ruta, estados):

    with sqlite3.connect(ruta) as conexion:

        for indice, estado in enumerate(estados):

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
                f"2026-01-01T00:00:{indice:02d}+00:00",
                estado,
                10,
                200 if estado else None,
                "v-test",
                "Prueba automatizada"
            ))


def test_disponibilidad_sin_datos(base_temporal):

    resultado = (
        disponibilidad.obtener_disponibilidad()
    )

    assert resultado["comprobaciones"] == 0
    assert resultado["disponibilidad_pct"] is None


def test_disponibilidad_total(base_temporal):

    insertar(base_temporal, [1, 1, 1, 1])

    resultado = (
        disponibilidad.obtener_disponibilidad()
    )

    assert resultado["disponibilidad_pct"] == 100
    assert resultado["fallidas"] == 0
    assert resultado["estado"] == "DISPONIBLE"


def test_interrupcion_y_recuperacion(
    base_temporal
):

    insertar(base_temporal, [1, 1, 0, 0, 1])

    resultado = (
        disponibilidad.obtener_disponibilidad()
    )

    assert resultado["comprobaciones"] == 5
    assert resultado["exitosas"] == 3
    assert resultado["fallidas"] == 2
    assert resultado["disponibilidad_pct"] == 60
    assert resultado["interrupciones_detectadas"] == 1
    assert resultado["recuperaciones_detectadas"] == 1
    assert resultado["estado"] == "DISPONIBLE"


def test_persistencia_historial(base_temporal):

    insertar(base_temporal, [1, 0, 1])

    primera = (
        disponibilidad.obtener_disponibilidad()
    )

    segunda = (
        disponibilidad.obtener_disponibilidad()
    )

    assert primera == segunda
    assert segunda["comprobaciones"] == 3
