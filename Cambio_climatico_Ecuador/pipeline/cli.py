"""Punto de entrada único:
    python -m pipeline.cli extraer nasa_power --inicio 1981-01-01   (también chirps, era5, oni)
    python -m pipeline.cli transformar                              (raw -> esquema largo + informe)
"""
from __future__ import annotations

import argparse
import logging
import sys
from datetime import date

from .config import Config
from .extractores.base import Bitacora, ClienteHTTP, ZonaRaw
from .extractores.chirps import Chirps
from .extractores.era5 import Era5
from .extractores.nasa_power import INICIO_SERIE, NasaPower, leer_estaciones
from .extractores.oni import ONI

FUENTES = ("nasa_power", "chirps", "era5", "oni")


def _armar(cfg: Config, fuente: str):
    zona = ZonaRaw(cfg.dir_raw, fuente)
    bit = Bitacora(cfg.dir_raw / "bitacora_ampliada.csv")
    http = ClienteHTTP(timeout=cfg.http_timeout_s, reintentos=cfg.http_reintentos,
                       pausa_s=cfg.http_pausa_s)
    if fuente == "oni":
        return ONI(zona, bit, http)
    clase = {"nasa_power": NasaPower, "chirps": Chirps, "era5": Era5}[fuente]
    return clase(leer_estaciones(cfg.estaciones_csv), zona, bit, http)


def _transformar(cfg: Config) -> int:
    from .transformar import construir_largo, informe_calidad
    df = construir_largo(cfg.dir_raw, leer_estaciones(cfg.estaciones_csv))
    texto, hallazgos = informe_calidad(df)
    cfg.dir_curado.mkdir(parents=True, exist_ok=True)
    df.to_csv(cfg.dir_curado / "observaciones_largo.csv", index=False, encoding="utf-8")
    (cfg.dir_curado / "informe_calidad.md").write_text(texto, encoding="utf-8")
    print(texto)
    return 1 if hallazgos else 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="pipeline")
    sub = p.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("extraer", help="extracción incremental de una fuente")
    e.add_argument("fuente", choices=FUENTES)
    e.add_argument("--inicio", type=date.fromisoformat, default=date.fromisoformat(INICIO_SERIE))
    e.add_argument("--fin", type=date.fromisoformat, default=None)
    v = sub.add_parser("verificar", help="comprueba el SHA-256 de la zona raw")
    v.add_argument("fuente", choices=FUENTES)
    t = sub.add_parser("transformar", help="une la zona raw en el esquema largo + informe de calidad")
    args = p.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    cfg = Config.desde_entorno()
    if args.cmd == "verificar":
        problemas = ZonaRaw(cfg.dir_raw, args.fuente).verificar_integridad()
        print("\n".join(problemas) if problemas else "Integridad OK")
        return 1 if problemas else 0

    if args.cmd == "transformar":
        return _transformar(cfg)

    res = _armar(cfg, args.fuente).ejecutar(args.inicio, args.fin)
    for r in res:
        print(f"{r.estado:12} {r.clave:14} {r.intervalo or ''} {r.registros or ''} {r.detalle}")
    return 1 if any(r.estado == "ERROR" for r in res) else 0


if __name__ == "__main__":
    sys.exit(main())
