import streamlit as st
import json
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import sys
from datetime import date
from urllib.parse import urlencode

# ==========================================
# 1. CONFIGURACIÓN INICIAL Y RUTAS
# ==========================================
BASE_DIR = Path(__file__).resolve().parent
sys.path.append(str(BASE_DIR))

DEFAULT_INAMHI_API_BASE = "https://inamhi.geoglows.org/api"

st.set_page_config(
    page_title="Dashboard Meteorológico Integrado",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("📊 Sistema de Información Hidrometeorológica")
st.markdown(
    "Plataforma integrada para el análisis de datos históricos, monitoreo predictivo "
    "y alertas hidrometeorológicas en tiempo real para la región sur de Ecuador."
)
st.markdown("---")

# ==========================================
# 2. UTILIDADES PARA APIS EXTERNAS
# ==========================================
def construir_url(base_url, path, params=None):
    """Construye URLs seguras para endpoints REST."""
    url = f"{base_url.rstrip('/')}/{path.lstrip('/')}"
    if params:
        url = f"{url}?{urlencode(params)}"
    return url


@st.cache_data(ttl=300, show_spinner=False)
def consultar_json(base_url, path, params=None, timeout=20):
    """Consulta un endpoint JSON y guarda caché por 5 minutos."""
    url = construir_url(base_url, path, params)
    response = requests.get(
        url,
        timeout=timeout,
        headers={"User-Agent": "Streamlit-INAMHI-GEOGLOWS-Dashboard/1.0"},
    )
    response.raise_for_status()
    return response.json()


@st.cache_data(ttl=300, show_spinner=False)
def consultar_texto(base_url, path, params=None, timeout=20):
    """Consulta endpoints que devuelven HTML, CSV u otro texto."""
    url = construir_url(base_url, path, params)
    response = requests.get(
        url,
        timeout=timeout,
        headers={"User-Agent": "Streamlit-INAMHI-GEOGLOWS-Dashboard/1.0"},
    )
    response.raise_for_status()
    return response.text


def payload_a_dataframe(payload):
    """Convierte respuestas JSON comunes, incluyendo GeoJSON, en DataFrame."""
    if payload is None:
        return pd.DataFrame()

    # GeoJSON FeatureCollection
    if isinstance(payload, dict) and isinstance(payload.get("features"), list):
        filas = []
        for feature in payload.get("features", []):
            propiedades = feature.get("properties", {}) or {}
            geometria = feature.get("geometry", {}) or {}
            fila = dict(propiedades)
            fila["geometry_type"] = geometria.get("type")

            coords = geometria.get("coordinates")
            if isinstance(coords, (list, tuple)):
                if geometria.get("type") == "Point" and len(coords) >= 2:
                    fila["lon"] = coords[0]
                    fila["lat"] = coords[1]
                else:
                    fila["coordinates"] = json.dumps(coords)[:500]
            filas.append(fila)
        return pd.json_normalize(filas)

    # JSON con listas internas frecuentes
    if isinstance(payload, dict):
        for key in ["data", "alerts", "results", "forecasts", "items", "records"]:
            if isinstance(payload.get(key), list):
                return pd.json_normalize(payload[key])

        # Diccionario plano o anidado
        try:
            return pd.json_normalize(payload)
        except Exception:
            return pd.DataFrame([payload])

    if isinstance(payload, list):
        return pd.json_normalize(payload)

    return pd.DataFrame({"valor": [payload]})


def contar_registros(payload):
    return len(payload_a_dataframe(payload))


def buscar_columna(df, candidatos):
    """Encuentra columnas por nombre aproximado."""
    if df.empty:
        return None
    mapa = {str(col).lower().strip(): col for col in df.columns}
    for candidato in candidatos:
        c = candidato.lower().strip()
        if c in mapa:
            return mapa[c]
    for col_lower, col_real in mapa.items():
        if any(candidato.lower() in col_lower for candidato in candidatos):
            return col_real
    return None


def mapa_puntos(df, titulo="Mapa de puntos detectados"):
    """Grafica puntos si la respuesta de la API trae latitud y longitud."""
    if df.empty:
        st.info("La API respondió sin registros para graficar.")
        return

    lat_col = buscar_columna(df, ["lat", "latitude", "latitud", "y"])
    lon_col = buscar_columna(df, ["lon", "lng", "long", "longitude", "longitud", "x"])

    if not lat_col or not lon_col:
        st.dataframe(df.head(200), use_container_width=True)
        st.caption("No se encontraron columnas de latitud/longitud; se muestra la tabla cruda.")
        return

    df_mapa = df.copy()
    df_mapa[lat_col] = pd.to_numeric(df_mapa[lat_col], errors="coerce")
    df_mapa[lon_col] = pd.to_numeric(df_mapa[lon_col], errors="coerce")
    df_mapa = df_mapa.dropna(subset=[lat_col, lon_col])

    if df_mapa.empty:
        st.dataframe(df.head(200), use_container_width=True)
        st.caption("Las columnas geográficas existen, pero no contienen coordenadas válidas.")
        return

    hover_cols = [col for col in df_mapa.columns[:8] if col not in [lat_col, lon_col]]
    fig = px.scatter_mapbox(
        df_mapa,
        lat=lat_col,
        lon=lon_col,
        hover_data=hover_cols,
        zoom=5,
        height=430,
        title=titulo,
    )
    fig.update_layout(mapbox_style="open-street-map", margin=dict(l=0, r=0, t=40, b=0))
    st.plotly_chart(fig, use_container_width=True)


# ==========================================
# 3. CONTROL DE NAVEGACIÓN (BARRA LATERAL)
# ==========================================
st.sidebar.title("Navegación Principal")

modo_dashboard = st.sidebar.radio(
    "Selecciona el módulo operativo:",
    ["Tiempo Real (Open-Meteo, Windy & INAMHI/GEOGLOWS)", "Histórico (Archivos Locales/Cargados)"],
)

st.sidebar.markdown("---")

# ==========================================
# MÓDULO 1: TIEMPO REAL
# ==========================================
if modo_dashboard == "Tiempo Real (Open-Meteo, Windy & INAMHI/GEOGLOWS)":
    st.sidebar.subheader("📍 Configuración Geográfica")
    latitud = st.sidebar.number_input("Latitud de monitoreo", value=-3.2600, format="%.4f")
    longitud = st.sidebar.number_input("Longitud de monitoreo", value=-79.7360, format="%.4f")

    capa = st.sidebar.selectbox(
        "Capa Satelital (Windy):",
        ["rain", "temp", "wind", "clouds"],
        index=0,
    )

    st.sidebar.markdown("---")
    st.sidebar.subheader("🇪🇨 INAMHI / GEOGLOWS")
    activar_inamhi = st.sidebar.toggle("Activar API INAMHI/GEOGLOWS", value=True)
    inamhi_api_base = st.sidebar.text_input("Base URL API", value=DEFAULT_INAMHI_API_BASE)
    fecha_alertas = st.sidebar.date_input("Fecha para alertas", value=date.today())
    comid = st.sidebar.text_input("COMID río/estación GEOGLOWS (opcional)", value="")

    url_api_open_meteo = (
        f"https://api.open-meteo.com/v1/forecast?"
        f"latitude={latitud}&longitude={longitud}"
        f"&current=temperature_2m,relative_humidity_2m,precipitation,rain"
        f"&hourly=temperature_2m,precipitation,rain,soil_moisture_0_to_10cm,soil_temperature_0cm"
        f"&past_days=7&forecast_days=1"
    )

    @st.fragment(run_every=60)
    def renderizar_modulo_tiempo_real(url):
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            datos = response.json()
        except Exception as e:
            st.error(f"Fallo consultando Open-Meteo: {e}")
            return

        temp_actual = datos["current"].get("temperature_2m")
        humedad_actual = datos["current"].get("relative_humidity_2m")
        lluvia_actual = datos["current"].get("precipitation", 0)

        df_tr = pd.DataFrame(
            {
                "Fecha": pd.to_datetime(datos["hourly"]["time"]),
                "Temperatura (°C)": datos["hourly"].get("temperature_2m"),
                "Precipitación (mm)": datos["hourly"].get("precipitation"),
                "Lluvia (mm)": datos["hourly"].get("rain"),
                "Humedad del Suelo (m³/m³)": datos["hourly"].get("soil_moisture_0_to_10cm"),
            }
        )

        df_tr["Precipitación (mm)"] = pd.to_numeric(df_tr["Precipitación (mm)"], errors="coerce").fillna(0)
        df_tr["Humedad del Suelo (m³/m³)"] = pd.to_numeric(
            df_tr["Humedad del Suelo (m³/m³)"], errors="coerce"
        )

        lluvia_total = df_tr["Precipitación (mm)"].sum()
        df_tr["Lluvia Acumulada"] = df_tr["Precipitación (mm)"].cumsum()
        dias_secos = round((df_tr["Precipitación (mm)"] == 0).sum() / 24, 1)
        suelo_promedio = df_tr["Humedad del Suelo (m³/m³)"].mean()

        col_izq, col_der = st.columns([1.2, 1.3], gap="large")

        with col_izq:
            st.subheader("🌡️ Estado de la Estación Virtual")

            if lluvia_actual and lluvia_actual > 15:
                st.error(f"🚨 **Inundación:** Lluvia extrema ({lluvia_actual} mm).")
            elif pd.notna(suelo_promedio) and suelo_promedio < 0.18:
                st.warning(f"🍂 **Estrés Hídrico:** Suelo crítico ({suelo_promedio:.2f} m³/m³).")
            else:
                st.success("✅ **Condiciones Estables**")

            kpi1, kpi2 = st.columns(2)
            with kpi1:
                st.metric("Temperatura", f"{temp_actual:.1f} °C" if temp_actual is not None else "N/D")
                st.metric("Lluvia Horaria", f"{lluvia_actual:.2f} mm" if lluvia_actual is not None else "N/D")
            with kpi2:
                st.metric("Humedad Aire", f"{humedad_actual:.1f} %" if humedad_actual is not None else "N/D")
                st.metric("Días Secos (7d)", f"{dias_secos}")

            st.metric("Precipitación acumulada 7d + forecast", f"{lluvia_total:.2f} mm")

        with col_der:
            st.subheader("🗺️ Radar Satelital")
            windy_iframe = f"""
            <iframe
            src="https://embed.windy.com/embed.html?type=map&location=coordinates&metricRain=mm&metricTemp=%C2%B0C&metricWind=km%2Fh&zoom=8&overlay={capa}&product=ecmwf&level=surface&lat={latitud}&lon={longitud}"
            width="100%" height="240" frameborder="0">
            </iframe>
            """
            st.components.v1.html(windy_iframe, height=250)

        st.markdown("---")
        st.subheader("📈 Análisis de Tendencias Hidrológicas Cortas")
        tab1, tab2, tab3 = st.tabs(["🌧️ Lluvias", "☔ Curva Acumulada", "🍂 Monitor de Sequía"])

        with tab1:
            fig_lluvia = px.bar(df_tr, x="Fecha", y="Precipitación (mm)", height=300)
            fig_lluvia.update_layout(margin=dict(l=20, r=20, t=20, b=20))
            st.plotly_chart(fig_lluvia, use_container_width=True)

        with tab2:
            fig_acum = px.area(df_tr, x="Fecha", y="Lluvia Acumulada", height=300)
            fig_acum.update_layout(margin=dict(l=20, r=20, t=20, b=20))
            st.plotly_chart(fig_acum, use_container_width=True)

        with tab3:
            col_g1, col_g2 = st.columns(2)
            with col_g1:
                fig_gauge = go.Figure(
                    go.Indicator(
                        mode="gauge+number",
                        value=0 if pd.isna(suelo_promedio) else suelo_promedio,
                        title={"text": "Humedad de Suelo Actual", "font": {"size": 14}},
                        gauge={
                            "axis": {"range": [0, 0.5]},
                            "steps": [
                                {"range": [0, 0.15], "color": "#e74c3c"},
                                {"range": [0.15, 0.30], "color": "#f39c12"},
                                {"range": [0.30, 0.50], "color": "#2ecc71"},
                            ],
                        },
                    )
                )
                fig_gauge.update_layout(height=280, margin=dict(l=30, r=30, t=40, b=10))
                st.plotly_chart(fig_gauge, use_container_width=True)
            with col_g2:
                fig_sequia = px.line(df_tr, x="Fecha", y="Humedad del Suelo (m³/m³)", height=280)
                fig_sequia.update_layout(margin=dict(l=20, r=20, t=40, b=20))
                st.plotly_chart(fig_sequia, use_container_width=True)

    @st.fragment(run_every=300)
    def renderizar_modulo_inamhi(base_url, fecha, comid_usuario):
        st.markdown("---")
        st.subheader("🇪🇨 Monitoreo INAMHI / GEOGLOWS")
        st.caption(
            "Integración con endpoints públicos del portal INAMHI GEOGLOWS. "
            "Las consultas JSON se almacenan en caché por 5 minutos."
        )

        fecha_str = str(fecha)
        tab_alertas, tab_hotspots, tab_capas, tab_pronostico = st.tabs(
            ["🚨 Alertas", "🔥 Hotspots", "🛰️ Capas GeoTIFF", "🌊 Pronóstico por COMID"]
        )

        with tab_alertas:
            endpoints_alertas = [
                ("Inundación GEOGLOWS", "geoglows/geoglows-flood-warnings"),
                ("Caudal GEOGLOWS", "geoglows/geoglows-streamflow-warnings"),
                ("Nivel de agua GEOGLOWS", "geoglows/geoglows-waterlevel-warnings"),
                ("Nivel de agua nacional", "national-water-level-forecast/water-level-alerts"),
            ]

            cols = st.columns(4)
            tablas_alertas = []
            for idx, (nombre, path) in enumerate(endpoints_alertas):
                try:
                    payload = consultar_json(base_url, path, params={"date": fecha_str})
                    df_alerta = payload_a_dataframe(payload)
                    if not df_alerta.empty:
                        df_alerta.insert(0, "fuente", nombre)
                        tablas_alertas.append(df_alerta)
                    cols[idx].metric(nombre, contar_registros(payload))
                except Exception as e:
                    cols[idx].metric(nombre, "Error")
                    st.warning(f"No se pudo consultar {nombre}: {e}")

            if tablas_alertas:
                df_alertas = pd.concat(tablas_alertas, ignore_index=True)
                st.dataframe(df_alertas.head(500), use_container_width=True)
                with st.expander("Ver mapa de alertas si hay coordenadas"):
                    mapa_puntos(df_alertas, titulo="Alertas hidrológicas INAMHI/GEOGLOWS")
            else:
                st.info("No se encontraron alertas o los endpoints no respondieron para la fecha seleccionada.")

        with tab_hotspots:
            col_firms, col_goes = st.columns(2)
            df_firms = pd.DataFrame()
            df_goes = pd.DataFrame()

            with col_firms:
                st.markdown("#### FIRMS últimas 24h")
                try:
                    payload_firms = consultar_json(base_url, "geoglows/firms-data-24")
                    df_firms = payload_a_dataframe(payload_firms)
                    st.metric("Registros FIRMS", len(df_firms))
                    st.dataframe(df_firms.head(100), use_container_width=True)
                except Exception as e:
                    st.warning(f"No se pudo consultar FIRMS: {e}")

            with col_goes:
                st.markdown("#### GOES hotspots")
                try:
                    payload_goes = consultar_json(base_url, "geoglows/goes-hotspots")
                    df_goes = payload_a_dataframe(payload_goes)
                    st.metric("Registros GOES", len(df_goes))
                    st.dataframe(df_goes.head(100), use_container_width=True)
                except Exception as e:
                    st.warning(f"No se pudo consultar GOES: {e}")

            if not df_firms.empty or not df_goes.empty:
                df_hotspots = pd.concat(
                    [
                        df_firms.assign(fuente="FIRMS 24h") if not df_firms.empty else pd.DataFrame(),
                        df_goes.assign(fuente="GOES") if not df_goes.empty else pd.DataFrame(),
                    ],
                    ignore_index=True,
                )
                st.markdown("#### Mapa combinado de hotspots")
                mapa_puntos(df_hotspots, titulo="Hotspots detectados por INAMHI/GEOGLOWS")

        with tab_capas:
            st.markdown("Descarga directa de capas raster publicadas por el API.")
            capas = [
                ("Precipitación diaria", "geoglows/daily-precipitation"),
                ("Días sin precipitación", "geoglows/days-without-precipitation"),
                ("Precipitación acumulada 3 días", "geoglows/3days-precipitation"),
                ("Humedad del suelo", "geoglows/soil-moisture"),
            ]
            for nombre, path in capas:
                st.markdown(f"- [{nombre}]({construir_url(base_url, path)})")

            st.info(
                "Estas rutas suelen devolver archivos GeoTIFF. Para visualizarlos dentro del dashboard, "
                "puedes servirlos como capas raster o procesarlos con rasterio/rioxarray en un módulo aparte."
            )

        with tab_pronostico:
            comid_limpio = comid_usuario.strip()
            if not comid_limpio:
                st.info("Ingresa un COMID en la barra lateral para consultar pronóstico GEOGLOWS de un río o tramo específico.")
            else:
                params_plot = {"comid": comid_limpio, "date": fecha_str, "width": 950}
                try:
                    plot_payload = consultar_json(base_url, "geoglows/geoglows-data-plot", params=params_plot, timeout=30)
                    fig = go.Figure(plot_payload)
                    st.plotly_chart(fig, use_container_width=True)
                except Exception as e:
                    st.warning(f"No se pudo graficar el pronóstico para COMID {comid_limpio}: {e}")

                with st.expander("Tabla de probabilidad GEOGLOWS"):
                    try:
                        tabla_html = consultar_texto(
                            base_url,
                            "geoglows/geoglows-table",
                            params={"comid": comid_limpio, "date": fecha_str},
                            timeout=30,
                        )
                        st.components.v1.html(tabla_html, height=420, scrolling=True)
                    except Exception as e:
                        st.warning(f"No se pudo cargar la tabla de probabilidad: {e}")

                st.markdown("#### Descargas CSV")
                st.markdown(
                    f"- [Simulación histórica CSV]({construir_url(base_url, 'geoglows/get-historical-simulation-csv', {'comid': comid_limpio})})"
                )
                st.markdown(
                    f"- [Pronóstico ensemble CSV]({construir_url(base_url, 'geoglows/get-forecast-csv', {'comid': comid_limpio, 'date': fecha_str})})"
                )

    renderizar_modulo_tiempo_real(url_api_open_meteo)
    if activar_inamhi:
        renderizar_modulo_inamhi(inamhi_api_base, fecha_alertas, comid)

# ==========================================
# MÓDULO 2: HISTÓRICO (Archivos y Pipeline)
# ==========================================
else:
    try:
        from pipeline.ingestion import load_json, load_csv
        from pipeline.validation import validar_estaciones
        from pipeline.transformation import estaciones_to_dataframe, detectar_anomalias

        pipeline_disponible = True
    except Exception as e:
        pipeline_disponible = False
        st.error(f"Error cargando los módulos del pipeline: {e}")
        st.stop()

    st.sidebar.subheader("📂 Carga de Archivos Históricos")
    uploaded_json = st.sidebar.file_uploader("Subir JSON de estaciones", type=["json"])
    uploaded_csv = st.sidebar.file_uploader("Subir CSV de estaciones", type=["csv"])

    df = None

    if uploaded_json:
        estaciones = load_json(uploaded_json)
        if estaciones and validar_estaciones(estaciones):
            df = estaciones_to_dataframe(estaciones)
    elif uploaded_csv:
        df = load_csv(uploaded_csv)
    else:
        archivo_json = BASE_DIR / "estaciones_consolidadas.json"
        if not archivo_json.exists():
            st.info(
                f"💡 El archivo histórico '{archivo_json.name}' no se encuentra en el directorio actual. "
                "Sube un archivo en la barra lateral."
            )
        else:
            with open(archivo_json, "r", encoding="utf-8") as f:
                estaciones = json.load(f)
            if validar_estaciones(estaciones):
                df = estaciones_to_dataframe(estaciones)
            else:
                st.error("La estructura del JSON consolidado local no es válida.")

    if df is not None:
        st.sidebar.subheader("🔍 Filtros de Información")
        anio = st.sidebar.multiselect("Filtrar por Año", sorted(df["anio"].unique()))
        est = st.sidebar.multiselect("Filtrar por Estación", df["estacion"].unique())

        df_f = df[
            df["anio"].isin(anio if anio else df["anio"])
            & df["estacion"].isin(est if est else df["estacion"])
        ]

        st.subheader("📊 Indicadores Consolidados (Histórico)")
        col_kpi1, col_kpi2 = st.columns(2)
        with col_kpi1:
            st.metric("Total de Estaciones Registradas", df_f["codigo"].nunique())
        with col_kpi2:
            st.metric("SPI Promedio Evaluado", round(df_f["spi"].mean(), 2))

        st.markdown("---")

        st.subheader("📈 Tendencia Histórica del Índice Estandarizado de Precipitación (SPI)")
        fig_spi = px.line(df_f, x="anio", y="spi", color="estacion", title="Evolución Histórica SPI")
        st.plotly_chart(fig_spi, use_container_width=True)

        st.markdown("---")

        st.subheader("⚠️ Diagnóstico de Anomalías en Estaciones")
        if not df_f.empty:
            anomalias = detectar_anomalias(df_f)
            st.dataframe(anomalias, use_container_width=True)
        else:
            st.warning("No hay datos disponibles para los filtros seleccionados.")
