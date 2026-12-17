"""
=============================================================================
 PARTE 2 / 3  ·  TRANSFORMACIÓN  (FASES 2 y 3 del pipeline ETL)
=============================================================================
 Proyecto : Pipeline ETL - Datos de Cambio Climático en Ecuador

 Fase 2 - Limpieza y validación
     · normalización de nombres de columna (la API puede usar cualquier nombre)
     · tipos, fechas ISO 8601, unidades
     · nulos, duplicados (estación + fecha), rangos físicos, coordenadas dentro
       del territorio ecuatoriano, nombres de estación estandarizados
     · informe de calidad: registros originales vs finales y errores encontrados

 Fase 3 - Transformación y análisis
     · georreferenciación WGS84 (EPSG:4326) y SIRGAS 2000 / UTM 17S (EPSG:32717)
     · agregación temporal (diaria / mensual)
     · índices derivados: anomalía térmica, índice estandarizado de
       precipitación (SPI simplificado), tendencia lineal por estación
     · exportación a CSV, GeoJSON y Shapefile

 Este módulo no dibuja nada y no consulta internet. Recibe datos crudos y
 devuelve DataFrames limpios.

 Uso como script:
     python etl_transformacion.py --entrada data/raw/mediciones_castehr_*.json

 Uso como librería (así lo llama el dashboard):
     from etl_transformacion import limpiar_mediciones, transformar_mediciones
=============================================================================
"""

from __future__ import annotations

import argparse
import glob
import json
import re
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
DIR_PROCESADO = BASE_DIR / "data" / "processed"
DIR_PROCESADO.mkdir(parents=True, exist_ok=True)


# =============================================================================
# 1. DICCIONARIO DE EQUIVALENCIAS DE COLUMNAS
# =============================================================================
# La API de CASTEHR puede nombrar sus campos en español, inglés o en clave.
# Aquí se traduce cualquier variante al esquema canónico del proyecto.
# Si al revisar la respuesta real aparece un nombre que no está en la lista,
# basta con agregarlo en el grupo correspondiente.

MAPA_COLUMNAS: Dict[str, List[str]] = {
    "codigo": ["codigo", "code", "id", "id_estacion", "station_id", "idestacion",
               "cod_estacion", "identificador", "serial", "device_id", "imei"],
    "estacion": ["estacion", "station", "nombre", "name", "nombre_estacion",
                 "station_name", "descripcion", "site", "sitio", "device_name"],
    "latitud": ["latitud", "lat", "latitude", "y", "coord_y", "lat_dec"],
    "longitud": ["longitud", "lon", "lng", "long", "longitude", "x", "coord_x", "lon_dec"],
    "altitud": ["altitud", "alt", "altitude", "elevacion", "elevation", "msnm", "z"],
    "provincia": ["provincia", "province", "estado", "region_admin"],
    "canton": ["canton", "ciudad", "city", "municipio"],
    "fecha": ["fecha", "date", "datetime", "timestamp", "fecha_hora", "time",
              "fechahora", "created_at", "measured_at", "hora", "fecha_registro"],
    "temperatura": ["temperatura", "temp", "temperature", "temp_c", "t_aire",
                    "temperatura_aire", "air_temperature", "tair", "temperatura_ambiente"],
    "precipitacion": ["precipitacion", "precip", "precipitation", "lluvia", "rain",
                      "rainfall", "pluviometria", "pp", "mm_lluvia"],
    "humedad": ["humedad", "humidity", "hr", "humedad_relativa", "relative_humidity",
                "rh", "humedad_aire"],
    "presion": ["presion", "pressure", "presion_atmosferica", "pa", "hpa", "presion_baro"],
    "viento_velocidad": ["viento", "velocidad_viento", "wind_speed", "ws", "vviento",
                         "wind", "velviento"],
    "viento_direccion": ["direccion_viento", "wind_direction", "wd", "dirviento"],
    "radiacion": ["radiacion", "radiation", "solar", "radiacion_solar", "solar_radiation"],
    "caudal": ["caudal", "flow", "streamflow", "q"],
    "nivel_agua": ["nivel", "nivel_agua", "water_level", "level"],
    "humedad_suelo": ["humedad_suelo", "soil_moisture", "soil_moisture_0_to_10cm", "hs"],
}

