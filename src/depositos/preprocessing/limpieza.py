"""Preprocesamiento del conjunto Bank Marketing.

Convierte los datos crudos en una tabla lista para explorar y modelar, sin
codificar ni escalar: esas transformaciones dependen del modelo y se ajustan
solo con el entrenamiento, dentro del flujo de modelamiento.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

OBJETIVO = "y"
CODIGO_SIN_CONTACTO = 999
VALOR_FALTANTE = "unknown"
SEMILLA = 42
PROPORCION_PRUEBA = 0.2

# Variables que no pueden usarse como entrada del modelo.
# duration solo se conoce al terminar la llamada: es una fuga de información.
EXCLUIDAS_DEL_MODELO = ["duration"]

ORDEN_MESES = ["mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
ORDEN_DIAS = ["mon", "tue", "wed", "thu", "fri"]
ORDEN_EDUCACION = [
    "illiterate",
    "basic.4y",
    "basic.6y",
    "basic.9y",
    "high.school",
    "professional.course",
    "university.degree",
    "unknown",
]

ARCHIVO_COMPLETO = "depositos.parquet"
ARCHIVO_ENTRENAMIENTO = "train.parquet"
ARCHIVO_PRUEBA = "test.parquet"
ARCHIVO_RESUMEN = "resumen_preprocesamiento.json"


def preprocesar(datos: pd.DataFrame) -> pd.DataFrame:
    """Aplica la limpieza y devuelve una tabla nueva; no modifica la original.

    Pasos:
    1. Conserva la posición original de cada fila en ``orden``. El archivo viene
       ordenado por fecha, así que sirve como aproximación del tiempo.
    2. Elimina las filas duplicadas exactas.
    3. Separa ``pdays`` en ``contacto_previo``, un indicador, y
       ``dias_desde_contacto``, que queda vacío cuando no hubo contacto.
    4. Elimina ``duration`` por ser una fuga de información.
    5. Convierte el objetivo a 1 para ``yes`` y 0 para ``no``.
    6. Da orden a las categorías que lo tienen: mes, día y educación.
    """
    limpio = datos.copy()
    limpio.insert(0, "orden", range(len(limpio)))

    columnas_originales = [c for c in limpio.columns if c != "orden"]
    limpio = limpio.drop_duplicates(subset=columnas_originales, keep="first")

    hubo_contacto = limpio["pdays"] != CODIGO_SIN_CONTACTO
    limpio["contacto_previo"] = hubo_contacto.astype("int8")
    limpio["dias_desde_contacto"] = limpio["pdays"].where(hubo_contacto).astype("float64")
    limpio = limpio.drop(columns=["pdays", *EXCLUIDAS_DEL_MODELO])

    limpio[OBJETIVO] = (limpio[OBJETIVO] == "yes").astype("int8")

    limpio["month"] = pd.Categorical(limpio["month"], categories=ORDEN_MESES, ordered=True)
    limpio["day_of_week"] = pd.Categorical(limpio["day_of_week"], categories=ORDEN_DIAS, ordered=True)
    limpio["education"] = pd.Categorical(limpio["education"], categories=ORDEN_EDUCACION, ordered=True)

    columnas = [c for c in limpio.columns if c != OBJETIVO] + [OBJETIVO]
    return limpio[columnas].reset_index(drop=True)


def dividir(
    datos: pd.DataFrame,
    proporcion_prueba: float = PROPORCION_PRUEBA,
    semilla: int = SEMILLA,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Divide en entrenamiento y prueba, conservando la proporción del objetivo."""
    entrenamiento, prueba = train_test_split(
        datos,
        test_size=proporcion_prueba,
        random_state=semilla,
        stratify=datos[OBJETIVO],
    )
    return entrenamiento.reset_index(drop=True), prueba.reset_index(drop=True)


