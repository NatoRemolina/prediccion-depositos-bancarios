"""Medición: cuánto cuesta una predicción y cuánto se ha movido la población.

Deja por escrito las dos cosas que la documentación de infraestructura afirma,
para que no haya que creer en ellas: el tiempo de una petición según el tamaño
del lote, con la memoria que ocupa el proceso, y el índice de estabilidad de un
lote reciente frente a la población de entrenamiento.

Escribe ``docs/deployment/resultados_rendimiento.json`` y las dos figuras de
``docs/deployment/figuras``. Las cifras dependen de la máquina; lo que no
depende de ella es la forma de las curvas ni el diagnóstico del monitoreo.

Requiere el paquete de despliegue y los datos procesados.

Uso, desde la raíz del repositorio:

    python scripts/deployment/medir.py
"""

import argparse
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from depositos.deployment import cargar_paquete, construir_tabla, priorizar, puntuar_tabla
from depositos.deployment.monitoreo import comparar
from depositos.deployment.paquete import CARPETA_PREDETERMINADA, FRACCION_LLAMADA
from depositos.deployment.prediccion import COLUMNAS_RECIBIDAS
from depositos.preprocessing.limpieza import CODIGO_SIN_CONTACTO
from depositos.visualization.despliegue import figura_monitoreo, figura_rendimiento

TAMANOS = [1, 10, 100, 1000, 5000]
REPETICIONES = 30
CALENTAMIENTO = 5
CONTACTOS_RECIENTES = 8000


MEDIDA_DE_MEMORIA = """
import platform, resource, sys
sys.path.insert(0, "src")
from depositos.deployment import cargar_paquete
from depositos.deployment.servicio import app  # noqa: F401
cargar_paquete(sys.argv[1])
maxima = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
print(maxima / 1024**2 if platform.system() == "Darwin" else maxima / 1024)
"""


def memoria_del_servicio_mb(carpeta: str) -> float:
    """Memoria de un proceso que solo tiene cargado el modelo y el servicio.

    Se mide en un proceso aparte a propósito: medirla aquí sumaría los datos
    que este script carga para medir, y el resultado diría más de la medición
    que del servicio.
    """
    salida = subprocess.run(
        [sys.executable, "-c", MEDIDA_DE_MEMORIA, carpeta], capture_output=True, text=True, check=True
    )
    return float(salida.stdout.strip())


def como_las_envia_el_banco(datos: pd.DataFrame) -> list[dict]:
    """Rehace la columna ``pdays`` para enviar los datos como llegan del banco."""
    tabla = datos.copy()
    tabla["pdays"] = tabla["dias_desde_contacto"].fillna(CODIGO_SIN_CONTACTO).astype(int)
    return tabla[COLUMNAS_RECIBIDAS].to_dict(orient="records")


def medir_latencia(cliente, registros: list[dict]) -> list[dict]:
    """Tiempo de una petición completa, por tamaño de lote, contra el servicio."""
    mediciones = []
    for cantidad in TAMANOS:
        cuerpo = {"clientes": [registros[i % len(registros)] for i in range(cantidad)]}
        for _ in range(CALENTAMIENTO):
            cliente.post("/predicciones", json=cuerpo)
        tiempos = []
        for _ in range(REPETICIONES):
            inicio = time.perf_counter()
            respuesta = cliente.post("/predicciones", json=cuerpo)
            tiempos.append((time.perf_counter() - inicio) * 1000)
            respuesta.raise_for_status()
        tiempos.sort()
        mediana = float(np.median(tiempos))
        mediciones.append(
            {
                "clientes": cantidad,
                "mediana_ms": round(mediana, 1),
                "percentil_95_ms": round(tiempos[int(0.95 * len(tiempos)) - 1], 1),
                "ms_por_cliente": round(mediana / cantidad, 3),
            }
        )
        print(
            f"  {cantidad:>5} clientes · mediana {mediana:7.1f} ms · "
            f"p95 {mediciones[-1]['percentil_95_ms']:7.1f} ms · {mediciones[-1]['ms_por_cliente']:7.3f} ms por cliente"
        )
    return mediciones


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--procesados", default="data/processed", help="carpeta de datos procesados")
    parser.add_argument("--paquete", default=str(CARPETA_PREDETERMINADA), help="carpeta del paquete")
    parser.add_argument("--reportes", default="docs/deployment", help="carpeta de resultados y figuras")
    args = parser.parse_args()

    from fastapi.testclient import TestClient

    from depositos.deployment.servicio import VARIABLE_PAQUETE, app

    paquete = cargar_paquete(args.paquete)
    limpios = pd.read_parquet(Path(args.procesados) / "depositos.parquet")
    recientes = limpios.sort_values("orden").tail(CONTACTOS_RECIENTES)
    registros = como_las_envia_el_banco(recientes)

    print(f"Modelo {paquete.version} · {len(registros):,} contactos recientes para medir")
    print("Latencia del servicio, mediana de 30 peticiones por tamaño:")
    os.environ[VARIABLE_PAQUETE] = args.paquete
    with TestClient(app) as cliente:
        mediciones = medir_latencia(cliente, registros)
    memoria = memoria_del_servicio_mb(args.paquete)
    print(f"Memoria del proceso con el modelo cargado: {memoria:.0f} MB")

    tabla = construir_tabla(registros, paquete.columnas)
    resultado = priorizar(puntuar_tabla(paquete, tabla), FRACCION_LLAMADA)
    reporte = comparar(paquete.referencia, tabla, resultado["probabilidad"].to_numpy())
    print(
        f"Monitoreo del lote reciente: estado {reporte['estado']} · "
        f"índice del puntaje {reporte['puntaje']['psi']}"
    )
    print(
        f"Sobre el umbral del modelo: {resultado['supera_umbral'].mean():.1%} del lote, "
        f"frente al {FRACCION_LLAMADA:.0%} del entrenamiento"
    )

    reportes = Path(args.reportes)
    resultados = {
        "version_del_modelo": paquete.version,
        "maquina": {
            "sistema": platform.system(),
            "python": platform.python_version(),
            "procesos": 1,
        },
        "latencia": mediciones,
        "repeticiones": REPETICIONES,
        "memoria_mb": round(memoria),
        "modelo_kb": round(paquete.metadatos["modelo"]["bytes"] / 1024, 1),
        "lote_reciente": {
            "contactos": len(registros),
            "sobre_el_umbral": round(float(resultado["supera_umbral"].mean()), 4),
            "estado_del_monitoreo": reporte["estado"],
            "psi_del_puntaje": reporte["puntaje"]["psi"],
            "psi_por_variable": {nombre: dato["psi"] for nombre, dato in reporte["variables"].items()},
        },
    }
    archivo = reportes / "resultados_rendimiento.json"
    archivo.write_text(json.dumps(resultados, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    figuras = [
        figura_rendimiento(mediciones, reportes / "figuras" / "01_rendimiento.png"),
        figura_monitoreo(reporte, reportes / "figuras" / "02_monitoreo.png"),
    ]
    print(f"Resultados guardados en {archivo}")
    for figura in figuras:
        print(f"Figura guardada en {figura}")


if __name__ == "__main__":
    main()
