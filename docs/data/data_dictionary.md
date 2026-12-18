# Diccionario de datos

## Base de datos 1: `bank-additional-full.csv`

Contactos telefónicos de campañas de mercadeo directo de un banco portugués, entre mayo de 2008 y noviembre de 2010. Cada fila es **un contacto con un cliente** dentro de una campaña para ofrecer un depósito a término.

| Característica | Valor |
|---|---|
| Filas | 41.188 |
| Columnas | 21: 20 de entrada y 1 objetivo |
| Valores nulos | Ninguno. Los faltantes están codificados como `unknown` |
| Filas duplicadas exactas | 12 |
| Fuente de todas las variables | UCI Machine Learning Repository, *Bank Marketing*, DOI 10.24432/C5K306 |

Los rangos y conteos de las tablas se calcularon sobre el archivo completo con el código de carga del repositorio.

### Datos del cliente

| Variable | Descripción | Tipo de dato | Rango/Valores posibles | Fuente de datos |
| --- | --- | --- | --- | --- |
| `age` | Edad del cliente, en años | Entero | 17 a 98; media 40,0 y mediana 38 | Registro del cliente en el banco |
| `job` | Tipo de ocupación | Categórica, 12 valores | `admin.`, `blue-collar`, `technician`, `services`, `management`, `retired`, `entrepreneur`, `self-employed`, `housemaid`, `unemployed`, `student`, `unknown` | Registro del cliente en el banco |
| `marital` | Estado civil. `divorced` incluye a personas viudas | Categórica, 4 valores | `married`, `single`, `divorced`, `unknown` | Registro del cliente en el banco |
| `education` | Nivel educativo más alto | Categórica, 8 valores | `illiterate`, `basic.4y`, `basic.6y`, `basic.9y`, `high.school`, `professional.course`, `university.degree`, `unknown` | Registro del cliente en el banco |
| `default` | Indica si el cliente tiene un crédito en mora | Categórica, 3 valores | `no`, `yes`, `unknown`. Solo 3 casos `yes` | Registro del cliente en el banco |
| `housing` | Indica si tiene crédito de vivienda | Categórica, 3 valores | `yes`, `no`, `unknown` | Registro del cliente en el banco |
| `loan` | Indica si tiene crédito de consumo | Categórica, 3 valores | `no`, `yes`, `unknown` | Registro del cliente en el banco |

### Datos del último contacto de la campaña actual

| Variable | Descripción | Tipo de dato | Rango/Valores posibles | Fuente de datos |
| --- | --- | --- | --- | --- |
| `contact` | Medio de contacto | Categórica, 2 valores | `cellular`, `telephone` | Sistema del centro de contacto |
| `month` | Mes del último contacto | Categórica, 10 valores | `mar` a `dec`. No hay contactos en enero ni febrero; mayo concentra 13.769 | Sistema del centro de contacto |
| `day_of_week` | Día hábil del último contacto | Categórica, 5 valores | `mon`, `tue`, `wed`, `thu`, `fri` | Sistema del centro de contacto |
| `duration` | Duración de la última llamada, en segundos | Entero | 0 a 4.918; media 258,3 y mediana 180 | Sistema del centro de contacto |

> **Advertencia sobre `duration`.** Solo se conoce cuando la llamada termina, y para entonces el resultado ya se sabe. Usarla como entrada es una fuga de información, así que se excluye del modelo predictivo y se deja solo para análisis descriptivo.

### Historial de campañas

| Variable | Descripción | Tipo de dato | Rango/Valores posibles | Fuente de datos |
| --- | --- | --- | --- | --- |
| `campaign` | Número de contactos hechos a este cliente en la campaña actual, incluido el último | Entero | 1 a 56; mediana 2 | Sistema del centro de contacto |
| `pdays` | Días transcurridos desde el último contacto de una campaña anterior | Entero | 0 a 27, o **999 si nunca fue contactado antes**. El valor 999 aparece en 39.673 filas | Sistema del centro de contacto |
| `previous` | Número de contactos hechos a este cliente antes de la campaña actual | Entero | 0 a 7; mediana 0 | Sistema del centro de contacto |
| `poutcome` | Resultado de la campaña anterior | Categórica, 3 valores | `nonexistent`, `failure`, `success` | Sistema del centro de contacto |

### Contexto social y económico

Indicadores nacionales de Portugal en la fecha del contacto. Son iguales para todos los contactos del mismo periodo.

