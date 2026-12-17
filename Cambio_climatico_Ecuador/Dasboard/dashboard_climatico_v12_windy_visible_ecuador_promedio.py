import streamlit as st
import json
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
from datetime import date
import sys


# ==========================================
# UX/UI MASTER THEME
# ==========================================
PRIMARY = "#0F766E"
PRIMARY_DARK = "#115E59"
ACCENT = "#F59E0B"
DANGER = "#DC2626"
WARNING = "#D97706"
SUCCESS = "#059669"
INK = "#0F172A"
MUTED = "#64748B"
SURFACE = "#FFFFFF"
SOFT_BG = "#F5F8F7"
BORDER = "#DDE7E4"


def apply_professional_theme():
    """Aplica una capa visual profesional para dashboards climáticos."""
    px.defaults.template = "plotly_white"
    st.markdown(
        f"""
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

            html, body, [class*="css"] {{
                font-family: 'Inter', 'Segoe UI', sans-serif;
            }}

            .stApp {{
                background:
                    radial-gradient(circle at top left, rgba(15,118,110,0.12), transparent 28rem),
                    linear-gradient(180deg, #F7FBFA 0%, #EEF6F3 48%, #F8FAFC 100%);
                color: {INK};
            }}

            .block-container {{
                padding-top: 1.4rem;
                padding-bottom: 3rem;
                max-width: 1440px;
            }}

            [data-testid="stSidebar"] {{
                background: linear-gradient(180deg, #073B3A 0%, #0F766E 55%, #134E4A 100%);
                border-right: 1px solid rgba(255,255,255,0.12);
            }}

            [data-testid="stSidebar"] * {{
                color: #ECFEFF !important;
            }}

            [data-testid="stSidebar"] input,
            [data-testid="stSidebar"] textarea,
            [data-testid="stSidebar"] [data-baseweb="select"] * {{
                color: {INK} !important;
            }}

            [data-testid="stSidebar"] .stButton > button {{
                background: #ECFEFF;
                color: {PRIMARY_DARK} !important;
                border: 0;
                border-radius: 14px;
                font-weight: 800;
                box-shadow: 0 12px 24px rgba(0,0,0,0.20);
            }}

            [data-testid="stSidebar"] .stSlider [data-baseweb="slider"] div {{
                color: #ECFEFF !important;
            }}

            h1, h2, h3, h4 {{
                color: {INK};
                letter-spacing: -0.03em;
            }}

            div[data-testid="stMetric"] {{
                background: rgba(255,255,255,0.90);
                border: 1px solid {BORDER};
                border-radius: 18px;
                padding: 16px 18px;
                box-shadow: 0 14px 35px rgba(15, 23, 42, 0.06);
            }}

            div[data-testid="stMetricValue"] {{
                color: {PRIMARY_DARK};
                font-weight: 800;
            }}

            div[data-testid="stExpander"] {{
                border: 1px solid {BORDER};
                border-radius: 18px;
                overflow: hidden;
                background: rgba(255,255,255,0.78);
            }}

            .stTabs [data-baseweb="tab-list"] {{
                gap: 0.5rem;
                background: rgba(255,255,255,0.72);
                padding: 0.45rem;
                border: 1px solid {BORDER};
                border-radius: 18px;
            }}

            .stTabs [data-baseweb="tab"] {{
                border-radius: 14px;
                padding: 0.75rem 1rem;
                font-weight: 700;
            }}

            .stTabs [aria-selected="true"] {{
                background: linear-gradient(135deg, {PRIMARY} 0%, #14B8A6 100%);
                color: white !important;
            }}

            .stDownloadButton > button, .stLinkButton > a {{
                border-radius: 14px !important;
                border: 1px solid rgba(15,118,110,0.20) !important;
                font-weight: 800 !important;
            }}

            .hero-card {{
                position: relative;
                overflow: hidden;
                border-radius: 28px;
                padding: 30px 34px;
                margin-bottom: 1.2rem;
                color: white;
                background:
                    linear-gradient(135deg, rgba(6,78,59,0.97) 0%, rgba(15,118,110,0.95) 48%, rgba(20,184,166,0.88) 100%),
                    url('https://images.unsplash.com/photo-1500530855697-b586d89ba3ee?auto=format&fit=crop&w=1600&q=70');
                background-size: cover;
                background-position: center;
                box-shadow: 0 30px 70px rgba(15, 118, 110, 0.26);
            }}

            .hero-card:after {{
                content: "";
                position: absolute;
                width: 320px;
                height: 320px;
                right: -90px;
                top: -110px;
                border-radius: 50%;
                background: rgba(255,255,255,0.16);
            }}

            .hero-eyebrow {{
                display: inline-flex;
                align-items: center;
                gap: 8px;
                padding: 6px 12px;
                border-radius: 999px;
                background: rgba(255,255,255,0.16);
                border: 1px solid rgba(255,255,255,0.24);
                font-size: 0.82rem;
                font-weight: 800;
                text-transform: uppercase;
                letter-spacing: 0.06em;
            }}

            .hero-title {{
                position: relative;
                z-index: 1;
                max-width: 850px;
                margin: 18px 0 8px 0;
                font-size: clamp(2rem, 4vw, 3.5rem);
                line-height: 1.02;
                font-weight: 850;
                letter-spacing: -0.055em;
            }}

            .hero-subtitle {{
                position: relative;
                z-index: 1;
                max-width: 860px;
                color: rgba(255,255,255,0.86);
                font-size: 1.05rem;
                line-height: 1.65;
                margin-bottom: 20px;
            }}

            .hero-chips {{
                position: relative;
                z-index: 1;
                display: flex;
                gap: 10px;
                flex-wrap: wrap;
            }}

            .chip {{
                display: inline-flex;
                align-items: center;
                gap: 8px;
                padding: 8px 12px;
                border-radius: 999px;
                background: rgba(255,255,255,0.16);
                border: 1px solid rgba(255,255,255,0.22);
                color: white;
                font-weight: 700;
                font-size: 0.88rem;
            }}

            .section-title {{
                display:flex;
                align-items:center;
                justify-content:space-between;
                gap: 1rem;
                margin: 1.35rem 0 0.75rem 0;
            }}

            .section-title h2, .section-title h3 {{
                margin:0;
            }}

            .section-kicker {{
                color: {PRIMARY_DARK};
                font-size: 0.82rem;
                font-weight: 850;
                letter-spacing: 0.06em;
                text-transform: uppercase;
            }}

            .glass-card {{
                background: rgba(255,255,255,0.88);
                border: 1px solid rgba(221,231,228,0.95);
                border-radius: 22px;
                padding: 18px 18px;
                box-shadow: 0 18px 45px rgba(15, 23, 42, 0.07);
            }}

            .kpi-card {{
                min-height: 138px;
                background: rgba(255,255,255,0.92);
                border: 1px solid rgba(221,231,228,0.96);
                border-radius: 22px;
                padding: 18px;
                box-shadow: 0 18px 45px rgba(15, 23, 42, 0.07);
            }}

            .kpi-label {{
                color: {MUTED};
                font-size: 0.86rem;
                font-weight: 800;
                margin-bottom: 8px;
            }}

            .kpi-value {{
                color: {INK};
                font-size: 2rem;
                line-height: 1.0;
                font-weight: 850;
                letter-spacing: -0.05em;
            }}

            .kpi-caption {{
                color: {MUTED};
                margin-top: 10px;
                font-size: 0.86rem;
                line-height: 1.45;
            }}

            .status-grid {{
                display: grid;
                grid-template-columns: repeat(3, minmax(0, 1fr));
                gap: 14px;
                margin: 0.4rem 0 1rem 0;
            }}

            .source-card {{
                background: rgba(255,255,255,0.90);
                border: 1px solid {BORDER};
                border-radius: 20px;
                padding: 15px 16px;
                box-shadow: 0 16px 38px rgba(15,23,42,0.06);
            }}

            .source-title {{
                display:flex;
                align-items:center;
                gap: 8px;
                font-weight: 850;
                color: {INK};
                margin-bottom: 5px;
            }}

            .source-caption {{
                color: {MUTED};
                font-size: 0.84rem;
                line-height: 1.35;
            }}

            .pulse-dot {{
                width: 10px;
                height: 10px;
                border-radius: 50%;
                background: {SUCCESS};
                box-shadow: 0 0 0 6px rgba(5,150,105,0.12);
            }}

            .insight {{
                border-radius: 18px;
                padding: 14px 16px;
                border: 1px solid rgba(15,118,110,0.15);
                background: linear-gradient(135deg, rgba(240,253,250,0.96), rgba(255,255,255,0.95));
                color: {INK};
                margin: 0.7rem 0 1rem 0;
                font-weight: 600;
            }}

            .alert-high {{ border-left: 6px solid {DANGER}; }}
            .alert-medium {{ border-left: 6px solid {WARNING}; }}
            .alert-low {{ border-left: 6px solid {SUCCESS}; }}

            .sidebar-brand {{
                padding: 0.4rem 0 0.7rem 0;
            }}

            .sidebar-brand-title {{
                font-size: 1.25rem;
                font-weight: 850;
                letter-spacing: -0.04em;
                color: white !important;
            }}

            .sidebar-brand-caption {{
                color: rgba(236,254,255,0.74) !important;
                font-size: 0.84rem;
                line-height: 1.35;
                margin-top: 4px;
            }}

            @media (max-width: 900px) {{
                .status-grid {{ grid-template-columns: 1fr; }}
                .hero-card {{ padding: 24px; }}
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_hero():
    """Encabezado principal V2 con diseño tipo command center."""
    st.markdown(
        """
        <div class="uxv2-hero">
            <div class="uxv2-hero-left">
                <div class="uxv2-stamp">☀️ REDISEÑO UX/UI V12 WINDY VISIBLE + ECUADOR</div>
                <h1>Climate Intelligence Dashboard · Azul oscuro legible</h1>
                <p>
                    Panel hidrometeorológico para monitoreo operativo de Ecuador: mapas Windy,
                    series Open-Meteo, alertas GEOGLOWS y exportación técnica en una sola vista ejecutiva.
                </p>
                <div class="uxv2-badges">
                    <span>🌡️ Temperatura</span>
                    <span>🌧️ Precipitación</span>
                    <span>☔ Lluvias</span>
                    <span>🍂 Sequía</span>
                    <span>🇪🇨 GEOGLOWS</span>
                </div>
            </div>
            <div class="uxv2-hero-right">
                <div class="uxv2-radar-ring">
                    <div class="uxv2-radar-core">🌎</div>
                </div>
                <div class="uxv2-mini-panel">
                    <b>Estado del sistema</b><br/>
                    <span>Open-Meteo + Windy + GEOGLOWS sincronizados</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_header(title, subtitle=None, kicker="Panel operativo"):
    """Título de sección con jerarquía visual consistente."""
    subtitle_html = f"<p style='margin:6px 0 0 0;color:{MUTED};line-height:1.5'>{subtitle}</p>" if subtitle else ""
    st.markdown(
        f"""
        <div class="section-title">
            <div>
                <div class="section-kicker">{kicker}</div>
                <h2>{title}</h2>
                {subtitle_html}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def metric_card(label, value, caption="", icon="", alert_level="low"):
    """Tarjeta KPI compacta con icono y texto auxiliar."""
    st.markdown(
        f"""
        <div class="kpi-card alert-{alert_level}">
            <div class="kpi-label">{icon} {label}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-caption">{caption}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def detail_metric_card(label, value, helper_text=""):
    """Tarjeta de dato clave con etiqueta grande y alto contraste."""
    helper_html = f'<div class="detail-metric-helper">{helper_text}</div>' if helper_text else ''
    st.markdown(
        f"""
        <div class="detail-metric-card">
            <div class="detail-metric-label">{label}</div>
            <div class="detail-metric-value">{value}</div>
            {helper_html}
        </div>
        """,
        unsafe_allow_html=True,
    )



def summary_metric_card(label, value, helper_text=""):
    """Tarjeta resumen para GEOGLOWS con mejor lectura que st.metric."""
    helper_html = f'<div class="summary-metric-helper">{helper_text}</div>' if helper_text else ''
    st.markdown(
        f"""
        <div class="summary-metric-card">
            <div class="summary-metric-label">{label}</div>
            <div class="summary-metric-value">{value}</div>
            {helper_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def insight_box(message, level="low"):
    """Mensaje destacado para diagnóstico climático."""
    st.markdown(
        f"<div class='insight alert-{level}'>{message}</div>",
        unsafe_allow_html=True,
    )


def style_plotly(fig, height=None):
    """Estiliza gráficos Plotly para modo oscuro azul, manteniendo alto contraste."""
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(15, 23, 42, 0)",
        plot_bgcolor="rgba(15, 32, 58, 0.92)",
        font=dict(family="Inter, Segoe UI, sans-serif", color="#E5F1FF"),
        hovermode="x unified",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            bgcolor="rgba(15,32,58,0)",
            font=dict(color="#D8E8FF"),
        ),
        margin=dict(l=24, r=24, t=58, b=24),
        title=dict(font=dict(size=18, color="#F8FBFF")),
    )
    if height:
        fig.update_layout(height=height)
    fig.update_xaxes(gridcolor="rgba(148, 163, 184, 0.24)", zeroline=False, color="#D8E8FF")
    fig.update_yaxes(gridcolor="rgba(148, 163, 184, 0.24)", zeroline=False, color="#D8E8FF")
    return fig




def apply_visible_redesign_v2():
    """Rediseño V3: paleta suave, legible y con alto contraste para datos críticos."""
    st.markdown(
        """
        <style>
            :root {
                --ux-bg: #F5F7FA;
                --ux-surface: #FFFFFF;
                --ux-surface-soft: #F0F7F7;
                --ux-surface-warm: #FFF8EC;
                --ux-ink: #102A43;
                --ux-ink-soft: #243B53;
                --ux-muted: #52606D;
                --ux-border: #D9E2EC;
                --ux-primary: #3A7D7C;
                --ux-primary-soft: #DFF3F1;
                --ux-secondary: #557A95;
                --ux-secondary-soft: #E6EEF5;
                --ux-success: #4C956C;
                --ux-success-soft: #E5F4EA;
                --ux-warning: #B7791F;
                --ux-warning-soft: #FFF3D8;
                --ux-danger: #B75D5D;
                --ux-danger-soft: #FCE8E8;
            }

            /* Base general clara y tranquila */
            .stApp {
                background:
                    radial-gradient(circle at 8% 5%, rgba(58,125,124,0.12), transparent 25rem),
                    radial-gradient(circle at 92% 16%, rgba(85,122,149,0.10), transparent 28rem),
                    linear-gradient(180deg, #F7FAFC 0%, #F5F7FA 52%, #EEF4F7 100%) !important;
                color: var(--ux-ink) !important;
            }

            .block-container {
                max-width: 1500px !important;
                padding-top: 1rem !important;
            }

            header[data-testid="stHeader"] {
                background: rgba(255,255,255,0) !important;
            }

            h1, h2, h3, h4, h5, h6, p, span, label, div {
                color: inherit;
            }

            /* Sidebar clara: mejor lectura en formularios, selectores y fechas */
            [data-testid="stSidebar"] {
                background: linear-gradient(180deg, #FFFFFF 0%, #F0F7F7 100%) !important;
                border-right: 1px solid var(--ux-border) !important;
                box-shadow: 12px 0 32px rgba(16,42,67,0.05) !important;
            }

            [data-testid="stSidebar"] h1,
            [data-testid="stSidebar"] h2,
            [data-testid="stSidebar"] h3,
            [data-testid="stSidebar"] p,
            [data-testid="stSidebar"] label,
            [data-testid="stSidebar"] span,
            [data-testid="stSidebar"] div {
                color: var(--ux-ink) !important;
            }

            [data-testid="stSidebar"] .stMarkdown,
            [data-testid="stSidebar"] small {
                color: var(--ux-muted) !important;
            }

            [data-testid="stSidebar"] input,
            [data-testid="stSidebar"] textarea,
            [data-testid="stSidebar"] [data-baseweb="select"] span,
            [data-testid="stSidebar"] [data-baseweb="select"] div {
                color: var(--ux-ink) !important;
                background-color: #FFFFFF !important;
            }

            [data-testid="stSidebar"] .stButton > button {
                background: linear-gradient(135deg, #DFF3F1, #E6EEF5) !important;
                color: var(--ux-ink) !important;
                border: 1px solid #BFD7D9 !important;
                border-radius: 14px !important;
                font-weight: 850 !important;
                box-shadow: 0 10px 24px rgba(58,125,124,0.12) !important;
            }

            [data-testid="stSidebar"] .stButton > button:hover {
                border-color: var(--ux-primary) !important;
                color: var(--ux-primary) !important;
            }

            /* Hero claro con texto oscuro: ya no hay letras perdidas */
            .uxv2-hero {
                display: grid;
                grid-template-columns: minmax(0, 1.6fr) 390px;
                gap: 26px;
                align-items: center;
                margin: 0.3rem 0 1.4rem 0;
                padding: 34px;
                border-radius: 30px;
                background:
                    radial-gradient(circle at 90% 10%, rgba(58,125,124,0.16), transparent 18rem),
                    linear-gradient(135deg, #FFFFFF 0%, #F0F7F7 48%, #E6EEF5 100%) !important;
                border: 1px solid var(--ux-border) !important;
                box-shadow: 0 24px 60px rgba(16, 42, 67, 0.10) !important;
                overflow: hidden;
                position: relative;
            }

            .uxv2-hero:before {
                content: "";
                position: absolute;
                inset: 0;
                background-image:
                    linear-gradient(rgba(85,122,149,0.08) 1px, transparent 1px),
                    linear-gradient(90deg, rgba(85,122,149,0.08) 1px, transparent 1px);
                background-size: 34px 34px;
                mask-image: linear-gradient(90deg, black, transparent 88%);
                pointer-events: none;
            }

            .uxv2-hero-left, .uxv2-hero-right { position: relative; z-index: 1; }

            .uxv2-stamp {
                display: inline-flex;
                padding: 8px 13px;
                border-radius: 999px;
                color: #23595A !important;
                background: #DFF3F1 !important;
                border: 1px solid #BFD7D9 !important;
                font-size: .78rem;
                font-weight: 950;
                letter-spacing: .08em;
            }

            .uxv2-hero h1 {
                color: var(--ux-ink) !important;
                font-size: clamp(2.1rem, 4.6vw, 4.1rem) !important;
                line-height: .98 !important;
                margin: 18px 0 12px 0 !important;
                letter-spacing: -.065em !important;
                max-width: 940px;
            }

            .uxv2-hero p {
                color: var(--ux-muted) !important;
                font-size: 1.06rem !important;
                line-height: 1.7 !important;
                max-width: 850px;
                font-weight: 500 !important;
            }

            .uxv2-badges { display:flex; flex-wrap:wrap; gap:10px; margin-top:22px; }
            .uxv2-badges span {
                color: var(--ux-ink-soft) !important;
                background: rgba(255,255,255,.78) !important;
                border: 1px solid var(--ux-border) !important;
                padding: 10px 13px;
                border-radius: 999px;
                font-weight: 850;
                box-shadow: 0 8px 18px rgba(16,42,67,0.05);
            }

            .uxv2-hero-right {
                min-height: 250px;
                display: grid;
                place-items: center;
            }
            .uxv2-radar-ring {
                width: 220px;
                height: 220px;
                border-radius: 999px;
                display: grid;
                place-items: center;
                background:
                    repeating-radial-gradient(circle, rgba(58,125,124,.13) 0 2px, transparent 2px 28px),
                    conic-gradient(from 90deg, rgba(58,125,124,.0), rgba(58,125,124,.42), rgba(85,122,149,.0));
                box-shadow: 0 0 60px rgba(58,125,124,.16);
            }
            .uxv2-radar-core {
                width: 112px;
                height: 112px;
                display: grid;
                place-items: center;
                border-radius: 999px;
                background: linear-gradient(135deg, #FFFFFF, #DFF3F1) !important;
                font-size: 3rem;
                box-shadow: inset 0 -12px 26px rgba(58,125,124,.10), 0 18px 38px rgba(16,42,67,.14);
            }
            .uxv2-mini-panel {
                position: absolute;
                right: 6px;
                bottom: 12px;
                max-width: 260px;
                padding: 14px 16px;
                border-radius: 18px;
                background: rgba(255,255,255,.86) !important;
                border: 1px solid var(--ux-border) !important;
                color: var(--ux-ink) !important;
                box-shadow: 0 12px 30px rgba(16,42,67,0.10);
            }
            .uxv2-mini-panel b { color: var(--ux-ink) !important; }
            .uxv2-mini-panel span { color: var(--ux-muted) !important; font-size:.9rem; }

            /* Cabeceras de sección */
            .section-title {
                padding: 18px 20px !important;
                border-radius: 22px !important;
                background: rgba(255,255,255,.92) !important;
                border: 1px solid var(--ux-border) !important;
                box-shadow: 0 16px 40px rgba(16,42,67,.07) !important;
            }
            .section-kicker {
                color: var(--ux-primary) !important;
            }
            .section-title h2,
            .section-title h3 {
                color: var(--ux-ink) !important;
                font-size: 1.6rem !important;
            }
            .section-title p { color: var(--ux-muted) !important; }

            /* Fuentes sincronizadas */
            .status-grid {
                grid-template-columns: repeat(3, minmax(0, 1fr)) !important;
                gap: 16px !important;
            }
            .source-card {
                position: relative;
                overflow: hidden;
                min-height: 108px;
                background: linear-gradient(135deg, #FFFFFF, #F0F7F7) !important;
                border: 1px solid var(--ux-border) !important;
                border-radius: 22px !important;
                box-shadow: 0 16px 38px rgba(16,42,67,.07) !important;
            }
            .source-card:after {
                content:"";
                position:absolute;
                width: 105px;
                height: 105px;
                right: -34px;
                top: -34px;
                border-radius: 999px;
                background: rgba(58,125,124,.10);
            }
            .source-title { font-size: 1.02rem !important; color: var(--ux-ink) !important; }
            .source-caption { color: var(--ux-muted) !important; }
            .pulse-dot { background: var(--ux-success) !important; box-shadow: 0 0 0 7px rgba(76,149,108,.14) !important; }

            /* Resumen ejecutivo: fondos claros y números legibles */
            .uxv2-command-grid {
                display:grid;
                grid-template-columns: repeat(4, minmax(0, 1fr));
                gap: 16px;
                margin: 1rem 0 1.1rem 0;
            }
            .uxv2-command-card {
                padding: 18px;
                border-radius: 22px;
                color: var(--ux-ink) !important;
                background: linear-gradient(135deg, #FFFFFF 0%, #F6FAFB 100%) !important;
                border: 1px solid var(--ux-border) !important;
                box-shadow: 0 18px 44px rgba(16,42,67,.08) !important;
                min-height: 120px;
                border-top: 5px solid #BFD7D9 !important;
            }
            .uxv2-command-label {
                color: var(--ux-muted) !important;
                font-weight: 850;
                font-size: .8rem;
                letter-spacing: .06em;
                text-transform: uppercase;
            }
            .uxv2-command-value {
                margin-top: 10px;
                color: var(--ux-ink) !important;
                font-size: 1.55rem;
                font-weight: 950;
                letter-spacing: -.04em;
            }
            .uxv2-command-caption {
                margin-top: 7px;
                color: var(--ux-muted) !important;
                font-size: .88rem;
                line-height: 1.4;
            }

            /* KPIs importantes: texto oscuro, bordes suaves */
            .kpi-card {
                min-height: 164px !important;
                border-radius: 24px !important;
                padding: 21px !important;
                background: linear-gradient(180deg, #FFFFFF 0%, #F8FAFC 100%) !important;
                border: 1px solid var(--ux-border) !important;
                box-shadow: 0 18px 46px rgba(16,42,67,.08) !important;
                transition: transform .18s ease, box-shadow .18s ease;
            }
            .kpi-card:hover {
                transform: translateY(-2px);
                box-shadow: 0 24px 56px rgba(16,42,67,.11) !important;
            }
            .kpi-label { color: var(--ux-muted) !important; font-size: .9rem !important; }
            .kpi-value { color: var(--ux-ink) !important; font-size: 2.25rem !important; }
            .kpi-caption { color: var(--ux-muted) !important; }
            .alert-high { border-left: 8px solid var(--ux-danger) !important; background: linear-gradient(180deg, #FFFFFF, var(--ux-danger-soft)) !important; }
            .alert-medium { border-left: 8px solid var(--ux-warning) !important; background: linear-gradient(180deg, #FFFFFF, var(--ux-warning-soft)) !important; }
            .alert-low { border-left: 8px solid var(--ux-success) !important; background: linear-gradient(180deg, #FFFFFF, var(--ux-success-soft)) !important; }

            .insight {
                border-radius: 22px !important;
                padding: 18px 20px !important;
                background: linear-gradient(135deg, #FFFFFF, #FFF8EC) !important;
                color: var(--ux-ink) !important;
                box-shadow: 0 16px 40px rgba(16,42,67,.07) !important;
                border: 1px solid var(--ux-border) !important;
                font-weight: 700 !important;
            }

            /* st.metric nativo: etiquetas y valores críticos siempre visibles */
            div[data-testid="stMetric"] {
                border-radius: 22px !important;
                background: linear-gradient(180deg, #FFFFFF, #F8FAFC) !important;
                border: 1px solid var(--ux-border) !important;
                box-shadow: 0 16px 38px rgba(16,42,67,.07) !important;
            }
            div[data-testid="stMetricLabel"],
            div[data-testid="stMetricLabel"] * {
                color: var(--ux-muted) !important;
                font-weight: 800 !important;
            }
            div[data-testid="stMetricValue"],
            div[data-testid="stMetricValue"] * {
                color: var(--ux-ink) !important;
                font-weight: 900 !important;
            }
            div[data-testid="stMetricDelta"],
            div[data-testid="stMetricDelta"] * {
                color: var(--ux-primary) !important;
            }

            /* Tabs claros; ya no hay azul intenso ni texto perdido */
            .stTabs [data-baseweb="tab-list"] {
                padding: .6rem !important;
                border-radius: 22px !important;
                background: rgba(255,255,255,.92) !important;
                border: 1px solid var(--ux-border) !important;
                box-shadow: 0 12px 30px rgba(16,42,67,.06) !important;
            }
            .stTabs [data-baseweb="tab"] {
                color: var(--ux-muted) !important;
                font-weight: 900 !important;
                border-radius: 16px !important;
            }
            .stTabs [aria-selected="true"] {
                background: #DFF3F1 !important;
                color: var(--ux-ink) !important;
                border: 1px solid #BFD7D9 !important;
            }

            /* Botones y enlaces suaves */
            .stDownloadButton > button, .stLinkButton > a {
                min-height: 48px !important;
                border-radius: 16px !important;
                background: linear-gradient(135deg, #FFFFFF, #F0F7F7) !important;
                border: 1px solid #BFD7D9 !important;
                color: var(--ux-ink) !important;
                font-weight: 900 !important;
                box-shadow: 0 10px 24px rgba(16,42,67,.06) !important;
            }
            .stDownloadButton > button:hover, .stLinkButton > a:hover {
                border-color: var(--ux-primary) !important;
                color: var(--ux-primary) !important;
            }

            /* Alertas nativas de Streamlit con contraste estable */
            [data-testid="stAlert"] {
                border-radius: 18px !important;
                border: 1px solid var(--ux-border) !important;
            }
            [data-testid="stAlert"] * {
                color: var(--ux-ink) !important;
            }

            /* Dataframes y expanders */
            [data-testid="stDataFrame"] {
                border-radius: 18px !important;
                overflow: hidden !important;
                box-shadow: 0 14px 34px rgba(16,42,67,.07) !important;
            }
            div[data-testid="stExpander"] {
                border: 1px solid var(--ux-border) !important;
                border-radius: 18px !important;
                background: rgba(255,255,255,.92) !important;
            }
            div[data-testid="stExpander"] * {
                color: var(--ux-ink) !important;
            }

            /* Inputs principales fuera del sidebar */
            input, textarea, [data-baseweb="select"] span, [data-baseweb="select"] div {
                color: var(--ux-ink) !important;
            }

            iframe {
                border-radius: 18px !important;
                box-shadow: 0 16px 40px rgba(16,42,67,.10) !important;
            }

            [data-testid="stCaptionContainer"] p {
                color: var(--ux-muted) !important;
                font-size: 0.93rem !important;
                line-height: 1.5 !important;
            }

            .detail-panel-title {
                color: var(--ux-ink) !important;
                font-size: 1.05rem !important;
                font-weight: 900 !important;
                margin: 0 0 .75rem 0 !important;
            }

            .detail-metric-card {
                background: linear-gradient(180deg, #FFFFFF 0%, #F8FBFD 100%) !important;
                border: 1px solid var(--ux-border) !important;
                border-radius: 20px !important;
                padding: 16px 16px 14px 16px !important;
                box-shadow: 0 14px 32px rgba(16,42,67,.07) !important;
                margin-bottom: 14px !important;
                min-height: 102px !important;
            }

            .detail-metric-label {
                color: var(--ux-ink-soft) !important;
                font-size: 1rem !important;
                line-height: 1.35 !important;
                font-weight: 850 !important;
                margin-bottom: 10px !important;
            }

            .detail-metric-value {
                color: var(--ux-ink) !important;
                font-size: 2.05rem !important;
                line-height: 1.05 !important;
                font-weight: 950 !important;
                letter-spacing: -.04em !important;
            }

            .detail-metric-helper {
                color: var(--ux-muted) !important;
                font-size: .92rem !important;
                line-height: 1.4 !important;
                margin-top: 8px !important;
            }

            .summary-metric-card {
                background: linear-gradient(180deg, #FFFFFF 0%, #F7FAFC 100%) !important;
                border: 1px solid var(--ux-border) !important;
                border-radius: 20px !important;
                padding: 16px 16px 14px 16px !important;
                box-shadow: 0 14px 32px rgba(16,42,67,.07) !important;
                min-height: 108px !important;
            }

            .summary-metric-label {
                color: var(--ux-ink-soft) !important;
                font-size: .96rem !important;
                line-height: 1.35 !important;
                font-weight: 850 !important;
                min-height: 2.4em !important;
                display: flex !important;
                align-items: flex-start !important;
            }

            .summary-metric-value {
                color: var(--ux-ink) !important;
                font-size: 2.15rem !important;
                line-height: 1.05 !important;
                font-weight: 950 !important;
                letter-spacing: -.04em !important;
                margin-top: 8px !important;
            }

            .summary-metric-helper {
                color: var(--ux-muted) !important;
                font-size: .9rem !important;
                line-height: 1.35 !important;
                margin-top: 8px !important;
            }

            .windy-forecast-card {
                margin: 1rem 0 1.2rem 0;
                padding: 18px;
                border-radius: 22px;
                background: linear-gradient(180deg, #FFFFFF 0%, #F7FBFF 100%) !important;
                border: 1px solid var(--ux-border) !important;
                box-shadow: 0 16px 40px rgba(16,42,67,.07) !important;
                overflow-x: auto;
            }

            .windy-forecast-title {
                color: var(--ux-ink) !important;
                font-size: 1.04rem;
                font-weight: 950;
                margin-bottom: 4px;
            }

            .windy-forecast-subtitle {
                color: var(--ux-muted) !important;
                font-size: .92rem;
                line-height: 1.45;
                margin-bottom: 14px;
            }

            .windy-hour-row {
                display: grid;
                grid-auto-flow: column;
                grid-auto-columns: minmax(88px, 1fr);
                gap: 10px;
                min-width: 760px;
            }

            .windy-hour-cell {
                border-radius: 16px;
                padding: 12px 10px;
                background: #F8FBFD !important;
                border: 1px solid #D5E4F0 !important;
                text-align: center;
            }

            .windy-hour-day {
                color: var(--ux-muted) !important;
                font-size: .75rem;
                font-weight: 800;
                margin-bottom: 2px;
            }

            .windy-hour-time {
                color: var(--ux-ink-soft) !important;
                font-size: .82rem;
                font-weight: 900;
                margin-bottom: 8px;
            }

            .windy-hour-temp {
                color: var(--ux-ink) !important;
                font-size: 1.45rem;
                line-height: 1;
                font-weight: 950;
                letter-spacing: -.04em;
            }

            .windy-hour-rain,
            .windy-hour-rh {
                color: var(--ux-muted) !important;
                font-size: .78rem;
                font-weight: 750;
                line-height: 1.4;
                margin-top: 6px;
            }

            @media (max-width: 1000px) {
                .uxv2-hero { grid-template-columns: 1fr; }
                .uxv2-hero-right { display: none; }
                .uxv2-command-grid { grid-template-columns: 1fr 1fr; }
                .status-grid { grid-template-columns: 1fr !important; }
            }
            @media (max-width: 650px) {
                .uxv2-command-grid { grid-template-columns: 1fr; }
            }
        </style>
        """,
        unsafe_allow_html=True,
    )

def apply_dark_blue_low_theme():
    """Tema V5: fondo oscuro azul bajo con contraste alto en datos pequeños."""
    px.defaults.template = "plotly_dark"
    st.markdown(
        """
        <style>
            :root {
                --ux-bg: #081526;
                --ux-bg-2: #0B1E33;
                --ux-surface: #10243D;
                --ux-surface-2: #132C49;
                --ux-surface-soft: #173A5E;
                --ux-ink: #F8FBFF;
                --ux-ink-soft: #E5F1FF;
                --ux-muted: #BED3EA;
                --ux-muted-2: #9DB8D4;
                --ux-border: #2F5275;
                --ux-primary: #7DD3FC;
                --ux-primary-soft: rgba(125, 211, 252, .16);
                --ux-secondary: #93C5FD;
                --ux-success: #86EFAC;
                --ux-success-soft: rgba(134,239,172,.14);
                --ux-warning: #FCD34D;
                --ux-warning-soft: rgba(252,211,77,.16);
                --ux-danger: #FCA5A5;
                --ux-danger-soft: rgba(252,165,165,.16);
            }

            html, body, [class*="css"] {
                color: var(--ux-ink) !important;
            }

            .stApp {
                background:
                    radial-gradient(circle at 6% 4%, rgba(56,189,248,.16), transparent 28rem),
                    radial-gradient(circle at 94% 12%, rgba(96,165,250,.13), transparent 32rem),
                    linear-gradient(180deg, #06111F 0%, #081526 46%, #0B1E33 100%) !important;
                color: var(--ux-ink) !important;
            }

            header[data-testid="stHeader"] {
                background: rgba(6,17,31,0) !important;
            }

            h1, h2, h3, h4, h5, h6, p, span, label, div {
                color: inherit;
            }

            h1, h2, h3, h4, h5, h6 {
                color: var(--ux-ink) !important;
            }

            .block-container {
                max-width: 1500px !important;
            }

            /* Sidebar oscuro azul bajo */
            [data-testid="stSidebar"] {
                background: linear-gradient(180deg, #071323 0%, #0B1E33 58%, #10243D 100%) !important;
                border-right: 1px solid var(--ux-border) !important;
                box-shadow: 14px 0 38px rgba(0,0,0,.28) !important;
            }

            [data-testid="stSidebar"] h1,
            [data-testid="stSidebar"] h2,
            [data-testid="stSidebar"] h3,
            [data-testid="stSidebar"] p,
            [data-testid="stSidebar"] label,
            [data-testid="stSidebar"] span,
            [data-testid="stSidebar"] div {
                color: var(--ux-ink-soft) !important;
            }

            [data-testid="stSidebar"] small,
            [data-testid="stSidebar"] .stMarkdown {
                color: var(--ux-muted) !important;
            }

            [data-testid="stSidebar"] input,
            [data-testid="stSidebar"] textarea,
            [data-testid="stSidebar"] [data-baseweb="select"] span,
            [data-testid="stSidebar"] [data-baseweb="select"] div,
            input, textarea,
            [data-baseweb="select"] span,
            [data-baseweb="select"] div {
                color: var(--ux-ink) !important;
                background-color: #0F233A !important;
            }

            [data-baseweb="popover"] *,
            [data-baseweb="menu"] * {
                color: #F8FBFF !important;
                background-color: #10243D !important;
            }

            [data-testid="stSidebar"] .stButton > button,
            .stButton > button {
                background: linear-gradient(135deg, #16395D, #10243D) !important;
                color: var(--ux-ink) !important;
                border: 1px solid #3A638C !important;
                border-radius: 14px !important;
                font-weight: 900 !important;
                box-shadow: 0 12px 28px rgba(0,0,0,.22) !important;
            }

            [data-testid="stSidebar"] .stButton > button:hover,
            .stButton > button:hover {
                border-color: var(--ux-primary) !important;
                color: #E0F2FE !important;
            }

            .sidebar-brand-title { color: var(--ux-ink) !important; }
            .sidebar-brand-caption { color: var(--ux-muted) !important; }

            /* Hero dark */
            .uxv2-hero {
                background:
                    radial-gradient(circle at 88% 8%, rgba(125,211,252,.18), transparent 19rem),
                    linear-gradient(135deg, #0B1E33 0%, #10243D 48%, #132C49 100%) !important;
                border: 1px solid var(--ux-border) !important;
                box-shadow: 0 30px 70px rgba(0,0,0,.30) !important;
            }

            .uxv2-hero:before {
                background-image:
                    linear-gradient(rgba(148,163,184,.10) 1px, transparent 1px),
                    linear-gradient(90deg, rgba(148,163,184,.10) 1px, transparent 1px) !important;
            }

            .uxv2-stamp {
                color: #E0F2FE !important;
                background: rgba(125,211,252,.16) !important;
                border: 1px solid rgba(125,211,252,.35) !important;
            }

            .uxv2-hero h1,
            .uxv2-mini-panel b {
                color: var(--ux-ink) !important;
            }

            .uxv2-hero p,
            .uxv2-mini-panel span {
                color: var(--ux-muted) !important;
            }

            .uxv2-badges span {
                color: var(--ux-ink-soft) !important;
                background: rgba(15, 35, 58, .78) !important;
                border: 1px solid var(--ux-border) !important;
            }

            .uxv2-radar-core {
                background: linear-gradient(135deg, #132C49, #0F233A) !important;
                box-shadow: inset 0 -12px 26px rgba(125,211,252,.10), 0 20px 42px rgba(0,0,0,.34) !important;
            }

            .uxv2-mini-panel {
                background: rgba(15, 35, 58, .88) !important;
                border: 1px solid var(--ux-border) !important;
                color: var(--ux-ink) !important;
            }

            /* Secciones y tarjetas */
            .section-title,
            .source-card,
            .uxv2-command-card,
            .kpi-card,
            .detail-metric-card,
            .summary-metric-card,
            div[data-testid="stMetric"],
            div[data-testid="stExpander"] {
                background: linear-gradient(180deg, rgba(16,36,61,.96), rgba(12,30,51,.96)) !important;
                border: 1px solid var(--ux-border) !important;
                box-shadow: 0 18px 45px rgba(0,0,0,.24) !important;
            }

            .source-card:after {
                background: rgba(125,211,252,.10) !important;
            }

            .section-kicker,
            .uxv2-command-label {
                color: var(--ux-primary) !important;
            }

            .section-title h2,
            .section-title h3,
            .source-title,
            .uxv2-command-value,
            .kpi-value,
            .detail-metric-value,
            .summary-metric-value,
            div[data-testid="stMetricValue"],
            div[data-testid="stMetricValue"] * {
                color: var(--ux-ink) !important;
            }

            .section-title p,
            .source-caption,
            .uxv2-command-caption,
            .kpi-caption,
            .detail-metric-helper,
            .summary-metric-helper,
            [data-testid="stCaptionContainer"] p {
                color: var(--ux-muted) !important;
            }

            .kpi-label,
            .detail-metric-label,
            .summary-metric-label,
            div[data-testid="stMetricLabel"],
            div[data-testid="stMetricLabel"] * {
                color: #D8E8FF !important;
                font-weight: 900 !important;
                text-shadow: none !important;
                background: transparent !important;
            }

            .detail-panel-title {
                color: #F8FBFF !important;
                font-size: 1.1rem !important;
                font-weight: 950 !important;
            }

            .alert-high {
                border-left: 8px solid var(--ux-danger) !important;
                background: linear-gradient(180deg, rgba(58,24,36,.72), rgba(16,36,61,.94)) !important;
            }
            .alert-medium {
                border-left: 8px solid var(--ux-warning) !important;
                background: linear-gradient(180deg, rgba(55,43,18,.72), rgba(16,36,61,.94)) !important;
            }
            .alert-low {
                border-left: 8px solid var(--ux-success) !important;
                background: linear-gradient(180deg, rgba(20,52,42,.72), rgba(16,36,61,.94)) !important;
            }

            .insight {
                background: linear-gradient(135deg, rgba(16,36,61,.98), rgba(18,44,73,.98)) !important;
                border: 1px solid var(--ux-border) !important;
                color: var(--ux-ink) !important;
                box-shadow: 0 18px 45px rgba(0,0,0,.24) !important;
            }

            .stTabs [data-baseweb="tab-list"] {
                background: rgba(16,36,61,.94) !important;
                border: 1px solid var(--ux-border) !important;
                box-shadow: 0 14px 34px rgba(0,0,0,.22) !important;
            }

            .stTabs [data-baseweb="tab"] {
                color: var(--ux-muted) !important;
                font-weight: 900 !important;
            }

            .stTabs [aria-selected="true"] {
                background: rgba(125,211,252,.18) !important;
                color: var(--ux-ink) !important;
                border: 1px solid rgba(125,211,252,.45) !important;
            }

            .stDownloadButton > button,
            .stLinkButton > a {
                min-height: 48px !important;
                border-radius: 16px !important;
                background: linear-gradient(135deg, #16395D, #10243D) !important;
                border: 1px solid #3A638C !important;
                color: var(--ux-ink) !important;
                font-weight: 900 !important;
                box-shadow: 0 12px 28px rgba(0,0,0,.22) !important;
            }

            .stDownloadButton > button:hover,
            .stLinkButton > a:hover {
                border-color: var(--ux-primary) !important;
                color: #E0F2FE !important;
            }

            [data-testid="stAlert"] {
                border-radius: 18px !important;
                border: 1px solid var(--ux-border) !important;
                background: rgba(16,36,61,.96) !important;
            }

            [data-testid="stAlert"] *,
            div[data-testid="stExpander"] *,
            [data-testid="stDataFrame"] * {
                color: var(--ux-ink) !important;
            }

            [data-testid="stDataFrame"] {
                border-radius: 18px !important;
                overflow: hidden !important;
                box-shadow: 0 14px 34px rgba(0,0,0,.24) !important;
            }

            iframe {
                border-radius: 18px !important;
                box-shadow: 0 18px 46px rgba(0,0,0,.30) !important;
            }

            /* Selección de texto: evita el azul fuerte que tapaba etiquetas */
            ::selection {
                background: rgba(125,211,252,.28) !important;
                color: #F8FBFF !important;
            }
            /* FORZAR fondo oscuro azul bajo en toda la app */
            html, body,
            [data-testid="stAppViewContainer"],
            [data-testid="stAppViewContainer"] > .main,
            [data-testid="stAppViewContainer"] > .main > div,
            .stApp,
            .main,
            .main .block-container {
                background-color: #081526 !important;
                color: var(--ux-ink) !important;
            }

            [data-testid="stAppViewContainer"] {
                background:
                    radial-gradient(circle at 6% 4%, rgba(56,189,248,.16), transparent 28rem),
                    radial-gradient(circle at 94% 12%, rgba(96,165,250,.13), transparent 32rem),
                    linear-gradient(180deg, #06111F 0%, #081526 46%, #0B1E33 100%) !important;
            }

            [data-testid="stSidebar"],
            [data-testid="stSidebar"] > div,
            [data-testid="stSidebarContent"] {
                background: linear-gradient(180deg, #071323 0%, #0B1E33 58%, #10243D 100%) !important;
            }

            /* contenedores comunes que a veces quedan blancos */
            [data-testid="stVerticalBlock"],
            [data-testid="stHorizontalBlock"] {
                background-color: transparent !important;
            }

            .stMarkdown, .stText, .stCaption {
                color: var(--ux-ink) !important;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def apply_light_ecmwf_theme_v8():
    """Tema V8 claro: lectura máxima + coherencia visual con mapas y datos ECMWF/Windy."""
    px.defaults.template = "plotly_white"
    st.markdown(
        """
        <style>
            :root {
                --ux-bg: #F4F8FB;
                --ux-bg-2: #EAF2F8;
                --ux-surface: #FFFFFF;
                --ux-surface-2: #F8FBFE;
                --ux-ink: #06233F;
                --ux-ink-soft: #12395A;
                --ux-muted: #4F6B82;
                --ux-border: #CBDDEC;
                --ux-primary: #256D9B;
                --ux-primary-soft: #E1F1FA;
                --ux-success: #2F855A;
                --ux-warning: #B7791F;
                --ux-danger: #C53030;
            }

            html, body,
            [data-testid="stAppViewContainer"],
            [data-testid="stAppViewContainer"] > .main,
            .stApp {
                background:
                    radial-gradient(circle at 8% 3%, rgba(37,109,155,.12), transparent 26rem),
                    radial-gradient(circle at 92% 10%, rgba(14,116,144,.10), transparent 28rem),
                    linear-gradient(180deg, #F8FCFF 0%, #F4F8FB 52%, #EAF2F8 100%) !important;
                color: var(--ux-ink) !important;
            }

            .main .block-container,
            .block-container {
                background: transparent !important;
                max-width: 1500px !important;
            }

            h1, h2, h3, h4, h5, h6,
            p, span, label, div {
                color: inherit;
            }

            h1, h2, h3, h4, h5, h6,
            .detail-panel-title,
            .section-title h2,
            .section-title h3 {
                color: var(--ux-ink) !important;
            }

            [data-testid="stSidebar"],
            [data-testid="stSidebar"] > div,
            [data-testid="stSidebarContent"] {
                background: linear-gradient(180deg, #FFFFFF 0%, #EEF7FC 100%) !important;
                border-right: 1px solid var(--ux-border) !important;
                box-shadow: 12px 0 32px rgba(6,35,63,.08) !important;
            }

            [data-testid="stSidebar"] h1,
            [data-testid="stSidebar"] h2,
            [data-testid="stSidebar"] h3,
            [data-testid="stSidebar"] p,
            [data-testid="stSidebar"] label,
            [data-testid="stSidebar"] span,
            [data-testid="stSidebar"] div {
                color: var(--ux-ink) !important;
            }

            [data-testid="stSidebar"] input,
            [data-testid="stSidebar"] textarea,
            [data-testid="stSidebar"] [data-baseweb="select"] span,
            [data-testid="stSidebar"] [data-baseweb="select"] div,
            input, textarea,
            [data-baseweb="select"] span,
            [data-baseweb="select"] div {
                color: var(--ux-ink) !important;
                background-color: #FFFFFF !important;
            }

            .sidebar-brand-title { color: var(--ux-ink) !important; }
            .sidebar-brand-caption { color: var(--ux-muted) !important; }

            .uxv2-hero {
                background:
                    radial-gradient(circle at 88% 12%, rgba(37,109,155,.14), transparent 18rem),
                    linear-gradient(135deg, #FFFFFF 0%, #EEF7FC 52%, #E4F1F8 100%) !important;
                border: 1px solid var(--ux-border) !important;
                box-shadow: 0 24px 60px rgba(6,35,63,.10) !important;
            }

            .uxv2-stamp {
                color: #174766 !important;
                background: #E1F1FA !important;
                border: 1px solid #B9D7EA !important;
            }

            .uxv2-hero h1,
            .uxv2-mini-panel b {
                color: var(--ux-ink) !important;
            }

            .uxv2-hero p,
            .uxv2-mini-panel span,
            [data-testid="stCaptionContainer"] p {
                color: var(--ux-muted) !important;
            }

            .uxv2-badges span,
            .uxv2-mini-panel,
            .uxv2-radar-core,
            .section-title,
            .source-card,
            .uxv2-command-card,
            .kpi-card,
            .detail-metric-card,
            .summary-metric-card,
            div[data-testid="stMetric"],
            div[data-testid="stExpander"] {
                background: linear-gradient(180deg, #FFFFFF 0%, #F8FBFE 100%) !important;
                border: 1px solid var(--ux-border) !important;
                box-shadow: 0 16px 38px rgba(6,35,63,.08) !important;
                color: var(--ux-ink) !important;
            }

            .source-title,
            .uxv2-command-value,
            .kpi-value,
            .detail-metric-value,
            .summary-metric-value,
            div[data-testid="stMetricValue"],
            div[data-testid="stMetricValue"] * {
                color: var(--ux-ink) !important;
                font-weight: 950 !important;
            }

            .section-kicker,
            .uxv2-command-label,
            .kpi-label,
            .detail-metric-label,
            .summary-metric-label,
            div[data-testid="stMetricLabel"],
            div[data-testid="stMetricLabel"] * {
                color: var(--ux-ink-soft) !important;
                font-weight: 900 !important;
                background: transparent !important;
            }

            .source-caption,
            .uxv2-command-caption,
            .kpi-caption,
            .detail-metric-helper,
            .summary-metric-helper,
            .section-title p {
                color: var(--ux-muted) !important;
            }

            .alert-high { border-left: 8px solid var(--ux-danger) !important; background: linear-gradient(180deg, #FFFFFF, #FFF1F1) !important; }
            .alert-medium { border-left: 8px solid var(--ux-warning) !important; background: linear-gradient(180deg, #FFFFFF, #FFF7E6) !important; }
            .alert-low { border-left: 8px solid var(--ux-success) !important; background: linear-gradient(180deg, #FFFFFF, #EFFAF4) !important; }

            .insight,
            [data-testid="stAlert"] {
                background: linear-gradient(135deg, #FFFFFF, #F1F8FD) !important;
                border: 1px solid var(--ux-border) !important;
                color: var(--ux-ink) !important;
                box-shadow: 0 16px 38px rgba(6,35,63,.08) !important;
            }

            [data-testid="stAlert"] * { color: var(--ux-ink) !important; }

            .stTabs [data-baseweb="tab-list"] {
                background: rgba(255,255,255,.96) !important;
                border: 1px solid var(--ux-border) !important;
                box-shadow: 0 12px 28px rgba(6,35,63,.07) !important;
            }

            .stTabs [data-baseweb="tab"] {
                color: var(--ux-muted) !important;
                font-weight: 900 !important;
            }

            .stTabs [aria-selected="true"] {
                background: #E1F1FA !important;
                color: var(--ux-ink) !important;
                border: 1px solid #B9D7EA !important;
            }

            .stDownloadButton > button,
            .stLinkButton > a,
            .stButton > button,
            [data-testid="stSidebar"] .stButton > button {
                background: linear-gradient(135deg, #FFFFFF, #EAF6FC) !important;
                border: 1px solid #B9D7EA !important;
                color: var(--ux-ink) !important;
                font-weight: 900 !important;
                border-radius: 16px !important;
                box-shadow: 0 10px 24px rgba(6,35,63,.07) !important;
            }

            .stDownloadButton > button:hover,
            .stLinkButton > a:hover,
            .stButton > button:hover {
                border-color: var(--ux-primary) !important;
                color: var(--ux-primary) !important;
            }

            [data-testid="stDataFrame"] {
                border-radius: 18px !important;
                overflow: hidden !important;
                box-shadow: 0 14px 32px rgba(6,35,63,.08) !important;
            }

            iframe {
                border-radius: 18px !important;
                box-shadow: 0 16px 38px rgba(6,35,63,.12) !important;
            }

            ::selection {
                background: rgba(37,109,155,.18) !important;
                color: var(--ux-ink) !important;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_command_strip(latitud, longitud, capa, nivel_sequia, temp_actual, lluvia_total, activar_geoglows):
    """Resumen ejecutivo visible debajo del hero."""
    geoglows_estado = "Activo" if activar_geoglows else "Pausado"
    st.markdown(
        f"""
        <div class="uxv2-command-grid">
            <div class="uxv2-command-card">
                <div class="uxv2-command-label">Punto monitoreado</div>
                <div class="uxv2-command-value">{latitud:.3f}, {longitud:.3f}</div>
                <div class="uxv2-command-caption">Toda la vista se recalcula con estas coordenadas.</div>
            </div>
            <div class="uxv2-command-card">
                <div class="uxv2-command-label">Capa Windy activa</div>
                <div class="uxv2-command-value">{capa}</div>
                <div class="uxv2-command-caption">Mapa operacional centrado en la zona de análisis.</div>
            </div>
            <div class="uxv2-command-card">
                <div class="uxv2-command-label">Riesgo sequía</div>
                <div class="uxv2-command-value">{nivel_sequia}</div>
                <div class="uxv2-command-caption">Temperatura {temp_actual:.1f} °C · lluvia {lluvia_total:.2f} mm.</div>
            </div>
            <div class="uxv2-command-card">
                <div class="uxv2-command-label">GEOGLOWS Ecuador</div>
                <div class="uxv2-command-value">{geoglows_estado}</div>
                <div class="uxv2-command-caption">Alertas, hotspots y capas hidrológicas nacionales.</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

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
    """Construye la consulta de Open-Meteo alineada al modelo ECMWF usado en Windy.

    Windy en el iframe del dashboard usa product=ecmwf. Para que los números del
    panel se parezcan más al mapa, se consulta el endpoint ECMWF de Open-Meteo
    en lugar de la mezcla automática `best_match`.
    """
    return (
        "https://api.open-meteo.com/v1/ecmwf?"
        f"latitude={latitud}&longitude={longitud}"
        "&hourly=temperature_2m,precipitation,rain,relative_humidity_1000hPa,soil_moisture_0_to_7cm,soil_temperature_0_to_7cm"
        "&past_days=0&forecast_days=7&timezone=auto&cell_selection=nearest"
    )


def normalize_open_meteo_to_dashboard_schema(data):
    """Adapta la respuesta ECMWF de Open-Meteo al esquema que usa el dashboard.

    El endpoint ECMWF entrega principalmente series horarias. Aquí se calcula
    un bloque `current` a partir de la hora más cercana y se renombran variables
    para mantener compatibilidad con el resto del código.
    """
    hourly = data.get("hourly", {}) or {}
    times = pd.to_datetime(hourly.get("time", []), errors="coerce")

    idx = 0
    if len(times) > 0:
        now = pd.Timestamp.now()
        try:
            diffs = (times - now).to_series().abs()
            idx = int(diffs.idxmin()) if not diffs.empty else 0
            if idx >= len(times):
                idx = int(diffs.reset_index(drop=True).idxmin())
        except Exception:
            idx = max(0, len(times) - 1)

    def get_value(key, default=None):
        values = hourly.get(key, [])
        if isinstance(values, list) and len(values) > idx:
            return values[idx]
        return default

    # Compatibilidad con nombres usados antes por el dashboard.
    if "soil_moisture_0_to_10cm" not in hourly and "soil_moisture_0_to_7cm" in hourly:
        hourly["soil_moisture_0_to_10cm"] = hourly.get("soil_moisture_0_to_7cm", [])
    if "soil_temperature_0cm" not in hourly and "soil_temperature_0_to_7cm" in hourly:
        hourly["soil_temperature_0cm"] = hourly.get("soil_temperature_0_to_7cm", [])
    if "relative_humidity_2m" not in hourly and "relative_humidity_1000hPa" in hourly:
        hourly["relative_humidity_2m"] = hourly.get("relative_humidity_1000hPa", [])

    data["hourly"] = hourly
    data["current"] = {
        "temperature_2m": get_value("temperature_2m"),
        "relative_humidity_2m": get_value("relative_humidity_1000hPa", get_value("relative_humidity_2m", 0)),
        "precipitation": get_value("precipitation", 0),
        "rain": get_value("rain", get_value("precipitation", 0)),
        "source_note": "Respaldo Open-Meteo ECMWF; para coincidir con Windy usa API key Windy",
    }
    data["dashboard_model"] = "Open-Meteo ECMWF como respaldo cuando no hay API key de Windy"
    data["dashboard_provider"] = "Open-Meteo ECMWF"
    return data


@st.cache_data(ttl=60, show_spinner=False)
def fetch_open_meteo_cached(latitud, longitud, refresh_key=0):
    """Consulta Open-Meteo ECMWF. Cambios en ubicación o refresh_key actualizan los datos."""
    url = build_open_meteo_url(latitud, longitud)
    response = requests.get(url, timeout=15)
    response.raise_for_status()
    return normalize_open_meteo_to_dashboard_schema(response.json())


def _to_celsius(values, unit=None):
    """Convierte valores de temperatura Windy a °C cuando vienen en Kelvin."""
    serie = pd.Series(values, dtype="float64")
    unit_text = str(unit or "").lower()
    if "k" in unit_text or serie.dropna().median() > 100:
        serie = serie - 273.15
    return serie.round(2).tolist()


def _precip_to_mm(values, unit=None):
    """Normaliza precipitación Windy a mm cuando la unidad lo permite."""
    serie = pd.Series(values, dtype="float64").fillna(0)
    unit_text = str(unit or "").lower()
    # En algunos modelos puede venir como metros de columna de agua.
    if unit_text.strip() in {"m", "m*", "m**1"} and serie.max() <= 1:
        serie = serie * 1000
    return serie.round(3).tolist()


def _nearest_series_values(source_times, source_values, target_times, default_value=0):
    """Toma valores de una serie fuente para las fechas objetivo por fecha más cercana."""
    try:
        if not source_times or not source_values:
            return [default_value for _ in target_times]
        src = pd.DataFrame({"time": pd.to_datetime(source_times), "value": source_values}).dropna()
        tgt = pd.DataFrame({"time": pd.to_datetime(target_times)})
        if src.empty or tgt.empty:
            return [default_value for _ in target_times]
        src = src.sort_values("time")
        tgt = tgt.sort_values("time")
        merged = pd.merge_asof(tgt, src, on="time", direction="nearest")
        return merged["value"].fillna(default_value).tolist()
    except Exception:
        return [default_value for _ in target_times]


@st.cache_data(ttl=60, show_spinner=False)
def fetch_windy_point_forecast_cached(latitud, longitud, api_key, windy_model="gfs", refresh_key=0):
    """Consulta Windy Point Forecast para datos numéricos usados por las tarjetas y pronóstico."""
    payload = {
        "lat": float(latitud),
        "lon": float(longitud),
        "model": windy_model,
        "parameters": ["temp", "precip", "rh"],
        "levels": ["surface"],
        "key": api_key,
    }
    response = requests.post(
        "https://api.windy.com/api/point-forecast/v2",
        json=payload,
        timeout=20,
    )
    response.raise_for_status()
    if response.status_code == 204 or not response.content:
        raise ValueError("Windy no devolvió datos para ese modelo, variable o ubicación.")
    return response.json()


def normalize_windy_to_dashboard_schema(windy_data, open_meteo_respaldo=None, windy_model="gfs"):
    """Convierte Windy Point Forecast al esquema usado por el dashboard.

    La temperatura, precipitación y humedad vienen de Windy. La humedad del suelo
    se conserva desde Open-Meteo cuando está disponible porque Windy Point Forecast
    no entrega esa variable en el endpoint básico.
    """
    timestamps = windy_data.get("ts", []) or []
    if not timestamps:
        raise ValueError("La respuesta Windy no contiene timestamps.")

    times = pd.to_datetime(timestamps, unit="ms", errors="coerce")
    now = pd.Timestamp.now()
    max_time = now + pd.Timedelta(days=7)
    mask = (times >= now - pd.Timedelta(hours=3)) & (times <= max_time)
    if mask.any():
        idxs = [i for i, keep in enumerate(mask.tolist()) if keep]
    else:
        idxs = list(range(len(times)))

    units = windy_data.get("units", {}) or {}
    temp_key = "temp-surface"
    precip_key = "past3hprecip-surface"
    rh_key = "rh-surface"

    temp_values = _to_celsius(windy_data.get(temp_key, []), units.get(temp_key))
    precip_values = _precip_to_mm(windy_data.get(precip_key, []), units.get(precip_key))
    rh_values = pd.Series(windy_data.get(rh_key, []), dtype="float64").round(2).tolist() if windy_data.get(rh_key) else [0 for _ in timestamps]

    # Recorta todos los arreglos al mismo rango de 7 días.
    times_sel = [times[i].isoformat() for i in idxs if i < len(times)]
    temp_sel = [temp_values[i] for i in idxs if i < len(temp_values)]
    precip_sel = [precip_values[i] for i in idxs if i < len(precip_values)]
    rh_sel = [rh_values[i] for i in idxs if i < len(rh_values)]

    n = min(len(times_sel), len(temp_sel), len(precip_sel), len(rh_sel))
    times_sel, temp_sel, precip_sel, rh_sel = times_sel[:n], temp_sel[:n], precip_sel[:n], rh_sel[:n]

    respaldo_hourly = (open_meteo_respaldo or {}).get("hourly", {}) if isinstance(open_meteo_respaldo, dict) else {}
    soil_values = _nearest_series_values(
        respaldo_hourly.get("time", []),
        respaldo_hourly.get("soil_moisture_0_to_10cm", []),
        times_sel,
        default_value=0.20,
    )
    soil_temp_values = _nearest_series_values(
        respaldo_hourly.get("time", []),
        respaldo_hourly.get("soil_temperature_0cm", []),
        times_sel,
        default_value=0,
    )

    parsed_times = pd.to_datetime(times_sel)
    if len(parsed_times) > 0:
        diffs = abs(parsed_times - now)
        current_idx = int(pd.Series(diffs).idxmin())
    else:
        current_idx = 0

    return {
        "source": "Windy Point Forecast API",
        "dashboard_provider": "Windy Point Forecast",
        "dashboard_model": f"Windy Point Forecast model={windy_model}; mapa Windy usando el mismo modelo cuando es compatible",
        "units": {
            "temperature": "°C",
            "precipitation": "mm por intervalo Windy",
            "humidity": "%",
        },
        "current": {
            "temperature_2m": temp_sel[current_idx] if temp_sel else None,
            "relative_humidity_2m": rh_sel[current_idx] if rh_sel else 0,
            "precipitation": precip_sel[current_idx] if precip_sel else 0,
            "rain": precip_sel[current_idx] if precip_sel else 0,
            "source_note": "Dato numérico obtenido de Windy Point Forecast API",
        },
        "hourly": {
            "time": times_sel,
            "temperature_2m": temp_sel,
            "precipitation": precip_sel,
            "rain": precip_sel,
            "relative_humidity_2m": rh_sel,
            "soil_moisture_0_to_10cm": soil_values[:n],
            "soil_temperature_0cm": soil_temp_values[:n],
        },
        "raw_windy": windy_data,
    }


def fetch_weather_aligned_with_windy(latitud, longitud, windy_api_key="", windy_model="gfs", refresh_key=0):
    """Devuelve datos del dashboard priorizando Windy para que coincidan con el mapa.

    Si no hay API key de Windy o la consulta falla, usa Open-Meteo ECMWF como respaldo.
    """
    respaldo = fetch_open_meteo_cached(latitud, longitud, refresh_key)
    if not windy_api_key:
        return respaldo, "Open-Meteo ECMWF usado como respaldo. Para que los números salgan de Windy, ingresa una API key de Windy Point Forecast."
    try:
        windy_data = fetch_windy_point_forecast_cached(latitud, longitud, windy_api_key, windy_model, refresh_key)
        return normalize_windy_to_dashboard_schema(windy_data, respaldo, windy_model), None
    except Exception as exc:
        respaldo["dashboard_provider"] = "Open-Meteo ECMWF respaldo"
        respaldo["dashboard_model"] = f"Falló Windy Point Forecast ({exc}); se usa Open-Meteo ECMWF"
        return respaldo, f"No se pudo consultar Windy Point Forecast: {exc}. Se muestran datos Open-Meteo ECMWF como respaldo."


def render_temperature_7_day_forecast(df_tr, provider_label="Windy"):
    """Muestra resumen diario de temperatura para los próximos 7 días."""
    df_forecast = df_tr.copy()
    df_forecast["Fecha"] = pd.to_datetime(df_forecast["Fecha"])
    hoy = pd.Timestamp.now().normalize()
    limite = hoy + pd.Timedelta(days=7)
    df_forecast = df_forecast[(df_forecast["Fecha"] >= hoy) & (df_forecast["Fecha"] < limite)]
    if df_forecast.empty:
        st.info("No hay suficientes datos futuros para construir el pronóstico de 7 días.")
        return

    daily = (
        df_forecast.assign(Día=df_forecast["Fecha"].dt.strftime("%d/%m"))
        .groupby("Día", sort=False)
        .agg(
            Promedio=("Temperatura (°C)", "mean"),
            Máxima=("Temperatura (°C)", "max"),
            Mínima=("Temperatura (°C)", "min"),
        )
        .reset_index()
        .head(7)
    )

    st.markdown(f"#### Pronóstico de temperatura próximos 7 días · {provider_label}")
    st.caption("Este promedio usa la misma serie que alimenta Datos visibles; con API key se toma de Windy Point Forecast, sin key se usa Open-Meteo ECMWF como respaldo.")
    cols = st.columns(min(7, len(daily)))
    for col, row in zip(cols, daily.itertuples(index=False)):
        with col:
            summary_metric_card(
                f"Día {row.Día}",
                f"{row.Promedio:.1f} °C",
                f"Máx {row.Máxima:.1f} °C · Mín {row.Mínima:.1f} °C",
            )


def render_windy_visible_forecast_strip(df_tr, provider_label="Windy Point Forecast"):
    """Muestra una tira de pronóstico similar al timeline visible de Windy.

    No lee el iframe de Windy; usa los datos numéricos de Windy Point Forecast API
    cuando la API key está configurada. Si el proveedor es Open-Meteo, se marca
    claramente como respaldo para evitar confusión.
    """
    df_forecast = df_tr.copy()
    df_forecast["Fecha"] = pd.to_datetime(df_forecast["Fecha"], errors="coerce")
    df_forecast = df_forecast.dropna(subset=["Fecha"]).sort_values("Fecha")
    now = pd.Timestamp.now()
    df_forecast = df_forecast[df_forecast["Fecha"] >= now - pd.Timedelta(hours=1)].head(18)

    if df_forecast.empty:
        st.info("No hay suficientes datos para mostrar la tira de pronóstico tipo Windy.")
        return

    provider_visible = "Windy Point Forecast API" if "Windy" in str(provider_label) else f"{provider_label} · respaldo"
    cells = []
    for _, row in df_forecast.iterrows():
        fecha = row["Fecha"]
        temp = row.get("Temperatura (°C)", 0)
        precip = row.get("Precipitación (mm)", row.get("Lluvia (mm)", 0))
        rh = row.get("Humedad Relativa (%)", None)
        day_label = fecha.strftime("%a %d/%m")
        hour_label = fecha.strftime("%H:%M")
        rh_html = f"<div class='windy-hour-rh'>💧 {float(rh):.0f}%</div>" if rh is not None and pd.notna(rh) else ""
        cells.append(
            f"""
            <div class='windy-hour-cell'>
                <div class='windy-hour-day'>{day_label}</div>
                <div class='windy-hour-time'>{hour_label}</div>
                <div class='windy-hour-temp'>{float(temp):.0f}°</div>
                <div class='windy-hour-rain'>☔ {float(precip):.1f} mm</div>
                {rh_html}
            </div>
            """
        )

    st.markdown(
        f"""
        <div class='windy-forecast-card'>
            <div class='windy-forecast-title'>Pronóstico visible tipo Windy</div>
            <div class='windy-forecast-subtitle'>Valores numéricos usados para las tarjetas. Fuente: <b>{provider_visible}</b>. Desplázate horizontalmente para ver más horas.</div>
            <div class='windy-hour-row'>
                {''.join(cells)}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def construir_promedio_ecuador_open_meteo(refresh_key=0, geoglows_paquete=None):
    """Calcula un promedio nacional de temperatura para Ecuador con puntos virtuales.

    GEOGLOWS se mantiene como contexto hidrológico porque sus endpoints públicos
    usados aquí no entregan temperatura puntual comparable. Por eso el promedio
    térmico sale de Open-Meteo ECMWF y se acompaña de estado GEOGLOWS.
    """
    try:
        df_ec = fetch_regional_open_meteo_cached("Todas las regiones", refresh_key)
        df_ok = df_ec[df_ec.get("Estado", "") == "OK"].copy()
        if df_ok.empty:
            return {
                "ok": False,
                "mensaje": "Sin datos regionales disponibles",
                "promedio_actual": None,
                "promedio_7d": None,
                "region_mas_calida": "Sin datos",
                "region_mas_fresca": "Sin datos",
                "puntos": 0,
                "geoglows_contexto": "GEOGLOWS sin datos"
            }

        temp_actual = pd.to_numeric(df_ok.get("Temperatura actual (°C)"), errors="coerce")
        temp_prom = pd.to_numeric(df_ok.get("Temperatura promedio (°C)"), errors="coerce")
        promedio_actual = float(temp_actual.mean()) if temp_actual.notna().any() else None
        promedio_7d = float(temp_prom.mean()) if temp_prom.notna().any() else None

        region_prom = (
            df_ok.assign(temp_prom=temp_prom)
            .dropna(subset=["temp_prom"])
            .groupby("Región")["temp_prom"]
            .mean()
        )
        region_mas_calida = f"{region_prom.idxmax()} ({region_prom.max():.1f} °C)" if not region_prom.empty else "Sin datos"
        region_mas_fresca = f"{region_prom.idxmin()} ({region_prom.min():.1f} °C)" if not region_prom.empty else "Sin datos"

        geoglows_contexto = "GEOGLOWS activo · contexto hídrico Ecuador"
        if isinstance(geoglows_paquete, dict):
            inund = geoglows_metric_value(geoglows_paquete, "alertas", "inundacion")
            caudal = geoglows_metric_value(geoglows_paquete, "alertas", "caudal")
            geoglows_contexto = f"GEOGLOWS: {inund} alertas inundación · {caudal} alertas caudal"

        return {
            "ok": True,
            "mensaje": "Promedio nacional con puntos virtuales Costa/Sierra/Amazonía/Insular",
            "promedio_actual": promedio_actual,
            "promedio_7d": promedio_7d,
            "region_mas_calida": region_mas_calida,
            "region_mas_fresca": region_mas_fresca,
            "puntos": int(len(df_ok)),
            "geoglows_contexto": geoglows_contexto,
        }
    except Exception as exc:
        return {
            "ok": False,
            "mensaje": f"No se pudo calcular promedio Ecuador: {exc}",
            "promedio_actual": None,
            "promedio_7d": None,
            "region_mas_calida": "Sin datos",
            "region_mas_fresca": "Sin datos",
            "puntos": 0,
            "geoglows_contexto": "GEOGLOWS sin datos",
        }



def render_promedio_ecuador_temperatura(contexto_ecuador, proveedor_local, temp_promedio_local):
    """Muestra promedio nacional Ecuador junto al pronóstico local Windy/Open-Meteo."""
    st.markdown("#### 🇪🇨 Promedio de temperatura enfocado en Ecuador")
    c1, c2, c3, c4 = st.columns(4)

    prom_ec = contexto_ecuador.get("promedio_7d")
    actual_ec = contexto_ecuador.get("promedio_actual")
    puntos = contexto_ecuador.get("puntos", 0)
    fuente_local = "Windy API" if "Windy" in str(proveedor_local) else "Open-Meteo ECMWF respaldo"

    with c1:
        summary_metric_card(
            "Promedio Ecuador · 7 días",
            f"{prom_ec:.1f} °C" if prom_ec is not None else "Sin datos",
            f"Open-Meteo ECMWF · {puntos} puntos nacionales",
        )
    with c2:
        summary_metric_card(
            "Promedio actual Ecuador",
            f"{actual_ec:.1f} °C" if actual_ec is not None else "Sin datos",
            "Costa, Sierra, Amazonía e Insular",
        )
    with c3:
        summary_metric_card(
            f"Pronóstico local · {fuente_local}",
            f"{temp_promedio_local:.1f} °C" if pd.notna(temp_promedio_local) else "Sin datos",
            "Mismo punto seleccionado en el mapa",
        )
    with c4:
        summary_metric_card(
            "Contexto GEOGLOWS",
            "Hidrológico",
            contexto_ecuador.get("geoglows_contexto", "GEOGLOWS sin datos"),
        )

    st.caption(
        "GEOGLOWS no se usa como temperatura directa en este dashboard; se usa como contexto hidrológico Ecuador. "
        "Para que los datos visibles sean exactamente Windy, ingresa la API key de Windy Point Forecast."
    )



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
    geoglows_title = "GEOGLOWS activo" if geoglows_paquete else "GEOGLOWS opcional"
    geoglows_caption = "Datos hidrológicos nacionales/por COMID; fuente confiable, no medición perfecta al 100%" if geoglows_paquete else "Actívalo para alertas, hotspots y capas Ecuador"
    st.markdown(
        f"""
        <div class="status-grid">
            <div class="source-card">
                <div class="source-title"><span class="pulse-dot"></span> Open-Meteo ECMWF activo</div>
                <div class="source-caption">Modelo ECMWF alineado con Windy por coordenada: {latitud:.4f}, {longitud:.4f}</div>
            </div>
            <div class="source-card">
                <div class="source-title"><span class="pulse-dot"></span> Windy activo</div>
                <div class="source-caption">Mapas Windy con producto ECMWF centrados en la ubicación seleccionada.</div>
            </div>
            <div class="source-card">
                <div class="source-title"><span class="pulse-dot"></span> {geoglows_title}</div>
                <div class="source-caption">{geoglows_caption}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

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
    width="100%" height="{height}" frameborder="0" style="border-radius: 20px; box-shadow: 0 18px 45px rgba(15, 23, 42, 0.12);">
    </iframe>
    """
    st.components.v1.html(windy_iframe, height=height + 15)


def render_rainviewer_map(latitud, longitud, height=430, zoom=7):
    """Muestra radar de lluvia RainViewer sobre Leaflet."""
    map_id = "map_rainviewer_lluvias"
    html = f"""
    <div id="{map_id}" style="height: {height}px; width: 100%; border-radius: 20px; box-shadow: 0 18px 45px rgba(15, 23, 42, 0.12);"></div>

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
    <div id="{map_id}" style="height: {height}px; width: 100%; border-radius: 20px; box-shadow: 0 18px 45px rgba(15, 23, 42, 0.12);"></div>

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


# ==========================================
# MAPAS REGIONALES / VISUALIZACIÓN PROPIA
# ==========================================
REGIONES_ECUADOR = {
    "Costa": [
        {"punto": "Esmeraldas", "provincia": "Esmeraldas", "lat": 0.9682, "lon": -79.6517},
        {"punto": "Santo Domingo", "provincia": "Santo Domingo", "lat": -0.2530, "lon": -79.1754},
        {"punto": "Guayaquil", "provincia": "Guayas", "lat": -2.1709, "lon": -79.9224},
        {"punto": "Machala", "provincia": "El Oro", "lat": -3.2586, "lon": -79.9605},
        {"punto": "Manta", "provincia": "Manabí", "lat": -0.9677, "lon": -80.7089},
    ],
    "Sierra": [
        {"punto": "Quito", "provincia": "Pichincha", "lat": -0.1807, "lon": -78.4678},
        {"punto": "Ibarra", "provincia": "Imbabura", "lat": 0.3392, "lon": -78.1223},
        {"punto": "Ambato", "provincia": "Tungurahua", "lat": -1.2543, "lon": -78.6229},
        {"punto": "Cuenca", "provincia": "Azuay", "lat": -2.9006, "lon": -79.0045},
        {"punto": "Loja", "provincia": "Loja", "lat": -3.9931, "lon": -79.2042},
    ],
    "Amazonía": [
        {"punto": "Nueva Loja", "provincia": "Sucumbíos", "lat": 0.0875, "lon": -76.8953},
        {"punto": "Tena", "provincia": "Napo", "lat": -0.9938, "lon": -77.8129},
        {"punto": "Puyo", "provincia": "Pastaza", "lat": -1.4924, "lon": -78.0026},
        {"punto": "Macas", "provincia": "Morona Santiago", "lat": -2.3087, "lon": -78.1114},
        {"punto": "Zamora", "provincia": "Zamora Chinchipe", "lat": -4.0669, "lon": -78.9549},
    ],
    "Insular": [
        {"punto": "Puerto Ayora", "provincia": "Galápagos", "lat": -0.7433, "lon": -90.3157},
        {"punto": "Puerto Baquerizo Moreno", "provincia": "Galápagos", "lat": -0.9017, "lon": -89.6102},
    ],
    "Región Sur": [
        {"punto": "Loja", "provincia": "Loja", "lat": -3.9931, "lon": -79.2042},
        {"punto": "Machala", "provincia": "El Oro", "lat": -3.2586, "lon": -79.9605},
        {"punto": "Zamora", "provincia": "Zamora Chinchipe", "lat": -4.0669, "lon": -78.9549},
        {"punto": "Cuenca", "provincia": "Azuay", "lat": -2.9006, "lon": -79.0045},
    ],
}


def puntos_region(region):
    """Devuelve puntos virtuales para una región o para todo Ecuador."""
    if region == "Todas las regiones":
        puntos = []
        for nombre_region, lista in REGIONES_ECUADOR.items():
            if nombre_region == "Región Sur":
                continue
            for item in lista:
                puntos.append({**item, "region": nombre_region})
        return puntos

    return [{**item, "region": region} for item in REGIONES_ECUADOR.get(region, [])]


@st.cache_data(ttl=300, show_spinner=False)
def fetch_regional_open_meteo_cached(region, refresh_key=0):
    """Consulta Open-Meteo para varios puntos y construye una tabla regional."""
    rows = []
    for punto in puntos_region(region):
        try:
            datos = fetch_open_meteo_cached(punto["lat"], punto["lon"], refresh_key)
            hourly = datos.get("hourly", {})
            current = datos.get("current", {})

            precipitacion = pd.Series(hourly.get("precipitation", []), dtype="float64")
            lluvia = pd.Series(hourly.get("rain", []), dtype="float64")
            temp = pd.Series(hourly.get("temperature_2m", []), dtype="float64")
            suelo = pd.Series(hourly.get("soil_moisture_0_to_10cm", []), dtype="float64")

            precip_total = float(precipitacion.sum()) if not precipitacion.empty else 0.0
            lluvia_total = float(lluvia.sum()) if not lluvia.empty else 0.0
            temp_prom = float(temp.mean()) if not temp.empty else None
            suelo_prom = float(suelo.mean()) if not suelo.empty else None
            dias_secos = round(float((precipitacion.fillna(0) == 0).sum()) / 24, 1) if not precipitacion.empty else 0

            if suelo_prom is not None and (suelo_prom < 0.15 or dias_secos >= 5):
                riesgo = "Alto"
            elif suelo_prom is not None and (suelo_prom < 0.25 or dias_secos >= 3):
                riesgo = "Medio"
            else:
                riesgo = "Bajo"

            rows.append({
                "Región": punto["region"],
                "Provincia": punto["provincia"],
                "Punto": punto["punto"],
                "Latitud": punto["lat"],
                "Longitud": punto["lon"],
                "Temperatura actual (°C)": current.get("temperature_2m"),
                "Temperatura promedio (°C)": temp_prom,
                "Humedad aire actual (%)": current.get("relative_humidity_2m"),
                "Precipitación acumulada (mm)": precip_total,
                "Lluvia acumulada (mm)": lluvia_total,
                "Humedad suelo promedio (m³/m³)": suelo_prom,
                "Días secos estimados": dias_secos,
                "Riesgo sequía": riesgo,
                "Estado": "OK",
            })
        except Exception as exc:
            rows.append({
                "Región": punto.get("region"),
                "Provincia": punto.get("provincia"),
                "Punto": punto.get("punto"),
                "Latitud": punto.get("lat"),
                "Longitud": punto.get("lon"),
                "Estado": f"Error: {exc}",
            })

    return pd.DataFrame(rows)


def nivel_regional_desde_df(df_region):
    """Calcula nivel regional con base en los puntos válidos."""
    if df_region.empty or "Riesgo sequía" not in df_region.columns:
        return "Sin datos"
    riesgos = df_region["Riesgo sequía"].dropna().tolist()
    if "Alto" in riesgos:
        return "Alto"
    if "Medio" in riesgos:
        return "Medio"
    if "Bajo" in riesgos:
        return "Bajo"
    return "Sin datos"


def render_mapa_regional_plotly(df_region, titulo="Mapa regional climático"):
    """Renderiza un mapa propio usando Plotly + tiles Carto, sin depender de Windy."""
    df_ok = df_region[df_region["Estado"].eq("OK")].copy()
    if df_ok.empty:
        st.warning("No hay puntos válidos para dibujar el mapa regional.")
        return

    df_ok["Tamaño lluvia"] = df_ok["Precipitación acumulada (mm)"].fillna(0).clip(lower=0) + 4
    centro = {
        "lat": float(df_ok["Latitud"].mean()),
        "lon": float(df_ok["Longitud"].mean()),
    }
    zoom = 5.4 if df_ok["Región"].nunique() > 1 else 6.6

    fig = px.scatter_mapbox(
        df_ok,
        lat="Latitud",
        lon="Longitud",
        color="Riesgo sequía",
        size="Tamaño lluvia",
        hover_name="Punto",
        hover_data={
            "Región": True,
            "Provincia": True,
            "Temperatura actual (°C)": ":.1f",
            "Precipitación acumulada (mm)": ":.2f",
            "Humedad suelo promedio (m³/m³)": ":.3f",
            "Días secos estimados": ":.1f",
            "Latitud": False,
            "Longitud": False,
            "Tamaño lluvia": False,
        },
        center=centro,
        zoom=zoom,
        height=560,
        title=titulo,
        mapbox_style="carto-positron",
    )
    fig.update_traces(marker=dict(opacity=0.86, sizemin=12), selector=dict(mode="markers"))
    style_plotly(fig, height=560)
    fig.update_layout(
        margin=dict(l=10, r=10, t=48, b=10),
        legend_title_text="Riesgo",
    )
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def render_modulo_regional(refresh_key=0):
    """Módulo regional: datos divididos por región + mapa propio."""
    st.sidebar.subheader("🧭 División regional")
    region = st.sidebar.selectbox(
        "Región de análisis",
        ["Todas las regiones", "Costa", "Sierra", "Amazonía", "Insular", "Región Sur"],
        index=0,
    )
    tipo_mapa = st.sidebar.radio(
        "Método de visualización",
        ["Mapa regional propio", "Windy como apoyo visual"],
        index=0,
        help="El mapa regional propio permite ver puntos, métricas y riesgo por zona. Windy sirve como radar meteorológico de apoyo.",
    )

    if st.sidebar.button("🔄 Actualizar región", use_container_width=True):
        st.session_state.refresh_key += 1
        st.cache_data.clear()
        st.rerun()

    with st.spinner("Consultando Open-Meteo por región y construyendo mapa..."):
        df_region = fetch_regional_open_meteo_cached(region, refresh_key)

    df_ok = df_region[df_region["Estado"].eq("OK")].copy()
    if df_ok.empty:
        st.error("No se pudieron obtener datos regionales. Revisa conexión o intenta actualizar.")
        st.dataframe(df_region, use_container_width=True, hide_index=True)
        return

    nivel_region = nivel_regional_desde_df(df_ok)
    temp_media = df_ok["Temperatura actual (°C)"].mean()
    precip_total = df_ok["Precipitación acumulada (mm)"].sum()
    suelo_media = df_ok["Humedad suelo promedio (m³/m³)"].mean()
    puntos_alto = int((df_ok["Riesgo sequía"] == "Alto").sum())

    render_section_header(
        "🧭 Vista regional climática",
        "Datos divididos por región usando puntos virtuales de monitoreo. Open-Meteo se consulta con ECMWF para que la temperatura y precipitación estén más alineadas con Windy.",
        "Regionalización",
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("Región seleccionada", region, f"{len(df_ok)} puntos virtuales", "🗺️", "low")
    with c2:
        metric_card("Temperatura media", f"{temp_media:.1f} °C", "Promedio de puntos activos", "🌡️", "medium" if temp_media >= 30 else "low")
    with c3:
        metric_card("Precipitación total", f"{precip_total:.1f} mm", "Suma regional acumulada", "🌧️", "medium" if precip_total <= 2 else "low")
    with c4:
        metric_card("Riesgo regional", nivel_region, f"{puntos_alto} puntos en riesgo alto", "🍂", "high" if nivel_region == "Alto" else "medium" if nivel_region == "Medio" else "low")

    insight_box(
        "Esta vista reemplaza el enfoque de un solo punto por una lectura territorial. Cada marcador representa una estación virtual consultada en Open-Meteo ECMWF para acercar los datos al mapa Windy ECMWF. Son datos confiables para análisis operativo, pero no se presentan como medición exacta 100%.",
        "medium" if nivel_region == "Medio" else "high" if nivel_region == "Alto" else "low",
    )

    if tipo_mapa == "Mapa regional propio":
        render_mapa_regional_plotly(df_ok, f"Mapa climático regional · {region}")
    else:
        centro_lat = float(df_ok["Latitud"].mean())
        centro_lon = float(df_ok["Longitud"].mean())
        st.caption("Windy se mantiene como apoyo visual ECMWF. La tabla y los KPIs regionales salen de Open-Meteo ECMWF por puntos.")
        render_windy_iframe_map(centro_lat, centro_lon, overlay="rain", height=540, zoom=6)

    st.markdown("---")
    col_chart, col_table = st.columns([1.2, 1], gap="large")

    with col_chart:
        if region == "Todas las regiones":
            df_group = df_ok.groupby("Región", as_index=False).agg({
                "Temperatura actual (°C)": "mean",
                "Precipitación acumulada (mm)": "sum",
                "Humedad suelo promedio (m³/m³)": "mean",
                "Días secos estimados": "mean",
            })
            fig_reg = px.bar(
                df_group,
                x="Región",
                y="Precipitación acumulada (mm)",
                title="Precipitación acumulada por región",
                text_auto=".1f",
                height=360,
            )
        else:
            fig_reg = px.bar(
                df_ok.sort_values("Precipitación acumulada (mm)", ascending=False),
                x="Punto",
                y="Precipitación acumulada (mm)",
                title="Precipitación acumulada por punto",
                text_auto=".1f",
                height=360,
            )
        style_plotly(fig_reg, height=360)
        st.plotly_chart(fig_reg, use_container_width=True, config={"displayModeBar": False})

    with col_table:
        st.markdown('<div class="detail-panel-title">Resumen regional</div>', unsafe_allow_html=True)
        detail_metric_card("Humedad media del suelo", f"{suelo_media:.3f} m³/m³")
        detail_metric_card("Puntos con riesgo alto", f"{puntos_alto}")
        detail_metric_card("Puntos monitoreados", f"{len(df_ok)}")

    st.markdown("#### 📋 Datos regionales usados")
    columnas = [
        "Región", "Provincia", "Punto", "Temperatura actual (°C)",
        "Precipitación acumulada (mm)", "Lluvia acumulada (mm)",
        "Humedad suelo promedio (m³/m³)", "Días secos estimados", "Riesgo sequía",
    ]
    st.dataframe(df_ok[columnas], use_container_width=True, hide_index=True)
    st.download_button(
        label="⬇️ Descargar datos regionales en CSV",
        data=dataframe_to_csv_bytes(df_ok),
        file_name=f"datos_regionales_{region.lower().replace(' ', '_')}.csv",
        mime="text/csv",
        use_container_width=True,
    )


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
    page_title="Climate Command Center UX/UI V2", 
    page_icon="🌎",
    layout="wide",
    initial_sidebar_state="expanded"
)

apply_professional_theme()
apply_visible_redesign_v2()
apply_light_ecmwf_theme_v8()
render_hero()

# ==========================================
# 2. CONTROL DE NAVEGACIÓN (BARRA LATERAL)
# ==========================================
st.sidebar.markdown(
    """
    <div class="sidebar-brand">
        <div class="sidebar-brand-title">🌎 Climate Command Center</div>
        <div class="sidebar-brand-caption">Controla ubicación, fuentes de datos y módulos del observatorio.</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Variable clave para alternar entre las vistas
modo_dashboard = st.sidebar.radio(
    "Selecciona el módulo operativo:",
    [
        "Tiempo Real (Open-Meteo + Windy + GEOGLOWS)",
        "Regional (Open-Meteo por regiones + mapa propio)",
        "Histórico (Archivos Locales/Cargados)",
    ]
)

st.sidebar.markdown("---")

# ==========================================
# MÓDULO 1: TIEMPO REAL (Open-Meteo + Windy)
# ==========================================
if modo_dashboard == "Tiempo Real (Open-Meteo + Windy + GEOGLOWS)":
    st.sidebar.subheader("📍 Ubicación de monitoreo")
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
    st.sidebar.subheader("🌐 Datos numéricos Windy")
    windy_api_key = st.sidebar.text_input(
        "API key Windy Point Forecast",
        value="",
        type="password",
        help="Necesaria para que Temperatura actual y pronóstico 7 días salgan directamente de Windy. Sin key se usa Open-Meteo ECMWF como respaldo."
    ).strip()
    windy_model = st.sidebar.selectbox(
        "Modelo Windy para datos y mapa",
        ["gfs", "icon"],
        index=0,
        help="El mapa Windy se ajusta al mismo modelo seleccionado para que los datos numéricos sean coherentes."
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
    def renderizar_modulo_tiempo_real(latitud, longitud, capa, windy_api_key, windy_model, geoglows_base_url, fecha_geoglows, comid_geoglows, activar_geoglows, refresh_key):
        with st.spinner("Actualizando Windy Point Forecast, Open-Meteo y GEOGLOWS..."):
            try:
                datos, aviso_fuente = fetch_weather_aligned_with_windy(
                    latitud,
                    longitud,
                    windy_api_key=windy_api_key,
                    windy_model=windy_model,
                    refresh_key=refresh_key,
                )
            except Exception as e:
                st.error(f"Fallo consultando las fuentes climáticas para la ubicación seleccionada: {e}")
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

        render_section_header(
            "Monitoreo en tiempo real",
            "Al cambiar latitud o longitud, se recalculan los datos Windy/Open-Meteo y se recentran todos los mapas Windy. GEOGLOWS se actualiza por fecha y COMID porque sus endpoints públicos son nacionales o por tramo hidrológico.",
            kicker="Fuentes sincronizadas"
        )
        render_fuentes_estado(latitud, longitud, geoglows_paquete if activar_geoglows else None)
        if aviso_fuente:
            st.warning(aviso_fuente)
        else:
            st.success(f"Datos visibles de temperatura tomados desde Windy Point Forecast · modelo {windy_model}. El promedio Ecuador se calcula con Open-Meteo ECMWF y contexto GEOGLOWS.")

        # Procesamiento inmediato de DataFrames
        temp_actual = datos["current"]["temperature_2m"]
        humedad_actual = datos["current"]["relative_humidity_2m"]
        lluvia_actual = datos["current"]["precipitation"]

        # Conversión robusta a Series de pandas.
        # pd.to_numeric(lista) puede devolver numpy.ndarray; por eso no se usa .fillna()
        # directamente sobre el resultado. Esto evita el error:
        # AttributeError: 'numpy.ndarray' object has no attribute 'fillna'
        fechas_horarias = pd.to_datetime(datos["hourly"].get("time", []), errors="coerce")
        n_filas = len(fechas_horarias)

        def serie_numerica_horaria(values, fill_value=0.0):
            s = pd.Series(values if values is not None else [], dtype="float64")
            if len(s) < n_filas:
                s = s.reindex(range(n_filas))
            elif len(s) > n_filas:
                s = s.iloc[:n_filas]
            return pd.to_numeric(s, errors="coerce").fillna(fill_value).reset_index(drop=True)

        df_tr = pd.DataFrame({
            "Fecha": pd.Series(fechas_horarias).reset_index(drop=True),
            "Temperatura (°C)": serie_numerica_horaria(datos["hourly"].get("temperature_2m", []), temp_actual if temp_actual is not None else 0),
            "Precipitación (mm)": serie_numerica_horaria(datos["hourly"].get("precipitation", []), 0),
            "Lluvia (mm)": serie_numerica_horaria(datos["hourly"].get("rain", []), 0),
            "Humedad Relativa (%)": serie_numerica_horaria(datos["hourly"].get("relative_humidity_2m", []), humedad_actual if humedad_actual is not None else 0),
            "Humedad del Suelo (m³/m³)": serie_numerica_horaria(datos["hourly"].get("soil_moisture_0_to_10cm", []), 0.20),
        }).dropna(subset=["Fecha"])

        lluvia_total = df_tr["Precipitación (mm)"].sum()
        df_tr["Lluvia Acumulada"] = df_tr["Precipitación (mm)"].cumsum()
        muestras_por_dia = max(1, round(24 / max(1, df_tr["Fecha"].sort_values().diff().dt.total_seconds().dropna().median() / 3600 if not df_tr["Fecha"].sort_values().diff().dt.total_seconds().dropna().empty else 1)))
        dias_secos = round((df_tr["Precipitación (mm)"].fillna(0) == 0).sum() / muestras_por_dia, 1)
        suelo_promedio = df_tr["Humedad del Suelo (m³/m³)"].mean()

        # --- DISTRIBUCIÓN EN MATRIZ SIMÉTRICA (FILA 1) ---
        col_izq, col_der = st.columns([1.2, 1.3], gap="large")

        with col_izq:
            st.markdown("### 🌡️ Estado de la estación virtual")
            
            # Alertas compactas dentro de la misma columna
            if lluvia_actual > 15:
                insight_box(f"🚨 <b>Inundación:</b> lluvia extrema ({lluvia_actual} mm).", "high")
            elif suelo_promedio < 0.18:
                insight_box(f"🍂 <b>Estrés hídrico:</b> suelo crítico ({suelo_promedio:.2f} m³/m³).", "medium")
            else:
                insight_box("✅ <b>Condiciones estables:</b> sin señales críticas inmediatas.", "low")

            # Cuadrícula interna de KPIs con diseño V2
            kpi1, kpi2 = st.columns(2)
            with kpi1:
                metric_card("Temperatura", f"{temp_actual:.1f} °C", "Lectura actual del proveedor seleccionado", "🌡️", "medium" if temp_actual >= 30 else "low")
                metric_card("Lluvia horaria", f"{lluvia_actual:.2f} mm", "Precipitación actual", "☔", "high" if lluvia_actual > 15 else "low")
            with kpi2:
                metric_card("Humedad aire", f"{humedad_actual:.1f} %", "Humedad relativa del pronóstico", "💧", "low")
                metric_card("Días secos", f"{dias_secos}", "Estimación últimos 7 días", "🍂", "medium" if dias_secos >= 3 else "low")

        with col_der:
            st.subheader("🗺️ Radar Satelital")
            # El mapa de Windy lee las coordenadas reactivamente
            windy_iframe = f"""
            <iframe
            src="https://embed.windy.com/embed.html?type=map&location=coordinates&metricRain=mm&metricTemp=%C2%B0C&metricWind=km%2Fh&zoom=8&overlay={capa}&product={windy_model}&level=surface&lat={latitud}&lon={longitud}"
            width="100%" height="240" frameborder="0">
            </iframe>
            """
            st.components.v1.html(windy_iframe, height=250)

        st.markdown("---")

        # --- DETALLE DE GRÁFICOS (FILA 2) ---
        # Se reemplaza la vista anterior de 3 pestañas por 4 variables claras:
        # Temperatura, Precipitación, Lluvias y Sequía.
        render_section_header(
            "Monitoreo visual: temperatura, precipitación, lluvias y sequía",
            "Resumen visual de las variables principales para interpretar rápidamente calor, lluvia reciente y posible estrés hídrico.",
            kicker="Variables climáticas"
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

        render_command_strip(
            latitud,
            longitud,
            capa,
            nivel_sequia,
            temp_actual,
            lluvia_total,
            activar_geoglows,
        )

        # Tarjetas superiores: una tarjeta por variable
        card_temp, card_precip, card_lluvia, card_sequia = st.columns(4)

        with card_temp:
            metric_card("Temperatura", f"{temp_actual:.1f} °C", f"Promedio {temp_promedio:.1f} °C · Máx {temp_max:.1f} °C", "🌡️", "medium" if temp_max >= 30 else "low")

        with card_precip:
            metric_card("Precipitación", f"{precipitacion_total:.2f} mm", f"Pico horario {precipitacion_max:.2f} mm", "🌧️", "high" if precipitacion_total >= 50 else "medium" if precipitacion_total <= 2 else "low")

        with card_lluvia:
            metric_card("Lluvias", f"{lluvia_total:.2f} mm", f"Horas con lluvia {horas_con_lluvia} · Máx {lluvia_max:.2f} mm", "☔", "medium" if horas_con_lluvia == 0 else "low")

        with card_sequia:
            metric_card("Sequía", nivel_sequia, f"Suelo prom. {suelo_promedio:.3f} m³/m³ · Días secos {dias_secos}", "🍂", "high" if nivel_sequia == "Alto" else "medium" if nivel_sequia == "Medio" else "low")

        insight_box(mensaje_sequia, "high" if nivel_sequia == "Alto" else "medium" if nivel_sequia == "Medio" else "low")

        if activar_geoglows and geoglows_paquete:
            st.markdown("#### 🇪🇨 Resumen GEOGLOWS Ecuador")
            g1, g2, g3, g4 = st.columns(4)
            with g1:
                summary_metric_card("Alertas de inundación", geoglows_metric_value(geoglows_paquete, "alertas", "inundacion"), "Eventos detectados")
            with g2:
                summary_metric_card("Alertas de caudal", geoglows_metric_value(geoglows_paquete, "alertas", "caudal"), "Tramos con vigilancia")
            with g3:
                summary_metric_card("Alertas de nivel de agua", geoglows_metric_value(geoglows_paquete, "alertas", "nivel_agua"), "Puntos monitoreados")
            with g4:
                summary_metric_card("Hotspots FIRMS 24h", geoglows_metric_value(geoglows_paquete, "hotspots", "firms_24h"), "Focos recientes")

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
                st.caption(f"Mapa Windy con capa de temperatura superficial usando el mismo modelo de datos: {windy_model}.")
                render_windy_iframe_map(latitud, longitud, overlay="temp", product=windy_model, height=420, zoom=8)

            with col_info:
                st.markdown('<div class="detail-panel-title">Datos visibles del pronóstico Windy</div>', unsafe_allow_html=True)
                proveedor_datos = datos.get("dashboard_provider", "Open-Meteo ECMWF")
                es_windy = "Windy" in str(proveedor_datos)
                etiqueta_fuente = "Windy API" if es_windy else "Open-Meteo ECMWF respaldo"
                detail_metric_card(f"Temperatura actual · {etiqueta_fuente}", f"{temp_actual:.1f} °C", "Valor del punto monitoreado para la hora más cercana.")
                detail_metric_card(f"Promedio próximos 7 días · {etiqueta_fuente}", f"{temp_promedio:.1f} °C", "Calculado desde la serie horaria que alimenta la tira tipo Windy.")
                detail_metric_card("Máxima pronosticada", f"{temp_max:.1f} °C")
                detail_metric_card("Mínima pronosticada", f"{temp_min:.1f} °C")
                if temp_max >= 30:
                    st.warning("Temperatura alta: posible estrés térmico.")
                else:
                    st.success("Temperatura sin señal crítica alta.")
                if es_windy:
                    st.caption("Estos datos visibles salen de Windy Point Forecast API; el mapa Windy usa el mismo modelo seleccionado.")
                else:
                    st.caption("El iframe de Windy no permite leer su tabla interna. Sin API key, estos datos son respaldo Open-Meteo ECMWF y se muestran como aproximación operativa.")

            render_windy_visible_forecast_strip(df_tr, datos.get("dashboard_provider", "Open-Meteo ECMWF"))
            render_temperature_7_day_forecast(df_tr, datos.get("dashboard_provider", "Open-Meteo ECMWF"))
            contexto_ecuador_temp = construir_promedio_ecuador_open_meteo(refresh_key, geoglows_paquete if activar_geoglows else None)
            render_promedio_ecuador_temperatura(contexto_ecuador_temp, datos.get("dashboard_provider", "Open-Meteo ECMWF"), temp_promedio)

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
            style_plotly(fig_temp)
            st.plotly_chart(fig_temp, use_container_width=True, config={"displayModeBar": False})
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
                render_windy_iframe_map(latitud, longitud, overlay="rain", product=windy_model, height=420, zoom=8)

            with col_info:
                st.markdown('<div class="detail-panel-title">Datos visibles</div>', unsafe_allow_html=True)
                detail_metric_card("Precipitación acumulada", f"{precipitacion_total:.2f} mm")
                detail_metric_card("Pico horario", f"{precipitacion_max:.2f} mm")
                detail_metric_card("Lluvia horaria actual", f"{lluvia_actual:.2f} mm")
                if precipitacion_total <= 2:
                    st.warning("Precipitación muy baja: posible déficit hídrico.")
                elif precipitacion_total >= 50:
                    st.error("Precipitación alta: revisar riesgo de crecidas o inundaciones.")
                else:
                    st.success("Precipitación en rango intermedio.")

                if activar_geoglows and geoglows_paquete:
                    st.markdown('<div class="detail-panel-title">GEOGLOWS</div>', unsafe_allow_html=True)
                    detail_metric_card("Alertas de caudal", geoglows_metric_value(geoglows_paquete, "alertas", "caudal"))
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
            style_plotly(fig_precip)
            st.plotly_chart(fig_precip, use_container_width=True, config={"displayModeBar": False})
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
                st.markdown('<div class="detail-panel-title">Datos visibles</div>', unsafe_allow_html=True)
                detail_metric_card("Lluvia acumulada", f"{lluvia_total:.2f} mm")
                detail_metric_card("Horas con lluvia", f"{horas_con_lluvia}")
                detail_metric_card("Máxima horaria", f"{lluvia_max:.2f} mm")
                st.caption("La línea acumulada permite ver si la lluvia fue puntual o sostenida.")

                if activar_geoglows and geoglows_paquete:
                    st.markdown('<div class="detail-panel-title">GEOGLOWS</div>', unsafe_allow_html=True)
                    detail_metric_card("Alertas de inundación", geoglows_metric_value(geoglows_paquete, "alertas", "inundacion"))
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
            style_plotly(fig_lluvia)
            st.plotly_chart(fig_lluvia, use_container_width=True, config={"displayModeBar": False})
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
                    product=windy_model,
                    height=420,
                    zoom=8,
                )

            with col_info:
                st.markdown('<div class="detail-panel-title">Datos visibles</div>', unsafe_allow_html=True)
                detail_metric_card("Nivel de riesgo", nivel_sequia)
                detail_metric_card("Humedad promedio del suelo", f"{suelo_promedio:.3f} m³/m³")
                detail_metric_card("Días secos estimados", f"{dias_secos}")
                st.write(mensaje_sequia)

                if activar_geoglows:
                    st.markdown('<div class="detail-panel-title">Capas GEOGLOWS útiles</div>', unsafe_allow_html=True)
                    detail_metric_card("Hotspots FIRMS 24h", geoglows_metric_value(geoglows_paquete, "hotspots", "firms_24h"))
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
                fig_gauge.update_layout(paper_bgcolor="rgba(0,0,0,0)", font=dict(family="Inter, Segoe UI, sans-serif", color=INK))
                st.plotly_chart(fig_gauge, use_container_width=True, config={"displayModeBar": False})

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
                style_plotly(fig_sequia)
                st.plotly_chart(fig_sequia, use_container_width=True, config={"displayModeBar": False})

            mostrar_tabla_datos(
                df_tr,
                ["Fecha", "Humedad del Suelo (m³/m³)", "Precipitación (mm)"],
                "Ver datos horarios usados para sequía",
            )

        # ==========================================
        # DESCARGAS DE DATOS: OPEN-METEO + GEOGLOWS
        # ==========================================
        st.markdown("---")
        render_section_header(
            "Descarga de datos del dashboard",
            "Puedes descargar los datos que alimentan las gráficas. Open-Meteo se descarga como CSV/JSON; GEOGLOWS se descarga como JSON, CSV o enlaces GeoTIFF según el producto.",
            kicker="Evidencia técnica"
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
    renderizar_modulo_tiempo_real(latitud, longitud, capa, windy_api_key, windy_model, geoglows_base_url, fecha_geoglows, comid_geoglows, activar_geoglows, st.session_state.refresh_key)

# ==========================================
# MÓDULO 2: REGIONAL (Open-Meteo + mapa propio)
# ==========================================
elif modo_dashboard == "Regional (Open-Meteo por regiones + mapa propio)":
    render_modulo_regional(st.session_state.refresh_key)

# ==========================================
# MÓDULO 3: HISTÓRICO (Archivos y Pipeline)
# ==========================================
elif modo_dashboard == "Histórico (Archivos Locales/Cargados)":
    # Bloque try/except limpio para cargar tu pipeline personalizado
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

        render_section_header("Descarga de datos históricos filtrados", "Exporta la vista depurada para análisis externo.", kicker="Histórico")
        st.download_button(
            label="Descargar histórico filtrado en CSV",
            data=dataframe_to_csv_bytes(df_f),
            file_name="historico_filtrado_dashboard.csv",
            mime="text/csv",
            use_container_width=True,
            key="download_historico_filtrado_csv",
        )
        st.markdown("---")

        render_section_header("Indicadores consolidados", "Resumen de estaciones y comportamiento SPI filtrado.", kicker="Histórico")
        col_kpi1, col_kpi2 = st.columns(2)
        with col_kpi1:
            st.metric("Total de Estaciones Registradas", df_f["codigo"].nunique())
        with col_kpi2:
            st.metric("SPI Promedio Evaluado", round(df_f["spi"].mean(), 2))
            
        st.markdown("---")

        render_section_header("Tendencia histórica del índice estandarizado de precipitación SPI", "Comparación anual por estación para detectar variabilidad y sequía meteorológica.", kicker="Análisis temporal") 
        fig_spi = px.line(df_f, x="anio", y="spi", color="estacion", title="Evolución Histórica SPI")
        style_plotly(fig_spi)
        st.plotly_chart(fig_spi, use_container_width=True, config={"displayModeBar": False}) 

        st.markdown("---")
        
        render_section_header("Diagnóstico de anomalías en estaciones", "Revisión de posibles valores atípicos o inconsistentes.", kicker="Calidad de datos")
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