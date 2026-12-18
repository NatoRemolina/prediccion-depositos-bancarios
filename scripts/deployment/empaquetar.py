"""Empaquetado: prepara el modelo entrenado para producción.

Toma el modelo que dejó el entrenamiento y escribe una carpeta autocontenida
con el modelo, sus metadatos, el umbral de decisión y la referencia que usa el
monitoreo. Esa carpeta es lo único que necesita el servicio para funcionar.

Requiere haber ejecutado antes el entrenamiento.

Uso, desde la raíz del repositorio:

    python scripts/deployment/empaquetar.py
    python scripts/deployment/empaquetar.py --version 1.0.0
"""

import argparse
import json
from pathlib import Path

import joblib
import pandas as pd

from depositos.deployment import empaquetar
from depositos.deployment.paquete import CARPETA_PREDETERMINADA


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--procesados", default="data/processed", help="carpeta de datos procesados")
    parser.add_argument("--modelos", default="models", help="carpeta del modelo entrenado")
    parser.add_argument("--reportes", default="docs/modeling", help="carpeta de los resultados de la evaluación")
    parser.add_argument("--destino", default=str(CARPETA_PREDETERMINADA), help="carpeta del paquete")
    parser.add_argument("--version", default=None, help="versión que se le da al paquete")
    args = parser.parse_args()

    entrenamiento = pd.read_parquet(Path(args.procesados) / "train.parquet")
    modelo = joblib.load(Path(args.modelos) / "modelo_final.joblib")

    calidad = {}
    evaluacion = Path(args.reportes) / "resultados_evaluacion.json"
    if evaluacion.exists():
        resultados = json.loads(evaluacion.read_text(encoding="utf-8"))["prueba"]
        calidad = {
            "filas_de_prueba": resultados["filas"],
            "metricas": {k: round(v, 4) for k, v in resultados["metricas"].items()},
            "criterios": {k: v["cumple"] for k, v in resultados["criterios"].items()},
        }

    metadatos = empaquetar(modelo, entrenamiento, args.destino, calidad, args.version)

    print(f"Paquete escrito en {args.destino}")
    print(f"  Versión: {metadatos['version']} · creado {metadatos['creado']}")
    print(f"  Modelo: {metadatos['modelo']['estimador']} · {metadatos['modelo']['bytes'] / 1024:.0f} KB")
    print(f"  Huella: {metadatos['modelo']['sha256'][:12]}")
    print(
        f"  Umbral de llamada: {metadatos['decision']['umbral']:.4f} "
        f"para el {metadatos['decision']['fraccion_llamada']:.0%} de la lista"
    )
    if calidad:
        print(
            f"  Desempeño en prueba: captura {calidad['metricas']['captura']:.3f} · "
            f"ROC AUC {calidad['metricas']['roc_auc']:.3f}"
        )


if __name__ == "__main__":
    main()
