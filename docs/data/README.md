# Fase 2 · Preprocesamiento y análisis exploratorio

Punto de entrada de la segunda entrega del proyecto **Predicción de aceptación de depósitos a término**. Esta carpeta reúne además los documentos de datos de la Fase 1.

| | |
|---|---|
| **Fecha de entrega** | 3 de diciembre de 2026 |
| **Autora** | Natalia Patricia Remolina Rodríguez |
| **Notebook de la fase** | [Fase_2_Preprocesamiento_y_analisis_exploratorio.ipynb](../../notebooks/Fase_2_Preprocesamiento_y_analisis_exploratorio.ipynb), ejecutado y con salidas |

## Entregables frente a la rúbrica

| Criterio de la rúbrica | Dónde se cumple | Evidencia |
|---|---|---|
| **Código de preprocesamiento**, funcional y documentado | [`limpieza.py`](../../src/depositos/preprocessing/limpieza.py) · [`scripts/preprocessing/main.py`](../../scripts/preprocessing/main.py) | Limpia, separa el código 999, quita la fuga de información, valida el resultado y parte en entrenamiento y prueba |
| **Código del análisis exploratorio** | [`eda.py`](../../src/depositos/visualization/eda.py) · [`scripts/eda/main.py`](../../scripts/eda/main.py) | Tablas y las siete figuras, todas generadas por código |
| **Reporte del resumen de los datos** | [`data_summary.md`](data_summary.md) | Calidad, distribuciones, relación con el objetivo y correlaciones, con siete figuras |

Los documentos de datos de la Fase 1, el [diccionario](data_dictionary.md) y la [definición de los datos](data_definition.md), se ampliaron en esta fase con la descripción de los datos procesados.

## Lo que encontró la fase

- **La tasa de aceptación pasa de 3 % a 31 %** entre el principio y el final del archivo, a la vez que cae el Euribor. Es el hallazgo que marcó el resto del proyecto: motivó la prueba temporal de la Fase 3 y el monitoreo de la Fase 4.
- **Los faltantes no son vacíos, son una categoría:** el origen escribe `unknown`, y quienes figuran así en `default` aceptan menos de la mitad que el resto, de modo que se conservan en lugar de imputarse.
- **Hay un techo de desempeño:** 540 contactos comparten perfil con resultados contradictorios.
- **La edad tiene forma de U** frente a la aceptación, lo que después justificó dos variables nuevas.

## Decisiones de la fase

- **La partición se hace aquí y no después,** con semilla fija y estratificada, para que ninguna decisión posterior pueda mirar la prueba.
- **La duración de la llamada se elimina del modelo** y se conserva solo para el análisis descriptivo.
- **El análisis descriptivo cubre todos los datos.** Lo que de ahí se llevó al modelo son umbrales redondos fijados a mano, no cifras ajustadas, y el ranking de información mutua sí se calculó solo con el entrenamiento.
