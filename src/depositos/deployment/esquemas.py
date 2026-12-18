"""Contrato de datos del servicio: qué se recibe y qué se devuelve.

Los esquemas son la primera defensa del modelo en producción. Un cliente con
una profesión escrita de otra manera, una edad imposible o un campo ausente se
rechaza aquí, con un mensaje que dice qué está mal, en lugar de llegar al
modelo y producir una predicción sin sentido.

Los valores admitidos en cada campo son los del diccionario de datos del
proyecto, en ``docs/data/data_dictionary.md``.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from depositos.preprocessing.limpieza import CODIGO_SIN_CONTACTO

MAXIMO_POR_PETICION = 5000
# Tope del cuerpo de la petición, en bytes. Una lista de 5.000 clientes ocupa
# cerca de 1,7 MB; el resto es una petición mal formada o un abuso.
MAXIMO_DE_BYTES = 8 * 1024 * 1024

Profesion = Literal[
    "admin.", "blue-collar", "entrepreneur", "housemaid", "management", "retired",
    "self-employed", "services", "student", "technician", "unemployed", "unknown",
]
EstadoCivil = Literal["divorced", "married", "single", "unknown"]
Educacion = Literal[
    "illiterate", "basic.4y", "basic.6y", "basic.9y", "high.school",
    "professional.course", "university.degree", "unknown",
]
SiNoDesconocido = Literal["no", "yes", "unknown"]
MedioDeContacto = Literal["cellular", "telephone"]
Mes = Literal["mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
DiaDeLaSemana = Literal["mon", "tue", "wed", "thu", "fri"]
ResultadoPrevio = Literal["failure", "nonexistent", "success"]


class Cliente(BaseModel):
    """Un cliente de la lista de campaña, con los campos que el banco ya tiene.

    No se pide la duración de la llamada: solo se conoce al terminarla, de modo
    que no existe en el momento de decidir a quién llamar.
    """

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    age: int = Field(ge=17, le=120, description="Edad en años")
    job: Profesion = Field(description="Profesión u ocupación")
    marital: EstadoCivil = Field(description="Estado civil")
    education: Educacion = Field(description="Nivel educativo")
    default: SiNoDesconocido = Field(description="Tiene crédito en mora")
    housing: SiNoDesconocido = Field(description="Tiene crédito de vivienda")
    loan: SiNoDesconocido = Field(description="Tiene crédito de consumo")
    contact: MedioDeContacto = Field(description="Medio por el que se contacta")
    month: Mes = Field(description="Mes del contacto")
    day_of_week: DiaDeLaSemana = Field(description="Día de la semana del contacto")
    campaign: int = Field(ge=1, le=100, description="Contactos en la campaña actual")
    pdays: int = Field(
        ge=0,
        le=CODIGO_SIN_CONTACTO,
        description=f"Días desde el último contacto; {CODIGO_SIN_CONTACTO} si nunca se contactó",
    )
    previous: int = Field(ge=0, le=50, description="Contactos en campañas anteriores")
    poutcome: ResultadoPrevio = Field(description="Resultado de la campaña anterior")
    emp_var_rate: float = Field(alias="emp.var.rate", description="Variación trimestral del empleo")
    cons_price_idx: float = Field(alias="cons.price.idx", description="Índice de precios al consumidor")
    cons_conf_idx: float = Field(alias="cons.conf.idx", description="Índice de confianza del consumidor")
    euribor3m: float = Field(ge=0, description="Tasa euríbor a tres meses")
    nr_employed: float = Field(alias="nr.employed", gt=0, description="Número de empleados, en miles")

    def a_registro(self) -> dict:
        """Devuelve el cliente con los nombres de columna que usa el modelo."""
        return self.model_dump(by_alias=True)


class PeticionDePrediccion(BaseModel):
    """Lista de clientes a puntuar en una sola petición."""

    model_config = ConfigDict(extra="forbid")

    # El tope de clientes se comprueba en el servicio y no aquí: el error de
    # longitud de pydantic devuelve al cliente la lista entera que envió, y con
    # miles de registros eso convierte un rechazo en una respuesta enorme.
    clientes: list[Cliente] = Field(min_length=1)


class Prediccion(BaseModel):
    """Resultado para un cliente."""

    indice: int = Field(description="Posición del cliente en la lista enviada")
    probabilidad: float = Field(description="Probabilidad estimada de que acepte el depósito")
    decil: int = Field(ge=1, le=10, description="Grupo de puntaje; el 1 reúne al 10 % mejor puntuado")
    supera_umbral: bool = Field(
        description=(
            "Si la probabilidad pasa el umbral del modelo, que deja al 20 % mejor de la "
            "población de entrenamiento. La decisión de a quién llamar en una campaña "
            "concreta se toma por capacidad del lote, no con este indicador"
        )
    )


class RespuestaDePrediccion(BaseModel):
    """Respuesta del servicio: las predicciones y el contexto para interpretarlas."""

    version_del_modelo: str
    umbral: float
    clientes: int
    sobre_el_umbral: int
    milisegundos_de_calculo: float
    predicciones: list[Prediccion]


class Salud(BaseModel):
    """Estado del servicio, para las comprobaciones del orquestador."""

    estado: Literal["listo", "sin modelo"]
    version_del_modelo: str | None = None


class InformacionDelModelo(BaseModel):
    """Ficha del modelo en servicio."""

    nombre: str
    version: str
    creado: str
    estimador: str
    huella: str
    umbral: float
    fraccion_llamada: float
    columnas_recibidas: list[str]
    calidad: dict
    entorno: dict
    diferencias_de_entorno: dict = Field(
        default_factory=dict,
        description="Bibliotecas cuya versión en el servicio no es la del empaquetado",
    )
