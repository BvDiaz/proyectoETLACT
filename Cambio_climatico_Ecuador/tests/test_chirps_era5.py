"""CHIRPS y ERA5 sin red: respuestas y cliente del CDS simulados."""
import json
from datetime import date

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from pipeline.extractores.base import Bitacora, ClienteHTTP, Intervalo, ZonaRaw
from pipeline.extractores.chirps import Chirps, parsear_chirps_csv
from pipeline.extractores.era5 import Era5, cliente_cds_por_defecto, leer_netcdf
from pipeline.extractores.nasa_power import Estacion

LOJA = Estacion("EJ_LOJA", "Loja", -3.99, -79.20)


class Resp:
    def __init__(self, status=200, contenido=b""):
        self.status_code, self.content, self.text = status, contenido, contenido.decode("utf-8", "ignore")


class SesionPorUrl:
    """Responde según el final de la URL; guarda las URL pedidas."""
    def __init__(self, ultimo_mes="2024-12-01T00:00:00Z", fallar_ultimo=False):
        self.llamadas, self.headers = [], {}
        self.ultimo_mes, self.fallar_ultimo = ultimo_mes, fallar_ultimo

    def get(self, url, params=None, timeout=None):
        self.llamadas.append(url)
        if url.endswith("time[last]"):
            if self.fallar_ultimo:
                return Resp(404, b"Not found")
            return Resp(200, f"time\nUTC\n{self.ultimo_mes}\n".encode())
        return Resp(200, csv_chirps(url))


def csv_chirps(url):
    """CSV de ERDDAP con un dato por mes entre los dos extremos pedidos en la URL."""
    t0 = url.split("[(")[1].split(")")[0][:10]
    t1 = url.split(":1:(")[1].split(")")[0][:10]
    meses = pd.date_range(t0, t1, freq="MS")
    filas = ["time,latitude,longitude,precip", "UTC,degrees_north,degrees_east,mm/month"]
    for i, m in enumerate(meses):
        valor = "-9999.0" if i == 1 else f"{100 + i}.5"
        filas.append(f"{m:%Y-%m-%d}T00:00:00Z,-3.975,-79.225,{valor}")
    return ("\n".join(filas) + "\n").encode()


def armar(clase, tmp_path, sesion=None, hoy=date(2026, 12, 16), **kw):
    zona = ZonaRaw(tmp_path, clase.nombre)
    bit = Bitacora(tmp_path / "bit.csv")
    http = ClienteHTTP(session=sesion, pausa_s=0, dormir=lambda s: None) if sesion else None
    return clase([LOJA], zona, bit, http, hoy=hoy, **kw), zona, tmp_path / "bit.csv"


# ------------------------------------------------------------------------------ CHIRPS
def test_parsear_chirps_convierte_relleno_a_nulo():
    filas = parsear_chirps_csv(csv_chirps("x[(2024-01-01T00:00:00Z):1:(2024-03-01T00:00:00Z)]"))
    assert [f["precip"] for f in filas] == [100.5, None, 102.5]
    assert filas[0]["fecha"] == date(2024, 1, 1) and filas[0]["lat_grilla"] == -3.975


def test_parsear_chirps_rechaza_columnas_inesperadas():
    with pytest.raises(Exception, match="columnas inesperadas"):
        parsear_chirps_csv(b"a,b\nu,u\n1,2\n")


def test_chirps_pide_meses_enteros_hasta_lo_publicado(tmp_path):
    s = SesionPorUrl(ultimo_mes="2024-12-01T00:00:00Z")
    ext, zona, _ = armar(Chirps, tmp_path, s)
    res = ext.ejecutar(date(2024, 1, 1))
    assert [r.estado for r in res] == ["OK"] and res[0].registros == 12
    url = s.llamadas[-1]
    assert "precip[(2024-01-01T00:00:00Z):1:(2024-12-01T00:00:00Z)][(-3.99)][(-79.2)]" in url
    assert zona.ultimo_fin("EJ_LOJA") == date(2024, 12, 31)


def test_chirps_incremental_solo_pide_lo_nuevo(tmp_path):
    s = SesionPorUrl(ultimo_mes="2024-12-01T00:00:00Z")
    ext, zona, _ = armar(Chirps, tmp_path, s)
    ext.ejecutar(date(2024, 1, 1))
    ext2, _, _ = armar(Chirps, tmp_path, s)               # nueva corrida: el servidor ya llegó a feb-2025
    s.ultimo_mes = "2025-02-01T00:00:00Z"
    res = ext2.ejecutar(date(2024, 1, 1))
    assert res[0].estado == "OK" and res[0].registros == 2
    assert "(2025-01-01T00:00:00Z):1:(2025-02-01T00:00:00Z)" in s.llamadas[-1]
    ext3, _, _ = armar(Chirps, tmp_path, s)
    assert ext3.ejecutar(date(2024, 1, 1))[0].estado == "AL_DIA"


def test_chirps_sin_fecha_publicada_usa_latencia_de_respaldo(tmp_path):
    s = SesionPorUrl(fallar_ultimo=True)
    ext, _, _ = armar(Chirps, tmp_path, s, hoy=date(2026, 12, 16))
    assert ext.fecha_limite() == date(2026, 10, 2)        # hoy - 75 días


def test_chirps_rechaza_estaciones_fuera_de_cobertura(tmp_path):
    with pytest.raises(ValueError, match="cobertura"):
        Chirps([Estacion("X", "Polo", 70.0, 0.0)], ZonaRaw(tmp_path, "chirps"), Bitacora(tmp_path / "b.csv"), None)


