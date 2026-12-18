"""Servicio web que entrega las predicciones del modelo.

El servicio no guarda estado: carga el paquete de despliegue una sola vez, al
arrancar, y cada petición se resuelve con ese modelo en memoria. Eso permite
levantar varias copias detrás de un balanceador y repartir la carga entre
ellas sin coordinación alguna.

Rutas:

* ``GET /salud``: si el servicio está listo. La usa el orquestador.
* ``GET /modelo``: la ficha del modelo en servicio.
* ``POST /predicciones``: la lista de clientes a puntuar.
* ``GET /docs``: la documentación interactiva que genera FastAPI.

Configuración, por variables de entorno:

* ``DEPOSITOS_PAQUETE``: carpeta del paquete de despliegue.
* ``DEPOSITOS_API_CLAVE``: si está definida, cada petición debe traer esa clave
  en la cabecera ``X-API-Key``.
* ``DEPOSITOS_VERIFICAR_HUELLA``: ``0`` desactiva la comprobación de integridad
  del archivo del modelo. Solo para pruebas.
"""

from __future__ import annotations

import logging
import os
import secrets
import time
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, HTTPException, Request, status
from fastapi.responses import JSONResponse

from depositos import __version__
from depositos.deployment.esquemas import (
    Cliente,
    InformacionDelModelo,
    PeticionDePrediccion,
    Prediccion,
    RespuestaDePrediccion,
    Salud,
)
from depositos.deployment.paquete import CARPETA_PREDETERMINADA, cargar_paquete
from depositos.deployment.prediccion import COLUMNAS_RECIBIDAS, puntuar

VARIABLE_PAQUETE = "DEPOSITOS_PAQUETE"
VARIABLE_CLAVE = "DEPOSITOS_API_CLAVE"
VARIABLE_HUELLA = "DEPOSITOS_VERIFICAR_HUELLA"
CABECERA_CLAVE = "X-API-Key"

registro = logging.getLogger("depositos.servicio")

# El paquete vive en el estado de la aplicación; esta variable guarda la copia
# que usan las rutas y se llena al arrancar.
_estado: dict = {"paquete": None, "error": None}


def _carpeta_del_paquete() -> str:
    return os.environ.get(VARIABLE_PAQUETE, str(CARPETA_PREDETERMINADA))


def cargar_en_memoria() -> None:
    """Carga el paquete al arrancar y deja constancia si no se pudo.

    Un fallo al cargar no tumba el proceso: el servicio queda en pie y responde
    que no está listo, que es lo que el orquestador necesita para no enviarle
    tráfico mientras se corrige el despliegue.
    """
    try:
        verificar = os.environ.get(VARIABLE_HUELLA, "1") != "0"
        _estado["paquete"] = cargar_paquete(_carpeta_del_paquete(), verificar=verificar)
        _estado["error"] = None
        registro.info(
            "modelo cargado",
            extra={"version": _estado["paquete"].version, "umbral": _estado["paquete"].umbral},
        )
        diferencias = _estado["paquete"].diferencias_de_entorno()
        if diferencias:
            registro.warning(
                "el entorno no coincide con el del empaquetado: %s",
                ", ".join(
                    f"{nombre} {dato['paquete']} frente a {dato['entorno']}"
                    for nombre, dato in diferencias.items()
                ),
            )
    except Exception as error:  # el detalle queda en el registro, no en la respuesta
        _estado["paquete"] = None
        _estado["error"] = str(error)
        registro.error("no se pudo cargar el modelo: %s", error)


@asynccontextmanager
async def _ciclo_de_vida(app: FastAPI):
    cargar_en_memoria()
    yield
    _estado["paquete"] = None


app = FastAPI(
    title="Predicción de aceptación de depósitos a término",
    description=(
        "Ordena a los clientes de una campaña de telemercadeo por su probabilidad "
        "de aceptar un depósito a término, para llamar primero a los más probables."
    ),
    version=__version__,
    lifespan=_ciclo_de_vida,
)


