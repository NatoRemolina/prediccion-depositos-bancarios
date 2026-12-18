# Reporte de la línea base

Este documento contiene los resultados de la línea base del proyecto **Predicción de aceptación de depósitos a término**: el modelo de referencia, el modelo base y su comparación con los demás modelos y con las técnicas de selección y extracción de características.

| | |
|---|---|
| **Datos** | `data/processed/train.parquet`: 32.940 contactos, 11,27 % de aceptación |
| **Protocolo** | Validación cruzada estratificada de 5 pliegues sobre el entrenamiento. El conjunto de prueba no se usa en este reporte |
| **Índice de la fase** | [README de modelamiento](README.md), con la relación entre entregables y rúbrica |
| **Código** | [`caracteristicas.py`](../../src/depositos/preprocessing/caracteristicas.py) · [`modelos.py`](../../src/depositos/models/modelos.py) · [`experimentos.py`](../../src/depositos/training/experimentos.py) · [`metricas.py`](../../src/depositos/evaluation/metricas.py) |
| **Ejecución** | `python scripts/training/main.py` |
| **Resultados completos** | [`resultados_entrenamiento.json`](resultados_entrenamiento.json) |
| **Fecha** | 10 de diciembre de 2026 |

## Descripción del modelo

Se definen dos puntos de comparación, y contra ellos se miden todos los demás modelos.

| Modelo | Qué es | Para qué sirve |
|---|---|---|
| **Referencia sin modelo** | Asigna a todos los clientes la misma probabilidad: la tasa de aceptación del entrenamiento | Es el piso. Equivale a llamar en cualquier orden, que es lo que ocurre hoy sin modelo |
| **Modelo base: regresión logística** | Modelo lineal con regularización L2 sobre el conjunto completo de características | Es el primer modelo real. Es simple, rápido e interpretable, y fija la vara que un modelo más complejo debe superar para justificarse |

Para que la comparación sea justa, todos los modelos reciben los mismos datos, las mismas particiones y el mismo flujo de extracción de características.

### Extracción de características

Las transformaciones forman parte de un flujo de scikit-learn que se ajusta dentro de cada pliegue. Nada de lo que se aprende de los datos, como topes, escalas, categorías o componentes, ve la parte de validación.

| Paso | Técnica | Justificación |
|---|---|---|
| Ingeniería de variables | `contactos_campana`: el número de contactos con tope en su percentil 99, que resultó ser 14 | El análisis exploratorio mostró una cola larga, hasta 56 contactos, que distorsiona a un modelo lineal |
| Ingeniería de variables | `edad_joven` y `edad_mayor`: indicadores de 25 años o menos y de 60 o más | La aceptación tiene forma de U según la edad: 20,96 % en jóvenes y 39,60 % en mayores, frente a menos del 12 % en el centro. Un modelo lineal no la capta con la edad sola |
| Imputación | `dias_desde_contacto` vacío se reemplaza por −1 | Está vacío por construcción cuando no hubo contacto previo; `contacto_previo` ya marca esa ausencia |
| Escalado | Media 0 y desviación 1 en las numéricas | Pone las variables en la misma escala, necesario para la regularización del modelo lineal |
| Codificación | *One-hot* de las 10 categóricas, agrupando las categorías con menos de 50 casos | Evita columnas apoyadas en muy pocos ejemplos, como `illiterate` con 18 casos o `default = yes` con 3 |

## Variables de entrada

El conjunto completo tiene **65 características**, obtenidas de las 20 variables de entrada del diccionario de datos.

| Grupo | Variables de origen | Características |
|---|---|---:|
| Numéricas | `age`, `contactos_campana`, `previous`, `contacto_previo`, `dias_desde_contacto` | 5 |
| Indicadores creados | `edad_joven`, `edad_mayor` | 2 |
| Categóricas codificadas | `job`, `marital`, `education`, `default`, `housing`, `loan`, `contact`, `month`, `day_of_week`, `poutcome` | 53 |
| Contexto económico | `emp.var.rate`, `cons.price.idx`, `cons.conf.idx`, `euribor3m`, `nr.employed` | 5 |

**No son entradas:** `duration`, eliminada en el preprocesamiento por ser una fuga de información, y `orden`, que solo sirve para la prueba temporal.

## Variable objetivo

`y`: vale 1 si el cliente aceptó el depósito a término y 0 si no. En el entrenamiento hay 3.711 aceptaciones entre 32.940 contactos, el 11,27 %.

## Evaluación del modelo

### Métricas de evaluación

El modelo se usa para **ordenar** a los clientes y llamar primero a los de mayor puntaje. Por eso se mide la calidad del ordenamiento y no la exactitud: con un 11 % de aceptaciones, responder siempre «no acepta» acertaría el 88,73 % de las veces sin servir para nada.