# ------------------------------------------------------------------------------ ERA5
def netcdf_era5(meses=("2024-01-01", "2024-02-01"), t2m=288.15, tp=0.005):
    t = pd.to_datetime(list(meses))
    lat, lon = np.array([-3.75, -4.0, -4.25]), np.array([-79.5, -79.25, -79.0])
    forma = (len(t), len(lat), len(lon))
    ds = xr.Dataset({"t2m": (("valid_time", "latitude", "longitude"), np.full(forma, t2m)),
                     "tp": (("valid_time", "latitude", "longitude"), np.full(forma, tp))},
                    coords={"valid_time": t, "latitude": lat, "longitude": lon})
    import tempfile, pathlib
    with tempfile.TemporaryDirectory() as d:
        ruta = pathlib.Path(d) / "x.nc"
        ds.to_netcdf(ruta)
        return ruta.read_bytes()


class ClienteCDSFalso:
    def __init__(self, contenido=None, error=None):
        self.contenido, self.error, self.pedidos = contenido, error, []

    def retrieve(self, dataset, request, destino):
        self.pedidos.append((dataset, request))
        if self.error:
            raise self.error
        open(destino, "wb").write(self.contenido)


def trozos(iv):
    e = Era5.__new__(Era5)
    return [(t.inicio.isoformat(), t.fin.isoformat()) for t in e.trocear(iv)]


def test_era5_troceo_en_rectangulos_validos():
    assert trozos(Intervalo(date(2024, 3, 1), date(2024, 5, 31))) == [("2024-03-01", "2024-05-31")]
    assert trozos(Intervalo(date(1981, 3, 1), date(1993, 5, 31))) == [
        ("1981-03-01", "1981-12-31"), ("1982-01-01", "1991-12-31"),
        ("1992-01-01", "1992-12-31"), ("1993-01-01", "1993-05-31")]
    assert trozos(Intervalo(date(2024, 1, 1), date(2024, 12, 31))) == [("2024-01-01", "2024-12-31")]
    assert trozos(Intervalo(date(2024, 1, 10), date(2024, 1, 20))) == []  # ningún mes completo


def test_era5_solicitud_usa_nombres_del_cds(tmp_path):
    cli = ClienteCDSFalso(netcdf_era5())
    ext, _, _ = armar(Era5, tmp_path, cliente_cds=lambda: cli)
    p = ext.solicitar("EJ_LOJA", Intervalo(date(2024, 1, 1), date(2024, 2, 29)))
    assert p.url == "reanalysis-era5-single-levels-monthly-means"
    r = p.params
    assert r["variable"] == ["2m_temperature", "total_precipitation"]
    assert r["year"] == ["2024"] and r["month"] == ["01", "02"] and r["product_type"] == ["monthly_averaged_reanalysis"]
    assert r["area"] == [-3.74, -79.45, -4.24, -78.95]  # N, O, S, E


def test_era5_extrae_guarda_en_raw_y_cuenta_meses(tmp_path):
    cli = ClienteCDSFalso(netcdf_era5())
    ext, zona, _ = armar(Era5, tmp_path, cliente_cds=lambda: cli, hoy=date(2024, 3, 20))
    res = ext.ejecutar(date(2024, 1, 1))
    assert [(r.estado, r.registros) for r in res] == [("OK", 2)]  # hoy-10d = 10-mar -> ene y feb completos
    assert zona.verificar_integridad() == []
    assert len(cli.pedidos) == 1


def test_era5_error_del_cds_queda_en_bitacora(tmp_path):
    cli = ClienteCDSFalso(error=RuntimeError("Licence not accepted"))
    ext, _, bit = armar(Era5, tmp_path, cliente_cds=lambda: cli, hoy=date(2024, 3, 20))
    res = ext.ejecutar(date(2024, 1, 1))
    assert res[0].estado == "ERROR" and "Licence not accepted" in res[0].detalle
    assert "ERROR" in bit.read_text(encoding="utf-8")


@pytest.mark.parametrize("contenido,pista", [(b"PK\x03\x04zip", "ZIP"), (b"<html>error</html>", "no es un NetCDF")])
def test_era5_rechaza_lo_que_no_es_netcdf(tmp_path, contenido, pista):
    ext, _, _ = armar(Era5, tmp_path, cliente_cds=lambda: None)
    with pytest.raises(Exception, match=pista):
        ext.validar(contenido)


def test_era5_exige_variables_esperadas(tmp_path):
    ds = xr.Dataset({"otra": (("valid_time",), [1.0])}, coords={"valid_time": pd.to_datetime(["2024-01-01"])})
    import tempfile, pathlib
    with tempfile.TemporaryDirectory() as d:
        ds.to_netcdf(pathlib.Path(d) / "x.nc")
        datos = (pathlib.Path(d) / "x.nc").read_bytes()
    ext, _, _ = armar(Era5, tmp_path, cliente_cds=lambda: None)
    with pytest.raises(Exception, match="t2m/tp"):
        ext.validar(datos)


def test_cliente_cds_sin_credenciales_da_mensaje_claro(tmp_path, monkeypatch):
    for v in ("CDSAPI_KEY", "CDSAPI_URL"):
        monkeypatch.delenv(v, raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    with pytest.raises(Exception, match="credenciales del CDS"):
        cliente_cds_por_defecto()


def test_leer_netcdf_devuelve_dataset_en_memoria():
    ds = leer_netcdf(netcdf_era5())
    assert ds.sizes["valid_time"] == 2 and float(ds["t2m"][0, 0, 0]) == 288.15
