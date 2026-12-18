# Imagen del servicio de predicción.
#
# Construcción, desde la raíz del repositorio y con el paquete ya creado por
# scripts/deployment/empaquetar.py:
#
#     docker build -t depositos:1.0.0 .
#     docker run -p 8000:8000 depositos:1.0.0
#
# La imagen fija la versión de Python y las versiones de las bibliotecas que
# quedaron registradas en el paquete, porque un modelo serializado con joblib
# solo se garantiza en el entorno con el que se creó.

FROM python:3.12-slim

# Evita archivos .pyc y deja la salida sin almacenar en el búfer, para que el
# registro del contenedor aparezca en el momento.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DEPOSITOS_PAQUETE=/app/paquete

WORKDIR /app

# Las dependencias se instalan antes de copiar el código: así una corrección en
# el código reutiliza la capa de dependencias y la construcción tarda segundos.
COPY pyproject.toml README.md ./
COPY src/ ./src/
RUN pip install --no-cache-dir ".[api]"

# El paquete de despliegue: modelo, metadatos y referencia de monitoreo.
COPY models/despliegue/ ./paquete/

# El servicio no necesita privilegios: corre con un usuario sin permisos de
# escritura sobre el código ni sobre el modelo.
RUN useradd --create-home --uid 10001 servicio && chown -R servicio:servicio /app
USER servicio

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request,sys,json; \
r=json.load(urllib.request.urlopen('http://localhost:8000/salud')); \
sys.exit(0 if r['estado']=='listo' else 1)"

CMD ["uvicorn", "depositos.deployment.servicio:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
