import json
import hashlib
import shutil
import os
from pathlib import Path
from datetime import datetime, timezone

# Comprobar la validacion del candidato
ruta = Path("modelo")

validacion = json.loads(
    (ruta / "validacion_candidato.json").read_text()
)

if not validacion["modelo_aprobado"]:
    raise RuntimeError("El modelo candidato no esta aprobado")

# Generar identificador de version
fecha = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
version = f"v-{fecha}"

# Crear directorio de la nueva version
destino = ruta / "versiones" / version
destino.mkdir(parents=True, exist_ok=False)

# Copiar artefactos aprobados
shutil.copy2(
    ruta / "modelo_candidato.joblib",
    destino / "modelo.joblib"
)

shutil.copy2(
    ruta / "metadatos_candidato.json",
    destino / "metadatos.json"
)

shutil.copy2(
    ruta / "validacion_candidato.json",
    destino / "validacion.json"
)

# Calcular integridad del artefacto
archivo_modelo = destino / "modelo.joblib"

hash_modelo = hashlib.sha256(
    archivo_modelo.read_bytes()
).hexdigest()

# Actualizar registro de versiones
ruta_registro = Path("config/registro_modelos.json")

registro = json.loads(ruta_registro.read_text())

registro[version] = {
    "archivo": str(archivo_modelo),
    "sha256": hash_modelo,
    "git_commit": os.getenv("GIT_COMMIT", "local")
}

ruta_registro.write_text(
    json.dumps(registro, indent=4)
)

# Activar la nueva version
Path("config/modelo_activo.json").write_text(
    json.dumps({"version": version}, indent=4)
)

print("PROMOCION AUTOMATIZADA DEL MODELO")
print("Quality Gates: APROBADO")
print("Nueva version:", version)
print("SHA256:", hash_modelo)
print("Modelo promovido correctamente")