# Rangos físicamente posibles en Ecuador (checklist de la Fase 2)
RANGOS_FISICOS: Dict[str, Tuple[float, float]] = {
    "temperatura": (-15.0, 45.0),        # páramo andino .. costa
    "precipitacion": (0.0, 500.0),       # mm por registro
    "humedad": (0.0, 100.0),             # %
    "presion": (500.0, 1100.0),          # hPa
    "viento_velocidad": (0.0, 60.0),     # m/s
    "radiacion": (0.0, 1600.0),          # W/m2
    "caudal": (0.0, 60000.0),            # m3/s
    "nivel_agua": (0.0, 60.0),           # m
    "humedad_suelo": (0.0, 1.0),         # m3/m3
    "altitud": (-10.0, 6300.0),          # m s.n.m. (Chimborazo 6263)
}

# Territorio ecuatoriano incluyendo Galápagos
BBOX_ECUADOR = {"lat_min": -5.2, "lat_max": 2.0, "lon_min": -92.5, "lon_max": -74.9}
BBOX_CONTINENTAL = {"lat_min": -5.2, "lat_max": 1.6, "lon_min": -81.2, "lon_max": -74.9}

COLUMNAS_NUMERICAS = list(RANGOS_FISICOS.keys()) + ["latitud", "longitud", "viento_direccion"]


# =============================================================================
# 2. UTILIDADES DE NORMALIZACIÓN
# =============================================================================

def _sin_acentos(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", str(texto))
                   if not unicodedata.combining(c))


def _clave(nombre: str) -> str:
    """Convierte 'Temperatura Aire (°C)' -> 'temperatura_aire'."""
    limpio = _sin_acentos(nombre).lower().strip()
    limpio = re.sub(r"\(.*?\)", " ", limpio)          # quita unidades entre paréntesis
    limpio = re.sub(r"[^a-z0-9]+", "_", limpio).strip("_")
    return limpio


def normalizar_columnas(df: pd.DataFrame) -> pd.DataFrame:
    """Renombra las columnas del origen al esquema canónico del proyecto."""
    if df.empty:
        return df

    equivalencias = {}
    for canonico, variantes in MAPA_COLUMNAS.items():
        for v in variantes:
            equivalencias[_clave(v)] = canonico

    nuevos = {}
    usados = set()
    for col in df.columns:
        k = _clave(col)
        destino = equivalencias.get(k)
        if destino is None:
            # coincidencia parcial: 'temperatura_max_diaria' -> temperatura
            for variante, canonico in equivalencias.items():
                if k.startswith(variante + "_") or k.endswith("_" + variante):
                    destino = canonico
                    break
        if destino and destino not in usados:
            nuevos[col] = destino
            usados.add(destino)
        else:
            nuevos[col] = k
    return df.rename(columns=nuevos)


def aplanar_json(payload: Any) -> pd.DataFrame:
    """Convierte cualquier JSON de la API en un DataFrame plano."""
    from etl_extraccion import desempaquetar  # reutiliza la lógica de la Fase 1

    filas = desempaquetar(payload)
    if not filas:
        return pd.DataFrame()
    return pd.json_normalize(filas, sep="_")


# =============================================================================
# 3. FASE 2 - LIMPIEZA Y VALIDACIÓN
# =============================================================================

