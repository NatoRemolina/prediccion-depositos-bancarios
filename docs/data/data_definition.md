# Definición de los datos

## Relación de los datos con el proyecto

El proyecto busca estimar, **antes de la llamada**, la probabilidad de que un cliente acepte un depósito a término. Esa condición define qué datos sirven y cómo se usan:

| Necesidad del proyecto | Cómo la cubren los datos |
|---|---|
| Una decisión que predecir | La variable `y` registra si cada contacto terminó en aceptación |
| Información disponible antes de llamar | Datos del cliente, historial de campañas e indicadores económicos del periodo: 20 variables de entrada |
| Evitar información del futuro | `duration` solo se conoce al colgar, así que se elimina en el preprocesamiento |
| Medir el modelo sobre contactos no vistos | La partición de prueba se fija en el preprocesamiento, con semilla |
| Vigilar cambios en el tiempo | El archivo viene en orden cronológico; la columna `orden` lo conserva para la partición temporal y el monitoreo |

Cada fila es un contacto telefónico. El detalle de cada variable está en el [diccionario de datos](data_dictionary.md) y su análisis en el [reporte de datos](data_summary.md).

## Origen de los datos

- **Conjunto:** *Bank Marketing*, versión `bank-additional-full`.
- **Fuente:** UCI Machine Learning Repository, <https://archive.ics.uci.edu/dataset/222/bank+marketing>.
- **Autores:** Sérgio Moro, Paulo Rita y Paulo Cortez.
- **Referencia:** Moro, S., Cortez, P. y Rita, P. A data-driven approach to predict the success of bank telemarketing. *Decision Support Systems*, 62, 22-31, 2014. DOI del conjunto: <https://doi.org/10.24432/C5K306>.
- **Licencia:** Creative Commons Attribution 4.0, CC BY 4.0. Permite usar y compartir los datos citando la fuente.
- **Contenido:** 41.188 contactos telefónicos de campañas de mercadeo directo de un banco portugués, entre mayo de 2008 y noviembre de 2010, ordenados por fecha.
- **Forma de obtención:** descarga directa por HTTPS, sin credenciales, hecha por el código del repositorio.
- **Datos personales:** el conjunto es anónimo; no trae nombres, documentos ni datos de contacto.

## Especificación de los scripts para la carga de datos

| Archivo | Función |
|---|---|
| [`src/depositos/database/carga.py`](../../src/depositos/database/carga.py) | Módulo reutilizable con `descargar_datos`, `cargar_datos` y `validar_datos` |
| [`scripts/data_acquisition/main.py`](../../scripts/data_acquisition/main.py) | Punto de entrada: descarga, valida e imprime un resumen |
| [`src/depositos/preprocessing/limpieza.py`](../../src/depositos/preprocessing/limpieza.py) | Módulo reutilizable con `preprocesar`, `dividir`, `validar_preprocesado` y `ejecutar` |
| [`scripts/preprocessing/main.py`](../../scripts/preprocessing/main.py) | Punto de entrada: limpia, divide y guarda los datos procesados |
| [`src/depositos/visualization/eda.py`](../../src/depositos/visualization/eda.py) | Tablas y figuras del análisis exploratorio |
| [`scripts/eda/main.py`](../../scripts/eda/main.py) | Punto de entrada: calcula el resumen y guarda las figuras |

**Ejecución,** desde la raíz del repositorio:

```bash
pip install -e .
python scripts/data_acquisition/main.py
python scripts/preprocessing/main.py
python scripts/eda/main.py
```

Los tres pasos van en ese orden: cada uno usa lo que deja el anterior.

**Uso desde Python:**

```python
from depositos.database import cargar_datos

datos = cargar_datos()   # descarga si hace falta y devuelve un DataFrame
```

**Salida verificada** el 26 de noviembre de 2026:

```text
Archivo: data/raw/bank-additional-full.csv
Filas: 41,188 · Columnas: 21
Duplicados exactos: 12
Clientes que aceptan el depósito: 11.27%
```

