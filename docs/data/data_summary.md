# Reporte de datos

Este documento contiene los resultados del análisis exploratorio de datos del proyecto **Predicción de aceptación de depósitos a término**.

| | |
|---|---|
| **Datos analizados** | `data/processed/depositos.parquet`, generado por [`scripts/preprocessing/main.py`](../../scripts/preprocessing/main.py). La tabla de calidad y la figura de la duración se calculan sobre los datos crudos, por eso algunos conteos difieren en unas pocas filas de los procesados |
| **Código del análisis** | [`src/depositos/visualization/eda.py`](../../src/depositos/visualization/eda.py), ejecutado con [`scripts/eda/main.py`](../../scripts/eda/main.py) |
| **Notebook de la fase** | [`notebooks/Fase_2_Preprocesamiento_y_analisis_exploratorio.ipynb`](../../notebooks/Fase_2_Preprocesamiento_y_analisis_exploratorio.ipynb) |
| **Fecha de ejecución** | 3 de diciembre de 2026 |

Todas las cifras y figuras de este reporte las produce el código del repositorio. Para regenerarlas:

```bash
python scripts/data_acquisition/main.py
python scripts/preprocessing/main.py
python scripts/eda/main.py
```

## Resumen general de los datos

| Característica | Valor |
|---|---|
| Observaciones en el archivo original | 41.188 contactos |
| Observaciones después de la limpieza | **41.176** |
| Variables después de la limpieza | 22: 20 de entrada, el objetivo `y` y la columna auxiliar `orden` |
| Variables numéricas de entrada | 10 |
| Variables categóricas de entrada | 10 |
| Celdas vacías en el origen | 0 |
| Periodo | Mayo de 2008 a noviembre de 2010 |
| Unidad de análisis | Un contacto telefónico con un cliente |

**Tipos de variables de entrada**

| Grupo | Variables | Tipo |
|---|---|---|
| Cliente | `age` | Numérica |
| Cliente | `job`, `marital`, `education`, `default`, `housing`, `loan` | Categórica |
| Último contacto | `contact`, `month`, `day_of_week` | Categórica |
| Historial | `campaign`, `previous`, `contacto_previo`, `dias_desde_contacto` | Numérica |
| Historial | `poutcome` | Categórica |
| Contexto económico | `emp.var.rate`, `cons.price.idx`, `cons.conf.idx`, `euribor3m`, `nr.employed` | Numérica |

**Partición.** Los datos limpios se dividen de forma estratificada, con semilla 42:

| Conjunto | Filas | Tasa de aceptación |
|---|---:|---:|
| Entrenamiento, 80 % | 32.940 | 11,27 % |
| Prueba, 20 % | 8.236 | 11,27 % |

El análisis descriptivo usa todos los datos limpios. El ranking de variables se calcula **solo con el entrenamiento**, para que la prueba no influya en ninguna decisión de modelamiento.

## Resumen de calidad de los datos

| Problema | Magnitud | Acción tomada |
|---|---|---|
| Celdas vacías | 0 | Ninguna |
| Faltantes codificados como `unknown` | 6 variables; ver tabla | Se conservan como categoría propia |
| Filas duplicadas exactas | 12, el 0,03 % | **Se eliminan** |
| Código 999 en `pdays` | 39.673 filas, el 96,32 % | **Se separa** en `contacto_previo` y `dias_desde_contacto` |
| Fuga de información en `duration` | Toda la columna | **Se elimina** de los datos procesados |
| Valores extremos en `campaign` | 2.406 filas sobre el límite de 6 contactos; máximo 56 | Se conservan; se evaluará un tope en modelamiento |
| Valores extremos en `age` | 469 filas sobre 69,5 años; máximo 98 | Se conservan: son clientes reales y aceptan más |
| Llamadas de duración 0 | 4 | Sin efecto: `duration` se elimina |
| Errores de tipo o de rango | Ninguno | La carga valida tipos, columnas y valores del objetivo |
| Perfiles de entrada repetidos | 1.704 perfiles compartidos por 3.713 filas | Se conservan: son llamadas distintas. Se documenta su efecto; ver abajo |

**Faltantes codificados como `unknown`**

| Variable | Filas | Porcentaje | Tasa de aceptación de `unknown` |
|---|---:|---:|---:|
| `default` | 8.597 | 20,87 % | 5,15 % |
| `education` | 1.731 | 4,20 % | 14,51 % |
| `housing` | 990 | 2,40 % | 10,81 % |
| `loan` | 990 | 2,40 % | 10,81 % |
| `job` | 330 | 0,80 % | 11,21 % |
| `marital` | 80 | 0,19 % | 15,00 % |

