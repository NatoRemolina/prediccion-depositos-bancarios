# Marco de proyecto · Entendimiento del negocio

## Nombre del Proyecto

Predicción de aceptación de depósitos a término en campañas de telemercadeo bancario

## Objetivo del Proyecto

Construir y desplegar un modelo de clasificación que estime, **antes de hacer la llamada**, la probabilidad de que un cliente acepte un depósito a término, para que el banco priorice a quién contactar.

**Por qué es importante.** En las campañas registradas solo el 11,27 % de los contactos termina en una aceptación: de 41.188 llamadas, 4.640. Casi nueve de cada diez llamadas consumen tiempo de un asesor sin resultado y molestan a clientes que no están interesados. Ordenar la lista de contactos por probabilidad de aceptación permite:

- **Reducir costos:** lograr un número similar de depósitos con menos llamadas.
- **Mejorar la experiencia del cliente:** contactar menos a quien tiene poca probabilidad de interés.
- **Dar criterio al equipo comercial:** saber qué características del cliente y del contexto económico se asocian con la aceptación.

### Pregunta de negocio

¿A qué clientes conviene llamar primero para obtener la mayor cantidad de depósitos con la menor cantidad de llamadas?

### Objetivo de analítica

Estimar la probabilidad de que la variable `y` valga `yes` usando solo información disponible antes del contacto: datos del cliente, historial de campañas anteriores e indicadores económicos del momento.

## Alcance del proyecto

### Incluye

- **Datos disponibles:** conjunto público *Bank Marketing* del repositorio de UCI, versión `bank-additional-full`. Son 41.188 contactos telefónicos de un banco portugués, hechos entre mayo de 2008 y noviembre de 2010, con 20 variables de entrada y la variable objetivo. El detalle está en el [diccionario de datos](../data/data_dictionary.md) y en la [definición de los datos](../data/data_definition.md).
- **Resultados esperados:**
  - Código reproducible de carga, preprocesamiento, entrenamiento y evaluación.
  - Análisis exploratorio y reporte de calidad de los datos.
  - Un modelo base y al menos un modelo mejorado, con sus experimentos registrados.
  - Un servicio web que reciba los datos de un cliente y devuelva su probabilidad de aceptación, y un comando que puntúe la lista mensual de campaña.
  - Vigilancia de los datos que llegan en producción y un plan de reentrenamiento.
  - Documentación de cada fase y reporte final.
- **Criterios de éxito:**

| Criterio | Meta | Cómo se mide |
|---|---|---|
| Capacidad de ordenar clientes | ROC AUC de 0,75 o más | Conjunto de prueba, sin usar la variable `duration` |
| Utilidad comercial | Contactando al 20 % de clientes con mayor puntaje se captura el 50 % o más de las aceptaciones | Curva de ganancia en el conjunto de prueba |
| Mejora frente a no tener modelo | Tasa de aceptación en ese 20 % de al menos 2,5 veces la tasa base de 11,27 % | *Lift* en el conjunto de prueba |
| Reproducibilidad | Una persona ajena al proyecto obtiene los mismos datos y métricas siguiendo el README | Ejecución desde un clon limpio del repositorio |
| Despliegue | El servicio responde una predicción válida para un cliente de ejemplo | Prueba del punto de entrada del servicio |

Los tres primeros son cuantitativos y se cierran en el [reporte del modelo final](../modeling/model_report.md). La reproducibilidad y el despliegue se cierran en la Fase 4: el flujo completo se regenera desde un clon limpio y el servicio responde, como documenta [`docs/deployment/`](../deployment/README.md).

### Excluye

- **La variable `duration` como entrada del modelo.** La duración de la llamada solo se conoce al terminarla, cuando el resultado ya está decidido. Se conserva para análisis descriptivo, no para predecir.
- **Datos reales de una entidad colombiana.** El conjunto es público y de otro país; las conclusiones no se trasladan sin validación local.
- **Integración con sistemas del banco,** como el CRM o la central telefónica.
- **Estimación causal** del efecto de llamar o no llamar. El modelo ordena clientes; no mide cuánto cambia su decisión por el contacto.
- **Optimización del guion, del horario o del canal** de la campaña.

### Riesgos y supuestos

