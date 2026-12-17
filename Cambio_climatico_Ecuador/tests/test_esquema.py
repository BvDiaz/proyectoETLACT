"""Esquema largo, banderas de calidad, validación declarativa y transformaciones."""
import json
from datetime import date

import numpy as np
import pandas as pd
import pytest

from pipeline.cli import main
from pipeline.esquema import (COLUMNAS, FUERA_DE_RANGO, OK, SIN_DATO, ancho_a_largo, centinela_a_nulo,
                              corregir_coordenadas, normalizar, resumen_calidad, validar)
from pipeline.extractores.base import Intervalo, ZonaRaw
from pipeline.extractores.nasa_power import Estacion
from pipeline.transformar import (chirps_a_largo, construir_largo, era5_a_largo, informe_calidad,
                                  nasa_power_a_largo)
from tests.test_chirps_era5 import csv_chirps, netcdf_era5


# ------------------------------------------------------------------ centinelas y coordenadas
def test_centinela_exacto_no_borra_valores_reales():
    v, m = centinela_a_nulo(pd.Series([-999, -9999.0, -990.0, -1.4, "abc", None]))
    assert m.tolist() == [True, True, False, False, False, False]
    assert v.isna().tolist() == [True, True, False, False, True, True] and v[2] == -990.0


@pytest.mark.parametrize("lat,lon,esperado", [
    (-3.99, -79.2, (-3.99, -79.2, False)),    # correcta
    (-79.2, -3.99, (-3.99, -79.2, True)),     # intercambiada
    (40.0, 10.0, (40.0, 10.0, False)),        # fuera de Ecuador en ambos órdenes: no se toca
])
def test_corregir_coordenadas(lat, lon, esperado):
    assert corregir_coordenadas(lat, lon) == esperado


# ------------------------------------------------------------------ normalizar y ancho->largo
def test_normalizar_marca_sin_dato_y_fuera_de_rango():
    df = pd.DataFrame({"estacion": "E", "fecha": ["2024-01-01"] * 4,
                       "variable": ["humedad_relativa"] * 4, "valor": [55.0, 150.0, -999.0, np.nan]})
    out = normalizar(df, "inamhi", "diaria")
    assert out["calidad"].tolist() == [OK, FUERA_DE_RANGO, SIN_DATO, SIN_DATO]
    assert out["unidad"].unique().tolist() == ["%"] and list(out.columns) == COLUMNAS
    assert out.loc[out["calidad"] == FUERA_DE_RANGO, "valor"].iloc[0] == 150.0  # se conserva, no se borra


def test_ancho_a_largo_mensual():
    ancho = pd.DataFrame({"estacion": ["M0001"], "anio": [2023], "ene": [10.0], "feb": [-999.0]})
    largo = ancho_a_largo(
        ancho, ["estacion", "anio"], ["ene", "feb"], {"ene": "precipitacion_mensual", "feb": "precipitacion_mensual"},
        "inamhi", "mensual",
        fecha_de=lambda d: pd.to_datetime(dict(year=d["anio"], month=d["_columna"].map({"ene": 1, "feb": 2}), day=1)))
    assert largo["fecha"].tolist() == [date(2023, 1, 1), date(2023, 2, 1)]
    assert largo["calidad"].tolist() == [OK, SIN_DATO]


def test_ancho_a_largo_rechaza_columna_sin_variable():
    ancho = pd.DataFrame({"estacion": ["M"], "raro": [1.0]})
    with pytest.raises(ValueError, match="raro"):
        ancho_a_largo(ancho, ["estacion"], ["raro"], {}, "inamhi", "mensual")


# ------------------------------------------------------------------ validación declarativa
def df_ok():
    return normalizar(pd.DataFrame({"estacion": ["E", "E"], "fecha": ["2024-01-01", "2024-02-01"],
                                    "variable": ["temperatura_media"] * 2, "valor": [15.0, 16.0]}),
                      "era5", "mensual")


def test_validar_dataset_correcto():
    assert validar(df_ok()) == []