**Por qué no se imputan.** En `default`, quienes figuran como `unknown` aceptan el 5,15 % de las veces, frente al 12,88 % de quienes figuran como `no`. El hecho de que el banco no conozca el dato es en sí una señal, así que reemplazarlo por la moda la borraría.

**Por qué se elimina `duration`.** La mediana de la llamada es de 163,5 segundos cuando el cliente rechaza y de 449 cuando acepta. La diferencia es enorme, pero la duración es consecuencia del interés del cliente y solo se conoce al colgar. No sirve para decidir a quién llamar.

![Duración de la llamada según el resultado](figuras/07_duracion.png)

**Figura 1.** Duración de la llamada según el resultado. La diferencia es enorme, y por eso la variable se excluye: solo se conoce al colgar.

**Perfiles de entrada repetidos.** Al quitar `duration`, dos llamadas a clientes con las mismas características en el mismo periodo quedan idénticas para el modelo. No son duplicados que deban borrarse, porque son contactos distintos, pero tienen dos consecuencias que se miden con la función `perfiles_repetidos`:

| Medida | Valor | Consecuencia |
|---|---:|---|
| Perfiles de entrada distintos | 39.167 de 41.176 filas | La mayoría de los contactos son únicos |
| Perfiles con resultados contradictorios | 237 perfiles, 540 filas | El mismo perfil a veces acepta y a veces no: ningún modelo puede acertar todas esas filas |
| Filas de prueba cuyo perfil también está en entrenamiento | 626, el 7,60 % | Un modelo que memoriza puede verse favorecido en esas filas |

Para la fase de modelamiento esto implica reportar la métrica también sobre las filas de prueba con perfil no visto, y evaluar además una partición temporal. Las dos cosas se hicieron en el [reporte del modelo final](../modeling/model_report.md). La partición aleatoria quedó como protocolo principal, por comparabilidad con la línea base, y la temporal como la prueba exigente que mide el envejecimiento.

## Variable objetivo

`y` indica si el cliente aceptó el depósito a término. En los datos procesados vale 1 para sí y 0 para no.

| Valor | Contactos | Porcentaje |
|---|---:|---:|
| 0 · No acepta | 36.537 | 88,73 % |
| 1 · Acepta | 4.639 | 11,27 % |

![Distribución de la variable objetivo](figuras/01_objetivo.png)

**Figura 2.** Distribución de la variable objetivo. Once de cada cien contactos terminan en depósito.

- **El problema está desbalanceado:** hay casi 8 rechazos por cada aceptación.
- **La exactitud no sirve como métrica:** responder siempre «no acepta» acertaría el 88,73 % de las veces.
- **La tasa no es estable en el tiempo.** El archivo viene ordenado por fecha. Dividido en cinco tramos iguales:

| Tramo del archivo | Tasa de aceptación | Euribor medio |
|---|---:|---:|
| 1, el más antiguo | 3,14 % | 4,86 |
| 2 | 5,43 % | 4,95 |
| 3 | 5,85 % | 4,90 |
| 4 | 11,07 % | 2,36 |
| 5, el más reciente | 30,83 % | 1,03 |

![Tasa de aceptación y Euribor a lo largo del archivo](figuras/06_tiempo.png)

**Figura 3.** Tasa de aceptación y Euribor a lo largo del archivo, que sigue el orden de las fechas.

La tasa se multiplica por diez entre el primer tramo y el último, a la vez que cae la tasa de interés. Es el hallazgo más importante de la fase: el comportamiento cambió con el contexto económico, y un modelo entrenado con datos antiguos puede degradarse. Motiva evaluar una partición temporal y el monitoreo de *drift* de la última fase.

## Variables individuales

### Variables numéricas

| Variable | Mínimo | Mediana | Media | Máximo | Media si no acepta | Media si acepta |
|---|---:|---:|---:|---:|---:|---:|
| `age` | 17 | 38 | 40,02 | 98 | 39,91 | 40,91 |
| `campaign` | 1 | 2 | 2,57 | 56 | 2,63 | 2,05 |
| `previous` | 0 | 0 | 0,17 | 7 | 0,13 | 0,49 |
| `emp.var.rate` | −3,4 | 1,1 | 0,08 | 1,4 | 0,25 | −1,23 |
| `cons.price.idx` | 92,20 | 93,75 | 93,58 | 94,77 | 93,60 | 93,35 |
| `cons.conf.idx` | −50,8 | −41,8 | −40,50 | −26,9 | −40,59 | −39,79 |
| `euribor3m` | 0,63 | 4,86 | 3,62 | 5,05 | 3,81 | 2,12 |
| `nr.employed` | 4.963,6 | 5.191,0 | 5.167,0 | 5.228,1 | 5.176,2 | 5.095,1 |

