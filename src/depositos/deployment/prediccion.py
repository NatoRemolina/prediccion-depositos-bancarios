"""De los datos del banco a la lista de clientes a llamar.

Producción recibe los campos tal como los guarda el sistema de campañas, con el
código 999 en ``pdays`` para quien nunca fue contactado. Las dos columnas que el
modelo espera en su lugar se derivan aquí con las mismas constantes del
preprocesamiento, de modo que entrenamiento y producción no puedan separarse.

El resultado de cada cliente trae tres cifras:

* ``probabilidad``: la que estima el modelo.
* ``decil``: el grupo que le corresponde dentro de la lista, donde el 1 reúne al
  10 % de mayor puntaje.
* ``supera_umbral``: si su probabilidad pasa el umbral del paquete, el que deja
  al 20 % mejor puntuado de la población de entrenamiento.

Antes de puntuar un archivo se comprueba que sus valores sean los que el modelo
vio al entrenarse, con las categorías que el propio paquete guarda.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from depositos.deployment.paquete import DECILES, Paquete
from depositos.preprocessing.limpieza import CODIGO_SIN_CONTACTO

# Campos que envía el banco, tal como vienen del sistema de campañas.
COLUMNAS_RECIBIDAS = [
    "age",
    "job",
    "marital",
    "education",
    "default",
    "housing",
    "loan",
    "contact",
    "month",
    "day_of_week",
    "campaign",
    "pdays",
    "previous",
    "poutcome",
    "emp.var.rate",
    "cons.price.idx",
    "cons.conf.idx",
    "euribor3m",
    "nr.employed",
]

# La duración de la llamada no se pide: solo se conoce al colgar, así que usarla
# sería una fuga de información. Queda fuera desde el preprocesamiento.
NO_SE_PIDEN = ["duration"]


def construir_tabla(registros: list[dict], columnas_esperadas: list[str] | None = None) -> pd.DataFrame:
    """Arma la tabla que espera el modelo a partir de los registros recibidos.

    Deriva ``contacto_previo`` y ``dias_desde_contacto`` de ``pdays`` igual que
    el preprocesamiento, y ordena las columnas como el modelo las vio al
    ajustarse. Lanza ``ValueError`` si falta alguna columna.
    """
    if not registros:
        raise ValueError("No se recibió ningún cliente.")

    tabla = pd.DataFrame.from_records(registros)
    faltantes = [columna for columna in COLUMNAS_RECIBIDAS if columna not in tabla.columns]
    if faltantes:
        raise ValueError(f"Faltan columnas en los datos recibidos: {', '.join(faltantes)}")

    dias = pd.to_numeric(tabla["pdays"], errors="coerce")
    if dias.isna().any():
        filas = [str(i) for i in tabla.index[dias.isna()][:5]]
        raise ValueError(
            "La columna pdays debe ser numérica y no puede quedar vacía; "
            f"revise las filas {', '.join(filas)}"
        )
    hubo_contacto = dias != CODIGO_SIN_CONTACTO
    tabla["contacto_previo"] = hubo_contacto.astype("int8")
    tabla["dias_desde_contacto"] = dias.where(hubo_contacto).astype("float64")
    tabla = tabla.drop(columns=["pdays"])

    columnas = columnas_esperadas or [c for c in tabla.columns if c not in NO_SE_PIDEN]
    ausentes = [columna for columna in columnas if columna not in tabla.columns]
    if ausentes:
        raise ValueError(f"Faltan columnas que el modelo espera: {', '.join(ausentes)}")
    return tabla[columnas]


# Rangos admitidos de las variables numéricas, los mismos del contrato del
# servicio. Lo que queda fuera no es un cliente posible, es un dato mal cargado.
RANGOS = {
    "age": (17, 120),
    "campaign": (1, 100),
    "previous": (0, 50),
    "euribor3m": (0, None),
    "nr.employed": (0, None),
}


def validar_lote(tabla: pd.DataFrame, paquete: Paquete, maximo: int = 5) -> None:
    """Comprueba que el lote trae valores que el modelo pueda interpretar.

    El servicio web valida cada cliente con su contrato de datos antes de
    puntuarlo. La puntuación por lotes recibe un archivo, no una petición, así
    que la misma defensa se aplica aquí comparando contra las categorías que el
    paquete guardó al empaquetarse y contra los rangos de las variables
    numéricas. Lanza ``ValueError`` con los primeros problemas encontrados.
    """
    categorias = paquete.metadatos.get("entradas", {}).get("categorias", {})
    problemas = []

    for columna, admitidas in categorias.items():
        if columna not in tabla.columns:
            continue
        vacias = int(tabla[columna].isna().sum())
        if vacias:
            problemas.append(f"{columna}: {vacias} valores vacíos")
        vistas = {str(valor) for valor in tabla[columna].dropna().unique()}
        desconocidas = sorted(vistas - set(admitidas))
        if desconocidas:
            problemas.append(
                f"{columna}: valores que el modelo no vio al entrenarse, "
                + ", ".join(desconocidas[:maximo])
            )

    for columna, (minimo, maximo_admitido) in RANGOS.items():
        if columna not in tabla.columns:
            continue
        valores = pd.to_numeric(tabla[columna], errors="coerce")
        fuera = valores.isna() & tabla[columna].notna()
        if minimo is not None:
            fuera |= valores < minimo
        if maximo_admitido is not None:
            fuera |= valores > maximo_admitido
        if fuera.any():
            filas = [str(i) for i in tabla.index[fuera][:maximo]]
            problemas.append(f"{columna}: {int(fuera.sum())} valores fuera de rango, en las filas {', '.join(filas)}")

    if problemas:
        raise ValueError("El lote tiene datos que no se pueden puntuar: " + "; ".join(problemas[:maximo]))


def asignar_deciles(probabilidades: np.ndarray, cortes: list[float]) -> np.ndarray:
    """Ubica cada probabilidad en su decil según los cortes del entrenamiento.

    Se usan los cortes aprendidos y no los cuantiles del lote recibido: así un
    cliente obtiene siempre el mismo decil, llegue solo o dentro de una lista
    de miles, y dos lotes distintos quedan comparables.
    """
    ordenados = sorted(cortes, reverse=True)
    posicion = np.searchsorted(-np.asarray(ordenados), -np.asarray(probabilidades), side="left")
    return np.clip(posicion + 1, 1, DECILES)


def priorizar(resultado: pd.DataFrame, capacidad: float) -> pd.DataFrame:
    """Ordena el lote y marca a quiénes alcanza a llamar la campaña.

    El umbral del paquete es absoluto: separa al 20 % mejor puntuado de la
    población con la que se entrenó. Un lote real no es esa población, sino la
    lista de un mes, con su propio contexto económico, así que ese umbral deja
    fuera a casi todos en unos meses y adentro a la mayoría en otros.

    Cuando lo que manda es la capacidad de llamadas del mes, la selección se
    hace por posición dentro del lote: se llama a los mejores hasta donde
    alcanza. La marca del umbral se conserva aparte, porque sigue diciendo cómo
    se compara el lote con la población de entrenamiento.
    """
    if not 0 < capacidad <= 1:
        raise ValueError(f"La capacidad debe estar entre 0 y 1; se recibió {capacidad}")
    if "supera_umbral" not in resultado.columns:
        raise ValueError("La tabla recibida no viene de puntuar: le falta la columna supera_umbral")
    ordenado = resultado.copy()
    ordenado["posicion"] = ordenado["probabilidad"].rank(ascending=False, method="first").astype(int)
    # Parte entera, no redondeo: la capacidad es un tope, de modo que un lote
    # más pequeño que una llamada no obliga a llamar a nadie.
    cupo = int(len(ordenado) * capacidad)
    ordenado["llamar"] = ordenado["posicion"] <= cupo
    return ordenado[["posicion", "probabilidad", "decil", "llamar", "supera_umbral"]]


def puntuar(paquete: Paquete, registros: list[dict], validar: bool = False) -> pd.DataFrame:
    """Devuelve una fila por cliente con su probabilidad, su decil y la decisión.

    Todos los clientes del lote se puntúan en una sola llamada al modelo, que es
    lo que mantiene el costo por cliente bajo cuando la lista es grande.

    ``validar`` comprueba antes los valores recibidos. El servicio web no lo
    necesita, porque su contrato de datos ya los rechazó; la puntuación por
    lotes sí, porque lee un archivo.
    """
    tabla = construir_tabla(registros, paquete.columnas)
    if validar:
        validar_lote(tabla, paquete)
    return puntuar_tabla(paquete, tabla)


def puntuar_tabla(paquete: Paquete, tabla: pd.DataFrame) -> pd.DataFrame:
    """Puntúa una tabla ya construida, para no armarla dos veces.

    ``supera_umbral`` compara con la población de entrenamiento. La decisión de
    a quién llamar en una campaña concreta la toma ``priorizar`` con la
    capacidad del mes, porque el umbral absoluto no se sostiene mes a mes.
    """
    probabilidades = paquete.modelo.predict_proba(tabla)[:, 1]
    return pd.DataFrame(
        {
            "probabilidad": probabilidades,
            "decil": asignar_deciles(probabilidades, paquete.cortes_de_decil),
            "supera_umbral": probabilidades >= paquete.umbral,
        },
        index=tabla.index,
    )
