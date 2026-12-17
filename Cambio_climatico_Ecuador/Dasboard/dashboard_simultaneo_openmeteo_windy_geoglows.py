import streamlit as st
import json
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
from datetime import date
import sys


def dataframe_to_csv_bytes(df):
    """Convierte un DataFrame en bytes CSV con codificación compatible con Excel."""
    return df.to_csv(index=False).encode("utf-8-sig")


def json_to_bytes(data):
    """Convierte diccionarios/listas en JSON descargable."""
    return json.dumps(data, ensure_ascii=False, indent=2, default=str).encode("utf-8")


def json_to_flat_dataframe(data, dataset_name="root"):
    """
    Convierte un JSON anidado en una tabla plana.

    Funciona con diccionarios, listas de diccionarios, listas simples y
    estructuras mixtas. Mantiene campos escalares como metadatos y crea
    una columna `dataset` para identificar de qué bloque del JSON salió
    cada fila.
    """
    rows = []

    def is_scalar(value):
        return not isinstance(value, (dict, list))

    def walk(obj, path, context=None):
        context = context or {}

        if isinstance(obj, dict):
            scalar_values = {k: v for k, v in obj.items() if is_scalar(v)}
            nested_values = {k: v for k, v in obj.items() if not is_scalar(v)}
            new_context = {**context, **scalar_values}

            if not nested_values:
                rows.append({"dataset": path, **new_context})
            else:
                for key, value in nested_values.items():
                    walk(value, f"{path}.{key}", new_context)

        elif isinstance(obj, list):
            if not obj:
                rows.append({"dataset": path, **context, "sin_datos": True})
                return

            for idx, item in enumerate(obj):
                item_context = {**context, "indice": idx}
                if isinstance(item, (dict, list)):
                    walk(item, path, item_context)
                else:
                    rows.append({"dataset": path, **item_context, "valor": item})

        else:
            rows.append({"dataset": path, **context, "valor": obj})

    walk(data, dataset_name)
    df = pd.DataFrame(rows)

    if df.empty:
        return pd.DataFrame([{"dataset": dataset_name, "sin_datos": True}])

    # Ordena columnas principales al inicio para facilitar lectura en Excel.
    columnas_inicio = [c for c in ["dataset", "fuente", "fecha", "base_url", "indice"] if c in df.columns]
    columnas_restantes = [c for c in df.columns if c not in columnas_inicio]
    return df[columnas_inicio + columnas_restantes]


def json_to_csv_bytes(data, dataset_name="root"):
    """Convierte JSON anidado en CSV descargable."""
    df = json_to_flat_dataframe(data, dataset_name=dataset_name)
    return dataframe_to_csv_bytes(df)


def params_tuple(params=None):
    """Hace que los parámetros sean cacheables por Streamlit."""
    return tuple(sorted((params or {}).items()))


@st.cache_data(ttl=300, show_spinner=False)
def fetch_json_cached(url, params=()):
    """Consulta JSON desde una API externa y lo guarda 5 minutos en caché."""
    response = requests.get(url, params=dict(params), timeout=20)
    response.raise_for_status()
    return response.json()


@st.cache_data(ttl=300, show_spinner=False)
def fetch_binary_cached(url, params=()):
    """Consulta archivos CSV/GeoTIFF/binarios y los guarda 5 minutos en caché."""
    response = requests.get(url, params=dict(params), timeout=30)
    response.raise_for_status()
    return response.content


def build_open_meteo_url(latitud, longitud):
    """Construye la consulta de Open-Meteo según la ubicación activa."""
    return (
        "https://api.open-meteo.com/v1/forecast?"
        f"latitude={latitud}&longitude={longitud}"
        "&current=temperature_2m,relative_humidity_2m,precipitation,rain"
        "&hourly=temperature_2m,precipitation,rain,soil_moisture_0_to_10cm,soil_temperature_0cm"
        "&past_days=7&forecast_days=1"
    )


@st.cache_data(ttl=60, show_spinner=False)
def fetch_open_meteo_cached(latitud, longitud, refresh_key=0):
    """Consulta Open-Meteo. Cambios en ubicación o refresh_key actualizan los datos."""
    url = build_open_meteo_url(latitud, longitud)
    response = requests.get(url, timeout=12)
    response.raise_for_status()
    return response.json()


def safe_fetch_json(url, params=None):
    """Consulta JSON sin detener el dashboard si el endpoint falla."""
    try:
        response = requests.get(url, params=params or {}, timeout=20)
        response.raise_for_status()
        return response.json()
    except Exception as exc:
        return {"error": str(exc), "url": url, "params": params or {}}


@st.cache_data(ttl=300, show_spinner=False)
def fetch_geoglows_package_cached(base_url, fecha_str, comid, refresh_key=0):
    """
    Consulta GEOGLOWS en paralelo lógico para que el tablero tenga datos nacionales
    disponibles mientras Open-Meteo y Windy se actualizan por coordenadas.

    Nota: la mayoría de endpoints públicos GEOGLOWS son nacionales o por COMID,
    no por latitud/longitud. Por eso cambian con fecha/COMID, no con coordenadas.
    """
    base_url = base_url.rstrip("/")
    paquete = {
        "fuente": "INAMHI / GEOGLOWS Ecuador",
        "base_url": base_url,
        "fecha": fecha_str,
        "comid": comid,
        "alertas": {},
        "hotspots": {},
        "capas": {
            "precipitacion_diaria": f"{base_url}/daily-precipitation",
            "dias_sin_precipitacion": f"{base_url}/days-without-precipitation",
            "precipitacion_3_dias": f"{base_url}/3days-precipitation",
            "humedad_suelo": f"{base_url}/soil-moisture",
        },
        "comid_csv": {},
    }

    for nombre, endpoint in {
        "inundacion": "geoglows-flood-warnings",
        "caudal": "geoglows-streamflow-warnings",
        "nivel_agua": "geoglows-waterlevel-warnings",
    }.items():
        paquete["alertas"][nombre] = safe_fetch_json(
            f"{base_url}/{endpoint}",
            params={"date": fecha_str},
        )

    for nombre, endpoint in {
        "firms_24h": "firms-data-24",
        "goes_hotspots": "goes-hotspots",
    }.items():
        paquete["hotspots"][nombre] = safe_fetch_json(f"{base_url}/{endpoint}")

    if comid:
        paquete["comid_csv"] = {
            "forecast_csv_url": f"{base_url}/get-forecast-csv?comid={comid}&date={fecha_str}",
            "historical_csv_url": f"{base_url}/get-historical-simulation-csv?comid={comid}",
        }

    return paquete


