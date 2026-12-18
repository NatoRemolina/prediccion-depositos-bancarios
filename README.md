# Predicción de aceptación de depósitos a término

![Python](https://img.shields.io/badge/Python-3.10%2B-2a78d6)
![Estado](https://img.shields.io/badge/Estado-Fase%204%20de%205-eb6834)
![Metodología](https://img.shields.io/badge/Metodolog%C3%ADa-TDSP-5b6470)
![Datos](https://img.shields.io/badge/Datos-CC%20BY%204.0-5b6470)

Modelo de clasificación que estima, **antes de hacer la llamada**, la probabilidad de que un cliente acepte un depósito a término en una campaña de telemercadeo bancario. Su propósito es ordenar la lista de contactos para lograr más depósitos con menos llamadas.

Proyecto aplicado del módulo **Metodologías Ágiles para el Desarrollo de Proyectos de Machine Learning**, Diplomado en Machine Learning y Data Science Avanzado, Universidad Nacional de Colombia, cohorte 2026-2.

## Contenido

- [El problema](#el-problema)
- [Estado del proyecto](#estado-del-proyecto)
- [Resultados del modelo](#resultados-del-modelo)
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

El detalle de cada entrega, con sus fechas y entregables, está en la [bitácora de entregas](docs/entregas.md).

| Fase | Entregables | Estado |
|---|---|---|
| **1 · Entendimiento del negocio y carga de datos** | [Índice de la fase](docs/business_understanding/README.md) · [marco de proyecto](docs/business_understanding/project_charter.md) · [diccionario de datos](docs/data/data_dictionary.md) · [código de carga](src/depositos/database/carga.py) · [notebook](notebooks/Fase_1_Entendimiento_del_negocio_y_carga_de_datos.ipynb) | ✅ Entregada |
| **2 · Preprocesamiento y análisis exploratorio** | [Índice de la fase](docs/data/README.md) · [reporte de datos](docs/data/data_summary.md) · [definición de los datos](docs/data/data_definition.md) · [preprocesamiento](src/depositos/preprocessing/limpieza.py) · [análisis exploratorio](src/depositos/visualization/eda.py) · [notebook](notebooks/Fase_2_Preprocesamiento_y_analisis_exploratorio.ipynb) | ✅ Entregada |
| **3 · Modelamiento y extracción de características** | [Índice de la fase](docs/modeling/README.md) · [Reporte de la línea base](docs/modeling/baseline_models.md) · [reporte del modelo final](docs/modeling/model_report.md) · [extracción de características](src/depositos/preprocessing/caracteristicas.py) · [modelos](src/depositos/models/modelos.py) · [experimentos](src/depositos/training/experimentos.py) · [evaluación](src/depositos/evaluation/evaluacion.py) · [notebook](notebooks/Fase_3_Modelamiento_y_extraccion_de_caracteristicas.ipynb) | ✅ Entregada |
| **4 · Despliegue** | [Índice de la fase](docs/deployment/README.md) · [documento de despliegue](docs/deployment/deploymentdoc.md) · [infraestructura y costos](docs/deployment/infraestructura.md) · [código de despliegue](src/depositos/deployment/) · [imagen](Dockerfile) y [despliegue local](docker-compose.yml) · [notebook](notebooks/Fase_4_Despliegue.ipynb) | ✅ Entregada |
| **5 · Evaluación y entrega final** | Evaluación frente a los criterios de éxito y reporte de salida | Pendiente |

## Resultados del modelo

El modelo final es una potenciación de gradiente. Evaluado una sola vez sobre 8.236 contactos que no participaron en su construcción, **cumple los tres criterios de éxito**:

| Criterio | Meta | Resultado en prueba | Intervalo del 95 % |
|---|---:|---:|---|
| Captura al contactar el 20 % | 0,50 o más | **0,670** | 0,642 a 0,698 |
| Lift en ese 20 % | 2,5 o más | **3,35** | 3,21 a 3,49 |
| ROC AUC | 0,75 o más | **0,814** | 0,797 a 0,831 |

Con una quinta parte de las llamadas se alcanza a dos tercios de quienes aceptarían.

![Curva de ganancia en el conjunto de prueba](docs/modeling/figuras/03_ganancia.png)

**Comparación con la línea base,** en validación cruzada de 5 pliegues:

| Modelo | Captura al 20 % | ROC AUC |
|---|---:|---:|
| Referencia sin modelo | 0,189 | 0,500 |
| Regresión logística, modelo base | 0,622 | 0,790 |
| Bosque aleatorio | 0,635 | 0,797 |
| **Potenciación de gradiente** | **0,645** | **0,801** |

**La advertencia principal.** Entrenando con los contactos más antiguos y evaluando con los más recientes, el ROC AUC baja de 0,814 a 0,669. El modelo necesita reentrenamiento periódico y monitoreo. El detalle está en el [reporte del modelo final](docs/modeling/model_report.md).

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
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

Las cinco etapas se ejecutan en orden; cada una usa lo que deja la anterior. El entrenamiento tarda cerca de un minuto:

```bash
python scripts/data_acquisition/main.py   # descarga y valida los datos
python scripts/preprocessing/main.py      # limpia y divide en entrenamiento y prueba
python scripts/eda/main.py                # calcula las tablas y regenera las figuras
python scripts/training/main.py           # compara modelos y guarda el modelo final
python scripts/evaluation/main.py         # evalúa en la prueba y genera los reportes
```

Para poner el modelo en servicio, después de entrenarlo:

```bash
pip install -e ".[api]"
python scripts/deployment/empaquetar.py   # prepara el paquete de despliegue
python scripts/deployment/main.py         # levanta el servicio en el puerto 8000
```

Salida esperada del preprocesamiento:

```text
Filas crudas: 41,188
Duplicados eliminados: 12
Filas limpias: 41,176 · Columnas: 22
Columnas eliminadas: pdays, duration
Columnas nuevas: orden, contacto_previo, dias_desde_contacto
Tasa de aceptación: 11.27%
Faltantes conservados, por columna:
  job                      330 ( 0.80%)
  marital                   80 ( 0.19%)
  education               1730 ( 4.20%)
  default                 8596 (20.88%)
  housing                  990 ( 2.40%)
  loan                     990 ( 2.40%)
  dias_desde_contacto    39661 (96.32%)
Entrenamiento: 32,940 filas, 11.27% de aceptación
Prueba: 8,236 filas, 11.27% de aceptación
Archivos guardados en data/processed
```

Para usar los datos desde Python:

```python
from depositos.database import cargar_datos
from depositos.preprocessing import preprocesar, dividir

crudos = cargar_datos()                  # descarga si hace falta
limpios = preprocesar(crudos)
entrenamiento, prueba = dividir(limpios)
```

**Experimentos en MLflow.** El registro es opcional:

```bash
pip install -e ".[experimentos]"
python scripts/training/main.py --mlflow
mlflow ui --backend-store-uri sqlite:///mlflow.db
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
    E --> G[Modelamiento<br>comparación y modelo final]
    G --> J[Evaluación en prueba<br>reportes y figuras]
    G --> K[Empaquetado<br>modelo, umbral y referencia]
    K --> L[Servicio web]
    K --> M[Puntuación por lotes<br>y monitoreo]
    M --> I[Evaluación y reentrenamiento]
    style I stroke-dasharray: 5 5
```

La etapa con borde punteado corresponde a la fase pendiente.

## Estructura del repositorio

Sigue la plantilla [Team Data Science Process](https://github.com/mindlab-unal/tdsp_template) del programa.

```text
prediccion-depositos-bancarios/
├── docs/                         Documentos de cada etapa de la metodología
│   ├── entregas.md               Bitácora de las entregas por fase
│   ├── business_understanding/   Marco de proyecto
│   ├── data/                     Definición, diccionario y reporte de datos, con sus figuras
│   ├── modeling/                 Reportes de la línea base y del modelo final, resultados y figuras
│   ├── deployment/               Despliegue, infraestructura, mediciones, figuras y ejemplos
│   └── acceptance/               Reporte de salida, que se completa en la Fase 5
├── notebooks/                    Un notebook por fase, ejecutado y con salidas
├── scripts/                      Puntos de entrada ejecutables de cada etapa
├── src/depositos/                Paquete de Python con el código reutilizable
│   ├── database/                 Carga y validación de los datos crudos
│   ├── preprocessing/            Limpieza, partición y extracción de características
│   ├── models/                   Definición de los modelos
│   ├── training/                 Validación cruzada, comparación y ajuste
│   ├── evaluation/               Métricas y evaluación final
│   ├── deployment/               Empaquetado, servicio web, predicción y monitoreo
│   └── visualization/            Figuras de todos los reportes
├── tests/                        Pruebas automáticas
├── Dockerfile                    Imagen del servicio de predicción
├── LICENSE                       Licencia MIT del código
├── docker-compose.yml            Despliegue local de una réplica
└── pyproject.toml                Definición del paquete y sus dependencias
```

Las carpetas `data/` y `models/` no se versionan en Git: se generan con los scripts. Los datos se comprueban con una huella SHA-256.

## Documentación

| Documento | Qué responde |
|---|---|
| [Marco de proyecto](docs/business_understanding/project_charter.md) | Qué se quiere lograr, con qué alcance y cómo se mide el éxito |
| [Definición de los datos](docs/data/data_definition.md) | De dónde vienen los datos, cómo se cargan y cómo se transforman |
| [Diccionario de datos](docs/data/data_dictionary.md) | Qué significa cada variable y qué valores toma |
| [Reporte de datos](docs/data/data_summary.md) | Qué calidad tienen los datos y qué relación guardan con el objetivo |
| [Bitácora de entregas](docs/entregas.md) | Qué se entregó en cada fase, cuándo y dónde está |
| [Índice de la Fase 1](docs/business_understanding/README.md) y [de la Fase 2](docs/data/README.md) | Cómo se relacionan los entregables de negocio y de datos con la rúbrica |
| [Índice de la Fase 3](docs/modeling/README.md) | Cómo se relacionan los entregables de modelamiento con la rúbrica |
| [Reporte de la línea base](docs/modeling/baseline_models.md) | Cómo rinden los modelos y las técnicas de características frente a la referencia |
| [Reporte del modelo final](docs/modeling/model_report.md) | Qué modelo se eligió, cómo rinde en la prueba y cuáles son sus límites |
| [Índice de la Fase 4](docs/deployment/README.md) | Cómo se relacionan los entregables de despliegue con la rúbrica |
| [Documento de despliegue](docs/deployment/deploymentdoc.md) | Cómo se instala, se configura, se usa y se mantiene el modelo en producción |
| [Infraestructura, costos y mantenimiento](docs/deployment/infraestructura.md) | Qué consume el servicio, cuánto cuesta, cómo crece y cómo se vigila |

## Calidad y reproducibilidad

- **Datos verificables.** La carga valida columnas, tipos, número de filas y valores del objetivo, y registra la huella del archivo descargado.
- **Preprocesamiento validado.** Una función comprueba el resultado y detiene el proceso si algo no cuadra.
- **Pruebas automáticas.** 63 pruebas cubren el preprocesamiento, la extracción de características, las métricas, los modelos y el despliegue, sin necesidad de descargar datos:

```bash
pip install -e ".[dev]"
pytest
```

- **Resultados deterministas.** La partición y el ranking de variables usan semillas fijas; las figuras se regeneran idénticas.
- **Versiones comprobadas.** El flujo completo se ejecutó con pandas 3.0 y 3.1 sobre Python 3.14, y la imagen del servicio instala las versiones exactas que crearon el modelo. Desde un clon limpio, las trece figuras y el archivo de resultados de la evaluación salen idénticos byte a byte, y el modelo conserva su misma huella.
- **Prueba protegida.** El conjunto de prueba se aparta en el preprocesamiento y no interviene en ninguna decisión de modelamiento: los modelos se comparan y se ajustan con validación cruzada sobre el entrenamiento, y la prueba se abre al final para medir.
- **Análisis exploratorio sobre todos los datos, y por qué no contamina.** El reporte descriptivo de la Fase 2 cubre el conjunto completo. Los umbrales que inspiró son valores redondos fijados a mano, 25 y 60 años y 50 casos mínimos por categoría, no cifras optimizadas: calculadas solo con el entrenamiento, las tasas que los motivan son 21,47 % y 39,30 % frente a 20,96 % y 39,60 %. El ranking de información mutua sí se calculó solo con el entrenamiento, y todo lo que el flujo aprende se ajusta dentro de cada pliegue.
- **Sin fugas en la extracción.** Topes, escalas, categorías y componentes se aprenden dentro de cada pliegue.

## Limitaciones

- **Los datos son de otro país y de otra época.** Provienen de un banco portugués entre 2008 y 2010, en plena crisis financiera. Las conclusiones no se trasladan a otra entidad sin validación local.
- **El modelo ordena, no explica causas.** Estima quién es más propenso a aceptar; no mide cuánto cambia la decisión de un cliente por recibir la llamada.
- **Los indicadores económicos identifican el periodo.** Hacen que el modelo aprenda en parte la época y no solo el perfil del cliente. Se evaluó con y sin ellos: quitarlos cuesta unos 0,065 de captura y tampoco resuelve el envejecimiento del modelo.
- **Hay variables sensibles,** como la edad y el estado civil. Su uso se revisará por grupos antes de recomendar el modelo.

## Próximos pasos

| Fase | Plan |
|---|---|
| 5 · Evaluación y entrega final | Revisión por grupos de las variables sensibles, automatización del reentrenamiento, alertas del monitoreo en el tablero del área y reporte de salida |

## Autora, licencia y fuente de los datos

**Natalia Patricia Remolina Rodríguez** · Diplomado en Machine Learning y Data Science Avanzado, Universidad Nacional de Colombia.

El código de este repositorio se publica bajo la [licencia MIT](LICENSE). Los datos no son míos y conservan la suya, CC BY 4.0:

> Moro, S., Rita, P. y Cortez, P. Bank Marketing. UCI Machine Learning Repository, 2014. <https://doi.org/10.24432/C5K306>
