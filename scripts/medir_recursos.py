import argparse
import subprocess
import time
import statistics

parser = argparse.ArgumentParser()
parser.add_argument("--duracion", type=int, default=30)
args = parser.parse_args()

cpu = []
memoria = []


def convertir_mib(valor):

    unidades = {
        "GiB": 1024,
        "MiB": 1,
        "KiB": 1 / 1024,
        "B": 1 / 1024**2
    }

    for unidad, factor in unidades.items():
        if valor.endswith(unidad):
            return float(
                valor[:-len(unidad)]
            ) * factor

    raise ValueError(valor)


limite = time.monotonic() + args.duracion

while time.monotonic() < limite:

    salida = subprocess.check_output([
        "docker", "stats",
        "--no-stream",
        "--format",
        "{{.CPUPerc}},{{.MemUsage}}",
        "fase3-api"
    ], text=True).strip()

    consumo_cpu, consumo_memoria = salida.split(",")

    cpu.append(
        float(consumo_cpu.replace("%", ""))
    )

    memoria.append(
        convertir_mib(
            consumo_memoria.split("/")[0].strip()
        )
    )

print("CONSUMO DE RECURSOS DEL CONTENEDOR")
print("=" * 55)
print("Mediciones:", len(cpu))

if cpu:
    print(f"CPU promedio: {statistics.mean(cpu):.2f} %")
    print(f"CPU maxima: {max(cpu):.2f} %")
    print(f"Memoria promedio: {statistics.mean(memoria):.2f} MiB")
    print(f"Memoria maxima: {max(memoria):.2f} MiB")
