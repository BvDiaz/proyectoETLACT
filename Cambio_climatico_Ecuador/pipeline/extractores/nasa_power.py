"""NASA POWER: series diarias por estación desde 1981 (API REST, JSON)."""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from .base import ErrorExtraccion, Extractor, Intervalo, Peticion

URL = "https://power.larc.nasa.gov/api/temporal/daily/point"
INICIO_SERIE = "1981-01-01"

# Máximo 20 parámetros por petición (documentación de POWER). Verificar nombres en el catálogo.
PARAMETROS = ("PRECTOTCORR",            # precipitación corregida (mm/día)
              "T2M", "T2M_MAX", "T2M_MIN",  # temperatura a 2 m (°C)
              "RH2M",                   # humedad relativa a 2 m (%)
              "GWETTOP", "GWETROOT")    # humedad del suelo: superficie y zona radicular (0-1)

# Cobertura continental + Galápagos. Si lat/lon quedan fuera, casi seguro están intercambiadas.
LAT_RANGO, LON_RANGO = (-5.1, 1.7), (-92.1, -75.1)


@dataclass(frozen=True)
class Estacion:
    codigo: str
    nombre: str
    lat: float
    lon: float


def leer_estaciones(ruta: Path) -> list[Estacion]:
    estaciones, sospechosas = [], []
    with open(ruta, newline="", encoding="utf-8") as f:
        for fila in csv.DictReader(f):
            e = Estacion(fila["codigo"], fila["nombre"], float(fila["lat"]), float(fila["lon"]))
            if not (LAT_RANGO[0] <= e.lat <= LAT_RANGO[1] and LON_RANGO[0] <= e.lon <= LON_RANGO[1]):
                sospechosas.append(e.codigo)
            estaciones.append(e)
    if sospechosas:
        raise ValueError("Coordenadas fuera de Ecuador (¿lat/lon intercambiadas?): "
                         + ", ".join(sospechosas))
    return estaciones


class NasaPower(Extractor):
    nombre = "nasa_power"
    latencia_dias = 7  # valor conservador; confirmar en power.larc.nasa.gov/dashboard

    def __init__(self, estaciones: list[Estacion], *args, **kw):
        super().__init__(*args, **kw)
        self._est = {e.codigo: e for e in estaciones}

    def claves(self) -> Iterable[str]:
        return self._est.keys()

    def solicitar(self, clave: str, intervalo: Intervalo) -> Peticion:
        e = self._est[clave]
        return Peticion(URL, {
            "parameters": ",".join(PARAMETROS), "community": "AG",
            "latitude": e.lat, "longitude": e.lon,
            "start": f"{intervalo.inicio:%Y%m%d}", "end": f"{intervalo.fin:%Y%m%d}",
            "format": "JSON"})

    def _parametros(self, contenido: bytes) -> dict:
        try:
            return json.loads(contenido)["properties"]["parameter"]
        except (ValueError, KeyError, TypeError) as err:
            raise ErrorExtraccion(f"respuesta POWER sin properties.parameter: {err!r}") from err

    def validar(self, contenido: bytes) -> None:
        p = self._parametros(contenido)
        faltan = [x for x in PARAMETROS if x not in p]
        if faltan:
            raise ErrorExtraccion(f"parámetros ausentes en la respuesta: {faltan}")

    def contar_registros(self, contenido: bytes) -> int:
        return len(next(iter(self._parametros(contenido).values())))