| Riesgo o supuesto | Cómo se maneja |
|---|---|
| Clases desbalanceadas: 88,73 % de rechazos | Métricas de ordenamiento y de ganancia en lugar de exactitud; partición estratificada |
| Fuga de información por `duration` | Se excluye del modelo desde el preprocesamiento |
| Los datos son de 2008 a 2010, en plena crisis financiera | Se documenta como limitación y motiva el monitoreo de *drift* de la última fase |
| Valores faltantes codificados como `unknown` | Se tratan como una categoría propia en la línea base y se evalúan alternativas |
| Variables sensibles, como edad y estado civil | Se revisa el desempeño por grupos antes de recomendar su uso |

## Metodología

Se sigue **Team Data Science Process**, con la estructura de este repositorio, y sus etapas se alinean con CRISP-DM:

1. **Entendimiento del negocio y carga de datos:** este documento, la definición y el diccionario de datos, y el código de adquisición.
2. **Preprocesamiento y análisis exploratorio:** calidad de datos, limpieza, codificación y resumen de hallazgos.
3. **Modelamiento:** modelo base de regresión logística, modelos de ensamble y selección con validación cruzada estratificada.
4. **Despliegue:** servicio web con el modelo elegido.
5. **Evaluación y entrega final:** medición frente a los criterios de éxito, monitoreo y reporte de salida.

### Modo de trabajo

- **Repositorio único en GitHub,** con la rama `main` siempre funcional.
- **Una entrega por semana:** cada fase termina con commits que agregan los documentos de `docs/` y el código de `scripts/` y `src/` correspondientes.
- **Ramas cortas por tarea,** integradas a `main` después de comprobar que el código corre desde un clon limpio.
- **Mensajes de commit descriptivos,** en español, que indiquen la fase y el cambio.
- **Código reutilizable en `src/depositos`** y puntos de entrada ejecutables en `scripts/`.
- **Datos fuera de Git:** se obtienen con el script de adquisición y se verifican con una huella SHA-256. Los datos procesados y el modelo se regeneran de forma determinista con los scripts del repositorio.
- **Experimentos registrados con MLflow** desde la fase de modelamiento.
- **Seguimiento semanal:** una revisión corta de avances, bloqueos y plan de la semana siguiente, registrada en los mensajes de commit y en los documentos de la fase.

## Cronograma

| Etapa | Duración | Fecha de entrega |
|---|---|---|
| Entendimiento del negocio y carga de datos | 1 semana | 26 de noviembre de 2026 |
| Preprocesamiento y análisis exploratorio | 1 semana | 3 de diciembre de 2026 |
| Modelamiento y extracción de características | 1 semana | 10 de diciembre de 2026 |
| Despliegue | 1 semana | 17 de diciembre de 2026 |
| Evaluación y entrega final | 1 semana | por publicar |

Las cuatro primeras son las fechas en que se entregó cada fase. El estado de cada entrega, con sus archivos, está en la [bitácora de entregas](../entregas.md).

## Equipo del Proyecto

- **Natalia Patricia Remolina Rodríguez,** líder y única integrante del proyecto. Responde por el entendimiento del negocio, los datos, el modelamiento, el despliegue y la documentación.

El proyecto se desarrolla de forma individual.

## Presupuesto

El proyecto no tiene presupuesto monetario asignado. Se desarrolla con herramientas gratuitas y de código abierto:

| Recurso | Costo |
|---|---|
| Datos públicos de UCI, licencia CC BY 4.0 | Sin costo |
| Python, pandas, scikit-learn y MLflow | Sin costo |
| GitHub para el repositorio | Sin costo |
| Cómputo en equipos personales y Google Colab | Sin costo |
| Despliegue en un servicio con capa gratuita | Sin costo |

El esfuerzo estimado es de 8 a 10 horas semanales durante cinco semanas, una por fase.

## Stakeholders

- **Gerencia de mercadeo del banco,** patrocinador hipotético del caso. Espera reducir el costo por depósito captado y decide si el modelo se adopta.
- **Asesores del centro de contacto,** usuarios finales. Esperan una lista priorizada y fácil de interpretar.
- **Área de riesgo y cumplimiento.** Espera que el uso de datos personales y de variables sensibles esté justificado y documentado.
- **Equipo docente del módulo,** profesor Jorge E. Camargo y asistentes docentes. Evalúa cada entrega con la rúbrica del curso.
- **Responsable del proyecto.** Responde por el desarrollo y la documentación.

## Aprobaciones

- **Aprobador:** equipo docente del módulo Metodologías Ágiles para el Desarrollo de Proyectos de Machine Learning, Universidad Nacional de Colombia.
- **Firma:** pendiente; la aprobación se da con la calificación de la entrega.
- **Fecha de aprobación:** pendiente.