| Métrica | Qué mide | Valor al azar | Papel |
|---|---|---:|---|
| **Captura al 20 %** | De todos los clientes que aceptarían, qué proporción queda dentro del 20 % mejor puntuado | 0,20 | **Métrica de selección.** Es el criterio de éxito del marco de proyecto: meta de 0,50 |
| **Lift al 20 %** | Cuántas veces mejora esa lista frente a llamar al azar | 1,00 | Criterio de éxito: meta de 2,5 |
| **ROC AUC** | Probabilidad de que una aceptación reciba más puntaje que un rechazo | 0,50 | Criterio de éxito: meta de 0,75 |
| **Precisión media** | Área bajo la curva de precisión y exhaustividad | 0,11 | Resume el ordenamiento en todos los umbrales; se usa en el ajuste de hiperparámetros |
| **Brier** | Error cuadrático de las probabilidades; menor es mejor | 0,10 | Indica si las probabilidades son creíbles |

Cada valor es la media de los 5 pliegues, acompañada de su desviación.

### Resultados de evaluación

**Comparación de modelos, con el conjunto completo de características**

| Modelo | Captura al 20 % | Lift | ROC AUC | Precisión media | Brier | Ajuste, en segundos |
|---|---:|---:|---:|---:|---:|---:|
| Referencia sin modelo | 0,189 ± 0,006 | 0,95 | 0,500 ± 0,000 | 0,113 | 0,1000 | 0,04 |
| **Regresión logística, modelo base** | **0,622 ± 0,017** | **3,11** | **0,790 ± 0,008** | **0,450** | **0,0787** | 0,07 |
| Bosque aleatorio | 0,635 ± 0,014 | 3,18 | 0,797 ± 0,010 | 0,467 | 0,0772 | 0,35 |
| Potenciación de gradiente | 0,645 ± 0,014 | 3,22 | 0,801 ± 0,008 | 0,465 | 0,0771 | 0,40 |

![Línea base en validación cruzada](figuras/01_linea_base.png)

**Figura 1.** Captura y ROC AUC de cada modelo en validación cruzada de cinco pliegues. La línea punteada marca la meta del marco de proyecto.

**Comparación de técnicas de selección y extracción de características**

Se evalúan cinco conjuntos con dos modelos de naturaleza distinta, uno lineal y uno de árboles, porque una técnica puede ayudar a uno y no al otro.

| Conjunto | Técnica | Justificación | Características |
|---|---|---|---:|
| Completo | Ingeniería, codificación y escalado | Punto de partida | 65 |
| PCA en económicos | **Extracción:** los 5 indicadores económicos se resumen en 2 componentes principales | Tres de ellos tienen correlaciones entre 0,91 y 0,97. Dos componentes conservan el 89 % de su varianza | 62 |
| Filtro por información mutua | **Selección por filtro:** las 20 características con mayor información mutua con el objetivo | Mide cualquier dependencia, no solo la lineal, y no depende del modelo | 20 |
| Selección embebida L1 | **Selección embebida:** las características que sobreviven a un `LinearSVC` con penalización L1, ajustado con `C` de 0,003 y clases reequilibradas | La penalización lleva a cero los coeficientes redundantes; selecciona teniendo en cuenta las demás variables | 19 en promedio |
| Sin económicos | **Selección por conocimiento del problema:** se excluyen los 5 indicadores económicos | Identifican el periodo más que al cliente; interesa saber cuánto depende el modelo de ellos | 60 |

| Conjunto | Regresión logística: captura | Regresión logística: ROC AUC | Potenciación: captura | Potenciación: ROC AUC |
|---|---:|---:|---:|---:|
| Completo | 0,622 ± 0,017 | 0,790 | **0,645 ± 0,014** | 0,801 |
| PCA en económicos | 0,610 ± 0,020 | 0,786 | 0,642 ± 0,012 | **0,802** |
| Filtro por información mutua | 0,617 ± 0,019 | 0,787 | 0,638 ± 0,018 | 0,801 |
| Selección embebida L1 | 0,616 ± 0,021 | 0,788 | 0,628 ± 0,015 | 0,795 |
| Sin económicos | 0,559 ± 0,009 | 0,762 | 0,577 ± 0,010 | 0,776 |

![Técnicas de características en validación cruzada](figuras/02_tecnicas.png)

**Figura 2.** Captura de cada combinación de modelo y técnica de características.

**Qué características elige cada técnica de selección**

Ajustadas con todo el entrenamiento, las dos técnicas de selección conservan estas columnas. El número de la selección embebida cambia de un pliegue a otro, 19 en promedio, y con todo el entrenamiento conserva 24.

| Grupo | Elegidas por ambas técnicas | Solo por el filtro de información mutua | Solo por la selección embebida |
|---|---|---|---|
| Contexto económico | `emp.var.rate`, `cons.price.idx`, `cons.conf.idx`, `nr.employed` | `euribor3m` | — |
| Historial de campañas | `contacto_previo`, `previous` | `dias_desde_contacto`, `poutcome_nonexistent`, `poutcome_success` | `contactos_campana`, `poutcome_failure` |
| Último contacto | `contact_telephone`, `month_mar`, `month_may` | `contact_cellular`, `month_oct` | `month_jul`, `month_nov`, `day_of_week_mon`, `day_of_week_wed` |
| Cliente | `edad_mayor`, `marital_married`, `default_unknown` | `age`, `default_no` | `edad_joven`, `job_blue-collar`, `job_retired`, `marital_divorced`, `marital_single`, `housing_yes` |
| **Total** | **12** | **8** | **12** |

