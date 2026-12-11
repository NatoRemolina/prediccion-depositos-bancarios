"""Evaluación: mide el modelo final sobre la prueba y genera las figuras de los reportes.

Requiere haber ejecutado antes el entrenamiento. El conjunto de prueba se usa
aquí por primera y única vez.

Uso, desde la raíz del repositorio:

    python scripts/evaluation/main.py
"""

import argparse
import json
from pathlib import Path

import joblib
import pandas as pd

from depositos.evaluation import (
    curva_de_ganancia,
    evaluacion_temporal,
    evaluar_en_prueba,
    flujos_para_prueba_temporal,
    importancia_por_permutacion,
)
from depositos.preprocessing.caracteristicas import separar_entradas
from depositos.visualization import modelos as figuras


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--procesados", default="data/processed", help="carpeta de datos procesados")
    parser.add_argument("--modelos", default="models", help="carpeta del modelo final")
    parser.add_argument("--reportes", default="docs/modeling", help="carpeta de resultados y figuras")
    args = parser.parse_args()

    procesados, reportes = Path(args.procesados), Path(args.reportes)
    entrenamiento = pd.read_parquet(procesados / "train.parquet")
    prueba = pd.read_parquet(procesados / "test.parquet")
    limpios = pd.read_parquet(procesados / "depositos.parquet")
    flujo = joblib.load(Path(args.modelos) / "modelo_final.joblib")
    experimentos = json.loads((reportes / "resultados_entrenamiento.json").read_text(encoding="utf-8"))
    elegido = experimentos["modelo_elegido"]

    en_prueba = evaluar_en_prueba(flujo, entrenamiento, prueba)
    importancia = importancia_por_permutacion(flujo, prueba)
    temporal = evaluacion_temporal(
        limpios, flujos_para_prueba_temporal(elegido["modelo"], elegido["conjunto"], elegido["hiperparametros"])
    )

    resultados = {
        "prueba": en_prueba,
        "importancia": importancia.round(5).to_dict(orient="records"),
        "temporal": temporal.round(5).to_dict(orient="records"),
    }
    salida = reportes / "resultados_evaluacion.json"
    salida.write_text(json.dumps(resultados, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    entradas, objetivo = separar_entradas(prueba)
    puntaje = flujo.predict_proba(entradas)[:, 1]
    rutas = figuras.guardar(
        {
            "01_linea_base.png": figuras.figura_linea_base(pd.DataFrame(experimentos["linea_base"])),
            "02_tecnicas.png": figuras.figura_tecnicas(pd.DataFrame(experimentos["tecnicas_de_caracteristicas"])),
            "03_ganancia.png": figuras.figura_ganancia(
                curva_de_ganancia(objetivo, puntaje), en_prueba["metricas"]["captura"]
            ),
            "04_deciles.png": figuras.figura_deciles(pd.DataFrame(en_prueba["deciles"]), en_prueba["tasa_de_aceptacion"]),
            "05_importancia.png": figuras.figura_importancia(importancia),
            "06_temporal.png": figuras.figura_temporal(en_prueba["metricas"], temporal),
        },
        reportes / "figuras",
    )

    metricas = en_prueba["metricas"]
    print(f"Conjunto de prueba: {en_prueba['filas']:,} clientes, {en_prueba['tasa_de_aceptacion']:.2%} de aceptación")
    print(
        f"ROC AUC {metricas['roc_auc']:.3f} · precisión media {metricas['precision_media']:.3f} · "
        f"captura {metricas['captura']:.3f} · lift {metricas['lift']:.2f}"
    )
    print("Criterios de éxito:")
    for nombre, criterio in en_prueba["criterios"].items():
        estado = "cumple" if criterio["cumple"] else "no cumple"
        print(f"  {nombre:<8} meta {criterio['meta']:.2f} · valor {criterio['valor']:.3f} · {estado}")
    no_vistos = en_prueba["perfiles_no_vistos"]
    print(
        f"Perfiles no vistos en entrenamiento: {no_vistos['filas']:,} clientes · "
        f"ROC AUC {no_vistos['metricas']['roc_auc']:.3f} · captura {no_vistos['metricas']['captura']:.3f}"
    )
    print("Prueba temporal, ROC AUC sobre el 20 % más reciente:")
    for fila in resultados["temporal"]:
        print(f"  {fila['combinacion']:<48} {fila['roc_auc']:.3f} · captura {fila['captura']:.3f}")
    print(f"Resultados guardados en {salida} · figuras: {len(rutas)}")


if __name__ == "__main__":
    main()
