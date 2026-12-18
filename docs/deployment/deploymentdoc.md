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
| Bibliotecas | scikit-learn, pandas, numpy, joblib, FastAPI, uvicorn y pydantic | `pyproject.toml`, extra `api`, con las versiones exactas en `requisitos.txt` del paquete |
| Procesador | 1 vCPU por réplica, con un proceso | Medición: 5.000 clientes en 59 milisegundos |
| Memoria | 1 GB por réplica | Medición: 224 MB con el modelo cargado |
| Disco | 797 MB de imagen, con el modelo de 183 KB dentro | Imagen construida y medida |
| Acelerador gráfico | No se necesita | El modelo es de árboles, no una red neuronal |

- **Requisitos de seguridad:**

| Requisito | Cómo se cumple |
|---|---|
| Autenticación | Clave en la cabecera `X-API-Key`, comparada en bytes y sin filtrar tiempos, en las predicciones y en la ficha del modelo. Solo la ruta de salud queda abierta, porque la sonda del contenedor no lleva clave |
| Cifrado en tránsito | TLS terminado en la puerta de enlace. El contenedor escucha solo dentro de la red interna |
| Integridad del modelo | Al cargar se recalcula la huella SHA-256 y se compara con la esperada. Si no coincide, el servicio no entra en servicio. La huella esperada puede fijarse fuera del paquete, en `DEPOSITOS_HUELLA`, que es lo que la convierte en defensa y no solo en detección de archivos a medio copiar |
| Mínimo privilegio | El contenedor corre con un usuario sin privilegios, que no es dueño de la carpeta del modelo, y el despliegue la monta como volumen de solo lectura |
| Datos personales | El servicio no recibe nombres ni documentos, solo atributos del cliente. El identificador se queda en los sistemas del banco |
| Registro sin datos sensibles | El registro guarda el tamaño del lote, el tiempo empleado y la versión del modelo, nunca los datos del cliente |
| Validación de entrada | Cada campo se valida contra los valores del diccionario de datos. El servicio rechaza con un error 422 y la puntuación por lotes se detiene diciendo qué filas y qué columnas están mal |
| Tamaño de la petición | Hasta 5.000 clientes y 8 MB de cuerpo. Lo que exceda se rechaza antes de leerlo, y el rechazo no devuelve los datos enviados |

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

El modelo viaja dentro de la imagen para que el contenedor arranque por sí solo, y el despliegue monta encima la carpeta del paquete vigente, que es la que manda. Así una versión nueva se publica cambiando el volumen, sin reconstruir nada, y se vuelve atrás apuntando a la anterior.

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
| [`scripts/deployment/medir.py`](../../scripts/deployment/medir.py) | Mide la latencia y la memoria del servicio, y vigila un lote reciente; deja [`resultados_rendimiento.json`](resultados_rendimiento.json) y las dos figuras |
| [`src/depositos/visualization/despliegue.py`](../../src/depositos/visualization/despliegue.py) | Figuras del rendimiento y del monitoreo |
| [`Dockerfile`](../../Dockerfile) y [`docker-compose.yml`](../../docker-compose.yml) | Imagen del servicio y despliegue local |
| [`tests/test_despliegue.py`](../../tests/test_despliegue.py) | 39 pruebas automáticas del despliegue |
| `models/despliegue/` | El paquete: `modelo.joblib`, `metadatos.json`, `referencia.json` y `requisitos.txt`. No se versiona, se genera |

- **Variables de entorno:**

| Variable | Valor por omisión | Para qué sirve |
|---|---|---|
| `DEPOSITOS_PAQUETE` | `models/despliegue` | Carpeta del paquete de despliegue. En el contenedor, `/app/paquete` |
| `DEPOSITOS_API_CLAVE` | sin valor | Clave que deben traer las peticiones. Sin ella el servicio queda abierto, lo que solo sirve en desarrollo |
| `DEPOSITOS_VERIFICAR_HUELLA` | `1` | Comprobación de integridad del modelo. Solo se apaga en pruebas |
| `PORT` | `8000` | Puerto donde escucha el servicio |
| `DEPOSITOS_HOST` | `127.0.0.1` | Dirección donde escucha. El contenedor usa `0.0.0.0`; en el equipo propio conviene dejarlo como está |
| `DEPOSITOS_HUELLA` | sin valor | Huella SHA-256 esperada del modelo, fijada desde fuera del paquete |

