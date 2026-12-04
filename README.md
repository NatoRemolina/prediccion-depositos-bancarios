# Predicción de aceptación de depósitos a término

![Python](https://img.shields.io/badge/Python-3.10%2B-2a78d6)
![Estado](https://img.shields.io/badge/Estado-Fase%202%20de%205-eb6834)
![Metodología](https://img.shields.io/badge/Metodolog%C3%ADa-TDSP-5b6470)
![Datos](https://img.shields.io/badge/Datos-CC%20BY%204.0-5b6470)

Modelo de clasificación que estima, **antes de hacer la llamada**, la probabilidad de que un cliente acepte un depósito a término en una campaña de telemercadeo bancario. Su propósito es ordenar la lista de contactos para lograr más depósitos con menos llamadas.

Proyecto aplicado del módulo **Metodologías Ágiles para el Desarrollo de Proyectos de Machine Learning**, Diplomado en Machine Learning y Data Science Avanzado, Universidad Nacional de Colombia, cohorte 2026-2.

## Contenido

- [El problema](#el-problema)
- [Estado del proyecto](#estado-del-proyecto)
- [Hallazgos hasta ahora](#hallazgos-hasta-ahora)
- [Inicio rápido](#inicio-rápido)
- [Flujo de trabajo](#flujo-de-trabajo)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Documentación](#documentación)
- [Calidad y reproducibilidad](#calidad-y-reproducibilidad)
- [Limitaciones](#limitaciones)
- [Próximos pasos](#próximos-pasos)
- [Autora y fuente de los datos](#autora-y-fuente-de-los-datos)

## El problema

Un banco ofrece depósitos a término por teléfono. De 41.188 llamadas registradas, solo 4.640 terminan en aceptación: el **11,27 %**. Casi nueve de cada diez llamadas consumen tiempo de un asesor sin resultado y molestan a clientes que no están interesados.

| | |
|---|---|
| **Pregunta de negocio** | ¿A qué clientes conviene llamar primero? |
| **Objetivo de analítica** | Estimar la probabilidad de aceptación con información disponible antes del contacto |
| **Datos** | [*Bank Marketing*](https://archive.ics.uci.edu/dataset/222/bank+marketing) de UCI: 41.188 contactos de un banco portugués, de mayo de 2008 a noviembre de 2010 |
| **Criterio de éxito principal** | Contactando al 20 % de clientes mejor puntuados, capturar el 50 % o más de las aceptaciones |

El alcance, los criterios de éxito completos y los riesgos están en el [marco de proyecto](docs/business_understanding/project_charter.md).

## Estado del proyecto

| Fase | Entregables | Estado |
|---|---|---|
| **1 · Entendimiento del negocio y carga de datos** | [Marco de proyecto](docs/business_understanding/project_charter.md) · [diccionario de datos](docs/data/data_dictionary.md) · [código de carga](src/depositos/database/carga.py) · [notebook](notebooks/Fase_1_Entendimiento_del_negocio_y_carga_de_datos.ipynb) | ✅ Entregada |
| **2 · Preprocesamiento y análisis exploratorio** | [Reporte de datos](docs/data/data_summary.md) · [definición de los datos](docs/data/data_definition.md) · [preprocesamiento](src/depositos/preprocessing/limpieza.py) · [análisis exploratorio](src/depositos/visualization/eda.py) · [notebook](notebooks/Fase_2_Preprocesamiento_y_analisis_exploratorio.ipynb) | ✅ Entregada |
| **3 · Modelamiento** | Modelo base, modelos mejorados y reporte | Pendiente |
| **4 · Despliegue** | Servicio web de predicción | Pendiente |
| **5 · Evaluación y entrega final** | Evaluación frente a los criterios de éxito y reporte de salida | Pendiente |

## Hallazgos hasta ahora

**1. El comportamiento de los clientes cambió con el tiempo.** La tasa de aceptación pasa de 3,14 % en el tramo más antiguo de los datos a 30,83 % en el más reciente, a medida que cae la tasa de interés. Un modelo entrenado con datos antiguos puede degradarse.

![Tasa de aceptación y Euribor a lo largo del archivo](docs/data/figuras/06_tiempo.png)

**2. La duración de la llamada es una fuga de información.** Separa muy bien las clases, pero solo se conoce al colgar. Se elimina de los datos procesados.

**3. El contexto económico y el historial pesan más que los datos demográficos.** Los cinco indicadores económicos encabezan el ranking de variables. Quien ya fue contactado en una campaña anterior acepta el 63,83 % de las veces, frente al 9,26 % del resto.

![Ranking de variables por información mutua](docs/data/figuras/05_ranking.png)

**4. Un dato faltante también informa.** Los clientes cuyo historial de mora figura como desconocido aceptan el 5,15 % de las veces, frente al 12,88 % de quienes no tienen mora. Por eso los faltantes se conservan como categoría en lugar de imputarse.

**5. Hay un techo de desempeño.** Sin la duración, 540 contactos comparten perfil con otros que tuvieron el resultado contrario. Ningún modelo puede acertarlos todos.

El análisis completo, con las siete figuras, está en el [reporte de datos](docs/data/data_summary.md).

## Inicio rápido

Requiere Python 3.10 o superior.

```bash
git clone https://github.com/NatoRemolina/prediccion-depositos-bancarios.git
cd prediccion-depositos-bancarios
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

Las tres etapas se ejecutan en orden; cada una usa lo que deja la anterior:

```bash
python scripts/data_acquisition/main.py   # descarga y valida los datos
python scripts/preprocessing/main.py      # limpia y divide en entrenamiento y prueba
python scripts/eda/main.py                # calcula las tablas y regenera las figuras
```

Salida esperada del preprocesamiento:

```text
Filas crudas: 41,188
Duplicados eliminados: 12
Filas limpias: 41,176 · Columnas: 22
Columnas eliminadas: pdays, duration
Columnas nuevas: orden, contacto_previo, dias_desde_contacto
Tasa de aceptación: 11.27%
Entrenamiento: 32,940 filas, 11.27% de aceptación
Prueba: 8,236 filas, 11.27% de aceptación
```

Para usar los datos desde Python:

```python
from depositos.database import cargar_datos
from depositos.preprocessing import preprocesar, dividir

crudos = cargar_datos()                  # descarga si hace falta
limpios = preprocesar(crudos)
entrenamiento, prueba = dividir(limpios)
```

Quien prefiera no instalar nada puede abrir los [notebooks](notebooks/) en Google Colab: son autónomos y descargan los datos por sí solos.

## Flujo de trabajo

```mermaid
flowchart LR
    A[UCI Bank Marketing] --> B[Adquisición<br>descarga y validación]
    B --> C[data/raw]
    C --> D[Preprocesamiento<br>limpieza y partición]
    D --> E[data/processed]
    E --> F[Análisis exploratorio<br>tablas y figuras]
    E --> G[Modelamiento]
    G --> H[Despliegue]
    H --> I[Evaluación y monitoreo]
    style G stroke-dasharray: 5 5
    style H stroke-dasharray: 5 5
    style I stroke-dasharray: 5 5
```

Las etapas con borde punteado corresponden a las fases pendientes.

## Estructura del repositorio

Sigue la plantilla [Team Data Science Process](https://github.com/mindlab-unal/tdsp_template) del programa.

```text
prediccion-depositos-bancarios/
├── docs/                         Documentos de cada etapa de la metodología
│   ├── business_understanding/   Marco de proyecto
│   ├── data/                     Definición, diccionario y reporte de datos, con sus figuras
│   ├── modeling/                 Modelo base y reporte del modelo
│   ├── deployment/               Documento de despliegue
│   └── acceptance/               Reporte de salida
├── notebooks/                    Un notebook por fase, ejecutado y con salidas
├── scripts/                      Puntos de entrada ejecutables de cada etapa
├── src/depositos/                Paquete de Python con el código reutilizable
│   ├── database/                 Carga y validación de los datos crudos
│   ├── preprocessing/            Limpieza, partición y manejo de faltantes
│   └── visualization/            Tablas y figuras del análisis exploratorio
├── tests/                        Pruebas automáticas
└── pyproject.toml                Definición del paquete y sus dependencias
```

La carpeta `data/` no se versiona en Git: se genera con los scripts y se comprueba con una huella SHA-256.

## Documentación

| Documento | Qué responde |
|---|---|
| [Marco de proyecto](docs/business_understanding/project_charter.md) | Qué se quiere lograr, con qué alcance y cómo se mide el éxito |
| [Definición de los datos](docs/data/data_definition.md) | De dónde vienen los datos, cómo se cargan y cómo se transforman |
| [Diccionario de datos](docs/data/data_dictionary.md) | Qué significa cada variable y qué valores toma |
| [Reporte de datos](docs/data/data_summary.md) | Qué calidad tienen los datos y qué relación guardan con el objetivo |

## Calidad y reproducibilidad

- **Datos verificables.** La carga valida columnas, tipos, número de filas y valores del objetivo, y registra la huella del archivo descargado.
- **Preprocesamiento validado.** Una función comprueba el resultado y detiene el proceso si algo no cuadra.
- **Pruebas automáticas.** Nueve pruebas cubren el preprocesamiento sin necesidad de descargar datos:

```bash
pip install -e ".[dev]"
pytest
```

- **Resultados deterministas.** La partición y el ranking de variables usan semillas fijas; las figuras se regeneran idénticas.
- **Versiones comprobadas.** El flujo completo se ejecutó con Python 3.12 y 3.14, y con pandas 2.3 y 3.1, con resultados idénticos.
- **Prueba protegida.** El conjunto de prueba se aparta en el preprocesamiento y ninguna decisión posterior lo utiliza.

## Limitaciones

- **Los datos son de otro país y de otra época.** Provienen de un banco portugués entre 2008 y 2010, en plena crisis financiera. Las conclusiones no se trasladan a otra entidad sin validación local.
- **El modelo ordena, no explica causas.** Estima quién es más propenso a aceptar; no mide cuánto cambia la decisión de un cliente por recibir la llamada.
- **Los indicadores económicos identifican el periodo.** Pueden hacer que el modelo aprenda la época en lugar del perfil del cliente; se evaluará con y sin ellos.
- **Hay variables sensibles,** como la edad y el estado civil. Su uso se revisará por grupos antes de recomendar el modelo.

## Próximos pasos

| Fase | Plan |
|---|---|
| 3 · Modelamiento | Regresión logística como modelo base y modelos de ensamble. Comparación de partición aleatoria y temporal, y de modelos con y sin indicadores económicos. Experimentos registrados con MLflow y datos versionados con DVC |
| 4 · Despliegue | Servicio web que recibe los datos de un cliente y devuelve su probabilidad de aceptación |
| 5 · Evaluación | Medición frente a los criterios de éxito, monitoreo de cambios en los datos y reporte de salida |

## Autora y fuente de los datos

**Natalia Patricia Remolina Rodríguez** · Diplomado en Machine Learning y Data Science Avanzado, Universidad Nacional de Colombia.

Los datos se usan bajo licencia CC BY 4.0:

> Moro, S., Rita, P. y Cortez, P. Bank Marketing. UCI Machine Learning Repository, 2014. <https://doi.org/10.24432/C5K306>
