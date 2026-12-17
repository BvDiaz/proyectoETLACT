"""Pruebas sin red: la sesión HTTP se sustituye por respuestas simuladas."""
import json
import os
import stat
from datetime import date

import pytest

from pipeline.extractores.base import (Bitacora, ClienteHTTP, ErrorExtraccion, Intervalo, ZonaRaw)
from pipeline.extractores.nasa_power import PARAMETROS, Estacion, NasaPower, leer_estaciones
from pipeline.extractores.oni import ONI, parsear_oni


class Resp:
    def __init__(self, status=200, contenido=b"", texto=""):
        self.status_code, self.content, self.text = status, contenido, texto or contenido.decode("utf-8", "ignore")


class SesionFalsa:
    """Devuelve las respuestas en orden y guarda las peticiones recibidas."""
    def __init__(self, *respuestas):
        self.respuestas, self.llamadas, self.headers = list(respuestas), [], {}

    def get(self, url, params=None, timeout=None):
        self.llamadas.append((url, params))
        r = self.respuestas.pop(0) if len(self.respuestas) > 1 else self.respuestas[0]
        return r(params) if callable(r) else r


def http(sesion):
    return ClienteHTTP(session=sesion, pausa_s=0, dormir=lambda s: None)


def power_json(params):
    ini, fin = params["start"], params["end"]
    dias = [d.strftime("%Y%m%d") for d in
            __import__("pandas").date_range(ini, fin)]
    return Resp(200, json.dumps({"properties": {"parameter": {
        p: {d: -999.0 if p == "GWETTOP" else 1.0 for d in dias} for p in PARAMETROS}}}).encode())


@pytest.fixture
def entorno(tmp_path):
    return ZonaRaw(tmp_path, "nasa_power"), Bitacora(tmp_path / "bit.csv"), tmp_path


# ------------------------------------------------------------------ cliente HTTP
def test_reintenta_5xx_y_luego_tiene_exito():
    s = SesionFalsa(Resp(503), Resp(429), Resp(200, b"ok"))
    esperas = []
    c = ClienteHTTP(session=s, pausa_s=0, dormir=esperas.append)
    assert c.get("http://x").content == b"ok"
    assert len(s.llamadas) == 3 and esperas == [2.0, 4.0]  # backoff exponencial


def test_4xx_no_se_reintenta():
    s = SesionFalsa(Resp(422, texto="parámetros inválidos"))
    with pytest.raises(ErrorExtraccion, match="422"):
        http(s).get("http://x")
    assert len(s.llamadas) == 1


def test_agota_reintentos():
    s = SesionFalsa(Resp(500))
    with pytest.raises(ErrorExtraccion, match="agotados"):
        ClienteHTTP(session=s, reintentos=3, pausa_s=0, dormir=lambda x: None).get("http://x")
    assert len(s.llamadas) == 3


# ------------------------------------------------------------------ zona raw
def test_raw_es_inmutable_y_detecta_alteraciones(entorno):
    zona, _, _ = entorno
    iv = Intervalo(date(2020, 1, 1), date(2020, 1, 2))
    zona.escribir("A", iv, b"datos", "json", 2)
    with pytest.raises(FileExistsError):
        zona.escribir("A", iv, b"otros", "json", 2)
    assert zona.verificar_integridad() == []
    ruta = zona.dir / "A_20200101_20200102.json"
    assert not os.access(ruta, os.W_OK) or os.name == "nt" or ruta.stat().st_mode & stat.S_IWUSR == 0
    os.chmod(ruta, stat.S_IWRITE | stat.S_IREAD)
    ruta.write_bytes(b"manipulado")
    assert zona.verificar_integridad() == ["ALTERADO A_20200101_20200102.json"]


def test_intervalo_por_anio():
    partes = list(Intervalo(date(2019, 11, 5), date(2021, 2, 3)).por_anio())
    assert [(p.inicio, p.fin) for p in partes] == [
        (date(2019, 11, 5), date(2019, 12, 31)), (date(2020, 1, 1), date(2020, 12, 31)),
        (date(2021, 1, 1), date(2021, 2, 3))]


# ------------------------------------------------------------------ NASA POWER
def estaciones():
    return [Estacion("E1", "Uno", -3.99, -79.2)]