def count_json_records(obj):
    """Cuenta registros aproximados en listas JSON anidadas para métricas rápidas."""
    if isinstance(obj, list):
        return len(obj)
    if isinstance(obj, dict):
        if "error" in obj:
            return None
        total = 0
        found_list = False
        for value in obj.values():
            if isinstance(value, list):
                total += len(value)
                found_list = True
            elif isinstance(value, dict):
                nested = count_json_records(value)
                if nested is not None:
                    total += nested
                    found_list = True
        return total if found_list else 0
    return 0


def geoglows_metric_value(paquete, grupo, clave):
    """Devuelve texto corto para mostrar estado de GEOGLOWS."""
    data = paquete.get(grupo, {}).get(clave, {})
    if isinstance(data, dict) and "error" in data:
        return "Error"
    total = count_json_records(data)
    if total is None:
        return "Error"
    return str(total)


def render_fuentes_estado(latitud, longitud, geoglows_paquete=None):
    """Muestra un resumen visual de las tres fuentes trabajando al mismo tiempo."""
    st.markdown("#### 🔄 Fuentes sincronizadas")
    f1, f2, f3 = st.columns(3)
    with f1:
        st.success("Open-Meteo activo")
        st.caption(f"Datos por coordenada: {latitud:.4f}, {longitud:.4f}")
    with f2:
        st.success("Windy activo")
        st.caption("Mapas centrados en la misma ubicación")
    with f3:
        if geoglows_paquete:
            st.success("GEOGLOWS activo")
            st.caption("Datos nacionales/por COMID actualizados con fecha/COMID")
        else:
            st.info("GEOGLOWS desactivado")
            st.caption("Actívalo en la barra lateral")


def render_windy_iframe_map(latitud, longitud, overlay, height=430, zoom=7, product=None, level="surface"):
    """Muestra un mapa Windy embebido para una capa específica.

    Se usa Windy para todos los mapas del módulo climático:
    - temp: temperatura
    - rain: precipitación prevista
    - radar: lluvia/radar reciente
    - rh: humedad relativa, usada como apoyo visual para sequía
    """
    if product is None:
        product = "radar" if overlay == "radar" else "ecmwf"

    windy_iframe = f"""
    <iframe
    src="https://embed.windy.com/embed.html?type=map&location=coordinates&metricRain=mm&metricTemp=%C2%B0C&metricWind=km%2Fh&zoom={zoom}&overlay={overlay}&product={product}&level={level}&lat={latitud}&lon={longitud}"
    width="100%" height="{height}" frameborder="0">
    </iframe>
    """
    st.components.v1.html(windy_iframe, height=height + 15)


def render_rainviewer_map(latitud, longitud, height=430, zoom=7):
    """Muestra radar de lluvia RainViewer sobre Leaflet."""
    map_id = "map_rainviewer_lluvias"
    html = f"""
    <div id="{map_id}" style="height: {height}px; width: 100%; border-radius: 10px;"></div>

    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>

    <script>
    var map = L.map('{map_id}').setView([{latitud}, {longitud}], {zoom});

    L.tileLayer('https://tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
        maxZoom: 18,
        attribution: 'OpenStreetMap'
    }}).addTo(map);

    L.marker([{latitud}, {longitud}]).addTo(map)
      .bindPopup('Punto de monitoreo');

    fetch('https://api.rainviewer.com/public/weather-maps.json')
      .then(response => response.json())
      .then(data => {{
          var frames = data.radar && data.radar.past ? data.radar.past : [];
          if (frames.length > 0) {{
              var lastFrame = frames[frames.length - 1];
              var radarUrl = data.host + lastFrame.path + '/256/{{z}}/{{x}}/{{y}}/2/1_1.png';

              L.tileLayer(radarUrl, {{
                  opacity: 0.65,
                  attribution: 'RainViewer'
              }}).addTo(map);
          }}
      }});
    </script>
    """
    st.components.v1.html(html, height=height + 20)


def render_custom_sequia_map(latitud, longitud, nivel_sequia, suelo_promedio, dias_secos, height=430, zoom=8):
    """Muestra mapa local de riesgo de sequía calculado desde datos del dashboard."""
    colores = {
        "Alto": "#e74c3c",
        "Medio": "#f39c12",
        "Bajo": "#2ecc71",
    }
    color = colores.get(nivel_sequia, "#3498db")
    map_id = "map_sequia_local"

    html = f"""
    <div id="{map_id}" style="height: {height}px; width: 100%; border-radius: 10px;"></div>

    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>

    <script>
    var map = L.map('{map_id}').setView([{latitud}, {longitud}], {zoom});

    L.tileLayer('https://tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
        maxZoom: 18,
        attribution: 'OpenStreetMap'
    }}).addTo(map);

    var circle = L.circle([{latitud}, {longitud}], {{
        color: '{color}',
        fillColor: '{color}',
        fillOpacity: 0.35,
        radius: 18000
    }}).addTo(map);

    circle.bindPopup(
        '<b>Riesgo de sequía: {nivel_sequia}</b><br>' +
        'Humedad del suelo: {suelo_promedio:.3f} m³/m³<br>' +
        'Días secos estimados: {dias_secos}'
    );

    L.marker([{latitud}, {longitud}]).addTo(map)
      .bindPopup('Punto de monitoreo climático');
    </script>
    """
    st.components.v1.html(html, height=height + 20)


