# Fase 2 · base de la Fase 0 y 1

Agregado al repositorio de la Fase 1 sin tocar `Proceso ETL/` ni `Dasboard/`.

```bash
python -m venv .venv && .venv\Scripts\activate        # Windows
pip install -r requirements.txt
copy .env.example .env                                # y edita las claves
docker compose up -d                                  # PostgreSQL + PostGIS
python -m pytest --cov=pipeline                       # pruebas, sin red
python -m pipeline.cli extraer oni
python -m pipeline.cli extraer nasa_power --inicio 1981-01-01
python -m pipeline.cli verificar nasa_power           # SHA-256 de la zona raw
```

- `pipeline/extractores/base.py`: interfaz común, reintentos, raw inmutable, manifiesto, bitácora ampliada.
- `pipeline/extractores/{nasa_power,oni}.py`: una fuente = un archivo.
- `docs/`: documento de fuentes, plantilla de diagnóstico y backlog.
- Extractores listos (con pruebas sin red): NASA POWER, CHIRPS, ERA5 y ONI.
- Esquema canónico largo (`pipeline/esquema.py`) y `python -m pipeline.cli transformar`, que une la
  zona raw y escribe `data/curado/observaciones_largo.csv` + `informe_calidad.md`.
- Pendiente aquí: las corridas reales contra internet (no pude probar la red desde mi entorno),
  las estaciones reales, el histórico INAMHI (13 CSV) y el SPI formal (Fase 3).
