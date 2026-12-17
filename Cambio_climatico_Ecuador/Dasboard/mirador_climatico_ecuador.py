"""
MIRADOR CLIMÁTICO ECUADOR
=========================
Dashboard hidrometeorológico construido sobre las mismas fuentes del proyecto:

    · Open-Meteo  ......  https://api.open-meteo.com/v1/forecast  (punto y malla)
    · Windy       ......  https://embed.windy.com/embed.html      (capas ECMWF y radar)
    · RainViewer  ......  https://api.rainviewer.com/public/weather-maps.json
    · GEOGLOWS    ......  https://inamhi.geoglows.org/api/geoglows (INAMHI)
    · Pipeline local ...  pipeline.ingestion / validation / transformation

La organización es distinta a versiones anteriores: en lugar de repartir cuatro
mapas en cuatro pestañas, hay UN escenario de mapa a pantalla completa con un
selector de capas. Las cifras viven arriba, en una tira de lecturas, y el
análisis numérico queda debajo del mapa.

Ejecutar:  streamlit run mirador_climatico_ecuador.py
"""

import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st
import streamlit.components.v1 as components

try:
    import pydeck as pdk
except Exception:  # pydeck es opcional: sin él se usa un mapa básico
    pdk = None


BASE_DIR = Path(__file__).resolve().parent
sys.path.append(str(BASE_DIR))

