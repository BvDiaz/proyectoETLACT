"""Interfaz común de extractores (Fase 1 de la ruta de trabajo).

Una fuente nueva solo implementa `claves`, `solicitar`, `validar` y `contar_registros`;
el cliente HTTP con reintentos, la zona raw inmutable, el manifiesto con SHA-256, la
extracción incremental y la bitácora ampliada viven aquí y no cambian al sumar fuentes.
"""
from __future__ import annotations

import csv
import hashlib
import json
import logging
import os
import stat
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Iterable, Iterator, Optional

import requests

log = logging.getLogger(__name__)


class ErrorExtraccion(Exception):
    """Fallo al pedir o validar datos de una fuente."""


# --------------------------------------------------------------------------- intervalos
@dataclass(frozen=True)
class Intervalo:
    inicio: date
    fin: date

    def __post_init__(self):
        if self.fin < self.inicio:
            raise ValueError(f"intervalo invertido: {self.inicio} > {self.fin}")

    def por_anio(self) -> Iterator["Intervalo"]:
        for anio in range(self.inicio.year, self.fin.year + 1):
            yield Intervalo(max(self.inicio, date(anio, 1, 1)), min(self.fin, date(anio, 12, 31)))


def meses_completos(intervalo: Intervalo) -> Optional[Intervalo]:
    """Recorta a meses enteros: del 1.º del primer mes completo al último día del último mes completo.

    Las fuentes mensuales publican un valor por mes; pedir medio mes duplicaría o perdería datos
    en la extracción incremental. Devuelve None si no cabe ningún mes entero.
    """
    ini = intervalo.inicio if intervalo.inicio.day == 1 else _primero_mes_siguiente(intervalo.inicio)
    fin = intervalo.fin
    if _primero_mes_siguiente(fin) - timedelta(days=1) != fin:  # fin no es último día de mes
        fin = fin.replace(day=1) - timedelta(days=1)
    return Intervalo(ini, fin) if fin >= ini else None


def _primero_mes_siguiente(d: date) -> date:
    return date(d.year + (d.month == 12), d.month % 12 + 1, 1)


@dataclass(frozen=True)
class Peticion:
    url: str
    params: dict = field(default_factory=dict)


# --------------------------------------------------------------------------- HTTP
class ClienteHTTP:
    """GET con reintentos exponenciales y pausa mínima entre llamadas (límite de uso)."""

    REINTENTABLES = {429, 500, 502, 503, 504}

    def __init__(self, session: Optional[requests.Session] = None, timeout: float = 60,
                 reintentos: int = 4, pausa_s: float = 1.0, espera_base_s: float = 2.0,
                 dormir: Callable[[float], None] = time.sleep,
                 reloj: Callable[[], float] = time.monotonic):
        self.session = session or requests.Session()
        self.session.headers.setdefault("User-Agent", "PipelineETL-Clima-Ecuador/2.0 (practicum UTPL)")
        self.timeout, self.reintentos = timeout, reintentos
        self.pausa_s, self.espera_base_s = pausa_s, espera_base_s
        self._dormir, self._reloj = dormir, reloj
        self._ultima: Optional[float] = None

    def _respetar_limite(self):
        if self._ultima is not None:
            falta = self.pausa_s - (self._reloj() - self._ultima)
            if falta > 0:
                self._dormir(falta)
        self._ultima = self._reloj()

    def get(self, url: str, params: Optional[dict] = None) -> requests.Response:
        ultimo_error = ""
        for intento in range(1, self.reintentos + 1):
            self._respetar_limite()
            try:
                r = self.session.get(url, params=params, timeout=self.timeout)
            except requests.RequestException as e:
                ultimo_error = f"{type(e).__name__}: {e}"
            else:
                if r.status_code == 200:
                    return r
                ultimo_error = f"HTTP {r.status_code}: {r.text[:200]}"
                if r.status_code not in self.REINTENTABLES:
                    raise ErrorExtraccion(ultimo_error)  # 4xx: reintentar no ayuda
            if intento < self.reintentos:
                self._dormir(self.espera_base_s * 2 ** (intento - 1))
        raise ErrorExtraccion(f"agotados {self.reintentos} intentos; último: {ultimo_error}")


