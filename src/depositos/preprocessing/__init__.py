"""Preprocesamiento de los datos del proyecto."""

from depositos.preprocessing.limpieza import (
    EXCLUIDAS_DEL_MODELO,
    OBJETIVO,
    dividir,
    ejecutar,
    preprocesar,
    resumir_faltantes,
    validar_preprocesado,
)

__all__ = [
    "EXCLUIDAS_DEL_MODELO",
    "OBJETIVO",
    "dividir",
    "ejecutar",
    "preprocesar",
    "resumir_faltantes",
    "validar_preprocesado",
]
