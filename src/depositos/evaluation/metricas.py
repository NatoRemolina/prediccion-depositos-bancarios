"""Métricas de evaluación del proyecto.

El modelo se usa para ordenar clientes y llamar primero a los de mayor
puntaje. Por eso las métricas principales miden la calidad del ordenamiento y
no la exactitud, que con un 11 % de aceptaciones resulta engañosa.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score

FRACCION_CONTACTADA = 0.20


def captura_en_el_tope(y_real, puntaje, fraccion: float = FRACCION_CONTACTADA) -> float:
    """Proporción de las aceptaciones que quedan en la fracción mejor puntuada.

    Responde la pregunta de negocio: si solo se llama al 20 % de clientes con
    mayor puntaje, ¿qué parte de quienes aceptarían queda dentro de la lista?
    """
    y_real = np.asarray(y_real)
    puntaje = np.asarray(puntaje)
    cantidad = max(1, int(round(len(puntaje) * fraccion)))
    mejores = np.argsort(-puntaje, kind="stable")[:cantidad]
    return float(y_real[mejores].sum() / max(1, y_real.sum()))


def calcular_metricas(y_real, puntaje, fraccion: float = FRACCION_CONTACTADA) -> dict:
    """Calcula las métricas de un modelo a partir de sus puntajes.

    * ``roc_auc``: probabilidad de que una aceptación reciba más puntaje que un
      rechazo. Vale 0,5 al azar y 1 con un ordenamiento perfecto.
    * ``precision_media``: área bajo la curva de precisión y exhaustividad. Su
      valor al azar es la tasa de aceptación.
    * ``captura``: aceptaciones dentro de la fracción mejor puntuada.
    * ``lift``: cuántas veces mejora esa lista frente a llamar al azar.
    * ``brier``: error cuadrático de las probabilidades; menor es mejor.
    """
    captura = captura_en_el_tope(y_real, puntaje, fraccion)
    return {
        "roc_auc": float(roc_auc_score(y_real, puntaje)),
        "precision_media": float(average_precision_score(y_real, puntaje)),
        "captura": captura,
        "lift": captura / fraccion,
        "brier": float(brier_score_loss(y_real, np.clip(puntaje, 0, 1))),
    }


def tabla_por_deciles(y_real, puntaje) -> pd.DataFrame:
    """Divide los clientes en diez grupos por puntaje y resume cada uno.

    El decil 1 reúne al 10 % con mayor puntaje. La tabla muestra la tasa de
    aceptación de cada grupo y la captura acumulada al recorrer la lista.
    """
    tabla = pd.DataFrame({"y": np.asarray(y_real), "puntaje": np.asarray(puntaje)})
    tabla = tabla.sort_values("puntaje", ascending=False, kind="stable").reset_index(drop=True)
    tabla["decil"] = (np.arange(len(tabla)) * 10 // len(tabla)) + 1
    resumen = tabla.groupby("decil").agg(
        clientes=("y", "size"),
        aceptaciones=("y", "sum"),
        tasa=("y", "mean"),
        puntaje_medio=("puntaje", "mean"),
    )
    resumen["tasa"] = resumen["tasa"] * 100
    resumen["captura_acumulada"] = resumen["aceptaciones"].cumsum() / tabla["y"].sum() * 100
    resumen["lift"] = resumen["tasa"] / (tabla["y"].mean() * 100)
    return resumen.reset_index()


def intervalo_bootstrap(y_real, puntaje, repeticiones: int = 500, semilla: int = 42) -> dict:
    """Intervalos del 95 % de las métricas, remuestreando los clientes con reemplazo."""
    y_real = np.asarray(y_real)
    puntaje = np.asarray(puntaje)
    generador = np.random.default_rng(semilla)
    muestras = {"roc_auc": [], "precision_media": [], "captura": []}
    for _ in range(repeticiones):
        indices = generador.integers(0, len(y_real), len(y_real))
        if y_real[indices].min() == y_real[indices].max():
            continue
        metricas = calcular_metricas(y_real[indices], puntaje[indices])
        for nombre in muestras:
            muestras[nombre].append(metricas[nombre])
    return {
        nombre: [float(np.percentile(valores, 2.5)), float(np.percentile(valores, 97.5))]
        for nombre, valores in muestras.items()
    }
