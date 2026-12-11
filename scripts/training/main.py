"""Entrenamiento: compara modelos y técnicas de características, y guarda el modelo final.

Requiere haber ejecutado antes el preprocesamiento. Todas las decisiones se
toman con validación cruzada sobre el entrenamiento; la prueba no se usa aquí.

Uso, desde la raíz del repositorio:

    python scripts/training/main.py
    python scripts/training/main.py --mlflow
"""

import argparse
import json
from pathlib import Path

import pandas as pd

from depositos.training import entrenar
from depositos.training.seguimiento import registrar_en_mlflow
from depositos.visualization.modelos import NOMBRES_CONJUNTO, NOMBRES_MODELO


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--procesados", default="data/processed", help="carpeta de datos procesados")
    parser.add_argument("--modelos", default="models", help="carpeta donde se guarda el modelo")
    parser.add_argument("--reportes", default="docs/modeling", help="carpeta de resultados")
    parser.add_argument("--iteraciones", type=int, default=20, help="iteraciones de la búsqueda de hiperparámetros")
    parser.add_argument("--mlflow", action="store_true", help="registrar los experimentos en MLflow")
    args = parser.parse_args()

    entrenamiento = pd.read_parquet(Path(args.procesados) / "train.parquet")
    resultados = entrenar(entrenamiento, args.modelos, args.iteraciones)

    salida = Path(args.reportes) / "resultados_entrenamiento.json"
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(json.dumps(resultados, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"Filas de entrenamiento: {resultados['filas_de_entrenamiento']:,} · validación cruzada de {resultados['pliegues']} pliegues")
    print("Línea base, con el conjunto completo de características:")
    for fila in resultados["linea_base"]:
        print(
            f"  {NOMBRES_MODELO[fila['modelo']]:<28} captura {fila['captura_media']:.3f} · "
            f"ROC AUC {fila['roc_auc_media']:.3f} · precisión media {fila['precision_media_media']:.3f}"
        )
    print("Técnicas de características:")
    for fila in resultados["tecnicas_de_caracteristicas"]:
        print(
            f"  {NOMBRES_MODELO[fila['modelo']]:<28} {NOMBRES_CONJUNTO[fila['conjunto']]:<30} "
            f"captura {fila['captura_media']:.3f} · {fila['caracteristicas']} características"
        )
    elegido = resultados["modelo_elegido"]
    print(f"Modelo elegido: {NOMBRES_MODELO[elegido['modelo']]} · conjunto {NOMBRES_CONJUNTO[elegido['conjunto']]}")
    ajuste = resultados["ajuste_de_hiperparametros"]
    if ajuste:
        validacion = ajuste["validacion"]
        print(
            f"Ajuste de hiperparámetros: precisión media {ajuste['precision_media_antes']:.4f} antes y "
            f"{validacion['precision_media_media']:.4f} después · "
            f"{'se adopta' if ajuste['se_adopta'] else 'no se adopta'}"
        )
        print(f"Hiperparámetros encontrados: {ajuste['hiperparametros_encontrados']}")
    print(f"Modelo guardado en {resultados['archivo_del_modelo']}")
    print(f"Resultados guardados en {salida}")

    if args.mlflow:
        print(registrar_en_mlflow(resultados))


if __name__ == "__main__":
    main()
