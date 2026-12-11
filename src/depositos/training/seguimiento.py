"""Registro opcional de los experimentos en MLflow.

MLflow no es una dependencia obligatoria del proyecto. Se instala con
``pip install -e ".[experimentos]"`` y se activa con la opción ``--mlflow`` del
script de entrenamiento.
"""

from __future__ import annotations

EXPERIMENTO = "depositos-a-termino"
ALMACEN = "sqlite:///mlflow.db"
METRICAS = ["roc_auc", "precision_media", "captura", "lift", "brier"]


def registrar_en_mlflow(resultados: dict) -> str:
    """Registra cada combinación evaluada como una ejecución, y el modelo final con su archivo.

    El modelo se adjunta como artefacto en formato joblib, el mismo que usa el
    resto del proyecto, en lugar del formato propio de MLflow. Así el registro
    no depende de cómo cada versión de MLflow serializa las clases del paquete.

    Devuelve un mensaje con lo que se hizo. Si MLflow no está instalado, lo
    indica sin interrumpir el entrenamiento.
    """
    try:
        import mlflow
    except ImportError:
        return 'MLflow no está instalado. Instálelo con: pip install -e ".[experimentos]"'

    mlflow.set_tracking_uri(ALMACEN)
    mlflow.set_experiment(EXPERIMENTO)

    vistos, ejecuciones = set(), 0
    for fila in resultados["linea_base"] + resultados["tecnicas_de_caracteristicas"]:
        clave = (fila["modelo"], fila["conjunto"])
        if clave in vistos:
            continue
        vistos.add(clave)
        with mlflow.start_run(run_name=f"{fila['modelo']}-{fila['conjunto']}"):
            mlflow.log_params(
                {"modelo": fila["modelo"], "conjunto": fila["conjunto"], "caracteristicas": fila["caracteristicas"]}
            )
            mlflow.log_metrics({f"{m}_cv": fila[f"{m}_media"] for m in METRICAS})
        ejecuciones += 1

    elegido = resultados["modelo_elegido"]
    with mlflow.start_run(run_name="modelo-final"):
        mlflow.log_params({"modelo": elegido["modelo"], "conjunto": elegido["conjunto"], **elegido["hiperparametros"]})
        ajuste = resultados["ajuste_de_hiperparametros"]
        if ajuste:
            mlflow.log_metrics({f"{m}_cv": ajuste["validacion"][f"{m}_media"] for m in METRICAS})
        mlflow.log_artifact(resultados["archivo_del_modelo"])
    return (
        f"MLflow: {ejecuciones + 1} ejecuciones registradas en el experimento {EXPERIMENTO}. "
        f"Para ver el tablero: mlflow ui --backend-store-uri {ALMACEN}"
    )