- **Las dos técnicas coinciden en 12 características,** que reúnen las señales más firmes: el contexto económico, el contacto previo, el medio de contacto y el indicador de edad mayor creado en la ingeniería de variables.
- **El filtro elige pares redundantes.** Conserva `contact_cellular` y `contact_telephone`, o `default_no` y `default_unknown`, que dicen casi lo mismo. Evalúa cada columna por separado y no nota la repetición.
- **La selección embebida no conserva esos pares:** deja solo `contact_telephone` y solo `default_unknown`, y reparte el cupo entre más variables del cliente. No es perfecta: mantiene las tres categorías de estado civil. También descarta `euribor3m`, porque su información ya está en los otros indicadores económicos, con los que tiene correlaciones de hasta 0,97.
- **Las dos variables creadas a mano resultan útiles:** `edad_mayor` es elegida por ambas técnicas, y `edad_joven` y `contactos_campana` por la embebida.

La lista completa de cada conjunto está en [`resultados_entrenamiento.json`](resultados_entrenamiento.json), en el campo `caracteristicas_por_conjunto`.

## Análisis de los resultados

**Fortalezas del modelo base**

- **Triplica a la referencia.** Con la regresión logística, el 20 % mejor puntuado contiene el 62,2 % de las aceptaciones, frente al 18,9 % de llamar sin orden. El lift es de 3,11.
- **Cumple los tres criterios de éxito** en validación cruzada: captura de 0,622 frente a la meta de 0,50, lift de 3,11 frente a 2,5 y ROC AUC de 0,790 frente a 0,75.
- **Es el más rápido y el más fácil de explicar.** Se ajusta en 0,06 segundos y cada coeficiente tiene lectura directa.

**Debilidades del modelo base**

- **Es el de menor desempeño entre los tres modelos reales,** aunque por poco: 0,622 frente a 0,645 del mejor.
- **Solo capta relaciones no lineales si se preparan a mano,** como se hizo con la edad.

**Sobre la comparación entre modelos**

- **Las diferencias son pequeñas.** La potenciación de gradiente supera al modelo base en 0,022 de captura, cuando la variación entre pliegues es de 0,014 a 0,017. Es una ventaja consistente en las cuatro métricas, pero no amplia.
- **Ningún modelo complejo cambia el orden de magnitud.** Los tres quedan entre 0,62 y 0,65 de captura. Esto concuerda con el análisis exploratorio, que encontró 540 contactos con perfiles de resultado contradictorio: hay un techo.

**Sobre las técnicas de características**

- **Reducir de 65 a 20 características casi no cuesta.** El filtro por información mutua pierde 0,005 de captura en el modelo lineal y 0,006 en el de árboles, dentro de la variación entre pliegues. Un modelo con la tercera parte de las columnas rinde prácticamente igual.
- **El PCA no ayuda a ordenar mejor.** Resuelve la redundancia entre indicadores, pero baja la captura del modelo lineal de 0,622 a 0,610. En el modelo de árboles logra la mejor precisión media, 0,471, y el mejor ROC AUC, 0,802, según [`resultados_entrenamiento.json`](resultados_entrenamiento.json), sin mejorar la captura.
- **La selección embebida es la que más reduce,** hasta 19 características, con una pérdida similar en el modelo lineal y algo mayor en el de árboles.
- **Quitar los indicadores económicos sí cuesta:** unos 0,065 de captura en ambos modelos. Es la mayor diferencia de toda la tabla y confirma que el contexto económico es la señal más fuerte. Aun sin ellos, ambos modelos cumplen los criterios de éxito.

## Conclusiones

- **La línea base queda fijada** en 0,622 de captura y 0,790 de ROC AUC, con la regresión logística sobre el conjunto completo.
- **La combinación elegida para el modelo final** es la potenciación de gradiente con el conjunto completo, por tener la mayor captura en validación cruzada: 0,645. La regla de elección se fijó antes de ver los resultados y está en `elegir_mejor`.
- **La ventaja sobre el modelo base es modesta,** de modo que la regresión logística sigue siendo una alternativa válida cuando se prefiera interpretabilidad.
- **Áreas de mejora:** la dependencia de los indicadores económicos es un riesgo si el contexto cambia. El [reporte del modelo final](model_report.md) lo mide con una prueba temporal.

## Referencias

- Moro, S., Cortez, P. y Rita, P. A data-driven approach to predict the success of bank telemarketing. *Decision Support Systems*, 62, 22-31, 2014.
- Moro, S., Rita, P. y Cortez, P. Bank Marketing. UCI Machine Learning Repository, 2014. <https://doi.org/10.24432/C5K306>
- Pedregosa, F. y otros. Scikit-learn: Machine Learning in Python. *Journal of Machine Learning Research*, 12, 2825-2830, 2011.
- Documentación de scikit-learn sobre selección de características: <https://scikit-learn.org/stable/modules/feature_selection.html>
- [Reporte de datos](../data/data_summary.md) del proyecto, de donde provienen las justificaciones de cada técnica.
