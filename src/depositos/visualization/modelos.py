"""Figuras de los reportes de modelamiento."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

AZUL, NARANJA, GRIS = "#2a78d6", "#eb6834", "#5b6470"
NAVY = "#123a5a"


def coma(texto: str) -> str:
    """Pasa un número ya formateado a la notación española.

    Intercambia los separadores, de modo que ``36,537`` queda ``36.537`` y
    ``0.645`` queda ``0,645``. Las figuras y la prosa del repositorio escriben
    así los números, y mezclarlos dentro de una misma imagen se nota.
    """
    return texto.replace(",", "\x00").replace(".", ",").replace("\x00", ".")


def formato_miles(ax, eje: str = "y") -> None:
    """Pone el punto de los miles en las marcas de un eje."""
    from matplotlib.ticker import FuncFormatter

    formateador = FuncFormatter(lambda valor, _: coma(f"{valor:,.0f}"))
    (ax.yaxis if eje == "y" else ax.xaxis).set_major_formatter(formateador)

NOMBRES_MODELO = {
    "referencia": "Referencia sin modelo",
    "logistica": "Regresión logística",
    "bosque": "Bosque aleatorio",
    "potenciacion": "Potenciación de gradiente",
}
NOMBRES_CONJUNTO = {
    "completo": "Completo",
    "pca_economicos": "PCA en económicos",
    "filtro_informacion_mutua": "Filtro por información mutua",
    "embebido_l1": "Selección embebida L1",
    "sin_economicos": "Sin económicos",
}


def _limpiar(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_axisbelow(True)


def figura_linea_base(linea_base: pd.DataFrame):
    """Captura y ROC AUC de cada modelo en validación cruzada."""
    tabla = linea_base.copy()
    etiquetas = [NOMBRES_MODELO[m] for m in tabla["modelo"]]
    colores = [GRIS if m == "referencia" else AZUL for m in tabla["modelo"]]
    fig, ejes = plt.subplots(1, 2, figsize=(12, 3.6))
    for ax, metrica, titulo, meta in [
        (ejes[0], "captura", "Captura al contactar el 20 %", 0.50),
        (ejes[1], "roc_auc", "ROC AUC", 0.75),
    ]:
        valores = tabla[f"{metrica}_media"]
        barras = ax.barh(etiquetas, valores, xerr=tabla[f"{metrica}_desviacion"], color=colores, capsize=3)
        ax.bar_label(barras, labels=[coma(f"{v:.3f}") for v in valores], padding=6, fontsize=9)
        ax.axvline(meta, color=NARANJA, linestyle="--", linewidth=1.2, label=coma(f"Meta: {meta:.2f}"))
        ax.set_xlim(0, 1)
        ax.set_title(titulo)
        ax.legend(frameon=False, loc="lower right", fontsize=8.5)
        ax.invert_yaxis()
        ax.grid(axis="x", color="#e6e8eb")
        _limpiar(ax)
    fig.suptitle("Línea base · validación cruzada de 5 pliegues sobre el entrenamiento")
    fig.tight_layout()
    return fig


def figura_tecnicas(tecnicas: pd.DataFrame):
    """Captura de cada conjunto de características, por modelo."""
    conjuntos = list(NOMBRES_CONJUNTO)
    modelos = [m for m in ("logistica", "potenciacion") if m in set(tecnicas["modelo"])]
    posiciones = np.arange(len(conjuntos))
    ancho = 0.38
    fig, ax = plt.subplots(figsize=(11, 4))
    for i, (modelo, color) in enumerate(zip(modelos, [GRIS, AZUL])):
        filas = tecnicas[tecnicas["modelo"] == modelo].set_index("conjunto").loc[conjuntos]
        barras = ax.bar(
            posiciones + (i - 0.5) * ancho,
            filas["captura_media"],
            ancho,
            yerr=filas["captura_desviacion"],
            color=color,
            capsize=3,
            label=NOMBRES_MODELO[modelo],
        )
        ax.bar_label(barras, labels=[coma(f"{v:.3f}") for v in filas["captura_media"]], padding=4, fontsize=8)
    ax.set_xticks(posiciones, [NOMBRES_CONJUNTO[c] for c in conjuntos])
    ax.set_ylim(0.4, 0.72)
    ax.set_ylabel("Captura al contactar el 20 %")
    ax.set_title("Técnicas de selección y extracción de características · validación cruzada")
    ax.legend(frameon=False, loc="upper right")
    ax.grid(axis="y", color="#e6e8eb")
    _limpiar(ax)
    fig.tight_layout()
    return fig


def figura_ganancia(curva: pd.DataFrame, captura: float):
    """Curva de ganancia del modelo final sobre la prueba."""
    fig, ax = plt.subplots(figsize=(6.4, 4.4))
    ax.plot(curva["contactados"], curva["capturadas"], color=AZUL, linewidth=2.2, label="Modelo final")
    ax.plot([0, 100], [0, 100], color=GRIS, linestyle="--", label="Llamar al azar")
    ax.plot([20, 20], [0, captura * 100], color=NARANJA, linestyle=":")
    ax.plot([0, 20], [captura * 100, captura * 100], color=NARANJA, linestyle=":")
    ax.scatter([20], [captura * 100], color=NARANJA, zorder=3)
    ax.annotate(
        f"Con el 20 % de las llamadas\nse captura el {captura * 100:.1f} %".replace(".", ","),
        (20, captura * 100),
        xytext=(34, captura * 100 - 22),
        arrowprops={"arrowstyle": "-", "color": NARANJA},
        fontsize=9.5,
    )
    ax.set_xlabel("Clientes contactados, en %, de mayor a menor puntaje")
    ax.set_ylabel("Aceptaciones capturadas, en %")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 102)
    ax.set_title("Curva de ganancia · conjunto de prueba")
    ax.legend(frameon=False, loc="lower right")
    ax.grid(color="#e6e8eb")
    _limpiar(ax)
    fig.tight_layout()
    return fig


def figura_deciles(deciles: pd.DataFrame, tasa_base: float):
    """Tasa de aceptación de cada decil de puntaje."""
    fig, ax = plt.subplots(figsize=(8, 3.8))
    barras = ax.bar(deciles["decil"].astype(str), deciles["tasa"], color=AZUL)
    ax.bar_label(barras, labels=[f"{v:.1f} %".replace(".", ",") for v in deciles["tasa"]], padding=3, fontsize=8.5)
    ax.axhline(tasa_base * 100, color=NARANJA, linestyle="--", linewidth=1.2)
    ax.text(9.4, tasa_base * 100 + 1.5, "tasa general", color=NARANJA, fontsize=8.5, ha="right")
    ax.set_xlabel("Decil de puntaje; el 1 reúne al 10 % mejor puntuado")
    ax.set_ylabel("Tasa de aceptación, en %")
    ax.set_title("Tasa de aceptación por decil · conjunto de prueba")
    ax.set_ylim(0, deciles["tasa"].max() * 1.15)
    ax.grid(axis="y", color="#e6e8eb")
    _limpiar(ax)
    fig.tight_layout()
    return fig


def figura_importancia(importancia: pd.DataFrame):
    """Importancia por permutación de cada variable de entrada."""
    tabla = importancia.sort_values("caida_media")
    fig, ax = plt.subplots(figsize=(7.5, 6))
    ax.barh(tabla["variable"], tabla["caida_media"], xerr=tabla["desviacion"], color=AZUL, capsize=2)
    ax.axvline(0, color=GRIS, linewidth=0.8)
    ax.set_xlabel("Caída del ROC AUC al desordenar la variable")
    ax.set_title("Importancia por permutación · conjunto de prueba")
    ax.grid(axis="x", color="#e6e8eb")
    _limpiar(ax)
    fig.tight_layout()
    return fig


def figura_temporal(aleatoria: dict, temporal: pd.DataFrame):
    """Compara la evaluación aleatoria con la temporal."""
    tabla = temporal[temporal["combinacion"] != "Referencia sin modelo"]
    fig, ax = plt.subplots(figsize=(10, 3.8))
    barras = ax.barh(tabla["combinacion"], tabla["roc_auc"], color=AZUL)
    ax.bar_label(barras, labels=[coma(f"{v:.3f}") for v in tabla["roc_auc"]], padding=4, fontsize=9)
    ax.axvline(
        aleatoria["roc_auc"],
        color=NARANJA,
        linestyle="--",
        linewidth=1.2,
        label="Modelo elegido con partición aleatoria",
    )
    ax.axvline(0.5, color=GRIS, linewidth=0.8, label="Azar")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=2, fontsize=8.5)
    ax.set_xlim(0.4, 0.9)
    ax.invert_yaxis()
    ax.set_xlabel("ROC AUC sobre el 20 % más reciente de los datos")
    ax.set_title("Prueba temporal · entrenar con el pasado y evaluar con el futuro")
    ax.grid(axis="x", color="#e6e8eb")
    _limpiar(ax)
    fig.tight_layout()
    return fig


def guardar(figuras: dict, destino: str | Path = "docs/modeling/figuras") -> list:
    """Guarda las figuras y devuelve las rutas escritas."""
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    rutas = []
    for nombre, figura in figuras.items():
        ruta = destino / nombre
        figura.savefig(ruta, dpi=130, bbox_inches="tight", metadata={"Software": None})
        plt.close(figura)
        rutas.append(ruta)
    return rutas
