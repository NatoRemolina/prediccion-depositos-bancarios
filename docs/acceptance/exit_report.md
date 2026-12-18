# Reporte de salida

> **Estado.** Este documento es el entregable de la Fase 5, Evaluación y entrega final, que aún no se ha entregado. Mientras tanto, el recorrido del proyecto está en la [bitácora de entregas](../entregas.md) y los resultados medidos hasta hoy, en el [reporte del modelo final](../modeling/model_report.md).

## Qué contendrá

| Sección | Qué responderá | De dónde saldrá |
|---|---|---|
| Resultados del proyecto | Qué se entregó en cada fase y qué desempeño alcanzó el modelo frente a la línea base | [Reporte de la línea base](../modeling/baseline_models.md) y [reporte del modelo final](../modeling/model_report.md) |
| Cumplimiento de los criterios de éxito | Los cinco criterios del marco de proyecto, uno por uno | [Marco de proyecto](../business_understanding/project_charter.md) |
| Revisión por grupos | Si el modelo rinde distinto según la edad o el estado civil, que son variables sensibles | Evaluación por subgrupos, pendiente |
| Lecciones aprendidas | Qué resultó más difícil y qué se haría distinto | Las cuatro fases entregadas |
| Impacto y pasos siguientes | Qué haría falta para llevarlo a una entidad real | [Infraestructura y mantenimiento](../deployment/infraestructura.md) |

## Lo que ya está cerrado

- **El modelo cumple los tres criterios cuantitativos** en un conjunto de prueba que no participó en ninguna decisión: captura de 0,670, lift de 3,35 y ROC AUC de 0,814.
- **El proyecto se reproduce desde un clon limpio,** con las figuras y los resultados idénticos y el modelo con la misma huella.
- **El modelo está desplegado** como servicio web y como trabajo por lotes, con vigilancia de la población que llega.
- **Su límite principal está medido y documentado:** entrenado con el pasado y evaluado con el futuro, el ROC AUC baja a 0,669, lo que fija el calendario de reentrenamiento.
