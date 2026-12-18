# Fase 3 · Modelamiento y extracción de características

Punto de entrada de la tercera entrega del proyecto **Predicción de aceptación de depósitos a término**. Reúne en un solo lugar qué se entregó, dónde está y cómo se relaciona con la rúbrica.

| | |
|---|---|
| **Fecha de entrega** | 10 de diciembre de 2026 |
| **Autora** | Natalia Patricia Remolina Rodríguez |
| **Notebook de la fase** | [Fase_3_Modelamiento_y_extraccion_de_caracteristicas.ipynb](../../notebooks/Fase_3_Modelamiento_y_extraccion_de_caracteristicas.ipynb), ejecutado y con salidas |

## Resultado en cinco líneas

- **Modelo final:** potenciación de gradiente con el conjunto completo de 65 características.
- **Captura al contactar el 20 %:** 0,670 frente a la meta de 0,50.
- **Lift:** 3,35 frente a la meta de 2,5.
- **ROC AUC:** 0,814 frente a la meta de 0,75.
- **Advertencia:** entrenado con el pasado y evaluado con el futuro, el ROC AUC baja a 0,669. El modelo necesita reentrenamiento periódico y monitoreo, que la Fase 4 implementó.

## Entregables frente a la rúbrica

| Criterio de la rúbrica | Dónde se cumple | Evidencia |
|---|---|---|
| **Código de extracción de características** que implemente al menos una técnica de selección o extracción | [`caracteristicas.py`](../../src/depositos/preprocessing/caracteristicas.py) | Cinco técnicas, combinadas en el diccionario `CONJUNTOS` |
| **Código de modelamiento** con definición, entrenamiento y evaluación de al menos dos modelos | [`modelos.py`](../../src/depositos/models/modelos.py) · [`experimentos.py`](../../src/depositos/training/experimentos.py) · [`metricas.py`](../../src/depositos/evaluation/metricas.py) · [`evaluacion.py`](../../src/depositos/evaluation/evaluacion.py) | Tres modelos y una referencia, comparados con validación cruzada |
| **Reporte de la línea base** que compare los modelos con un modelo de referencia | [`baseline_models.md`](baseline_models.md) | Cuatro modelos y diez combinaciones de modelo y técnica, con cinco métricas |
| **Reporte del modelo final** con el modelo elegido y sus resultados | [`model_report.md`](model_report.md) | Intervalos de confianza, deciles, importancia de variables y prueba temporal |

**Código funcional, documentado y con buenas prácticas:** todas las funciones tienen su descripción; 15 pruebas automáticas en [`test_modelamiento.py`](../../tests/test_modelamiento.py) cubren la extracción, las métricas y los modelos; y el flujo completo se reproduce con dos comandos.

### Las cinco técnicas de características

| Técnica | Tipo | Justificación |
|---|---|---|
| Ingeniería de variables | Extracción | La edad tiene una relación en forma de U con la aceptación; el número de contactos tiene una cola larga |
| Componentes principales sobre los indicadores económicos | Extracción | Tres de los cinco indicadores tienen correlaciones entre 0,91 y 0,97 |
| Filtro por información mutua | Selección por filtro | Mide dependencias no lineales y no depende del modelo |
| Modelo lineal con penalización L1 | Selección embebida | Descarta características redundantes teniendo en cuenta las demás |
| Exclusión de los indicadores económicos | Selección por conocimiento del problema | Esos indicadores identifican la época más que al cliente |

Cada justificación proviene de un hallazgo del [reporte de datos](../data/data_summary.md) de la Fase 2.

## Orden de lectura sugerido

| Orden | Documento | Tiempo | Qué responde |
|---:|---|---|---|
| 1 | [Reporte de la línea base](baseline_models.md) | 10 minutos | Cómo rinden los modelos y las técnicas frente a la referencia |
| 2 | [Reporte del modelo final](model_report.md) | 10 minutos | Qué modelo se eligió, cómo rinde en la prueba y cuáles son sus límites |
| 3 | [Notebook de la fase](../../notebooks/Fase_3_Modelamiento_y_extraccion_de_caracteristicas.ipynb) | 15 minutos | El recorrido completo, con el código y sus salidas |
| 4 | Código en `src/depositos/` | Libre | El detalle de la implementación |

## Cómo reproducir

Desde la raíz del repositorio, después de la instalación y de las etapas de las fases anteriores:

```bash
python scripts/training/main.py      # compara modelos y técnicas, y guarda el modelo final
python scripts/evaluation/main.py    # evalúa en la prueba y genera los reportes
```

| Comando | Qué usa | Qué genera |
|---|---|---|
| `scripts/training/main.py` | Solo `data/processed/train.parquet` | `models/modelo_final.joblib` y [`resultados_entrenamiento.json`](resultados_entrenamiento.json) |
| `scripts/evaluation/main.py` | El modelo guardado y `data/processed/test.parquet` | [`resultados_evaluacion.json`](resultados_evaluacion.json) y las seis figuras de [`figuras/`](figuras/) |

El entrenamiento tarda cerca de un minuto. Los resultados son deterministas: semillas fijas en la partición, la validación cruzada, la búsqueda de hiperparámetros y los modelos.

## Mapa de archivos de la fase

```text
docs/modeling/
├── README.md                        Este índice
├── baseline_models.md               Reporte de la línea base
├── model_report.md                  Reporte del modelo final
├── resultados_entrenamiento.json    Todas las cifras de la validación cruzada
├── resultados_evaluacion.json       Todas las cifras de la prueba y de la prueba temporal
└── figuras/                         Seis figuras, generadas por código

src/depositos/
├── preprocessing/caracteristicas.py Extracción y selección de características
├── models/modelos.py                Definición de los cuatro modelos
├── training/experimentos.py         Validación cruzada, comparación, ajuste y entrenamiento final
├── training/seguimiento.py          Registro opcional en MLflow
├── evaluation/metricas.py           Captura, lift, ROC AUC, precisión media, deciles e intervalos
├── evaluation/evaluacion.py         Evaluación en prueba, importancia de variables y prueba temporal
└── visualization/modelos.py         Figuras de los reportes

scripts/training/main.py             Punto de entrada del entrenamiento
scripts/evaluation/main.py           Punto de entrada de la evaluación
tests/test_modelamiento.py           15 pruebas automáticas
notebooks/Fase_3_…ipynb              Notebook ejecutado de la fase
```

## Garantías del proceso

- **La prueba no intervino en ninguna decisión.** Los modelos se compararon y se ajustaron con validación cruzada sobre el entrenamiento; la prueba se abrió al final, solo para medir.
- **Sin fugas en la extracción.** Topes, escalas, categorías y componentes se aprenden dentro de cada pliegue.
- **La regla de elección se fijó antes de ver los resultados:** mayor captura, con el ROC AUC como desempate.
- **Los límites se reportan.** La prueba temporal y la ventaja modesta sobre el modelo base están en los reportes, no ocultas.
