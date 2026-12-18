# Despliegue de modelos

Documento de despliegue del proyecto **Predicción de aceptación de depósitos a término**, cuarta entrega del proyecto aplicado. Describe la infraestructura, el código que pone el modelo en producción y las instrucciones para instalarlo, configurarlo, usarlo y mantenerlo.

El dimensionamiento, los costos y el plan de mantenimiento, en detalle, están en [infraestructura.md](infraestructura.md).

## Infraestructura

- **Nombre del modelo:** `prediccion-depositos-bancarios`, potenciación de gradiente con el conjunto completo de 65 características. Es el modelo elegido en la Fase 3 y descrito en el [reporte del modelo final](../modeling/model_report.md).
- **Plataforma de despliegue:** contenedor Docker, construido con el [Dockerfile](../../Dockerfile) del repositorio. La misma imagen sirve para los dos modos de uso: un servicio web permanente y un trabajo programado que puntúa la lista mensual de campaña. Para la entrega se ejecuta localmente con [docker-compose.yml](../../docker-compose.yml); en el banco correría sobre un servicio administrado de contenedores, detrás de la puerta de enlace que ya protege sus servicios internos.
- **Requisitos técnicos:**

| Recurso | Requisito | De dónde sale |
|---|---|---|
| Python | 3.12 en la imagen | Versión fijada en el Dockerfile |
| Bibliotecas | scikit-learn, pandas, numpy, joblib, FastAPI, uvicorn y pydantic | `pyproject.toml`, extra `api` |
| Procesador | 1 vCPU por réplica | Medición: 5.000 clientes en 67 milisegundos |
| Memoria | 1 GB por réplica | Medición: 278 MB en uso |
| Disco | 1,1 GB de imagen más 183 KB de modelo | Imagen construida y medida |
| Acelerador gráfico | No se necesita | El modelo es de árboles, no una red neuronal |

- **Requisitos de seguridad:**

| Requisito | Cómo se cumple |
|---|---|
| Autenticación | Clave en la cabecera `X-API-Key`, comparada sin filtrar tiempos. La ruta de salud queda abierta, para el orquestador |
| Cifrado en tránsito | TLS terminado en la puerta de enlace. El contenedor escucha solo dentro de la red interna |
| Integridad del modelo | Al cargar se recalcula la huella SHA-256 del archivo y se compara con la registrada al empaquetar. Si no coincide, el servicio no entra en servicio |
| Mínimo privilegio | El contenedor corre con un usuario sin privilegios y monta el modelo como volumen de solo lectura |
| Datos personales | El servicio no recibe nombres ni documentos, solo atributos del cliente. El identificador se queda en los sistemas del banco |
| Registro sin datos sensibles | El registro guarda el tamaño del lote, el tiempo empleado y la versión del modelo, nunca los datos del cliente |
| Validación de entrada | Cada campo se valida contra los valores del diccionario de datos; lo que no cuadra se rechaza con un error 422 |

- **Diagrama de arquitectura:**

```mermaid
flowchart LR
    subgraph banco["Sistemas del banco"]
        crm[("Sistema de campañas")]
        centro["Centro de llamadas"]
    end

    subgraph produccion["Despliegue"]
        gateway["Puerta de enlace<br/>TLS y clave de acceso"]
        api["Servicio web<br/>FastAPI y uvicorn<br/>2 réplicas"]
        lote["Trabajo mensual<br/>puntuar.py"]
        paquete[("Paquete de despliegue<br/>modelo, metadatos<br/>y referencia")]
    end

    subgraph ciencia["Ciencia de datos"]
        entrena["Entrenamiento<br/>y evaluación"]
        vigila["Revisión del reporte<br/>de monitoreo"]
    end

    crm -->|consulta en línea| gateway --> api
    api -->|probabilidad y decil| crm
    crm -->|lista mensual| lote
    lote -->|lista priorizada| centro
    lote -->|reporte de monitoreo| vigila
    entrena -->|empaquetar.py| paquete
    paquete --> api
    paquete --> lote
    vigila -->|reentrenar| entrena
```