def test_nasa_power_es_incremental(entorno):
    zona, bit, _ = entorno
    s = SesionFalsa(power_json)
    ex = NasaPower(estaciones(), zona, bit, http(s), hoy=date(2021, 7, 10))  # límite = 3-jul-2021
    r1 = ex.ejecutar(date(2020, 1, 1))
    assert [x.estado for x in r1] == ["OK", "OK"] and len(s.llamadas) == 2
    assert zona.ultimo_fin("E1") == date(2021, 7, 3)

    # misma fecha: no pide nada
    assert [x.estado for x in ex.ejecutar(date(2020, 1, 1))] == ["AL_DIA"] and len(s.llamadas) == 2

    # pasan 10 días: pide SOLO el intervalo faltante
    ex2 = NasaPower(estaciones(), zona, bit, http(s), hoy=date(2021, 7, 20))
    ex2.ejecutar(date(2020, 1, 1))
    ultima = s.llamadas[-1][1]
    assert (ultima["start"], ultima["end"]) == ("20210704", "20210713")
    assert zona.verificar_integridad() == []


def test_nasa_power_conserva_999_en_raw(entorno):
    """El raw no se toca: el -999 se trata en la fase de limpieza, no aquí."""
    zona, bit, _ = entorno
    NasaPower(estaciones(), zona, bit, http(SesionFalsa(power_json)), hoy=date(2020, 3, 1)).ejecutar(
        date(2020, 1, 1), date(2020, 1, 2))
    contenido = json.loads((zona.dir / "E1_20200101_20200102.json").read_text())
    assert contenido["properties"]["parameter"]["GWETTOP"]["20200101"] == -999.0


def test_nasa_power_error_no_deja_huecos(entorno):
    zona, bit, tmp = entorno
    ok = power_json
    s = SesionFalsa(ok, Resp(404, texto="no existe"))
    ex = NasaPower(estaciones(), zona, bit, http(s), hoy=date(2022, 6, 1))
    res = ex.ejecutar(date(2020, 1, 1))
    assert [r.estado for r in res] == ["OK", "ERROR"]  # 2020 OK, 2021 falla y se corta ahí
    assert zona.ultimo_fin("E1") == date(2020, 12, 31)
    assert "ERROR" in (tmp / "bit.csv").read_text()


def test_nasa_power_rechaza_respuesta_sin_parametros(entorno):
    zona, bit, _ = entorno
    s = SesionFalsa(Resp(200, b'{"mensaje": "algo"}'))
    res = NasaPower(estaciones(), zona, bit, http(s), hoy=date(2020, 3, 1)).ejecutar(date(2020, 1, 1))
    assert res[0].estado == "ERROR" and zona.entradas() == []


def test_estaciones_con_lat_lon_intercambiadas(tmp_path):
    f = tmp_path / "e.csv"
    f.write_text("codigo,nombre,lat,lon\nOK1,a,-3.9,-79.2\nMAL1,b,-79.2,-3.9\n")
    with pytest.raises(ValueError, match="MAL1"):
        leer_estaciones(f)


# ------------------------------------------------------------------ ONI
ONI_TXT = (" SEAS  YR   TOTAL   ANOM\n" + "".join(
    f"  {t} {a}  26.00   0.10\n" for a in range(1950, 1990) for t in ("DJF", "JFM", "FMA")))


def test_parsear_oni():
    filas = parsear_oni(ONI_TXT.encode())
    assert len(filas) == 120 and filas[0] == {"temporada": "DJF", "anio": 1950, "total": 26.0, "anom": 0.1}


def test_oni_rechaza_formato_invalido():
    with pytest.raises(ErrorExtraccion, match="no válida"):
        parsear_oni(b" SEAS YR TOTAL ANOM\n  XXX 1950 25.01 -1.32\n")


def test_oni_solo_guarda_si_cambia(tmp_path):
    zona, bit = ZonaRaw(tmp_path, "oni"), Bitacora(tmp_path / "bit.csv")
    s = SesionFalsa(Resp(200, ONI_TXT.encode()))
    assert ONI(zona, bit, http(s), hoy=date(2026, 10, 27)).ejecutar()[0].estado == "OK"
    assert ONI(zona, bit, http(s), hoy=date(2026, 10, 28)).ejecutar()[0].estado == "SIN_CAMBIOS"
    assert len(zona.entradas()) == 1
    s2 = SesionFalsa(Resp(200, (ONI_TXT + "  JAS 1989  26.0  0.2\n").encode()))
    assert ONI(zona, bit, http(s2), hoy=date(2026, 11, 28)).ejecutar()[0].estado == "OK"
    assert len(zona.entradas()) == 2