class InformeCalidad:
    """Acumula lo que se fue eliminando o corrigiendo (entregable Fase 2)."""

    def __init__(self, registros_originales: int):
        self.registros_originales = registros_originales
        self.registros_finales = 0
        self.eventos: List[Dict[str, Any]] = []

    def anotar(self, regla: str, afectados: int, detalle: str = ""):
        if afectados:
            self.eventos.append({"regla": regla, "registros_afectados": int(afectados),
                                 "detalle": detalle})

    def cerrar(self, df: pd.DataFrame):
        self.registros_finales = len(df)
        return self

    @property
    def porcentaje_conservado(self) -> float:
        if not self.registros_originales:
            return 0.0
        return round(100 * self.registros_finales / self.registros_originales, 2)

    def a_dataframe(self) -> pd.DataFrame:
        if not self.eventos:
            return pd.DataFrame(columns=["regla", "registros_afectados", "detalle"])
        return pd.DataFrame(self.eventos)

    def a_dict(self) -> dict:
        return {
            "registros_originales": self.registros_originales,
            "registros_finales": self.registros_finales,
            "porcentaje_conservado": self.porcentaje_conservado,
            "eventos": self.eventos,
        }


def estandarizar_texto(serie: pd.Series) -> pd.Series:
    """Nombres de estación sin espacios extra, sin dobles espacios, en mayúsculas."""
    return (serie.astype(str)
            .str.replace(r"\s+", " ", regex=True)
            .str.strip()
            .str.upper()
            .replace({"NAN": np.nan, "NONE": np.nan, "": np.nan}))


def _a_numero(serie: pd.Series) -> pd.Series:
    """Convierte a número tolerando comas decimales y unidades pegadas."""
    if pd.api.types.is_numeric_dtype(serie):
        return pd.to_numeric(serie, errors="coerce")
    limpio = (serie.astype(str)
              .str.replace(r"[^\d,\.\-+eE]", "", regex=True)
              .str.replace(",", ".", regex=False))
    return pd.to_numeric(limpio, errors="coerce")


def limpiar_mediciones(datos: Any, quitar_fuera_de_ecuador: bool = True
                       ) -> Tuple[pd.DataFrame, InformeCalidad]:
    """
    Fase 2 completa sobre las mediciones. Acepta JSON crudo o DataFrame.
    Devuelve (df_limpio, informe).
    """
    df = datos.copy() if isinstance(datos, pd.DataFrame) else aplanar_json(datos)
    informe = InformeCalidad(len(df))
    if df.empty:
        return df, informe.cerrar(df)

    df = normalizar_columnas(df)

    # --- fechas en ISO 8601 -------------------------------------------------
    if "fecha" in df.columns:
        antes = df["fecha"].notna().sum()
        df["fecha"] = pd.to_datetime(df["fecha"], errors="coerce", utc=False)
        informe.anotar("fecha no interpretable",
                       antes - df["fecha"].notna().sum(), "se descartan fechas ilegibles")
        df = df[df["fecha"].notna()]
        df["fecha_iso"] = df["fecha"].dt.strftime("%Y-%m-%d")

    # --- tipos numéricos ----------------------------------------------------
    for col in COLUMNAS_NUMERICAS:
        if col in df.columns:
            df[col] = _a_numero(df[col])

    # --- texto estandarizado ------------------------------------------------
    for col in ("estacion", "provincia", "canton", "codigo"):
        if col in df.columns:
            df[col] = estandarizar_texto(df[col])

    # --- nulos en variables críticas ----------------------------------------
    criticas = [c for c in ("fecha",) if c in df.columns]
    variables = [c for c in ("temperatura", "precipitacion", "humedad", "caudal",
                             "nivel_agua") if c in df.columns]
    if variables:
        sin_dato = df[variables].isna().all(axis=1)
        informe.anotar("registro sin ninguna variable medida", int(sin_dato.sum()),
                       f"variables evaluadas: {', '.join(variables)}")
        df = df[~sin_dato]
    if criticas:
        faltan = df[criticas].isna().any(axis=1)
        informe.anotar("nulo en campo crítico", int(faltan.sum()), ", ".join(criticas))
        df = df[~faltan]

    # --- duplicados (misma estación, misma fecha) ---------------------------
    llave = [c for c in ("codigo", "estacion", "fecha") if c in df.columns]
    if llave:
        dup = df.duplicated(subset=llave, keep="last")
        informe.anotar("duplicado estación+fecha", int(dup.sum()), " + ".join(llave))
        df = df[~dup]

    # --- rangos físicos posibles para Ecuador -------------------------------
    for col, (minimo, maximo) in RANGOS_FISICOS.items():
        if col in df.columns:
            fuera = df[col].notna() & (~df[col].between(minimo, maximo))
            informe.anotar(f"fuera de rango físico: {col}", int(fuera.sum()),
                           f"rango válido {minimo} a {maximo}")
            df.loc[fuera, col] = np.nan   # se anula el valor, no se pierde la fila

    # --- coordenadas dentro del territorio ----------------------------------
    if {"latitud", "longitud"}.issubset(df.columns):
        dentro = (df["latitud"].between(BBOX_ECUADOR["lat_min"], BBOX_ECUADOR["lat_max"]) &
                  df["longitud"].between(BBOX_ECUADOR["lon_min"], BBOX_ECUADOR["lon_max"]))
        fuera = df["latitud"].notna() & ~dentro
        informe.anotar("coordenada fuera de Ecuador", int(fuera.sum()),
                       "bbox continental + Galápagos")
        if quitar_fuera_de_ecuador:
            df = df[dentro | df["latitud"].isna()]

    df = df.reset_index(drop=True)
    return df, informe.cerrar(df)


