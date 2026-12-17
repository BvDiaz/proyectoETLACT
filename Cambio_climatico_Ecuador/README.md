# Cambio_climatico_Ecuador
Proyecto Prácticum 2.2 proceso ETL para la extracción de datos de cambio climático en la región ecuatoriana.
# 🌦️ Pipeline ETL Multi-Fuente y Monitoreo Climático
## Región Sur del Ecuador

## 📖 Descripción

El acceso a información meteorológica confiable y actualizada constituye un insumo fundamental para la agricultura, la gestión de riesgos, la planificación territorial y la investigación científica.

Este proyecto implementa un **Pipeline ETL (Extract, Transform, Load)** para integrar información climática histórica y datos meteorológicos en tiempo real provenientes de múltiples fuentes.

El sistema combina:

- 📊 Dataset histórico de índices **SPI** y **STI** del **INAMHI**
- 🌐 Portal institucional **CASTEHR**
- ☁️ API **Open-Meteo**
- 🌪️ API **Windy**
- 🌧️ RainViewer
- 🌊 GEOGLOWS

Toda la información es procesada, validada y presentada mediante un **dashboard interactivo desarrollado en Streamlit**, permitiendo el análisis histórico y el monitoreo climático en tiempo real de la región sur del Ecuador.

---

# 🎯 Objetivos

## Objetivo General

Diseñar e implementar un proceso automatizado de extracción, limpieza, transformación y visualización de datos climáticos históricos y en tiempo real para apoyar el análisis del fenómeno ENOS y la gestión de riesgos climáticos en la región sur del Ecuador.

## Objetivos Específicos

- Construir un pipeline ETL en Python para integrar múltiples fuentes meteorológicas.
- Limpiar, validar y transformar los datos en un esquema tabular consistente.
- Calcular indicadores climáticos estandarizados (SPI y STI).
- Complementar el análisis histórico con monitoreo meteorológico en tiempo real.
- Consolidar toda la información en un único dashboard interactivo.

---

# ❗ Problemática

Los datos climáticos presentan diversos desafíos que dificultan su análisis:

- Archivos CSV históricos distribuidos en múltiples periodos.
- Diferencias en nombres de columnas y formatos.
- Valores faltantes representados mediante códigos centinela (`-999`).
- Posibles inconsistencias en coordenadas geográficas.
- Diferencias de estructura entre CASTEHR y las APIs externas.
- Necesidad de distinguir datos faltantes de anomalías climáticas reales.

Por ello fue necesario implementar un proceso de limpieza, normalización y validación antes de realizar cualquier análisis conjunto.

---

# 📂 Fuentes de Datos

## Dataset Histórico

- INAMHI
  - Índices SPI
  - Índices STI
  - 618 estaciones meteorológicas
  - Periodo 2021–2026

## Datos en Tiempo Real

- CASTEHR
- Open-Meteo API
- Windy API
- RainViewer
- GEOGLOWS

## Fuentes Complementarias

- MAATE
- NASA POWER
- Copernicus Climate Data Store (ERA5)
- Global Forest Watch

---

# 🏗️ Arquitectura

```text
          +------------------------------+
          |    CASTEHR / Open-Meteo      |
          |        Windy API             |
          +--------------+---------------+
                         |
                         ▼
              Extracción y Bitácora
                         |
                         ▼
             Limpieza y Validación
                         |
                         ▼
     Transformación y Georreferenciación
                         |
                         ▼
      Cálculo de SPI / STI e Indicadores
                         |
                         ▼
    Exportación CSV • GeoJSON • Shapefile
                         |
                         ▼
      Dashboard Streamlit (Consumo Final)
```

---

# 📁 Estructura del Proyecto

```text
proyecto/
│
├── etl/
│   ├── extraccion.py
│   ├── transformacion.py
│
├── dashboard/
│   └── mirador_climatico_ecuador.py
│
├── data/
│   ├── raw/
│   ├── processed/
│
├── outputs/
│   ├── csv/
│   ├── geojson/
│   ├── shapefile/
│
├── requirements.txt
└── README.md
```

