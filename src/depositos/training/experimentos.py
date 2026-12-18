"""Experimentos de modelamiento: comparación, ajuste y entrenamiento final.

Todas las decisiones se toman con validación cruzada sobre el conjunto de
entrenamiento. El conjunto de prueba no interviene en este módulo.
"""

from __future__ import annotations

import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.model_selection import RandomizedSearchCV, StratifiedKFold

from depositos.evaluation.metricas import calcular_metricas
from depositos.models.modelos import BUSQUEDA_POTENCIACION, MODELOS, crear_flujo
from depositos.preprocessing.caracteristicas import (
    CONJUNTOS,
    SEMILLA,
    crear_extractor,
    nombres_de_caracteristicas,
    separar_entradas,
)

PLIEGUES = 5
ITERACIONES_DE_BUSQUEDA = 20
METRICA_DE_SELECCION = "captura"
ARCHIVO_MODELO = "modelo_final.joblib"


def validacion_cruzada(flujo, entradas: pd.DataFrame, objetivo: pd.Series, pliegues: int = PLIEGUES) -> dict:
    """Evalúa un flujo con validación cruzada estratificada.

    En cada pliegue el flujo completo, incluida la extracción de
    características, se ajusta solo con la parte de entrenamiento. Devuelve la
    media y la desviación de cada métrica, y el tiempo medio de ajuste.
    """
    particion = StratifiedKFold(n_splits=pliegues, shuffle=True, random_state=SEMILLA)
    por_pliegue, tiempos, caracteristicas = [], [], []
    for indices_ajuste, indices_validacion in particion.split(entradas, objetivo):
        copia = clone(flujo)
        inicio = time.perf_counter()
        copia.fit(entradas.iloc[indices_ajuste], objetivo.iloc[indices_ajuste])
        tiempos.append(time.perf_counter() - inicio)
        puntaje = copia.predict_proba(entradas.iloc[indices_validacion])[:, 1]
        por_pliegue.append(calcular_metricas(objetivo.iloc[indices_validacion], puntaje))
        caracteristicas.append(len(nombres_de_caracteristicas(copia.named_steps["caracteristicas"])))

    tabla = pd.DataFrame(por_pliegue)
    resumen = {f"{nombre}_media": float(tabla[nombre].mean()) for nombre in tabla}
    resumen.update({f"{nombre}_desviacion": float(tabla[nombre].std()) for nombre in tabla})
    # Redondeado: sin esto, cada reejecución ensucia el JSON versionado con
    # tiempos que no son un resultado del modelo.
    resumen["segundos_de_ajuste"] = round(float(np.mean(tiempos)), 2)
    resumen["caracteristicas"] = int(round(np.mean(caracteristicas)))
    return resumen


def comparar(entradas, objetivo, combinaciones: list[tuple[str, str]]) -> pd.DataFrame:
    """Evalúa una lista de pares de modelo y conjunto de características."""
    filas = []
    for modelo, conjunto in combinaciones:
        resultado = validacion_cruzada(crear_flujo(modelo, conjunto), entradas, objetivo)
        filas.append({"modelo": modelo, "conjunto": conjunto, **resultado})
    return pd.DataFrame(filas)


def elegir_mejor(tabla: pd.DataFrame) -> tuple[str, str]:
    """Elige la combinación con mayor captura; en caso de empate, mayor ROC AUC."""
    orden = tabla.sort_values(
        [f"{METRICA_DE_SELECCION}_media", "roc_auc_media"], ascending=False, kind="stable"
    )
    mejor = orden.iloc[0]
    return str(mejor["modelo"]), str(mejor["conjunto"])


def ajustar_hiperparametros(entradas, objetivo, conjunto: str, iteraciones: int = ITERACIONES_DE_BUSQUEDA):
    """Busca hiperparámetros del modelo de potenciación con validación cruzada.

    Usa búsqueda aleatoria y optimiza la precisión media, que resume la calidad
    del ordenamiento en todos los umbrales. Devuelve el objeto de búsqueda ya
    ajustado, con el mejor flujo reentrenado sobre todo el entrenamiento.
    """
    busqueda = RandomizedSearchCV(
        crear_flujo("potenciacion", conjunto),
        BUSQUEDA_POTENCIACION,
        n_iter=iteraciones,
        scoring="average_precision",
        cv=StratifiedKFold(n_splits=PLIEGUES, shuffle=True, random_state=SEMILLA),
        random_state=SEMILLA,
        n_jobs=-1,
        refit=True,
    )
    busqueda.fit(entradas, objetivo)
    return busqueda


