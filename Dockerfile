# Imagen del servicio de predicción.
#
# Construcción, desde la raíz del repositorio y con el paquete ya creado por
# scripts/deployment/empaquetar.py:
#
#     docker build -t depositos:0.1.0 .
#     docker run -p 8000:8000 depositos:0.1.0
#
# La imagen fija la versión de Python. Las versiones exactas de las bibliotecas
# quedan registradas dentro del paquete y el servicio las compara al cargar el
# modelo, porque un modelo serializado con joblib solo se garantiza en el
# entorno con el que se creó.

FROM python:3.14-slim

# Evita archivos .pyc y deja la salida sin almacenar en el búfer, para que el
# registro del contenedor aparezca en el momento.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DEPOSITOS_PAQUETE=/app/paquete

WORKDIR /app

# Las versiones exactas con las que se creó el modelo, que el empaquetado deja
# escritas. Se instalan primero para que una corrección en el código reutilice
# esta capa y la construcción tarde segundos.
COPY models/despliegue/requisitos.txt ./paquete/requisitos.txt
RUN pip install --no-cache-dir -r ./paquete/requisitos.txt

COPY pyproject.toml README.md ./
COPY src/ ./src/
RUN pip install --no-cache-dir --no-deps . \
    && pip install --no-cache-dir "fastapi>=0.115" "uvicorn[standard]>=0.30" "pydantic>=2.7"

# El resto del paquete de despliegue: modelo, metadatos y referencia. Viaja en
# la imagen para que el contenedor arranque solo, y el despliegue monta encima
# la versión vigente, que es la que manda.
COPY models/despliegue/ ./paquete/

# El servicio no necesita privilegios y tampoco debe poder reescribir el modelo
# que sirve: el paquete queda en manos de root y el usuario solo lo lee.
RUN useradd --create-home --uid 10001 servicio && chown -R servicio:servicio /app/src

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request,sys,json; \
r=json.load(urllib.request.urlopen('http://localhost:8000/salud')); \
sys.exit(0 if r['estado']=='listo' else 1)"

# Un proceso por réplica, que es el vCPU que pide cada réplica. Para crecer se
# agregan réplicas, no procesos dentro de la misma.
USER servicio

CMD ["uvicorn", "depositos.deployment.servicio:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