---

# ⚙️ Pipeline ETL

## 1. Extracción

Obtención automática de información desde:

- Portal CASTEHR
- Open-Meteo
- Windy

Además, se genera una bitácora del proceso y se almacenan los datos crudos.

---

## 2. Limpieza y Validación

El pipeline realiza automáticamente:

- Eliminación de registros inválidos.
- Conversión del valor centinela `-999` a `NULL`.
- Normalización de nombres de columnas.
- Validación de tipos de datos.
- Homologación de unidades.
- Verificación de coordenadas geográficas.

---

## 3. Transformación

Durante esta etapa se realizan:

- Corrección automática de coordenadas.
- Georreferenciación.
- Cálculo de indicadores climáticos.
- Integración de múltiples fuentes.

---

## 4. Exportación

Los resultados se generan en distintos formatos:

- CSV
- GeoJSON
- Shapefile

Listos para análisis en:

- QGIS
- ArcGIS
- Python
- Power BI

---

# 📊 Modelo de Datos

Los indicadores principales del proyecto son:

## SPI

Índice Estandarizado de Precipitación.

Permite detectar:

- Sequías
- Exceso de lluvia
- Anomalías hidrológicas

---

## STI

Índice Estandarizado de Temperatura.

Permite evaluar:

- Temperaturas extremas
- Olas de calor
- Cambios respecto al comportamiento histórico

---

# 🔍 Calidad de los Datos

Durante el procesamiento se identificaron los siguientes hallazgos:

### Valores Centinela

Los registros correspondientes a:

- 2021
- Primeros cortes de 2026

utilizan el valor:

```text
-999
```

El pipeline lo transforma automáticamente a valores nulos (`NULL`).

---

### Coordenadas Geográficas

Se detectó un intercambio entre:

- Latitud
- Longitud

El pipeline corrige automáticamente este problema verificando los límites geográficos correspondientes al Ecuador.

---

# 🖥️ Dashboard

La aplicación **Mirador Climático Ecuador** fue desarrollada con **Streamlit** y cuenta con dos módulos principales.

## 🌎 Tiempo Real

Consulta información en vivo desde:

- Open-Meteo
- Windy
- RainViewer
- GEOGLOWS

Incluye:

- Condiciones actuales
- Pronóstico horario
- Pronóstico diario
- Mapas interactivos
- Radar de lluvia
- Estado hidrológico
- Semáforo de riesgo de sequía

---

## 📈 Histórico

Carga el dataset consolidado del INAMHI.

Permite:

- KPIs
- Series temporales
- Análisis por estación
- Detección de valores atípicos
- Exportación de datos filtrados

---

# 🚀 Tecnologías Utilizadas

- Python
- Pandas
- GeoPandas
- Requests
- Streamlit
- Plotly
- Folium
- Open-Meteo API
- Windy API
- RainViewer
- GEOGLOWS

---

# 📌 Resultados

El proyecto permite:

- Integrar múltiples fuentes meteorológicas.
- Automatizar procesos ETL.
- Corregir inconsistencias en los datos.
- Generar productos geoespaciales.
- Visualizar información histórica y en tiempo real.
- Facilitar la toma de decisiones mediante un dashboard interactivo.

---

# ✅ Conclusiones

- El pipeline ETL opera de forma robusta sobre CASTEHR, Open-Meteo y Windy.
- La limpieza automática mejora significativamente la calidad de los datos.
- La validación geográfica corrige inconsistencias detectadas en las estaciones.
- El dashboard unifica el análisis histórico y el monitoreo meteorológico en tiempo real dentro de una sola plataforma.

---

# 🔮 Trabajo Futuro

- Integrar completamente el dataset histórico con el pipeline ETL en vivo.
- Aplicar la conversión de `-999` a valores nulos desde el origen de los datos.
- Corregir las coordenadas geográficas directamente en los archivos históricos.
- Incorporar pruebas unitarias y de integración para garantizar la calidad continua del pipeline.
- Integrar datos de NASA POWER y Copernicus ERA5 para complementar periodos con información faltante.

---