def validar_preprocesado(datos: pd.DataFrame) -> None:
    """Comprueba el resultado del preprocesamiento. Lanza ``ValueError`` si algo falla."""
    errores = []
    for columna in ["pdays", *EXCLUIDAS_DEL_MODELO]:
        if columna in datos:
            errores.append(f"la columna {columna} no debería estar")
    if set(datos[OBJETIVO].unique()) != {0, 1}:
        errores.append("el objetivo debe valer 0 o 1")
    columnas_con_nulos = [c for c in datos.columns if datos[c].isna().any()]
    if columnas_con_nulos != ["dias_desde_contacto"]:
        errores.append(f"nulos inesperados en {columnas_con_nulos}")
    sin_contacto = datos["contacto_previo"] == 0
    if not datos.loc[sin_contacto, "dias_desde_contacto"].isna().all():
        errores.append("hay días de contacto en clientes sin contacto previo")
    if datos.loc[~sin_contacto, "dias_desde_contacto"].isna().any():
        errores.append("faltan días de contacto en clientes con contacto previo")
    if datos["orden"].duplicated().any():
        errores.append("la columna orden tiene repetidos")
    if errores:
        raise ValueError("Preprocesamiento no válido: " + "; ".join(errores))


def resumir_faltantes(datos: pd.DataFrame) -> dict:
    """Cuenta los valores faltantes de cada columna, en sus dos formas.

    El origen no deja celdas vacías: escribe ``unknown`` en las categóricas. Esos
    faltantes se conservan como una categoría propia, porque el hecho de que el
    banco no conozca un dato resulta informativo; en ``default``, por ejemplo,
    quienes figuran como ``unknown`` aceptan menos de la mitad que el resto.

    La única columna con celdas vacías es ``dias_desde_contacto``, y lo está por
    construcción en los clientes sin contacto previo. Su imputación se hace en el
    flujo de modelamiento, ajustada solo con el entrenamiento.

    Devuelve, para cada columna con faltantes, el número de filas y el porcentaje.
    """
    resumen = {}
    for columna in datos.columns:
        serie = datos[columna]
        vacios = int(serie.isna().sum())
        desconocidos = 0
        if isinstance(serie.dtype, pd.CategoricalDtype):
            desconocidos = int((serie == VALOR_FALTANTE).sum())
        if vacios or desconocidos:
            resumen[columna] = {
                "celdas_vacias": vacios,
                "valor_unknown": desconocidos,
                "porcentaje": round((vacios + desconocidos) / len(datos) * 100, 2),
            }
    return resumen


def ejecutar(datos: pd.DataFrame, destino: str | Path = "data/processed") -> dict:
    """Preprocesa, divide, valida y guarda. Devuelve un resumen de lo hecho."""
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)

    limpio = preprocesar(datos)
    validar_preprocesado(limpio)
    entrenamiento, prueba = dividir(limpio)

    limpio.to_parquet(destino / ARCHIVO_COMPLETO, index=False)
    entrenamiento.to_parquet(destino / ARCHIVO_ENTRENAMIENTO, index=False)
    prueba.to_parquet(destino / ARCHIVO_PRUEBA, index=False)

    resumen = {
        "filas_crudas": int(len(datos)),
        "duplicados_eliminados": int(len(datos) - len(limpio)),
        "filas_limpias": int(len(limpio)),
        "columnas": list(limpio.columns),
        "columnas_eliminadas": ["pdays", *EXCLUIDAS_DEL_MODELO],
        "columnas_nuevas": ["orden", "contacto_previo", "dias_desde_contacto"],
        "clientes_con_contacto_previo": int(limpio["contacto_previo"].sum()),
        "tasa_aceptacion": round(float(limpio[OBJETIVO].mean()), 6),
        "faltantes": resumir_faltantes(limpio),
        "particion": {
            "semilla": SEMILLA,
            "proporcion_prueba": PROPORCION_PRUEBA,
            "filas_entrenamiento": int(len(entrenamiento)),
            "filas_prueba": int(len(prueba)),
            "tasa_entrenamiento": round(float(entrenamiento[OBJETIVO].mean()), 6),
            "tasa_prueba": round(float(prueba[OBJETIVO].mean()), 6),
        },
    }
    (destino / ARCHIVO_RESUMEN).write_text(
        json.dumps(resumen, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return resumen