Ninguna clave se guarda en el repositorio: se inyectan en el momento del despliegue.

## Documentación del despliegue

### Instrucciones de instalación

El despliegue parte de un modelo ya entrenado. Desde la raíz del repositorio:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[api,dev]"
python scripts/data_acquisition/main.py
python scripts/preprocessing/main.py
python scripts/training/main.py
python scripts/evaluation/main.py
python scripts/deployment/empaquetar.py
```

La evaluación no es opcional en esta secuencia: de ahí sale el desempeño que el paquete lleva consigo. Si se omite, el empaquetado toma el que ya está versionado en el repositorio.

El último comando escribe `models/despliegue/` y muestra la versión, la huella y el umbral:

```text
Paquete escrito en models/despliegue
  Versión: 0.1.0 · creado 2026-12-18T04:40:21+00:00
  Modelo: HistGradientBoostingClassifier · 183 KB
  Huella: 878bc4bf6390
  Umbral de llamada: 0.1102 para el 20% de la lista
  Desempeño en prueba: captura 0.670 · ROC AUC 0.814
```

La huella es la misma en cualquier equipo que parta de los mismos datos, porque todo el flujo usa semillas fijas.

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

**3. Réplicas y recursos.** Cada réplica pide 1 vCPU y 1 GB, y corre un solo proceso, que es lo que cabe en ese vCPU. El servicio no guarda estado, de modo que se crece agregando réplicas detrás del balanceador, no procesos dentro de una. El archivo de composición levanta una réplica, igual a las que correrían en producción.

**4. Comprobación de salud.** El orquestador consulta `GET /salud` cada 30 segundos. Mientras el modelo no cargue, el servicio responde 503 con el estado `sin modelo`, de modo que la sonda lo retira del balanceador en lugar de seguir mandándole tráfico.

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
  "umbral": 0.1101992129494615,
  "clientes": 2,
  "sobre_el_umbral": 1,
  "milisegundos_de_calculo": 12.4,
  "predicciones": [
    {"indice": 0, "probabilidad": 0.874254, "decil": 1, "supera_umbral": true},
    {"indice": 1, "probabilidad": 0.013389, "decil": 10, "supera_umbral": false}
  ]
}
```

Los dos clientes del ejemplo están escogidos a propósito en los extremos: el primero es un jubilado al que una campaña anterior ya le funcionó, y el segundo cae en el último decil. El campo `supera_umbral` compara con la población de entrenamiento; a quién llamar en una campaña concreta lo decide la capacidad del mes, como explica el apartado siguiente.

**Por lotes, la lista mensual de campaña.** Es el uso principal: el banco entrega la lista del mes y recibe a quién llamar primero.

```bash
python scripts/deployment/puntuar.py \
  --entrada docs/deployment/ejemplo/lista_de_campana.csv \
  --salida lista_priorizada.csv \
  --capacidad 0.2
```

La salida trae una fila por cliente, ordenada de mejor a peor, con la posición, la probabilidad, el decil, si entra en la capacidad del mes y si supera el umbral del modelo. Al lado se escribe el reporte de monitoreo del lote.

```text
Clientes puntuados: 20 · lista guardada en lista_priorizada.csv
Para llamar: 4 (20.0%), los mejores del lote
Sobre el umbral del modelo, 0.1102: 3 (15.0% del lote frente al 20% del entrenamiento)
Monitoreo: estado alerta · reporte en lista_priorizada_monitoreo.json
```

El estado `alerta` de ese ejemplo es el esperado y no un fallo: veinte contactos de un mismo periodo tienen los indicadores económicos congelados en un valor, de modo que se ven muy distintos de un entrenamiento que abarca dos años y medio. La lectura de ese reporte está en [infraestructura.md](infraestructura.md).

**Las cuatro rutas del servicio:**

| Ruta | Qué devuelve |
|---|---|
| `GET /salud` | Si hay modelo cargado y cuál. Sin clave, para el orquestador |
| `GET /modelo` | Versión, huella, umbral, desempeño medido y versiones de las bibliotecas. Pide clave |
| `POST /predicciones` | Probabilidad, decil y comparación con el umbral, de hasta 5.000 clientes por petición. Pide clave |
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
