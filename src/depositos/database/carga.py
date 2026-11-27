"""Descarga, lectura y validación del conjunto Bank Marketing de UCI.

Origen: Moro, S., Rita, P. y Cortez, P. (2014). Bank Marketing. UCI Machine
Learning Repository. https://doi.org/10.24432/C5K306. Licencia CC BY 4.0.

El archivo publicado es un ZIP que contiene otro ZIP, ``bank-additional.zip``,
y dentro de este el CSV ``bank-additional-full.csv``, separado por punto y coma.
"""

from __future__ import annotations

import hashlib
import io
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

URL_ORIGEN = "https://archive.ics.uci.edu/static/public/222/bank+marketing.zip"
ZIP_INTERNO = "bank-additional.zip"
RUTA_EN_ZIP = "bank-additional/bank-additional-full.csv"
ARCHIVO_CSV = "bank-additional-full.csv"
ARCHIVO_MANIFIESTO = "manifiesto.json"
OBJETIVO = "y"

# Columnas esperadas y su tipo, en el orden del archivo original.
COLUMNAS = {
    "age": "int64",
    "job": "category",
    "marital": "category",
    "education": "category",
    "default": "category",
    "housing": "category",
    "loan": "category",
    "contact": "category",
    "month": "category",
    "day_of_week": "category",
    "duration": "int64",
    "campaign": "int64",
    "pdays": "int64",
    "previous": "int64",
    "poutcome": "category",
    "emp.var.rate": "float64",
    "cons.price.idx": "float64",
    "cons.conf.idx": "float64",
    "euribor3m": "float64",
    "nr.employed": "float64",
    "y": "category",
}

FILAS_ESPERADAS = 41_188


def descargar_datos(destino: str | Path = "data/raw", forzar: bool = False) -> Path:
    """Descarga el conjunto de datos y deja el CSV en ``destino``.

    Si el CSV ya existe no vuelve a descargarlo, salvo que ``forzar`` sea verdadero.
    Junto al CSV escribe un manifiesto con el origen, la fecha, el tamaño y la
    huella SHA-256 del archivo, para poder comprobar que los datos no cambiaron.

    Devuelve la ruta del CSV.
    """
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    ruta_csv = destino / ARCHIVO_CSV
    if ruta_csv.exists() and not forzar:
        return ruta_csv

    respuesta = requests.get(URL_ORIGEN, timeout=60)
    respuesta.raise_for_status()

    with zipfile.ZipFile(io.BytesIO(respuesta.content)) as externo:
        with zipfile.ZipFile(io.BytesIO(externo.read(ZIP_INTERNO))) as interno:
            contenido = interno.read(RUTA_EN_ZIP)

    ruta_csv.write_bytes(contenido)
    manifiesto = {
        "origen": URL_ORIGEN,
        "archivo": ARCHIVO_CSV,
        "descargado_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "bytes": len(contenido),
        "sha256": hashlib.sha256(contenido).hexdigest(),
    }
    (destino / ARCHIVO_MANIFIESTO).write_text(
        json.dumps(manifiesto, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return ruta_csv


def cargar_datos(ruta: str | Path = "data/raw", descargar: bool = True) -> pd.DataFrame:
    """Lee el conjunto de datos como ``DataFrame`` con los tipos definidos en ``COLUMNAS``.

    ``ruta`` puede ser la carpeta de datos crudos o el CSV. Si el archivo no existe
    y ``descargar`` es verdadero, lo descarga primero.
    """
    ruta = Path(ruta)
    ruta_csv = ruta if ruta.suffix == ".csv" else ruta / ARCHIVO_CSV
    if not ruta_csv.exists():
        if not descargar:
            raise FileNotFoundError(f"No existe {ruta_csv}. Ejecute la adquisición de datos.")
        ruta_csv = descargar_datos(ruta_csv.parent)

    datos = pd.read_csv(ruta_csv, sep=";", dtype=COLUMNAS)
    validar_datos(datos)
    return datos


def validar_datos(datos: pd.DataFrame) -> None:
    """Comprueba que los datos tienen la estructura esperada. Lanza ``ValueError`` si no."""
    errores = []
    if list(datos.columns) != list(COLUMNAS):
        errores.append(f"columnas inesperadas: {list(datos.columns)}")
    if len(datos) != FILAS_ESPERADAS:
        errores.append(f"se esperaban {FILAS_ESPERADAS} filas y hay {len(datos)}")
    if OBJETIVO in datos and set(datos[OBJETIVO].unique()) != {"yes", "no"}:
        errores.append(f"valores inesperados en el objetivo: {set(datos[OBJETIVO].unique())}")
    if datos.isna().any().any():
        errores.append("hay valores nulos; el origen codifica los faltantes como 'unknown'")
    if errores:
        raise ValueError("Datos no válidos: " + "; ".join(errores))