def limpiar_estaciones(datos: Any) -> Tuple[pd.DataFrame, InformeCalidad]:
    """Fase 2 sobre el catálogo de estaciones (una fila por estación)."""
    df = datos.copy() if isinstance(datos, pd.DataFrame) else aplanar_json(datos)
    informe = InformeCalidad(len(df))
    if df.empty:
        return df, informe.cerrar(df)

    df = normalizar_columnas(df)

    for col in ("latitud", "longitud", "altitud"):
        if col in df.columns:
            df[col] = _a_numero(df[col])
    for col in ("estacion", "provincia", "canton", "codigo"):
        if col in df.columns:
            df[col] = estandarizar_texto(df[col])

    if "estacion" not in df.columns and "codigo" in df.columns:
        df["estacion"] = df["codigo"]

    if {"latitud", "longitud"}.issubset(df.columns):
        sin_coord = df["latitud"].isna() | df["longitud"].isna()
        informe.anotar("estación sin coordenadas", int(sin_coord.sum()),
                       "no se puede georreferenciar")
        df = df[~sin_coord]

        dentro = (df["latitud"].between(BBOX_ECUADOR["lat_min"], BBOX_ECUADOR["lat_max"]) &
                  df["longitud"].between(BBOX_ECUADOR["lon_min"], BBOX_ECUADOR["lon_max"]))
        informe.anotar("estación fuera de Ecuador", int((~dentro).sum()), "bbox nacional")
        df = df[dentro]

    llave = [c for c in ("codigo", "estacion") if c in df.columns]
    if llave:
        dup = df.duplicated(subset=llave, keep="first")
        informe.anotar("estación duplicada", int(dup.sum()), " + ".join(llave))
        df = df[~dup]

    df = df.reset_index(drop=True)
    return df, informe.cerrar(df)


# =============================================================================
# 4. FASE 3 - TRANSFORMACIÓN Y ANÁLISIS
# =============================================================================

def asignar_region(lat: float, lon: float) -> str:
    """Región natural aproximada a partir de la coordenada."""
    if pd.isna(lat) or pd.isna(lon):
        return "Sin ubicación"
    if lon < -88:
        return "Insular"
    if lon < -79.4:
        return "Costa"
    if lon < -77.6:
        return "Sierra"
    return "Amazonía"


def agregar_region(df: pd.DataFrame) -> pd.DataFrame:
    if {"latitud", "longitud"}.issubset(df.columns):
        df["region"] = [asignar_region(a, b) for a, b in zip(df["latitud"], df["longitud"])]
    return df


