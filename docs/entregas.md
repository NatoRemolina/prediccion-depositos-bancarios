# Bitácora de entregas

Registro de las entregas del proyecto aplicado **Predicción de aceptación de depósitos a término**, del módulo Metodologías Ágiles para el Desarrollo de Proyectos de Machine Learning. Cada fase equivale al 10 % del proyecto y se entrega con un commit en este repositorio.

## Resumen

| Fase | Tema | Fecha límite | Etiqueta | Estado |
|---:|---|---|---|---|
| 1 | Entendimiento del negocio y carga de datos | 26 de noviembre de 2026 | `fase-1` | ✅ Entregada |
| 2 | Preprocesamiento y análisis exploratorio | 3 de diciembre de 2026 | `fase-2` | ✅ Entregada |
| 3 | Modelamiento y extracción de características | 10 de diciembre de 2026 | `fase-3` | ✅ Entregada |
| 4 | Despliegue | 17 de diciembre de 2026 | `fase-4` | ✅ Entregada |
| 5 | Evaluación y entrega final | Por publicar | — | Pendiente |

Cada etiqueta marca el estado del repositorio al cierre de esa fase.

## Fase 1 · Entendimiento del negocio y carga de datos

| Entregable pedido | Dónde está |
|---|---|
| Marco de proyecto | [`docs/business_understanding/project_charter.md`](business_understanding/project_charter.md) |
| Definición de los datos | [`docs/data/data_definition.md`](data/data_definition.md), ampliada en la Fase 2 con los datos procesados |
| Código de la carga de datos | [`src/depositos/database/carga.py`](../src/depositos/database/carga.py) · [`scripts/data_acquisition/main.py`](../scripts/data_acquisition/main.py) |
| Diccionario de datos | [`docs/data/data_dictionary.md`](data/data_dictionary.md) |
| Modo de trabajo | Sección «Modo de trabajo» del marco de proyecto |
| Índice de la fase, con la rúbrica | [`docs/business_understanding/README.md`](business_understanding/README.md) |
| Notebook de la fase | [`Fase_1_Entendimiento_del_negocio_y_carga_de_datos.ipynb`](../notebooks/Fase_1_Entendimiento_del_negocio_y_carga_de_datos.ipynb) |

**Resultado:** 41.188 contactos descargados sin credenciales, validados y con huella SHA-256.

## Fase 2 · Preprocesamiento y análisis exploratorio

| Entregable pedido | Dónde está |
|---|---|
| Código del preprocesamiento | [`src/depositos/preprocessing/limpieza.py`](../src/depositos/preprocessing/limpieza.py) · [`scripts/preprocessing/main.py`](../scripts/preprocessing/main.py) |
| Código del análisis exploratorio | [`src/depositos/visualization/eda.py`](../src/depositos/visualization/eda.py) · [`scripts/eda/main.py`](../scripts/eda/main.py) |
| Definición de los datos, ampliada | [`docs/data/data_definition.md`](data/data_definition.md) |
| Reporte del resumen de los datos | [`docs/data/data_summary.md`](data/data_summary.md), con siete figuras |
| Índice de la fase, con la rúbrica | [`docs/data/README.md`](data/README.md) |
| Notebook de la fase | [`Fase_2_Preprocesamiento_y_analisis_exploratorio.ipynb`](../notebooks/Fase_2_Preprocesamiento_y_analisis_exploratorio.ipynb) |

**Resultado:** 41.176 contactos limpios, partición fija de entrenamiento y prueba, y el hallazgo de que la tasa de aceptación pasa de 3 % a 31 % a lo largo del periodo.

## Fase 3 · Modelamiento y extracción de características

| Entregable pedido | Dónde está |
|---|---|
| Código de extracción de características | [`src/depositos/preprocessing/caracteristicas.py`](../src/depositos/preprocessing/caracteristicas.py) |
| Código del modelamiento | [`src/depositos/models/modelos.py`](../src/depositos/models/modelos.py) · [`src/depositos/training/experimentos.py`](../src/depositos/training/experimentos.py) · [`src/depositos/evaluation/`](../src/depositos/evaluation/) · [`scripts/training/main.py`](../scripts/training/main.py) · [`scripts/evaluation/main.py`](../scripts/evaluation/main.py) |
| Reporte de la línea base de los modelos | [`docs/modeling/baseline_models.md`](modeling/baseline_models.md) |
| Reporte del modelo final | [`docs/modeling/model_report.md`](modeling/model_report.md) |
| Índice de la fase, con la rúbrica | [`docs/modeling/README.md`](modeling/README.md) |
| Notebook de la fase | [`Fase_3_Modelamiento_y_extraccion_de_caracteristicas.ipynb`](../notebooks/Fase_3_Modelamiento_y_extraccion_de_caracteristicas.ipynb) |

**Resultado:** potenciación de gradiente con captura de 0,670, lift de 3,35 y ROC AUC de 0,814 en la prueba. Cumple los tres criterios de éxito del marco de proyecto.

## Fase 4 · Despliegue

| Entregable pedido | Dónde está |
|---|---|
| Código de despliegue | [`src/depositos/deployment/`](../src/depositos/deployment/) · [`scripts/deployment/`](../scripts/deployment/) · [`Dockerfile`](../Dockerfile) · [`docker-compose.yml`](../docker-compose.yml) |
| Documentación del despliegue | [`docs/deployment/deploymentdoc.md`](deployment/deploymentdoc.md) |
| Documentación de la infraestructura | [`docs/deployment/infraestructura.md`](deployment/infraestructura.md) |
| Índice de la fase, con la rúbrica | [`docs/deployment/README.md`](deployment/README.md) |
| Notebook de la fase | [`Fase_4_Despliegue.ipynb`](../notebooks/Fase_4_Despliegue.ipynb) |

**Resultado:** el modelo queda servido de dos formas, en línea y por lotes, sobre la misma imagen; 5.000 clientes se puntúan en 59 milisegundos con 224 MB de memoria, y cada lote se compara con la población de entrenamiento.

## Cómo comprobar una entrega

Cada fase se puede reproducir desde un clon limpio con los comandos del [README](../README.md). Las pruebas automáticas se ejecutan con:

```bash
pip install -e ".[dev]"
pytest
```

Para ver el repositorio tal como quedó al cierre de una fase:

```bash
git checkout fase-4
```
