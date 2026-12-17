# Fase 0 · Diagnóstico y línea base (plantilla del informe, máx. 5 págs.)

Rellenar con datos reales tras reproducir el pipeline de la Fase 1. Nada de esto está medido todavía.

## 1. Línea base del pipeline de la Fase 1
| Métrica | Valor medido | Cómo medirlo |
|---|---|---|
| Registros extraídos por fuente (CASTEHR / Open-Meteo / Windy) | _pendiente_ | `bitacora_fuentes.csv` |
| Tiempo total de una corrida | _pendiente_ | cronometrar `extraer_todo()` |
| Archivos generados (CSV / GeoJSON / Shapefile) | _pendiente_ | contar `data/processed` |
| Endpoints de CASTEHR confirmados | 0 de 3 (`ENDPOINTS_CONOCIDOS` sigue en `None`) | `descubrimiento_castehr.json` |
| Tests automatizados | 0 | — |

## 2. Perfilado de los 13 CSV históricos INAMHI (faltan los archivos)
| Métrica | Valor |
|---|---|
| Filas y estaciones por archivo | _pendiente_ |
| % de celdas con `-999` por variable y por año | _pendiente_ |
| Estaciones con lat/lon fuera de Ecuador | _pendiente_ |
| Códigos de estación duplicados o inconsistentes | _pendiente_ |
| Cobertura temporal por estación | _pendiente_ |

## 3. Preguntas de la presentación a responder en el informe
1. ¿Cómo demostrar estadísticamente que dos columnas de coordenadas están intercambiadas?
   (pista: contrastar cada columna con el rango plausible de Ecuador y medir qué fracción cae dentro antes y después de intercambiar).
2. ¿Qué hace que un entorno sea reproducible en cualquier máquina? (`requirements.txt` fijado, `.env.example`, Docker.)
3. ¿Qué métricas de línea base demuestran la mejora al final? (las de las tablas 1 y 2.)

# Backlog priorizado (criterios de aceptación)
| # | Historia | Criterio de aceptación | Fase |
|---|---|---|---|
| 1 | Entorno reproducible | `pip install -r requirements.txt` y `docker compose up -d` funcionan en otra máquina | 0 |
| 2 | Línea base | Tabla 1 llena con valores medidos | 0 |
| 3 | Perfilar histórico | Tabla 2 llena para los 13 CSV | 0 |
| 4 | Fijar endpoints CASTEHR | los 3 endpoints en configuración; 0 descubrimientos en la corrida | 0 |
| 5 | Interfaz de extractor | una fuente nueva no modifica `base.py` (salvo fuentes no HTTP o mensuales: se añadió una vez el gancho `obtener` y `meses_completos`) | 1 |
| 6 | NASA POWER incremental | segunda corrida el mismo día no hace peticiones | 1 |
| 7 | ONI | archivo guardado solo si cambió | 1 |
| 8 | CHIRPS regional | precipitación mensual por estación de la región sur en raw | 1 |
| 9 | ERA5 | serie por estación en raw con integridad verificada | 1 |
| 10 | Histórico a formato largo | `-999` → nulo + bandera; lat/lon corregidas con bbox | 2 |
| 11 | Validación declarativa | tipos, rangos y unicidad en cada corrida; informe de calidad | 2 |
| 12 | Comparación entre fuentes | correlación, sesgo y RMSE por estación | 2 |
| 13 | SPI formal 1/3/6/12 | coincide con una implementación de referencia | 3 |
| 14 | Modelo PostGIS | cargar dos veces el mismo intervalo no duplica filas | 4 |
| 15 | Automatización | punto de entrada único + ejecución diaria + pruebas sin red | 5 |
