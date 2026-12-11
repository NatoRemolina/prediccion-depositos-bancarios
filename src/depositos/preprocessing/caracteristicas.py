"""Extracción y selección de características para el modelamiento.

Todo lo que se aprende de los datos, como topes, escalas, categorías o
componentes, queda dentro de un flujo de scikit-learn. Así se ajusta solo con
los datos de entrenamiento de cada partición y la validación no se contamina.

Técnicas disponibles, que se combinan en ``CONJUNTOS``:

* Ingeniería de variables a partir de los hallazgos del análisis exploratorio.
* Codificación *one-hot* con agrupación de categorías poco frecuentes.
* Imputación y escalado de las variables numéricas.
* Extracción con componentes principales sobre los indicadores económicos.
* Selección por filtro, con información mutua.
* Selección embebida, con un modelo lineal de penalización L1.
"""

from __future__ import annotations

from functools import partial

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import PCA
from sklearn.feature_selection import SelectFromModel, SelectKBest, mutual_info_classif
from sklearn.impute import SimpleImputer
from sklearn.svm import LinearSVC
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

OBJETIVO = "y"
SEMILLA = 42

# Columnas que no son entrada del modelo.
NO_SON_ENTRADAS = ["orden", OBJETIVO]

ECONOMICAS = ["emp.var.rate", "cons.price.idx", "cons.conf.idx", "euribor3m", "nr.employed"]
NUMERICAS = ["age", "contactos_campana", "previous", "contacto_previo", "dias_desde_contacto"]
BINARIAS_CREADAS = ["edad_joven", "edad_mayor"]
CATEGORICAS = [
    "job",
    "marital",
    "education",
    "default",
    "housing",
    "loan",
    "contact",
    "month",
    "day_of_week",
    "poutcome",
]

EDAD_JOVEN = 25
EDAD_MAYOR = 60
PERCENTIL_TOPE = 0.99
SIN_CONTACTO = -1.0
FRECUENCIA_MINIMA = 50
COMPONENTES_ECONOMICOS = 2
CARACTERISTICAS_FILTRO = 20
FUERZA_L1 = 0.003


class IngenieriaDeCaracteristicas(BaseEstimator, TransformerMixin):
    """Crea variables nuevas a partir de los hallazgos del análisis exploratorio.

    * ``contactos_campana``: ``campaign`` con tope en su percentil 99. La variable
      tiene una cola larga, hasta 56 contactos, que distorsiona a los modelos
      lineales. El tope se aprende en ``fit``.
    * ``edad_joven`` y ``edad_mayor``: la aceptación es alta en los extremos de
      edad y baja en el centro. Dos indicadores permiten que un modelo lineal
      capte esa forma de U.
    """

    def fit(self, X: pd.DataFrame, y=None):
        """Aprende el tope del número de contactos con los datos de ajuste."""
        self.tope_campana_ = float(X["campaign"].quantile(PERCENTIL_TOPE))
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        """Devuelve una copia con las variables nuevas y sin ``campaign``."""
        salida = X.copy()
        salida["contactos_campana"] = salida["campaign"].clip(upper=self.tope_campana_)
        salida["edad_joven"] = (salida["age"] <= EDAD_JOVEN).astype("int8")
        salida["edad_mayor"] = (salida["age"] >= EDAD_MAYOR).astype("int8")
        return salida.drop(columns=["campaign"])


def _codificador() -> OneHotEncoder:
    """Codificador *one-hot* que agrupa las categorías poco frecuentes.

    Las categorías con menos de ``FRECUENCIA_MINIMA`` casos se reúnen en una
    sola columna, y una categoría nunca vista al predecir se trata igual.
    """
    return OneHotEncoder(
        handle_unknown="infrequent_if_exist",
        min_frequency=FRECUENCIA_MINIMA,
        sparse_output=False,
    )


