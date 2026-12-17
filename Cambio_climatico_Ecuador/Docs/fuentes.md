# Documento de fuentes (entregable Fase 1 de la ruta)

Estado: **NASA POWER, CHIRPS, ERA5 y ONI tienen extractor** (pruebas sin red; ninguno se ha
corrido todavía contra internet desde el entorno de desarrollo). Lo marcado «verificar» no pude
confirmarlo y debe revisarse en la fuente oficial antes de citarlo.

| Fuente | Formato | Variables | Resolución | Licencia | Estado |
|---|---|---|---|---|---|
| NASA POWER (API diaria por punto) | JSON vía REST, `properties.parameter.<VAR>.<AAAAMMDD>` | PRECTOTCORR (mm/día), T2M, T2M_MAX, T2M_MIN (°C), RH2M (%), GWETTOP, GWETROOT (0–1) | diaria, desde 1981; malla global ~0,5° (verificar) | CC BY 4.0 según el `llms.txt` de POWER; piden citar al proyecto | extractor listo |
| ONI (NOAA CPC) | texto, 4 columnas `SEAS YR TOTAL ANOM` | anomalía de TSM Niño 3.4, media móvil de 3 meses | mensual, desde 1950 | datos públicos de NOAA (verificar términos) | extractor listo |
| CHIRPS v2.0 (vía ERDDAP de NOAA, `chirps20GlobalMonthlyP05`) | CSV por punto (OPeNDAP/griddap), variable `precip` | precipitación (mm/mes) | mensual, 0,05°, 1981–presente, cobertura ±50° | dominio público (CC0 en el catálogo de datos de EE. UU.); citar Funk et al. (2015) | extractor listo |
| ERA5 medias mensuales (Copernicus CDS, `reanalysis-era5-single-levels-monthly-means`) | NetCDF vía `cdsapi`; requiere cuenta, token y aceptar la licencia | `2m_temperature` (K → °C), `total_precipitation` (m/día → mm/mes) | mensual, 0,25°, desde 1940 | Licencia de Copernicus (verificar y citar el DOI del dataset: 10.24381/cds.f17050d7) | extractor listo |

## Notas técnicas
- **Valor de relleno:** POWER marca los datos faltantes con `-999`. La zona raw lo conserva
  tal cual; se convierte a nulo con bandera de calidad en la fase de limpieza (Fase 2 de la ruta).
- **Límites de uso:** máximo 20 parámetros por petición (hoy se piden 7). POWER advierte que
  pedir repetidamente el mismo punto puede llevar a un bloqueo y que basta una petición por
  celda de la malla: **antes de la corrida completa, agrupar estaciones que caen en la misma celda**.
- **Latencia:** `NasaPower.latencia_dias = 7` es una cifra conservadora mía; confirmar en el
  panel de disponibilidad de POWER.
- **Cita sugerida (POWER):** «These data were obtained from the NASA Langley Research Center
  POWER Project funded through the NASA Earth Science/Applied Science Program».
- **Estaciones:** `config/estaciones.csv` trae tres puntos de ejemplo con coordenadas
  aproximadas. Sustitúyelo por las estaciones reales del histórico INAMHI.

## CHIRPS y ERA5: lo que hay que saber
- **CHIRPS no es una API de puntos**: se usa el servidor ERDDAP de NOAA, que devuelve solo la
  celda más cercana a la estación (en el CSV vienen `latitude`/`longitude` de la celda, y se
  guardan en `lat_grilla`/`lon_grilla`). **Ese espejo se actualiza por tandas y puede ir atrasado**
  (cuando lo consulté, su último mes era febrero de 2025). El extractor pide `time[last]` y no
  pide más allá; si necesitas meses más recientes hay que bajar los archivos originales del
  Climate Hazards Center (`data.chc.ucsb.edu/products/CHIRPS-2.0/`).
- **ERA5 precipitación**: en las medias mensuales viene en **m de agua por día**; el total
  mensual es `tp · 1000 · días del mes` (documentación de ECMWF). `transformar.py` ya lo hace.
- **ERA5 acceso**: cuenta gratuita → token personal → `CDSAPI_KEY` en `.env` (o `~/.cdsapirc`) →
  aceptar la licencia del dataset en su página. Sin eso la primera petición falla y queda en la
  bitácora con el motivo.
- **Latencia ERA5**: los promedios mensuales salen hacia el día 6 del mes siguiente;
  `Era5.latencia_dias = 10`.

### Verificar en la primera corrida (no pude probarlo en vivo)
1. `python -m pipeline.cli extraer chirps` → ¿responde la consulta `time[last]` y llega el CSV?
2. `python -m pipeline.cli extraer era5 --inicio 2024-01-01` → ¿el CDS acepta `data_format` y
   `download_format: unarchived` y entrega un NetCDF (no un ZIP)? Si llega un ZIP, el extractor
   lo dice en el error: ajustar `download_format` o descomprimir.
3. En ERA5 reciente puede aparecer una dimensión `expver` (datos preliminares ERA5T); si pasa,
   ajustar `era5_a_largo` para elegir la versión.