def reproyectar_utm17s(df: pd.DataFrame) -> pd.DataFrame:
    """
    Agrega coordenadas SIRGAS 2000 / UTM 17S (EPSG:32717) junto a WGS84.
    Si pyproj no está instalado, deja las columnas vacías sin romper el pipeline.
    """
    if not {"latitud", "longitud"}.issubset(df.columns) or df.empty:
        return df
    try:
        from pyproj import Transformer
        tr = Transformer.from_crs("EPSG:4326", "EPSG:32717", always_xy=True)
        este, norte = tr.transform(df["longitud"].values, df["latitud"].values)
        df["utm17s_este"] = np.round(este, 2)
        df["utm17s_norte"] = np.round(norte, 2)
        df["crs_origen"] = "EPSG:4326"
        df["crs_proyectado"] = "EPSG:32717"
    except Exception:
        df["utm17s_este"] = np.nan
        df["utm17s_norte"] = np.nan
        df["crs_origen"] = "EPSG:4326"
        df["crs_proyectado"] = "no disponible (instalar pyproj)"
    return df


def agregar_temporal(df: pd.DataFrame, frecuencia: str = "D") -> pd.DataFrame:
    """
    Agregación temporal por estación. frecuencia: 'D' diaria, 'MS' mensual.
    Temperatura y humedad se promedian; precipitación se acumula.
    """
    if df.empty or "fecha" not in df.columns:
        return pd.DataFrame()

    clave_est = "codigo" if "codigo" in df.columns else ("estacion" if "estacion" in df.columns else None)
    if clave_est is None:
        df = df.assign(estacion="ÚNICA")
        clave_est = "estacion"

    reglas: Dict[str, Any] = {}
    for col, funcion in [("temperatura", "mean"), ("humedad", "mean"),
                         ("presion", "mean"), ("viento_velocidad", "mean"),
                         ("radiacion", "mean"), ("humedad_suelo", "mean"),
                         ("caudal", "mean"), ("nivel_agua", "mean"),
                         ("precipitacion", "sum")]:
        if col in df.columns:
            reglas[col] = funcion
    if not reglas:
        return pd.DataFrame()

    for extra in ("estacion", "latitud", "longitud", "altitud", "provincia", "region"):
        if extra in df.columns and extra != clave_est:
            reglas[extra] = "first"

    agrupado = (df.set_index("fecha")
                .groupby([clave_est, pd.Grouper(freq=frecuencia)])
                .agg(reglas)
                .reset_index())

    if "temperatura" in agrupado.columns:
        agrupado["temperatura"] = agrupado["temperatura"].round(2)
    if "precipitacion" in agrupado.columns:
        agrupado["precipitacion"] = agrupado["precipitacion"].round(2)
    return agrupado