def caracteristicas_por_conjunto(entradas: pd.DataFrame, objetivo: pd.Series) -> dict:
    """Características que deja cada conjunto al ajustarse con todo el entrenamiento.

    Sirve para documentar qué columnas conserva cada técnica de selección o
    extracción, y no solo cuántas.
    """
    return {
        conjunto: nombres_de_caracteristicas(crear_extractor(conjunto).fit(entradas, objetivo))
        for conjunto in CONJUNTOS
    }


def entrenar(entrenamiento: pd.DataFrame, destino: str | Path = "models", iteraciones: int = ITERACIONES_DE_BUSQUEDA) -> dict:
    """Ejecuta los experimentos, elige el modelo final, lo entrena y lo guarda.

    Pasos:
    1. Línea base: los cuatro modelos con el conjunto completo de características.
    2. Técnicas de características: los cinco conjuntos con el modelo lineal y
       con el de potenciación.
    3. Elección de la mejor combinación por captura en validación cruzada.
    4. Ajuste de hiperparámetros, si el elegido es el modelo de potenciación. El
       ajuste solo se adopta si mejora la precisión media en validación cruzada.
    5. Entrenamiento final con todo el conjunto de entrenamiento y guardado.
    """
    entradas, objetivo = separar_entradas(entrenamiento)

    linea_base = comparar(entradas, objetivo, [(modelo, "completo") for modelo in MODELOS])

    pares = [(m, c) for m in ("logistica", "potenciacion") for c in CONJUNTOS if c != "completo"]
    tecnicas = pd.concat(
        [linea_base[linea_base["modelo"].isin(["logistica", "potenciacion"])], comparar(entradas, objetivo, pares)],
        ignore_index=True,
    )

    candidatos = pd.concat([linea_base, tecnicas], ignore_index=True).drop_duplicates(["modelo", "conjunto"])
    modelo, conjunto = elegir_mejor(candidatos)

    ajuste = None
    if modelo == "potenciacion":
        busqueda = ajustar_hiperparametros(entradas, objetivo, conjunto, iteraciones)
        validacion = validacion_cruzada(busqueda.best_estimator_, entradas, objetivo)
        antes = candidatos[(candidatos["modelo"] == modelo) & (candidatos["conjunto"] == conjunto)].iloc[0]
        mejora = bool(validacion["precision_media_media"] > antes["precision_media_media"])
        ajuste = {
            "iteraciones": iteraciones,
            "metrica": "precision_media",
            "hiperparametros_encontrados": {k.replace("modelo__", ""): v for k, v in busqueda.best_params_.items()},
            "precision_media_antes": float(antes["precision_media_media"]),
            "validacion": validacion,
            "se_adopta": mejora,
        }
        # El ajuste solo se adopta si mejora la métrica que optimiza; si no, se
        # conserva la configuración inicial, que es más simple.
        if mejora:
            flujo = busqueda.best_estimator_
            hiperparametros = ajuste["hiperparametros_encontrados"]
        else:
            flujo = crear_flujo(modelo, conjunto).fit(entradas, objetivo)
            hiperparametros = {}
    else:
        flujo = crear_flujo(modelo, conjunto).fit(entradas, objetivo)
        hiperparametros = {}

    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    joblib.dump(flujo, destino / ARCHIVO_MODELO)

    return {
        "filas_de_entrenamiento": int(len(entrenamiento)),
        "tasa_de_aceptacion": float(objetivo.mean()),
        "pliegues": PLIEGUES,
        "linea_base": linea_base.to_dict(orient="records"),
        "tecnicas_de_caracteristicas": tecnicas.to_dict(orient="records"),
        "caracteristicas_por_conjunto": caracteristicas_por_conjunto(entradas, objetivo),
        "modelo_elegido": {
            "modelo": modelo,
            "conjunto": conjunto,
            "hiperparametros": hiperparametros,
            "caracteristicas": nombres_de_caracteristicas(flujo.named_steps["caracteristicas"]),
            "tope_de_contactos": float(
                flujo.named_steps["caracteristicas"].named_steps["ingenieria"].tope_campana_
            ),
        },
        "ajuste_de_hiperparametros": ajuste,
        "archivo_del_modelo": str(destino / ARCHIVO_MODELO),
    }
