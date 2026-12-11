"""Evaluación del modelo final sobre datos que no participaron en su construcción."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.inspection import permutation_importance

from depositos.evaluation.metricas import calcular_metricas, intervalo_bootstrap, tabla_por_deciles
from depositos.models.modelos import crear_flujo
from depositos.preprocessing.caracteristicas import SEMILLA, separar_entradas

# Criterios de éxito definidos en el marco de proyecto.
CRITERIOS = {"roc_auc": 0.75, "captura": 0.50, "lift": 2.5}
PROPORCION_TEMPORAL = 0.8


def _perfil(entradas: pd.DataFrame) -> pd.Series:
    return pd.util.hash_pandas_object(entradas.astype(str), index=False)


def evaluar_en_prueba(flujo, entrenamiento: pd.DataFrame, prueba: pd.DataFrame) -> dict:
    """Mide el modelo final sobre el conjunto de prueba, una sola vez.

    Además de las métricas globales devuelve sus intervalos de confianza, la
    tabla por deciles, el cumplimiento de los criterios de éxito y las métricas
    sobre los clientes de prueba cuyo perfil no aparece en el entrenamiento.
    """
    entradas_ajuste, _ = separar_entradas(entrenamiento)
    entradas, objetivo = separar_entradas(prueba)
    puntaje = flujo.predict_proba(entradas)[:, 1]
    metricas = calcular_metricas(objetivo, puntaje)

    no_vistos = ~_perfil(entradas).isin(set(_perfil(entradas_ajuste))).to_numpy()
    return {
        "filas": int(len(prueba)),
        "tasa_de_aceptacion": float(objetivo.mean()),
        "metricas": metricas,
        "intervalos": intervalo_bootstrap(objetivo, puntaje),
        "criterios": {
            nombre: {"meta": meta, "valor": metricas[nombre], "cumple": bool(metricas[nombre] >= meta)}
            for nombre, meta in CRITERIOS.items()
        },
        "deciles": tabla_por_deciles(objetivo, puntaje).round(4).to_dict(orient="records"),
        "perfiles_no_vistos": {
            "filas": int(no_vistos.sum()),
            "metricas": calcular_metricas(objetivo[no_vistos], puntaje[no_vistos]),
        },
    }


def importancia_por_permutacion(flujo, prueba: pd.DataFrame, repeticiones: int = 5) -> pd.DataFrame:
    """Cuánto cae el ROC AUC al desordenar cada variable de entrada.

    Se mide sobre las variables originales, antes de codificarlas, de modo que
    el resultado se lee por variable y no por columna codificada.
    """
    entradas, objetivo = separar_entradas(prueba)
    resultado = permutation_importance(
        flujo, entradas, objetivo, scoring="roc_auc", n_repeats=repeticiones, random_state=SEMILLA, n_jobs=-1
    )
    tabla = pd.DataFrame(
        {
            "variable": entradas.columns,
            "caida_media": resultado.importances_mean,
            "desviacion": resultado.importances_std,
        }
    )
    return tabla.sort_values("caida_media", ascending=False).reset_index(drop=True)


def evaluacion_temporal(datos: pd.DataFrame, combinaciones: dict[str, object]) -> pd.DataFrame:
    """Entrena con los contactos más antiguos y evalúa con los más recientes.

    El archivo está en orden cronológico y la tasa de aceptación cambia mucho
    con el tiempo. Esta prueba simula el uso real, en el que el modelo se
    entrena con el pasado y se aplica al futuro. ``combinaciones`` asocia un
    nombre con un flujo sin entrenar.

    Es un protocolo aparte: no interviene en la elección del modelo.
    """
    ordenado = datos.sort_values("orden").reset_index(drop=True)
    corte = int(len(ordenado) * PROPORCION_TEMPORAL)
    pasado, futuro = ordenado.iloc[:corte], ordenado.iloc[corte:]
    entradas_pasado, objetivo_pasado = separar_entradas(pasado)
    entradas_futuro, objetivo_futuro = separar_entradas(futuro)

    filas = []
    for nombre, flujo in combinaciones.items():
        modelo = clone(flujo).fit(entradas_pasado, objetivo_pasado)
        puntaje = modelo.predict_proba(entradas_futuro)[:, 1]
        filas.append(
            {
                "combinacion": nombre,
                "filas_pasado": int(len(pasado)),
                "filas_futuro": int(len(futuro)),
                "tasa_pasado": float(objetivo_pasado.mean()),
                "tasa_futuro": float(objetivo_futuro.mean()),
                **calcular_metricas(objetivo_futuro, puntaje),
            }
        )
    return pd.DataFrame(filas)


def flujos_para_prueba_temporal(modelo: str, conjunto: str, hiperparametros: dict) -> dict:
    """Arma las combinaciones que se comparan en la prueba temporal."""
    elegido = crear_flujo(modelo, conjunto)
    if hiperparametros:
        elegido.set_params(**{f"modelo__{k}": v for k, v in hiperparametros.items()})
    sin_economicos = crear_flujo(modelo, "sin_economicos")
    if hiperparametros:
        sin_economicos.set_params(**{f"modelo__{k}": v for k, v in hiperparametros.items()})
    return {
        "Modelo elegido": elegido,
        "Mismo modelo sin indicadores económicos": sin_economicos,
        "Regresión logística completa": crear_flujo("logistica", "completo"),
        "Regresión logística sin indicadores económicos": crear_flujo("logistica", "sin_economicos"),
        "Referencia sin modelo": crear_flujo("referencia", "completo"),
    }


def curva_de_ganancia(y_real, puntaje) -> pd.DataFrame:
    """Aceptaciones capturadas según el porcentaje de clientes contactados."""
    y_real = np.asarray(y_real)
    orden = np.argsort(-np.asarray(puntaje), kind="stable")
    acumulado = np.cumsum(y_real[orden]) / y_real.sum() * 100
    contactados = np.arange(1, len(y_real) + 1) / len(y_real) * 100
    puntos = np.linspace(0, len(y_real) - 1, 101).astype(int)
    return pd.DataFrame({"contactados": contactados[puntos], "capturadas": acumulado[puntos]})
