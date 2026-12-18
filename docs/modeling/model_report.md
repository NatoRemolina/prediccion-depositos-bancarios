# Reporte del modelo final

| | |
|---|---|
| **Modelo** | Potenciación de gradiente con el conjunto completo de características |
| **Archivo** | `models/modelo_final.joblib`, generado por `python scripts/training/main.py` |
| **Evaluación** | `python scripts/evaluation/main.py`, sobre `data/processed/test.parquet` |
| **Resultados completos** | [`resultados_entrenamiento.json`](resultados_entrenamiento.json) · [`resultados_evaluacion.json`](resultados_evaluacion.json) |
| **Fecha** | 10 de diciembre de 2026 |

## Resumen ejecutivo

El modelo final ordena a los clientes según su probabilidad de aceptar un depósito a término. Evaluado sobre 8.236 contactos que no participaron en ninguna decisión de modelamiento, **cumple los tres criterios cuantitativos de éxito** del marco de proyecto:

| Criterio | Meta | Resultado en prueba | Intervalo del 95 % | Estado |
|---|---:|---:|---|---|
| Captura al contactar el 20 % | 0,50 o más | **0,670** | 0,642 a 0,698 | ✅ Cumple |
| Lift en ese 20 % | 2,5 o más | **3,35** | 3,21 a 3,49 | ✅ Cumple |
| ROC AUC | 0,75 o más | **0,814** | 0,797 a 0,831 | ✅ Cumple |

Los intervalos salen de 1.000 remuestreos del conjunto de prueba. El del lift se deriva del de la captura dividido entre 0,20, que es la fracción contactada, y por eso no aparece como tal en [`resultados_evaluacion.json`](resultados_evaluacion.json).

Los otros dos criterios del marco de proyecto no son métricas: la reproducibilidad se comprueba regenerando el flujo completo con semillas fijas, y el despliegue se cerró en la Fase 4, en [`docs/deployment/`](../deployment/README.md).

**En términos de negocio:** llamando solo al 20 % de clientes mejor puntuados se alcanza al **67 %** de quienes aceptarían. Con la misma cantidad de llamadas hechas sin orden se alcanzaría al 20 %. En el 10 % mejor puntuado acepta uno de cada dos clientes, frente a uno de cada nueve en general.

**La advertencia principal:** ese resultado supone que el futuro se parece al pasado. En una prueba temporal, entrenando con los contactos más antiguos y evaluando con los más recientes, el ROC AUC del modelo baja de 0,814 a **0,669**. El modelo sirve, pero necesita reentrenamiento periódico y monitoreo; ambos se abordan en las fases siguientes.

## Descripción del Problema

**Contexto.** Un banco ofrece depósitos a término por teléfono. Solo el 11,27 % de las llamadas termina en aceptación, así que casi nueve de cada diez consumen tiempo de un asesor sin resultado.

**Objetivo.** Estimar, antes de la llamada, la probabilidad de que cada cliente acepte, para ordenar la lista de contactos y llamar primero a los de mayor puntaje.

**Por qué un modelo.** La decisión de a quién llamar hoy no usa la información disponible del cliente ni del contexto. El análisis exploratorio mostró que esa información sí distingue: quien ya fue contactado antes acepta el 63,83 % de las veces, y la tasa cambia mucho con el contexto económico.

**Restricción central.** Solo se usa información disponible antes del contacto. Por eso `duration`, la duración de la llamada, queda fuera aunque sea la variable que mejor separa las clases.

**Datos.** 41.176 contactos limpios de un banco portugués, de mayo de 2008 a noviembre de 2010, divididos en 32.940 de entrenamiento y 8.236 de prueba, de forma estratificada y con semilla fija.

## Descripción del modelo

### Cómo se eligió

Todas las decisiones se tomaron con validación cruzada de 5 pliegues sobre el entrenamiento. **El conjunto de prueba no intervino en ninguna de ellas:** se abrió al final, para medir. Sobre él se calculan también la importancia por permutación y los intervalos de confianza, que son lecturas del resultado y no decisiones sobre el modelo.

| Paso | Qué se hizo | Resultado |
|---|---|---|
| 1 | Comparar cuatro modelos con el conjunto completo de características | La potenciación de gradiente obtuvo la mayor captura: 0,645 |
| 2 | Comparar cinco técnicas de selección y extracción con dos modelos | Ninguna superó al conjunto completo en captura |
| 3 | Elegir la combinación de mayor captura, con el ROC AUC como desempate | Potenciación de gradiente con el conjunto completo |
| 4 | Ajustar hiperparámetros con búsqueda aleatoria de 20 configuraciones | La precisión media pasó de 0,4648 a 0,4687; se adoptó |
| 5 | Entrenar con todo el entrenamiento y guardar | `models/modelo_final.joblib` |

