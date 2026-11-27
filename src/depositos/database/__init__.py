"""Adquisición y carga del conjunto de datos del proyecto."""

from depositos.database.carga import (
    ARCHIVO_CSV,
    COLUMNAS,
    OBJETIVO,
    URL_ORIGEN,
    cargar_datos,
    descargar_datos,
    validar_datos,
)

__all__ = [
    "ARCHIVO_CSV",
    "COLUMNAS",
    "OBJETIVO",
    "URL_ORIGEN",
    "cargar_datos",
    "descargar_datos",
    "validar_datos",
]
