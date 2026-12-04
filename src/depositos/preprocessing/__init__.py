"""Preprocesamiento de los datos del proyecto."""

from depositos.preprocessing.limpieza import (
    EXCLUIDAS_DEL_MODELO,
    OBJETIVO,
    dividir,
    ejecutar,
    preprocesar,
    validar_preprocesado,
)

__all__ = [
    "EXCLUIDAS_DEL_MODELO",
    "OBJETIVO",
    "dividir",
    "ejecutar",
    "preprocesar",
    "validar_preprocesado",
]