def mostrar_tabla_datos(df, columnas, titulo="Datos usados en la vista"):
    """Muestra las últimas 24 filas relevantes para que el mapa tenga respaldo numérico."""
    with st.expander(titulo):
        st.dataframe(
            df[columnas].tail(24),
            use_container_width=True,
            hide_index=True,
        )


# ==========================================
# 1. CONFIGURACIÓN INICIAL Y RUTAS
# ==========================================
BASE_DIR = Path(__file__).resolve().parent
sys.path.append(str(BASE_DIR))

st.set_page_config(
    page_title="Dashboard Meteorológico Integrado", 
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("📊 Sistema de Información Hidrometeorológica")
st.markdown("Plataforma integrada para el análisis de datos históricos y monitoreo predictivo en tiempo real enfocado en la escasez de datos climáticos de la región sur de Ecuador.")
st.markdown("---")

# ==========================================
# 2. CONTROL DE NAVEGACIÓN (BARRA LATERAL)
# ==========================================
st.sidebar.title("Navegación Principal")

# Variable clave para alternar entre las vistas
modo_dashboard = st.sidebar.radio(
    "Selecciona el módulo operativo:",
    ["Tiempo Real (Open-Meteo + Windy + GEOGLOWS)", "Histórico (Archivos Locales/Cargados)"]
)

st.sidebar.markdown("---")

# ==========================================
# MÓDULO 1: TIEMPO REAL (Open-Meteo + Windy)
# ==========================================
if modo_dashboard == "Tiempo Real (Open-Meteo + Windy + GEOGLOWS)":
    st.sidebar.subheader("📍 Configuración Geográfica")
    # Coordenadas por defecto (Región Sur)
    latitud = st.sidebar.number_input("Latitud de monitoreo", value=-3.2600, format="%.4f")
    longitud = st.sidebar.number_input("Longitud de monitoreo", value=-79.7360, format="%.4f")
    
    # Selector de capa fuera del fragmento para evitar recargas innecesarias
    capa = st.sidebar.selectbox(
        "Capa Satelital (Windy):",
        ["rain", "temp", "wind", "clouds"],
        index=0
    )

    st.sidebar.markdown("---")
    st.sidebar.subheader("🇪🇨 INAMHI / GEOGLOWS")
    activar_geoglows = st.sidebar.checkbox(
        "Activar descargas GEOGLOWS Ecuador",
        value=True
    )
    geoglows_base_url = st.sidebar.text_input(
        "Base URL GEOGLOWS",
        value="https://inamhi.geoglows.org/api/geoglows"
    ).rstrip("/")
    fecha_geoglows = st.sidebar.date_input(
        "Fecha para alertas GEOGLOWS",
        value=date.today()
    )
    comid_geoglows = st.sidebar.text_input(
        "COMID río/estación GEOGLOWS (opcional)",
        value=""
    ).strip()

    st.sidebar.markdown("---")
    st.sidebar.subheader("⚡ Sincronización")
    intervalo_actualizacion = st.sidebar.slider(
        "Actualizar automáticamente cada",
        min_value=30,
        max_value=300,
        value=60,
        step=30,
        help="Cuando cambias latitud/longitud, Streamlit actualiza todo inmediatamente. Este intervalo solo refresca datos en segundo plano."
    )

    if "refresh_key" not in st.session_state:
        st.session_state.refresh_key = 0

    if st.sidebar.button("🔄 Actualizar ahora", use_container_width=True):
        st.session_state.refresh_key += 1
        st.cache_data.clear()
        st.rerun()

    url_api = build_open_meteo_url(latitud, longitud)

    # =========================================================
    # FRAGMENTO DE ALTA VELOCIDAD (Aísla la latencia de la API)
    # =========================================================
    @st.fragment(run_every=f"{intervalo_actualizacion}s") # Se auto-actualiza según la barra lateral
    def renderizar_modulo_tiempo_real(latitud, longitud, capa, geoglows_base_url, fecha_geoglows, comid_geoglows, activar_geoglows, refresh_key):
        with st.spinner("Actualizando Open-Meteo, Windy y GEOGLOWS..."):
            try:
                datos = fetch_open_meteo_cached(latitud, longitud, refresh_key)
            except Exception as e:
                st.error(f"Fallo consultando Open-Meteo para la ubicación seleccionada: {e}")
                return

            geoglows_paquete = None
            if activar_geoglows:
                try:
                    geoglows_paquete = fetch_geoglows_package_cached(
                        geoglows_base_url,
                        str(fecha_geoglows),
                        comid_geoglows,
                        refresh_key,
                    )
                except Exception as e:
                    geoglows_paquete = {"error": str(e)}

        render_fuentes_estado(latitud, longitud, geoglows_paquete if activar_geoglows else None)
        st.caption(
            "Al cambiar latitud o longitud, se recalculan los gráficos Open-Meteo y se recentran todos los mapas Windy. "
            "GEOGLOWS se actualiza por fecha y COMID porque sus endpoints públicos son nacionales o por tramo hidrológico."
        )

        # Procesamiento inmediato de DataFrames
        temp_actual = datos["current"]["temperature_2m"]
        humedad_actual = datos["current"]["relative_humidity_2m"]
        lluvia_actual = datos["current"]["precipitation"]

        df_tr = pd.DataFrame({
            "Fecha": pd.to_datetime(datos["hourly"]["time"]),
            "Temperatura (°C)": datos["hourly"]["temperature_2m"],
            "Precipitación (mm)": datos["hourly"]["precipitation"],
            "Lluvia (mm)": datos["hourly"]["rain"],
            "Humedad del Suelo (m³/m³)": datos["hourly"]["soil_moisture_0_to_10cm"]
        })

        lluvia_total = df_tr["Precipitación (mm)"].sum()
        df_tr["Lluvia Acumulada"] = df_tr["Precipitación (mm)"].cumsum()
        dias_secos = round((df_tr["Precipitación (mm)"] == 0).sum() / 24, 1)
        suelo_promedio = df_tr["Humedad del Suelo (m³/m³)"].mean()

        # --- DISTRIBUCIÓN EN MATRIZ SIMÉTRICA (FILA 1) ---
        col_izq, col_der = st.columns([1.2, 1.3], gap="large")

        with col_izq:
            st.subheader("🌡️ Estado de la Estación Virtual")
            
            # Alertas compactas dentro de la misma columna
            if lluvia_actual > 15:
                st.error(f"🚨 **Inundación:** Lluvia extrema ({lluvia_actual} mm).")
            elif suelo_promedio < 0.18:
                st.warning(f"🍂 **Estrés Hídrico:** Suelo crítico ({suelo_promedio:.2f} m³/m³).")
            else:
                st.success("✅ **Condiciones Estables**")

            # Cuadrícula interna de KPIs
            kpi1, kpi2 = st.columns(2)
            with kpi1:
                st.metric("Temperatura", f"{temp_actual:.1f} °C")
                st.metric("Lluvia Horaria", f"{lluvia_actual:.2f} mm")
            with kpi2:
                st.metric("Humedad Aire", f"{humedad_actual:.1f} %")
                st.metric("Días Secos (7d)", f"{dias_secos}")

        with col_der:
            st.subheader("🗺️ Radar Satelital")
            # El mapa de Windy lee las coordenadas reactivamente
            windy_iframe = f"""
            <iframe
            src="https://embed.windy.com/embed.html?type=map&location=coordinates&metricRain=mm&metricTemp=%C2%B0C&metricWind=km%2Fh&zoom=8&overlay={capa}&product=ecmwf&level=surface&lat={latitud}&lon={longitud}"
            width="100%" height="240" frameborder="0">
            </iframe>
            """
            st.components.v1.html(windy_iframe, height=250)

        st.markdown("---")

        # --- DETALLE DE GRÁFICOS (FILA 2) ---
        # Se reemplaza la vista anterior de 3 pestañas por 4 variables claras:
        # Temperatura, Precipitación, Lluvias y Sequía.
        st.subheader("📊 Monitoreo visual: temperatura, precipitación, lluvias y sequía")
        st.caption(
            "Resumen visual de las variables principales para interpretar rápidamente "
            "calor, lluvia reciente y posible estrés hídrico."
        )

        # Cálculos adicionales para las tarjetas y gráficos
        temp_promedio = df_tr["Temperatura (°C)"].mean()
        temp_max = df_tr["Temperatura (°C)"].max()
        temp_min = df_tr["Temperatura (°C)"].min()

        precipitacion_total = df_tr["Precipitación (mm)"].sum()
        precipitacion_max = df_tr["Precipitación (mm)"].max()

        lluvia_total = df_tr["Lluvia (mm)"].sum()
        lluvia_max = df_tr["Lluvia (mm)"].max()
        horas_con_lluvia = int((df_tr["Lluvia (mm)"] > 0).sum())
        df_tr["Lluvia Acumulada"] = df_tr["Lluvia (mm)"].cumsum()

        suelo_min = df_tr["Humedad del Suelo (m³/m³)"].min()
        suelo_max = df_tr["Humedad del Suelo (m³/m³)"].max()

        # Diagnóstico simple de sequía para hacerlo entendible visualmente
        if suelo_promedio < 0.15 or dias_secos >= 5:
            nivel_sequia = "Alto"
            mensaje_sequia = "🍂 Riesgo alto: humedad del suelo baja o varios días sin lluvia."
        elif suelo_promedio < 0.25 or dias_secos >= 3:
            nivel_sequia = "Medio"
            mensaje_sequia = "⚠️ Riesgo medio: conviene vigilar la humedad del suelo y la lluvia acumulada."
        else:
            nivel_sequia = "Bajo"
            mensaje_sequia = "✅ Riesgo bajo: condiciones hídricas relativamente estables."

        # Tarjetas superiores: una tarjeta por variable
        card_temp, card_precip, card_lluvia, card_sequia = st.columns(4)

        with card_temp:
            st.markdown("#### 🌡️ Temperatura")
            st.metric("Actual", f"{temp_actual:.1f} °C")
            st.caption(f"Promedio: {temp_promedio:.1f} °C | Máx: {temp_max:.1f} °C")

        with card_precip:
            st.markdown("#### 🌧️ Precipitación")
            st.metric("Acumulada", f"{precipitacion_total:.2f} mm")
            st.caption(f"Pico horario: {precipitacion_max:.2f} mm")

        with card_lluvia:
            st.markdown("#### ☔ Lluvias")
            st.metric("Lluvia acumulada", f"{lluvia_total:.2f} mm")
            st.caption(f"Horas con lluvia: {horas_con_lluvia}")

        with card_sequia:
            st.markdown("#### 🍂 Sequía")
            st.metric("Riesgo", nivel_sequia)
            st.caption(f"Suelo prom.: {suelo_promedio:.3f} m³/m³ | Días secos: {dias_secos}")

        st.info(mensaje_sequia)

        if activar_geoglows and geoglows_paquete:
            st.markdown("#### 🇪🇨 Resumen GEOGLOWS Ecuador")
            g1, g2, g3, g4 = st.columns(4)
            with g1:
                st.metric("Alertas inundación", geoglows_metric_value(geoglows_paquete, "alertas", "inundacion"))
            with g2:
                st.metric("Alertas caudal", geoglows_metric_value(geoglows_paquete, "alertas", "caudal"))
            with g3:
                st.metric("Alertas nivel agua", geoglows_metric_value(geoglows_paquete, "alertas", "nivel_agua"))
            with g4:
                st.metric("Hotspots FIRMS 24h", geoglows_metric_value(geoglows_paquete, "hotspots", "firms_24h"))

        with st.expander("🗺️ Capas Windy usadas en cada variable", expanded=False):
            st.markdown(
                """
                - **Temperatura:** `temp`
                - **Precipitación:** `rain`
                - **Lluvias:** `radar`
                - **Sequía:** `rh` como mapa de humedad relativa; el diagnóstico se calcula con humedad del suelo y días secos.
                """
            )

        # Pestañas principales solicitadas
        tab_temp, tab_precip, tab_lluvia, tab_sequia = st.tabs(
            ["🌡️ Temperatura", "🌧️ Precipitación", "☔ Lluvias", "🍂 Sequía"]
        )

        with tab_temp:
            st.markdown("### 🌡️ Temperatura: mapa + datos")
            col_mapa, col_info = st.columns([2.2, 1], gap="large")

            with col_mapa:
                st.caption("Mapa Windy con capa de temperatura superficial.")
                render_windy_iframe_map(latitud, longitud, overlay="temp", height=420, zoom=8)

            with col_info:
                st.markdown("##### Datos visibles")
                st.metric("Temperatura actual", f"{temp_actual:.1f} °C")
                st.metric("Promedio 7 días + pronóstico", f"{temp_promedio:.1f} °C")
                st.metric("Máxima", f"{temp_max:.1f} °C")
                st.metric("Mínima", f"{temp_min:.1f} °C")
                if temp_max >= 30:
                    st.warning("Temperatura alta: posible estrés térmico.")
                else:
                    st.success("Temperatura sin señal crítica alta.")
                st.caption("Fuente simultánea: Open-Meteo calcula los datos; Windy muestra el mapa. GEOGLOWS no entrega temperatura directa por lat/lon en estos endpoints públicos.")

            fig_temp = px.line(
                df_tr,
                x="Fecha",
                y="Temperatura (°C)",
                markers=True,
                title="Evolución horaria de temperatura",
                height=330,
            )
            fig_temp.add_hline(
                y=temp_promedio,
                line_dash="dash",
                annotation_text="Promedio",
            )
            fig_temp.update_layout(
                margin=dict(l=20, r=20, t=50, b=20),
                yaxis_title="Temperatura (°C)",
                xaxis_title="Fecha",
            )
            st.plotly_chart(fig_temp, use_container_width=True)
            mostrar_tabla_datos(
                df_tr,
                ["Fecha", "Temperatura (°C)"],
                "Ver datos horarios de temperatura",
            )

        with tab_precip:
            st.markdown("### 🌧️ Precipitación: mapa + datos")
            col_mapa, col_info = st.columns([2.2, 1], gap="large")

            with col_mapa:
                st.caption("Mapa Windy con capa de precipitación prevista/acumulada según el modelo meteorológico.")
                render_windy_iframe_map(latitud, longitud, overlay="rain", height=420, zoom=8)

            with col_info:
                st.markdown("##### Datos visibles")
                st.metric("Precipitación acumulada", f"{precipitacion_total:.2f} mm")
                st.metric("Pico horario", f"{precipitacion_max:.2f} mm")
                st.metric("Lluvia horaria actual", f"{lluvia_actual:.2f} mm")
                if precipitacion_total <= 2:
                    st.warning("Precipitación muy baja: posible déficit hídrico.")
                elif precipitacion_total >= 50:
                    st.error("Precipitación alta: revisar riesgo de crecidas o inundaciones.")
                else:
                    st.success("Precipitación en rango intermedio.")

                if activar_geoglows and geoglows_paquete:
                    st.markdown("##### GEOGLOWS")
                    st.metric("Alertas de caudal", geoglows_metric_value(geoglows_paquete, "alertas", "caudal"))
                    st.link_button(
                        "Abrir capa precipitación diaria",
                        geoglows_paquete.get("capas", {}).get("precipitacion_diaria", f"{geoglows_base_url}/daily-precipitation"),
                        use_container_width=True,
                    )

            fig_precip = px.bar(
                df_tr,
                x="Fecha",
                y="Precipitación (mm)",
                title="Precipitación horaria",
                height=330,
            )
            fig_precip.update_layout(
                margin=dict(l=20, r=20, t=50, b=20),
                yaxis_title="Precipitación (mm)",
                xaxis_title="Fecha",
            )
            st.plotly_chart(fig_precip, use_container_width=True)
            mostrar_tabla_datos(
                df_tr,
                ["Fecha", "Precipitación (mm)"],
                "Ver datos horarios de precipitación",
            )

        with tab_lluvia:
            st.markdown("### ☔ Lluvias: mapa Windy + datos")
            col_mapa, col_info = st.columns([2.2, 1], gap="large")

            with col_mapa:
                st.caption("Mapa Windy con capa de radar/lluvia reciente. Mantiene la misma fuente visual de mapas del dashboard.")
                render_windy_iframe_map(
                    latitud,
                    longitud,
                    overlay="radar",
                    product="radar",
                    height=420,
                    zoom=8,
                )

            with col_info:
                st.markdown("##### Datos visibles")
                st.metric("Lluvia acumulada", f"{lluvia_total:.2f} mm")
                st.metric("Horas con lluvia", f"{horas_con_lluvia}")
                st.metric("Máxima horaria", f"{lluvia_max:.2f} mm")
                st.caption("La línea acumulada permite ver si la lluvia fue puntual o sostenida.")

                if activar_geoglows and geoglows_paquete:
                    st.markdown("##### GEOGLOWS")
                    st.metric("Alertas inundación", geoglows_metric_value(geoglows_paquete, "alertas", "inundacion"))
                    st.link_button(
                        "Abrir precipitación 3 días",
                        geoglows_paquete.get("capas", {}).get("precipitacion_3_dias", f"{geoglows_base_url}/3days-precipitation"),
                        use_container_width=True,
                    )

            fig_lluvia = go.Figure()
            fig_lluvia.add_trace(
                go.Bar(
                    x=df_tr["Fecha"],
                    y=df_tr["Lluvia (mm)"],
                    name="Lluvia horaria",
                )
            )
            fig_lluvia.add_trace(
                go.Scatter(
                    x=df_tr["Fecha"],
                    y=df_tr["Lluvia Acumulada"],
                    name="Lluvia acumulada",
                    mode="lines",
                    yaxis="y2",
                )
            )
            fig_lluvia.update_layout(
                title="Lluvia horaria y acumulada",
                height=330,
                yaxis=dict(title="Lluvia horaria (mm)"),
                yaxis2=dict(
                    title="Acumulado (mm)",
                    overlaying="y",
                    side="right",
                ),
                margin=dict(l=20, r=20, t=50, b=20),
            )
            st.plotly_chart(fig_lluvia, use_container_width=True)
            mostrar_tabla_datos(
                df_tr,
                ["Fecha", "Lluvia (mm)", "Lluvia Acumulada"],
                "Ver datos horarios de lluvia",
            )

        with tab_sequia:
            st.markdown("### 🍂 Sequía: mapa Windy + datos")
            col_mapa, col_info = st.columns([2.2, 1], gap="large")

            with col_mapa:
                st.caption(
                    "Mapa Windy con humedad relativa como apoyo visual. "
                    "El riesgo de sequía se calcula con humedad del suelo y días secos del punto monitoreado."
                )
                render_windy_iframe_map(
                    latitud,
                    longitud,
                    overlay="rh",
                    product="ecmwf",
                    height=420,
                    zoom=8,
                )

            with col_info:
                st.markdown("##### Datos visibles")
                st.metric("Riesgo", nivel_sequia)
                st.metric("Humedad promedio", f"{suelo_promedio:.3f} m³/m³")
                st.metric("Días secos", f"{dias_secos}")
                st.write(mensaje_sequia)

                if activar_geoglows:
                    st.markdown("##### Capas GEOGLOWS útiles")
                    st.metric("Hotspots FIRMS 24h", geoglows_metric_value(geoglows_paquete, "hotspots", "firms_24h"))
                    st.link_button(
                        "Abrir humedad del suelo",
                        geoglows_paquete.get("capas", {}).get("humedad_suelo", f"{geoglows_base_url}/soil-moisture"),
                        use_container_width=True,
                    )
                    st.link_button(
                        "Abrir días sin precipitación",
                        geoglows_paquete.get("capas", {}).get("dias_sin_precipitacion", f"{geoglows_base_url}/days-without-precipitation"),
                        use_container_width=True,
                    )

            col_gauge, col_linea = st.columns([1, 2], gap="large")

            with col_gauge:
                fig_gauge = go.Figure(
                    go.Indicator(
                        mode="gauge+number",
                        value=suelo_promedio,
                        title={"text": "Humedad del suelo", "font": {"size": 14}},
                        gauge={
                            "axis": {"range": [0, 0.5]},
                            "bar": {"color": "#34495e"},
                            "steps": [
                                {"range": [0, 0.15], "color": "#e74c3c"},
                                {"range": [0.15, 0.30], "color": "#f39c12"},
                                {"range": [0.30, 0.50], "color": "#2ecc71"},
                            ],
                        },
                    )
                )
                fig_gauge.update_layout(height=300, margin=dict(l=20, r=20, t=40, b=10))
                st.plotly_chart(fig_gauge, use_container_width=True)

            with col_linea:
                fig_sequia = px.line(
                    df_tr,
                    x="Fecha",
                    y="Humedad del Suelo (m³/m³)",
                    markers=True,
                    title="Tendencia de humedad del suelo",
                    height=300,
                )
                fig_sequia.add_hrect(
                    y0=0,
                    y1=0.15,
                    opacity=0.15,
                    annotation_text="Crítico",
                    line_width=0,
                )
                fig_sequia.add_hrect(
                    y0=0.15,
                    y1=0.30,
                    opacity=0.10,
                    annotation_text="Vigilancia",
                    line_width=0,
                )
                fig_sequia.update_layout(
                    margin=dict(l=20, r=20, t=50, b=20),
                    yaxis_title="Humedad del suelo (m³/m³)",
                    xaxis_title="Fecha",
                )
                st.plotly_chart(fig_sequia, use_container_width=True)

            mostrar_tabla_datos(
                df_tr,
                ["Fecha", "Humedad del Suelo (m³/m³)", "Precipitación (mm)"],
                "Ver datos horarios usados para sequía",
            )

        # ==========================================
        # DESCARGAS DE DATOS: OPEN-METEO + GEOGLOWS
        # ==========================================
        st.markdown("---")
        st.subheader("⬇️ Descarga de datos del dashboard")
        st.caption(
            "Puedes descargar los datos que alimentan las gráficas. "
            "Open-Meteo se descarga como CSV/JSON; GEOGLOWS se descarga como JSON, CSV o enlaces GeoTIFF según el producto."
        )

        col_descarga_1, col_descarga_2 = st.columns(2)

        with col_descarga_1:
            st.markdown("#### 🌍 Open-Meteo")
            st.download_button(
                label="Descargar variables Open-Meteo en CSV",
                data=dataframe_to_csv_bytes(df_tr),
                file_name=f"open_meteo_{latitud}_{longitud}.csv",
                mime="text/csv",
                use_container_width=True,
                key="download_openmeteo_csv",
            )
            st.download_button(
                label="Descargar respuesta Open-Meteo en JSON",
                data=json_to_bytes(datos),
                file_name=f"open_meteo_{latitud}_{longitud}.json",
                mime="application/json",
                use_container_width=True,
                key="download_openmeteo_json",
            )
            st.download_button(
                label="Convertir JSON Open-Meteo a CSV",
                data=json_to_csv_bytes(datos, dataset_name="open_meteo"),
                file_name=f"open_meteo_json_convertido_{latitud}_{longitud}.csv",
                mime="text/csv",
                use_container_width=True,
                key="download_openmeteo_json_to_csv",
            )

        with col_descarga_2:
            st.markdown("#### 🇪🇨 INAMHI / GEOGLOWS Ecuador")
            if not activar_geoglows:
                st.info("Activa GEOGLOWS Ecuador en la barra lateral para mostrar sus descargas.")
            else:
                fecha_str = str(fecha_geoglows)

                # Alertas GEOGLOWS: se agrupan en un solo JSON descargable
                endpoints_alertas = {
                    "inundacion_geoglows": "geoglows-flood-warnings",
                    "caudal_geoglows": "geoglows-streamflow-warnings",
                    "nivel_agua_geoglows": "geoglows-waterlevel-warnings",
                }
                paquete_alertas = {
                    "fuente": "INAMHI / GEOGLOWS",
                    "fecha": fecha_str,
                    "base_url": geoglows_base_url,
                    "alertas": {},
                }

                for nombre, endpoint in endpoints_alertas.items():
                    try:
                        paquete_alertas["alertas"][nombre] = fetch_json_cached(
                            f"{geoglows_base_url}/{endpoint}",
                            params_tuple({"date": fecha_str})
                        )
                    except Exception as exc:
                        paquete_alertas["alertas"][nombre] = {"error": str(exc)}

                st.download_button(
                    label="Descargar alertas GEOGLOWS en JSON",
                    data=json_to_bytes(paquete_alertas),
                    file_name=f"geoglows_alertas_{fecha_str}.json",
                    mime="application/json",
                    use_container_width=True,
                    key="download_geoglows_alertas_json",
                )
                st.download_button(
                    label="Convertir alertas GEOGLOWS JSON a CSV",
                    data=json_to_csv_bytes(paquete_alertas, dataset_name="geoglows_alertas"),
                    file_name=f"geoglows_alertas_{fecha_str}.csv",
                    mime="text/csv",
                    use_container_width=True,
                    key="download_geoglows_alertas_csv",
                )

                # Hotspots FIRMS/GOES: útil para incendios y sequía
                paquete_hotspots = {
                    "fuente": "INAMHI / GEOGLOWS",
                    "base_url": geoglows_base_url,
                    "hotspots": {},
                }
                for nombre, endpoint in {
                    "firms_24h": "firms-data-24",
                    "goes_hotspots": "goes-hotspots",
                }.items():
                    try:
                        paquete_hotspots["hotspots"][nombre] = fetch_json_cached(
                            f"{geoglows_base_url}/{endpoint}",
                            params_tuple()
                        )
                    except Exception as exc:
                        paquete_hotspots["hotspots"][nombre] = {"error": str(exc)}

                st.download_button(
                    label="Descargar hotspots GEOGLOWS en JSON",
                    data=json_to_bytes(paquete_hotspots),
                    file_name="geoglows_hotspots.json",
                    mime="application/json",
                    use_container_width=True,
                    key="download_geoglows_hotspots_json",
                )
                st.download_button(
                    label="Convertir hotspots GEOGLOWS JSON a CSV",
                    data=json_to_csv_bytes(paquete_hotspots, dataset_name="geoglows_hotspots"),
                    file_name="geoglows_hotspots.csv",
                    mime="text/csv",
                    use_container_width=True,
                    key="download_geoglows_hotspots_csv",
                )

        if activar_geoglows:
            st.markdown("#### 🌊 Descargas por COMID GEOGLOWS")
            if comid_geoglows:
                col_comid_1, col_comid_2 = st.columns(2)

                with col_comid_1:
                    try:
                        forecast_csv = fetch_binary_cached(
                            f"{geoglows_base_url}/get-forecast-csv",
                            params_tuple({"comid": comid_geoglows, "date": str(fecha_geoglows)})
                        )
                        st.download_button(
                            label="Descargar pronóstico GEOGLOWS CSV",
                            data=forecast_csv,
                            file_name=f"geoglows_forecast_{comid_geoglows}_{fecha_geoglows}.csv",
                            mime="text/csv",
                            use_container_width=True,
                            key="download_geoglows_forecast_csv",
                        )
                    except Exception as exc:
                        st.warning(f"No se pudo preparar el CSV de pronóstico para el COMID {comid_geoglows}: {exc}")

                with col_comid_2:
                    try:
                        historical_csv = fetch_binary_cached(
                            f"{geoglows_base_url}/get-historical-simulation-csv",
                            params_tuple({"comid": comid_geoglows})
                        )
                        st.download_button(
                            label="Descargar histórico GEOGLOWS CSV",
                            data=historical_csv,
                            file_name=f"geoglows_historico_{comid_geoglows}.csv",
                            mime="text/csv",
                            use_container_width=True,
                            key="download_geoglows_historical_csv",
                        )
                    except Exception as exc:
                        st.warning(f"No se pudo preparar el CSV histórico para el COMID {comid_geoglows}: {exc}")
            else:
                st.info("Ingresa un COMID en la barra lateral para descargar pronóstico e histórico de caudal GEOGLOWS.")

            with st.expander("🛰️ Enlaces de descarga de capas GeoTIFF GEOGLOWS"):
                st.caption(
                    "Estos productos suelen ser archivos raster GeoTIFF. "
                    "Se abren como enlace directo para evitar cargar archivos pesados en memoria."
                )
                capas_geotiff = {
                    "Precipitación diaria": "daily-precipitation",
                    "Días sin precipitación": "days-without-precipitation",
                    "Precipitación acumulada 3 días": "3days-precipitation",
                    "Humedad del suelo": "soil-moisture",
                }
                for nombre_capa, endpoint in capas_geotiff.items():
                    st.link_button(
                        label=f"Descargar / abrir {nombre_capa}",
                        url=f"{geoglows_base_url}/{endpoint}",
                        use_container_width=True,
                    )

    # Invocación del fragmento
    renderizar_modulo_tiempo_real(latitud, longitud, capa, geoglows_base_url, fecha_geoglows, comid_geoglows, activar_geoglows, st.session_state.refresh_key)

# ==========================================
# MÓDULO 2: HISTÓRICO (Archivos y Pipeline)
# ==========================================
else:
    # Bloque try/except limpio para cargar tu pipeline personalizado
    try:
        from pipeline.ingestion import load_json, load_csv
        from pipeline.validation import validar_estaciones
        from pipeline.transformation import estaciones_to_dataframe, detectar_anomalias
        pipeline_disponible = True
    except Exception as e:
        pipeline_disponible = False
        st.error("Error cargando los módulos del pipeline: {e}")
        st.stop()

    st.sidebar.subheader("📂 Carga de Archivos Históricos")
    uploaded_json = st.sidebar.file_uploader("Subir JSON de estaciones", type=["json"])
    uploaded_csv = st.sidebar.file_uploader("Subir CSV de estaciones", type=["csv"])

    df = None

    # Lógica de Ingesta
    if uploaded_json:
        estaciones = load_json(uploaded_json)
        if estaciones and validar_estaciones(estaciones):
            df = estaciones_to_dataframe(estaciones)
    elif uploaded_csv:
        df = load_csv(uploaded_csv)
    else:
        archivo_json = BASE_DIR / "estaciones_consolidadas.json"
        if not archivo_json.exists():
            st.info(f"💡 El archivo histórico '{archivo_json.name}' no se encuentra en el directorio actual. Sube un archivo en la barra lateral.")
        else:
            with open(archivo_json, "r", encoding="utf-8") as f:
                estaciones = json.load(f)
            if validar_estaciones(estaciones):
                df = estaciones_to_dataframe(estaciones)
            else:
                st.error("La estructura del JSON consolidado local no es válida.")

    # Procesamiento si existen datos
    if df is not None:
        st.sidebar.subheader("🔍 Filtros de Información")
        anio = st.sidebar.multiselect("Filtrar por Año", sorted(df["anio"].unique()))
        est = st.sidebar.multiselect("Filtrar por Estación", df["estacion"].unique())

        df_f = df[
            df["anio"].isin(anio if anio else df["anio"]) &
            df["estacion"].isin(est if est else df["estacion"])
        ]

        st.subheader("⬇️ Descarga de datos históricos filtrados")
        st.download_button(
            label="Descargar histórico filtrado en CSV",
            data=dataframe_to_csv_bytes(df_f),
            file_name="historico_filtrado_dashboard.csv",
            mime="text/csv",
            use_container_width=True,
            key="download_historico_filtrado_csv",
        )
        st.markdown("---")

        st.subheader("📊 Indicadores Consolidados (Histórico)")
        col_kpi1, col_kpi2 = st.columns(2)
        with col_kpi1:
            st.metric("Total de Estaciones Registradas", df_f["codigo"].nunique())
        with col_kpi2:
            st.metric("SPI Promedio Evaluado", round(df_f["spi"].mean(), 2))
            
        st.markdown("---")

        st.subheader("📈 Tendencia Histórica del Índice Estandarizado de Precipitación (SPI)") 
        fig_spi = px.line(df_f, x="anio", y="spi", color="estacion", title="Evolución Histórica SPI")
        st.plotly_chart(fig_spi, width="stretch") 

        st.markdown("---")
        
        st.subheader("⚠️ Diagnóstico de Anomalías en Estaciones")
        if not df_f.empty:
            anomalias = detectar_anomalias(df_f)
            st.dataframe(anomalias, use_container_width=True) # use_container_width=True sigue siendo válido para st.dataframe
            st.download_button(
                label="Descargar anomalías en CSV",
                data=dataframe_to_csv_bytes(anomalias),
                file_name="anomalias_estaciones.csv",
                mime="text/csv",
                use_container_width=True,
                key="download_anomalias_csv",
            )
        else:
            st.warning("No hay datos disponibles para los filtros seleccionados.")