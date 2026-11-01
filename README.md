# Proyecto Fase 2 — Despliegue de modelo de inteligencia artificial

## 1. Descripción del proyecto

Este proyecto forma parte de la Fase 2 de la materia Gestión de proyectos de inteligencia artificial.

El objetivo es desarrollar una aplicación web que permita utilizar un modelo de aprendizaje automático previamente entrenado para clasificar tumores como benignos o malignos, mediante una interfaz conectada a una API.

El proyecto es exclusivamente académico para la Fase II y no debe utilizarse para realizar diagnósticos médicos.

## 2. Origen del modelo

Se utilizó el modelo de regresión logística desarrollado en la Actividad 6, utilizando el dataset público Breast Cancer Wisconsin.

El modelo fue entrenado en Google Colab y posteriormente exportado mediante Joblib. Incluye el escalado de datos con StandardScaler y recibe 30 características numéricas para generar una clasificación.

**Notebook de la Actividad 6:**

https://colab.research.google.com/drive/1Xz7lRhjajtXWkzJ014b9cWHDiZ5Riu-w

## 3. Tecnologías utilizadas

- Python 3.11
- FastAPI y Uvicorn
- Scikit-learn 1.6.1
- Pandas y NumPy
- HTML, CSS y JavaScript
- Docker
- GitHub Codespaces
- Pytest

Se utilizó GitHub Codespaces porque el equipo local no contaba con permisos para instalar Docker. Esta herramienta permitió desarrollar, ejecutar y probar el contenedor desde un navegador.

## 4. Estructura del proyecto

```text
Proyecto_Fase2/
├── app/
│   ├── main.py
│   └── static/
│       └── index.html
├── modelo/
│   └── modelo_clasificacion.joblib
├── pruebas/
│   └── test_api.py
├── evidencias/
├── Dockerfile
├── requirements.txt
├── .dockerignore
└── README.md
```

## 5. Ejecución con Docker

Desde la carpeta que contiene el Dockerfile, construir la imagen:

```bash
docker build -t proyecto-fase2 .
```

Ejecutar el contenedor:

```bash
docker run --rm -p 8000:8000 --name proyecto-fase2 proyecto-fase2
```

Abrir la aplicación en:

http://localhost:8000

En GitHub Codespaces, utilizar la dirección del puerto 8000 que aparece en la pestaña Ports.

## 6. Funcionalidades de la aplicación

La aplicación cuenta con una interfaz web que permite ingresar las 30 características utilizadas por el modelo.

También incluye un botón **Generar aleatorio**, que completa automáticamente los campos con valores de prueba. Estos valores son sintéticos y no representan necesariamente muestras clínicas reales.

El botón **Realizar predicción** envía los datos a la API y muestra la clasificación obtenida, la probabilidad estimada y el umbral utilizado.

## 7. Endpoints de la API

| Método | Endpoint | Función |
|---|---|---|
| GET | `/` | Muestra la interfaz web. |
| GET | `/health` | Comprueba que el servicio está activo. |
| GET | `/docs` | Muestra la documentación interactiva de FastAPI. |
| POST | `/predict` | Recibe 30 valores numéricos y genera una predicción. |

El endpoint `/predict` utiliza un umbral de decisión de 0.5.

## 8. Pruebas realizadas

Se ejecutaron 11 pruebas automatizadas mediante Pytest dentro del contenedor Docker.

**Resultados:**

| Indicador | Resultado |
|---|---|
| Pruebas aprobadas | 11 de 11 |
| Tiempo de ejecución | 4.73 segundos |
| Advertencias | 1 |
| Accuracy de comprobación | 98.07 % |
| Recall de malignos | 95.75 % |

Las pruebas incluyeron la disponibilidad del servicio, solicitudes con registros del dataset, validación de entradas incorrectas y un caso extremo.

Las métricas de comprobación se calcularon utilizando los 569 registros del dataset, incluidos algunos utilizados durante el entrenamiento. Por lo tanto, no representan una evaluación independiente del modelo.

Para consultar los resultados de evaluación del conjunto de prueba, se puede revisar el notebook de la Actividad 6.

### Ejecutar las pruebas

Desde la carpeta del proyecto:

```bash
docker run --rm \
  -v "$(pwd)/pruebas:/app/pruebas:ro" \
  proyecto-fase2 \
  python -m pytest pruebas/test_api.py -v -s
```

## 9. Evidencias

La carpeta `evidencias` contiene capturas del funcionamiento de la aplicación, la documentación de FastAPI y las pruebas realizadas.

Entre ellas se encuentran:

- `01_health.png`
- `02_documentacion_api.png`
- `03_prediccion_frontend.png`
- `04_pruebas_automatizadas.png`
- `05_validacion_modelo.png`
- `06_pruebas_docker.png`

## 10. Enlaces del proyecto

**Repositorio GitHub:**

https://github.com/SoyGio/Proyecto-Fase2/

**Aplicación web en GitHub Codespaces:**

https://terrible-spooky-owl-6969rww9wpxc59xw-8000.app.github.dev/

**Notebook de entrenamiento y evaluación:**

https://colab.research.google.com/drive/1Xz7lRhjajtXWkzJ014b9cWHDiZ5Riu-w

La dirección de la aplicación es temporal y solo funciona mientras el Codespace y el servidor se encuentren activos. Para reproducir el proyecto, se recomienda utilizar el repositorio GitHub y ejecutar el contenedor siguiendo las instrucciones anteriores.

## 11. Conclusiones

Durante esta fase fue posible integrar el modelo de regresión logística de la Actividad 6 en una aplicación web utilizando FastAPI y Docker.

Las pruebas realizadas permitieron comprobar la comunicación entre el frontend, la API y el modelo, además de verificar que el servicio responde correctamente ante diferentes tipos de entradas.

El uso de GitHub Codespaces facilitó el desarrollo sin instalar Docker en el equipo local. Como siguiente mejora, sería conveniente implementar un despliegue permanente en la nube y ampliar las pruebas con nuevos datos antes de considerar cualquier uso fuera del entorno académico.