![Variables numéricas según el resultado](figuras/02_numericas.png)

**Figura 4.** Variables numéricas según el resultado del contacto.

- **`age`:** la media casi no cambia, pero los extremos sí. Los menores de 26 años aceptan el 20,96 % de las veces y los de 60 o más, el 39,60 %. La relación tiene forma de U, así que un modelo lineal necesitará tramos de edad.
- **`campaign`:** insistir no ayuda. En el primer contacto acepta el 13,04 %; con más de 10 contactos, el 3,11 %.
- **`previous`:** quien ya fue contactado en campañas anteriores acepta más.
- **Indicadores económicos:** toman pocos valores distintos, porque son iguales para todos los contactos del mismo periodo. Describen el momento, no al cliente.

**Variables creadas en el preprocesamiento**

| Variable | Descripción | Valores |
|---|---|---|
| `contacto_previo` | 1 si el cliente fue contactado en una campaña anterior | 1.515 filas con 1, el 3,68 % |
| `dias_desde_contacto` | Días desde ese contacto; vacío si no lo hubo | 0 a 27; mediana 6 |
| `orden` | Posición de la fila en el archivo original | 0 a 41.187. **No es una entrada del modelo** |

Quienes tienen `contacto_previo` igual a 1 aceptan el **63,83 %** de las veces, frente al 9,26 % del resto.

### Variables categóricas

![Tasa de aceptación por categoría](figuras/03_categoricas.png)

**Figura 5.** Tasa de aceptación por categoría. La línea punteada es la tasa general.

| Variable | Categorías con mayor tasa | Categorías con menor tasa | Lectura |
|---|---|---|---|
| `poutcome` | `success`, 65,11 % | `nonexistent`, 8,83 % | Quien aceptó antes vuelve a aceptar |
| `month` | `mar`, 50,55 %; `dec`, 48,90 %; `sep`, 44,91 % | `may`, 6,44 % | Los meses de alta tasa tienen pocos contactos y son del periodo reciente |
| `contact` | `cellular`, 14,74 % | `telephone`, 5,23 % | El celular casi triplica al fijo |
| `job` | `student`, 31,43 %; `retired`, 25,26 % | `blue-collar`, 6,90 % | Coincide con el efecto de la edad |
| `default` | `no`, 12,88 % | `unknown`, 5,15 % | Solo hay 3 casos `yes` |
| `education` | `university.degree`, 13,72 % | `basic.9y`, 7,82 % | Diferencias moderadas; `illiterate` tiene solo 18 casos |
| `marital` | `single`, 14,01 % | `married`, 10,16 % | Diferencia pequeña |
| `day_of_week` | `thu`, 12,11 % | `mon`, 9,95 % | Casi plana |
| `housing` | `yes`, 11,62 % | `no`, 10,88 % | Sin diferencia apreciable |
| `loan` | `no`, 11,34 % | `yes`, 10,93 % | Sin diferencia apreciable |

### Transformaciones propuestas para el modelamiento

| Variable | Transformación |
|---|---|
| Categóricas | Codificación *one-hot*, ajustada solo con el entrenamiento |
| `age` | Tramos de edad o un término cuadrático, por su relación en forma de U |
| `campaign` | Tope en un percentil alto o logaritmo, por su cola larga |
| `dias_desde_contacto` | Imputación con un valor fuera de rango; `contacto_previo` ya marca la ausencia |
| Indicadores económicos | Escalado; evaluar conservar solo uno o dos por su redundancia |
| `default` | Agrupar `yes` con `unknown` o dejar solo el indicador de dato conocido |
| Categorías con pocos casos, como `illiterate` | Agruparlas con la categoría más cercana |

## Ranking de variables

Se usa la **información mutua** entre cada variable y el objetivo, calculada con las 32.940 filas de entrenamiento. Mide cualquier tipo de dependencia, no solo la lineal, y sirve por igual para numéricas y categóricas.

![Ranking de variables por información mutua](figuras/05_ranking.png)

**Figura 6.** Variables ordenadas por su información mutua con el objetivo, calculada solo con el conjunto de entrenamiento.