El detalle de los pasos 1 y 2 está en el [reporte de la línea base](baseline_models.md).

### Qué es

La **potenciación de gradiente** construye árboles de decisión pequeños en secuencia. Cada árbol nuevo corrige los errores que dejaron los anteriores, y la predicción es la suma de todos. Se usa la implementación `HistGradientBoostingClassifier` de scikit-learn, que agrupa los valores de cada variable en intervalos para entrenar rápido.

**Por qué este modelo.** Capta por sí solo relaciones no lineales e interacciones, como la forma de U de la edad o el efecto distinto del medio de contacto según el periodo, sin tener que prepararlas a mano.

### Hiperparámetros

| Hiperparámetro | Valor | Qué controla |
|---|---:|---|
| `learning_rate` | 0,08 | Cuánto aporta cada árbol |
| `max_iter` | 300 | Número de árboles |
| `max_leaf_nodes` | 15 | Tamaño máximo de cada árbol |
| `min_samples_leaf` | 50 | Mínimo de clientes en cada hoja; evita reglas apoyadas en pocos casos |
| `l2_regularization` | 10,0 | Penalización que suaviza las predicciones |

**El ajuste aportó poco, y conviene decirlo con precisión.** La precisión media en validación cruzada subió de 0,4648 a 0,4687 y el ROC AUC se mantuvo en 0,801. La captura, que es la métrica de negocio con la que se eligió el modelo, **no mejoró: bajó de 0,6446 a 0,6430**, una diferencia muy por debajo de su desviación entre pliegues, que es 0,016. Se adoptó la configuración ajustada porque mejora la métrica que la búsqueda optimiza y porque elige árboles más pequeños y más regularizados, lo que favorece la estabilidad; no porque haya mejorado el objetivo de negocio.

Dos advertencias de lectura sobre esta cifra. La primera: el 0,4687 se midió con los mismos pliegues con que se eligió entre las doce combinaciones, de modo que es optimista. La segunda: la regla de decisión del proyecto es la captura, así que lo correcto es leer este ajuste como neutro.

### Qué recibe y qué entrega

El archivo guardado contiene **el flujo completo**: la ingeniería de variables, la codificación, el escalado y el modelo. Recibe una tabla con las 20 variables de entrada del diccionario de datos, sin transformar, y entrega la probabilidad de aceptación de cada cliente.

```python
import joblib
import pandas as pd

flujo = joblib.load("models/modelo_final.joblib")
clientes = pd.read_parquet("data/processed/test.parquet").drop(columns=["orden", "y"])
probabilidad = flujo.predict_proba(clientes)[:, 1]
```

Para el despliegue esto significa que el servicio no tiene que repetir ninguna transformación: carga un archivo y predice.

## Evaluación del Modelo

### Resultado en el conjunto de prueba

| Métrica | Validación cruzada | Prueba | Intervalo del 95 % en prueba |
|---|---:|---:|---|
| Captura al 20 % | 0,643 ± 0,016 | **0,670** | 0,642 a 0,698 |
| Lift al 20 % | 3,21 | **3,35** | 3,21 a 3,49 |
| ROC AUC | 0,801 ± 0,011 | **0,814** | 0,797 a 0,831 |
| Precisión media | 0,469 ± 0,018 | **0,492** | 0,457 a 0,529 |
| Brier | 0,0770 | **0,0750** | — |

Los intervalos se obtuvieron remuestreando 500 veces los clientes de prueba. El resultado en prueba es algo mayor que el de validación cruzada, pero queda dentro de lo esperable: el modelo final se entrenó con todas las filas de entrenamiento, y no con cuatro quintas partes.

![Curva de ganancia en el conjunto de prueba](figuras/03_ganancia.png)

**Figura 3.** Curva de ganancia sobre el conjunto de prueba. La diagonal es lo que daría llamar sin orden.

### Lectura por deciles

Los clientes de prueba se ordenan por puntaje y se dividen en diez grupos iguales.

| Decil | Clientes | Aceptaciones | Tasa de aceptación | Captura acumulada | Lift |
|---:|---:|---:|---:|---:|---:|
| 1 | 824 | 433 | 52,55 % | 46,66 % | 4,66 |
| 2 | 824 | 189 | 22,94 % | 67,03 % | 2,04 |
| 3 | 823 | 67 | 8,14 % | 74,25 % | 0,72 |
| 4 | 824 | 44 | 5,34 % | 78,99 % | 0,47 |
| 5 | 823 | 47 | 5,71 % | 84,05 % | 0,51 |
| 6 | 824 | 34 | 4,13 % | 87,72 % | 0,37 |
| 7 | 824 | 35 | 4,25 % | 91,49 % | 0,38 |
| 8 | 823 | 26 | 3,16 % | 94,29 % | 0,28 |
| 9 | 824 | 31 | 3,76 % | 97,63 % | 0,33 |
| 10 | 823 | 22 | 2,67 % | 100,00 % | 0,24 |

