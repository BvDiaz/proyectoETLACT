"""De la zona raw (tal como llegó cada fuente) al esquema canónico largo."""
from __future__ import annotations

import calendar
import json

import numpy as np
import pandas as pd

from pathlib import Path

from .esquema import COLUMNAS, Hallazgo, normalizar, resumen_calidad, validar
from .extractores.base import ZonaRaw
from .extractores.nasa_power import Estacion
from .extractores.chirps import parsear_chirps_csv
from .extractores.era5 import dimension_tiempo, leer_netcdf

# Variable de la fuente -> variable canónica (ver esquema.REGLAS)
POWER_VARIABLES = {
    "PRECTOTCORR": "precipitacion_diaria", "T2M": "temperatura_media",
    "T2M_MAX": "temperatura_maxima", "T2M_MIN": "temperatura_minima",
    "RH2M": "humedad_relativa", "GWETTOP": "humedad_suelo_superficial",
    "GWETROOT": "humedad_suelo_raiz",
}


def nasa_power_a_largo(contenido: bytes, estacion: str) -> pd.DataFrame:
    """JSON de POWER (properties.parameter -> {variable: {YYYYMMDD: valor}}); -999 = sin dato."""
    parametros = json.loads(contenido)["properties"]["parameter"]
    filas = [(estacion, pd.to_datetime(dia, format="%Y%m%d"), POWER_VARIABLES[p], v)
             for p, serie in parametros.items() if p in POWER_VARIABLES
             for dia, v in serie.items()]
    df = pd.DataFrame(filas, columns=["estacion", "fecha", "variable", "valor"])
    return normalizar(df, "nasa_power", "diaria")


def chirps_a_largo(contenido: bytes, estacion: str) -> pd.DataFrame:
    filas = parsear_chirps_csv(contenido)
    df = pd.DataFrame(filas).rename(columns={"precip": "valor"})
    df["estacion"], df["variable"] = estacion, "precipitacion_mensual"
    return normalizar(df, "chirps", "mensual")


def era5_a_largo(contenido: bytes, estacion: str, lat: float, lon: float) -> pd.DataFrame:
    """Toma la celda más cercana a la estación y convierte unidades:
    t2m K -> °C; tp m/día (media diaria del mes) -> mm/mes = tp·1000·días del mes.
    """
    ds = leer_netcdf(contenido)
    t = dimension_tiempo(ds)
    punto = ds.sel(latitude=lat, longitude=lon, method="nearest")
    fechas = pd.to_datetime(punto[t].values)
    dias = np.array([calendar.monthrange(f.year, f.month)[1] for f in fechas])
    grilla = (float(punto["latitude"]), float(punto["longitude"]))
    series = {"temperatura_media": punto["t2m"].values - 273.15,
              "precipitacion_mensual": punto["tp"].values * 1000.0 * dias}
    df = pd.concat([pd.DataFrame({"estacion": estacion, "fecha": fechas, "variable": v, "valor": x,
                                  "lat_grilla": grilla[0], "lon_grilla": grilla[1]})
                    for v, x in series.items()], ignore_index=True)
    return normalizar(df, "era5", "mensual")[COLUMNAS]


def construir_largo(dir_raw: Path, estaciones: list[Estacion]) -> pd.DataFrame:
    """Lee los manifiestos de la zona raw y une todas las fuentes en un único DataFrame largo."""
    por_codigo = {e.codigo: e for e in estaciones}
    bloques = []
    for fuente in ("nasa_power", "chirps", "era5"):
        zona = ZonaRaw(dir_raw, fuente)
        for e in zona.entradas():
            if e.clave not in por_codigo:
                continue  # estación retirada de config/estaciones.csv: no se mezcla
            datos = (zona.dir / e.archivo).read_bytes()
            est = por_codigo[e.clave]
            if fuente == "nasa_power":
                bloques.append(nasa_power_a_largo(datos, e.clave))
            elif fuente == "chirps":
                bloques.append(chirps_a_largo(datos, e.clave))
            else:
                bloques.append(era5_a_largo(datos, e.clave, est.lat, est.lon))
    if not bloques:
        return pd.DataFrame(columns=COLUMNAS)
    return (pd.concat(bloques, ignore_index=True)
              .sort_values(["estacion", "variable", "fuente", "fecha"]).reset_index(drop=True))


def informe_calidad(df: pd.DataFrame) -> tuple[str, list[Hallazgo]]:
    """Texto Markdown del informe de calidad de una corrida y la lista de incumplimientos."""
    hallazgos = validar(df)
    lineas = ["# Informe de calidad de la corrida", "",
              f"- Filas: {len(df):,}", f"- Estaciones: {df['estacion'].nunique()}",
              f"- Fuentes: {', '.join(sorted(df['fuente'].unique())) or '—'}", "",
              "## Validación del esquema",
              "Cumple el esquema." if not hallazgos else
              "\n".join(f"- ✗ **{h.regla}**: {h.filas} filas — {h.detalle}" for h in hallazgos), ""]
    if len(df):
        lineas += ["## Banderas de calidad por fuente y variable", "",
                   resumen_calidad(df).to_markdown(index=False) if _hay_tabulate() else
                   resumen_calidad(df).to_string(index=False)]
    return "\n".join(lineas) + "\n", hallazgos


def _hay_tabulate() -> bool:
    try:
        import tabulate  # noqa: F401
        return True
    except ImportError:
        return False