## Referencias a rutas o bases de datos origen y destino

### Rutas de origen de datos

- **Ubicación:** `https://archive.ics.uci.edu/static/public/222/bank+marketing.zip`.
- **Estructura del origen:** un archivo ZIP que contiene otro ZIP, `bank-additional.zip`. Dentro de este está `bank-additional/bank-additional-full.csv`.
- **Formato del CSV:** separador punto y coma, texto entre comillas dobles, punto como separador decimal, una fila de encabezado y 21 columnas.
- **Transformación y limpieza:** se hacen en el preprocesamiento, descrito más abajo. La carga no cambia ningún valor; solo:
  - extrae el CSV de los dos niveles de ZIP;
  - asigna el tipo de cada columna: enteros, decimales y categorías;
  - valida la estructura, como se describe abajo.

**Validaciones que hace `validar_datos`.** Si alguna falla, la carga se detiene con un error:

| Validación | Valor esperado |
|---|---|
| Nombres y orden de las columnas | Las 21 columnas del diccionario |
| Número de filas | 41.188 |
| Valores de la variable objetivo | Solo `yes` y `no` |
| Valores nulos | Ninguno; el origen codifica los faltantes como `unknown` |

### Base de datos de destino

- **Destino:** sistema de archivos local, carpeta `data/raw/`. No se usa un motor de base de datos en esta fase.
- **Estructura del destino:**

| Archivo | Contenido |
|---|---|
| `data/raw/bank-additional-full.csv` | Copia exacta del CSV original, 5.834.924 bytes |
| `data/raw/manifiesto.json` | Origen, fecha de descarga, tamaño y huella SHA-256 del CSV |

- **Huella SHA-256 del CSV:** `74adfc578bf77a7ff4bb1ba4a9f8709d9e3c6907342959c2c8416847e0afb4d8`.
- **Procedimiento de carga:** `descargar_datos` escribe el CSV y el manifiesto; si el CSV ya existe no lo descarga de nuevo, salvo que se use la opción `--forzar`. `cargar_datos` lo lee y lo entrega como `DataFrame` de pandas ya validado.
- **Versionado:** la carpeta `data/` está excluida de Git. Los datos crudos se reconstruyen con el script y se comprueban con la huella; los procesados se regeneran de forma determinista a partir de ellos. En la fase de modelamiento se incorporará DVC para versionar datos y modelos juntos.

## Datos procesados

El preprocesamiento convierte los datos crudos en una tabla lista para explorar y modelar. No codifica ni escala: esas transformaciones dependen del modelo y se ajustarán solo con el entrenamiento, dentro del flujo de modelamiento.

### Procedimiento de transformación y limpieza

| Paso | Qué hace | Por qué |
|---|---|---|
| 1 | Guarda la posición original de cada fila en `orden` | El archivo viene ordenado por fecha; `orden` sirve como aproximación del tiempo |
| 2 | Elimina las 12 filas duplicadas exactas | No aportan información y sesgarían levemente los conteos |
| 3 | Separa `pdays` en `contacto_previo` y `dias_desde_contacto` | El valor 999 es un código de «nunca contactado», no una cantidad de días |
| 4 | Elimina `duration` | Solo se conoce al terminar la llamada: es una fuga de información |
| 5 | Convierte `y` a 1 para `yes` y 0 para `no` | Formato que esperan los modelos y las métricas |
| 6 | Da orden a las categorías de `month`, `day_of_week` y `education` | Conserva su secuencia natural en tablas y figuras |
| 7 | Divide en entrenamiento y prueba, 80 % y 20 %, de forma estratificada y con semilla 42 | Deja fija la prueba desde ahora, para que ninguna decisión posterior la use |

### Manejo de valores faltantes

Los datos tienen faltantes en dos formas, y cada una se maneja de manera distinta. La función `resumir_faltantes` los cuenta y deja el resultado en `resumen_preprocesamiento.json`.

