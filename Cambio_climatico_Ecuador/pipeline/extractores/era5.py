"""ERA5 (reanálisis de ECMWF/Copernicus): temperatura a 2 m y precipitación, medias mensuales.

Se pide al Climate Data Store (CDS) un recuadro pequeño alrededor de cada estación y se guarda el
NetCDF tal cual llegó (zona raw inmutable); el punto de grilla más cercano se elige al transformar.

Requisitos que NO se pueden automatizar (una vez por persona):
  1. Cuenta gratuita en https://cds.climate.copernicus.eu y token personal.
  2. Aceptar la licencia de uso de ERA5 en la página del dataset.
  3. Guardar el token fuera del código: variables CDSAPI_URL y CDSAPI_KEY (en .env) o ~/.cdsapirc.

Sin probar en vivo desde el entorno de desarrollo (sin acceso a internet): las peticiones siguen la
documentación del CDS; ver docs/fuentes.md → "Verificar en la primera corrida".
"""
from __future__ import annotations

import logging
import os
import tempfile
from datetime import date
from pathlib import Path
from typing import Callable, Iterable, Iterator, Optional

from .base import ErrorExtraccion, Extractor, Intervalo, Peticion, meses_completos
from .nasa_power import Estacion

log = logging.getLogger(__name__)

DATASET = "reanalysis-era5-single-levels-monthly-means"
INICIO_SERIE = "1981-01-01"
VARIABLES = ("2m_temperature", "total_precipitation")
MEDIO_LADO_GRADOS = 0.25      # recuadro de ±0,25° (la grilla es de 0,25°): 4 celdas candidatas
AÑOS_POR_PETICION = 10        # el CDS pone en cola cada petición: pocas y medianas
URL_CDS = "https://cds.climate.copernicus.eu/api"
MAGIA_NETCDF = (b"CDF", b"\x89HDF")  # NetCDF clásico y NetCDF4/HDF5


def leer_netcdf(contenido: bytes):
    """Abre un NetCDF desde bytes y lo carga en memoria (se escribe un temporal y se borra)."""
    import xarray as xr
    with tempfile.TemporaryDirectory() as d:
        ruta = Path(d) / "era5.nc"
        ruta.write_bytes(contenido)
        with xr.open_dataset(ruta) as ds:
            return ds.load()


def dimension_tiempo(ds) -> str:
    """El CDS nuevo nombra `valid_time` a lo que el antiguo llamaba `time`."""
    for nombre in ("valid_time", "time"):
        if nombre in ds.dims:
            return nombre
    raise ErrorExtraccion(f"NetCDF de ERA5 sin dimensión de tiempo (tiene {list(ds.dims)})")


def cliente_cds_por_defecto():
    """Cliente cdsapi con el token del entorno. La importación es perezosa para no exigirlo siempre."""
    try:
        import cdsapi
    except ImportError as err:
        raise ErrorExtraccion("falta instalar cdsapi (pip install -r requirements.txt)") from err
    url, key = os.environ.get("CDSAPI_URL", URL_CDS), os.environ.get("CDSAPI_KEY")
    if not key and not (Path.home() / ".cdsapirc").exists():
        raise ErrorExtraccion("sin credenciales del CDS: define CDSAPI_KEY en .env o crea ~/.cdsapirc")
    return cdsapi.Client(url=url, key=key, quiet=True) if key else cdsapi.Client(quiet=True)


class Era5(Extractor):
    nombre = "era5"
    extension = "nc"
    latencia_dias = 10  # los promedios mensuales se publican hacia el día 6 del mes siguiente

    def __init__(self, estaciones: list[Estacion], *args,
                 cliente_cds: Optional[Callable[[], object]] = None, **kw):
        super().__init__(*args, **kw)
        self._est = {e.codigo: e for e in estaciones}
        self._cliente_factory = cliente_cds or cliente_cds_por_defecto
        self._cliente = None

    def claves(self) -> Iterable[str]:
        return self._est.keys()

    def trocear(self, intervalo: Intervalo) -> Iterator[Intervalo]:
        """Rectángulos válidos (años × meses): año inicial parcial, bloques de años enteros, año final parcial."""
        c = meses_completos(intervalo)
        if c is None:
            return
        a0, m0, a1, m1 = c.inicio.year, c.inicio.month, c.fin.year, c.fin.month
        if a0 == a1:
            yield c
            return
        desde, hasta = a0, a1
        if m0 > 1:
            yield Intervalo(c.inicio, date(a0, 12, 31))
            desde = a0 + 1
        if m1 < 12:
            hasta = a1 - 1
        for a in range(desde, hasta + 1, AÑOS_POR_PETICION):
            yield Intervalo(date(a, 1, 1), date(min(a + AÑOS_POR_PETICION - 1, hasta), 12, 31))
        if m1 < 12:
            yield Intervalo(date(a1, 1, 1), c.fin)

    def solicitar(self, clave: str, intervalo: Intervalo) -> Peticion:
        e = self._est[clave]
        anios = range(intervalo.inicio.year, intervalo.fin.year + 1)
        meses = (range(intervalo.inicio.month, intervalo.fin.month + 1)
                 if intervalo.inicio.year == intervalo.fin.year else range(1, 13))
        r = MEDIO_LADO_GRADOS
        return Peticion(DATASET, {
            "product_type": ["monthly_averaged_reanalysis"],
            "variable": list(VARIABLES),
            "year": [str(a) for a in anios],
            "month": [f"{m:02d}" for m in meses],
            "time": ["00:00"],
            "area": [round(e.lat + r, 3), round(e.lon - r, 3), round(e.lat - r, 3), round(e.lon + r, 3)],  # N, O, S, E
            "data_format": "netcdf",
            "download_format": "unarchived",
        })

    def obtener(self, pet: Peticion) -> bytes:
        try:
            if self._cliente is None:
                self._cliente = self._cliente_factory()
            with tempfile.TemporaryDirectory() as d:
                destino = Path(d) / "descarga.nc"
                self._cliente.retrieve(pet.url, pet.params, str(destino))
                return destino.read_bytes()
        except ErrorExtraccion:
            raise
        except Exception as err:  # cdsapi lanza excepciones genéricas (cola, licencia, credenciales)
            raise ErrorExtraccion(f"CDS: {type(err).__name__}: {err}") from err

    def validar(self, contenido: bytes) -> None:
        if not contenido.startswith(MAGIA_NETCDF):
            pista = " (llegó un ZIP: revisar `download_format`)" if contenido[:2] == b"PK" else ""
            raise ErrorExtraccion(f"la respuesta no es un NetCDF{pista}")
        ds = leer_netcdf(contenido)
        dimension_tiempo(ds)
        if not {"t2m", "tp"} <= set(ds.data_vars):
            raise ErrorExtraccion(f"faltan t2m/tp en el NetCDF; trae {sorted(ds.data_vars)}")

    def contar_registros(self, contenido: bytes) -> int:
        ds = leer_netcdf(contenido)
        return int(ds.sizes[dimension_tiempo(ds)])