| Posición | Variable | Información mutua | Grupo |
|---:|---|---:|---|
| 1 | `euribor3m` | 0,075 | Contexto económico |
| 2 | `cons.price.idx` | 0,068 | Contexto económico |
| 3 | `cons.conf.idx` | 0,068 | Contexto económico |
| 4 | `nr.employed` | 0,061 | Contexto económico |
| 5 | `emp.var.rate` | 0,056 | Contexto económico |
| 6 | `dias_desde_contacto` | 0,036 | Historial |
| 7 | `contacto_previo` | 0,032 | Historial |
| 8 | `poutcome` | 0,031 | Historial |
| 9 | `month` | 0,026 | Último contacto |
| 10 | `previous` | 0,019 | Historial |
| 11 | `age` | 0,013 | Cliente |
| 12 | `contact` | 0,012 | Último contacto |
| 13 | `job` | 0,010 | Cliente |
| 14 | `default` | 0,005 | Cliente |
| 15 | `campaign` | 0,003 | Historial |
| 16 | `education` | 0,002 | Cliente |
| 17 | `marital` | 0,001 | Cliente |
| 18 a 20 | `day_of_week`, `housing`, `loan` | 0,000 | Sin aporte medible |

**Estabilidad del ranking.** La información mutua se estima con un componente aleatorio. Repetido con cuatro semillas, el valor de `euribor3m` varía entre 0,070 y 0,075, pero las ocho primeras variables y las tres últimas son siempre las mismas. La tabla usa la semilla 0.

**Lectura**

- **El contexto económico domina.** Las cinco primeras posiciones son indicadores del periodo, no del cliente.
- **Después viene el historial:** haber sido contactado antes y, sobre todo, haber aceptado antes.
- **Los datos demográficos aportan poco** por sí solos: edad y ocupación, y casi nada el resto.
- **Tres variables no aportan:** `day_of_week`, `housing` y `loan` son candidatas a salir del modelo.

**Advertencia.** Que los indicadores económicos encabecen el ranking es una ventaja a medias. Como identifican el periodo, el modelo puede aprender «en esta época se aceptaba más» en lugar de «este tipo de cliente acepta más». Eso funciona mientras el contexto no cambie. Por eso en la fase de modelamiento se comparará un modelo con indicadores económicos frente a uno sin ellos, y una partición aleatoria frente a una temporal.

## Relación entre variables explicativas y variable objetivo

![Matriz de correlación](figuras/04_correlacion.png)

**Figura 7.** Correlación de Pearson entre las variables numéricas y el objetivo.

**Correlación con el objetivo**

| Variable | Correlación de Pearson con `y` |
|---|---:|
| `nr.employed` | −0,35 |
| `contacto_previo` | 0,32 |
| `euribor3m` | −0,31 |
| `emp.var.rate` | −0,30 |
| `previous` | 0,23 |
| `cons.price.idx` | −0,14 |
| `campaign` | −0,07 |
| `cons.conf.idx` | 0,05 |
| `age` | 0,03 |

- **Ninguna variable por sí sola llega a 0,36** en valor absoluto: la señal está repartida y es moderada.
- **`age` parece irrelevante por su correlación de 0,03,** pero el análisis por tramos muestra que no lo es. La correlación lineal no detecta una relación en forma de U; la información mutua sí la ubica en la posición 11.

**Redundancia entre variables explicativas**

| Par de variables | Correlación |
|---|---:|
| `euribor3m` y `emp.var.rate` | 0,97 |
| `euribor3m` y `nr.employed` | 0,95 |
| `emp.var.rate` y `nr.employed` | 0,91 |
| `emp.var.rate` y `cons.price.idx` | 0,78 |
| `contacto_previo` y `previous` | 0,59 |

Tres de los cinco indicadores económicos son casi la misma variable. En un modelo lineal, esa colinealidad vuelve inestables los coeficientes. La Fase 3 lo atacó por tres caminos, componentes principales, selección por información mutua y selección embebida con penalización L1, y los resultados están en el [reporte de la línea base](../modeling/baseline_models.md).

## Conclusiones para la fase de modelamiento

| Hallazgo | Decisión |
|---|---|
| Clases desbalanceadas, 11,27 % de aceptación | Partición estratificada; métricas de ordenamiento y de ganancia |
| `duration` es una fuga de información | Eliminada en el preprocesamiento |
| La tasa de aceptación cambia mucho con el tiempo | Comparar partición aleatoria y temporal; preparar monitoreo de *drift* |
| Los indicadores económicos dominan el ranking y son redundantes | Comparar modelos con y sin ellos; reducirlos o regularizar |
| El historial de campañas es la mejor señal propia del cliente | Conservar `contacto_previo`, `dias_desde_contacto`, `poutcome` y `previous` |
| `unknown` tiene valor predictivo en `default` | Conservarlo como categoría |
| `age` y `campaign` tienen relaciones no lineales | Tramos, topes o modelos basados en árboles |
| `day_of_week`, `housing` y `loan` no aportan | Candidatas a eliminarse |
| El 7,60 % de la prueba repite perfiles del entrenamiento y 540 filas tienen resultados contradictorios | Reportar la métrica también sobre perfiles no vistos; el desempeño tiene un techo |
