"""Pruebas del empaquetado, la predicción, el monitoreo y el servicio web.

Todas usan datos sintéticos y un modelo entrenado al vuelo, de modo que se
ejecutan sin haber descargado los datos ni entrenado el modelo real.
"""

import json

import numpy as np
import pandas as pd
import pytest

from depositos.database.carga import COLUMNAS
from depositos.deployment import (
    cargar_paquete,
    construir_tabla,
    empaquetar,
    priorizar,
    puntuar,
    validar_lote,
)
from depositos.deployment.esquemas import Cliente
from depositos.deployment.monitoreo import ALERTA, comparar, psi, resumen_de_referencia
from depositos.deployment.paquete import ARCHIVO_MODELO, FRACCION_LLAMADA
from depositos.deployment.prediccion import asignar_deciles
from depositos.models import crear_flujo
from depositos.preprocessing import preprocesar
from depositos.preprocessing.caracteristicas import separar_entradas

CLIENTE = {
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


@pytest.fixture(scope="module")
def procesados() -> pd.DataFrame:
    """600 contactos sintéticos ya preprocesados, con señal en ``euribor3m``."""
    rng = np.random.default_rng(0)
    n = 600
    euribor = rng.choice([4.857, 1.299], n)
    acepta = rng.random(n) < np.where(euribor < 2, 0.5, 0.1)
    crudos = pd.DataFrame(
        {
            "age": rng.integers(18, 90, n),
            "job": rng.choice(["admin.", "student", "retired", "unknown"], n),
            "marital": rng.choice(["married", "single"], n),
            "education": rng.choice(["basic.4y", "high.school", "university.degree"], n),
            "default": rng.choice(["no", "unknown"], n),
            "housing": rng.choice(["yes", "no"], n),
            "loan": rng.choice(["yes", "no"], n),
            "contact": rng.choice(["cellular", "telephone"], n),
            "month": rng.choice(["mar", "may", "nov"], n),
            "day_of_week": rng.choice(["mon", "tue", "fri"], n),
            "duration": rng.integers(0, 1000, n),
            "campaign": rng.integers(1, 40, n),
            "pdays": rng.choice([999, 3, 6], n, p=[0.9, 0.05, 0.05]),
            "previous": rng.integers(0, 3, n),
            "poutcome": rng.choice(["nonexistent", "failure", "success"], n),
            "emp.var.rate": rng.choice([1.1, -1.8], n),
            "cons.price.idx": rng.choice([93.994, 92.893], n),
            "cons.conf.idx": rng.choice([-36.4, -46.2], n),
            "euribor3m": euribor,
            "nr.employed": rng.choice([5191.0, 5099.1], n),
            "y": np.where(acepta, "yes", "no"),
        }
    ).astype(COLUMNAS)
    return preprocesar(crudos)


@pytest.fixture(scope="module")
def carpeta_del_paquete(procesados, tmp_path_factory):
    """Entrena un modelo pequeño y lo empaqueta en una carpeta temporal."""
    entradas, objetivo = separar_entradas(procesados)
    modelo = crear_flujo("logistica", "completo").fit(entradas, objetivo)
    destino = tmp_path_factory.mktemp("paquete")
    empaquetar(modelo, procesados, destino, calidad={"metricas": {"captura": 0.6}}, version="1.0.0-prueba")
    return destino


@pytest.fixture(scope="module")
def paquete(carpeta_del_paquete):
    return cargar_paquete(carpeta_del_paquete)


# --- Empaquetado ---------------------------------------------------------


def test_el_paquete_guarda_modelo_metadatos_y_referencia(carpeta_del_paquete):
    archivos = {archivo.name for archivo in carpeta_del_paquete.iterdir()}
    assert archivos == {ARCHIVO_MODELO, "metadatos.json", "referencia.json", "requisitos.txt"}
    requisitos = (carpeta_del_paquete / "requisitos.txt").read_text(encoding="utf-8")
    assert "scikit-learn==" in requisitos
    metadatos = json.loads((carpeta_del_paquete / "metadatos.json").read_text(encoding="utf-8"))
    assert metadatos["version"] == "1.0.0-prueba"
    assert metadatos["entradas"]["columnas_del_modelo"][0] == "age"
    assert "scikit-learn" in metadatos["entorno"]


def test_el_umbral_deja_fuera_la_fraccion_que_no_se_llama(paquete, procesados):
    entradas, _ = separar_entradas(procesados)
    puntajes = paquete.modelo.predict_proba(entradas)[:, 1]
    seleccionados = (puntajes >= paquete.umbral).mean()
    assert seleccionados == pytest.approx(FRACCION_LLAMADA, abs=0.02)


def test_cargar_rechaza_un_modelo_que_no_coincide_con_su_huella(tmp_path, carpeta_del_paquete):
    import shutil

    copia = tmp_path / "copia"
    shutil.copytree(carpeta_del_paquete, copia)
    (copia / ARCHIVO_MODELO).write_bytes(b"otro contenido")
    with pytest.raises(ValueError, match="huella"):
        cargar_paquete(copia)


def test_el_paquete_avisa_cuando_el_entorno_no_es_el_del_empaquetado(paquete):
    assert paquete.diferencias_de_entorno() == {}
    cambiado = paquete.metadatos["entorno"] | {"scikit-learn": "0.0.0"}
    otro = type(paquete)(paquete.modelo, paquete.metadatos | {"entorno": cambiado}, paquete.referencia)
    diferencias = otro.diferencias_de_entorno()
    assert diferencias["scikit-learn"]["paquete"] == "0.0.0"
    assert diferencias["scikit-learn"]["entorno"] != "0.0.0"


def test_cargar_avisa_cuando_no_hay_paquete(tmp_path):
    with pytest.raises(FileNotFoundError, match="empaquetar"):
        cargar_paquete(tmp_path / "no_existe")


# --- Predicción ----------------------------------------------------------


def test_la_tabla_deriva_el_contacto_previo_igual_que_el_preprocesamiento():
    sin_contacto = dict(CLIENTE)
    con_contacto = dict(CLIENTE, pdays=6)
    tabla = construir_tabla([sin_contacto, con_contacto])
    assert "pdays" not in tabla.columns
    assert tabla["contacto_previo"].tolist() == [0, 1]
    assert tabla["dias_desde_contacto"].isna().tolist() == [True, False]
    assert tabla.loc[1, "dias_desde_contacto"] == 6


def test_la_tabla_reclama_las_columnas_que_faltan():
    incompleto = {clave: valor for clave, valor in CLIENTE.items() if clave != "euribor3m"}
    with pytest.raises(ValueError, match="euribor3m"):
        construir_tabla([incompleto])


def test_los_deciles_van_del_mejor_al_peor():
    cortes = [0.5, 0.4, 0.3, 0.25, 0.2, 0.15, 0.1, 0.05, 0.01]
    # El decil 1 empieza en 0,5, que es el corte del 10 % mejor puntuado.
    deciles = asignar_deciles(np.array([0.9, 0.5, 0.45, 0.005]), cortes)
    assert deciles.tolist() == [1, 1, 2, 10]
    assert asignar_deciles(np.array([1.0]), cortes).tolist() == [1]
    assert asignar_deciles(np.array([0.0]), cortes).tolist() == [10]


def test_la_puntuacion_devuelve_probabilidad_decil_y_decision(paquete):
    resultado = puntuar(paquete, [CLIENTE, dict(CLIENTE, euribor3m=4.857, age=70)])
    assert list(resultado.columns) == ["probabilidad", "decil", "supera_umbral"]
    assert resultado["probabilidad"].between(0, 1).all()
    assert (resultado["supera_umbral"] == (resultado["probabilidad"] >= paquete.umbral)).all()


def test_el_umbral_coincide_con_el_corte_del_segundo_decil(paquete):
    # De esta igualdad depende que superar el umbral equivalga a estar en los
    # dos mejores deciles. Se rompería si la fracción de llamada dejara de ser
    # un múltiplo de un décimo.
    assert paquete.umbral == pytest.approx(paquete.cortes_de_decil[1])
    resultado = puntuar(paquete, [dict(CLIENTE, age=edad) for edad in (22, 35, 48, 61, 74)])
    assert ((resultado["decil"] <= 2) == resultado["supera_umbral"]).all()


def test_puntuar_de_a_uno_da_el_mismo_resultado_que_en_lote(paquete):
    clientes = [dict(CLIENTE, age=edad) for edad in (25, 45, 65)]
    en_lote = puntuar(paquete, clientes)["probabilidad"].to_numpy()
    uno_a_uno = [puntuar(paquete, [cliente])["probabilidad"].iloc[0] for cliente in clientes]
    assert en_lote == pytest.approx(uno_a_uno)


def test_la_priorizacion_llama_a_los_mejores_segun_la_capacidad(paquete):
    clientes = [dict(CLIENTE, age=edad, euribor3m=tasa) for edad in (25, 45, 65, 70) for tasa in (1.29, 4.86)]
    resultado = priorizar(puntuar(paquete, clientes), capacidad=0.25)
    assert resultado["llamar"].sum() == 2
    mejores = resultado.nlargest(2, "probabilidad").index
    assert resultado.loc[mejores, "llamar"].all()
    assert set(resultado["posicion"]) == set(range(1, len(clientes) + 1))
    mejor = resultado.loc[resultado["posicion"] == 1, "probabilidad"].iloc[0]
    assert mejor == resultado["probabilidad"].max()
    # La marca del umbral absoluto se conserva aparte de la decisión del lote.
    assert "supera_umbral" in resultado.columns


def test_la_capacidad_debe_ser_una_proporcion(paquete):
    resultado = puntuar(paquete, [CLIENTE])
    for invalida in (0, 1.5, -0.2):
        with pytest.raises(ValueError, match="capacidad"):
            priorizar(resultado, invalida)


def test_el_lote_rechaza_categorias_que_el_modelo_no_vio(paquete):
    tabla = construir_tabla([dict(CLIENTE, job="astronauta")], paquete.columnas)
    with pytest.raises(ValueError, match="job"):
        validar_lote(tabla, paquete)


@pytest.mark.parametrize(
    "invalido", [{"age": 5}, {"age": 200}, {"campaign": 0}, {"previous": -1}, {"euribor3m": -2.0}]
)
def test_el_lote_rechaza_valores_fuera_de_rango(paquete, invalido):
    tabla = construir_tabla([dict(CLIENTE, **invalido)], paquete.columnas)
    with pytest.raises(ValueError, match="fuera de rango"):
        validar_lote(tabla, paquete)


def test_puntuar_con_validacion_acepta_un_cliente_correcto(paquete):
    assert len(puntuar(paquete, [CLIENTE], validar=True)) == 1
    with pytest.raises(ValueError):
        puntuar(paquete, [dict(CLIENTE, age=5)], validar=True)


def test_un_lote_mas_pequeno_que_la_capacidad_no_obliga_a_llamar(paquete):
    # Con un solo cliente y capacidad del 20 %, el cupo es cero: la capacidad
    # es un tope, no un piso de una llamada.
    resultado = priorizar(puntuar(paquete, [dict(CLIENTE, age=30)]), capacidad=0.20)
    assert resultado["llamar"].sum() == 0
    diez = priorizar(puntuar(paquete, [dict(CLIENTE, age=20 + i) for i in range(10)]), capacidad=0.25)
    assert diez["llamar"].sum() == 2


@pytest.mark.parametrize("valor", [None, "", "sin dato"])
def test_pdays_que_no_es_un_numero_se_rechaza_en_vez_de_invertir_el_contacto(valor):
    with pytest.raises(ValueError, match="pdays"):
        construir_tabla([dict(CLIENTE, pdays=valor)])


@pytest.mark.parametrize("sin_contacto", [999, "999", 999.0])
def test_pdays_se_interpreta_igual_venga_como_venga_del_archivo(sin_contacto):
    # Un CSV puede entregar la columna como texto. Antes, un 999 entre comillas
    # convertía a un cliente nunca contactado en uno contactado hace 999 días.
    tabla = construir_tabla([dict(CLIENTE, pdays=sin_contacto), dict(CLIENTE, pdays="3")])
    assert tabla["contacto_previo"].tolist() == [0, 1]
    assert tabla["dias_desde_contacto"].tolist()[1] == 3.0


# --- Monitoreo -----------------------------------------------------------


def test_el_psi_es_cero_entre_distribuciones_iguales():
    proporciones = {"a": 0.5, "b": 0.3, "c": 0.2}
    assert psi(proporciones, proporciones) == pytest.approx(0, abs=1e-9)


def test_el_psi_crece_cuando_la_poblacion_se_corre():
    leve = psi({"a": 0.5, "b": 0.5}, {"a": 0.55, "b": 0.45})
    fuerte = psi({"a": 0.5, "b": 0.5}, {"a": 0.95, "b": 0.05})
    assert leve < fuerte
    assert fuerte > ALERTA


def test_sin_referencia_el_monitoreo_lo_dice_en_vez_de_callarlo(procesados):
    entradas, _ = separar_entradas(procesados)
    reporte = comparar({}, entradas)
    assert reporte["estado"] == "sin referencia"


def test_el_monitoreo_marca_una_poblacion_distinta(procesados):
    entradas, _ = separar_entradas(procesados)
    referencia = resumen_de_referencia(entradas)
    igual = comparar(referencia, entradas)
    assert igual["estado"] == "estable"

    distinta = entradas.copy()
    distinta["job"] = "retired"
    distinta["age"] = distinta["age"] + 40
    alterada = comparar(referencia, distinta)
    assert alterada["estado"] == "alerta"
    assert alterada["variables"]["job"]["psi"] > igual["variables"]["job"]["psi"]


# --- Servicio web --------------------------------------------------------


@pytest.fixture
def cliente_http(carpeta_del_paquete, monkeypatch):
    """Cliente de prueba contra el servicio, con el paquete temporal cargado."""
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient

    from depositos.deployment.servicio import VARIABLE_CLAVE, VARIABLE_PAQUETE, app

    monkeypatch.setenv(VARIABLE_PAQUETE, str(carpeta_del_paquete))
    monkeypatch.delenv(VARIABLE_CLAVE, raising=False)
    with TestClient(app) as cliente:
        yield cliente


def test_salud_y_ficha_del_modelo(cliente_http):
    salud = cliente_http.get("/salud")
    assert salud.status_code == 200
    assert salud.json() == {"estado": "listo", "version_del_modelo": "1.0.0-prueba"}

    ficha = cliente_http.get("/modelo").json()
    assert ficha["version"] == "1.0.0-prueba"
    assert ficha["fraccion_llamada"] == FRACCION_LLAMADA
    assert "pdays" in ficha["columnas_recibidas"]
    assert "duration" not in ficha["columnas_recibidas"]


def test_predice_una_lista_y_cuenta_los_que_superan_el_umbral(cliente_http):
    respuesta = cliente_http.post("/predicciones", json={"clientes": [CLIENTE, dict(CLIENTE, age=70)]})
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["clientes"] == 2
    assert [p["indice"] for p in cuerpo["predicciones"]] == [0, 1]
    assert cuerpo["sobre_el_umbral"] == sum(p["supera_umbral"] for p in cuerpo["predicciones"])
    assert all(1 <= p["decil"] <= 10 for p in cuerpo["predicciones"])


def test_rechaza_una_peticion_demasiado_grande_sin_devolver_los_datos(cliente_http):
    respuesta = cliente_http.post("/predicciones", json={"clientes": [CLIENTE] * 5001})
    assert respuesta.status_code == 422
    # El rechazo no puede devolver la lista entera que se envió.
    assert len(respuesta.content) < 500
    assert "5000" in respuesta.json()["detail"]


def test_una_clave_con_caracteres_no_ascii_se_rechaza_sin_error_del_servidor(cliente_http, monkeypatch):
    from depositos.deployment.servicio import CABECERA_CLAVE, VARIABLE_CLAVE

    monkeypatch.setenv(VARIABLE_CLAVE, "clave-de-prueba")
    # La cabecera viaja en bytes, que es como puede llegar de un cliente real.
    respuesta = cliente_http.post(
        "/predicciones", json={"clientes": [CLIENTE]}, headers={CABECERA_CLAVE: "clavé".encode("latin-1")}
    )
    assert respuesta.status_code == 401


def test_rechaza_un_cliente_con_datos_invalidos(cliente_http):
    for invalido in (dict(CLIENTE, job="astronauta"), dict(CLIENTE, age=5), {"age": 35}):
        respuesta = cliente_http.post("/predicciones", json={"clientes": [invalido]})
        assert respuesta.status_code == 422


def test_la_clave_de_acceso_protege_las_predicciones_y_la_ficha(cliente_http, monkeypatch):
    from depositos.deployment.servicio import CABECERA_CLAVE, VARIABLE_CLAVE

    monkeypatch.setenv(VARIABLE_CLAVE, "clave-de-prueba")
    cuerpo = {"clientes": [CLIENTE]}
    assert cliente_http.post("/predicciones", json=cuerpo).status_code == 401
    assert cliente_http.post("/predicciones", json=cuerpo, headers={CABECERA_CLAVE: "otra"}).status_code == 401
    con_clave = cliente_http.post("/predicciones", json=cuerpo, headers={CABECERA_CLAVE: "clave-de-prueba"})
    assert con_clave.status_code == 200

    # La ficha del modelo expone el umbral y el desempeño: también va protegida.
    assert cliente_http.get("/modelo").status_code == 401
    assert cliente_http.get("/modelo", headers={CABECERA_CLAVE: "clave-de-prueba"}).status_code == 200

    # La salud no se protege: el orquestador debe poder consultarla siempre.
    assert cliente_http.get("/salud").status_code == 200


def test_el_esquema_acepta_los_nombres_con_punto_y_los_devuelve_igual():
    cliente = Cliente(**CLIENTE)
    registro = cliente.a_registro()
    assert registro["emp.var.rate"] == CLIENTE["emp.var.rate"]
    assert set(registro) == set(CLIENTE)


def test_el_servicio_avisa_cuando_no_hay_modelo(tmp_path, monkeypatch):
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient

    from depositos.deployment.servicio import VARIABLE_PAQUETE, app

    monkeypatch.setenv(VARIABLE_PAQUETE, str(tmp_path / "vacio"))
    with TestClient(app) as cliente:
        salud = cliente.get("/salud")
        # El código de estado es lo que miran las sondas, no solo el cuerpo.
        assert salud.status_code == 503
        assert salud.json()["estado"] == "sin modelo"
        assert cliente.post("/predicciones", json={"clientes": [CLIENTE]}).status_code == 503
