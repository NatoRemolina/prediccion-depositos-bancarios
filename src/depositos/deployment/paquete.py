"""Paquete de despliegue: el modelo entrenado más todo lo que producción necesita.

El archivo ``models/modelo_final.joblib`` que deja el entrenamiento no basta
para producir una lista de llamadas: hace falta además saber qué columnas espera
el modelo, a partir de qué probabilidad conviene llamar a un cliente, cómo se
reparten los deciles y con qué versiones de las bibliotecas se construyó todo.

Este módulo reúne esas piezas en una carpeta autocontenida, la del paquete de
despliegue, y la vuelve a cargar comprobando que el archivo del modelo no haya
cambiado desde que se empaquetó.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
from dataclasses import dataclass
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from depositos import __version__
from depositos.preprocessing.caracteristicas import separar_entradas

CARPETA_PREDETERMINADA = Path("models/despliegue")
# Huella esperada del modelo, si el despliegue la fija fuera de la carpeta del
# paquete. Es lo que convierte la comprobación en una defensa y no solo en una
# detección de archivos truncados, porque el atacante que reescriba el modelo
# también podría reescribir los metadatos que viven a su lado.
VARIABLE_HUELLA = "DEPOSITOS_HUELLA"
ARCHIVO_MODELO = "modelo.joblib"
ARCHIVO_METADATOS = "metadatos.json"
ARCHIVO_REFERENCIA = "referencia.json"
# Versiones exactas con las que se creó el modelo, para que la imagen del
# servicio instale esas y no unas cualesquiera que cumplan los mínimos.
ARCHIVO_REQUISITOS = "requisitos.txt"

# Proporción de clientes a la que alcanza la campaña, definida en el marco de
# proyecto. El umbral de decisión es el puntaje que deja justo esa proporción.
FRACCION_LLAMADA = 0.20
DECILES = 10

BIBLIOTECAS = ["scikit-learn", "pandas", "numpy", "joblib"]


def _sha256(archivo: Path) -> str:
    """Huella del archivo, para detectar que el modelo servido es el empaquetado."""
    resumen = hashlib.sha256()
    with archivo.open("rb") as flujo:
        for bloque in iter(lambda: flujo.read(1 << 20), b""):
            resumen.update(bloque)
    return resumen.hexdigest()


def _versiones() -> dict:
    """Versiones del intérprete y de las bibliotecas que el modelo necesita."""
    versiones = {"python": platform.python_version()}
    for nombre in BIBLIOTECAS:
        try:
            versiones[nombre] = metadata.version(nombre)
        except metadata.PackageNotFoundError:  # pragma: no cover - entorno incompleto
            versiones[nombre] = "no instalada"
    return versiones


def _puntos_de_corte(puntajes: np.ndarray) -> list[float]:
    """Los nueve puntajes que separan los diez deciles, del mejor al peor."""
    cuantiles = [1 - decil / DECILES for decil in range(1, DECILES)]
    return [float(valor) for valor in np.quantile(puntajes, cuantiles)]


@dataclass(frozen=True)
class Paquete:
    """Modelo listo para producir predicciones, con sus metadatos y su referencia."""

    modelo: object
    metadatos: dict
    referencia: dict

    @property
    def version(self) -> str:
        return self.metadatos["version"]

    @property
    def umbral(self) -> float:
        """Probabilidad a partir de la cual se recomienda llamar al cliente."""
        return float(self.metadatos["decision"]["umbral"])

    @property
    def cortes_de_decil(self) -> list[float]:
        return list(self.metadatos["decision"]["cortes_de_decil"])

    @property
    def columnas(self) -> list[str]:
        """Columnas que espera el modelo, en su orden."""
        return list(self.metadatos["entradas"]["columnas_del_modelo"])

    def diferencias_de_entorno(self) -> dict:
        """Bibliotecas cuya versión aquí no es la del empaquetado.

        Un modelo guardado con joblib solo está garantizado en el entorno con el
        que se creó: con otras versiones puede fallar al abrirse o, peor, abrirse
        y predecir distinto. Comparar las versiones al cargar convierte ese
        riesgo silencioso en un aviso visible.
        """
        actual = _versiones()
        return {
            biblioteca: {"paquete": version, "entorno": actual.get(biblioteca, "no instalada")}
            for biblioteca, version in self.metadatos.get("entorno", {}).items()
            if actual.get(biblioteca) != version
        }


def empaquetar(
    modelo,
    entrenamiento: pd.DataFrame,
    destino: str | Path = CARPETA_PREDETERMINADA,
    calidad: dict | None = None,
    version: str | None = None,
) -> dict:
    """Escribe el paquete de despliegue y devuelve sus metadatos.

    El umbral de decisión y los cortes de los deciles se calculan con los
    puntajes del conjunto de entrenamiento, el mismo con el que se ajustó el
    modelo, de modo que la prueba no interviene en ninguna decisión.

    ``calidad`` recibe las métricas del reporte del modelo final, que viajan con
    el paquete para que producción sepa qué desempeño esperar.
    """
    from depositos.deployment.monitoreo import resumen_de_referencia

    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)

    entradas, _ = separar_entradas(entrenamiento)
    puntajes = modelo.predict_proba(entradas)[:, 1]

    archivo_modelo = destino / ARCHIVO_MODELO
    joblib.dump(modelo, archivo_modelo)

    requisitos = "\n".join(
        f"{biblioteca}=={version}"
        for biblioteca, version in _versiones().items()
        if biblioteca != "python"
    )
    (destino / ARCHIVO_REQUISITOS).write_text(requisitos + "\n", encoding="utf-8")

    metadatos = {
        "nombre": "prediccion-depositos-bancarios",
        "version": version or __version__,
        "creado": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "modelo": {
            "archivo": ARCHIVO_MODELO,
            "estimador": type(modelo.named_steps["modelo"]).__name__,
            "sha256": _sha256(archivo_modelo),
            "bytes": archivo_modelo.stat().st_size,
        },
        "entradas": {
            "columnas_del_modelo": list(entradas.columns),
            "categorias": {
                columna: [str(valor) for valor in entradas[columna].dropna().unique()]
                for columna in entradas.columns
                if not pd.api.types.is_numeric_dtype(entradas[columna])
            },
        },
        "decision": {
            "fraccion_llamada": FRACCION_LLAMADA,
            "umbral": float(np.quantile(puntajes, 1 - FRACCION_LLAMADA)),
            "cortes_de_decil": _puntos_de_corte(puntajes),
        },
        "calidad": calidad or {},
        "entorno": _versiones(),
        "ajuste": {
            "filas_de_entrenamiento": int(len(entrenamiento)),
            "tasa_de_aceptacion": float(entrenamiento["y"].mean()),
        },
    }
    referencia = resumen_de_referencia(entradas, puntajes)

    (destino / ARCHIVO_METADATOS).write_text(
        json.dumps(metadatos, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (destino / ARCHIVO_REFERENCIA).write_text(
        json.dumps(referencia, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return metadatos


def cargar_paquete(carpeta: str | Path = CARPETA_PREDETERMINADA, verificar: bool = True) -> Paquete:
    """Carga el paquete de despliegue y comprueba la huella del modelo.

    Lanza ``FileNotFoundError`` si falta alguna pieza y ``ValueError`` si el
    archivo del modelo no coincide con la huella esperada, que es la señal de
    que se sirvió un archivo distinto del aprobado. La huella esperada se toma
    de la variable ``DEPOSITOS_HUELLA`` si el despliegue la define, y si no de
    los metadatos del propio paquete.
    """
    carpeta = Path(carpeta)
    archivo_metadatos = carpeta / ARCHIVO_METADATOS
    if not archivo_metadatos.exists():
        raise FileNotFoundError(
            f"No hay paquete de despliegue en {carpeta}. "
            "Créelo con: python scripts/deployment/empaquetar.py"
        )
    metadatos = json.loads(archivo_metadatos.read_text(encoding="utf-8"))

    archivo_modelo = carpeta / metadatos["modelo"]["archivo"]
    if verificar:
        huella = _sha256(archivo_modelo)
        esperada = os.environ.get(VARIABLE_HUELLA) or metadatos["modelo"]["sha256"]
        if huella != esperada:
            raise ValueError(
                f"El modelo de {archivo_modelo} no coincide con la huella registrada; "
                "vuelva a empaquetar antes de servirlo."
            )

    archivo_referencia = carpeta / ARCHIVO_REFERENCIA
    referencia = (
        json.loads(archivo_referencia.read_text(encoding="utf-8"))
        if archivo_referencia.exists()
        else {}
    )
    return Paquete(modelo=joblib.load(archivo_modelo), metadatos=metadatos, referencia=referencia)