| Variable | Descripción | Tipo de dato | Rango/Valores posibles | Fuente de datos |
| --- | --- | --- | --- | --- |
| `emp.var.rate` | Tasa de variación del empleo, indicador trimestral | Decimal | −3,4 a 1,4 | Banco de Portugal |
| `cons.price.idx` | Índice de precios al consumidor, indicador mensual | Decimal | 92,201 a 94,767 | Banco de Portugal |
| `cons.conf.idx` | Índice de confianza del consumidor, indicador mensual | Decimal | −50,8 a −26,9 | Banco de Portugal |
| `euribor3m` | Tasa Euribor a tres meses, indicador diario | Decimal | 0,634 a 5,045 | Banco de Portugal |
| `nr.employed` | Número de personas empleadas, en miles, indicador trimestral | Decimal | 4.963,6 a 5.228,1 | Banco de Portugal |

### Variable objetivo

| Variable | Descripción | Tipo de dato | Rango/Valores posibles | Fuente de datos |
| --- | --- | --- | --- | --- |
| `y` | Indica si el cliente aceptó el depósito a término | Categórica, 2 valores | `no`: 36.548 filas, 88,73 %. `yes`: 4.640 filas, 11,27 % | Sistema del centro de contacto |

### Valores faltantes

El origen no usa celdas vacías: escribe `unknown`.

| Variable | Filas con `unknown` | Porcentaje |
| --- | ---: | ---: |
| `default` | 8.597 | 20,87 % |
| `education` | 1.731 | 4,20 % |
| `housing` | 990 | 2,40 % |
| `loan` | 990 | 2,40 % |
| `job` | 330 | 0,80 % |
| `marital` | 80 | 0,19 % |

## Base de datos 2: `depositos.parquet`, datos procesados

Resultado del preprocesamiento descrito en la [definición de los datos](data_definition.md). Tiene 41.176 filas y 22 columnas. Conserva las variables de la base de datos 1, con estos cambios:

| Variable | Descripción | Tipo de dato | Rango/Valores posibles | Fuente de datos |
| --- | --- | --- | --- | --- |
| `orden` | Posición de la fila en el archivo original, que sigue el orden de las fechas. No es una entrada del modelo | Entero | 0 a 41.187, sin repetidos | Derivada en el preprocesamiento |
| `contacto_previo` | Indica si el cliente fue contactado en una campaña anterior | Entero | 0 o 1. Vale 1 en 1.515 filas, el 3,68 % | Derivada de `pdays` |
| `dias_desde_contacto` | Días desde el último contacto de una campaña anterior | Decimal | 0 a 27; vacío cuando `contacto_previo` vale 0 | Derivada de `pdays` |
| `y` | Indica si el cliente aceptó el depósito a término | Entero | 0: 36.537 filas. 1: 4.639 filas | Derivada de `y` |
| `month` | Mes del último contacto | Categórica ordenada | `mar` a `dec`, en orden de calendario | Base de datos 1 |
| `day_of_week` | Día hábil del último contacto | Categórica ordenada | `mon` a `fri` | Base de datos 1 |
| `education` | Nivel educativo más alto | Categórica ordenada | De `illiterate` a `university.degree`, con `unknown` al final | Base de datos 1 |

Las columnas `pdays` y `duration` de la base de datos 1 no están en los datos procesados. Los archivos `train.parquet` y `test.parquet` tienen la misma estructura, con 32.940 y 8.236 filas.

### Notas para las fases siguientes

Las cuatro quedaron resueltas. Al final de cada una se indica dónde.

- **`pdays` no es una cantidad continua:** el 999 es un código. Conviene separarlo en un indicador de contacto previo y en los días cuando existan. Resuelto en el preprocesamiento de la Fase 2, en [`limpieza.py`](../../src/depositos/preprocessing/limpieza.py).
- **`default` casi no tiene casos positivos:** con 3 valores `yes`, aporta sobre todo por su categoría `unknown`. La codificación de la Fase 3 agrupa las categorías con menos de 50 casos.
- **Los indicadores económicos están muy correlacionados entre sí** y cambian poco: describen el periodo más que al cliente. La Fase 3 lo trató de tres maneras, con componentes principales, con selección y excluyéndolos, en el [reporte de la línea base](../modeling/baseline_models.md).
- **Los datos están ordenados por fecha:** una partición aleatoria mezcla periodos. La partición temporal se evaluó en la Fase 3, en el [reporte del modelo final](../modeling/model_report.md), y motivó el monitoreo de la Fase 4.

