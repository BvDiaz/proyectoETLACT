"""CHIRPS v2.0: precipitación mensual (mm/mes, 0,05°) en la posición de cada estación.

No se baja el archivo global: se consulta el servidor ERDDAP de NOAA (OPeNDAP/griddap), que
devuelve solo el punto de grilla más cercano a la estación, ya en CSV. La respuesta incluye la
latitud/longitud de la celda real, de modo que la integración estación–grilla queda trazable.

Ojo con la cobertura: este espejo de NOAA se actualiza por tandas y su fecha final puede ir
atrasada respecto del archivo original del Climate Hazards Center. El extractor consulta la última
fecha publicada y no pide más allá (ver `fecha_limite`).
Licencia: dominio público (CC0 según el catálogo de datos de EE. UU.); citar a Funk et al. (2015).
"""
from __future__ import annotations

import csv
import io
import logging
from datetime import date, datetime, timedelta
from typing import Iterable, Iterator, Optional

from .base import ErrorExtraccion, Extractor, Intervalo, Peticion, meses_completos
from .nasa_power import Estacion

log = logging.getLogger(__name__)

URL = "https://coastwatch.pfeg.noaa.gov/erddap/griddap/chirps20GlobalMonthlyP05"
INICIO_SERIE = "1981-01-01"
VARIABLE = "precip"                       # mm/mes
COLUMNAS = ["time", "latitude", "longitude", VARIABLE]
SIN_DATO = -9999.0                        # valor de relleno de CHIRPS
LAT_COBERTURA = (-50.0, 50.0)             # CHIRPS no cubre fuera de ±50°
LATENCIA_RESPALDO_DIAS = 75               # si no se puede consultar la fecha final publicada


def parsear_chirps_csv(contenido: bytes) -> list[dict]:
    """CSV de ERDDAP: fila de nombres, fila de unidades y luego los datos."""
    lector = list(csv.reader(io.StringIO(contenido.decode("utf-8"))))
    if len(lector) < 3 or lector[0] != COLUMNAS:
        raise ErrorExtraccion(f"CSV de CHIRPS con columnas inesperadas: {lector[0] if lector else 'vacío'}")
    filas = []
    for n, fila in enumerate(lector[2:], 3):
        try:
            t, lat, lon, valor = fila
            filas.append({"fecha": datetime.strptime(t, "%Y-%m-%dT%H:%M:%SZ").date(),
                          "lat_grilla": float(lat), "lon_grilla": float(lon),
                          "precip": None if valor in ("", "NaN") or float(valor) == SIN_DATO
                          else float(valor)})
        except ValueError as err:
            raise ErrorExtraccion(f"línea {n} de CHIRPS no válida: {fila!r} ({err})") from err
    return filas


class Chirps(Extractor):
    nombre = "chirps"
    extension = "csv"

    def __init__(self, estaciones: list[Estacion], *args, **kw):
        super().__init__(*args, **kw)
        fuera = [e.codigo for e in estaciones if not LAT_COBERTURA[0] <= e.lat <= LAT_COBERTURA[1]]
        if fuera:
            raise ValueError(f"Estaciones fuera de la cobertura de CHIRPS (±50°): {fuera}")
        self._est = {e.codigo: e for e in estaciones}
        self._fin_publicado: Optional[date] = None

    def claves(self) -> Iterable[str]:
        return self._est.keys()

    def fecha_limite(self) -> date:
        """Último día del último mes que el servidor ya publicó (se consulta una sola vez)."""
        if self._fin_publicado is None:
            try:
                texto = self.http.get(f"{URL}.csv?time[last]").content.decode("utf-8")
                ultimo = [l for l in texto.splitlines() if l.strip()][-1]
                mes = datetime.strptime(ultimo.strip(), "%Y-%m-%dT%H:%M:%SZ").date()
                self._fin_publicado = _fin_de_mes(mes)
            except (ErrorExtraccion, ValueError, IndexError) as err:
                log.warning("CHIRPS: no pude consultar la fecha final publicada (%s); uso -%d días",
                            err, LATENCIA_RESPALDO_DIAS)
                self._fin_publicado = self.hoy - timedelta(days=LATENCIA_RESPALDO_DIAS)
        return self._fin_publicado

    def trocear(self, intervalo: Intervalo) -> Iterator[Intervalo]:
        # Serie mensual diminuta (≈540 filas): una sola petición por estación, en meses enteros.
        completo = meses_completos(intervalo)
        if completo:
            yield completo

    def solicitar(self, clave: str, intervalo: Intervalo) -> Peticion:
        e = self._est[clave]
        t0, t1 = f"{intervalo.inicio:%Y-%m-%d}T00:00:00Z", f"{intervalo.fin.replace(day=1):%Y-%m-%d}T00:00:00Z"
        return Peticion(f"{URL}.csv?{VARIABLE}[({t0}):1:({t1})][({e.lat})][({e.lon})]")

    def validar(self, contenido: bytes) -> None:
        if not parsear_chirps_csv(contenido):
            raise ErrorExtraccion("CHIRPS devolvió el CSV sin filas de datos")

    def contar_registros(self, contenido: bytes) -> int:
        return len(parsear_chirps_csv(contenido))


def _fin_de_mes(d: date) -> date:
    return date(d.year + (d.month == 12), d.month % 12 + 1, 1) - timedelta(days=1)