def calcular_indices(df_agregado: pd.DataFrame) -> pd.DataFrame:
    """
    Índices derivados por estación (entregable Fase 3):
      · anomalia_temp   : diferencia frente a la media histórica de la estación
      · temp_normalizada: escalado 0-1 (min-max) para comparar estaciones
      · spi             : índice estandarizado de precipitación (versión z-score)
      · tendencia_temp  : pendiente lineal en °C por año
      · dias_secos      : registros consecutivos sin precipitación
    """
    if df_agregado.empty:
        return df_agregado

    df = df_agregado.copy()
    clave = "codigo" if "codigo" in df.columns else "estacion"

    if "temperatura" in df.columns:
        media = df.groupby(clave)["temperatura"].transform("mean")
        desvio = df.groupby(clave)["temperatura"].transform("std").replace(0, np.nan)
        df["anomalia_temp"] = (df["temperatura"] - media).round(2)
        df["temp_z"] = ((df["temperatura"] - media) / desvio).round(2)
        minimo = df.groupby(clave)["temperatura"].transform("min")
        maximo = df.groupby(clave)["temperatura"].transform("max")
        rango = (maximo - minimo).replace(0, np.nan)
        df["temp_normalizada"] = ((df["temperatura"] - minimo) / rango).round(3)

    if "precipitacion" in df.columns:
        media_p = df.groupby(clave)["precipitacion"].transform("mean")
        desvio_p = df.groupby(clave)["precipitacion"].transform("std").replace(0, np.nan)
        # SPI simplificado: estandarización de la precipitación acumulada.
        # El SPI formal ajusta una distribución gamma sobre 30 años de serie;
        # con series cortas se usa esta versión y se documenta como tal.
        df["spi"] = ((df["precipitacion"] - media_p) / desvio_p).round(2)
        df["categoria_spi"] = pd.cut(
            df["spi"],
            bins=[-np.inf, -2, -1.5, -1, 1, 1.5, 2, np.inf],
            labels=["Sequía extrema", "Sequía severa", "Sequía moderada", "Normal",
                    "Húmedo moderado", "Muy húmedo", "Extremadamente húmedo"])
        df["dia_seco"] = (df["precipitacion"].fillna(0) <= 0.1).astype(int)

    # tendencia lineal de temperatura por estación (°C / año)
    if {"temperatura", "fecha"}.issubset(df.columns):
        tendencias = {}
        for est, grupo in df.groupby(clave):
            g = grupo.dropna(subset=["temperatura"])
            if len(g) >= 3:
                x = (g["fecha"] - g["fecha"].min()).dt.total_seconds() / (365.25 * 24 * 3600)
                if x.max() > 0:
                    pendiente = np.polyfit(x, g["temperatura"], 1)[0]
                    tendencias[est] = round(float(pendiente), 4)
        df["tendencia_temp_anual"] = df[clave].map(tendencias)

    return df


def transformar_mediciones(datos: Any, frecuencia: str = "D"
                           ) -> Dict[str, Any]:
    """
    Fase 2 + Fase 3 encadenadas. Es la función que llama el dashboard.
    Devuelve un diccionario con los DataFrames de cada etapa.
    """
    df_limpio, informe = limpiar_mediciones(datos)
    df_limpio = agregar_region(df_limpio)
    df_limpio = reproyectar_utm17s(df_limpio)

    df_agregado = agregar_temporal(df_limpio, frecuencia)
    df_indices = calcular_indices(df_agregado)

    return {
        "limpio": df_limpio,
        "agregado": df_agregado,
        "indices": df_indices,
        "informe": informe,
    }


def transformar_estaciones(datos: Any) -> Dict[str, Any]:
    df_limpio, informe = limpiar_estaciones(datos)
    df_limpio = agregar_region(df_limpio)
    df_limpio = reproyectar_utm17s(df_limpio)
    return {"limpio": df_limpio, "informe": informe}


def resumen_por_estacion(df_indices: pd.DataFrame) -> pd.DataFrame:
    """Una fila por estación: lo que alimenta el mapa del dashboard."""
    if df_indices.empty:
        return df_indices

    clave = "codigo" if "codigo" in df_indices.columns else "estacion"
    reglas: Dict[str, Any] = {}
    for col, fn in [("temperatura", "mean"), ("humedad", "mean"),
                    ("precipitacion", "sum"), ("spi", "mean"),
                    ("anomalia_temp", "mean"), ("tendencia_temp_anual", "first"),
                    ("dia_seco", "sum"), ("latitud", "first"), ("longitud", "first"),
                    ("altitud", "first"), ("provincia", "first"), ("region", "first"),
                    ("estacion", "first")]:
        if col in df_indices.columns and col != clave:
            reglas[col] = fn
    if not reglas:
        return pd.DataFrame()

    resumen = df_indices.groupby(clave).agg(reglas).reset_index()
    resumen["registros"] = df_indices.groupby(clave).size().values

    if "spi" in resumen.columns:
        resumen["riesgo_sequia"] = pd.cut(
            resumen["spi"], bins=[-np.inf, -1.5, -0.5, np.inf],
            labels=["Alto", "Medio", "Bajo"]).astype(str)
    for col in ("temperatura", "humedad", "precipitacion", "spi", "anomalia_temp"):
        if col in resumen.columns:
            resumen[col] = resumen[col].round(2)
    return resumen


