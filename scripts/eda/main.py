"""Análisis exploratorio: calcula las tablas de resumen y guarda las figuras.

Requiere haber ejecutado antes el preprocesamiento.

Uso, desde la raíz del repositorio:

    python scripts/eda/main.py
"""

import argparse
import json
from pathlib import Path

import pandas as pd

from depositos.database import cargar_datos
from depositos.visualization import (
    calidad,
    guardar_figuras,
    perfiles_repetidos,
    ranking_variables,
    resumen_numericas,
    tasa_por_categoria,
)
from depositos.visualization.eda import CATEGORICAS


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--crudos", default="data/raw", help="carpeta de datos crudos")
    parser.add_argument("--procesados", default="data/processed", help="carpeta de datos procesados")
    parser.add_argument("--figuras", default="docs/data/figuras", help="carpeta de salida de las figuras")
    args = parser.parse_args()

    procesados = Path(args.procesados)
    crudos = cargar_datos(args.crudos)
    limpios = pd.read_parquet(procesados / "depositos.parquet")
    entrenamiento = pd.read_parquet(procesados / "train.parquet")
    prueba = pd.read_parquet(procesados / "test.parquet")

    resumen = {
        "calidad": calidad(crudos),
        "perfiles_repetidos": perfiles_repetidos(limpios, entrenamiento, prueba),
        "numericas": resumen_numericas(limpios).round(4).to_dict(orient="records"),
        "categoricas": {
            c: tasa_por_categoria(limpios, c).round(2).astype({c: str}).to_dict(orient="records")
            for c in CATEGORICAS + ["contacto_previo"]
        },
        "ranking": ranking_variables(entrenamiento).round(4).to_dict(orient="records"),
        "duracion_mediana": crudos.groupby("y", observed=True)["duration"].median().to_dict(),
    }
    salida = procesados / "resumen_eda.json"
    salida.write_text(json.dumps(resumen, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    rutas = guardar_figuras(crudos, limpios, entrenamiento, args.figuras)

    print(f"Filas analizadas: {len(limpios):,} · Entrenamiento para el ranking: {len(entrenamiento):,}")
    print(f"Resumen guardado en {salida}")
    repetidos = resumen["perfiles_repetidos"]
    print(
        f"Perfiles de entrada distintos: {repetidos['perfiles_distintos']:,} · "
        f"filas de prueba con perfil ya visto en entrenamiento: "
        f"{repetidos['filas_de_prueba_con_perfil_en_entrenamiento']:,}, "
        f"{repetidos['porcentaje_de_prueba']:.2f} %"
    )
    print("Variables con mayor información mutua:")
    for fila in resumen["ranking"][:5]:
        print(f"  {fila['variable']:<16} {fila['informacion_mutua']:.4f}")
    print(f"Figuras guardadas: {len(rutas)} en {args.figuras}")


if __name__ == "__main__":
    main()
