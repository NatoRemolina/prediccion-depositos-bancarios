# Infraestructura, costos y mantenimiento

Complemento del [documento de despliegue](deploymentdoc.md). Reúne lo que hace falta para sostener el modelo en producción: qué recursos consume, cuánto cuesta, cómo crece, cómo se vigila y cada cuánto hay que rehacerlo.

Las cifras de desempeño no son estimaciones: salen de ejecutar el servicio con el modelo final y medirlo con [`scripts/deployment/medir.py`](../../scripts/deployment/medir.py), que deja todo lo medido en [`resultados_rendimiento.json`](resultados_rendimiento.json). Quien quiera comprobarlas vuelve a correr ese comando.

## Lo que consume

Medido sobre el servicio real, con un proceso, en un equipo portátil. Cada fila es la mediana de 30 peticiones después de calentar el servicio.

| Clientes por petición | Mediana | Percentil 95 | Por cliente |
|---:|---:|---:|---:|
| 1 | 15,3 ms | 20,3 ms | 15,32 ms |
| 10 | 13,6 ms | 16,3 ms | 1,36 ms |
| 100 | 13,7 ms | 15,3 ms | 0,14 ms |
| 1.000 | 21,4 ms | 26,7 ms | 0,021 ms |
| 5.000 | 58,9 ms | 85,9 ms | 0,012 ms |

![Tiempo de una petición y costo por cliente](figuras/01_rendimiento.png)

**Figura 1.** Las dos caras del mismo hecho. A la izquierda, lo que tarda una petición según cuántos clientes lleve; a la derecha, lo que cuesta cada cliente, en escala logarítmica.

Tres lecturas, y las tres importan para dimensionar:

- **El costo de una petición es casi todo fijo.** Puntuar un cliente cuesta lo mismo que puntuar cien, unos 14 milisegundos, porque el tiempo se va en armar la tabla y recorrer el flujo de transformaciones, no en el modelo. Quien consuma el servicio debe agrupar: mil clientes en una petición cuestan 21 milisegundos, y de a uno costarían 15 segundos.
- **El modelo es pequeño.** 183 KB en disco y 224 MB de memoria en todo el proceso, la mayoría de las bibliotecas. No hace falta acelerador gráfico ni una máquina grande. La imagen, en cambio, pesa 797 MB, casi todo scikit-learn, pandas y numpy; es el costo de que el modelo se abra en el mismo entorno en que se creó.
- **La capacidad sobra.** Un proceso atiende unas 65 peticiones por segundo. Cada réplica corre un proceso sobre su vCPU y el despliegue previsto son dos réplicas, de modo que el servicio soporta unas 130 peticiones por segundo. La base entera del banco, 41.188 clientes, se puntúa en menos de un segundo de cómputo, repartida en nueve peticiones.

## Lo que cuesta

Las tarifas son de referencia para un servicio administrado de contenedores y hay que confirmarlas con el proveedor del banco. Lo que no cambia son las cantidades: están medidas.

**Supuestos:** lista mensual de campaña de unos 8.000 clientes, consultas en línea del sistema de campañas, dos réplicas de 1 vCPU y 1 GB.

| Concepto | Cantidad al mes | Tarifa de referencia | Costo estimado |
|---|---:|---:|---:|
| Cómputo del servicio, dos réplicas de 1 vCPU siempre encendidas | 1.460 vCPU-hora | 0,04 USD por vCPU-hora | 58,40 USD |
| Memoria del servicio | 1.460 GB-hora | 0,005 USD por GB-hora | 7,30 USD |
| Trabajo mensual por lotes, un minuto | 0,02 vCPU-hora | 0,04 USD por vCPU-hora | menos de 0,01 USD |
| Almacenamiento de la imagen y de las versiones del modelo | 3 GB | 0,10 USD por GB-mes | 0,30 USD |
| Salida de datos | menos de 1 GB | 0,10 USD por GB | 0,10 USD |
| **Total de infraestructura** | | | **66 USD al mes** |

Dos observaciones que cambian el orden de magnitud:

- **Casi todo el costo es tener el servicio encendido sin uso.** Con un servicio que escala a cero y cobra por uso, las mismas consultas cuestan centavos: 100.000 peticiones al mes son menos de una hora de cómputo. La decisión entre una y otra opción es de latencia, no de capacidad, porque arrancar en frío cuesta unos segundos.
- **Si solo se usa el modo por lotes, la infraestructura cuesta menos de 1 USD al mes.** Es la opción razonable para empezar, ya que el caso de negocio es una campaña mensual, no una consulta en tiempo real.

