"""Servicio: levanta la interfaz web que entrega las predicciones.

Es el archivo principal del despliegue. En producción el contenedor ejecuta
este mismo comando.

Requiere haber empaquetado antes el modelo con scripts/deployment/empaquetar.py.

Por omisión escucha solo en el equipo, que es lo que hace falta en desarrollo.
El contenedor lo arranca con ``--host 0.0.0.0`` para recibir del exterior.

Uso, desde la raíz del repositorio:

    python scripts/deployment/main.py
    python scripts/deployment/main.py --puerto 8080 --host 0.0.0.0

La documentación interactiva queda en http://localhost:8000/docs
"""

import argparse
import os

import uvicorn

from depositos.deployment.paquete import CARPETA_PREDETERMINADA
from depositos.deployment.servicio import VARIABLE_PAQUETE

APLICACION = "depositos.deployment.servicio:app"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--host",
        default=os.environ.get("DEPOSITOS_HOST", "127.0.0.1"),
        help="dirección donde escucha el servicio; en el contenedor, 0.0.0.0",
    )
    parser.add_argument("--puerto", type=int, default=int(os.environ.get("PORT", 8000)))
    parser.add_argument("--trabajadores", type=int, default=1, help="procesos que atienden peticiones")
    parser.add_argument("--paquete", default=None, help="carpeta del paquete de despliegue")
    parser.add_argument("--recargar", action="store_true", help="recargar al cambiar el código; solo en desarrollo")
    args = parser.parse_args()

    if args.paquete:
        os.environ[VARIABLE_PAQUETE] = args.paquete
    carpeta = os.environ.get(VARIABLE_PAQUETE, str(CARPETA_PREDETERMINADA))

    print(f"Paquete de despliegue: {carpeta}")
    print(f"Documentación interactiva: http://localhost:{args.puerto}/docs")
    uvicorn.run(
        APLICACION,
        host=args.host,
        port=args.puerto,
        workers=None if args.recargar else args.trabajadores,
        reload=args.recargar,
        log_level="info",
    )


if __name__ == "__main__":
    main()