El modelo vive en el paquete de despliegue, no dentro de la imagen: una versión nueva se publica cambiando la carpeta que monta el contenedor, y se vuelve atrás apuntando a la anterior.

## Código de despliegue

- **Archivo principal:** [`scripts/deployment/main.py`](../../scripts/deployment/main.py), que levanta el servicio web. Es el mismo comando que ejecuta el contenedor.
- **Rutas de acceso a los archivos:**

| Archivo | Para qué sirve |
|---|---|
| [`src/depositos/deployment/paquete.py`](../../src/depositos/deployment/paquete.py) | Arma y carga el paquete: modelo, metadatos, umbral y referencia de monitoreo |
| [`src/depositos/deployment/prediccion.py`](../../src/depositos/deployment/prediccion.py) | Convierte los datos del banco en la tabla del modelo y devuelve probabilidad, decil y decisión |
| [`src/depositos/deployment/esquemas.py`](../../src/depositos/deployment/esquemas.py) | Contrato de datos: qué se recibe, qué se devuelve y qué se rechaza |
| [`src/depositos/deployment/servicio.py`](../../src/depositos/deployment/servicio.py) | El servicio web y sus cuatro rutas |
| [`src/depositos/deployment/monitoreo.py`](../../src/depositos/deployment/monitoreo.py) | Compara la población que llega con la del entrenamiento |
| [`scripts/deployment/empaquetar.py`](../../scripts/deployment/empaquetar.py) | Prepara el paquete a partir del modelo entrenado |
| [`scripts/deployment/main.py`](../../scripts/deployment/main.py) | Levanta el servicio web |
| [`scripts/deployment/puntuar.py`](../../scripts/deployment/puntuar.py) | Puntúa la lista mensual y escribe el reporte de monitoreo |
| [`Dockerfile`](../../Dockerfile) y [`docker-compose.yml`](../../docker-compose.yml) | Imagen del servicio y despliegue local |
| [`tests/test_despliegue.py`](../../tests/test_despliegue.py) | 21 pruebas automáticas del despliegue |
| `models/despliegue/` | El paquete: `modelo.joblib`, `metadatos.json` y `referencia.json`. No se versiona, se genera |

- **Variables de entorno:**

| Variable | Valor por omisión | Para qué sirve |
|---|---|---|
| `DEPOSITOS_PAQUETE` | `models/despliegue` | Carpeta del paquete de despliegue. En el contenedor, `/app/paquete` |
| `DEPOSITOS_API_CLAVE` | sin valor | Clave que deben traer las peticiones. Sin ella el servicio queda abierto, lo que solo sirve en desarrollo |
| `DEPOSITOS_VERIFICAR_HUELLA` | `1` | Comprobación de integridad del modelo. Solo se apaga en pruebas |
| `PORT` | `8000` | Puerto donde escucha el servicio |

Ninguna clave se guarda en el repositorio: se inyectan en el momento del despliegue.

## Documentación del despliegue

### Instrucciones de instalación

El despliegue parte de un modelo ya entrenado. Desde la raíz del repositorio:

```bash
pip install -e ".[api,dev]"
python scripts/data_acquisition/main.py
python scripts/preprocessing/main.py
python scripts/training/main.py
python scripts/deployment/empaquetar.py
```

El último comando escribe `models/despliegue/` y muestra la versión, la huella y el umbral:

```text
Paquete escrito en models/despliegue
  Versión: 0.1.0 · creado 2026-12-18T03:51:43+00:00
  Modelo: HistGradientBoostingClassifier · 183 KB
  Huella: 878bc4bf6390
  Umbral de llamada: 0.1102 para el 20% de la lista
  Desempeño en prueba: captura 0.670 · ROC AUC 0.814
```

Con el paquete listo, la imagen se construye y se levanta así:

```bash
docker compose up --build
```

La imagen se construyó y se probó: el servicio responde `listo`, devuelve la ficha del modelo, rechaza con 401 una petición sin clave y predice con clave. La comprobación de salud del contenedor es la que usa el orquestador.

### Instrucciones de configuración

**1. Clave de acceso.** Se define fuera del repositorio, en el gestor de secretos del banco o en un archivo `.env` local que no se versiona:

