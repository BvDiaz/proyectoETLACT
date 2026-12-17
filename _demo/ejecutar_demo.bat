@echo off
title Demo Mirador Climatico - mapa de calor
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py) || (set PY=python)
if not exist ".venv\Scripts\python.exe" (
  echo Creando entorno de la demo, tarda unos minutos la primera vez...
  %PY% -m venv .venv
  .venv\Scripts\python.exe -m pip install --quiet streamlit pydeck plotly pandas numpy requests
)
echo Abriendo el dashboard en http://localhost:8765
.venv\Scripts\python.exe -m streamlit run mirador_climatico_ecuador.py --server.headless true --server.port 8765 --browser.gatherUsageStats false
pause