| Forma del faltante | Dónde aparece | Qué se hace | Por qué |
|---|---|---|---|
| Texto `unknown` | `default`, `education`, `housing`, `loan`, `job` y `marital` | **Se conserva** como una categoría más | Que el banco no conozca el dato es informativo: en `default`, quienes figuran como `unknown` aceptan el 5,15 % frente al 12,88 % del resto. Imputar con la moda borraría esa señal |
| Código 999 | `pdays` | **Se convierte** en un indicador, `contacto_previo`, y en una cantidad que queda vacía cuando no aplica, `dias_desde_contacto` | 999 no es una cantidad de días; dejarlo como número engañaría a cualquier modelo |
| Celda vacía | `dias_desde_contacto`, en el 96,32 % de las filas | **Se deja vacía** en los datos procesados | Su imputación depende del modelo y debe ajustarse solo con el entrenamiento, así que se hace en la fase de modelamiento |

### Pruebas automáticas

El archivo [`tests/test_preprocesamiento.py`](../../tests/test_preprocesamiento.py) comprueba el preprocesamiento sobre una tabla pequeña, sin descargar datos: eliminación de duplicados, separación de `pdays`, eliminación de `duration`, objetivo binario, categorías ordenadas, conteo de faltantes y partición disjunta, estratificada y reproducible. Se ejecutan con:

```bash
pip install -e ".[dev]"
pytest
```

### Validaciones del preprocesamiento

`validar_preprocesado` detiene el proceso con un error si alguna falla:

| Validación | Valor esperado |
|---|---|
| Columnas eliminadas | `pdays` y `duration` no están |
| Valores del objetivo | Solo 0 y 1 |
| Valores vacíos | Únicamente en `dias_desde_contacto` |
| Coherencia | `dias_desde_contacto` está vacío exactamente cuando `contacto_previo` vale 0 |
| Columna `orden` | Sin valores repetidos |

### Destino de los datos procesados

| Archivo | Contenido | Filas | Columnas |
|---|---|---:|---:|
| `data/processed/depositos.parquet` | Datos limpios completos | 41.176 | 22 |
| `data/processed/train.parquet` | Entrenamiento | 32.940 | 22 |
| `data/processed/test.parquet` | Prueba | 8.236 | 22 |
| `data/processed/resumen_preprocesamiento.json` | Conteos del proceso y de la partición | — | — |
| `data/processed/resumen_eda.json` | Tablas del análisis exploratorio | — | — |
| `docs/data/figuras/` | Las 7 figuras del reporte de datos; sí se versionan en Git | — | — |

Se usa el formato Parquet porque conserva los tipos de cada columna, incluidas las categorías ordenadas, y ocupa menos que un CSV.

### Estructura de los datos procesados

| Cambio frente a los datos crudos | Columnas |
|---|---|
| Nuevas | `orden`, `contacto_previo`, `dias_desde_contacto` |
| Eliminadas | `pdays`, `duration` |
| Con otro tipo | `y`, de texto a entero; `month`, `day_of_week` y `education`, a categoría ordenada |
| Sin cambios | Las 16 restantes |

**Salida verificada** el 3 de diciembre de 2026:

```text
Filas crudas: 41,188
Duplicados eliminados: 12
Filas limpias: 41,176 · Columnas: 22
Columnas eliminadas: pdays, duration
Columnas nuevas: orden, contacto_previo, dias_desde_contacto
Tasa de aceptación: 11.27%
Faltantes conservados, por columna:
  job                     330 filas · 0.80 %
  marital                  80 filas · 0.19 %
  education             1,730 filas · 4.20 %
  default               8,596 filas · 20.88 %
  housing                 990 filas · 2.40 %
  loan                    990 filas · 2.40 %
  dias_desde_contacto  39,661 filas · 96.32 %
Entrenamiento: 32,940 filas, 11.27% de aceptación
Prueba: 8,236 filas, 11.27% de aceptación
```

Los conteos de `unknown` de esta salida se calculan sobre las 41.176 filas limpias; los del reporte de datos, sobre las 41.188 originales. Por eso difieren en una o dos filas.
