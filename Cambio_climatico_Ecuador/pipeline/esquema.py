"""Esquema canónico en formato LARGO: una fila = una observación (estación, fecha, variable).

Por qué largo: fuentes con variables y resoluciones distintas (diaria, mensual) caben en la misma
tabla sin columnas vacías; sumar una variable o una fuente nueva no cambia el esquema, y se filtra,
agrega y carga a la base de datos con las mismas reglas.

Lo observado nunca se sobrescribe: cada fila conserva su `fuente` y su `calidad`.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd

COLUMNAS = ["estacion", "fecha", "variable", "valor", "unidad", "fuente", "resolucion",
            "calidad", "lat_grilla", "lon_grilla"]
CLAVE_UNICA = ["estacion", "fecha", "variable", "fuente"]

# --- banderas de calidad (una por fila)
OK = "OK"
SIN_DATO = "SIN_DATO"              # el centinela de la fuente (-999, -9999) pasó a nulo
FUERA_DE_RANGO = "FUERA_DE_RANGO"  # valor físicamente imposible: se conserva, pero marcado
BANDERAS = {OK, SIN_DATO, FUERA_DE_RANGO}

CENTINELAS = (-999.0, -9999.0)

# Límites físicos amplios (no son anomalías climáticas: detectan errores de unidad o de lectura).
@dataclass(frozen=True)
class Regla:
    unidad: str
    minimo: float
    maximo: float


REGLAS = {
    "precipitacion_diaria": Regla("mm/dia", 0, 1000),
    "precipitacion_mensual": Regla("mm/mes", 0, 3000),
    "temperatura_media": Regla("degC", -20, 45),
    "temperatura_maxima": Regla("degC", -20, 55),
    "temperatura_minima": Regla("degC", -30, 40),
    "humedad_relativa": Regla("%", 0, 100),
    "humedad_suelo_superficial": Regla("1", 0, 1),
    "humedad_suelo_raiz": Regla("1", 0, 1),
}
RESOLUCIONES = {"diaria", "mensual"}


# --------------------------------------------------------------------------- limpieza
def centinela_a_nulo(valores: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Convierte -999/-9999 a NaN y devuelve también la máscara de lo reemplazado.

    Comparar el centinela exacto (no «< -990») evita borrar valores reales; en otras columnas
    como SPI o STI un -999 jamás es una medición válida.
    """
    v = pd.to_numeric(valores, errors="coerce")
    mascara = v.isin(CENTINELAS)
    return v.mask(mascara), mascara


def corregir_coordenadas(lat: float, lon: float,
                         lat_rango=(-5.1, 1.7), lon_rango=(-92.1, -75.1)) -> tuple[float, float, bool]:
    """Devuelve (lat, lon, corregida). Intercambia solo si así quedan dentro de Ecuador y como
    están quedan fuera: el cuadro de Ecuador no se solapa con el intercambiado, así que la
    decisión no es ambigua. Fuera de ambos casos devuelve los valores sin tocar.
    """
    dentro = lambda a, o: lat_rango[0] <= a <= lat_rango[1] and lon_rango[0] <= o <= lon_rango[1]
    if dentro(lat, lon):
        return lat, lon, False
    if dentro(lon, lat):
        return lon, lat, True
    return lat, lon, False


def ancho_a_largo(df: pd.DataFrame, columnas_id: list[str], columnas_valor: list[str],
                  variable_de: dict[str, str], fuente: str, resolucion: str,
                  fecha_de: Optional[callable] = None) -> pd.DataFrame:
    """Pasa una tabla ancha (una columna por mes, año o variable) al esquema largo.

    `columnas_id` debe incluir `estacion`; `variable_de` mapea cada columna ancha a una variable
    canónica de REGLAS; `fecha_de(fila_larga)` construye la fecha si viene en el nombre de columna.
    """
    largo = df.melt(id_vars=columnas_id, value_vars=columnas_valor,
                    var_name="_columna", value_name="valor")
    largo["variable"] = largo["_columna"].map(variable_de)
    if largo["variable"].isna().any():
        raise ValueError("columnas sin variable canónica: "
                         f"{sorted(largo.loc[largo['variable'].isna(), '_columna'].unique())}")
    if fecha_de is not None:
        largo["fecha"] = fecha_de(largo)
    return normalizar(largo.drop(columns="_columna"), fuente, resolucion)