def verificar_clave(x_api_key: str | None = Header(default=None, alias=CABECERA_CLAVE)) -> None:
    """Exige la clave de acceso cuando el despliegue la tiene configurada."""
    esperada = os.environ.get(VARIABLE_CLAVE)
    if not esperada:
        return
    if not x_api_key or not secrets.compare_digest(x_api_key, esperada):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Clave de acceso ausente o incorrecta")


def _paquete_listo():
    paquete = _estado["paquete"]
    if paquete is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "El modelo no está disponible")
    return paquete


@app.get("/salud", response_model=Salud, summary="Estado del servicio", tags=["operación"])
def salud() -> Salud:
    """Dice si hay un modelo cargado y cuál es."""
    paquete = _estado["paquete"]
    if paquete is None:
        return Salud(estado="sin modelo")
    return Salud(estado="listo", version_del_modelo=paquete.version)


@app.get("/modelo", response_model=InformacionDelModelo, summary="Ficha del modelo", tags=["operación"])
def informacion_del_modelo() -> InformacionDelModelo:
    """Describe el modelo en servicio, su umbral y el desempeño que se le midió."""
    paquete = _paquete_listo()
    metadatos = paquete.metadatos
    return InformacionDelModelo(
        nombre=metadatos["nombre"],
        version=metadatos["version"],
        creado=metadatos["creado"],
        estimador=metadatos["modelo"]["estimador"],
        huella=metadatos["modelo"]["sha256"][:12],
        umbral=paquete.umbral,
        fraccion_llamada=metadatos["decision"]["fraccion_llamada"],
        columnas_recibidas=COLUMNAS_RECIBIDAS,
        calidad=metadatos.get("calidad", {}),
        entorno=metadatos["entorno"],
        diferencias_de_entorno=paquete.diferencias_de_entorno(),
    )


@app.post(
    "/predicciones",
    response_model=RespuestaDePrediccion,
    summary="Puntúa una lista de clientes",
    tags=["predicción"],
    dependencies=[Depends(verificar_clave)],
)
def predecir(peticion: PeticionDePrediccion) -> RespuestaDePrediccion:
    """Devuelve la probabilidad, el decil y la decisión de llamar de cada cliente.

    Toda la lista se puntúa de una vez. El registro guarda el tamaño del lote y
    el tiempo empleado, nunca los datos del cliente.
    """
    paquete = _paquete_listo()
    comienzo = time.perf_counter()
    resultado = puntuar(paquete, [cliente.a_registro() for cliente in peticion.clientes])
    milisegundos = (time.perf_counter() - comienzo) * 1000

    predicciones = [
        Prediccion(
            indice=posicion,
            probabilidad=round(float(fila.probabilidad), 6),
            decil=int(fila.decil),
            llamar=bool(fila.llamar),
        )
        for posicion, fila in enumerate(resultado.itertuples())
    ]
    registro.info(
        "predicción atendida",
        extra={
            "clientes": len(predicciones),
            "milisegundos": round(milisegundos, 2),
            "version": paquete.version,
        },
    )
    return RespuestaDePrediccion(
        version_del_modelo=paquete.version,
        umbral=paquete.umbral,
        clientes=len(predicciones),
        seleccionados=int(resultado["llamar"].sum()),
        milisegundos=round(milisegundos, 2),
        predicciones=predicciones,
    )


@app.exception_handler(ValueError)
async def _error_de_datos(request: Request, error: ValueError) -> JSONResponse:
    """Convierte un dato inválido en una respuesta 422 en lugar de un error 500."""
    registro.warning("petición rechazada: %s", error)
    return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, content={"detail": str(error)})


# Ejemplo de cliente para la documentación interactiva.
EJEMPLO = {
    "age": 35,
    "job": "admin.",
    "marital": "married",
    "education": "university.degree",
    "default": "no",
    "housing": "yes",
    "loan": "no",
    "contact": "cellular",
    "month": "may",
    "day_of_week": "mon",
    "campaign": 1,
    "pdays": 999,
    "previous": 0,
    "poutcome": "nonexistent",
    "emp.var.rate": -1.8,
    "cons.price.idx": 92.89,
    "cons.conf.idx": -46.2,
    "euribor3m": 1.29,
    "nr.employed": 5099.1,
}
Cliente.model_config["json_schema_extra"] = {"examples": [EJEMPLO]}