# --------------------------------------------------------------------------- zona raw
@dataclass(frozen=True)
class EntradaManifiesto:
    fuente: str
    clave: str
    inicio: str
    fin: str
    archivo: str
    sha256: str
    bytes: int
    registros: int
    descargado_en: str


class ZonaRaw:
    """Archivos crudos que nunca se sobrescriben + manifiesto para verificar integridad."""

    def __init__(self, raiz: Path, fuente: str):
        self.dir = Path(raiz) / fuente
        self.dir.mkdir(parents=True, exist_ok=True)
        self.manifiesto = self.dir / "manifest.jsonl"
        self.fuente = fuente

    def escribir(self, clave: str, intervalo: Intervalo, contenido: bytes, extension: str,
                 registros: int) -> EntradaManifiesto:
        nombre = f"{clave}_{intervalo.inicio:%Y%m%d}_{intervalo.fin:%Y%m%d}.{extension}"
        ruta = self.dir / nombre
        with open(ruta, "xb") as f:  # 'x': falla si ya existe -> inmutable
            f.write(contenido)
        os.chmod(ruta, stat.S_IREAD | stat.S_IRGRP | stat.S_IROTH)
        entrada = EntradaManifiesto(
            fuente=self.fuente, clave=clave, inicio=intervalo.inicio.isoformat(),
            fin=intervalo.fin.isoformat(), archivo=nombre,
            sha256=hashlib.sha256(contenido).hexdigest(), bytes=len(contenido),
            registros=registros, descargado_en=datetime.now(timezone.utc).isoformat())
        with open(self.manifiesto, "a", encoding="utf-8") as m:
            m.write(json.dumps(entrada.__dict__, ensure_ascii=False) + "\n")
        return entrada

    def entradas(self) -> list[EntradaManifiesto]:
        if not self.manifiesto.exists():
            return []
        with open(self.manifiesto, encoding="utf-8") as m:
            return [EntradaManifiesto(**json.loads(l)) for l in m if l.strip()]

    def ultimo_fin(self, clave: str) -> Optional[date]:
        fines = [date.fromisoformat(e.fin) for e in self.entradas() if e.clave == clave]
        return max(fines) if fines else None

    def ultimo_sha(self, clave: str) -> Optional[str]:
        es = [e for e in self.entradas() if e.clave == clave]
        return es[-1].sha256 if es else None

    def verificar_integridad(self) -> list[str]:
        """Devuelve la lista de problemas (vacía = todo íntegro)."""
        problemas = []
        for e in self.entradas():
            ruta = self.dir / e.archivo
            if not ruta.exists():
                problemas.append(f"FALTA {e.archivo}")
            elif hashlib.sha256(ruta.read_bytes()).hexdigest() != e.sha256:
                problemas.append(f"ALTERADO {e.archivo}")
        return problemas


# --------------------------------------------------------------------------- bitácora
class Bitacora:
    """Bitácora de la Fase 1 (mismas 7 primeras columnas) ampliada con trazabilidad."""

    COLUMNAS = ["fecha_descarga", "dataset", "fuente", "url", "estado", "registros", "observacion",
                "clave", "inicio", "fin", "sha256", "bytes", "archivo", "duracion_s"]

    def __init__(self, archivo: Path):
        self.archivo = Path(archivo)
        self.archivo.parent.mkdir(parents=True, exist_ok=True)

    def registrar(self, **campos):
        nuevo = not self.archivo.exists()
        fila = {c: "" for c in self.COLUMNAS}
        fila.update({"fecha_descarga": datetime.now(timezone.utc).isoformat(), **campos})
        with open(self.archivo, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=self.COLUMNAS)
            if nuevo:
                w.writeheader()
            w.writerow(fila)