def _transformador_de_columnas(economicas: str) -> ColumnTransformer:
    """Arma la codificación por grupos de columnas.

    ``economicas`` indica qué hacer con los indicadores económicos:
    ``"escalar"`` los conserva, ``"pca"`` los resume en componentes principales
    y ``"excluir"`` los deja fuera.
    """
    numericas = Pipeline(
        [
            ("imputar", SimpleImputer(strategy="constant", fill_value=SIN_CONTACTO)),
            ("escalar", StandardScaler()),
        ]
    )
    bloques = [
        ("num", numericas, NUMERICAS),
        ("bin", "passthrough", BINARIAS_CREADAS),
        ("cat", _codificador(), CATEGORICAS),
    ]
    if economicas == "escalar":
        bloques.append(("eco", StandardScaler(), ECONOMICAS))
    elif economicas == "pca":
        componentes = Pipeline(
            [
                ("escalar", StandardScaler()),
                ("pca", PCA(n_components=COMPONENTES_ECONOMICOS, random_state=SEMILLA)),
            ]
        )
        bloques.append(("eco", componentes, ECONOMICAS))
    elif economicas != "excluir":
        raise ValueError(f"Opción no válida para los indicadores económicos: {economicas}")
    return ColumnTransformer(bloques, remainder="drop")


def _selector_por_filtro() -> SelectKBest:
    """Selección por filtro: conserva las características con mayor información mutua."""
    puntaje = partial(mutual_info_classif, random_state=SEMILLA)
    return SelectKBest(puntaje, k=CARACTERISTICAS_FILTRO)


def _selector_embebido() -> SelectFromModel:
    """Selección embebida: conserva lo que un modelo lineal con penalización L1 no anula."""
    modelo = LinearSVC(
        penalty="l1", dual=False, C=FUERZA_L1, class_weight="balanced", random_state=SEMILLA, max_iter=5000
    )
    return SelectFromModel(modelo)


# Cada conjunto es una combinación de técnicas que se compara en los experimentos.
CONJUNTOS = {
    "completo": {
        "descripcion": "Ingeniería de variables, codificación y escalado de todas las variables",
        "economicas": "escalar",
        "selector": None,
    },
    "pca_economicos": {
        "descripcion": "Los cinco indicadores económicos resumidos en dos componentes principales",
        "economicas": "pca",
        "selector": None,
    },
    "filtro_informacion_mutua": {
        "descripcion": f"Las {CARACTERISTICAS_FILTRO} características con mayor información mutua",
        "economicas": "escalar",
        "selector": _selector_por_filtro,
    },
    "embebido_l1": {
        "descripcion": "Características con coeficiente distinto de cero en un modelo lineal con penalización L1",
        "economicas": "escalar",
        "selector": _selector_embebido,
    },
    "sin_economicos": {
        "descripcion": "Sin los indicadores económicos: solo datos del cliente, del contacto y del historial",
        "economicas": "excluir",
        "selector": None,
    },
}


def crear_extractor(conjunto: str = "completo") -> Pipeline:
    """Devuelve el flujo de extracción y selección de características de un conjunto."""
    if conjunto not in CONJUNTOS:
        raise ValueError(f"Conjunto desconocido: {conjunto}. Opciones: {list(CONJUNTOS)}")
    configuracion = CONJUNTOS[conjunto]
    pasos = [
        ("ingenieria", IngenieriaDeCaracteristicas()),
        ("columnas", _transformador_de_columnas(configuracion["economicas"])),
    ]
    if configuracion["selector"] is not None:
        pasos.append(("seleccion", configuracion["selector"]()))
    return Pipeline(pasos)


def separar_entradas(datos: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Separa las variables de entrada del objetivo."""
    entradas = datos.drop(columns=[c for c in NO_SON_ENTRADAS if c in datos.columns])
    return entradas, datos[OBJETIVO]


def nombres_de_caracteristicas(extractor: Pipeline) -> list[str]:
    """Nombres de las características que produce un extractor ya ajustado."""
    nombres = np.asarray(extractor.named_steps["columnas"].get_feature_names_out())
    if "seleccion" in extractor.named_steps:
        nombres = nombres[extractor.named_steps["seleccion"].get_support()]
    return [n.split("__", 1)[1] for n in nombres]
