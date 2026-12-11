"""Definición de los modelos que se comparan en el proyecto."""

from __future__ import annotations

from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from depositos.preprocessing.caracteristicas import SEMILLA, crear_extractor

MODELOS = {
    "referencia": {
        "nombre": "Referencia sin modelo",
        "descripcion": "Asigna a todos los clientes la tasa de aceptación del entrenamiento",
    },
    "logistica": {
        "nombre": "Regresión logística",
        "descripcion": "Modelo lineal con regularización L2; es la línea base",
    },
    "bosque": {
        "nombre": "Bosque aleatorio",
        "descripcion": "Promedio de 300 árboles entrenados sobre muestras distintas",
    },
    "potenciacion": {
        "nombre": "Potenciación de gradiente",
        "descripcion": "Árboles en secuencia, cada uno corrige los errores de los anteriores",
    },
}

# Espacio de búsqueda de hiperparámetros del modelo de potenciación.
BUSQUEDA_POTENCIACION = {
    "modelo__learning_rate": [0.02, 0.03, 0.05, 0.08, 0.1],
    "modelo__max_iter": [100, 200, 300, 400],
    "modelo__max_leaf_nodes": [7, 15, 31],
    "modelo__min_samples_leaf": [20, 50, 100, 200],
    "modelo__l2_regularization": [0.0, 0.1, 1.0, 10.0],
}


def crear_estimador(modelo: str):
    """Devuelve el estimador de scikit-learn, sin entrenar, de un modelo."""
    if modelo == "referencia":
        return DummyClassifier(strategy="prior")
    if modelo == "logistica":
        # Regularización L2 con la fuerza por defecto de scikit-learn.
        return LogisticRegression(max_iter=2000, random_state=SEMILLA)
    if modelo == "bosque":
        return RandomForestClassifier(
            n_estimators=300, min_samples_leaf=20, n_jobs=-1, random_state=SEMILLA
        )
    if modelo == "potenciacion":
        return HistGradientBoostingClassifier(
            learning_rate=0.05, max_iter=200, random_state=SEMILLA
        )
    raise ValueError(f"Modelo desconocido: {modelo}. Opciones: {list(MODELOS)}")


def crear_flujo(modelo: str = "logistica", conjunto: str = "completo") -> Pipeline:
    """Une la extracción de características y el modelo en un solo flujo.

    El flujo completo recibe la tabla procesada, sin codificar, y devuelve
    probabilidades. Al guardarlo, el servicio de despliegue no necesita repetir
    ninguna transformación.
    """
    return Pipeline([("caracteristicas", crear_extractor(conjunto)), ("modelo", crear_estimador(modelo))])
