"""Pruebas del preprocesamiento sobre una tabla pequeña, sin descargar datos."""

import numpy as np
import pandas as pd
import pytest

from depositos.database.carga import COLUMNAS
from depositos.preprocessing import (
    dividir,
    preprocesar,
    resumir_faltantes,
    validar_preprocesado,
)


@pytest.fixture
def crudos() -> pd.DataFrame:
    """200 contactos sintéticos con la estructura del archivo original."""
    rng = np.random.default_rng(0)
    n = 200
    datos = pd.DataFrame(
        {
            "age": rng.integers(18, 90, n),
            "job": rng.choice(["admin.", "student", "unknown"], n),
            "marital": rng.choice(["married", "single"], n),
            "education": rng.choice(["basic.4y", "high.school", "university.degree", "unknown"], n),
            "default": rng.choice(["no", "unknown"], n),
            "housing": rng.choice(["yes", "no"], n),
            "loan": rng.choice(["yes", "no"], n),
            "contact": rng.choice(["cellular", "telephone"], n),
            "month": rng.choice(["mar", "may", "nov"], n),
            "day_of_week": rng.choice(["mon", "tue", "fri"], n),
            "duration": rng.integers(0, 1000, n),
            "campaign": rng.integers(1, 10, n),
            "pdays": rng.choice([999, 3, 6], n, p=[0.9, 0.05, 0.05]),
            "previous": rng.integers(0, 3, n),
            "poutcome": rng.choice(["nonexistent", "failure", "success"], n),
            "emp.var.rate": rng.choice([1.1, -1.8], n),
            "cons.price.idx": rng.choice([93.994, 92.893], n),
            "cons.conf.idx": rng.choice([-36.4, -46.2], n),
            "euribor3m": rng.choice([4.857, 1.299], n),
            "nr.employed": rng.choice([5191.0, 5099.1], n),
            "y": rng.choice(["no", "yes"], n, p=[0.8, 0.2]),
        }
    )
    datos = pd.concat([datos, datos.iloc[:5]], ignore_index=True)  # 5 duplicados exactos
    return datos.astype(COLUMNAS)


def test_elimina_duplicados_y_conserva_la_primera_aparicion(crudos):
    limpio = preprocesar(crudos)
    assert len(limpio) == 200
    assert limpio["orden"].tolist() == list(range(200))


def test_no_modifica_los_datos_de_entrada(crudos):
    copia = crudos.copy()
    preprocesar(crudos)
    pd.testing.assert_frame_equal(crudos, copia)


def test_elimina_la_fuga_de_informacion(crudos):
    limpio = preprocesar(crudos)
    assert "duration" not in limpio.columns
    assert "pdays" not in limpio.columns


def test_separa_pdays_en_indicador_y_dias(crudos):
    limpio = preprocesar(crudos)
    original = crudos.iloc[:200]
    hubo_contacto = (original["pdays"] != 999).to_numpy()
    assert (limpio["contacto_previo"].to_numpy() == hubo_contacto).all()
    assert limpio.loc[~hubo_contacto, "dias_desde_contacto"].isna().all()
    assert (
        limpio.loc[hubo_contacto, "dias_desde_contacto"].to_numpy()
        == original.loc[hubo_contacto, "pdays"].to_numpy()
    ).all()


def test_objetivo_binario_y_al_final(crudos):
    limpio = preprocesar(crudos)
    assert set(limpio["y"].unique()) <= {0, 1}
    assert limpio.columns[-1] == "y"
    assert limpio["y"].sum() == (crudos.iloc[:200]["y"] == "yes").sum()


def test_categorias_ordenadas_sin_perder_valores(crudos):
    limpio = preprocesar(crudos)
    for columna in ["month", "day_of_week", "education"]:
        assert limpio[columna].cat.ordered
        assert limpio[columna].notna().all()
    assert list(limpio["month"].cat.categories[:3]) == ["mar", "apr", "may"]


def test_validacion_acepta_el_resultado_y_rechaza_una_fuga(crudos):
    limpio = preprocesar(crudos)
    validar_preprocesado(limpio)
    with pytest.raises(ValueError):
        validar_preprocesado(limpio.assign(duration=1))


def test_faltantes_se_conservan_y_se_cuentan(crudos):
    limpio = preprocesar(crudos)
    faltantes = resumir_faltantes(limpio)
    assert faltantes["default"]["valor_unknown"] == (crudos.iloc[:200]["default"] == "unknown").sum()
    assert faltantes["dias_desde_contacto"]["celdas_vacias"] == (limpio["contacto_previo"] == 0).sum()
    assert "age" not in faltantes


def test_particion_disjunta_estratificada_y_reproducible(crudos):
    limpio = preprocesar(crudos)
    entrenamiento, prueba = dividir(limpio)
    assert len(entrenamiento) + len(prueba) == len(limpio)
    assert not set(entrenamiento["orden"]) & set(prueba["orden"])
    assert abs(entrenamiento["y"].mean() - prueba["y"].mean()) < 0.03
    otra_vez, _ = dividir(limpio)
    assert entrenamiento["orden"].tolist() == otra_vez["orden"].tolist()