**El costo mayor es el humano, y no aparece en la factura del proveedor:**

| Actividad | Dedicación | Al año |
|---|---|---|
| Revisión mensual del reporte de monitoreo y del resultado de la campaña | 4 horas al mes | 48 horas |
| Reentrenamiento, evaluación y publicación trimestral | 8 horas al trimestre | 32 horas |
| Atención de incidentes | 2 horas al mes | 24 horas |
| **Total** | | **unas 104 horas al año** |

## Cómo crece

El servicio no guarda estado: cada petición se resuelve con el modelo en memoria y nada se comparte entre réplicas. Por eso crece en horizontal, que es la forma barata de crecer.

| Si pasa esto | La respuesta es |
|---|---|
| Más consultas en línea | Agregar réplicas detrás del balanceador. No hay coordinación entre ellas |
| Una réplica con más vCPU disponibles | Subir los procesos de uvicorn, uno por vCPU, y el límite de recursos del contenedor a la par |
| Listas mucho más grandes | Aumentar el tamaño del lote. El costo por cliente baja al crecer el lote |
| Latencia alta en horas pico | Agregar réplicas, que es lo que el servicio sin estado permite hacer sin pensar |
| Un modelo más pesado en el futuro | Subir memoria antes que procesador: el tiempo se va en el flujo, no en el modelo |

El límite de 5.000 clientes por petición no es técnico, es de prudencia: acota la memoria de una petición y el tiempo que el cliente espera. Las listas más grandes se parten, o se pasan por el modo por lotes.

## Cómo se vigila

Cada ejecución por lotes escribe un reporte que compara la población recibida con la del entrenamiento, variable por variable, con el índice de estabilidad de la población. El reporte marca `estable` por debajo de 0,10, `aviso` entre 0,10 y 0,25 y `alerta` por encima de 0,25.

**Ejemplo real.** Al puntuar los 8.000 contactos más recientes del conjunto, los del último tramo del periodo, contra la referencia del entrenamiento. Las cifras salen de `medir.py` y quedan en [`resultados_rendimiento.json`](resultados_rendimiento.json):

| Variable | Índice | Estado |
|---|---:|---|
| euribor3m | 6,67 | alerta |
| nr.employed | 6,20 | alerta |
| emp.var.rate | 5,36 | alerta |
| cons.conf.idx | 4,28 | alerta |
| cons.price.idx | 2,47 | alerta |
| **Puntaje del modelo** | **2,24** | **alerta** |
| month | 0,44 | alerta |
| poutcome, previous, contact | entre 0,35 y 0,42 | alerta |
| dias_desde_contacto, contacto_previo, default | entre 0,19 y 0,22 | aviso |
| marital, education, campaign, housing, day_of_week, loan | menos de 0,10 | estable |

![Índice de estabilidad por variable](figuras/02_monitoreo.png)

**Figura 2.** El reporte completo del lote reciente. Los cinco indicadores económicos se salen de la escala, el puntaje del modelo se mueve con ellos y las variables del cliente se mantienen.

Así se lee: **los datos del cliente no cambiaron, cambió la época.** Los indicadores económicos valen lo mismo para todos los contactos de un mismo periodo, de modo que cualquier lote mensual se ve distinto de un entrenamiento que abarca dos años y medio. Las variables del cliente siguen estables.

La consecuencia práctica se midió: con el umbral absoluto del modelo, 0,1102, en ese lote reciente quedarían seleccionados el 75,8 % de los clientes en lugar del 20 %. Por eso la puntuación por lotes selecciona por capacidad de la campaña, es decir por posición dentro del lote, y conserva la marca del umbral solo como señal de cuánto se movió la población. La decisión de a quién llamar no depende de una calibración que el tiempo deshace.