```bash
export DEPOSITOS_API_CLAVE="$(openssl rand -hex 32)"
docker compose up -d
```

**2. Versión del modelo.** El contenedor monta `models/despliegue` como `/app/paquete`. Para publicar una versión nueva se monta la carpeta de esa versión y se reinicia el servicio; para volver atrás se apunta a la anterior. El cambio no toca la imagen.

**3. Réplicas y recursos.** Cada réplica pide 1 vCPU y 1 GB. El servicio no guarda estado, de modo que se agregan réplicas detrás del balanceador sin coordinación alguna.

**4. Comprobación de salud.** El orquestador consulta `GET /salud` cada 30 segundos. Mientras el modelo no cargue, el servicio responde `sin modelo` y no recibe tráfico.

### Instrucciones de uso

**En línea, un cliente o una lista.** La documentación interactiva queda en `http://localhost:8000/docs`. Una petición de ejemplo, con el archivo [ejemplo/peticion.json](ejemplo/peticion.json):

```bash
curl -s -X POST http://localhost:8000/predicciones \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $DEPOSITOS_API_CLAVE" \
  -d @docs/deployment/ejemplo/peticion.json
```

La respuesta trae la probabilidad, el decil y la decisión de cada cliente, con la versión del modelo que la produjo:

```json
{
  "version_del_modelo": "0.1.0",
  "umbral": 0.1102,
  "clientes": 2,
  "seleccionados": 1,
  "milisegundos": 12.4,
  "predicciones": [
    {"indice": 0, "probabilidad": 0.284125, "decil": 2, "llamar": true},
    {"indice": 1, "probabilidad": 0.039412, "decil": 8, "llamar": false}
  ]
}
```

**Por lotes, la lista mensual de campaña.** Es el uso principal: el banco entrega la lista del mes y recibe a quién llamar primero.

```bash
python scripts/deployment/puntuar.py \
  --entrada docs/deployment/ejemplo/lista_de_campana.csv \
  --salida lista_priorizada.csv \
  --capacidad 0.2
```

La salida trae una fila por cliente, ordenada de mejor a peor, con la posición, la probabilidad, el decil, si entra en la capacidad del mes y si supera el umbral del modelo. Al lado se escribe el reporte de monitoreo del lote.

**Las cuatro rutas del servicio:**

| Ruta | Qué devuelve |
|---|---|
| `GET /salud` | Si hay modelo cargado y cuál. Sin clave, para el orquestador |
| `GET /modelo` | Versión, huella, umbral, desempeño medido y versiones de las bibliotecas |
| `POST /predicciones` | Probabilidad, decil y decisión de hasta 5.000 clientes por petición |
| `GET /docs` | Documentación interactiva, generada a partir del contrato de datos |

### Instrucciones de mantenimiento

El modelo no se puede desplegar y olvidar. La prueba temporal del [reporte del modelo final](../modeling/model_report.md) mostró que, entrenado con los primeros meses y evaluado con los últimos, el ROC AUC baja de 0,814 a 0,669. El contexto económico cambia y con él la clientela que acepta.

| Cada | Qué se hace | Con qué |
|---|---|---|
| Mes | Puntuar la lista, leer el reporte de monitoreo y registrar el resultado real de la campaña | `puntuar.py` |
| Mes | Comparar la captura obtenida con la esperada, de 0,670 | Resultado de la campaña |
| Trimestre, o antes si el monitoreo alerta | Reentrenar con los datos acumulados, evaluar y empaquetar una versión nueva | `training`, `evaluation` y `empaquetar.py` |
| Versión nueva | Publicarla solo si supera a la que está en producción en la misma prueba | `model_report.md` |

El reporte de monitoreo deja el estado del lote en `estable`, `aviso` o `alerta` según cuánto se haya corrido la población. El criterio, su interpretación y la respuesta a cada caso están en [infraestructura.md](infraestructura.md).

Las versiones del entorno viajan dentro del paquete. Si el servicio arranca con versiones distintas de las que crearon el modelo, lo advierte en el registro y lo muestra en `GET /modelo`, porque un modelo guardado con joblib solo está garantizado en el entorno con el que se creó.