# =============================================================================
# 5. EXPORTACIÓN A FORMATOS SIG (ENTREGABLE FASE 3)
# =============================================================================

def exportar_csv(df: pd.DataFrame, nombre: str, carpeta: Path = DIR_PROCESADO) -> Path:
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / f"{nombre}.csv"
    df.to_csv(ruta, index=False, encoding="utf-8-sig")
    return ruta


def exportar_geojson(df: pd.DataFrame, nombre: str, carpeta: Path = DIR_PROCESADO) -> Optional[Path]:
    """GeoJSON WGS84 listo para ArcGIS, sin depender de geopandas."""
    if df.empty or not {"latitud", "longitud"}.issubset(df.columns):
        return None
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)

    features = []
    for _, fila in df.iterrows():
        if pd.isna(fila["latitud"]) or pd.isna(fila["longitud"]):
            continue
        props = {}
        for k, v in fila.items():
            if k in ("latitud", "longitud"):
                continue
            if isinstance(v, (pd.Timestamp, datetime)):
                props[k] = v.isoformat()
            elif pd.isna(v):
                props[k] = None
            elif isinstance(v, (np.integer, np.floating)):
                props[k] = float(v)
            else:
                props[k] = str(v)
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point",
                         "coordinates": [float(fila["longitud"]), float(fila["latitud"])]},
            "properties": props,
        })

    geojson = {
        "type": "FeatureCollection",
        "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:OGC:1.3:CRS84"}},
        "features": features,
    }
    ruta = carpeta / f"{nombre}.geojson"
    ruta.write_text(json.dumps(geojson, ensure_ascii=False), encoding="utf-8")
    return ruta


def exportar_shapefile(df: pd.DataFrame, nombre: str, epsg: int = 32717,
                       carpeta: Path = DIR_PROCESADO) -> Optional[Path]:
    """Shapefile para ArcGIS. Requiere geopandas; si falta, se omite sin error."""
    if df.empty or not {"latitud", "longitud"}.issubset(df.columns):
        return None
    try:
        import geopandas as gpd
        from shapely.geometry import Point
    except Exception:
        return None

    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    datos = df.dropna(subset=["latitud", "longitud"]).copy()
    # Shapefile limita los nombres de campo a 10 caracteres
    datos.columns = [c[:10] for c in datos.columns]
    geometria = [Point(xy) for xy in zip(datos["longitud"], datos["latitud"])]
    gdf = gpd.GeoDataFrame(datos, geometry=geometria, crs="EPSG:4326").to_crs(epsg=epsg)
    ruta = carpeta / f"{nombre}.shp"
    gdf.to_file(ruta, encoding="utf-8")
    return ruta


def exportar_paquete_sig(df_resumen: pd.DataFrame, df_indices: pd.DataFrame,
                         informe: Optional[InformeCalidad] = None,
                         carpeta: Path = DIR_PROCESADO) -> Dict[str, Optional[str]]:
    """Genera de una vez CSV + GeoJSON + Shapefile + informe de calidad."""
    salidas: Dict[str, Optional[str]] = {}
    sello = datetime.now().strftime("%Y%m%d")

    salidas["csv_indices"] = str(exportar_csv(df_indices, f"indices_climaticos_{sello}"))
    salidas["csv_estaciones"] = str(exportar_csv(df_resumen, f"estaciones_resumen_{sello}"))
    geo = exportar_geojson(df_resumen, f"estaciones_{sello}")
    salidas["geojson"] = str(geo) if geo else None
    shp = exportar_shapefile(df_resumen, f"estaciones_utm17s_{sello}")
    salidas["shapefile"] = str(shp) if shp else None

    if informe is not None:
        ruta = carpeta / f"informe_calidad_{sello}.json"
        ruta.write_text(json.dumps(informe.a_dict(), ensure_ascii=False, indent=2),
                        encoding="utf-8")
        salidas["informe_calidad"] = str(ruta)
    return salidas


