"""Vigilancia del modelo en producción.

El reporte del modelo final dejó una advertencia: entrenado con los primeros
meses y evaluado con los últimos, el ROC AUC baja de 0,814 a 0,669. La causa es
que el contexto económico cambia, y con él la clientela que acepta. Un modelo
así no puede desplegarse y olvidarse.

Este módulo compara lo que llega en producción con lo que el modelo vio al
entrenarse, usando el índice de estabilidad de la población, el PSI. Para cada
variable mide cuánto se corrió su distribución:

* por debajo de 0,10 la población se considera estable;
* entre 0,10 y 0,25 hay un corrimiento que conviene mirar;
* por encima de 0,25 el corrimiento es grande y toca revisar el modelo.

El puntaje del modelo se vigila igual que las variables: si su distribución se
corre, la lista de llamadas deja de significar lo mismo aunque las entradas
parezcan normales.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

AVISO = 0.10
ALERTA = 0.25
CANTIDAD_DE_TRAMOS = 10
# Evita dividir por cero cuando un tramo queda vacío en alguno de los dos lados.
PROPORCION_MINIMA = 1e-4

VACIO = "sin dato"


def _proporciones_categoricas(serie: pd.Series) -> dict:
    """Proporción de cada categoría, contando los faltantes como una más."""
    conteo = serie.astype("object").fillna(VACIO).astype(str).value_counts()
    return (conteo / max(1, len(serie))).to_dict()


def _tramos_numericos(serie: pd.Series) -> list[float]:
    """Cortes por deciles de la variable, con los extremos abiertos."""
    valores = serie.dropna()
    if valores.empty:
        return []
    cuantiles = np.linspace(0, 1, CANTIDAD_DE_TRAMOS + 1)[1:-1]
    cortes = sorted(set(float(c) for c in np.quantile(valores, cuantiles)))
    return [-np.inf, *cortes, np.inf]


def _proporciones_numericas(serie: pd.Series, cortes: list[float]) -> dict:
    """Proporción de valores en cada tramo, con los faltantes aparte."""
    if not cortes:
        return {VACIO: 1.0}
    etiquetas = [f"tramo_{i + 1}" for i in range(len(cortes) - 1)]
    tramos = pd.cut(serie, bins=cortes, labels=etiquetas, include_lowest=True)
    proporciones = {etiqueta: 0.0 for etiqueta in etiquetas}
    proporciones.update((tramos.value_counts() / max(1, len(serie))).to_dict())
    faltantes = float(serie.isna().mean())
    if faltantes:
        proporciones[VACIO] = faltantes
    return {clave: float(valor) for clave, valor in proporciones.items()}


def resumen_de_referencia(entradas: pd.DataFrame, puntajes=None) -> dict:
    """Describe la población de entrenamiento para poder compararla después.

    Guarda, por variable, los cortes y las proporciones observadas. Es un
    resumen agregado: no conserva ningún dato de cliente.
    """
    referencia = {"variables": {}}
    for columna in entradas.columns:
        serie = entradas[columna]
        if pd.api.types.is_numeric_dtype(serie):
            cortes = _tramos_numericos(serie)
            referencia["variables"][columna] = {
                "tipo": "numerica",
                "cortes": cortes,
                "proporciones": _proporciones_numericas(serie, cortes),
            }
        else:
            referencia["variables"][columna] = {
                "tipo": "categorica",
                "proporciones": _proporciones_categoricas(serie),
            }
    if puntajes is not None:
        serie = pd.Series(np.asarray(puntajes), name="puntaje")
        cortes = _tramos_numericos(serie)
        referencia["puntaje"] = {
            "tipo": "numerica",
            "cortes": cortes,
            "proporciones": _proporciones_numericas(serie, cortes),
        }
    return referencia


def psi(proporciones_referencia: dict, proporciones_nuevas: dict) -> float:
    """Índice de estabilidad de la población entre dos distribuciones.

    Suma, sobre todos los tramos, la diferencia de proporciones multiplicada por
    el logaritmo de su cociente. Vale cero cuando las dos distribuciones
    coinciden y crece a medida que se separan.
    """
    claves = set(proporciones_referencia) | set(proporciones_nuevas)
    total = 0.0
    for clave in claves:
        antes = max(float(proporciones_referencia.get(clave, 0.0)), PROPORCION_MINIMA)
        ahora = max(float(proporciones_nuevas.get(clave, 0.0)), PROPORCION_MINIMA)
        total += (ahora - antes) * np.log(ahora / antes)
    return float(total)


def _clasificar(valor: float) -> str:
    if valor >= ALERTA:
        return "alerta"
    if valor >= AVISO:
        return "aviso"
    return "estable"


def comparar(referencia: dict, entradas: pd.DataFrame, puntajes=None) -> dict:
    """Compara un lote de producción con la referencia del entrenamiento.

    Devuelve el PSI de cada variable, el del puntaje y el estado general, que
    es el peor de todos. Las variables que no están en la referencia se omiten.
    """
    variables = {}
    for columna, descripcion in referencia.get("variables", {}).items():
        if columna not in entradas.columns:
            continue
        serie = entradas[columna]
        if descripcion["tipo"] == "numerica":
            nuevas = _proporciones_numericas(serie, descripcion["cortes"])
        else:
            nuevas = _proporciones_categoricas(serie)
        valor = psi(descripcion["proporciones"], nuevas)
        variables[columna] = {"psi": round(valor, 4), "estado": _clasificar(valor)}

    resultado = {
        "filas": int(len(entradas)),
        "variables": dict(sorted(variables.items(), key=lambda par: -par[1]["psi"])),
    }
    if not variables:
        # Sin referencia no hay nada que comparar, y callarlo sería peor que
        # avisar: un despliegue sin referencia parecería sano para siempre.
        resultado["estado"] = "sin referencia"
        resultado["umbrales"] = {"aviso": AVISO, "alerta": ALERTA}
        return resultado
    if puntajes is not None and "puntaje" in referencia:
        descripcion = referencia["puntaje"]
        serie = pd.Series(np.asarray(puntajes), name="puntaje")
        valor = psi(descripcion["proporciones"], _proporciones_numericas(serie, descripcion["cortes"]))
        resultado["puntaje"] = {"psi": round(valor, 4), "estado": _clasificar(valor)}

    estados = [dato["estado"] for dato in variables.values()]
    if "puntaje" in resultado:
        estados.append(resultado["puntaje"]["estado"])
    for nivel in ("alerta", "aviso"):
        if nivel in estados:
            resultado["estado"] = nivel
            break
    else:
        resultado["estado"] = "estable"
    resultado["umbrales"] = {"aviso": AVISO, "alerta": ALERTA}
    return resultado
