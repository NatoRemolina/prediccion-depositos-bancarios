"""Adquisición de datos: descarga el conjunto Bank Marketing y muestra un resumen.

Uso, desde la raíz del repositorio:

    python scripts/data_acquisition/main.py
    python scripts/data_acquisition/main.py --destino data/raw --forzar
"""

import argparse

from depositos.database import OBJETIVO, cargar_datos, descargar_datos


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--destino", default="data/raw", help="carpeta de datos crudos")
    parser.add_argument("--forzar", action="store_true", help="descargar aunque el archivo exista")
    args = parser.parse_args()

    ruta = descargar_datos(args.destino, forzar=args.forzar)
    datos = cargar_datos(ruta)

    proporcion = datos[OBJETIVO].value_counts(normalize=True)
    print(f"Archivo: {ruta}")
    print(f"Filas: {len(datos):,} · Columnas: {datos.shape[1]}")
    print(f"Duplicados exactos: {int(datos.duplicated().sum())}")
    print(f"Clientes que aceptan el depósito: {proporcion['yes']:.2%}")
    print(datos.head().to_string())


if __name__ == "__main__":
    main()