![Tasa de aceptación por decil](figuras/04_deciles.png)

**Figura 4.** Tasa de aceptación por decil de puntaje. El decil 1 reúne al 10 % mejor puntuado.

- **El modelo concentra el valor en los dos primeros deciles.** Ahí está el 67 % de las aceptaciones; del tercero en adelante la tasa cae por debajo de la general.
- **Regla práctica para la campaña:** llamar a los deciles 1 y 2. En el decil 1 acepta más de la mitad; del decil 3 en adelante cada llamada rinde menos que llamar al azar.
- **Las probabilidades son creíbles en el tope:** el decil 1 tiene un puntaje medio de 0,50 y una tasa real de 52,55 %; el decil 2, un puntaje de 0,20 y una tasa de 22,94 %.

### Clientes con perfiles no vistos

El análisis exploratorio advirtió que el 7,60 % de la prueba repite perfiles del entrenamiento, lo que podría favorecer a un modelo que memoriza. Se midió por separado:

| Subconjunto | Clientes | ROC AUC | Captura al 20 % |
|---|---:|---:|---:|
| Toda la prueba | 8.236 | 0,814 | 0,670 |
| Solo perfiles no vistos en entrenamiento | 7.610 | 0,818 | 0,672 |

El desempeño es igual o mejor en los perfiles nuevos. **El resultado no se apoya en haber memorizado clientes.**

### Qué variables usa el modelo

La importancia por permutación mide cuánto cae el ROC AUC al desordenar cada variable.

![Importancia por permutación](figuras/05_importancia.png)

**Figura 5.** Caída del ROC AUC al desordenar cada variable, medida sobre el conjunto de prueba.

| Variable | Caída del ROC AUC | Grupo |
|---|---:|---|
| `nr.employed` | 0,041 | Contexto económico |
| `euribor3m` | 0,026 | Contexto económico |
| `emp.var.rate` | 0,026 | Contexto económico |
| `cons.conf.idx` | 0,016 | Contexto económico |
| `contact` | 0,013 | Último contacto |
| `month` | 0,005 | Último contacto |
| `cons.price.idx` | 0,004 | Contexto económico |
| Las 13 restantes | Menos de 0,003 cada una | Cliente e historial |

- **El modelo se apoya sobre todo en el contexto económico.** Las cuatro primeras variables son indicadores del periodo.
- **Los datos demográficos casi no aportan** una vez que el modelo conoce el contexto y el medio de contacto.
- **Una aclaración de lectura:** cuando varias variables están muy correlacionadas, como los indicadores económicos, la permutación reparte la importancia entre ellas y puede subestimar a cada una.

### Prueba temporal

La evaluación anterior mezcla contactos de todas las épocas en el entrenamiento y en la prueba. En el uso real, el modelo se entrena con el pasado y se aplica al futuro. Para medirlo, se entrenó con el 80 % más antiguo de los datos y se evaluó con el 20 % más reciente. Es un protocolo aparte: no intervino en la elección del modelo.

| | Contactos | Tasa de aceptación |
|---|---:|---:|
| Pasado, para entrenar | 32.940 | 6,38 % |
| Futuro, para evaluar | 8.236 | 30,83 % |

| Combinación | ROC AUC | Precisión media | Captura al 20 % |
|---|---:|---:|---:|
| Modelo elegido, con partición aleatoria | 0,814 | 0,492 | 0,670 |
| **Modelo elegido, prueba temporal** | **0,669** | 0,480 | 0,385 |
| Mismo modelo sin indicadores económicos | 0,678 | 0,468 | 0,360 |
| Regresión logística completa | **0,747** | 0,524 | 0,380 |
| Regresión logística sin indicadores económicos | 0,705 | 0,495 | 0,360 |
| Referencia sin modelo | 0,500 | 0,308 | 0,052 · ver nota |

![Prueba temporal](figuras/06_temporal.png)

**Figura 6.** ROC AUC de cada combinación sobre el 20 % más reciente de los datos. La línea naranja marca el resultado del modelo elegido con la partición aleatoria.

**Nota sobre la referencia.** El modelo sin modelo asigna la misma probabilidad a todos los clientes, de modo que su «mejor 20 %» lo decide el orden en que llegan las filas, y en esta prueba las filas llegan ordenadas por fecha. Ese 0,052 refleja ese desempate, no lo que daría llamar al azar, que por construcción sería 0,20. En la línea base, donde los pliegues van barajados, la misma referencia da 0,189.