def test_validar_detecta_cada_incumplimiento():
    d = df_ok()
    assert validar(d.drop(columns=["unidad"]))[0].regla == "columnas"
    dup = pd.concat([d, d.iloc[[0]]])
    assert "unicidad" in [h.regla for h in validar(dup)]
    malo = d.copy(); malo.loc[0, "variable"] = "viento"
    assert "variable_conocida" in [h.regla for h in validar(malo)]
    malo = d.copy(); malo.loc[0, "calidad"] = "RARO"
    assert "bandera_conocida" in [h.regla for h in validar(malo)]
    malo = d.copy(); malo.loc[0, "valor"] = np.nan   # nulo sin bandera SIN_DATO
    assert "sin_dato_coherente" in [h.regla for h in validar(malo)]
    malo = d.copy(); malo.loc[0, "resolucion"] = "horaria"
    assert "resolucion" in [h.regla for h in validar(malo)]


# ------------------------------------------------------------------ transformaciones por fuente
def power_bytes():
    dias = ["20240101", "20240102"]
    return json.dumps({"properties": {"parameter": {
        "PRECTOTCORR": {"20240101": 2.5, "20240102": 0.0},
        "GWETTOP": {"20240101": -999.0, "20240102": 0.4}}}}).encode()


def test_nasa_power_a_largo():
    df = nasa_power_a_largo(power_bytes(), "E1")
    assert len(df) == 4 and set(df["variable"]) == {"precipitacion_diaria", "humedad_suelo_superficial"}
    assert (df["calidad"] == SIN_DATO).sum() == 1 and df["fuente"].unique().tolist() == ["nasa_power"]


def test_chirps_a_largo_conserva_la_celda_de_grilla():
    df = chirps_a_largo(csv_chirps("x[(2024-01-01T00:00:00Z):1:(2024-03-01T00:00:00Z)]"), "E1")
    assert df["lat_grilla"].unique().tolist() == [-3.975] and (df["unidad"] == "mm/mes").all()
    assert df["calidad"].tolist() == [OK, SIN_DATO, OK]


def test_era5_a_largo_convierte_unidades():
    df = era5_a_largo(netcdf_era5(t2m=288.15, tp=0.005), "E1", lat=-3.99, lon=-79.20)
    t = df[df["variable"] == "temperatura_media"]["valor"]
    assert t.round(2).tolist() == [15.0, 15.0]
    p = df[df["variable"] == "precipitacion_mensual"].sort_values("fecha")["valor"].round(2).tolist()
    assert p == [155.0, 145.0]                      # 0,005 m/día·1000·31 y ·29 (2024 es bisiesto)
    assert df["lat_grilla"].iloc[0] == -4.0 and df["lon_grilla"].iloc[0] == -79.25  # celda más cercana


# ------------------------------------------------------------------ de la zona raw al informe
def test_construir_largo_y_informe(tmp_path):
    est = [Estacion("E1", "Uno", -3.99, -79.2)]
    ZonaRaw(tmp_path, "nasa_power").escribir("E1", Intervalo(date(2024, 1, 1), date(2024, 1, 2)), power_bytes(), "json", 2)
    ZonaRaw(tmp_path, "chirps").escribir("E1", Intervalo(date(2024, 1, 1), date(2024, 3, 31)),
                                         csv_chirps("x[(2024-01-01T00:00:00Z):1:(2024-03-01T00:00:00Z)]"), "csv", 3)
    ZonaRaw(tmp_path, "chirps").escribir("OTRA", Intervalo(date(2024, 1, 1), date(2024, 3, 31)), b"x", "csv", 0)
    df = construir_largo(tmp_path, est)
    assert sorted(df["fuente"].unique()) == ["chirps", "nasa_power"] and "OTRA" not in set(df["estacion"])
    texto, hallazgos = informe_calidad(df)
    assert hallazgos == [] and "Cumple el esquema" in texto and "SIN_DATO" in texto
    assert resumen_calidad(df)["SIN_DATO"].sum() == 2


def test_cli_transformar_sin_datos(tmp_path, monkeypatch, capsys):
    (tmp_path / "est.csv").write_text("codigo,nombre,lat,lon\nE1,Uno,-3.99,-79.2\n", encoding="utf-8")
    monkeypatch.setenv("DIR_RAW", str(tmp_path / "raw"))
    monkeypatch.setenv("DIR_CURADO", str(tmp_path / "curado"))
    monkeypatch.setenv("ESTACIONES_CSV", str(tmp_path / "est.csv"))
    assert main(["transformar"]) == 0
    assert (tmp_path / "curado" / "informe_calidad.md").exists()
    assert "Cumple el esquema" in capsys.readouterr().out
