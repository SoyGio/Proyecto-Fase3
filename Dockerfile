FROM python:3.11-slim

LABEL org.opencontainers.image.source="https://github.com/SoyGio/Proyecto-Fase3"

WORKDIR /app

COPY requirements-lock.txt .

RUN pip install --no-cache-dir -r requirements-lock.txt

COPY app/ ./app/
COPY modelo/ ./modelo/
COPY config/ ./config/

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
