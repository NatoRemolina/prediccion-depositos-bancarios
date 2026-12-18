"""Figuras del despliegue: lo que cuesta una predicción y cuánto se mueve la población."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from depositos.visualization.modelos import NARANJA, NAVY, _limpiar, coma  # noqa: E402

GRIS = "#8a96a3"
VERDE = "#1a7f4b"
AMBAR = "#d98a00"
ROJO = "#b42318"


def figura_rendimiento(mediciones: list[dict], destino: str | Path) -> Path:
    """Tiempo de una petición y costo por cliente según el tamaño del lote.

    Las dos caras del mismo hecho: la petición tarda casi lo mismo con uno o
    con mil clientes, de modo que el costo por cliente se desploma al agrupar.
    """
    tamanos = [m["clientes"] for m in mediciones]
    medianas = [m["mediana_ms"] for m in mediciones]
    por_cliente = [m["ms_por_cliente"] for m in mediciones]

    figura, ejes = plt.subplots(1, 2, figsize=(10, 3.6))

    ejes[0].plot(tamanos, medianas, marker="o", color=NAVY, lw=2)
    for x, y in zip(tamanos, medianas):
        ejes[0].annotate(coma(f"{y:.0f} ms"), (x, y), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=8)
    ejes[0].set_xscale("log")
    ejes[0].set_title("Lo que tarda una petición")
    ejes[0].set_xlabel("clientes en la petición")
    ejes[0].set_ylabel("milisegundos")
    ejes[0].set_ylim(0, max(medianas) * 1.35)

    ejes[1].plot(tamanos, por_cliente, marker="o", color=NARANJA, lw=2)
    for x, y in zip(tamanos, por_cliente):
        ejes[1].annotate(coma(f"{y:.3g}"), (x, y), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=8)
    ejes[1].set_xscale("log")
    ejes[1].set_yscale("log")
    ejes[1].set_title("Lo que cuesta cada cliente")
    ejes[1].set_xlabel("clientes en la petición")
    ejes[1].set_ylabel("milisegundos por cliente")
    for eje in ejes:
        eje.grid(color="#e6e8eb")
        _limpiar(eje)

    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    figura.tight_layout()
    figura.savefig(destino, dpi=150, bbox_inches="tight")
    plt.close(figura)
    return destino


def figura_monitoreo(reporte: dict, destino: str | Path, maximo: int = 12) -> Path:
    """Índice de estabilidad de la población, variable por variable.

    Las barras se colorean por estado y las dos líneas marcan los umbrales de
    aviso y de alerta, para que la lectura no dependa de recordar las cifras.
    """
    filas = [(nombre, dato["psi"], dato["estado"]) for nombre, dato in reporte["variables"].items()][:maximo]
    if "puntaje" in reporte:
        filas.insert(0, ("puntaje del modelo", reporte["puntaje"]["psi"], reporte["puntaje"]["estado"]))
    filas.reverse()

    colores = {"alerta": ROJO, "aviso": AMBAR, "estable": VERDE}
    figura, eje = plt.subplots(figsize=(8, 0.34 * len(filas) + 1.4))
    eje.barh(
        [f[0] for f in filas],
        [f[1] for f in filas],
        color=[colores[f[2]] for f in filas],
        height=0.68,
    )
    for indice, (_, valor, _) in enumerate(filas):
        eje.annotate(coma(f"{valor:.2f}"), (valor, indice), textcoords="offset points", xytext=(5, -3), fontsize=8)

    # Los dos umbrales quedan muy juntos en esta escala, así que se nombran en
    # la leyenda y no al lado de la línea.
    for umbral, etiqueta in (
        (reporte["umbrales"]["aviso"], f"aviso, {coma(str(reporte['umbrales']['aviso']))}"),
        (reporte["umbrales"]["alerta"], f"alerta, {coma(str(reporte['umbrales']['alerta']))}"),
    ):
        eje.axvline(umbral, color=GRIS, lw=1, ls="--" if "aviso" in etiqueta else "-", label=etiqueta)
    eje.legend(frameon=False, loc="lower right", fontsize=8.5)

    eje.set_xlabel("índice de estabilidad de la población")
    eje.set_title(f"Un lote reciente frente a la población de entrenamiento · estado {reporte['estado']}")
    eje.set_xlim(0, max(valor for _, valor, _ in filas) * 1.12)
    eje.grid(axis="x", color="#e6e8eb")
    _limpiar(eje)

    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    figura.tight_layout()
    figura.savefig(destino, dpi=150, bbox_inches="tight")
    plt.close(figura)
    return destino