# --------------------------------------------------------------------------- extractor
@dataclass(frozen=True)
class Resultado:
    clave: str
    estado: str  # OK | AL_DIA | SIN_CAMBIOS | ERROR
    intervalo: Optional[Intervalo] = None
    registros: int = 0
    detalle: str = ""


class Extractor(ABC):
    nombre: str = ""            # nombre de la fuente (carpeta en raw)
    extension: str = "json"
    latencia_dias: int = 0      # la fuente publica con retraso: no pedir los últimos N días

    def __init__(self, zona: ZonaRaw, bitacora: Bitacora, http: ClienteHTTP,
                 hoy: Optional[date] = None):
        self.zona, self.bitacora, self.http = zona, bitacora, http
        self.hoy = hoy or date.today()

    # --- lo que cada fuente implementa
    @abstractmethod
    def claves(self) -> Iterable[str]: ...

    @abstractmethod
    def solicitar(self, clave: str, intervalo: Intervalo) -> Peticion: ...

    @abstractmethod
    def validar(self, contenido: bytes) -> None:
        """Lanza ErrorExtraccion si el contenido no es el esperado."""

    @abstractmethod
    def contar_registros(self, contenido: bytes) -> int: ...

    def trocear(self, intervalo: Intervalo) -> Iterator[Intervalo]:
        yield from intervalo.por_anio()

    def obtener(self, pet: Peticion) -> bytes:
        """Descarga el contenido. Por defecto un GET; una fuente con otro protocolo lo sustituye."""
        return self.http.get(pet.url, pet.params).content

    # --- lo que comparten todas
    def fecha_limite(self) -> date:
        return self.hoy - timedelta(days=self.latencia_dias)

    def ejecutar(self, inicio: date, fin: Optional[date] = None) -> list[Resultado]:
        fin = min(fin or self.fecha_limite(), self.fecha_limite())
        resultados: list[Resultado] = []
        for clave in self.claves():
            ultimo = self.zona.ultimo_fin(clave)
            desde = max(inicio, ultimo + timedelta(days=1)) if ultimo else inicio
            if desde > fin:
                resultados.append(Resultado(clave, "AL_DIA"))
                continue
            for tramo in self.trocear(Intervalo(desde, fin)):
                r = self._extraer_tramo(clave, tramo)
                resultados.append(r)
                if r.estado == "ERROR":
                    break  # no saltar tramos: dejaría un hueco que el incremental no vería
        return resultados

    def _extraer_tramo(self, clave: str, tramo: Intervalo) -> Resultado:
        t0 = time.monotonic()
        pet = self.solicitar(clave, tramo)
        try:
            contenido = self.obtener(pet)
            self.validar(contenido)
            n = self.contar_registros(contenido)
            e = self.zona.escribir(clave, tramo, contenido, self.extension, n)
        except (ErrorExtraccion, FileExistsError) as err:
            self.bitacora.registrar(dataset=f"{self.nombre}:{clave}", fuente=self.nombre, url=pet.url,
                                    estado="ERROR", observacion=str(err), clave=clave,
                                    inicio=tramo.inicio, fin=tramo.fin,
                                    duracion_s=round(time.monotonic() - t0, 2))
            log.warning("%s %s %s: %s", self.nombre, clave, tramo, err)
            return Resultado(clave, "ERROR", tramo, detalle=str(err))
        self.bitacora.registrar(dataset=f"{self.nombre}:{clave}", fuente=self.nombre, url=pet.url,
                                estado="OK", registros=n, clave=clave, inicio=tramo.inicio,
                                fin=tramo.fin, sha256=e.sha256, bytes=e.bytes, archivo=e.archivo,
                                duracion_s=round(time.monotonic() - t0, 2))
        return Resultado(clave, "OK", tramo, registros=n)
