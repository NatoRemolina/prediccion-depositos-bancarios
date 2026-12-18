# Fase 1 · Entendimiento del negocio y carga de datos

Punto de entrada de la primera entrega del proyecto **Predicción de aceptación de depósitos a término**.

| | |
|---|---|
| **Fecha de entrega** | 26 de noviembre de 2026 |
| **Autora** | Natalia Patricia Remolina Rodríguez |
| **Notebook de la fase** | [Fase_1_Entendimiento_del_negocio_y_carga_de_datos.ipynb](../../notebooks/Fase_1_Entendimiento_del_negocio_y_carga_de_datos.ipynb), ejecutado y con salidas |

## Entregables frente a la rúbrica

| Criterio de la rúbrica | Dónde se cumple | Evidencia |
|---|---|---|
| **Marco de proyecto** con objetivo, alcance, criterios de éxito y riesgos | [`project_charter.md`](project_charter.md) | Cinco criterios de éxito medibles, alcance con exclusiones explícitas y cronograma |
| **Código de carga de datos**, funcional y documentado | [`carga.py`](../../src/depositos/database/carga.py) · [`scripts/data_acquisition/main.py`](../../scripts/data_acquisition/main.py) | Descarga sin credenciales, valida columnas, tipos y filas, y registra la huella del archivo |
| **Diccionario de datos** | [`data_dictionary.md`](../data/data_dictionary.md) | Las 21 columnas con tipo, rango y significado |
| **Definición de los datos** | [`data_definition.md`](../data/data_definition.md) | Origen, licencia, forma de obtención y estructura; ampliada en la Fase 2 |

## Qué dejó la fase

- **41.188 contactos** descargados del repositorio de UCI, validados y con huella SHA-256 registrada en `data/raw/manifiesto.json`.
- **Un problema de negocio acotado:** ordenar la lista de llamadas de una campaña de telemercadeo para captar más depósitos con menos llamadas.
- **Una decisión metodológica que marcó todo el proyecto:** dejar fuera la duración de la llamada, porque solo se conoce al colgar y usarla sería predecir con el resultado.

## Decisiones de la fase

- **El proyecto es individual,** y así consta en el marco de proyecto.
- **Los datos no se versionan en Git.** Se reconstruyen con un comando y se comprueban contra el manifiesto, que es lo que hace reproducible la carga sin llenar el repositorio de archivos.
- **Los criterios de éxito se fijaron antes de ver ningún resultado,** con metas tomadas del uso real: captura del 50 %, lift de 2,5 y ROC AUC de 0,75.
