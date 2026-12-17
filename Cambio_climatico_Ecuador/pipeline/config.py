"""Configuración del pipeline: todo se lee del entorno o de .env, nunca del código."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def cargar_env(ruta: Path | None = None) -> None:
    """Carga un .env simple (CLAVE=valor). No pisa variables ya definidas."""
    ruta = ruta or RAIZ / ".env"
    if not ruta.exists():
        return
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, valor = linea.split("=", 1)
        os.environ.setdefault(clave.strip(), valor.strip())


@dataclass(frozen=True)
class Config:
    dir_raw: Path
    dir_curado: Path
    estaciones_csv: Path
    http_timeout_s: float
    http_reintentos: int
    http_pausa_s: float

    @classmethod
    def desde_entorno(cls) -> "Config":
        cargar_env()
        g = os.environ.get
        return cls(
            dir_raw=RAIZ / g("DIR_RAW", "data/raw"),
            dir_curado=RAIZ / g("DIR_CURADO", "data/curado"),
            estaciones_csv=RAIZ / g("ESTACIONES_CSV", "config/estaciones.csv"),
            http_timeout_s=float(g("HTTP_TIMEOUT_S", "60")),
            http_reintentos=int(g("HTTP_REINTENTOS", "4")),
            http_pausa_s=float(g("HTTP_PAUSA_S", "1.0")),
        )
