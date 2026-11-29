# Proyecto Fase III — MLOps y operación de un modelo de inteligencia artificial

Demostrador académico de la materia **Gestión de proyectos de inteligencia artificial**. Clasificación de tumores benignos y malignos mediante regresión logística, con automatización del ciclo de vida del modelo, CI/CD, GitOps y observabilidad operativa.

**Uso exclusivamente académico. No constituye una herramienta de diagnóstico médico.**

## 1. Antecedentes y objetivos

La Actividad 6 desarrolló un modelo de regresión logística con StandardScaler sobre el dataset público Breast Cancer Wisconsin. La Fase II integró el modelo exportado con Joblib en una aplicación web con FastAPI y Docker. La Fase III amplía esta solución con entrenamiento reproducible, controles de calidad, trazabilidad, promoción de modelos, despliegue automatizado y monitorización.

- [Notebook de la Actividad 6](https://colab.research.google.com/drive/1Xz7lRhjajtXWkzJ014b9cWHDiZ5Riu-w)
- [Repositorio Fase II](https://github.com/SoyGio/Proyecto-Fase2/)
- [Repositorio Fase III](https://github.com/SoyGio/Proyecto-Fase3/)
- [Ejecuciones CI/CD](https://github.com/SoyGio/Proyecto-Fase3/actions)

## 2. Arquitectura

```mermaid
flowchart TD
    A[Repositorio Git] --> B[GitHub Actions]
    B --> C[Entrenamiento y Quality Gates]
    C --> D[MLflow y versionado]
    D --> E[Promocion y pruebas automatizadas]
    E --> F[Construccion y validacion Docker]
    F --> G[GHCR: imagen por digest]
    A --> H[Configuracion declarativa]
    H --> I[Reconciliador GitOps]
    G --> I
    I --> J[FastAPI y dashboard]
    K[Monitor externo] -->|health| J
    K --> L[(SQLite)]
    L -->|Solo lectura| J
```

El reconciliador consulta Git cada 30 segundos y verifica el estado deseado. El monitor externo realiza comprobaciones de salud cada cinco segundos y conserva el historial fuera del contenedor. La aplicación verifica el SHA256 del modelo antes de cargarlo.

## 3. Tecnologías

Python 3.11, FastAPI, Uvicorn, Scikit-learn 1.6.1, NumPy, Pandas, Joblib, MLflow 2.22.0, psutil, SQLite, HTML/CSS/JavaScript, Docker, GitHub Actions, GHCR, GitHub Codespaces y Pytest. Las versiones de las dependencias se conservan en `requirements-lock.txt`.

Codespaces permitió desarrollar y probar Docker sin instalarlo en el equipo local.

## 4. Estructura del repositorio

```text
Proyecto-Fase3/
├── .github/workflows/pipeline.yml
├── app/
│   ├── main.py
│   ├── monitorizacion.py
│   ├── slo.py
│   ├── drift.py
│   ├── disponibilidad.py
│   └── static/ (index.html, dashboard.html)
├── config/
│   ├── despliegue.json
│   ├── modelo_activo.json
│   ├── registro_modelos.json
│   ├── quality_gates.json
│   ├── referencia_drift.json
│   └── slo.json
├── modelo/ (candidato, metadatos, validacion y versiones)
├── pruebas/ (9 archivos de pruebas)
├── scripts/ (entrenamiento, validacion, promocion y operacion)
├── evidencias/
├── Dockerfile
├── requirements.txt
├── requirements-lock.txt
└── README.md
```

Los directorios de ejecución `almacenamiento/` y `mlruns/` se generan localmente y no forman parte del historial versionado de Git.

## 5. Ejecución reproducible

Requisitos: Git, Docker y Python 3 para los scripts externos. Ejecutar desde la raíz del repositorio:

```bash
git clone https://github.com/SoyGio/Proyecto-Fase3.git
cd Proyecto-Fase3
mkdir -p almacenamiento
docker build -t proyecto-fase3 .
docker run -d --name fase3-api -p 8001:8000 \
  -v "$(pwd)/almacenamiento:/app/almacenamiento:ro" \
  -e DISPONIBILIDAD_DB=/app/almacenamiento/disponibilidad_8001.db \
  proyecto-fase3
```

En otra terminal, iniciar el monitor:

```bash
python -u scripts/monitor_disponibilidad.py --puerto 8001
```

Consultar `http://localhost:8001/`, `/docs` y `/dashboard`. En Codespaces, abrir el puerto correspondiente desde Ports y mantenerlo privado. La URL de Codespaces es temporal.

Para detener el entorno local, interrumpir el monitor con Ctrl+C y ejecutar `docker rm -f fase3-api`. El historial SQLite permanece en el host.

## 6. API y aplicación web

| Método | Endpoint | Función |
|---|---|---|
| GET | `/` | Interfaz de predicción |
| GET | `/docs` | Documentación interactiva |
| GET | `/health` | Salud, versión e integridad |
| GET | `/model/info` | Identificación y SHA256 del modelo |
| POST | `/predict` | Inferencia con 30 valores numéricos |
| GET | `/metrics` | Métricas operativas |
| GET | `/audit` | Auditoría reciente |
| GET | `/slo` | Evaluación de objetivos operativos |
| GET | `/drift` | Monitorización estadística PSI |
| GET | `/availability` | Disponibilidad histórica |
| GET | `/observability` | Consulta consolidada |
| GET | `/dashboard` | Centro de operaciones |

La clase positiva es maligno (1), la negativa benigno (0), y el umbral de decisión es 0.5. La interfaz permite introducir las 30 características y generar valores sintéticos de prueba, que no representan necesariamente muestras clínicas reales.

Ejemplo reproducible con una muestra del dataset público:

```bash
docker exec -i fase3-api python - <<'PY'
import json, urllib.request
from sklearn.datasets import load_breast_cancer
payload = json.dumps({'valores': load_breast_cancer().data[0].tolist()}).encode()
req = urllib.request.Request('http://localhost:8000/predict', data=payload,
    headers={'Content-Type': 'application/json'}, method='POST')
with urllib.request.urlopen(req, timeout=10) as r:
    print(r.status, r.read().decode())
PY
```

## 7. Entrenamiento, calidad y MLflow

El entrenamiento automatizado utiliza 569 registros, 30 variables, una partición estratificada de 455 registros de entrenamiento y 114 de evaluación, y semilla 42. El candidato evaluado utilizó C=0.1 y max_iter=2000.

| Métrica | Candidato evaluado localmente | Quality Gate |
|---|---:|---:|
| Accuracy | 98.25 % | 90 % |
| Precisión maligno | 100 % | 90 % |
| Recall maligno | 95.24 % | 95 % |
| F1 maligno | 97.56 % | 90 % |
| ROC AUC | 0.9977 | 0.95 |

Matriz de confusión del candidato (orden benigno, maligno): `[[72, 0], [2, 40]]`. Los controles aprobaron este candidato y rechazaron una simulación con recall de 80 %. Estos resultados corresponden al candidato local evaluado, no necesariamente al artefacto definitivo construido en CI.

Para reproducir el entrenamiento y seguimiento en una copia de trabajo independiente:

```bash
mkdir -p mlruns
docker run --rm \
  -v "$(pwd)/scripts:/app/scripts:ro" \
  -v "$(pwd)/modelo:/app/modelo" \
  -v "$(pwd)/config:/app/config:ro" \
  -v "$(pwd)/mlruns:/app/mlruns" \
  proyecto-fase3 sh -c 'python scripts/entrenar_modelo.py && python scripts/validar_modelo.py && python scripts/registrar_mlflow.py'
```

Este comando modifica los archivos del candidato en la copia de trabajo. Para visualizar MLflow:

```bash
docker run --rm -p 5000:5000 \
  -v "$(pwd)/mlruns:/app/mlruns" \
  proyecto-fase3 mlflow ui --backend-store-uri file:///app/mlruns --host 0.0.0.0 --port 5000
```

El seguimiento registra parámetros, métricas, artefactos y etiquetas de trazabilidad. El registro de versiones operativo se implementa mediante JSON y archivos Joblib; no debe confundirse con MLflow Model Registry.

## 8. CI/CD y GitOps

El workflow `.github/workflows/pipeline.yml` valida código y datos, entrena, aplica Quality Gates, registra el experimento, promueve el candidato, ejecuta pruebas, construye Docker, conserva artefactos, verifica el servicio desplegado y publica la imagen en GHCR cuando corresponde.

El estado deseado reside en `config/despliegue.json`. El entorno definitivo de demostración utiliza el puerto 8002 y una imagen fijada por digest, no una etiqueta mutable.

| Identificador | Valor |
|---|---|
| Commit de construcción | `4b6f562578855af078ed3be4c0aa3ba20a0c84f6` |
| Commit declarativo | `2f29eae` |
| Versión del modelo desplegado | `v-20261129035052` |
| SHA256 del modelo | `18d3f0b2a350578f4538c21e8c0541d8f56c529d8371af05bce0f1a3ca3f5dac` |

Imagen definitiva:

```text
ghcr.io/soygio/proyecto-fase3@sha256:a1429a1b07d2e089c258e70c019e8b00bf426472b9339febbd68c0e2a48dd263
```

Para operar GitOps, disponer de acceso autorizado al repositorio y a GHCR, y ejecutar en una terminal independiente:

```bash
mkdir -p almacenamiento
python -u scripts/reconciliar_gitops.py
```

En otra terminal:

```bash
python -u scripts/monitor_disponibilidad.py --puerto 8002
```

Verificar desde una tercera terminal:

```bash
curl -fsS http://localhost:8002/health
curl -fsS http://localhost:8002/model/info
curl -fsS http://localhost:8002/observability
```

El reconciliador utiliza la configuración remota de Git. El rollback de modelo se demostró seleccionando una versión anterior registrada y restaurando posteriormente la versión aprobada. Para un rollback de imagen GitOps se debe seleccionar un digest anterior autorizado, compatible con la configuración, y validar el servicio tras la reconciliación.

## 9. Observabilidad y operación

| Indicador | Umbral operativo |
|---|---:|
| Latencia p95 | 100 ms |
| Errores del servidor | 1 % |
| CPU del proceso | 90 % |
| Memoria residente | 400 MiB |

Los indicadores de tráfico requieren un mínimo de 20 solicitudes. Las alertas P1 corresponden a errores del servidor y las P2 a latencia o recursos. El endpoint consolidado reutiliza una captura de métricas para evaluar SLO y reduce de cinco a una las consultas HTTP por actualización del dashboard (80 %).

Data Drift: PSI sobre 30 variables, referencia de 455 registros, mínimo de 100 observaciones y ventana móvil de 1,000. PSI inferior a 0.10: estable; desde 0.10 hasta menos de 0.25: moderado; desde 0.25: significativo. Se comprobó estabilidad, alteración sintética de cuatro variables y recuperación al renovar la ventana. PSI no mide directamente la precisión predictiva.

La auditoría conserva hasta 200 registros en memoria, sin almacenar los valores originales de entrada en esos registros. El dashboard muestra los últimos diez. El historial de disponibilidad se conserva en SQLite, con bases independientes por puerto. La disponibilidad observada es el porcentaje de comprobaciones exitosas, no un SLA contractual. Los periodos sin monitorización no se contabilizan.

## 10. Pruebas automatizadas

```bash
docker run --rm -v "$(pwd)/pruebas:/app/pruebas:ro" \
  proyecto-fase3 python -m pytest pruebas/ -v
```

| Componente | Pruebas |
|---|---:|
| API | 11 |
| Calidad del modelo | 6 |
| Datos | 5 |
| Versionado | 5 |
| Monitorización | 5 |
| SLO | 5 |
| Drift | 5 |
| Disponibilidad | 4 |
| Observabilidad | 4 |
| **Total aprobado localmente** | **50** |

La última ejecución integral local duró 7.00 s. Se conservó una advertencia de deprecación de Starlette/httpx sin fallos. El número de pruebas aprobadas no equivale a cobertura total del código.

En la Fase II se aprobaron 11 pruebas, con accuracy de comprobación de 98.07 % y recall de 95.75 % sobre los 569 registros, incluidos registros de entrenamiento; no fue una evaluación independiente.

## 11. Rendimiento y resultados

Pruebas de desarrollo de 30 segundos por escenario:

| Indicador | Fase II: 1 cliente | Fase III: 1 cliente | Fase II: 5 clientes | Fase III: 5 clientes |
|---|---:|---:|---:|---:|
| Throughput (req/s) | 290.65 | 236.75 | 315.47 | 236.93 |
| Latencia promedio (ms) | 3.44 | 4.19 | 15.84 | 21.06 |
| Latencia p95 (ms) | 5.06 | 7.98 | 23.93 | 35.47 |
| CPU promedio contenedor (%) | 74.23 | 92.64 | 90.81 | 104.51 |
| Memoria promedio (MiB) | 170.16 | 242.53 | 173.51 | 252.79 |
| Errores | 0 | 0 | 0 | 0 |

En Fase III se completaron 14,214 solicitudes sin errores. El throughput apenas aumentó al incrementar la concurrencia; se observó una alerta real de CPU del proceso de 91.6 % frente al umbral de 90 %. Las diferencias entre fases no pueden atribuirse exclusivamente a observabilidad. El generador de carga se ejecutó dentro del contenedor y sus recursos están incluidos en docker stats; 100 % de CPU equivale aproximadamente a un núcleo lógico.

Validación funcional del entorno definitivo GitOps:

| Indicador | Resultado |
|---|---:|
| Inferencias exitosas | 455/455 |
| Errores cliente/servidor | 0/0 |
| Latencia promedio interna | 2.88 ms |
| Latencia p95 interna | 5.61 ms |
| CPU del proceso (captura) | 0.6 % |
| Memoria residente (captura) | 164.68 MiB |
| Variables estables | 30/30 |
| Alertas activas | 0 |
| Disponibilidad observada posterior | 45/45 (100 %) |

La estabilidad PSI se verificó reproduciendo la distribución de entrenamiento; no es una evaluación clínica independiente. Las mediciones finales corresponden a una prueba funcional y no a una prueba de capacidad sostenida.

## 12. Evidencias seleccionadas

La carpeta `evidencias/` conserva la evolución del proyecto, incluyendo pruebas exitosas, incidentes controlados y recuperación.

| Evidencias | Tema |
|---|---|
| 01–05 | Aplicación y pruebas iniciales |
| 06–12 | Entrenamiento, Quality Gates y MLflow |
| 13–29 | Versionado, rollback, pruebas y CI |
| 30–49 | CI/CD, GHCR y reconciliación GitOps |
| 50–70 | Monitorización, SLO, auditoría y Drift |
| 71–80 | Disponibilidad persistente y observabilidad |
| 81–86 | Rendimiento y pruebas integrales |
| 87–109 | Configuración y despliegue definitivo |

- [Pipeline definitivo](evidencias/91_pipeline_final_exitoso.png)
- [Resultados de pruebas integrales](evidencias/86_resultados_pruebas_integrales.txt)
- [Validación integral GitOps](evidencias/105_validacion_integral_gitops.png)
- [Dashboard de métricas](evidencias/106_dashboard_final_metricas.png)
- [Dashboard de Data Drift](evidencias/107_dashboard_final_drift.png)
- [Dashboard de disponibilidad](evidencias/108_dashboard_final_disponibilidad.png)
- [Dashboard de auditoría](evidencias/109_dashboard_final_auditoria.png)

![Dashboard final del entorno GitOps](evidencias/106_dashboard_final_metricas.png)

## 13. Limitaciones y conclusiones

La solución demuestra automatización, reproducibilidad, control de calidad, trazabilidad, despliegue declarativo y capacidad de detectar desviaciones operativas y estadísticas. El entorno es académico y depende de la continuidad de Codespaces y de los procesos externos. Las métricas, auditoría y ventana PSI en memoria se reinician con el proceso; solo el historial de disponibilidad dispone de persistencia SQLite. La monitorización por intervalos puede omitir interrupciones breves. La capacidad de escalado, seguridad, validación clínica independiente, seguimiento de calidad con etiquetas reales y cumplimiento regulatorio requieren trabajo adicional antes de cualquier uso real.

La Fase III concluye con un demostrador funcional de MLOps y GitOps, con resultados medidos y evidencias reproducibles, sin pretender certificar un servicio clínico o productivo.
