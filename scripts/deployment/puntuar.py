"""Puntuación por lotes: ordena una lista de campaña y vigila su población.

Es la segunda forma de usar el modelo en producción, la que corresponde al caso
de negocio: una vez al mes el banco arma la lista de clientes a contactar y este
comando la devuelve ordenada, con la marca de a quiénes llamar.

Junto a la lista escribe un reporte de monitoreo que compara los clientes
recibidos con los del entrenamiento. Si el reporte sale en estado de alerta, la
lista se entrega igual pero conviene revisar el modelo antes de usarla.

Uso, desde la raíz del repositorio:

    python scripts/deployment/puntuar.py --entrada lista.csv --salida lista_priorizada.csv
"""

import argparse
import json
from pathlib import Path

import pandas as pd

from depositos.deployment import cargar_paquete, construir_tabla, priorizar, puntuar_tabla, validar_lote
from depositos.deployment.monitoreo import comparar
from depositos.deployment.paquete import CARPETA_PREDETERMINADA, FRACCION_LLAMADA

def leer(archivo: Path) -> pd.DataFrame:
    """Lee la lista de clientes en formato CSV o parquet."""
    if archivo.suffix == ".parquet":
        return pd.read_parquet(archivo)
    return pd.read_csv(archivo)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--entrada", required=True, help="archivo CSV o parquet con la lista de clientes")
    parser.add_argument("--salida", required=True, help="archivo CSV con la lista priorizada")
    parser.add_argument("--paquete", default=str(CARPETA_PREDETERMINADA), help="carpeta del paquete")
    parser.add_argument("--monitoreo", default=None, help="archivo JSON del reporte de monitoreo")
    parser.add_argument("--identificador", default=None, help="columna que identifica al cliente")
    parser.add_argument(
        "--capacidad",
        type=float,
        default=FRACCION_LLAMADA,
        help="proporción del lote a la que alcanza la campaña",
    )
    args = parser.parse_args()

    entrada = Path(args.entrada)
    clientes = leer(entrada)
    paquete = cargar_paquete(args.paquete)

    # La tabla se arma una sola vez y se reutiliza para puntuar y para vigilar.
    try:
        tabla = construir_tabla(clientes.to_dict(orient="records"), paquete.columnas)
        validar_lote(tabla, paquete)
    except ValueError as error:
        raise SystemExit(f"{error}\nRevise el archivo {entrada} y vuelva a ejecutar.")
    resultado = priorizar(puntuar_tabla(paquete, tabla), args.capacidad)
    if args.identificador:
        if args.identificador not in clientes.columns:
            raise SystemExit(f"La columna {args.identificador} no está en {entrada}")
        resultado.insert(0, args.identificador, clientes[args.identificador].to_numpy())

    salida = Path(args.salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    resultado.sort_values("posicion").to_csv(salida, index=False)

    reporte = comparar(paquete.referencia, tabla, resultado["probabilidad"].to_numpy())
    reporte["version_del_modelo"] = paquete.version
    archivo_monitoreo = Path(args.monitoreo) if args.monitoreo else salida.with_name(salida.stem + "_monitoreo.json")
    archivo_monitoreo.write_text(json.dumps(reporte, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    seleccionados = int(resultado["llamar"].sum())
    sobre_umbral = int(resultado["supera_umbral"].sum())
    print(f"Clientes puntuados: {len(resultado):,} · lista guardada en {salida}")
    print(f"Para llamar: {seleccionados:,} ({seleccionados / max(1, len(resultado)):.1%}), los mejores del lote")
    print(
        f"Sobre el umbral del modelo, {paquete.umbral:.4f}: {sobre_umbral:,} "
        f"({sobre_umbral / max(1, len(resultado)):.1%} del lote frente al {FRACCION_LLAMADA:.0%} del entrenamiento)"
    )
    print(f"Monitoreo: estado {reporte['estado']} · reporte en {archivo_monitoreo}")
    peores = list(reporte["variables"].items())[:3]
    for variable, dato in peores:
        print(f"  {variable:<22} PSI {dato['psi']:.3f} · {dato['estado']}")


if __name__ == "__main__":
    main()
