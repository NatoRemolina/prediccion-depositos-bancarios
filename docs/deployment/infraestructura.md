# Infraestructura, costos y mantenimiento

Complemento del [documento de despliegue](deploymentdoc.md). Reúne lo que hace falta para sostener el modelo en producción: qué recursos consume, cuánto cuesta, cómo crece, cómo se vigila y cada cuánto hay que rehacerlo.

Las cifras de desempeño no son estimaciones: salen de ejecutar el servicio con el modelo final y medirlo.

## Lo que consume

Medido sobre el servicio real, con un proceso, en un equipo portátil. Cada fila es la mediana de 30 peticiones después de calentar el servicio.

| Clientes por petición | Mediana | Percentil 95 | Por cliente |
|---:|---:|---:|---:|
| 1 | 25,0 ms | 30,2 ms | 25,0 ms |
| 10 | 25,0 ms | 135,0 ms | 2,50 ms |
| 100 | 22,1 ms | 23,4 ms | 0,22 ms |
| 1.000 | 32,7 ms | 38,0 ms | 0,03 ms |
| 5.000 | 67,2 ms | 230,6 ms | 0,01 ms |

Tres lecturas, y las tres importan para dimensionar:

- **El costo de una petición es casi todo fijo.** Puntuar un cliente cuesta lo mismo que puntuar cien, unos 25 milisegundos, porque el tiempo se va en armar la tabla y recorrer el flujo, no en el modelo. Quien consuma el servicio debe agrupar: mil clientes en una petición cuestan 33 milisegundos, y de a uno costarían 25 segundos.
- **El modelo es pequeño.** 183 KB en disco y 278 MB de memoria en todo el proceso, la mayoría de las bibliotecas. No hace falta acelerador gráfico ni una máquina grande. La imagen, en cambio, pesa 1,1 GB, casi todo scikit-learn, pandas y numpy; es el costo de que el modelo se abra en el mismo entorno en que se creó.
- **La capacidad sobra.** Un proceso atiende unas 40 peticiones por segundo; la imagen levanta dos procesos y el despliegue, dos réplicas, de modo que el servicio soporta unas 160 peticiones por segundo. La base entera del banco, 41.188 clientes, se puntúa en menos de un segundo de cómputo.

## Lo que cuesta

Las tarifas son de referencia para un servicio administrado de contenedores y hay que confirmarlas con el proveedor del banco. Lo que no cambia son las cantidades: están medidas.

**Supuestos:** lista mensual de campaña de unos 8.000 clientes, consultas en línea del sistema de campañas, dos réplicas de 1 vCPU y 1 GB.

| Concepto | Cantidad al mes | Tarifa de referencia | Costo estimado |
|---|---:|---:|---:|
| Cómputo del servicio, dos réplicas siempre encendidas | 1.460 vCPU-hora | 0,04 USD por vCPU-hora | 58,40 USD |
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
| Listas mucho más grandes | Aumentar el tamaño del lote. El costo por cliente baja al crecer el lote |
| Latencia alta en horas pico | Subir el número de procesos por réplica, uno por vCPU |
| Un modelo más pesado en el futuro | Subir memoria antes que procesador: el tiempo se va en el flujo, no en el modelo |

El límite de 5.000 clientes por petición no es técnico, es de prudencia: acota la memoria de una petición y el tiempo que el cliente espera. Las listas más grandes se parten, o se pasan por el modo por lotes.

## Cómo se vigila

Cada ejecución por lotes escribe un reporte que compara la población recibida con la del entrenamiento, variable por variable, con el índice de estabilidad de la población. El reporte marca `estable` por debajo de 0,10, `aviso` entre 0,10 y 0,25 y `alerta` por encima de 0,25.

**Ejemplo real.** Al puntuar los 8.000 contactos más recientes del conjunto, los del último tramo del periodo, contra la referencia del entrenamiento:

| Variable | Índice | Estado |
|---|---:|---|
| euribor3m | 6,67 | alerta |
| nr.employed | 6,21 | alerta |
| emp.var.rate | 5,36 | alerta |
| cons.conf.idx | 4,28 | alerta |
| Puntaje del modelo | 2,24 | alerta |
| marital, education, campaign, housing, day_of_week, loan | menos de 0,10 | estable |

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

## La comprobación de versiones, en la práctica

Al probar la imagen se vio funcionar el mecanismo. El paquete se creó con Python 3.14, pandas 3.0.3 y numpy 2.4.6; la imagen instaló Python 3.12, pandas 3.1.2 y numpy 2.5.5, y la ruta `GET /modelo` lo reportó campo por campo. La biblioteca crítica, scikit-learn, sí coincidió en 1.10.0, que es la que serializó el modelo.

Que el servicio lo diga en lugar de callarlo es la diferencia entre enterarse al desplegar y enterarse cuando las predicciones ya salieron distintas. El paso que falta, anotado abajo, es fijar las versiones exactas en la imagen para que no haya diferencia alguna.

## Riesgos y lo que falta

| Riesgo | Qué lo contiene hoy | Qué falta |
|---|---|---|
| El modelo envejece | Monitoreo por lote y reentrenamiento trimestral | Automatizar el reentrenamiento cuando la señal se dispara |
| El entorno cambia y el modelo deja de ser el mismo | Huella SHA-256 y comparación de versiones al cargar | Fijar las versiones exactas en la imagen, no solo los mínimos |
| La lista se arma con otro criterio | El reporte de monitoreo lo delata | Acordar con negocio un contrato de la lista mensual |
| Nadie mira el reporte | Queda escrito junto a la lista | Enviarlo al tablero del área y alertar por correo |
| El servicio se cae | Comprobación de salud y reinicio del contenedor | Métricas y alertas en el sistema de observación del banco |

Nada de esto exige reescribir lo entregado: son pasos de la Fase 5 y de la operación cotidiana del modelo.