st.set_page_config(
    page_title="Dahboard Climático Ecuador",
    page_icon="🛰️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ==========================================================================
# 1. IDENTIDAD VISUAL
# --------------------------------------------------------------------------
# Interfaz clara para leer cifras, escenario oscuro para que el mapa resalte.
# ==========================================================================

TINTA = "#0C1B26"
TINTA_SUAVE = "#1E3D52"
GRIS = "#61798A"
BORDE = "#D8E2E9"
PAPEL = "#FFFFFF"
FONDO = "#122A3B"
ESCENARIO = "#0A1826"
AZUL = "#2563A8"        # Color de marca y de acción
AZUL_CLARO = "#3A87C9"
NARANJA = "#F07A29"     # Acento: alertas y datos de atención
VERDE = "#2C9E6B"
AMBAR = "#DFA018"
ROJO = "#D24438"

TONOS = {"bajo": VERDE, "medio": AMBAR, "alto": ROJO, "info": AZUL, "neutro": GRIS}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Archivo:wght@500;600;700;800&family=Inter:wght@400;500;600&family=Roboto+Mono:wght@500;600&display=swap');

:root{
    --tinta:#0C1B26; --tinta-suave:#1E3D52; --gris:#61798A;
    --papel:#FFFFFF; --fondo:#EFF3F6; --borde:#D8E2E9; --borde-fuerte:#B7C9D6;
    --escenario:#0A1826; --escenario-2:#122B3D;
    --azul:#2563A8; --azul-claro:#3A87C9; --azul-tenue:#E3EEF8;
    --naranja:#F07A29; --verde:#2C9E6B; --ambar:#DFA018; --rojo:#D24438;
    --display:'Archivo','Segoe UI',sans-serif;
    --texto:'Inter','Segoe UI',sans-serif;
    --dato:'Roboto Mono',monospace;
    --r:14px; --r-g:20px;
    --sombra:0 1px 3px rgba(12,27,38,.06), 0 8px 24px rgba(12,27,38,.07);
    --sombra-alta:0 18px 44px rgba(12,27,38,.16);
    --t:.17s cubic-bezier(.4,0,.2,1);
}

*{accent-color:var(--azul);}

@keyframes mx-entrada{
    0%{opacity:0; transform:translateY(12px) scale(.985);}
    100%{opacity:1; transform:translateY(0) scale(1);}
}
[data-testid="stPlotlyChart"], [data-testid="stDeckGlJsonChart"], [data-testid="stIframe"]{
    animation:mx-entrada .48s cubic-bezier(.4,0,.2,1) both;
}

.stApp{
    background:linear-gradient(180deg,#F6F9FB 0%, var(--fondo) 100%) !important;
    color:var(--tinta);
    font-family:var(--texto);
}
.block-container{max-width:1560px !important; padding-top:.9rem !important; padding-bottom:3rem !important;}
h1,h2,h3,h4{font-family:var(--display) !important; color:var(--tinta) !important; letter-spacing:-.015em;}

/* ---------- Cabecera fija ---------- */
.mx-topbar{
    display:flex; align-items:center; justify-content:space-between; gap:16px; flex-wrap:wrap;
    padding:14px 22px; margin-bottom:16px;
    border-radius:var(--r-g); border:1px solid var(--borde);
    background:linear-gradient(120deg, var(--escenario) 0%, #143349 62%, #1A4763 100%);
    box-shadow:var(--sombra-alta);
}
.mx-marca{display:flex; align-items:center; gap:13px;}
.mx-logo{
    width:42px; height:42px; border-radius:12px; display:grid; place-items:center; font-size:1.25rem;
    background:rgba(255,255,255,.10); border:1px solid rgba(255,255,255,.22);
}
.mx-marca h1{font-family:var(--display); font-size:1.16rem !important; font-weight:700; color:#FFFFFF !important; margin:0; line-height:1.15;}
.mx-marca p{margin:2px 0 0 0; font-size:.78rem; color:rgba(214,234,246,.74);}
.mx-estado{display:flex; align-items:center; gap:18px; flex-wrap:wrap;}
.mx-estado-item{display:flex; flex-direction:column; gap:2px;}
.mx-estado-item b{font-family:var(--dato); font-size:.92rem; color:#FFFFFF; font-variant-numeric:tabular-nums;}
.mx-estado-item span{font-family:var(--dato); font-size:.62rem; letter-spacing:.14em; text-transform:uppercase; color:rgba(214,234,246,.62);}
.mx-vivo{display:inline-flex; align-items:center; gap:7px; color:#7BE3B0; font-size:.78rem; font-weight:600;}
.mx-vivo i{width:8px; height:8px; border-radius:50%; background:#7BE3B0; box-shadow:0 0 0 0 rgba(123,227,176,.6); animation:mx-latido 2s infinite; font-style:normal;}
@keyframes mx-latido{70%{box-shadow:0 0 0 8px rgba(123,227,176,0);}100%{box-shadow:0 0 0 0 rgba(123,227,176,0);}}

/* ---------- Tira de lecturas ---------- */
.mx-lectura{
    position:relative; height:100%;
    padding:16px 18px 15px 20px;
    background:var(--papel); border:1px solid var(--borde); border-radius:var(--r);
    box-shadow:var(--sombra); transition:var(--t);
}
.mx-lectura::before{content:""; position:absolute; left:0; top:14px; bottom:14px; width:4px; border-radius:0 4px 4px 0; background:var(--gris);}
.mx-lectura:hover{transform:translateY(-3px); box-shadow:var(--sombra-alta); border-color:var(--borde-fuerte);}
.mx-lectura.t-bajo::before{background:var(--verde);}
.mx-lectura.t-medio::before{background:var(--ambar);}
.mx-lectura.t-alto::before{background:var(--rojo);}
.mx-lectura.t-info::before{background:var(--azul);}
.mx-lectura-tit{
    font-family:var(--dato); font-size:.63rem; font-weight:600; letter-spacing:.13em;
    text-transform:uppercase; color:var(--gris); display:flex; align-items:center; gap:6px;
}
.mx-lectura-val{
    font-family:var(--display); font-size:1.85rem; font-weight:700; line-height:1.05;
    color:var(--tinta); margin-top:9px; font-variant-numeric:tabular-nums;
}
.mx-lectura-val small{font-size:.95rem; font-weight:600; color:var(--gris); margin-left:3px;}
.mx-lectura-pie{margin-top:7px; font-size:.78rem; color:var(--gris); line-height:1.4;}
.mx-lectura.t-alto .mx-lectura-val{color:var(--rojo);}
.mx-lectura.t-medio .mx-lectura-val{color:#B87F0E;}
.mx-lectura.t-bajo .mx-lectura-val{color:var(--verde);}

/* ---------- Escenario del mapa ---------- */
.mx-escena{
    padding:18px 22px 14px;
    border-radius:var(--r-g) var(--r-g) 0 0;
    background:linear-gradient(115deg, var(--escenario) 0%, #10293A 100%);
    border:1px solid rgba(255,255,255,.08); border-bottom:0;
}
.mx-escena-fila{display:flex; align-items:flex-start; justify-content:space-between; gap:18px; flex-wrap:wrap;}
.mx-escena h3{font-family:var(--display); font-size:1.12rem !important; color:#FFFFFF !important; margin:0 !important;}
.mx-escena p{margin:5px 0 0 0; font-size:.82rem; color:rgba(210,231,244,.72); max-width:78ch; line-height:1.5;}
.mx-fuente{
    font-family:var(--dato); font-size:.62rem; letter-spacing:.12em; text-transform:uppercase;
    color:#8FD3E8; padding:5px 10px; border-radius:7px;
    background:rgba(143,211,232,.12); border:1px solid rgba(143,211,232,.24); white-space:nowrap;
}
.mx-leyenda{display:flex; gap:16px; flex-wrap:wrap; margin-top:14px;}
.mx-leyenda span{display:inline-flex; align-items:center; gap:7px; font-size:.76rem; color:rgba(214,234,246,.86);}
.mx-leyenda i{width:11px; height:11px; border-radius:3px; display:inline-block; font-style:normal;}

/* El mapa queda pegado al encabezado del escenario */
iframe, [data-testid="stDeckGlJsonChart"]{
    border-radius:0 0 var(--r-g) var(--r-g) !important;
    box-shadow:var(--sombra-alta);
    display:block;
}

/* ---------- Paneles de contenido ---------- */
.mx-seccion{margin:2rem 0 .9rem 0; padding-left:15px; border-left:3px solid var(--azul);}
.mx-seccion .mx-kicker{
    font-family:var(--dato); font-size:.64rem; font-weight:600; letter-spacing:.15em;
    text-transform:uppercase; color:var(--azul); margin-bottom:4px;
}
.mx-seccion h2{margin:0 !important; font-size:1.34rem !important;}
.mx-seccion p{margin:6px 0 0 0; color:var(--gris); font-size:.9rem; line-height:1.55; max-width:90ch;}

.mx-nota{
    display:flex; gap:11px; align-items:flex-start;
    padding:13px 16px; margin:.7rem 0 1rem;
    border-radius:var(--r); border:1px solid var(--borde); border-left:5px solid var(--azul);
    background:var(--papel); box-shadow:var(--sombra);
    font-size:.9rem; line-height:1.5; color:var(--tinta-suave);
}
.mx-nota.t-alto{border-left-color:var(--rojo); background:linear-gradient(100deg,#FFF5F4,#FFFFFF 60%);}
.mx-nota.t-medio{border-left-color:var(--ambar); background:linear-gradient(100deg,#FFFAEE,#FFFFFF 60%);}
.mx-nota.t-bajo{border-left-color:var(--verde); background:linear-gradient(100deg,#F0FAF5,#FFFFFF 60%);}

.mx-pronostico{display:flex; gap:10px; overflow-x:auto; padding:2px 2px 10px;}
.mx-dia{
    flex:1 1 0; min-width:120px; padding:14px 16px;
    border:1px solid var(--borde); border-radius:var(--r); background:var(--papel);
    box-shadow:var(--sombra); transition:var(--t);
}
.mx-dia:hover{transform:translateY(-3px); box-shadow:var(--sombra-alta); border-color:var(--azul);}
.mx-dia-fecha{font-family:var(--dato); font-size:.64rem; letter-spacing:.12em; text-transform:uppercase; color:var(--gris);}
.mx-dia-temp{font-family:var(--display); font-size:1.45rem; font-weight:700; color:var(--tinta); margin:8px 0 2px; font-variant-numeric:tabular-nums;}
.mx-dia-temp span{font-size:.9rem; color:var(--gris); font-weight:600;}
.mx-dia-lluvia{font-size:.78rem; color:var(--azul); font-weight:600;}

/* ---------- Widgets de Streamlit ---------- */
[data-testid="stSidebar"]{
    background:linear-gradient(180deg,#FFFFFF 0%,#F0F5F8 100%) !important;
    border-right:1px solid var(--borde) !important;
}
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p{
    font-family:var(--dato) !important; font-size:.68rem !important; font-weight:600 !important;
    letter-spacing:.11em; text-transform:uppercase; color:var(--gris) !important;
}
[data-testid="stSidebar"] h3{font-size:.92rem !important;}

/* ---------- Fix de contraste: forzar tema claro dentro de la barra lateral ---------- */
[data-testid="stSidebar"]{color-scheme:light;}
[data-testid="stSidebar"] label p, [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p{
    color:var(--tinta-suave) !important;
}
[data-testid="stSidebar"] input, [data-testid="stSidebar"] textarea{
    color:var(--tinta) !important; background:var(--papel) !important;
    border-color:var(--borde) !important; transition:var(--t);
}
[data-testid="stSidebar"] input:focus, [data-testid="stSidebar"] textarea:focus{
    border-color:var(--azul) !important; box-shadow:0 0 0 3px var(--azul-tenue) !important;
}
[data-testid="stSidebar"] [data-baseweb="select"] > div{
    background:var(--papel) !important; border-color:var(--borde) !important; color:var(--tinta) !important;
    transition:var(--t);
}
[data-testid="stSidebar"] [data-baseweb="select"] *{color:var(--tinta) !important;}
[data-testid="stSidebar"] [data-baseweb="select"] svg{fill:var(--gris) !important;}
[data-testid="stSidebar"] [data-baseweb="select"]:hover > div{border-color:var(--azul-claro) !important;}
[data-testid="stSidebar"] [data-baseweb="tag"]{background:var(--azul) !important; color:#FFF !important;}
[data-testid="stSidebar"] [data-baseweb="slider"] [role="slider"]{
    background:var(--azul) !important; box-shadow:0 0 0 4px var(--azul-tenue); transition:var(--t);
}
[data-testid="stSidebar"] [data-baseweb="slider"] [role="slider"]:hover{transform:scale(1.15);}
[data-testid="stSidebar"] [data-baseweb="slider"] > div > div{background:var(--azul) !important;}
[data-testid="stSidebar"] [data-testid="stTickBarMin"], [data-testid="stSidebar"] [data-testid="stTickBarMax"]{
    color:var(--gris) !important;
}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"]{
    background:var(--fondo) !important; border:1.5px dashed var(--borde-fuerte) !important;
    border-radius:var(--r) !important; transition:var(--t);
}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"]:hover{
    border-color:var(--azul) !important; background:var(--azul-tenue) !important;
}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] *{color:var(--tinta-suave) !important;}
[data-testid="stSidebar"] [data-testid="stCheckbox"] p{color:var(--tinta-suave) !important;}
[data-testid="stSidebar"] [data-testid="stDateInput"] input{color:var(--tinta) !important;}

/* ---------- Animaciones de entrada de la barra lateral ---------- */
@keyframes mx-sidebar-in{
    0%{opacity:0; transform:translateX(-16px);}
    100%{opacity:1; transform:translateX(0);}
}
[data-testid="stSidebar"] [data-testid="stElementContainer"],
[data-testid="stSidebar"] .element-container{
    animation:mx-sidebar-in .45s cubic-bezier(.4,0,.2,1) both;
}
[data-testid="stSidebar"] [data-testid="stElementContainer"]:nth-child(1),
[data-testid="stSidebar"] .element-container:nth-child(1){animation-delay:.02s;}
[data-testid="stSidebar"] [data-testid="stElementContainer"]:nth-child(2),
[data-testid="stSidebar"] .element-container:nth-child(2){animation-delay:.06s;}
[data-testid="stSidebar"] [data-testid="stElementContainer"]:nth-child(3),
[data-testid="stSidebar"] .element-container:nth-child(3){animation-delay:.10s;}
[data-testid="stSidebar"] [data-testid="stElementContainer"]:nth-child(4),
[data-testid="stSidebar"] .element-container:nth-child(4){animation-delay:.14s;}
[data-testid="stSidebar"] [data-testid="stElementContainer"]:nth-child(5),
[data-testid="stSidebar"] .element-container:nth-child(5){animation-delay:.18s;}
[data-testid="stSidebar"] [data-testid="stElementContainer"]:nth-child(n+6),
[data-testid="stSidebar"] .element-container:nth-child(n+6){animation-delay:.22s;}

/* Radio horizontal del área principal: píldoras */
section.main div[role="radiogroup"], .stMain div[role="radiogroup"],
[data-testid="stMain"] div[role="radiogroup"]{gap:8px; flex-wrap:wrap;}
section.main div[role="radiogroup"] > label, .stMain div[role="radiogroup"] > label,
[data-testid="stMain"] div[role="radiogroup"] > label{
    padding:9px 16px !important; margin:0 !important; cursor:pointer;
    border:1px solid var(--borde); border-radius:999px; background:var(--papel);
    box-shadow:var(--sombra); transition:var(--t);
}
section.main div[role="radiogroup"] > label > div:first-of-type:has(+ div),
.stMain div[role="radiogroup"] > label > div:first-of-type:has(+ div),
[data-testid="stMain"] div[role="radiogroup"] > label > div:first-of-type:has(+ div){display:none;}
section.main div[role="radiogroup"] > label p, .stMain div[role="radiogroup"] > label p,
[data-testid="stMain"] div[role="radiogroup"] > label p{
    font-size:.85rem !important; font-weight:600 !important; color:var(--tinta-suave) !important; margin:0 !important;
}
section.main div[role="radiogroup"] > label:hover, .stMain div[role="radiogroup"] > label:hover,
[data-testid="stMain"] div[role="radiogroup"] > label:hover{
    border-color:var(--azul); transform:translateY(-2px);
}
section.main div[role="radiogroup"] > label:has(input:checked),
.stMain div[role="radiogroup"] > label:has(input:checked),
[data-testid="stMain"] div[role="radiogroup"] > label:has(input:checked){
    background:linear-gradient(135deg,var(--azul),var(--azul-claro)); border-color:transparent;
    box-shadow:0 8px 20px rgba(37,99,168,.30);
}
section.main div[role="radiogroup"] > label:has(input:checked) p,
.stMain div[role="radiogroup"] > label:has(input:checked) p,
[data-testid="stMain"] div[role="radiogroup"] > label:has(input:checked) p{color:#FFFFFF !important;}

/* Radio vertical de la barra lateral: tarjetas */
[data-testid="stSidebar"] div[role="radiogroup"]{flex-direction:column; gap:8px;}
[data-testid="stSidebar"] div[role="radiogroup"] > label{
    padding:11px 14px !important; margin:0 !important; cursor:pointer;
    border:1px solid var(--borde); border-radius:var(--r); background:var(--papel);
    box-shadow:var(--sombra); transition:var(--t);
}
[data-testid="stSidebar"] div[role="radiogroup"] > label > div:first-of-type:has(+ div){display:none;}
[data-testid="stSidebar"] div[role="radiogroup"] > label p{font-size:.85rem !important; font-weight:600 !important; margin:0 !important;}
[data-testid="stSidebar"] div[role="radiogroup"] > label:hover{border-color:var(--azul); transform:translateX(3px);}
[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked){
    background:var(--azul-tenue); border-color:var(--azul); box-shadow:inset 4px 0 0 var(--azul), var(--sombra);
}

.stButton > button{
    background:linear-gradient(135deg,var(--azul),var(--azul-claro)) !important; color:#FFF !important;
    border:0 !important; border-radius:var(--r) !important; font-weight:600 !important;
    box-shadow:0 8px 18px rgba(37,99,168,.24) !important; transition:var(--t) !important;
}
.stButton > button:hover{transform:translateY(-2px); box-shadow:0 14px 26px rgba(37,99,168,.32) !important;}
.stDownloadButton > button, .stLinkButton > a{
    background:var(--papel) !important; color:var(--azul) !important;
    border:1px solid var(--borde-fuerte) !important; border-radius:var(--r) !important;
    font-weight:600 !important; box-shadow:var(--sombra) !important; transition:var(--t) !important;
}
.stDownloadButton > button:hover, .stLinkButton > a:hover{
    background:var(--azul-tenue) !important; border-color:var(--azul) !important; transform:translateY(-2px);
}

div[data-testid="stMetric"]{
    background:var(--papel); border:1px solid var(--borde); border-radius:var(--r);
    padding:15px 17px; box-shadow:var(--sombra);
}
div[data-testid="stMetricValue"]{font-family:var(--display) !important; font-weight:700 !important; color:var(--tinta) !important;}
div[data-testid="stMetricLabel"] p{
    font-family:var(--dato) !important; font-size:.66rem !important; letter-spacing:.11em;
    text-transform:uppercase; color:var(--gris) !important;
}

[data-testid="stExpander"]{border:1px solid var(--borde) !important; border-radius:var(--r) !important; background:var(--papel) !important; box-shadow:var(--sombra) !important;}
[data-testid="stExpander"] summary:hover{background:var(--azul-tenue);}
[data-testid="stDataFrame"]{border:1px solid var(--borde); border-radius:var(--r); overflow:hidden; box-shadow:var(--sombra);}
[data-testid="stAlert"]{border-radius:var(--r); border:1px solid var(--borde);}
:focus-visible{outline:none !important; box-shadow:0 0 0 3px rgba(37,99,168,.35) !important;}

@media (max-width:1400px){
    .mx-lectura-val{font-size:1.55rem;}
    .mx-lectura{padding:14px 15px 13px 17px;}
}
@media (max-width:900px){
    .mx-topbar{flex-direction:column; align-items:flex-start;}
    .mx-escena-fila{flex-direction:column;}
    .mx-lectura-val{font-size:1.7rem;}
}
@media (prefers-reduced-motion:reduce){
    *,*::before,*::after{animation-duration:.001ms !important; transition-duration:.001ms !important;}
}
</style>
"""


def aplicar_estilo():
    st.markdown(CSS, unsafe_allow_html=True)


def hora_ecuador():
    """Ecuador continental usa UTC-5 todo el año."""
    return datetime.now(timezone.utc) - timedelta(hours=5)


# ==========================================================================
# 2. COMPONENTES DE INTERFAZ
# ==========================================================================

def cabecera(lat, lon, sitio, fuentes_ok):
    st.markdown(
        f"""
        <div class="mx-topbar">
            <div class="mx-marca">
                <div class="mx-logo">🛰️</div>
                <div>
                    <h1>Mirador Climático Ecuador</h1>
                    <p>Open-Meteo · Windy · RainViewer · GEOGLOWS / INAMHI</p>
                </div>
            </div>
            <div class="mx-estado">
                <div class="mx-estado-item"><b>{sitio}</b><span>Sitio</span></div>
                <div class="mx-estado-item"><b>{lat:.4f}, {lon:.4f}</b><span>Coordenadas</span></div>
                <div class="mx-estado-item"><b>{hora_ecuador().strftime('%H:%M')}</b><span>Hora Ecuador</span></div>
                <div class="mx-vivo"><i></i> {fuentes_ok} fuentes en línea</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def seccion(titulo, descripcion="", kicker="Panel"):
    desc = f"<p>{descripcion}</p>" if descripcion else ""
    st.markdown(
        f"""<div class="mx-seccion"><div class="mx-kicker">{kicker}</div><h2>{titulo}</h2>{desc}</div>""",
        unsafe_allow_html=True,
    )


def lectura(titulo, valor, unidad="", pie="", tono="info", icono=""):
    """Tarjeta de cifra con riel de color según el estado."""
    unidad_html = f"<small>{unidad}</small>" if unidad else ""
    pie_html = f'<div class="mx-lectura-pie">{pie}</div>' if pie else ""
    st.markdown(
        f"""
        <div class="mx-lectura t-{tono}">
            <div class="mx-lectura-tit">{icono} {titulo}</div>
            <div class="mx-lectura-val">{valor}{unidad_html}</div>
            {pie_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def nota(texto, tono="info"):
    st.markdown(f'<div class="mx-nota t-{tono}">{texto}</div>', unsafe_allow_html=True)


def encabezado_escena(titulo, descripcion, fuente, leyenda=None):
    """Cabecera oscura que se acopla visualmente al mapa que va debajo."""
    items = ""
    for color, etiqueta in (leyenda or []):
        items += f'<span><i style="background:{color}"></i>{etiqueta}</span>'
    leyenda_html = f'<div class="mx-leyenda">{items}</div>' if items else ""
    st.markdown(
        f"""
        <div class="mx-escena">
            <div class="mx-escena-fila">
                <div><h3>{titulo}</h3><p>{descripcion}</p></div>
                <div class="mx-fuente">{fuente}</div>
            </div>
            {leyenda_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def tarjetas_pronostico(df_diario):
    """Tira de días: máxima, mínima y lluvia esperada."""
    if df_diario is None or df_diario.empty:
        return
    tarjetas = ""
    for _, fila in df_diario.iterrows():
        tarjetas += f"""
        <div class="mx-dia">
            <div class="mx-dia-fecha">{fila['etiqueta']}</div>
            <div class="mx-dia-temp">{fila['maxima']:.0f}°<span> / {fila['minima']:.0f}°</span></div>
            <div class="mx-dia-lluvia">☔ {fila['lluvia']:.1f} mm</div>
        </div>"""
    st.markdown(f'<div class="mx-pronostico">{tarjetas}</div>', unsafe_allow_html=True)


# ==========================================================================
# 3. CAPA DE DATOS — las mismas APIs del proyecto
# ==========================================================================

URL_OPEN_METEO = "https://api.open-meteo.com/v1/forecast"
URL_GEOGLOWS = "https://inamhi.geoglows.org/api/geoglows"

SITIOS_ECUADOR = {
    "Machala · El Oro": (-3.2600, -79.7360),
    "Quito · Pichincha": (-0.1807, -78.4678),
    "Guayaquil · Guayas": (-2.1894, -79.8891),
    "Cuenca · Azuay": (-2.9006, -79.0045),
    "Loja · Loja": (-3.9931, -79.2042),
    "Manta · Manabí": (-0.9677, -80.7089),
    "Nueva Loja · Sucumbíos": (0.0847, -76.8828),
    "Puerto Ayora · Galápagos": (-0.7393, -90.3130),
    "Otra ubicación": None,
}


def csv_bytes(df):
    """DataFrame a CSV con BOM para que Excel respete los acentos."""
    return df.to_csv(index=False).encode("utf-8-sig")


def json_bytes(data):
    return json.dumps(data, ensure_ascii=False, indent=2, default=str).encode("utf-8")


def json_a_tabla(data, nombre="root"):
    """Aplana un JSON anidado para poder exportarlo como CSV."""
    filas = []

    def escalar(v):
        return not isinstance(v, (dict, list))

    def recorrer(obj, ruta, contexto=None):
        contexto = contexto or {}
        if isinstance(obj, dict):
            planos = {k: v for k, v in obj.items() if escalar(v)}
            anidados = {k: v for k, v in obj.items() if not escalar(v)}
            nuevo = {**contexto, **planos}
            if not anidados:
                filas.append({"dataset": ruta, **nuevo})
            else:
                for k, v in anidados.items():
                    recorrer(v, f"{ruta}.{k}", nuevo)
        elif isinstance(obj, list):
            if not obj:
                filas.append({"dataset": ruta, **contexto, "sin_datos": True})
                return
            for i, item in enumerate(obj):
                ctx = {**contexto, "indice": i}
                if isinstance(item, (dict, list)):
                    recorrer(item, ruta, ctx)
                else:
                    filas.append({"dataset": ruta, **ctx, "valor": item})
        else:
            filas.append({"dataset": ruta, **contexto, "valor": obj})

    recorrer(data, nombre)
    df = pd.DataFrame(filas)
    if df.empty:
        return pd.DataFrame([{"dataset": nombre, "sin_datos": True}])
    primeras = [c for c in ["dataset", "fuente", "fecha", "base_url", "indice"] if c in df.columns]
    return df[primeras + [c for c in df.columns if c not in primeras]]


def json_a_csv_bytes(data, nombre="root"):
    return csv_bytes(json_a_tabla(data, nombre))


@st.cache_data(ttl=300, show_spinner=False)
def descargar_json(url, params=()):
    r = requests.get(url, params=dict(params), timeout=20)
    r.raise_for_status()
    return r.json()


@st.cache_data(ttl=300, show_spinner=False)
def descargar_binario(url, params=()):
    r = requests.get(url, params=dict(params), timeout=30)
    r.raise_for_status()
    return r.content


def parametros(d=None):
    """Los parámetros deben ser hashables para la caché de Streamlit."""
    return tuple(sorted((d or {}).items()))


@st.cache_data(ttl=120, show_spinner=False)
def open_meteo_punto(lat, lon, refresco=0):
    """
    Open-Meteo para el punto activo: condiciones actuales, serie horaria
    (7 días atrás + 3 de pronóstico) y resumen diario.
    """
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,precipitation,rain,wind_speed_10m",
        "hourly": "temperature_2m,precipitation,rain,relative_humidity_2m,soil_moisture_0_to_10cm,soil_temperature_0cm",
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
        "past_days": 7,
        "forecast_days": 3,
        "timezone": "auto",
    }
    r = requests.get(URL_OPEN_METEO, params=params, timeout=15)
    r.raise_for_status()
    return r.json()


@st.cache_data(ttl=600, show_spinner=False)
def open_meteo_celda(lat, lon, refresco=0):
    """Un punto de la malla: lo mínimo para pintarlo en el mapa."""
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,precipitation,rain",
        "hourly": "soil_moisture_0_to_10cm,precipitation,rain",
        "forecast_days": 1,
        "timezone": "auto",
    }
    r = requests.get(URL_OPEN_METEO, params=params, timeout=12)
    r.raise_for_status()
    data = r.json()

    actual = data.get("current", {}) or {}
    horario = data.get("hourly", {}) or {}
    suelo = [v for v in (horario.get("soil_moisture_0_to_10cm") or []) if v is not None]
    precip = [v for v in (horario.get("precipitation") or []) if v is not None]
    lluvia = [v for v in (horario.get("rain") or []) if v is not None]

    suelo_prom = float(np.mean(suelo)) if suelo else None
    precip_24h = float(np.sum(precip)) if precip else 0.0

    if suelo_prom is None:
        riesgo, valor = "Sin dato", 0
    elif suelo_prom < 0.15 or precip_24h <= 1:
        riesgo, valor = "Alto", 3
    elif suelo_prom < 0.25 or precip_24h <= 3:
        riesgo, valor = "Medio", 2
    else:
        riesgo, valor = "Bajo", 1

    return {
        "lat": lat,
        "lon": lon,
        "temperatura": actual.get("temperature_2m"),
        "humedad_aire": actual.get("relative_humidity_2m"),
        "precipitacion_actual": actual.get("precipitation"),
        "lluvia_actual": actual.get("rain"),
        "humedad_suelo_prom": suelo_prom,
        "precipitacion_24h": precip_24h,
        "lluvia_24h": float(np.sum(lluvia)) if lluvia else 0.0,
        "riesgo_sequia": riesgo,
        "sequia_valor": valor,
    }


@st.cache_data(ttl=600, show_spinner=False)
def open_meteo_malla(lat, lon, radio=0.35, puntos=3, refresco=0):
    """Consulta Open-Meteo en una malla NxN alrededor del punto activo."""
    lats = np.linspace(float(lat) - radio, float(lat) + radio, int(puntos))
    lons = np.linspace(float(lon) - radio, float(lon) + radio, int(puntos))
    registros = []
    for la in lats:
        for lo in lons:
            try:
                registros.append(open_meteo_celda(round(float(la), 4), round(float(lo), 4), refresco))
            except Exception:
                continue
    return pd.DataFrame(registros)


def json_seguro(url, params=None):
    """Consulta que nunca tumba el tablero: devuelve el error como dato."""
    try:
        r = requests.get(url, params=params or {}, timeout=20)
        r.raise_for_status()
        return r.json()
    except Exception as exc:
        return {"error": str(exc), "url": url}


@st.cache_data(ttl=300, show_spinner=False)
def geoglows_paquete(base_url, fecha_str, comid, refresco=0):
    """Alertas, focos de calor y capas de GEOGLOWS / INAMHI."""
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
    }
    for nombre, endpoint in {
        "inundacion": "geoglows-flood-warnings",
        "caudal": "geoglows-streamflow-warnings",
        "nivel_agua": "geoglows-waterlevel-warnings",
    }.items():
        paquete["alertas"][nombre] = json_seguro(f"{base_url}/{endpoint}", {"date": fecha_str})

    for nombre, endpoint in {"firms_24h": "firms-data-24", "goes_hotspots": "goes-hotspots"}.items():
        paquete["hotspots"][nombre] = json_seguro(f"{base_url}/{endpoint}")

    return paquete


def contar_registros(obj):
    """Cuenta aproximada de elementos en respuestas JSON anidadas."""
    if isinstance(obj, list):
        return len(obj)
    if isinstance(obj, dict):
        if "error" in obj:
            return None
        total, encontrado = 0, False
        for v in obj.values():
            if isinstance(v, list):
                total += len(v)
                encontrado = True
            elif isinstance(v, dict):
                n = contar_registros(v)
                if n is not None:
                    total += n
                    encontrado = True
        return total if encontrado else 0
    return 0


def valor_geoglows(paquete, grupo, clave):
    if not paquete or paquete.get("error"):
        return "Sin conexión"
    dato = paquete.get(grupo, {}).get(clave, {})
    if isinstance(dato, dict) and "error" in dato:
        return "Sin conexión"
    total = contar_registros(dato)
    return "Sin conexión" if total is None else f"{total}"


# ==========================================================================
# 4. CÁLCULOS DERIVADOS
# ==========================================================================

def serie_horaria(datos):
    """Convierte la respuesta de Open-Meteo en una tabla horaria limpia."""
    horario = datos.get("hourly", {}) or {}
    fechas = pd.to_datetime(horario.get("time", []), errors="coerce")
    n = len(fechas)

    def serie(clave, relleno=0.0):
        valores = pd.Series(horario.get(clave) or [], dtype="float64")
        if len(valores) < n:
            valores = valores.reindex(range(n))
        else:
            valores = valores.iloc[:n]
        return pd.to_numeric(valores, errors="coerce").fillna(relleno).reset_index(drop=True)

    df = pd.DataFrame({
        "Fecha": pd.Series(fechas).reset_index(drop=True),
        "Temperatura (°C)": serie("temperature_2m"),
        "Precipitación (mm)": serie("precipitation"),
        "Lluvia (mm)": serie("rain"),
        "Humedad relativa (%)": serie("relative_humidity_2m"),
        "Humedad del suelo (m³/m³)": serie("soil_moisture_0_to_10cm", 0.2),
        "Temperatura del suelo (°C)": serie("soil_temperature_0cm"),
    }).dropna(subset=["Fecha"])

    df["Lluvia acumulada (mm)"] = df["Precipitación (mm)"].cumsum()
    return df


def resumen_diario(datos, dias=4):
    """Tabla corta para las tarjetas de pronóstico."""
    diario = datos.get("daily", {}) or {}
    if not diario.get("time"):
        return pd.DataFrame()
    df = pd.DataFrame({
        "fecha": pd.to_datetime(diario.get("time"), errors="coerce"),
        "maxima": pd.to_numeric(pd.Series(diario.get("temperature_2m_max") or []), errors="coerce"),
        "minima": pd.to_numeric(pd.Series(diario.get("temperature_2m_min") or []), errors="coerce"),
        "lluvia": pd.to_numeric(pd.Series(diario.get("precipitation_sum") or []), errors="coerce"),
    }).dropna(subset=["fecha"])

    hoy = pd.Timestamp(hora_ecuador().date())
    df = df[df["fecha"] >= hoy].head(dias).copy()
    dias_es = {0: "Lun", 1: "Mar", 2: "Mié", 3: "Jue", 4: "Vie", 5: "Sáb", 6: "Dom"}
    df["etiqueta"] = df["fecha"].apply(
        lambda f: "Hoy" if f == hoy else f"{dias_es[f.weekday()]} {f.day:02d}"
    )
    return df.fillna(0)


def diagnostico_sequia(df_horario):
    """Semáforo de sequía a partir de humedad del suelo y días sin lluvia."""
    suelo = float(df_horario["Humedad del suelo (m³/m³)"].mean())
    horas_secas = int((df_horario["Precipitación (mm)"].fillna(0) == 0).sum())
    dias_secos = round(horas_secas / 24, 1)

    if suelo < 0.15 or dias_secos >= 5:
        return {
            "nivel": "Alto", "tono": "alto", "suelo": suelo, "dias_secos": dias_secos,
            "mensaje": "🍂 <b>Riesgo alto.</b> El suelo está seco o llevas varios días sin lluvia registrada. "
                       "Conviene revisar riego y reservas de agua.",
        }
    if suelo < 0.25 or dias_secos >= 3:
        return {
            "nivel": "Medio", "tono": "medio", "suelo": suelo, "dias_secos": dias_secos,
            "mensaje": "⚠️ <b>Riesgo medio.</b> Vigila la humedad del suelo y la lluvia acumulada de los próximos días.",
        }
    return {
        "nivel": "Bajo", "tono": "bajo", "suelo": suelo, "dias_secos": dias_secos,
        "mensaje": "✅ <b>Riesgo bajo.</b> Las condiciones hídricas del punto se mantienen estables.",
    }


# ==========================================================================
# 5. MAPAS INTERACTIVOS
# ==========================================================================

CAPAS_MAPA = {
    "🌡️ Temperatura": {
        "tipo": "windy", "overlay": "temp", "product": "ecmwf",
        "fuente": "Windy · ECMWF",
        "desc": "Campo de temperatura del aire. Arrastra el mapa o usa la línea de tiempo de Windy para ver cómo evoluciona.",
        "leyenda": [("#3A87C9", "Frío"), ("#2C9E6B", "Templado"), ("#DFA018", "Cálido"), ("#D24438", "Caluroso")],
    },
    "🌧️ Precipitación": {
        "tipo": "windy", "overlay": "rain", "product": "ecmwf",
        "fuente": "Windy · ECMWF",
        "desc": "Lluvia prevista por el modelo ECMWF. Útil para anticipar acumulados en las próximas horas.",
        "leyenda": [("#C9DEF0", "Ligera"), ("#3A87C9", "Moderada"), ("#1B4F80", "Fuerte")],
    },
    "📡 Radar Windy": {
        "tipo": "windy", "overlay": "radar", "product": "radar",
        "fuente": "Windy · Radar",
        "desc": "Eco de radar reciente: muestra dónde está lloviendo ahora mismo, no lo que se espera.",
        "leyenda": [("#2C9E6B", "Débil"), ("#DFA018", "Media"), ("#D24438", "Intensa")],
    },
    "💨 Viento": {
        "tipo": "windy", "overlay": "wind", "product": "ecmwf",
        "fuente": "Windy · ECMWF",
        "desc": "Dirección y velocidad del viento en superficie, con las partículas animadas de Windy.",
        "leyenda": [("#3A87C9", "Suave"), ("#DFA018", "Moderado"), ("#D24438", "Fuerte")],
    },
    "🌫️ Humedad relativa": {
        "tipo": "windy", "overlay": "rh", "product": "ecmwf",
        "fuente": "Windy · ECMWF",
        "desc": "Humedad del aire. Sirve como apoyo visual del diagnóstico de sequía que ves más abajo.",
        "leyenda": [("#D24438", "Aire seco"), ("#DFA018", "Intermedio"), ("#2C9E6B", "Aire húmedo")],
    },
    "🛰️ Radar RainViewer": {
        "tipo": "rainviewer",
        "fuente": "RainViewer + OpenStreetMap",
        "desc": "Segundo radar, independiente de Windy, sobre mapa OpenStreetMap. Sirve para contrastar cuando una fuente falla.",
        "leyenda": [("#4FA3E3", "Precipitación detectada"), ("#2563A8", "Punto monitoreado")],
    },
    "📍 Malla Open-Meteo": {
        "tipo": "malla",
        "fuente": "Open-Meteo · datos por punto",
        "desc": "No es un mapa embebido: cada círculo es una consulta real a Open-Meteo alrededor de tu ubicación. Pasa el cursor para ver sus valores.",
        "leyenda": [("#3A87C9", "Bajo"), ("#2C9E6B", "Medio"), ("#DFA018", "Alto"), ("#D24438", "Muy alto")],
    },
    "🍂 Sequía local": {
        "tipo": "sequia",
        "fuente": "Cálculo propio + OpenStreetMap",
        "desc": "Área de influencia del punto coloreada según el riesgo calculado con humedad del suelo y días sin lluvia.",
        "leyenda": [("#2C9E6B", "Bajo"), ("#DFA018", "Medio"), ("#D24438", "Alto")],
    },
}


def mapa_windy(lat, lon, overlay, product="ecmwf", nivel="surface", zoom=8, alto=620):
    html = f"""
    <style>
    @keyframes mx-entrada{{0%{{opacity:0; transform:translateY(12px) scale(.985);}}100%{{opacity:1; transform:translateY(0) scale(1);}}}}
    .mx-mapa-anim{{animation:mx-entrada .48s cubic-bezier(.4,0,.2,1) both;}}
    </style>
    <iframe class="mx-mapa-anim"
        src="https://embed.windy.com/embed.html?type=map&location=coordinates&metricRain=mm&metricTemp=%C2%B0C&metricWind=km%2Fh&zoom={zoom}&overlay={overlay}&product={product}&level={nivel}&lat={lat}&lon={lon}"
        width="100%" height="{alto}" frameborder="0" style="border:0">
    </iframe>
    """
    components.html(html, height=alto + 8)


def mapa_rainviewer(lat, lon, zoom=7, alto=620):
    html = f"""
    <style>
    @keyframes mx-entrada{{0%{{opacity:0; transform:translateY(12px) scale(.985);}}100%{{opacity:1; transform:translateY(0) scale(1);}}}}
    .mx-mapa-anim{{animation:mx-entrada .48s cubic-bezier(.4,0,.2,1) both;}}
    </style>
    <div id="mx_rainviewer" class="mx-mapa-anim" style="height:{alto}px;width:100%"></div>
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    <script>
    var mapa = L.map('mx_rainviewer').setView([{lat}, {lon}], {zoom});
    L.tileLayer('https://tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
        maxZoom: 18, attribution: 'OpenStreetMap'
    }}).addTo(mapa);
    L.circleMarker([{lat}, {lon}], {{
        radius: 8, color: '#2563A8', fillColor: '#2563A8', fillOpacity: .85, weight: 2
    }}).addTo(mapa).bindPopup('Punto monitoreado');

    fetch('https://api.rainviewer.com/public/weather-maps.json')
      .then(r => r.json())
      .then(d => {{
          var cuadros = (d.radar && d.radar.past) ? d.radar.past : [];
          if (!cuadros.length) return;
          var ultimo = cuadros[cuadros.length - 1];
          L.tileLayer(d.host + ultimo.path + '/256/{{z}}/{{x}}/{{y}}/4/1_1.png', {{
              opacity: .7, attribution: 'RainViewer'
          }}).addTo(mapa);
      }});
    </script>
    """
    components.html(html, height=alto + 8)


def mapa_sequia(lat, lon, nivel, suelo, dias_secos, zoom=8, alto=620):
    colores = {"Alto": "#D24438", "Medio": "#DFA018", "Bajo": "#2C9E6B"}
    color = colores.get(nivel, "#2563A8")
    html = f"""
    <style>
    @keyframes mx-entrada{{0%{{opacity:0; transform:translateY(12px) scale(.985);}}100%{{opacity:1; transform:translateY(0) scale(1);}}}}
    .mx-mapa-anim{{animation:mx-entrada .48s cubic-bezier(.4,0,.2,1) both;}}
    </style>
    <div id="mx_sequia" class="mx-mapa-anim" style="height:{alto}px;width:100%"></div>
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    <script>
    var mapa = L.map('mx_sequia').setView([{lat}, {lon}], {zoom});
    L.tileLayer('https://tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
        maxZoom: 18, attribution: 'OpenStreetMap'
    }}).addTo(mapa);

    [30000, 20000, 10000].forEach(function(radio, i) {{
        L.circle([{lat}, {lon}], {{
            color: '{color}', weight: 1, fillColor: '{color}',
            fillOpacity: 0.10 + i * 0.09, radius: radio
        }}).addTo(mapa);
    }});

    L.circleMarker([{lat}, {lon}], {{
        radius: 7, color: '#0A1826', fillColor: '{color}', fillOpacity: 1, weight: 2
    }}).addTo(mapa).bindPopup(
        '<b>Riesgo de sequía: {nivel}</b><br>Humedad del suelo: {suelo:.3f} m³/m³<br>Días secos: {dias_secos}'
    ).openPopup();
    </script>
    """
    components.html(html, height=alto + 8)


def color_malla(valor, variable):
    """Color RGBA de cada punto de la malla según la variable elegida."""
    if pd.isna(valor):
        return [140, 150, 160, 110]
    if variable == "temperatura":
        cortes = [(18, [58, 135, 201, 200]), (26, [44, 158, 107, 200]), (32, [223, 160, 24, 215])]
    elif variable in ("precipitacion_24h", "lluvia_24h"):
        if valor <= 0:
            return [150, 160, 170, 110]
        cortes = [(2, [190, 220, 240, 190]), (10, [58, 135, 201, 215])]
        return next((c for lim, c in cortes if valor < lim), [27, 79, 128, 230])
    elif variable == "humedad_suelo_prom":
        cortes = [(0.15, [210, 68, 56, 220]), (0.25, [223, 160, 24, 215]), (0.35, [44, 158, 107, 205])]
    elif variable == "sequia_valor":
        return {0: [140, 150, 160, 110], 1: [44, 158, 107, 205],
                2: [223, 160, 24, 215]}.get(int(valor), [210, 68, 56, 225])
    else:
        return [58, 135, 201, 200]
    return next((c for lim, c in cortes if valor < lim), [210, 68, 56, 225])


def mapa_malla(df, lat, lon, variable, alto=620):
    """Mapa de puntos con los valores reales devueltos por Open-Meteo."""
    if df is None or df.empty or variable not in df.columns:
        st.warning("Open-Meteo no devolvió puntos suficientes para dibujar la malla. Prueba con otro radio o vuelve a actualizar.")
        return

    datos = df.copy()
    datos["valor"] = pd.to_numeric(datos[variable], errors="coerce")
    datos["color"] = datos["valor"].apply(lambda v: color_malla(v, variable))
    datos["valor_txt"] = datos["valor"].round(3)

    if pdk is None:
        st.info("Instala `pydeck` para ver el mapa con colores y tooltips. Mientras tanto se muestran los puntos básicos.")
        st.map(datos.rename(columns={"lat": "latitude", "lon": "longitude"})[["latitude", "longitude"]])
        return

    capa = pdk.Layer(
        "ScatterplotLayer",
        data=datos,
        get_position="[lon, lat]",
        get_radius=7000,
        get_fill_color="color",
        get_line_color=[255, 255, 255, 140],
        line_width_min_pixels=1,
        stroked=True,
        pickable=True,
        opacity=0.9,
    )
    vista = pdk.ViewState(latitude=float(lat), longitude=float(lon), zoom=8.2, pitch=0)
    tooltip = {
        "html": (
            "<b>Punto Open-Meteo</b><br/>"
            "Valor: {valor_txt}<br/>"
            "Temperatura: {temperatura} °C<br/>"
            "Precipitación 24 h: {precipitacion_24h} mm<br/>"
            "Humedad del suelo: {humedad_suelo_prom}<br/>"
            "Riesgo de sequía: {riesgo_sequia}"
        ),
        "style": {"backgroundColor": "#0A1826", "color": "white", "fontSize": "12px"},
    }
    st.pydeck_chart(
        pdk.Deck(
            map_style="https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json",
            initial_view_state=vista,
            layers=[capa],
            tooltip=tooltip,
            height=alto,
        ),
        use_container_width=True,
        key=f"mapa_malla_{variable}",
    )


# ==========================================================================
# 6. GRÁFICOS
# ==========================================================================

VARIABLES_SERIE = {
    "🌡️ Temperatura": ("Temperatura (°C)", "linea", AZUL, "°C"),
    "🌧️ Precipitación": ("Precipitación (mm)", "barra", AZUL_CLARO, "mm"),
    "☔ Lluvia acumulada": ("Lluvia acumulada (mm)", "area", VERDE, "mm"),
    "💧 Humedad del suelo": ("Humedad del suelo (m³/m³)", "area", NARANJA, "m³/m³"),
    "🌫️ Humedad relativa": ("Humedad relativa (%)", "linea", "#7C5CBF", "%"),
}


def estilo_grafico(fig, alto=380, leyenda=False):
    fig.update_layout(
        height=alto,
        template="plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(239,243,246,.55)",
        font=dict(family="Inter, Segoe UI, sans-serif", color=TINTA_SUAVE, size=13),
        hovermode="x unified",
        hoverlabel=dict(bgcolor="#FFFFFF", bordercolor=BORDE,
                        font=dict(family="Roboto Mono, monospace", color=TINTA, size=12)),
        margin=dict(l=18, r=18, t=30, b=18),
        showlegend=leyenda,
        legend=dict(orientation="h", y=1.1, x=0, bgcolor="rgba(0,0,0,0)"),
    )
    fig.update_xaxes(gridcolor="rgba(97,121,138,.16)", linecolor=BORDE, zeroline=False,
                      color=TINTA_SUAVE, tickfont=dict(color=TINTA_SUAVE, size=12))
    fig.update_yaxes(gridcolor="rgba(97,121,138,.16)", linecolor=BORDE, zeroline=False,
                      color=TINTA_SUAVE, tickfont=dict(color=TINTA_SUAVE, size=12))
    return fig


def grafico_serie(df, etiqueta):
    """Una variable por vez, con la línea de 'ahora' separando pasado y pronóstico."""
    columna, forma, color, unidad = VARIABLES_SERIE[etiqueta]
    if columna not in df.columns:
        st.warning(f"La serie «{columna}» no vino en la respuesta de Open-Meteo.")
        return

    fig = go.Figure()
    if forma == "barra":
        fig.add_bar(x=df["Fecha"], y=df[columna], marker_color=color, name=columna,
                    hovertemplate="%{y:.2f} " + unidad + "<extra></extra>")
    else:
        fig.add_scatter(
            x=df["Fecha"], y=df[columna], mode="lines", name=columna,
            line=dict(color=color, width=2.4, shape="spline"),
            fill="tozeroy" if forma == "area" else None,
            fillcolor=f"rgba({int(color[1:3],16)},{int(color[3:5],16)},{int(color[5:7],16)},.16)",
            hovertemplate="%{y:.2f} " + unidad + "<extra></extra>",
        )

    ahora = pd.Timestamp(hora_ecuador().replace(tzinfo=None))
    if df["Fecha"].min() <= ahora <= df["Fecha"].max():
        marca = ahora.strftime("%Y-%m-%d %H:%M")
        fig.add_vline(x=marca, line_width=1.5, line_dash="dot", line_color=NARANJA)
        fig.add_annotation(x=marca, y=1, yref="paper", text="ahora", showarrow=False,
                           yanchor="bottom", font=dict(color=NARANJA, size=11))

    st.plotly_chart(estilo_grafico(fig), use_container_width=True, config={"displayModeBar": False},
                    key=f"grafico_serie_{etiqueta}")

    serie = pd.to_numeric(df[columna], errors="coerce").dropna()
    if not serie.empty:
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            lectura("Mínimo", f"{serie.min():.2f}", unidad, tono="info")
        with c2:
            lectura("Promedio", f"{serie.mean():.2f}", unidad, tono="info")
        with c3:
            lectura("Máximo", f"{serie.max():.2f}", unidad, tono="info")
        with c4:
            lectura("Registros", f"{len(serie)}", "h", pie="Horas descargadas de Open-Meteo", tono="neutro")


# ==========================================================================
# 7. VISTA: TIEMPO REAL
# ==========================================================================

def panel_geoglows(paquete, activo, base_url, fecha, comid):
    seccion(
        "Alertas hidrológicas del país",
        "GEOGLOWS e INAMHI publican avisos nacionales por tramo de río, no por coordenada. "
        "Por eso estas cifras cambian con la fecha y el COMID, no cuando mueves el punto.",
        kicker="GEOGLOWS · INAMHI",
    )

    if not activo:
        nota("GEOGLOWS está desactivado. Actívalo en la barra lateral para ver alertas, focos de calor y descargas nacionales.")
        return

    inundacion = valor_geoglows(paquete, "alertas", "inundacion")
    caudal = valor_geoglows(paquete, "alertas", "caudal")
    nivel = valor_geoglows(paquete, "alertas", "nivel_agua")
    focos = valor_geoglows(paquete, "hotspots", "firms_24h")

    def tono_alerta(texto):
        if texto in ("—", "Sin conexión"):
            return "neutro"
        return "alto" if texto.isdigit() and int(texto) > 0 else "bajo"

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        lectura("Avisos de inundación", inundacion, pie=f"Fecha consultada: {fecha}", tono=tono_alerta(inundacion), icono="🌊")
    with c2:
        lectura("Avisos de caudal", caudal, pie="Tramos con caudal fuera de rango", tono=tono_alerta(caudal), icono="📈")
    with c3:
        lectura("Avisos de nivel de agua", nivel, pie="Estaciones con nivel elevado", tono=tono_alerta(nivel), icono="📏")
    with c4:
        lectura("Focos de calor 24 h", focos, pie="FIRMS: incendios detectados por satélite", tono=tono_alerta(focos), icono="🔥")

    with st.expander("Ver respuesta completa de GEOGLOWS"):
        st.json(paquete, expanded=False)


def centro_descargas(datos, df_horario, lat, lon, activo, base_url, fecha, comid, paquete=None):
    seccion(
        "Centro de descargas",
        "Todo lo que ves arriba se puede exportar para el informe o para seguir el análisis en Excel, QGIS o Python.",
        kicker="Exportar",
    )

    with st.expander("🌍 Open-Meteo · punto activo", expanded=True):
        c1, c2, c3 = st.columns(3)
        with c1:
            st.download_button("Serie horaria en CSV", csv_bytes(df_horario),
                               file_name=f"open_meteo_{lat}_{lon}.csv", mime="text/csv",
                               use_container_width=True, key="dl_om_csv")
        with c2:
            st.download_button("Respuesta cruda en JSON", json_bytes(datos),
                               file_name=f"open_meteo_{lat}_{lon}.json", mime="application/json",
                               use_container_width=True, key="dl_om_json")
        with c3:
            st.download_button("JSON convertido a CSV", json_a_csv_bytes(datos, "open_meteo"),
                               file_name=f"open_meteo_plano_{lat}_{lon}.csv", mime="text/csv",
                               use_container_width=True, key="dl_om_plano")

    if not activo:
        return

    with st.expander("🇪🇨 GEOGLOWS / INAMHI · nacional"):
        # Se reutiliza el paquete ya consultado arriba: no se repiten llamadas a la API.
        fecha_str = str(fecha)
        paquete = paquete or {}
        alertas = {"fuente": "INAMHI / GEOGLOWS", "fecha": fecha_str, "base_url": base_url,
                   "alertas": paquete.get("alertas", {})}
        focos = {"fuente": "INAMHI / GEOGLOWS", "base_url": base_url,
                 "hotspots": paquete.get("hotspots", {})}

        c1, c2 = st.columns(2)
        with c1:
            st.download_button("Alertas en JSON", json_bytes(alertas),
                               file_name=f"geoglows_alertas_{fecha_str}.json", mime="application/json",
                               use_container_width=True, key="dl_gg_alertas_json")
            st.download_button("Alertas en CSV", json_a_csv_bytes(alertas, "geoglows_alertas"),
                               file_name=f"geoglows_alertas_{fecha_str}.csv", mime="text/csv",
                               use_container_width=True, key="dl_gg_alertas_csv")
        with c2:
            st.download_button("Focos de calor en JSON", json_bytes(focos),
                               file_name="geoglows_hotspots.json", mime="application/json",
                               use_container_width=True, key="dl_gg_focos_json")
            st.download_button("Focos de calor en CSV", json_a_csv_bytes(focos, "geoglows_hotspots"),
                               file_name="geoglows_hotspots.csv", mime="text/csv",
                               use_container_width=True, key="dl_gg_focos_csv")

    with st.expander("🌊 Caudal por COMID y capas GeoTIFF"):
        if comid:
            c1, c2 = st.columns(2)
            with c1:
                try:
                    datos_csv = descargar_binario(f"{base_url}/get-forecast-csv",
                                                  parametros({"comid": comid, "date": str(fecha)}))
                    st.download_button("Pronóstico de caudal en CSV", datos_csv,
                                       file_name=f"geoglows_pronostico_{comid}_{fecha}.csv", mime="text/csv",
                                       use_container_width=True, key="dl_gg_forecast")
                except Exception as exc:
                    st.warning(f"No se pudo preparar el pronóstico del COMID {comid}: {exc}")
            with c2:
                try:
                    datos_csv = descargar_binario(f"{base_url}/get-historical-simulation-csv",
                                                  parametros({"comid": comid}))
                    st.download_button("Simulación histórica en CSV", datos_csv,
                                       file_name=f"geoglows_historico_{comid}.csv", mime="text/csv",
                                       use_container_width=True, key="dl_gg_hist")
                except Exception as exc:
                    st.warning(f"No se pudo preparar el histórico del COMID {comid}: {exc}")
        else:
            st.info("Escribe un COMID en la barra lateral para habilitar las descargas de caudal por tramo de río.")

        st.caption("Las capas siguientes son ráster GeoTIFF: se abren como enlace directo para no cargarlas en memoria.")
        for nombre, endpoint in {
            "Precipitación diaria": "daily-precipitation",
            "Días sin precipitación": "days-without-precipitation",
            "Precipitación acumulada 3 días": "3days-precipitation",
            "Humedad del suelo": "soil-moisture",
        }.items():
            st.link_button(f"Abrir {nombre}", f"{base_url}/{endpoint}", use_container_width=True)


def vista_tiempo_real(cfg):
    """Escenario de mapa + lecturas + series, todo del mismo punto activo."""
    lat, lon = cfg["lat"], cfg["lon"]

    with st.spinner("Consultando Open-Meteo, Windy y GEOGLOWS…"):
        try:
            datos = open_meteo_punto(lat, lon, cfg["refresco"])
        except Exception as exc:
            st.error(f"Open-Meteo no respondió para este punto: {exc}. Revisa tu conexión y vuelve a actualizar.")
            return

        paquete = None
        if cfg["geoglows"]:
            try:
                paquete = geoglows_paquete(cfg["geoglows_url"], str(cfg["fecha"]), cfg["comid"], cfg["refresco"])
            except Exception as exc:
                paquete = {"error": str(exc)}

    df = serie_horaria(datos)
    if df.empty:
        st.error("Open-Meteo respondió sin serie horaria utilizable para este punto.")
        return

    actual = datos.get("current", {}) or {}
    temp = actual.get("temperature_2m")
    humedad = actual.get("relative_humidity_2m")
    lluvia_hora = actual.get("precipitation")
    viento = actual.get("wind_speed_10m")
    diag = diagnostico_sequia(df)
    lluvia_7d = float(df["Precipitación (mm)"].sum())

    # ---- Tira de lecturas ---------------------------------------------
    seccion("Lecturas del punto activo",
            "Condiciones ahora mismo y acumulados de los últimos siete días en la coordenada seleccionada.",
            kicker="Open-Meteo")

    c1, c2, c3, c4, c5, c6 = st.columns(6)
    with c1:
        lectura("Temperatura", f"{temp:.1f}" if temp is not None else "—", "°C",
                f"Máx {df['Temperatura (°C)'].max():.1f}° · mín {df['Temperatura (°C)'].min():.1f}°",
                tono="info", icono="🌡️")
    with c2:
        lectura("Humedad del aire", f"{humedad:.0f}" if humedad is not None else "—", "%",
                "Humedad relativa actual", tono="info", icono="💧")
    with c3:
        lectura("Lluvia esta hora", f"{lluvia_hora:.2f}" if lluvia_hora is not None else "—", "mm",
                "Precipitación en la hora en curso", tono="info", icono="🌧️")
    with c4:
        lectura("Lluvia 7 días", f"{lluvia_7d:.1f}", "mm",
                f"{int((df['Precipitación (mm)'] > 0).sum())} horas con registro", tono="info", icono="☔")
    with c5:
        lectura("Humedad del suelo", f"{diag['suelo']:.3f}", "m³/m³",
                f"{diag['dias_secos']} días secos estimados", tono=diag["tono"], icono="🌱")
    with c6:
        lectura("Riesgo de sequía", diag["nivel"], "",
                f"Viento {viento:.0f} km/h" if viento is not None else "Cálculo con suelo y días secos",
                tono=diag["tono"], icono="🍂")

    nota(diag["mensaje"], diag["tono"])

    # ---- Pronóstico de los próximos días -------------------------------
    diario = resumen_diario(datos)
    if not diario.empty:
        seccion("Próximos días", "Máxima, mínima y lluvia total previstas por Open-Meteo.", kicker="Pronóstico")
        tarjetas_pronostico(diario)

    # ---- Escenario del mapa --------------------------------------------
    seccion("Mapa del punto", "Elige la capa que quieres ver. El mapa siempre queda centrado en tu coordenada.",
            kicker="Mapas interactivos")

    capa = st.radio("Capa del mapa", list(CAPAS_MAPA.keys()),
                    horizontal=True, label_visibility="collapsed", key="capa_mapa")
    conf = CAPAS_MAPA[capa]

    variable_malla = None
    if conf["tipo"] == "malla":
        variable_malla = st.radio(
            "Variable de la malla",
            ["temperatura", "precipitacion_24h", "humedad_suelo_prom", "sequia_valor"],
            horizontal=True, label_visibility="collapsed", key="var_malla",
            format_func=lambda v: {
                "temperatura": "Temperatura",
                "precipitacion_24h": "Precipitación 24 h",
                "humedad_suelo_prom": "Humedad del suelo",
                "sequia_valor": "Riesgo de sequía",
            }[v],
        )

    encabezado_escena(capa.split(" ", 1)[1], conf["desc"], conf["fuente"], conf.get("leyenda"))

    alto = cfg["alto_mapa"]
    if conf["tipo"] == "windy":
        mapa_windy(lat, lon, conf["overlay"], conf.get("product", "ecmwf"), zoom=cfg["zoom"], alto=alto)
    elif conf["tipo"] == "rainviewer":
        mapa_rainviewer(lat, lon, zoom=max(5, cfg["zoom"] - 1), alto=alto)
    elif conf["tipo"] == "sequia":
        mapa_sequia(lat, lon, diag["nivel"], diag["suelo"], diag["dias_secos"], zoom=cfg["zoom"], alto=alto)
    elif conf["tipo"] == "malla":
        with st.spinner("Consultando Open-Meteo en cada punto de la malla…"):
            df_malla = open_meteo_malla(lat, lon, cfg["radio_malla"], cfg["puntos_malla"], cfg["refresco"])
        mapa_malla(df_malla, lat, lon, variable_malla or "temperatura", alto=alto)
        if not df_malla.empty:
            c1, c2, c3 = st.columns([1, 1, 2])
            with c1:
                st.metric("Puntos consultados", len(df_malla))
            with c2:
                predominante = df_malla["riesgo_sequia"].mode()
                st.metric("Riesgo predominante", predominante.iloc[0] if not predominante.empty else "—")
            with c3:
                st.download_button("Descargar los puntos de la malla en CSV",
                                   csv_bytes(df_malla), file_name="open_meteo_malla.csv",
                                   mime="text/csv", use_container_width=True, key="dl_malla")

    # ---- Series horarias ------------------------------------------------
    seccion("Cómo evolucionó la variable",
            "Siete días hacia atrás y tres de pronóstico. La línea punteada marca el momento actual.",
            kicker="Serie horaria")

    etiqueta = st.radio("Variable de la serie", list(VARIABLES_SERIE.keys()),
                        horizontal=True, label_visibility="collapsed", key="var_serie")
    grafico_serie(df, etiqueta)

    with st.expander("Ver la tabla de datos horarios"):
        st.dataframe(df.tail(48), use_container_width=True, hide_index=True)

    # ---- GEOGLOWS y descargas -------------------------------------------
    panel_geoglows(paquete, cfg["geoglows"], cfg["geoglows_url"], cfg["fecha"], cfg["comid"])
    centro_descargas(datos, df, lat, lon, cfg["geoglows"], cfg["geoglows_url"], cfg["fecha"], cfg["comid"], paquete)


# ==========================================================================
# 8. VISTA: HISTÓRICO
# ==========================================================================

def cargar_historico(archivo_json, archivo_csv):
    """
    Usa el pipeline del proyecto si está disponible; si no, lee el archivo
    con pandas para que la vista siga funcionando.
    """
    detectar = None
    try:
        from pipeline.ingestion import load_json, load_csv
        from pipeline.validation import validar_estaciones
        from pipeline.transformation import estaciones_to_dataframe, detectar_anomalias
        detectar = detectar_anomalias
        con_pipeline = True
    except Exception:
        con_pipeline = False

    df = None
    origen = ""

    if archivo_json is not None:
        crudo = load_json(archivo_json) if con_pipeline else json.load(archivo_json)
        if con_pipeline and validar_estaciones(crudo):
            df = estaciones_to_dataframe(crudo)
        else:
            df = pd.json_normalize(crudo)
        origen = "JSON cargado"
    elif archivo_csv is not None:
        df = load_csv(archivo_csv) if con_pipeline else pd.read_csv(archivo_csv)
        origen = "CSV cargado"
    else:
        local = BASE_DIR / "estaciones_consolidadas.json"
        if local.exists():
            with open(local, "r", encoding="utf-8") as f:
                crudo = json.load(f)
            if con_pipeline and validar_estaciones(crudo):
                df = estaciones_to_dataframe(crudo)
            else:
                df = pd.json_normalize(crudo)
            origen = local.name

    return df, origen, con_pipeline, detectar


def anomalias_simples(df):
    """Reemplazo del pipeline: marca los SPI que se alejan más de 2 desviaciones."""
    if "spi" not in df.columns or df.empty:
        return pd.DataFrame()
    datos = df.copy()
    spi = pd.to_numeric(datos["spi"], errors="coerce")
    media, desv = spi.mean(), spi.std(ddof=0)
    if not desv or pd.isna(desv):
        return pd.DataFrame()
    datos["z"] = ((spi - media) / desv).round(2)
    return datos[datos["z"].abs() >= 2].sort_values("z")


# --- Filtros y mapas de calor del histórico --------------------------------

LAT_ECUADOR, LON_ECUADOR = (-5.1, 1.7), (-92.1, -75.1)  # continente + Galápagos
CENTINELA = -990  # el histórico marca «sin dato» con -999: no es una anomalía

ESCALAS_CALOR = {  # rojo = lo preocupante (seco en SPI, cálido en STI)
    "spi": [[0, ROJO], [0.5, "#F4F7F9"], [1, AZUL]],
    "sti": [[0, AZUL], [0.5, "#F4F7F9"], [1, ROJO]],
}
# El último número es la transparencia (0-255): el mapa base queda visible debajo del calor.
COLORES_HEATMAP_GEO = [[44, 158, 107, 40], [223, 160, 24, 115], [240, 122, 41, 155], [210, 68, 56, 195]]


def buscar_columna(df, candidatos):
    """Encuentra una columna por nombre exacto o por sufijo (p. ej. 'coordenadas.lat')."""
    bajas = {c.lower(): c for c in df.columns}
    for cand in candidatos:
        if cand in bajas:
            return bajas[cand]
    for cand in candidatos:
        for baja, original in bajas.items():
            if baja.endswith("." + cand) or baja.endswith("_" + cand):
                return original
    return None


def limpiar_centinela(df, columnas):
    """Convierte -999 en nulo para que no se confunda con una anomalía. Devuelve (df, cuántos)."""
    df = df.copy()
    total = 0
    for col in columnas:
        if col in df.columns:
            valores = pd.to_numeric(df[col], errors="coerce")
            malos = valores <= CENTINELA
            total += int(malos.sum())
            df[col] = valores.mask(malos)
    return df, total


def coordenadas_validas(df):
    """
    Devuelve (df con lat_e/lon_e, corregidas, descartadas), o (None, 0, 0) si no hay coordenadas.
    Si latitud y longitud vienen intercambiadas, se corrigen contrastando con el rango de Ecuador.
    """
    c_lat = buscar_columna(df, ["lat", "latitud", "latitude"])
    c_lon = buscar_columna(df, ["lon", "lng", "long", "longitud", "longitude"])
    if not c_lat or not c_lon:
        return None, 0, 0
    lat = pd.to_numeric(df[c_lat], errors="coerce")
    lon = pd.to_numeric(df[c_lon], errors="coerce")
    directas = lat.between(*LAT_ECUADOR) & lon.between(*LON_ECUADOR)
    invertidas = ~directas & lon.between(*LAT_ECUADOR) & lat.between(*LON_ECUADOR)
    salida = df.copy()
    salida["lat_e"] = lat.where(~invertidas, lon)
    salida["lon_e"] = lon.where(~invertidas, lat)
    valido = directas | invertidas
    return salida[valido], int(invertidas.sum()), int((~valido).sum())


def peso_calor(valores, modo):
    """Peso 0-1 para el mapa de calor: 1 = el extremo que se quiere resaltar."""
    v = pd.to_numeric(valores, errors="coerce")
    minimo, maximo = v.min(), v.max()
    if pd.isna(minimo) or maximo == minimo:
        return pd.Series(0.5, index=v.index)
    norm = (v - minimo) / (maximo - minimo)
    return 1 - norm if modo == "bajos" else norm


def variables_mapa_calor(df):
    """SPI y STI primero; luego cualquier otra columna numérica útil."""
    excluidas = {"anio", "año", "codigo", "id", "z", "lat", "lon", "latitud", "longitud", "lat_e", "lon_e"}
    cols = [c for c in ("spi", "sti") if c in df.columns]
    for c in df.columns:
        if c in cols or c.lower() in excluidas or c.lower().endswith((".lat", ".lon")):
            continue
        v = pd.to_numeric(df[c], errors="coerce")
        if v.notna().sum() >= max(3, len(df) * 0.5) and v.nunique() > 3:
            cols.append(c)
    return cols[:8]


def estaciones_para_mapa(df, variable):
    """Una fila por estación con el valor promedio de la variable bajo los filtros actuales."""
    datos = df.copy()
    datos[variable] = pd.to_numeric(datos[variable], errors="coerce")
    est = (datos.dropna(subset=[variable])
           .groupby("estacion")
           .agg(lat_e=("lat_e", "mean"), lon_e=("lon_e", "mean"),
                valor=(variable, "mean"), registros=(variable, "size"))
           .reset_index())
    est["valor_txt"] = est["valor"].round(2)
    return est


def vista_ajustada(est, ancho_px=640, alto_px=520, margen=1.5, ajuste=0.0):
    """Centro y zoom que encuadran exactamente las estaciones (deck.gl: 360° = 512·2^z px)."""
    lat_min, lat_max = float(est["lat_e"].min()), float(est["lat_e"].max())
    lon_min, lon_max = float(est["lon_e"].min()), float(est["lon_e"].max())
    dlat = max(lat_max - lat_min, 0.12) * margen   # con una sola estación se deja una ventana mínima
    dlon = max(lon_max - lon_min, 0.12) * margen
    z_lon = np.log2(ancho_px / 512 * 360 / dlon)
    z_lat = np.log2(alto_px / 512 * 360 / dlat)
    zoom = float(np.clip(min(z_lon, z_lat) + ajuste, 3, 14))
    return (lat_min + lat_max) / 2, (lon_min + lon_max) / 2, zoom


def radio_automatico(est, zoom):
    """Radio en píxeles ≈ 1,3 × distancia típica al vecino más cercano, para que el calor se una."""
    if len(est) < 2:
        return 60
    p = est[["lat_e", "lon_e"]].to_numpy(dtype=float)
    d = np.sqrt(((p[:, None, :] - p[None, :, :]) ** 2).sum(-1))
    np.fill_diagonal(d, np.inf)
    vecino_grados = float(np.median(d.min(axis=1)))
    px_por_grado = 512 * 2 ** zoom / 360
    return int(np.clip(1.3 * vecino_grados * px_por_grado, 25, 130))


def mapa_calor_estaciones(est, nombre, modo, alto=560, clave="", ajuste=0.0, radio=0):
    """Mapa de calor geográfico (pydeck): más rojo = más estaciones cercanas con valores extremos."""
    if est.empty:
        st.warning("Con estos filtros no quedan estaciones con coordenadas y valores para dibujar.")
        return
    if pdk is None:
        st.info("Instala `pydeck` para ver el mapa de calor geográfico. Abajo sigue disponible la matriz estación × año.")
        return
    est = est.copy()
    est["peso"] = peso_calor(est["valor"], modo)
    lat_c, lon_c, zoom = vista_ajustada(est, ajuste=ajuste)
    radio = int(radio) if radio else radio_automatico(est, zoom)
    capas = [
        pdk.Layer("HeatmapLayer", data=est, get_position="[lon_e, lat_e]", get_weight="peso",
                  radius_pixels=radio, intensity=1.6, threshold=0.04, opacity=0.85,
                  color_range=COLORES_HEATMAP_GEO),
        pdk.Layer("ScatterplotLayer", data=est, get_position="[lon_e, lat_e]", get_radius=800,
                  radius_min_pixels=3, radius_max_pixels=7, get_fill_color=[255, 255, 255, 220],
                  get_line_color=[10, 24, 38, 220], stroked=True, line_width_min_pixels=1,
                  pickable=True),
    ]
    vista = pdk.ViewState(latitude=lat_c, longitude=lon_c, zoom=zoom, pitch=0, min_zoom=3, max_zoom=15)
    tooltip = {"html": f"<b>{{estacion}}</b><br/>{nombre} promedio: {{valor_txt}}<br/>Registros: {{registros}}",
               "style": {"backgroundColor": "#0A1826", "color": "white", "fontSize": "12px"}}
    st.pydeck_chart(
        pdk.Deck(map_style="https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json",
                 initial_view_state=vista, layers=capas, tooltip=tooltip, height=alto),
        use_container_width=True, key=f"calor_geo_{clave}_{ajuste}_{radio}")


def matriz_calor(df, variable, nombre, modo, max_estaciones=40, clave=""):
    """Mapa de calor estación × año con el promedio anual de la variable."""
    datos = df.copy()
    datos[variable] = pd.to_numeric(datos[variable], errors="coerce")
    tabla = datos.pivot_table(index="estacion", columns="anio", values=variable, aggfunc="mean")
    tabla = tabla.dropna(how="all")
    if tabla.empty:
        st.warning("No hay valores para armar la matriz con los filtros actuales.")
        return
    tabla = tabla.loc[tabla.mean(axis=1).sort_values(ascending=(modo == "bajos")).index]
    if len(tabla) > max_estaciones:
        nota(f"Hay {len(tabla)} estaciones: la matriz muestra las {max_estaciones} más "
             f"{'bajas' if modo == 'bajos' else 'altas'}. Usa los filtros para acotar.", "info")
        tabla = tabla.head(max_estaciones)
    escala = ESCALAS_CALOR.get(variable.lower(), [[0, "#F4F7F9"], [1, AZUL]])
    limite = float(np.nanmax(np.abs(tabla.values))) if variable.lower() in ESCALAS_CALOR else None
    fig = go.Figure(go.Heatmap(
        z=tabla.values, x=[str(a) for a in tabla.columns], y=[str(e) for e in tabla.index],
        colorscale=escala, zmin=-limite if limite else None, zmax=limite,
        hoverongaps=False, xgap=1, ygap=1, colorbar=dict(title=nombre),
        hovertemplate="%{y}<br>%{x}: %{z:.2f}<extra></extra>"))
    fig.update_xaxes(type="category")
    fig.update_yaxes(type="category", autorange="reversed")
    fig = estilo_grafico(fig, alto=min(900, 140 + 22 * len(tabla)))
    fig.update_layout(hovermode="closest")
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False},
                    key=f"matriz_calor_{clave}")


LOJA_LAT, LOJA_LON = (-4.65, -3.40), (-80.45, -79.05)  # caja que encierra la provincia de Loja


def solo_loja(df):
    """Deja únicamente lo de Loja: por la columna provincia o, si no existe, por las coordenadas."""
    antes = len(df)
    col = buscar_columna(df, ["provincia"])
    if col:
        norm = df[col].astype(str).str.strip().str.lower()
        salida = df[norm == "loja"]
    else:
        coords, _, _ = coordenadas_validas(df)
        if coords is None:
            return df, 0
        dentro = coords["lat_e"].between(*LOJA_LAT) & coords["lon_e"].between(*LOJA_LON)
        salida = df.loc[coords.index[dentro]]
    return salida, antes - len(salida)


def limpiar_filtros_historico():
    """Vuelve a la pantalla vacía: borra los filtros y oculta resultados hasta un nuevo «Aplicar»."""
    for clave in ("f_anios", "f_estaciones", "f_provincias", "f_condicion", "f_rango"):
        st.session_state.pop(clave, None)
    st.session_state["hist_aplicado"] = False


def vista_historico(cfg):
    seccion("Estaciones históricas",
            "Carga el consolidado de estaciones para revisar el índice SPI, comparar años y detectar valores atípicos.",
            kicker="Archivos y pipeline")

    df, origen, con_pipeline, detectar = cargar_historico(cfg["json"], cfg["csv"])

    if df is None or df.empty:
        nota("Aún no hay datos históricos. Sube un JSON o un CSV de estaciones en la barra lateral, "
             "o deja <code>estaciones_consolidadas.json</code> junto a este archivo.")
        return

    if not con_pipeline:
        nota("No se encontraron los módulos <code>pipeline/</code>, así que el archivo se leyó directamente con pandas. "
             "Las anomalías se calculan con un criterio simple de desviación estándar.", "medio")

    columnas = set(df.columns)
    if not {"anio", "estacion", "spi"}.issubset(columnas):
        st.dataframe(df.head(50), use_container_width=True)
        nota("El archivo se cargó, pero no trae las columnas <code>anio</code>, <code>estacion</code> y <code>spi</code> "
             "que necesitan los indicadores de SPI.", "medio")
        return

    df, n_centinela = limpiar_centinela(df, ["spi", "sti"])
    if n_centinela:
        nota(f"{n_centinela} valores <code>-999</code> (sin dato) se trataron como nulos: "
             "no cuentan como sequía ni como anomalía.", "info")

    df, fuera = solo_loja(df)
    if df.empty:
        nota("En el archivo no hay registros de Loja, que es lo único que muestra este mapa.", "medio")
        return
    if fuera:
        nota(f"Se muestran solo los registros de <b>Loja</b>; {fuera} de otras provincias se dejaron fuera.", "info")

    st.sidebar.markdown("### 🔎 Filtros del histórico")
    col_prov = buscar_columna(df, ["provincia"])
    condiciones = {
        "Todas": None,
        "Sequía (SPI < −1)": lambda s: s < -1,
        "Normal (−1 a 1)": lambda s: s.between(-1, 1),
        "Húmeda (SPI > 1)": lambda s: s > 1,
    }
    spi_todo = pd.to_numeric(df["spi"], errors="coerce")
    limites = None
    if spi_todo.notna().any() and spi_todo.min() < spi_todo.max():
        limites = (float(np.floor(spi_todo.min() * 10) / 10), float(np.ceil(spi_todo.max() * 10) / 10))

    # Los filtros se envían juntos: nada se calcula ni se dibuja hasta pulsar «Aplicar filtros».
    with st.sidebar.form("filtros_historico", border=False):
        anios = st.multiselect("Filtrar por año", sorted(df["anio"].dropna().unique()), key="f_anios")
        estaciones = st.multiselect("Filtrar por estación", sorted(df["estacion"].dropna().unique()),
                                    key="f_estaciones")
        provincias = (st.multiselect("Filtrar por provincia", sorted(df[col_prov].dropna().unique()),
                                     key="f_provincias") if col_prov else [])
        condicion = st.selectbox("Condición del SPI", list(condiciones), key="f_condicion")
        rango = (st.slider("Rango de SPI", limites[0], limites[1], limites, step=0.1, key="f_rango")
                 if limites else None)
        aplicar = st.form_submit_button("Aplicar filtros", use_container_width=True, type="primary")
    st.sidebar.button("Limpiar filtros", on_click=limpiar_filtros_historico, use_container_width=True)
    if aplicar:
        st.session_state["hist_aplicado"] = True
    if not st.session_state.get("hist_aplicado"):
        nota("Aún no hay nada que mostrar. Elige tus filtros en la barra lateral y pulsa "
             "<b>Aplicar filtros</b>; sin filtros marcados se muestra todo el histórico.", "info")
        return

    filtrado = df[
        df["anio"].isin(anios if anios else df["anio"]) &
        df["estacion"].isin(estaciones if estaciones else df["estacion"])
    ]
    if col_prov and provincias:
        filtrado = filtrado[filtrado[col_prov].isin(provincias)]
    if condiciones[condicion] is not None:
        filtrado = filtrado[condiciones[condicion](pd.to_numeric(filtrado["spi"], errors="coerce"))]
    if rango and tuple(rango) != limites:
        filtrado = filtrado[pd.to_numeric(filtrado["spi"], errors="coerce").between(*rango)]

    if filtrado.empty:
        nota("Los filtros actuales no dejan ningún registro. Amplía el rango o quita algún filtro.", "medio")
        return

    spi = pd.to_numeric(filtrado["spi"], errors="coerce")
    seco = float((spi < -1).mean() * 100) if not spi.dropna().empty else 0.0
    tono_spi = "alto" if spi.mean() < -1 else "medio" if spi.mean() < -0.5 else "bajo"

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        codigos = filtrado["codigo"].nunique() if "codigo" in filtrado.columns else filtrado["estacion"].nunique()
        lectura("Estaciones", f"{codigos}", pie=f"Origen: {origen}", tono="info", icono="📍")
    with c2:
        lectura("Registros", f"{len(filtrado)}", pie="Filas tras aplicar filtros", tono="info", icono="🗂️")
    with c3:
        lectura("SPI promedio", f"{spi.mean():.2f}" if not spi.dropna().empty else "—",
                pie="Bajo −1 indica sequía meteorológica", tono=tono_spi, icono="📉")
    with c4:
        lectura("Años en sequía", f"{seco:.0f}", "%", pie="Proporción de registros con SPI menor a −1",
                tono="alto" if seco > 30 else "medio" if seco > 10 else "bajo", icono="🍂")

    seccion("Evolución del SPI por estación",
            "Cada línea es una estación. Los valores bajo cero marcan años más secos que el promedio histórico.",
            kicker="Serie anual")

    fig = go.Figure()
    paleta = [AZUL, NARANJA, VERDE, "#7C5CBF", AMBAR, ROJO, AZUL_CLARO]
    for i, (nombre, grupo) in enumerate(filtrado.groupby("estacion")):
        grupo = grupo.sort_values("anio")
        fig.add_scatter(x=grupo["anio"], y=pd.to_numeric(grupo["spi"], errors="coerce"),
                        mode="lines+markers", name=str(nombre),
                        line=dict(color=paleta[i % len(paleta)], width=2.2))
    fig.add_hline(y=0, line_width=1, line_color=GRIS)
    fig.add_hline(y=-1, line_width=1, line_dash="dot", line_color=ROJO)
    st.plotly_chart(estilo_grafico(fig, alto=420, leyenda=True), use_container_width=True,
                    config={"displayModeBar": False},
                    key=f"grafico_spi_{tuple(sorted(anios))}_{tuple(sorted(estaciones))}")

    seccion("Datos filtrados", "Los registros que cumplen todos los filtros de la barra lateral.", kicker="Tabla")
    st.dataframe(filtrado, use_container_width=True, hide_index=True, height=300)

    seccion("Mapa de calor",
            "Se recalcula con los filtros de la barra lateral. Elige la variable y qué extremo quieres resaltar.",
            kicker="Mapa de calor")
    variables = variables_mapa_calor(filtrado)
    if not variables:
        nota("No hay una variable numérica con datos suficientes para el mapa de calor.", "medio")
    else:
        st.markdown(
            "<style>"
            "[data-testid='stMain'] [data-testid='stWidgetLabel'] p,"
            "[data-testid='stMain'] div[role='radiogroup'] label p{color:" + TINTA + " !important;}"
            "</style>", unsafe_allow_html=True)
        etiqueta = lambda v: v.upper() if v.lower() in ("spi", "sti") else v
        c1, c2 = st.columns([2, 1])
        with c1:
            variable = st.selectbox("Variable del mapa de calor", variables, format_func=etiqueta,
                                    key="calor_variable")
        with c2:
            modo_txt = st.radio("Resaltar", ["Valores bajos", "Valores altos"],
                                index=0 if variable.lower() == "spi" else 1,
                                key=f"calor_modo_{variable}", horizontal=True)
        modo = "bajos" if modo_txt == "Valores bajos" else "altos"
        nombre = etiqueta(variable)
        clave = f"{variable}_{modo}_{abs(hash((tuple(anios), tuple(estaciones), tuple(provincias), condicion, tuple(rango or ()))))}"

        seccion(f"Dónde se concentra · {nombre}",
                "Más rojo = más estaciones cercanas con valores extremos. Los puntos blancos son las estaciones.",
                kicker="Mapa de calor geográfico")
        coords, corregidas, descartadas = coordenadas_validas(filtrado)
        if coords is None:
            nota("El archivo no trae columnas de latitud y longitud, así que solo se muestra la matriz estación × año.",
                 "medio")
        else:
            if corregidas:
                nota(f"{corregidas} registros tenían latitud y longitud intercambiadas; se corrigieron "
                     "(solo para el mapa) contrastando con el rango de Ecuador.", "info")
            if descartadas:
                nota(f"{descartadas} registros sin coordenadas válidas no aparecen en el mapa.", "medio")
            est = estaciones_para_mapa(coords, variable)
            k1, k2 = st.columns(2)
            with k1:
                ajuste = st.slider("Acercamiento (0 = ajustado a las estaciones)", -2.0, 3.0, 0.0, 0.5,
                                   key="calor_zoom")
            with k2:
                radio = st.slider("Radio del calor (0 = automático)", 0, 150, 0, 5, key="calor_radio")
            mapa_calor_estaciones(est, nombre, modo, clave=clave, ajuste=ajuste, radio=radio)
            if not est.empty:
                st.download_button("Descargar datos del mapa de calor en CSV",
                                   csv_bytes(est.drop(columns=["valor_txt"])),
                                   file_name=f"mapa_calor_{variable}.csv", mime="text/csv",
                                   use_container_width=True, key=f"dl_calor_{clave}")

        seccion(f"Estación × año · {nombre}",
                "Promedio anual por estación. Las estaciones con valores más extremos quedan arriba.",
                kicker="Matriz de calor")
        matriz_calor(filtrado, variable, nombre, modo, clave=clave)

    seccion("Valores atípicos", "Registros que se alejan del comportamiento normal de la serie.", kicker="Calidad de datos")
    anomalias = detectar(filtrado) if (con_pipeline and detectar) else anomalias_simples(filtrado)
    if anomalias is None or anomalias.empty:
        nota("No se detectaron valores atípicos con los filtros actuales.", "bajo")
    else:
        st.dataframe(anomalias, use_container_width=True, hide_index=True)

    c1, c2 = st.columns(2)
    with c1:
        st.download_button("Descargar histórico filtrado en CSV", csv_bytes(filtrado),
                           file_name="historico_filtrado.csv", mime="text/csv",
                           use_container_width=True, key="dl_hist")
    with c2:
        if anomalias is not None and not anomalias.empty:
            st.download_button("Descargar anomalías en CSV", csv_bytes(anomalias),
                               file_name="anomalias_estaciones.csv", mime="text/csv",
                               use_container_width=True, key="dl_anom")


# ==========================================================================
# 9. CONTROLES Y ARRANQUE
# ==========================================================================

def controles():
    """Todo lo configurable vive en la barra lateral; el resto es lectura."""
    st.sidebar.markdown("### 🧭 Vista")
    vista = st.sidebar.radio("Vista", ["Tiempo real", "Histórico"], label_visibility="collapsed")

    cfg = {"vista": vista, "json": None, "csv": None}

    if "refresco" not in st.session_state:
        st.session_state.refresco = 0

    if vista == "Tiempo real":
        st.sidebar.markdown("### 📍 Ubicación")
        sitio = st.sidebar.selectbox("Sitio de referencia", list(SITIOS_ECUADOR.keys()),
                                    index=list(SITIOS_ECUADOR).index("Loja · Loja"))
        coordenadas = SITIOS_ECUADOR[sitio]
        lat_def, lon_def = coordenadas if coordenadas else (-1.8312, -78.1834)
        lat = st.sidebar.number_input("Latitud", value=float(lat_def), format="%.4f", min_value=-90.0, max_value=90.0)
        lon = st.sidebar.number_input("Longitud", value=float(lon_def), format="%.4f", min_value=-180.0, max_value=180.0)

        st.sidebar.markdown("### 🗺️ Mapa")
        zoom = st.sidebar.slider("Acercamiento", 4, 11, 8)
        alto_mapa = st.sidebar.select_slider("Alto del mapa", options=[480, 620, 760], value=620)
        radio_malla = st.sidebar.slider("Radio de la malla Open-Meteo (grados)", 0.15, 0.75, 0.35, 0.05,
                                        help="Define el área alrededor del punto cuando eliges la capa de malla.")
        puntos_malla = st.sidebar.select_slider("Resolución de la malla", options=[3, 5, 7], value=3,
                                                help="3 = 9 consultas · 5 = 25 · 7 = 49. Más puntos tardan más.")

        st.sidebar.markdown("### 🇪🇨 GEOGLOWS / INAMHI")
        activar = st.sidebar.checkbox("Consultar alertas nacionales", value=True)
        url = st.sidebar.text_input("URL base", value=URL_GEOGLOWS).rstrip("/")
        fecha = st.sidebar.date_input("Fecha de alertas", value=date.today())
        comid = st.sidebar.text_input("COMID del tramo de río (opcional)", value="").strip()

        st.sidebar.markdown("### ⚡ Actualización")
        intervalo = st.sidebar.slider("Refrescar cada (segundos)", 30, 300, 120, 30,
                                      help="Solo refresca los datos en segundo plano. Si cambias la ubicación, se actualiza al instante.")
        if st.sidebar.button("🔄 Actualizar ahora", use_container_width=True):
            st.session_state.refresco += 1
            st.cache_data.clear()
            st.rerun()

        cfg.update({
            "sitio": sitio, "lat": lat, "lon": lon, "zoom": zoom, "alto_mapa": alto_mapa,
            "radio_malla": radio_malla, "puntos_malla": puntos_malla,
            "geoglows": activar, "geoglows_url": url, "fecha": fecha, "comid": comid,
            "intervalo": intervalo, "refresco": st.session_state.refresco,
        })
    else:
        st.sidebar.markdown("### 📂 Archivos")
        cfg["json"] = st.sidebar.file_uploader("Subir JSON de estaciones", type=["json"])
        cfg["csv"] = st.sidebar.file_uploader("Subir CSV de estaciones", type=["csv"])
        cfg.update({"sitio": "Archivos locales", "lat": -1.8312, "lon": -78.1834})

    return cfg


def main():
    aplicar_estilo()
    cfg = controles()

    fuentes = 2 + (1 if cfg.get("geoglows") else 0) if cfg["vista"] == "Tiempo real" else 1
    cabecera(cfg["lat"], cfg["lon"], cfg["sitio"], fuentes)

    if cfg["vista"] == "Tiempo real":
        render = vista_tiempo_real
        if hasattr(st, "fragment"):
            render = st.fragment(run_every=f"{cfg['intervalo']}s")(vista_tiempo_real)
        render(cfg)
    else:
        vista_historico(cfg)

    st.markdown(
        f"<p style='margin-top:2.5rem;color:{GRIS};font-size:.8rem'>"
        "Fuentes: Open-Meteo · Windy (ECMWF y radar) · RainViewer · GEOGLOWS / INAMHI · OpenStreetMap. "
        "Los datos son de acceso público y se consultan en vivo desde este panel.</p>",
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