| Estado del reporte | Qué significa | Qué se hace |
|---|---|---|
| `estable` | El lote se parece a la población de entrenamiento | Usar la lista con normalidad |
| `aviso` en variables del cliente | Está cambiando quién entra a la campaña | Revisar con el área de negocio si cambió el criterio de la lista |
| `alerta` solo en indicadores económicos | Cambió el periodo, no la clientela | Esperado; usar la lista y adelantar el reentrenamiento si se repite |
| `alerta` en el puntaje | El ordenamiento ya no significa lo mismo | Reentrenar antes de la campaña siguiente |
| `alerta` en variables del cliente | La lista no es comparable con lo aprendido | No usar la lista hasta revisar su origen |

Lo que no mide el monitoreo, porque no puede: si el modelo acierta. Eso solo se sabe cuando vuelven los resultados de la campaña, y por eso la revisión mensual compara la captura obtenida con la esperada, de 0,670.

## Cada cuánto hay que rehacerlo

La prueba temporal del [reporte del modelo final](../modeling/model_report.md) es la base de este calendario: entrenado con el 80 % más antiguo y evaluado con el 20 % más reciente, el ROC AUC del modelo baja de 0,814 a 0,669, y la regresión logística, más simple, resiste mejor, con 0,747. Un modelo que envejece así necesita reentrenarse seguido.

1. **Trimestral, por calendario.** Se reentrena con todo lo acumulado, se repite la evaluación y se compara con la versión en producción sobre la misma prueba.
2. **Anticipado, por señal.** Si el puntaje entra en alerta, o si la captura real de dos campañas seguidas queda por debajo de 0,55, se reentrena sin esperar al trimestre.
3. **Publicación.** La versión nueva solo reemplaza a la anterior si la supera. El paquete anterior se conserva, de modo que volver atrás es apuntar la variable `DEPOSITOS_PAQUETE` a la carpeta previa y reiniciar.

## Un modelo solo se garantiza en su propio entorno

Un archivo guardado con joblib puede abrirse con otras versiones de las bibliotecas y predecir distinto sin avisar. El despliegue lo ataca por los dos lados.

**Primero, fijando el entorno.** El empaquetado escribe `requisitos.txt` con las versiones exactas que crearon el modelo, y la imagen instala esas, no unas cualesquiera que cumplan los mínimos. La imagen parte además de la misma versión de Python.

**Segundo, comprobándolo al arrancar.** El paquete guarda las versiones con las que nació y el servicio las compara con las que encuentra. Si difieren, lo escribe en el registro y lo expone en `GET /modelo`, en el campo `diferencias_de_entorno`.

Cuando la imagen no fijaba las versiones, esa comprobación sirvió exactamente para lo que está: al levantarla reportó cuatro diferencias, Python 3.12 frente a 3.14, pandas 3.1.2 frente a 3.0.3, numpy 2.5.5 frente a 2.4.6 y joblib 1.6.0 frente a 1.5.3. Enterarse al desplegar es muy distinto de enterarse cuando las predicciones ya salieron mal.

Con las versiones fijadas, el contenedor construido hoy informa una sola diferencia, la versión de parche del intérprete, 3.14.11 en la imagen frente a 3.14.4 en el equipo donde se empaquetó. Las cuatro bibliotecas que importan coinciden, y el servicio devuelve para el cliente de ejemplo exactamente la misma probabilidad que el modelo local, 0,874254.

## Riesgos y lo que falta

| Riesgo | Qué lo contiene hoy | Qué falta |
|---|---|---|
| El modelo envejece | Monitoreo por lote y reentrenamiento trimestral | Automatizar el reentrenamiento cuando la señal se dispara |
| El entorno cambia y el modelo deja de ser el mismo | Versiones exactas en la imagen y comparación al cargar | Reconstruir la imagen con cada versión del modelo, de forma automática |
| La lista se arma con otro criterio | El reporte de monitoreo lo delata | Acordar con negocio un contrato de la lista mensual |
| Nadie mira el reporte | Queda escrito junto a la lista | Enviarlo al tablero del área y alertar por correo |
| El servicio se cae | Comprobación de salud que devuelve 503 sin modelo, y reinicio del contenedor | Métricas y alertas en el sistema de observación del banco |
| Alguien reescribe el modelo que se sirve | Huella comprobada al cargar, que puede fijarse fuera del paquete en `DEPOSITOS_HUELLA`, volumen de solo lectura y usuario sin propiedad sobre la carpeta | Firmar el paquete y verificar la firma en el arranque |

Nada de esto exige reescribir lo entregado: son pasos de la Fase 5 y de la operación cotidiana del modelo.
