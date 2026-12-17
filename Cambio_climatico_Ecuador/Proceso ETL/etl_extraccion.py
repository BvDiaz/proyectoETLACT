"""
=============================================================================
 PARTE 1 / 3  ·  EXTRACCIÓN  (FASE 1 del pipeline ETL)
=============================================================================
 Proyecto : Pipeline ETL - Datos de Cambio Climático en Ecuador
 Fuente 1 : CASTEHR  ->  http://200.110.94.20/monitor        (API institucional)
 Fuente 2 : Open-Meteo ECMWF                                  (se mantiene)
 Fuente 3 : Windy Point Forecast                              (se mantiene)

 Este módulo SOLO extrae. No limpia, no transforma, no dibuja nada.
 Entregable Fase 1: archivos crudos en data/raw/ + bitácora de fuentes.

 Uso como script (genera los entregables de la Fase 1):
     python etl_extraccion.py --descubrir
     python etl_extraccion.py --extraer

 Uso como librería (así lo llama el dashboard):
     from etl_extraccion import ClienteCASTEHR, extraer_todo
=============================================================================
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional
from urllib.parse import urljoin, urlparse

import requests

# =============================================================================
# 1. CONFIGURACIÓN GENERAL
# =============================================================================

BASE_DIR = Path(__file__).resolve().parent
DIR_RAW = BASE_DIR / "data" / "raw"
DIR_RAW.mkdir(parents=True, exist_ok=True)

BITACORA_CSV = DIR_RAW / "bitacora_fuentes.csv"

# URL base del portal entregado por el docente / institución.
CASTEHR_BASE_URL = "http://200.110.94.20/monitor"

TIMEOUT = 25
REINTENTOS = 3
PAUSA_REINTENTO = 1.5

HEADERS_BASE = {
    "Accept": "application/json, text/plain, */*",
    "User-Agent": "PipelineETL-Clima-Ecuador/1.0 (practicum)",
}

# -----------------------------------------------------------------------------
# ENDPOINTS DE CASTEHR
# -----------------------------------------------------------------------------
# CASTEHR es una aplicación de una sola página (SPA): el HTML llega vacío y los
# datos los pide el JavaScript. Por eso la ruta exacta de la API no se puede
# leer del HTML. Hay dos formas de resolverlo:
#
#   A) Automática  ->  ClienteCASTEHR.descubrir() prueba rutas candidatas y
#      además lee los bundles .js del portal buscando cadenas tipo "/api/...".
#
#   B) Manual (30 segundos, y es la vía más confiable):
#      abre http://200.110.94.20/monitor en Chrome -> F12 -> pestaña Network
#      -> filtro "Fetch/XHR" -> recarga la página -> copia la URL de la
#      petición que devuelve los datos y pégala abajo en ENDPOINTS_CONOCIDOS.
#
# Una vez que conozcas la ruta real, escríbela aquí y todo el pipeline queda fijo.
ENDPOINTS_CONOCIDOS: Dict[str, Optional[str]] = {
    "estaciones": None,   # ej: "/api/estaciones"    o "/api/v1/stations"
    "mediciones": None,   # ej: "/api/mediciones"    o "/api/v1/data"
    "variables": None,    # ej: "/api/variables"     (opcional)
}

CANDIDATOS = {
    "estaciones": [
        "/api/estaciones", "/api/estacion", "/api/stations", "/api/station",
        "/api/v1/estaciones", "/api/v1/stations", "/api/sensores", "/api/sensors",
        "/api/dispositivos", "/api/devices", "/api/nodos", "/api/nodes",
        "/api/monitor/estaciones", "/monitor/api/estaciones", "/rest/estaciones",
        "/api/listaEstaciones", "/api/getEstaciones",
    ],
    "mediciones": [
        "/api/mediciones", "/api/medicion", "/api/measurements", "/api/data",
        "/api/datos", "/api/lecturas", "/api/readings", "/api/registros",
        "/api/v1/data", "/api/v1/mediciones", "/api/monitor/datos",
        "/monitor/api/datos", "/rest/datos", "/api/getDatos", "/api/historico",
    ],
    "variables": [
        "/api/variables", "/api/parametros", "/api/parameters", "/api/v1/variables",
    ],
}


@dataclass
class ResultadoExtraccion:
    """Contenedor simple de lo que devuelve cada extracción."""
    nombre: str
    fuente: str
    url: str
    ok: bool
    registros: int = 0
    datos: Any = None
    error: str = ""
    descargado_en: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


# =============================================================================
# 2. UTILIDADES DE RED
# =============================================================================

def _get(session: requests.Session, url: str, params: Optional[dict] = None,
         timeout: int = TIMEOUT) -> requests.Response:
    """GET con reintentos y backoff corto."""
    ultimo_error = None
    for intento in range(1, REINTENTOS + 1):
        try:
            return session.get(url, params=params, timeout=timeout)
        except requests.RequestException as exc:
            ultimo_error = exc
            if intento < REINTENTOS:
                time.sleep(PAUSA_REINTENTO * intento)
    raise ultimo_error  # type: ignore[misc]


def _es_json(respuesta: requests.Response) -> bool:
    tipo = (respuesta.headers.get("Content-Type") or "").lower()
    if "json" in tipo:
        return True
    cuerpo = respuesta.text.strip()[:1]
    return cuerpo in ("{", "[")


def _contar_registros(payload: Any) -> int:
    """Cuenta filas sin importar cómo venga envuelto el JSON."""
    if isinstance(payload, list):
        return len(payload)
    if isinstance(payload, dict):
        for clave in ("data", "results", "items", "rows", "features",
                      "estaciones", "stations", "registros", "content"):
            valor = payload.get(clave)
            if isinstance(valor, list):
                return len(valor)
        return 1
    return 0


def desempaquetar(payload: Any) -> List[dict]:
    """Devuelve siempre una lista de diccionarios, venga como venga la API."""
    if payload is None:
        return []
    if isinstance(payload, list):
        return [r for r in payload if isinstance(r, dict)]
    if isinstance(payload, dict):
        # GeoJSON
        if payload.get("type") == "FeatureCollection" and isinstance(payload.get("features"), list):
            filas = []
            for feat in payload["features"]:
                props = dict(feat.get("properties") or {})
                geom = feat.get("geometry") or {}
                coords = geom.get("coordinates") or []
                if geom.get("type") == "Point" and len(coords) >= 2:
                    props.setdefault("longitud", coords[0])
                    props.setdefault("latitud", coords[1])
                filas.append(props)
            return filas
        for clave in ("data", "results", "items", "rows", "estaciones",
                      "stations", "registros", "content", "mediciones"):
            valor = payload.get(clave)
            if isinstance(valor, list):
                return [r for r in valor if isinstance(r, dict)]
            if isinstance(valor, dict):
                return [valor]
        return [payload]
    return []


# =============================================================================
# 3. CLIENTE DE LA API CASTEHR (http://200.110.94.20/monitor)
# =============================================================================

class ClienteCASTEHR:
    """
    Cliente de la API del portal CASTEHR.

    - descubrir()        -> encuentra las rutas reales de la API
    - obtener_estaciones()
    - obtener_mediciones()
    - obtener(ruta)      -> GET genérico a cualquier ruta del portal
    """

    def __init__(self, base_url: str = CASTEHR_BASE_URL, token: str = "",
                 endpoints: Optional[Dict[str, Optional[str]]] = None,
                 verificar_ssl: bool = True):
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update(HEADERS_BASE)
        self.session.verify = verificar_ssl
        if token:
            self.session.headers["Authorization"] = (
                token if token.lower().startswith(("bearer ", "basic ", "token "))
                else f"Bearer {token}"
            )
        self.endpoints: Dict[str, Optional[str]] = dict(ENDPOINTS_CONOCIDOS)
        if endpoints:
            self.endpoints.update({k: v for k, v in endpoints.items() if v})
        self.log_descubrimiento: List[dict] = []

    # ---------------------------------------------------------------- helpers
    def url_de(self, ruta: str) -> str:
        if ruta.startswith("http"):
            return ruta
        return f"{self.base_url}/{ruta.lstrip('/')}" if not ruta.startswith("/api") \
            else urljoin(self.base_url + "/", ruta.lstrip("/"))

    def obtener(self, ruta: str, params: Optional[dict] = None) -> Any:
        """GET a una ruta del portal. Devuelve JSON (o texto si no es JSON)."""
        url = self.url_de(ruta)
        resp = _get(self.session, url, params=params)
        resp.raise_for_status()
        if _es_json(resp):
            return resp.json()
        return resp.text

    # ----------------------------------------------------------- descubrimiento
    def _rutas_desde_bundles(self) -> List[str]:
        """
        Lee el HTML del portal, baja los archivos .js y busca cadenas que
        parezcan rutas de API ("/api/...", "/rest/...").
        Es la forma automática de averiguar qué llama la SPA.
        """
        rutas: List[str] = []
        try:
            html = _get(self.session, self.base_url, timeout=TIMEOUT).text
        except Exception:
            return rutas

        scripts = re.findall(r'<script[^>]+src=["\']([^"\']+)["\']', html, flags=re.I)
        scripts += re.findall(r'<link[^>]+href=["\']([^"\']+\.js)["\']', html, flags=re.I)

        for src in scripts[:12]:
            url_js = src if src.startswith("http") else urljoin(self.base_url + "/", src.lstrip("./"))
            try:
                js = _get(self.session, url_js, timeout=TIMEOUT).text
            except Exception:
                continue
            encontradas = re.findall(r'["\'`](/(?:api|rest|services|backend)/[A-Za-z0-9_\-/{}\.]*)["\'`]', js)
            rutas.extend(encontradas)

        # limpieza: quitar duplicados y rutas con placeholders
        limpias = []
        for r in rutas:
            r = r.split("?")[0].rstrip("/")
            if r and "{" not in r and r not in limpias and len(r) > 5:
                limpias.append(r)
        return limpias

    def descubrir(self, incluir_bundles: bool = True) -> Dict[str, Optional[str]]:
        """
        Prueba rutas candidatas hasta encontrar las que devuelven JSON.
        Rellena self.endpoints y deja constancia en self.log_descubrimiento.
        """
        rutas_extra = self._rutas_desde_bundles() if incluir_bundles else []

        for tipo, candidatas in CANDIDATOS.items():
            if self.endpoints.get(tipo):
                continue  # ya está fijado a mano, no se toca

            # las rutas leídas del bundle van primero: son las reales
            pistas = [r for r in rutas_extra if _pista_coincide(r, tipo)]
            for ruta in pistas + candidatas:
                estado, registros, detalle = self._probar(ruta)
                self.log_descubrimiento.append({
                    "tipo": tipo, "ruta": ruta, "estado": estado,
                    "registros": registros, "detalle": detalle,
                    "origen": "bundle" if ruta in pistas else "candidata",
                })
                if estado == 200 and registros > 0:
                    self.endpoints[tipo] = ruta
                    break

        return self.endpoints

    def _probar(self, ruta: str):
        try:
            resp = _get(self.session, self.url_de(ruta), timeout=12)
        except Exception as exc:
            return 0, 0, f"sin respuesta: {type(exc).__name__}"
        if resp.status_code != 200:
            return resp.status_code, 0, "código distinto de 200"
        if not _es_json(resp):
            return resp.status_code, 0, "responde pero no es JSON"
        try:
            payload = resp.json()
        except ValueError:
            return resp.status_code, 0, "JSON inválido"
        return resp.status_code, _contar_registros(payload), "JSON válido"

    # -------------------------------------------------------------- extracción
    def obtener_estaciones(self) -> ResultadoExtraccion:
        ruta = self.endpoints.get("estaciones")
        if not ruta:
            return ResultadoExtraccion(
                "estaciones_castehr", "CASTEHR", self.base_url, False,
                error="No hay ruta de estaciones configurada. Ejecuta descubrir() "
                      "o escribe la ruta en ENDPOINTS_CONOCIDOS['estaciones'].")
        try:
            payload = self.obtener(ruta)
            filas = desempaquetar(payload)
            return ResultadoExtraccion("estaciones_castehr", "CASTEHR",
                                       self.url_de(ruta), True, len(filas), payload)
        except Exception as exc:
            return ResultadoExtraccion("estaciones_castehr", "CASTEHR",
                                       self.url_de(ruta), False, error=str(exc))

    def obtener_mediciones(self, desde: Optional[str] = None, hasta: Optional[str] = None,
                           estacion: str = "", extra_params: Optional[dict] = None) -> ResultadoExtraccion:
        ruta = self.endpoints.get("mediciones")
        if not ruta:
            return ResultadoExtraccion(
                "mediciones_castehr", "CASTEHR", self.base_url, False,
                error="No hay ruta de mediciones configurada. Ejecuta descubrir() "
                      "o escribe la ruta en ENDPOINTS_CONOCIDOS['mediciones'].")

        hoy = datetime.now().date()
        params: Dict[str, Any] = {}
        # se envían varios nombres de parámetro porque cada backend usa el suyo;
        # los que no reconoce simplemente los ignora
        f_desde = desde or str(hoy - timedelta(days=30))
        f_hasta = hasta or str(hoy)
        params.update({
            "desde": f_desde, "hasta": f_hasta,
            "start": f_desde, "end": f_hasta,
            "fecha_inicio": f_desde, "fecha_fin": f_hasta,
            "limit": 5000,
        })
        if estacion:
            params.update({"estacion": estacion, "station": estacion, "codigo": estacion})
        if extra_params:
            params.update(extra_params)

        try:
            payload = self.obtener(ruta, params=params)
            filas = desempaquetar(payload)
            return ResultadoExtraccion("mediciones_castehr", "CASTEHR",
                                       self.url_de(ruta), True, len(filas), payload)
        except Exception as exc:
            return ResultadoExtraccion("mediciones_castehr", "CASTEHR",
                                       self.url_de(ruta), False, error=str(exc))


def _pista_coincide(ruta: str, tipo: str) -> bool:
    ruta = ruta.lower()
    claves = {
        "estaciones": ("estacion", "station", "sensor", "device", "nodo", "node"),
        "mediciones": ("medicion", "measure", "dato", "data", "lectura", "reading",
                       "registro", "historic"),
        "variables": ("variable", "parametro", "parameter"),
    }[tipo]
    return any(c in ruta for c in claves)


# =============================================================================
# 4. FUENTES QUE YA USABA EL DASHBOARD (SE MANTIENEN TAL CUAL)
# =============================================================================

def construir_url_open_meteo(lat: float, lon: float) -> str:
    """Misma consulta ECMWF que ya usaba el dashboard."""
    return (
        "https://api.open-meteo.com/v1/ecmwf?"
        f"latitude={lat}&longitude={lon}"
        "&hourly=temperature_2m,relative_humidity_2m,precipitation,rain,soil_moisture_0_to_10cm"
        "&current=temperature_2m,relative_humidity_2m,precipitation"
        "&timezone=auto"
    )


def extraer_open_meteo(lat: float, lon: float) -> ResultadoExtraccion:
    url = construir_url_open_meteo(lat, lon)
    try:
        resp = _get(requests.Session(), url)
        resp.raise_for_status()
        datos = resp.json()
        n = len(datos.get("hourly", {}).get("time", []))
        return ResultadoExtraccion("open_meteo", "Open-Meteo ECMWF", url, True, n, datos)
    except Exception as exc:
        return ResultadoExtraccion("open_meteo", "Open-Meteo ECMWF", url, False, error=str(exc))


def extraer_windy_point(lat: float, lon: float, api_key: str,
                        modelo: str = "gfs") -> ResultadoExtraccion:
    """Windy Point Forecast. Sin API key devuelve ok=False y el dashboard usa Open-Meteo."""
    url = "https://api.windy.com/api/point-forecast/v2"
    if not api_key:
        return ResultadoExtraccion("windy_point", "Windy Point Forecast", url, False,
                                   error="Sin API key de Windy")
    cuerpo = {
        "lat": lat, "lon": lon, "model": modelo,
        "parameters": ["temp", "precip", "rh"],
        "levels": ["surface"], "key": api_key,
    }
    try:
        resp = requests.post(url, json=cuerpo, timeout=TIMEOUT)
        resp.raise_for_status()
        datos = resp.json()
        return ResultadoExtraccion("windy_point", "Windy Point Forecast", url, True,
                                   len(datos.get("ts", [])), datos)
    except Exception as exc:
        return ResultadoExtraccion("windy_point", "Windy Point Forecast", url, False, error=str(exc))


# =============================================================================
# 5. GUARDADO EN CRUDO + BITÁCORA (ENTREGABLE FASE 1)
# =============================================================================

def guardar_crudo(resultado: ResultadoExtraccion, carpeta: Path = DIR_RAW) -> Optional[Path]:
    if not resultado.ok or resultado.datos is None:
        return None
    carpeta.mkdir(parents=True, exist_ok=True)
    sello = datetime.now().strftime("%Y%m%d_%H%M")
    ruta = carpeta / f"{resultado.nombre}_{sello}.json"
    ruta.write_text(json.dumps(resultado.datos, ensure_ascii=False, indent=2), encoding="utf-8")
    return ruta


def registrar_bitacora(resultados: Iterable[ResultadoExtraccion],
                       archivo: Path = BITACORA_CSV) -> Path:
    """Bitácora de fuentes exigida en el entregable de la Fase 1."""
    columnas = ["fecha_descarga", "dataset", "fuente", "url", "estado", "registros", "observacion"]
    existe = archivo.exists()
    with archivo.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columnas)
        if not existe:
            writer.writeheader()
        for r in resultados:
            writer.writerow({
                "fecha_descarga": r.descargado_en,
                "dataset": r.nombre,
                "fuente": r.fuente,
                "url": r.url,
                "estado": "OK" if r.ok else "ERROR",
                "registros": r.registros,
                "observacion": r.error,
            })
    return archivo


# =============================================================================
# 6. FUNCIÓN PRINCIPAL DE EXTRACCIÓN (la que consume el dashboard)
# =============================================================================

def extraer_todo(base_url: str = CASTEHR_BASE_URL,
                 token: str = "",
                 endpoints: Optional[Dict[str, Optional[str]]] = None,
                 lat: float = -3.2600, lon: float = -79.7360,
                 windy_api_key: str = "", windy_model: str = "gfs",
                 dias: int = 30,
                 autodescubrir: bool = True,
                 guardar: bool = False) -> Dict[str, ResultadoExtraccion]:
    """
    Extrae las tres fuentes del proyecto en una sola llamada.
    Devuelve un diccionario nombre -> ResultadoExtraccion.
    Nunca lanza excepción: si una fuente falla, queda marcada con ok=False.
    """
    cliente = ClienteCASTEHR(base_url=base_url, token=token, endpoints=endpoints)
    if autodescubrir and not all(cliente.endpoints.get(k) for k in ("estaciones", "mediciones")):
        try:
            cliente.descubrir()
        except Exception:
            pass

    hoy = datetime.now().date()
    resultados = {
        "estaciones": cliente.obtener_estaciones(),
        "mediciones": cliente.obtener_mediciones(
            desde=str(hoy - timedelta(days=dias)), hasta=str(hoy)),
        "open_meteo": extraer_open_meteo(lat, lon),
        "windy": extraer_windy_point(lat, lon, windy_api_key, windy_model),
    }

    if guardar:
        for r in resultados.values():
            guardar_crudo(r)
        registrar_bitacora(resultados.values())

    resultados["_endpoints"] = ResultadoExtraccion(  # type: ignore[assignment]
        "endpoints_detectados", "CASTEHR", base_url, True,
        registros=sum(1 for v in cliente.endpoints.values() if v),
        datos=cliente.endpoints)
    return resultados


# =============================================================================
# 7. CLI
# =============================================================================

def _cli():
    parser = argparse.ArgumentParser(description="Fase 1 - Extracción de datos climáticos")
    parser.add_argument("--base-url", default=CASTEHR_BASE_URL)
    parser.add_argument("--token", default="")
    parser.add_argument("--descubrir", action="store_true",
                        help="Solo busca las rutas de la API de CASTEHR y las imprime")
    parser.add_argument("--extraer", action="store_true",
                        help="Extrae las tres fuentes y guarda data/raw + bitácora")
    parser.add_argument("--lat", type=float, default=-3.2600)
    parser.add_argument("--lon", type=float, default=-79.7360)
    parser.add_argument("--dias", type=int, default=30)
    parser.add_argument("--windy-key", default="")
    args = parser.parse_args()

    if args.descubrir or not args.extraer:
        cliente = ClienteCASTEHR(base_url=args.base_url, token=args.token)
        print(f"Explorando {cliente.base_url} ...\n")
        encontrados = cliente.descubrir()
        exitosos = [l for l in cliente.log_descubrimiento if l["estado"] == 200 and l["registros"]]
        for l in exitosos:
            print(f"  [OK] {l['tipo']:<11} {l['ruta']:<38} {l['registros']} registros ({l['origen']})")
        if not exitosos:
            print("  No se encontró ninguna ruta JSON automáticamente.")
            print("  Abre el portal en Chrome -> F12 -> Network -> Fetch/XHR -> recarga,")
            print("  copia la URL que trae los datos y escríbela en ENDPOINTS_CONOCIDOS.")
        print(f"\nEndpoints resueltos: {json.dumps(encontrados, indent=2, ensure_ascii=False)}")
        (DIR_RAW / "descubrimiento_castehr.json").write_text(
            json.dumps({"endpoints": encontrados, "log": cliente.log_descubrimiento},
                       indent=2, ensure_ascii=False), encoding="utf-8")

    if args.extraer:
        print("\nExtrayendo fuentes...")
        resultados = extraer_todo(base_url=args.base_url, token=args.token,
                                  lat=args.lat, lon=args.lon, dias=args.dias,
                                  windy_api_key=args.windy_key, guardar=True)
        for nombre, r in resultados.items():
            if nombre.startswith("_"):
                continue
            estado = "OK  " if r.ok else "FALL"
            print(f"  [{estado}] {nombre:<12} {r.registros:>6} registros  {r.error}")
        print(f"\nCrudos en : {DIR_RAW}")
        print(f"Bitácora  : {BITACORA_CSV}")


if __name__ == "__main__":
    _cli()
