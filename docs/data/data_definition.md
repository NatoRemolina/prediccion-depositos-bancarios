# Definición de los datos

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

**Ejecución,** desde la raíz del repositorio:

```bash
pip install -e .
python scripts/data_acquisition/main.py
```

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
- **Transformación y limpieza en la carga:** ninguna sobre los valores. La carga solo:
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
- **Versionado:** la carpeta `data/` está excluida de Git. Los datos se reconstruyen con el script y se comprueban con la huella. Desde la fase de preprocesamiento se versionarán con DVC, y los datos transformados irán a `data/processed/`.
