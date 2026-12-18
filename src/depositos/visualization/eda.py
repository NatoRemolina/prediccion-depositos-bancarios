"""Análisis exploratorio: tablas de resumen y figuras del conjunto Bank Marketing."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from depositos.visualization.modelos import coma, formato_miles
import numpy as np
import pandas as pd
from sklearn.feature_selection import mutual_info_classif

OBJETIVO = "y"
AZUL, NARANJA, GRIS = "#2a78d6", "#eb6834", "#5b6470"
NO_SON_ENTRADAS = ["orden", OBJETIVO]

NUMERICAS = [
    "age",
    "campaign",
    "previous",
    "emp.var.rate",
    "cons.price.idx",
    "cons.conf.idx",
    "euribor3m",
    "nr.employed",
]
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


# --------------------------------------------------------------------------- tablas


def calidad(crudos: pd.DataFrame) -> dict:
    """Resume la calidad de los datos crudos: nulos, faltantes, duplicados y extremos."""
    categoricas = crudos.select_dtypes("category")
    desconocidos = (categoricas == "unknown").sum()
    desconocidos = desconocidos[desconocidos > 0].sort_values(ascending=False)

    extremos = {}
    for columna in ["age", "duration", "campaign", "previous"]:
        serie = crudos[columna]
        q1, q3 = serie.quantile([0.25, 0.75])
        limite = q3 + 1.5 * (q3 - q1)
        extremos[columna] = {
            "limite_superior": float(limite),
            "filas": int((serie > limite).sum()),
            "porcentaje": round(float((serie > limite).mean() * 100), 2),
            "maximo": float(serie.max()),
        }

    return {
        "celdas_vacias": int(crudos.isna().sum().sum()),
        "duplicados_exactos": int(crudos.duplicated().sum()),
        "desconocidos": {
            c: {"filas": int(v), "porcentaje": round(float(v / len(crudos) * 100), 2)}
            for c, v in desconocidos.items()
        },
        "extremos": extremos,
        "duracion_cero": int((crudos["duration"] == 0).sum()),
    }


def perfiles_repetidos(datos: pd.DataFrame, entrenamiento: pd.DataFrame, prueba: pd.DataFrame) -> dict:
    """Mide cuántos contactos comparten exactamente las mismas variables de entrada.

    Sin ``duration``, dos llamadas a clientes con el mismo perfil en el mismo
    periodo son indistinguibles para el modelo. Interesa por dos razones: los
    perfiles con resultados contradictorios ponen un techo a lo que cualquier
    modelo puede acertar, y los perfiles presentes a la vez en entrenamiento y
    prueba pueden favorecer a los modelos que memorizan.
    """
    entradas = [c for c in datos.columns if c not in NO_SON_ENTRADAS]
    huella = lambda tabla: pd.util.hash_pandas_object(tabla[entradas].astype(str), index=False)

    grupos = datos.assign(_perfil=huella(datos).values).groupby("_perfil")[OBJETIVO].agg(["size", "mean"])
    repetidos = grupos[grupos["size"] > 1]
    contradictorios = repetidos[(repetidos["mean"] > 0) & (repetidos["mean"] < 1)]
    vistas = huella(prueba).isin(set(huella(entrenamiento)))

    return {
        "perfiles_distintos": int(len(grupos)),
        "perfiles_repetidos": int(len(repetidos)),
        "filas_en_perfiles_repetidos": int(repetidos["size"].sum()),
        "perfiles_contradictorios": int(len(contradictorios)),
        "filas_en_perfiles_contradictorios": int(contradictorios["size"].sum()),
        "filas_de_prueba_con_perfil_en_entrenamiento": int(vistas.sum()),
        "porcentaje_de_prueba": round(float(vistas.mean() * 100), 2),
    }


def tasa_por_categoria(datos: pd.DataFrame, columna: str) -> pd.DataFrame:
    """Número de contactos y tasa de aceptación de cada valor de una variable."""
    tabla = (
        datos.groupby(columna, observed=True)[OBJETIVO]
        .agg(contactos="size", aceptaciones="sum", tasa="mean")
        .reset_index()
    )
    tabla["porcentaje_contactos"] = tabla["contactos"] / len(datos) * 100
    tabla["tasa"] = tabla["tasa"] * 100
    return tabla


def resumen_numericas(datos: pd.DataFrame) -> pd.DataFrame:
    """Estadísticas de las numéricas y su media según el resultado."""
    filas = []
    for columna in NUMERICAS:
        serie = datos[columna]
        filas.append(
            {
                "variable": columna,
                "minimo": serie.min(),
                "mediana": serie.median(),
                "media": serie.mean(),
                "maximo": serie.max(),
                "media_no_acepta": serie[datos[OBJETIVO] == 0].mean(),
                "media_acepta": serie[datos[OBJETIVO] == 1].mean(),
                "correlacion_con_y": serie.corr(datos[OBJETIVO]),
            }
        )
    return pd.DataFrame(filas)


def ranking_variables(entrenamiento: pd.DataFrame, semilla: int = 0) -> pd.DataFrame:
    """Ordena las variables por información mutua con el objetivo.

    Se calcula solo con el entrenamiento, para que la prueba no influya en
    ninguna decisión. Las categóricas se pasan como códigos enteros y se marcan
    como discretas. ``dias_desde_contacto`` vacío se reemplaza por -1.
    """
    entradas = [c for c in entrenamiento.columns if c not in NO_SON_ENTRADAS]
    x = entrenamiento[entradas].copy()
    discretas = []
    for columna in entradas:
        if isinstance(x[columna].dtype, pd.CategoricalDtype):
            x[columna] = x[columna].cat.codes
            discretas.append(True)
        else:
            discretas.append(columna in {"contacto_previo", "previous", "campaign"})
    x["dias_desde_contacto"] = x["dias_desde_contacto"].fillna(-1)

    informacion = mutual_info_classif(
        x, entrenamiento[OBJETIVO], discrete_features=discretas, random_state=semilla
    )
    tabla = pd.DataFrame({"variable": entradas, "informacion_mutua": informacion})
    return tabla.sort_values("informacion_mutua", ascending=False).reset_index(drop=True)


def tasa_en_el_tiempo(datos: pd.DataFrame, bloques: int = 40) -> pd.DataFrame:
    """Tasa de aceptación y Euribor medio por bloques consecutivos del archivo."""
    ordenado = datos.sort_values("orden")
    bloque = pd.qcut(ordenado["orden"], q=bloques, labels=False)
    tabla = ordenado.groupby(bloque).agg(
        orden=("orden", "mean"),
        tasa=(OBJETIVO, "mean"),
        euribor3m=("euribor3m", "mean"),
        contactos=(OBJETIVO, "size"),
    )
    tabla["tasa"] = tabla["tasa"] * 100
    return tabla.reset_index(drop=True)


# -------------------------------------------------------------------------- figuras


def _limpiar(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#e6e8eb", linewidth=0.8)
    ax.set_axisbelow(True)


def figura_objetivo(datos: pd.DataFrame):
    conteo = datos[OBJETIVO].value_counts().sort_index()
    fig, ax = plt.subplots(figsize=(6, 3.4))
    barras = ax.bar(["No acepta", "Acepta"], conteo.values, color=[GRIS, AZUL])
    ax.bar_label(
        barras,
        labels=[coma(f"{v:,} · {v / len(datos):.2%}").replace("%", " %") for v in conteo.values],
        padding=3,
    )
    ax.set_ylabel("Contactos")
    formato_miles(ax)
    ax.set_ylim(0, conteo.max() * 1.15)
    ax.set_title("Distribución de la variable objetivo")
    _limpiar(ax)
    fig.tight_layout()
    return fig


def figura_numericas(datos: pd.DataFrame):
    fig, ejes = plt.subplots(2, 4, figsize=(14, 6))
    for ax, columna in zip(ejes.ravel(), NUMERICAS):
        serie = datos[columna]
        if columna in {"campaign", "previous"}:
            tope = int(serie.quantile(0.99))
            bordes = np.arange(serie.min() - 0.5, tope + 1.5, 1)
        else:
            bordes = np.histogram_bin_edges(serie, bins=25)
        for valor, color, etiqueta in [(0, GRIS, "No acepta"), (1, AZUL, "Acepta")]:
            ax.hist(
                serie[datos[OBJETIVO] == valor],
                bins=bordes,
                density=True,
                alpha=0.55,
                color=color,
                label=etiqueta,
            )
        ax.set_title(columna)
        ax.set_yticks([])
        ax.spines[["top", "right", "left"]].set_visible(False)
    ejes[0, 0].legend(frameon=False)
    fig.suptitle("Variables numéricas según el resultado · densidad dentro de cada grupo")
    fig.tight_layout()
    return fig


def figura_categoricas(datos: pd.DataFrame):
    base = datos[OBJETIVO].mean() * 100
    fig, ejes = plt.subplots(2, 5, figsize=(17, 8))
    for ax, columna in zip(ejes.ravel(), CATEGORICAS):
        tabla = tasa_por_categoria(datos, columna)
        if not datos[columna].cat.ordered:
            tabla = tabla.sort_values("tasa")
        posiciones = range(len(tabla))
        ax.barh(posiciones, tabla["tasa"], color=AZUL)
        ax.set_yticks(posiciones, tabla[columna].astype(str))
        ax.axvline(base, color=NARANJA, linestyle="--", linewidth=1.2)
        for y, (tasa, n) in enumerate(zip(tabla["tasa"], tabla["contactos"])):
            ax.text(tasa + 0.6, y, coma(f"{tasa:.0f} % · n={n:,}"), va="center", fontsize=7.5)
        ax.set_xlim(0, max(tabla["tasa"].max() * 1.45, base * 2))
        ax.set_title(columna)
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle(
        coma(f"Tasa de aceptación por categoría · la línea punteada es la tasa general, {base:.2f} %")
    )
    fig.tight_layout()
    return fig


def figura_correlacion(datos: pd.DataFrame):
    columnas = NUMERICAS + ["contacto_previo", OBJETIVO]
    matriz = datos[columnas].corr()
    fig, ax = plt.subplots(figsize=(8, 6.6))
    imagen = ax.imshow(matriz, cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_xticks(range(len(columnas)), columnas, rotation=45, ha="right")
    ax.set_yticks(range(len(columnas)), columnas)
    for i in range(len(columnas)):
        for j in range(len(columnas)):
            valor = matriz.iloc[i, j]
            ax.text(j, i, coma(f"{valor:.2f}"), ha="center", va="center", fontsize=8,
                    color="white" if abs(valor) > 0.6 else "#1f2328")
    fig.colorbar(imagen, ax=ax, fraction=0.046, pad=0.04)
    ax.set_title("Correlación de Pearson entre variables numéricas y el objetivo")
    fig.tight_layout()
    return fig


def figura_ranking(ranking: pd.DataFrame):
    tabla = ranking.sort_values("informacion_mutua")
    fig, ax = plt.subplots(figsize=(7.5, 6))
    ax.barh(tabla["variable"], tabla["informacion_mutua"], color=AZUL)
    for y, valor in enumerate(tabla["informacion_mutua"]):
        ax.text(valor + 0.001, y, coma(f"{valor:.3f}"), va="center", fontsize=8)
    ax.set_xlim(0, tabla["informacion_mutua"].max() * 1.15)
    ax.set_xlabel("Información mutua con el objetivo")
    ax.set_title("Ranking de variables · calculado con el entrenamiento")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return fig


def figura_tiempo(datos: pd.DataFrame):
    tabla = tasa_en_el_tiempo(datos)
    fig, ax = plt.subplots(figsize=(9, 3.8))
    ax.plot(tabla["orden"], tabla["tasa"], color=AZUL, linewidth=2, label="Tasa de aceptación")
    ax.set_ylabel("Tasa de aceptación, en %", color=AZUL)
    ax.set_xlabel("Posición en el archivo, que sigue el orden de las fechas")
    formato_miles(ax, "x")
    ax.spines[["top"]].set_visible(False)
    otro = ax.twinx()
    otro.plot(tabla["orden"], tabla["euribor3m"], color=NARANJA, linewidth=2, linestyle="--")
    otro.set_ylabel("Euribor a tres meses, en %", color=NARANJA)
    otro.spines[["top"]].set_visible(False)
    ax.set_title("La tasa de aceptación cambia con el tiempo y con el contexto económico")
    fig.tight_layout()
    return fig


def figura_duracion(crudos: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(7, 3.4))
    bordes = np.linspace(0, 1500, 51)
    for valor, color, etiqueta in [("no", GRIS, "No acepta"), ("yes", AZUL, "Acepta")]:
        ax.hist(crudos.loc[crudos[OBJETIVO] == valor, "duration"], bins=bordes, density=True,
                alpha=0.55, color=color, label=etiqueta)
    ax.set_xlabel("Duración de la llamada, en segundos")
    ax.set_yticks([])
    ax.legend(frameon=False)
    ax.set_title("duration separa las clases porque es consecuencia del resultado")
    ax.spines[["top", "right", "left"]].set_visible(False)
    fig.tight_layout()
    return fig


def guardar_figuras(crudos, limpios, entrenamiento, destino: str | Path = "docs/data/figuras") -> list:
    """Genera y guarda todas las figuras. Devuelve las rutas escritas."""
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    figuras = {
        "01_objetivo.png": figura_objetivo(limpios),
        "02_numericas.png": figura_numericas(limpios),
        "03_categoricas.png": figura_categoricas(limpios),
        "04_correlacion.png": figura_correlacion(limpios),
        "05_ranking.png": figura_ranking(ranking_variables(entrenamiento)),
        "06_tiempo.png": figura_tiempo(limpios),
        "07_duracion.png": figura_duracion(crudos),
    }
    rutas = []
    for nombre, figura in figuras.items():
        ruta = destino / nombre
        figura.savefig(ruta, dpi=130, bbox_inches="tight", metadata={"Software": None})
        plt.close(figura)
        rutas.append(ruta)
    return rutas
