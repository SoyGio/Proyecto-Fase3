import json
import re
import subprocess
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

RUTA_BASE = Path(__file__).resolve().parent.parent

INTERVALO = 30


def registrar(mensaje):
    fecha = datetime.now(timezone.utc).isoformat()
    print(f"[{fecha}] {mensaje}", flush=True)


def ejecutar(*comando):
    return subprocess.check_output(
        comando,
        cwd=RUTA_BASE,
        text=True
    ).strip()


def obtener_configuracion():
    ejecutar("git", "fetch", "origin", "main")

    contenido = ejecutar(
        "git", "show",
        "origin/main:config/despliegue.json"
    )

    return json.loads(contenido)


def consultar_api(puerto, endpoint):
    url = f"http://127.0.0.1:{puerto}{endpoint}"

    with urllib.request.urlopen(url, timeout=5) as respuesta:
        return json.loads(respuesta.read())


def verificar_salud(puerto, endpoint):
    for intento in range(30):
        try:
            salud = consultar_api(puerto, endpoint)
            info = consultar_api(puerto, "/model/info")

            if (
                salud["estado"] == "activo"
                and salud["integridad"] == "verificada"
                and salud["version"] == info["version"]
            ):
                registrar(f"Servicio disponible: {salud}")
                registrar(f"Modelo activo: {info}")
                return True

        except Exception:
            time.sleep(2)

    return False



def verificar_almacenamiento(nombre, origen, destino, base_datos):

    datos = json.loads(
        ejecutar("docker", "inspect", nombre)
    )[0]

    volumen_correcto = any(
        montaje["Source"] == str(origen)
        and montaje["Destination"] == destino
        and montaje["RW"] is False
        for montaje in datos["Mounts"]
    )

    entorno_correcto = (
        f"DISPONIBILIDAD_DB={base_datos}"
        in datos["Config"]["Env"]
    )

    return volumen_correcto and entorno_correcto


def reconciliar():
    configuracion = obtener_configuracion()

    imagen = configuracion["imagen"]
    nombre = configuracion["contenedor"]
    puerto = configuracion["puerto_host"]
    puerto_interno = configuracion["puerto_contenedor"]
    endpoint = configuracion["endpoint_salud"]

    # Restringir el reconciliador al entorno de demostracion
    if not re.fullmatch(
        r"ghcr\.io/soygio/proyecto-fase3@sha256:[a-f0-9]{64}",
        imagen
    ):
        raise ValueError("Referencia de imagen no permitida")

    if (nombre, puerto, puerto_interno, endpoint) != (
        "fase3-gitops", 8002, 8000, "/health"
    ):
        raise ValueError("Configuracion de despliegue no permitida")


    almacenamiento = configuracion["almacenamiento"]

    if almacenamiento != {
        "directorio_host": "almacenamiento",
        "directorio_contenedor": "/app/almacenamiento",
        "modo": "ro",
        "base_datos": "disponibilidad_8002.db"
    }:
        raise ValueError("Almacenamiento no permitido")

    origen = (RUTA_BASE / almacenamiento["directorio_host"]).resolve()
    origen.mkdir(exist_ok=True)

    destino = almacenamiento["directorio_contenedor"]

    base_datos = (
        destino + "/" + almacenamiento["base_datos"]
    )

    registrar(f"Almacenamiento persistente: {origen}")
    registrar(f"Base de datos: {base_datos}")

    registrar(f"Estado deseado: {imagen}")

    actual = subprocess.run(
        [
            "docker", "inspect", "-f",
            "{{.Config.Image}}|{{.State.Running}}",
            nombre
        ],
        capture_output=True,
        text=True
    )

    if actual.returncode == 0:
        estado = actual.stdout.strip()

        if (
            estado == f"{imagen}|true"
            and verificar_almacenamiento(
                nombre, origen, destino, base_datos
            )
        ):
            if verificar_salud(puerto, endpoint):
                registrar("SIN CAMBIOS: estado reconciliado")
                return

    registrar("Cambio o desviacion detectada")

    # Descargar antes de detener el servicio existente
    ejecutar("docker", "pull", imagen)

    if actual.returncode == 0:
        ejecutar("docker", "rm", "-f", nombre)

    ejecutar(
        "docker", "run", "-d",
        "--name", nombre,
        "-p", f"{puerto}:{puerto_interno}",
        "-v", f"{origen}:{destino}:ro",
        "-e", f"DISPONIBILIDAD_DB={base_datos}",
        imagen
    )

    if not verificar_salud(puerto, endpoint):
        raise RuntimeError("El despliegue no supero la verificacion")

    registrar("RECONCILIACION EXITOSA")


registrar("Reconciliador GitOps iniciado")

while True:
    try:
        reconciliar()

    except Exception as error:
        registrar(f"ERROR: {error}")

    registrar(f"Proxima reconciliacion en {INTERVALO} segundos")
    time.sleep(INTERVALO)
