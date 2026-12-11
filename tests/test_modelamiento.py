"""Pruebas de la extracción de características, las métricas y los flujos de modelamiento."""

import numpy as np
import pandas as pd
import pytest

from depositos.database.carga import COLUMNAS
from depositos.evaluation import calcular_metricas, captura_en_el_tope, tabla_por_deciles
from depositos.models import MODELOS, crear_flujo
from depositos.preprocessing import preprocesar
from depositos.preprocessing.caracteristicas import (
    CONJUNTOS,
    IngenieriaDeCaracteristicas,
    crear_extractor,
    nombres_de_caracteristicas,
    separar_entradas,
)


@pytest.fixture(scope="module")
def procesados() -> pd.DataFrame:
    """600 contactos sintéticos ya preprocesados, con una señal simple en ``euribor3m``."""
    rng = np.random.default_rng(0)
    n = 600
    euribor = rng.choice([4.857, 1.299, 0.9], n)
    acepta = rng.random(n) < np.where(euribor < 2, 0.5, 0.1)
    crudos = pd.DataFrame(
        {
            "age": rng.integers(18, 90, n),
            "job": rng.choice(["admin.", "student", "retired", "unknown"], n),
            "marital": rng.choice(["married", "single"], n),
            "education": rng.choice(["basic.4y", "high.school", "university.degree", "unknown"], n),
            "default": rng.choice(["no", "unknown"], n),
            "housing": rng.choice(["yes", "no"], n),
            "loan": rng.choice(["yes", "no"], n),
            "contact": rng.choice(["cellular", "telephone"], n),
            "month": rng.choice(["mar", "may", "nov"], n),
            "day_of_week": rng.choice(["mon", "tue", "fri"], n),
            "duration": rng.integers(0, 1000, n),
            "campaign": rng.integers(1, 40, n),
            "pdays": rng.choice([999, 3, 6], n, p=[0.9, 0.05, 0.05]),
            "previous": rng.integers(0, 3, n),
            "poutcome": rng.choice(["nonexistent", "failure", "success"], n),
            "emp.var.rate": rng.choice([1.1, -1.8], n),
            "cons.price.idx": rng.choice([93.994, 92.893], n),
            "cons.conf.idx": rng.choice([-36.4, -46.2], n),
            "euribor3m": euribor,
            "nr.employed": rng.choice([5191.0, 5099.1], n),
            "y": np.where(acepta, "yes", "no"),
        }
    ).astype(COLUMNAS)
    return preprocesar(crudos)


def test_la_ingenieria_aprende_el_tope_solo_del_ajuste(procesados):
    entradas, _ = separar_entradas(procesados)
    mitad = entradas.iloc[:300]
    transformador = IngenieriaDeCaracteristicas().fit(mitad)
    assert transformador.tope_campana_ == mitad["campaign"].quantile(0.99)
    salida = transformador.transform(entradas)
    assert salida["contactos_campana"].max() <= transformador.tope_campana_
    assert "campaign" not in salida.columns
    assert set(salida["edad_joven"].unique()) <= {0, 1}
    assert (salida["edad_mayor"] == (entradas["age"] >= 60)).all()


@pytest.mark.parametrize("conjunto", list(CONJUNTOS))
def test_cada_conjunto_produce_una_matriz_numerica_sin_vacios(procesados, conjunto):
    entradas, objetivo = separar_entradas(procesados)
    extractor = crear_extractor(conjunto).fit(entradas, objetivo)
    matriz = extractor.transform(entradas)
    assert matriz.shape[0] == len(entradas)
    assert matriz.shape[1] == len(nombres_de_caracteristicas(extractor))
    assert np.isfinite(np.asarray(matriz, dtype=float)).all()


def test_las_tecnicas_cambian_el_numero_de_caracteristicas(procesados):
    entradas, objetivo = separar_entradas(procesados)
    cantidad = {c: crear_extractor(c).fit(entradas, objetivo).transform(entradas).shape[1] for c in CONJUNTOS}
    assert cantidad["pca_economicos"] == cantidad["completo"] - 3
    assert cantidad["sin_economicos"] == cantidad["completo"] - 5
    assert cantidad["filtro_informacion_mutua"] == 20
    assert cantidad["embebido_l1"] < cantidad["completo"]


def test_el_objetivo_y_el_orden_no_entran_al_modelo(procesados):
    entradas, _ = separar_entradas(procesados)
    assert "y" not in entradas.columns
    assert "orden" not in entradas.columns
    assert "duration" not in entradas.columns


@pytest.mark.parametrize("modelo", list(MODELOS))
def test_cada_modelo_entrena_y_devuelve_probabilidades(procesados, modelo):
    entradas, objetivo = separar_entradas(procesados)
    flujo = crear_flujo(modelo, "completo").fit(entradas.iloc[:400], objetivo.iloc[:400])
    puntaje = flujo.predict_proba(entradas.iloc[400:])[:, 1]
    assert puntaje.shape == (200,)
    assert ((puntaje >= 0) & (puntaje <= 1)).all()


def test_un_modelo_supera_a_la_referencia_cuando_hay_senal(procesados):
    entradas, objetivo = separar_entradas(procesados)
    ajuste, validacion = slice(0, 400), slice(400, 600)
    resultados = {}
    for modelo in ("referencia", "logistica"):
        flujo = crear_flujo(modelo, "completo").fit(entradas.iloc[ajuste], objetivo.iloc[ajuste])
        resultados[modelo] = calcular_metricas(objetivo.iloc[validacion], flujo.predict_proba(entradas.iloc[validacion])[:, 1])
    assert resultados["referencia"]["roc_auc"] == 0.5
    assert resultados["logistica"]["roc_auc"] > 0.6


def test_captura_en_casos_conocidos():
    y = np.array([1, 1, 0, 0, 0, 0, 0, 0, 0, 0])
    perfecto = np.linspace(1, 0, 10)
    assert captura_en_el_tope(y, perfecto, 0.2) == 1.0
    assert captura_en_el_tope(y, perfecto[::-1], 0.2) == 0.0
    metricas = calcular_metricas(y, perfecto)
    assert metricas["roc_auc"] == 1.0
    assert metricas["lift"] == 5.0


def test_tabla_por_deciles_cuadra_con_los_totales():
    rng = np.random.default_rng(1)
    y = rng.integers(0, 2, 1000)
    tabla = tabla_por_deciles(y, rng.random(1000))
    assert len(tabla) == 10
    assert tabla["clientes"].sum() == 1000
    assert tabla["aceptaciones"].sum() == y.sum()
    assert tabla["captura_acumulada"].iloc[-1] == pytest.approx(100)