def normalizar(df: pd.DataFrame, fuente: str, resolucion: str) -> pd.DataFrame:
    """Completa unidad, fuente y banderas; aplica centinelas y rangos físicos."""
    out = df.copy()
    out["fuente"], out["resolucion"] = fuente, resolucion
    out["valor"], era_centinela = centinela_a_nulo(out["valor"])
    out["unidad"] = out["variable"].map(lambda v: REGLAS[v].unidad)
    out["fecha"] = pd.to_datetime(out["fecha"]).dt.date
    for col in ("lat_grilla", "lon_grilla"):
        if col not in out:
            out[col] = np.nan
    out["calidad"] = OK
    out.loc[era_centinela | out["valor"].isna(), "calidad"] = SIN_DATO
    minimo = out["variable"].map(lambda v: REGLAS[v].minimo)
    maximo = out["variable"].map(lambda v: REGLAS[v].maximo)
    fuera = out["valor"].notna() & ((out["valor"] < minimo) | (out["valor"] > maximo))
    out.loc[fuera, "calidad"] = FUERA_DE_RANGO
    return out[COLUMNAS].sort_values(["estacion", "variable", "fecha"]).reset_index(drop=True)


# --------------------------------------------------------------------------- validación declarativa
@dataclass(frozen=True)
class Hallazgo:
    regla: str
    filas: int
    detalle: str


def validar(df: pd.DataFrame) -> list[Hallazgo]:
    """Reglas declarativas sobre el esquema (columnas, tipos, dominios, rangos y unicidad).

    Devuelve los incumplimientos; lista vacía = el dataset cumple el esquema. Los valores
    FUERA_DE_RANGO no son un error del esquema: ya vienen marcados y se reportan aparte.
    """
    h: list[Hallazgo] = []
    faltan = [c for c in COLUMNAS if c not in df.columns]
    if faltan:
        return [Hallazgo("columnas", len(df), f"faltan {faltan}")]
    if df[["estacion", "fecha", "variable", "fuente", "resolucion", "calidad"]].isna().any().any():
        h.append(Hallazgo("no_nulos", int(df[["estacion", "fecha", "variable"]].isna().any(axis=1).sum()),
                          "estacion/fecha/variable/fuente/resolucion/calidad no admiten nulos"))
    desconocidas = ~df["variable"].isin(REGLAS)
    if desconocidas.any():
        h.append(Hallazgo("variable_conocida", int(desconocidas.sum()),
                          f"{sorted(df.loc[desconocidas, 'variable'].unique())}"))
    mala_unidad = df["variable"].isin(REGLAS) & (df["unidad"] != df["variable"].map(
        lambda v: REGLAS[v].unidad if v in REGLAS else None))
    if mala_unidad.any():
        h.append(Hallazgo("unidad_coherente", int(mala_unidad.sum()), "unidad distinta de la canónica"))
    if (~df["resolucion"].isin(RESOLUCIONES)).any():
        h.append(Hallazgo("resolucion", int((~df["resolucion"].isin(RESOLUCIONES)).sum()),
                          f"debe ser una de {sorted(RESOLUCIONES)}"))
    if (~df["calidad"].isin(BANDERAS)).any():
        h.append(Hallazgo("bandera_conocida", int((~df["calidad"].isin(BANDERAS)).sum()),
                          f"debe ser una de {sorted(BANDERAS)}"))
    inconsistente = df["valor"].isna() != (df["calidad"] == SIN_DATO)
    if inconsistente.any():
        h.append(Hallazgo("sin_dato_coherente", int(inconsistente.sum()),
                          "valor nulo sin bandera SIN_DATO, o bandera sin nulo"))
    duplicadas = df.duplicated(CLAVE_UNICA, keep=False)
    if duplicadas.any():
        h.append(Hallazgo("unicidad", int(duplicadas.sum()), f"clave repetida {CLAVE_UNICA}"))
    return h


def resumen_calidad(df: pd.DataFrame) -> pd.DataFrame:
    """Filas por fuente, variable y bandera: base del informe de calidad de cada corrida."""
    return (df.groupby(["fuente", "variable", "calidad"]).size().unstack(fill_value=0)
              .reindex(columns=sorted(BANDERAS), fill_value=0).reset_index())
