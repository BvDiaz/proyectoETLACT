"""ONI (Oceanic Niño Index), serie mensual de NOAA CPC. Es un archivo único de texto."""
from __future__ import annotations

from typing import Iterable, Optional

from .base import ErrorExtraccion, Extractor, Intervalo, Peticion, Resultado

URL = "https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt"
TEMPORADAS = {"DJF", "JFM", "FMA", "MAM", "AMJ", "MJJ", "JJA", "JAS", "ASO", "SON", "OND", "NDJ"}


def parsear_oni(contenido: bytes) -> list[dict]:
    """Líneas 'SEAS YR TOTAL ANOM'. Falla si alguna línea de datos no cumple el formato."""
    filas = []
    for n, linea in enumerate(contenido.decode("utf-8").splitlines(), 1):
        partes = linea.split()
        if not partes or partes[0] == "SEAS":
            continue
        try:
            temporada, anio, total, anom = partes
            if temporada not in TEMPORADAS:
                raise ValueError(f"temporada desconocida {temporada!r}")
            filas.append({"temporada": temporada, "anio": int(anio),
                          "total": float(total), "anom": float(anom)})
        except ValueError as err:
            raise ErrorExtraccion(f"línea {n} no válida: {linea!r} ({err})") from err
    return filas


class ONI(Extractor):
    """Instantánea completa en cada corrida; solo se guarda si cambió respecto a la anterior."""
    nombre = "oni"
    extension = "txt"

    def claves(self) -> Iterable[str]:
        return ["oni"]

    def solicitar(self, clave: str, intervalo: Intervalo) -> Peticion:
        return Peticion(URL)

    def validar(self, contenido: bytes) -> None:
        if len(parsear_oni(contenido)) < 100:
            raise ErrorExtraccion("ONI con menos de 100 filas: archivo incompleto")

    def contar_registros(self, contenido: bytes) -> int:
        return len(parsear_oni(contenido))

    def ejecutar(self, inicio=None, fin: Optional[object] = None) -> list[Resultado]:
        import hashlib
        hoy = Intervalo(self.hoy, self.hoy)
        pet = self.solicitar("oni", hoy)
        try:
            contenido = self.http.get(pet.url).content
        except ErrorExtraccion as err:
            self.bitacora.registrar(dataset="oni", fuente=self.nombre, url=pet.url, estado="ERROR",
                                    observacion=str(err), clave="oni")
            return [Resultado("oni", "ERROR", hoy, detalle=str(err))]
        if hashlib.sha256(contenido).hexdigest() == self.zona.ultimo_sha("oni"):
            self.bitacora.registrar(dataset="oni", fuente=self.nombre, url=pet.url,
                                    estado="SIN_CAMBIOS", clave="oni")
            return [Resultado("oni", "SIN_CAMBIOS", hoy)]
        return [self._guardar(contenido, hoy, pet)]

    def _guardar(self, contenido: bytes, tramo: Intervalo, pet: Peticion) -> Resultado:
        try:
            self.validar(contenido)
            n = self.contar_registros(contenido)
            e = self.zona.escribir("oni", tramo, contenido, self.extension, n)
        except (ErrorExtraccion, FileExistsError) as err:
            self.bitacora.registrar(dataset="oni", fuente=self.nombre, url=pet.url, estado="ERROR",
                                    observacion=str(err), clave="oni")
            return Resultado("oni", "ERROR", tramo, detalle=str(err))
        self.bitacora.registrar(dataset="oni", fuente=self.nombre, url=pet.url, estado="OK",
                                registros=n, clave="oni", inicio=tramo.inicio, fin=tramo.fin,
                                sha256=e.sha256, bytes=e.bytes, archivo=e.archivo)
        return Resultado("oni", "OK", tramo, registros=n)
