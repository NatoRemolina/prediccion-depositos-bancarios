"""Puesta en producción del modelo final.

El despliegue se apoya en tres piezas, pensadas para funcionar por separado:

* ``paquete``: empaqueta el modelo entrenado junto con los metadatos que la
  producción necesita, y lo vuelve a cargar verificando su integridad.
* ``prediccion``: convierte los datos que envía el banco en la tabla que espera
  el modelo y devuelve la probabilidad, el decil y la decisión de llamar.
* ``servicio``: la interfaz web que expone esas predicciones.

El módulo ``monitoreo`` acompaña al despliegue: compara los datos que llegan en
producción con los del entrenamiento para avisar cuando se alejan.
"""

from depositos.deployment.paquete import (
    CARPETA_PREDETERMINADA,
    Paquete,
    cargar_paquete,
    empaquetar,
)
from depositos.deployment.prediccion import (
    COLUMNAS_RECIBIDAS,
    construir_tabla,
    priorizar,
    puntuar,
    puntuar_tabla,
    validar_lote,
)

__all__ = [
    "CARPETA_PREDETERMINADA",
    "COLUMNAS_RECIBIDAS",
    "Paquete",
    "cargar_paquete",
    "construir_tabla",
    "empaquetar",
    "priorizar",
    "puntuar",
    "puntuar_tabla",
    "validar_lote",
]
