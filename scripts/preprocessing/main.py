"""Preprocesamiento: limpia los datos crudos, los divide y los guarda en data/processed.

Uso, desde la raíz del repositorio:

    python scripts/preprocessing/main.py
    python scripts/preprocessing/main.py --origen data/raw --destino data/processed
"""

import argparse

from depositos.database import cargar_datos
from depositos.preprocessing import ejecutar


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--origen", default="data/raw", help="carpeta de datos crudos")
    parser.add_argument("--destino", default="data/processed", help="carpeta de datos procesados")
    args = parser.parse_args()

    datos = cargar_datos(args.origen)
    resumen = ejecutar(datos, args.destino)
    particion = resumen["particion"]

    print(f"Filas crudas: {resumen['filas_crudas']:,}")
    print(f"Duplicados eliminados: {resumen['duplicados_eliminados']}")
    print(f"Filas limpias: {resumen['filas_limpias']:,} · Columnas: {len(resumen['columnas'])}")
    print(f"Columnas eliminadas: {', '.join(resumen['columnas_eliminadas'])}")
    print(f"Columnas nuevas: {', '.join(resumen['columnas_nuevas'])}")
    print(f"Tasa de aceptación: {resumen['tasa_aceptacion']:.2%}")
    print("Faltantes conservados, por columna:")
    for columna, conteo in resumen["faltantes"].items():
        filas = conteo["celdas_vacias"] + conteo["valor_unknown"]
        print(f"  {columna:<20} {filas:>6,} filas · {conteo['porcentaje']:.2f} %")
    print(
        f"Entrenamiento: {particion['filas_entrenamiento']:,} filas, "
        f"{particion['tasa_entrenamiento']:.2%} de aceptación"
    )
    print(
        f"Prueba: {particion['filas_prueba']:,} filas, "
        f"{particion['tasa_prueba']:.2%} de aceptación"
    )
    print(f"Archivos guardados en {args.destino}")


if __name__ == "__main__":
    main()