# =============================================================================
# 6. ADAPTADOR OPEN-METEO (para que el dashboard use el mismo esquema)
# =============================================================================

def open_meteo_a_dataframe(datos: dict, nombre_punto: str = "Punto",
                           lat: Optional[float] = None,
                           lon: Optional[float] = None) -> pd.DataFrame:
    """Convierte la respuesta horaria de Open-Meteo al esquema canónico."""
    horario = (datos or {}).get("hourly", {}) or {}
    if not horario.get("time"):
        return pd.DataFrame()
    df = pd.DataFrame({
        "fecha": pd.to_datetime(horario.get("time"), errors="coerce"),
        "temperatura": pd.to_numeric(pd.Series(horario.get("temperature_2m", [])), errors="coerce"),
        "humedad": pd.to_numeric(pd.Series(horario.get("relative_humidity_2m", [])), errors="coerce"),
        "precipitacion": pd.to_numeric(pd.Series(horario.get("precipitation", [])), errors="coerce"),
        "humedad_suelo": pd.to_numeric(pd.Series(horario.get("soil_moisture_0_to_10cm", [])), errors="coerce"),
    })
    df["estacion"] = nombre_punto.upper()
    df["codigo"] = f"OM-{nombre_punto[:6].upper()}"
    df["latitud"] = lat if lat is not None else datos.get("latitude")
    df["longitud"] = lon if lon is not None else datos.get("longitude")
    df["fuente"] = "Open-Meteo ECMWF"
    return df.dropna(subset=["fecha"])


# =============================================================================
# 7. CLI
# =============================================================================

def _cli():
    parser = argparse.ArgumentParser(description="Fases 2 y 3 - Limpieza y transformación")
    parser.add_argument("--entrada", required=True,
                        help="Archivo JSON/CSV crudo o patrón, ej: data/raw/mediciones_castehr_*.json")
    parser.add_argument("--frecuencia", default="D", choices=["D", "MS"],
                        help="D = agregación diaria, MS = mensual")
    parser.add_argument("--exportar", action="store_true",
                        help="Genera CSV, GeoJSON y Shapefile en data/processed")
    args = parser.parse_args()

    archivos = sorted(glob.glob(args.entrada))
    if not archivos:
        print(f"No se encontró ningún archivo con el patrón: {args.entrada}")
        return

    marcos = []
    for archivo in archivos:
        ruta = Path(archivo)
        if ruta.suffix.lower() == ".json":
            marcos.append(aplanar_json(json.loads(ruta.read_text(encoding="utf-8"))))
        else:
            marcos.append(pd.read_csv(ruta))
    crudo = pd.concat(marcos, ignore_index=True)
    print(f"Registros crudos leídos: {len(crudo)}")

    salida = transformar_mediciones(crudo, args.frecuencia)
    informe = salida["informe"]

    print("\n--- Informe de calidad (Fase 2) ---")
    print(f"Originales : {informe.registros_originales}")
    print(f"Finales    : {informe.registros_finales} ({informe.porcentaje_conservado}% conservado)")
    for e in informe.eventos:
        print(f"  · {e['regla']}: {e['registros_afectados']} — {e['detalle']}")

    resumen = resumen_por_estacion(salida["indices"])
    print(f"\nEstaciones resumidas: {len(resumen)}")

    if args.exportar:
        rutas = exportar_paquete_sig(resumen, salida["indices"], informe)
        print("\n--- Archivos generados (Fase 3) ---")
        for clave, ruta in rutas.items():
            print(f"  {clave:<18} {ruta or 'omitido (falta librería)'}")


if __name__ == "__main__":
    _cli()
