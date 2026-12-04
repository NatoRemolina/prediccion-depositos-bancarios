# Predicción de aceptación de depósitos a término

Proyecto aplicado del módulo **Metodologías Ágiles para el Desarrollo de Proyectos de Machine Learning**, Diplomado en Machine Learning y Data Science Avanzado, Universidad Nacional de Colombia, cohorte 2026-2.

**Objetivo:** estimar, antes de hacer la llamada, la probabilidad de que un cliente acepte un depósito a término en una campaña de telemercadeo bancario, para priorizar a quién contactar.

**Datos:** [*Bank Marketing*](https://archive.ics.uci.edu/dataset/222/bank+marketing) de UCI, 41.188 contactos y 21 variables, licencia CC BY 4.0.

## Estado del proyecto

| Fase | Contenido | Estado |
|---|---|---|
| 1 · Entendimiento del negocio y carga de datos | [Marco de proyecto](docs/business_understanding/project_charter.md) · [definición de los datos](docs/data/data_definition.md) · [diccionario de datos](docs/data/data_dictionary.md) · [código de carga](src/depositos/database/carga.py) · [notebook de la fase](notebooks/Fase_1_Entendimiento_del_negocio_y_carga_de_datos.ipynb) | Entregada |
| 2 · Preprocesamiento y análisis exploratorio | [Reporte de datos](docs/data/data_summary.md) · [definición de los datos](docs/data/data_definition.md) · [preprocesamiento](src/depositos/preprocessing/limpieza.py) · [análisis exploratorio](src/depositos/visualization/eda.py) · [notebook de la fase](notebooks/Fase_2_Preprocesamiento_y_analisis_exploratorio.ipynb) | Entregada |
| 3 · Modelamiento | [Modelo base](docs/modeling/baseline_models.md) · [reporte del modelo](docs/modeling/model_report.md) | Pendiente |
| 4 · Despliegue | [Documento de despliegue](docs/deployment/deploymentdoc.md) | Pendiente |
| 5 · Evaluación y entrega final | [Reporte de salida](docs/acceptance/exit_report.md) | Pendiente |

## Cómo reproducir el proyecto

Requiere Python 3.10 o superior.

```bash
git clone <url-del-repositorio>
cd prediccion-depositos-bancarios
python -m venv .venv
source .venv/bin/activate
pip install -e .
python scripts/data_acquisition/main.py
python scripts/preprocessing/main.py
python scripts/eda/main.py
```

Los tres pasos van en orden. El primero descarga el conjunto desde UCI, lo deja en `data/raw/`, valida su estructura e imprime un resumen:

```text
Archivo: data/raw/bank-additional-full.csv
Filas: 41,188 · Columnas: 21
Duplicados exactos: 12
Clientes que aceptan el depósito: 11.27%
```

El segundo limpia los datos, los divide en entrenamiento y prueba y los guarda en `data/processed/`. El tercero calcula las tablas del análisis exploratorio y regenera las figuras de `docs/data/figuras/`.

**Pruebas automáticas.** El preprocesamiento tiene pruebas que no necesitan descargar datos:

```bash
pip install -e ".[dev]"
pytest
```

**Versiones comprobadas.** El flujo completo se ejecutó con Python 3.12 y 3.14, y con pandas 2.3 y 3.1, con resultados idénticos.

Para usar los datos desde Python:

```python
from depositos.database import cargar_datos

datos = cargar_datos()
```

## Estructura

Sigue la plantilla [Team Data Science Process](https://github.com/mindlab-unal/tdsp_template) del programa.

| Carpeta | Contenido |
|---|---|
| `docs/` | Documentos de cada etapa de la metodología |
| `notebooks/` | Un notebook por fase, ejecutado y con salidas, que reúne los documentos y el código de esa fase |
| `scripts/` | Puntos de entrada ejecutables: adquisición, análisis exploratorio, preprocesamiento, entrenamiento y evaluación |
| `src/depositos/` | Paquete de Python con el código reutilizable |
| `tests/` | Pruebas automáticas del preprocesamiento |
| `data/` | Datos crudos y procesados. No se versiona en Git; se genera con el script de adquisición |
| `pyproject.toml` | Definición del paquete y sus dependencias |

## Equipo

- Natalia Patricia Remolina Rodríguez

## Fuente de los datos

Moro, S., Rita, P. y Cortez, P. Bank Marketing. UCI Machine Learning Repository, 2014. <https://doi.org/10.24432/C5K306>