**Dos advertencias sobre esta prueba.** Los hiperparámetros del modelo elegido se buscaron con validación cruzada sobre la partición aleatoria, que contiene cerca del 80 % de las filas que aquí hacen de futuro, de modo que el 0,669 puede ser algo optimista. Y la comparación no es simétrica: el modelo elegido va con los hiperparámetros ajustados y las dos regresiones logísticas con los valores por defecto.

- **El modelo pierde 0,145 de ROC AUC** al pasar de la partición aleatoria a la temporal. Sigue ordenando mejor que el azar, pero bastante peor de lo que sugiere la prueba principal.
- **La regresión logística resiste mejor el cambio de época:** 0,747 frente a 0,669. La potenciación de gradiente, más flexible, aprendió con más detalle los patrones del periodo de entrenamiento, y esos patrones dejaron de cumplirse.
- **Quitar los indicadores económicos no lo resuelve.** En el modelo elegido apenas cambia el resultado, y en la regresión logística lo empeora. El cambio no está solo en esas variables: cambió la relación entre el perfil del cliente y su decisión.
- **Sobre la captura en esta prueba:** con un 30,83 % de aceptaciones, el 20 % mejor puntuado no puede contener más del 65 % de ellas. Una captura de 0,385 no es comparable con la meta de 0,50, que se definió para la tasa general.

## Conclusiones y recomendaciones

**Puntos fuertes**

- **Cumple los tres criterios cuantitativos de éxito** en un conjunto de prueba que no participó en ninguna decisión, con intervalos de confianza que quedan por encima de las metas.
- **Su valor es fácil de comunicar:** con una quinta parte de las llamadas se alcanza a dos tercios de quienes aceptarían.
- **No depende de memorizar clientes:** rinde igual en perfiles nunca vistos.
- **Está listo para desplegarse:** un solo archivo recibe los datos sin transformar y entrega la probabilidad.

**Puntos débiles**

- **Es sensible al paso del tiempo.** Es su debilidad principal: el ROC AUC baja a 0,669 cuando se evalúa con datos posteriores a los del entrenamiento.
- **Depende del contexto económico.** Las cuatro variables más importantes describen la época, no al cliente.
- **La ventaja sobre el modelo base es modesta:** 0,022 de captura en validación cruzada.

**Limitaciones**

- **Datos de otro país y de otra época:** un banco portugués entre 2008 y 2010. No se traslada a otra entidad sin validación local.
- **Ordena, no explica causas.** Indica quién es más propenso a aceptar, no cuánto cambia su decisión por recibir la llamada.
- **Un techo de desempeño:** 540 contactos tienen perfiles con resultados contradictorios.
- **Variables sensibles:** usa edad y estado civil. Su efecto por grupos se revisará en la fase de evaluación.

**Recomendaciones**

| Recomendación | Motivo |
|---|---|
| Desplegar el modelo elegido y usarlo para priorizar los deciles 1 y 2 | Cumple los criterios y concentra ahí el 67 % de las aceptaciones |
| Reentrenar con datos recientes de forma periódica | La prueba temporal muestra que el modelo envejece |
| Monitorear la tasa de aceptación y la distribución de los indicadores económicos | Son la señal temprana de que el contexto cambió |
| Mantener la regresión logística como modelo alterno | Es más estable en el tiempo y más fácil de explicar; conviene comparar ambos con datos nuevos |
| No usar la meta de captura sin revisar la tasa base | La captura máxima posible depende de cuántos clientes aceptan |

**Escenarios de aplicación.** Priorizar la lista diaria de un centro de contacto; dimensionar una campaña estimando cuántas llamadas hacen falta para una meta de depósitos; y decidir a qué clientes no llamar, con lo que se reducen costos y molestias.

## Referencias

- Moro, S., Cortez, P. y Rita, P. A data-driven approach to predict the success of bank telemarketing. *Decision Support Systems*, 62, 22-31, 2014.
- Moro, S., Rita, P. y Cortez, P. Bank Marketing. UCI Machine Learning Repository, 2014. <https://doi.org/10.24432/C5K306>
- Pedregosa, F. y otros. Scikit-learn: Machine Learning in Python. *Journal of Machine Learning Research*, 12, 2825-2830, 2011.
- Ke, G. y otros. LightGBM: A Highly Efficient Gradient Boosting Decision Tree. *Advances in Neural Information Processing Systems*, 30, 2017. Es el método en el que se basa la implementación por histogramas de scikit-learn.
- Documentación de scikit-learn sobre importancia por permutación: <https://scikit-learn.org/stable/modules/permutation_importance.html>
- [Reporte de la línea base](baseline_models.md) y [reporte de datos](../data/data_summary.md) del proyecto.
