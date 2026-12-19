import html
import math
import os
import re
import threading
import time
from collections import Counter
from datetime import datetime, timezone
from itertools import combinations
import numpy as np
import requests
import pandas as pd
import plotly.express as px
import streamlit as st
from google.cloud import bigquery
from google.oauth2 import service_account
from google import genai

st.set_page_config(
    page_title="INDIEPULSE // 16-BIT ARCADE",
    page_icon="🕹️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ==========================================================
# ESTADO DE NAVEGACIÓN ENTRE MÓDULOS Y MODO LECTURA
# ==========================================================
MODULOS_NAV = [
    "1P // BENCHMARK",
    "2P // NICHOS",
    "3P // CALENDARIO",
    "4P // RADAR VIVO",
]
if "nav_modulo" not in st.session_state:
    st.session_state["nav_modulo"] = MODULOS_NAV[0]
if "modo_lectura_aplus" not in st.session_state:
    st.session_state["modo_lectura_aplus"] = False
if "saltar_a_juego" not in st.session_state:
    st.session_state["saltar_a_juego"] = None


def saltar_a_benchmark(nombre_juego: str):
    """Guarda el juego elegido y salta directo a 1P // BENCHMARK."""
    st.session_state["saltar_a_juego"] = str(nombre_juego).strip()
    st.session_state["nav_modulo"] = "1P // BENCHMARK"


# ==========================================================
# ESTILO 16-BIT CRT ARCADE (CONTRASTE BLINDADO EN STREAMLIT)
# ==========================================================
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Chakra+Petch:wght@400;600;700&family=Press+Start+2P&display=swap');

    :root, .stApp {
        color-scheme: dark !important;
        --primary-color: #FF2A6D;
        --background-color: #0D1026;
        --secondary-background-color: #14193B;
        --text-color: #F5F7FF;

        --bg-main: #0D1026;
        --bg-panel: #080B1A;
        --bg-card: #121738;
        --bg-btn-sec: #1B2354;
        --bg-btn-sec-hover: #28347A;
        --text-main: #F5F7FF;
        --text-soft: #C7D2FE;
        --accent-cyan: #05D9E8;
        --accent-pink: #E11D62;
        --accent-pink-bright: #FF2A6D;
        --accent-gold: #FFD700;
        --accent-green: #4ADE80;
        --ink-dark: #050714;
    }

    /* Fondo principal y rejilla CRT de extremo a extremo */
    html, body, .stApp, div[data-testid="stAppViewContainer"] {
        background-color: var(--bg-main) !important;
        background-image:
            linear-gradient(rgba(5, 217, 232, 0.06) 1px, transparent 1px),
            linear-gradient(90deg, rgba(5, 217, 232, 0.06) 1px, transparent 1px) !important;
        background-size: 26px 26px !important;
        color: var(--text-main) !important;
        font-family: 'Chakra Petch', system-ui, sans-serif !important;
    }

    /* Blindar iconos Material Symbols de Streamlit */
    span[data-testid="stIconMaterial"],
    [data-testid="stIconMaterial"] {
        font-family: 'Material Symbols Rounded', 'Material Symbols Outlined', sans-serif !important;
        font-size: 1.2rem !important;
        line-height: 1 !important;
        letter-spacing: normal !important;
        text-transform: none !important;
        flex-shrink: 0 !important;
        color: var(--accent-cyan) !important;
    }

    /* Ocultar sidebar y estilizar barra superior */
    section[data-testid="stSidebar"],
    button[data-testid="collapsedControl"] {
        display: none !important;
    }
    header[data-testid="stHeader"] {
        background-color: #090C1F !important;
        border-bottom: 3px solid var(--accent-cyan) !important;
    }
    header[data-testid="stHeader"] button,
    header[data-testid="stHeader"] span,
    header[data-testid="stHeader"] svg {
        color: var(--text-main) !important;
        fill: var(--text-main) !important;
    }
    div[data-testid="stMainMenuPopover"],
    ul[data-testid="stMainMenuList"] {
        background-color: var(--bg-panel) !important;
        border: 2px solid var(--accent-cyan) !important;
        border-radius: 0px !important;
        color: var(--text-main) !important;
    }
    ul[data-testid="stMainMenuList"] li,
    ul[data-testid="stMainMenuList"] span,
    ul[data-testid="stMainMenuList"] div {
        color: var(--text-main) !important;
        background-color: transparent !important;
    }
    ul[data-testid="stMainMenuList"] li:hover {
        background-color: var(--bg-btn-sec-hover) !important;
    }

    /* Títulos arcade con buen tamaño y alto contraste */
    h1, h2, h3 {
        font-family: 'Press Start 2P', monospace !important;
        font-size: 1.0rem !important;
        line-height: 1.65 !important;
        text-transform: uppercase !important;
        color: var(--accent-gold) !important;
        text-shadow: 3px 3px 0px var(--ink-dark) !important;
        margin-top: 0.45rem !important;
        margin-bottom: 0.9rem !important;
    }
    h4 {
        font-family: 'Chakra Petch', sans-serif !important;
        font-size: 1.08rem !important;
        font-weight: 700 !important;
        line-height: 1.35 !important;
        text-transform: uppercase !important;
        letter-spacing: 0.05em !important;
        color: var(--accent-cyan) !important;
        text-shadow: 2px 2px 0px var(--ink-dark) !important;
        margin-bottom: 0.5rem !important;
    }

    /* Texto de contenido (solo dentro de contenedores de texto, nunca sobre botones) */
    div[data-testid="stMarkdownContainer"] p,
    div[data-testid="stMarkdownContainer"] li,
    div[data-testid="stText"],
    div[data-testid="stSpinner"] p {
        font-family: 'Chakra Petch', sans-serif !important;
        font-size: 1.02rem !important;
        line-height: 1.55 !important;
        color: var(--text-main) !important;
    }
    div[data-testid="stMarkdownContainer"] strong {
        color: var(--accent-gold) !important;
        font-weight: 700 !important;
    }
    div[data-testid="stMarkdownContainer"] a {
        color: var(--accent-cyan) !important;
        font-weight: 600 !important;
    }
    div[data-testid="stMarkdownContainer"] code,
    code {
        background-color: #1D2559 !important;
        color: #F5F7FF !important;
        border: 1px solid #39489A !important;
        border-radius: 0px !important;
        padding: 1px 5px !important;
        font-family: monospace !important;
    }
    div[data-testid="stCaptionContainer"],
    div[data-testid="stCaptionContainer"] p {
        font-family: 'Chakra Petch', sans-serif !important;
        font-size: 0.92rem !important;
        color: var(--text-soft) !important;
    }

    /* Etiquetas de formularios */
    div[data-testid="stWidgetLabel"] label,
    div[data-testid="stWidgetLabel"] p,
    div[data-testid="stCheckbox"] label p,
    div[data-testid="stToggle"] label p {
        font-family: 'Chakra Petch', sans-serif !important;
        font-size: 0.92rem !important;
        font-weight: 700 !important;
        letter-spacing: 0.04em !important;
        color: var(--text-soft) !important;
        text-transform: uppercase !important;
    }

    /* Slider (valores numéricos arriba y abajo) */
    div[data-testid="stSliderTickBarMin"],
    div[data-testid="stSliderTickBarMax"],
    div[data-testid="stSliderThumbValue"],
    div[data-baseweb="slider"] div {
        font-family: 'Chakra Petch', sans-serif !important;
        font-weight: 600 !important;
        color: var(--text-main) !important;
    }

    /* Tooltips */
    div[data-testid="stTooltipContent"],
    div[data-baseweb="tooltip"],
    div[role="tooltip"] {
        background-color: var(--bg-panel) !important;
        border: 2px solid var(--accent-cyan) !important;
        border-radius: 0px !important;
        color: var(--text-main) !important;
    }
    div[data-testid="stTooltipContent"] *,
    div[data-baseweb="tooltip"] *,
    div[role="tooltip"] * {
        color: var(--text-main) !important;
        font-family: 'Chakra Petch', sans-serif !important;
    }
    button[data-testid="stTooltipIcon"] svg {
        fill: var(--accent-cyan) !important;
        color: var(--accent-cyan) !important;
    }

    /* Divisor pixel */
    hr {
        border: none !important;
        border-top: 3px dashed #334085 !important;
    }

    /* Marquesina CRT superior */
    .crt-marquee {
        position: relative;
        background: linear-gradient(180deg, #1E1348 0%, #090C1F 100%);
        border: 4px solid var(--accent-cyan);
        box-shadow:
            inset 0 0 0 4px var(--ink-dark),
            inset 0 0 28px rgba(5, 217, 232, 0.22),
            6px 6px 0px var(--ink-dark);
        padding: 18px 22px;
        margin-bottom: 20px;
        overflow: hidden;
    }
    .crt-marquee::after {
        content: "";
        position: absolute;
        inset: 0;
        background: repeating-linear-gradient(
            0deg,
            rgba(0, 0, 0, 0.16) 0px,
            rgba(0, 0, 0, 0.16) 2px,
            transparent 2px,
            transparent 4px
        );
        pointer-events: none;
    }
    .crt-status-bar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 10px;
        font-family: 'Chakra Petch', sans-serif;
        font-size: 0.86rem;
        font-weight: 700;
        letter-spacing: 0.06em;
        color: var(--accent-green);
        border-bottom: 2px dashed #3B4687;
        padding-bottom: 9px;
        margin-bottom: 13px;
    }
    .pixel-coin {
        display: inline-block;
        width: 10px;
        height: 10px;
        background-color: var(--accent-gold);
        box-shadow: 2px 2px 0px var(--accent-pink-bright);
        margin-right: 8px;
    }
    .crt-title-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 12px;
    }
    .crt-title {
        font-family: 'Press Start 2P', monospace;
        font-size: 1.48rem;
        line-height: 1.35;
        color: var(--accent-gold);
        text-shadow: 3px 3px 0px var(--accent-pink-bright), 6px 6px 0px var(--ink-dark);
        margin: 0;
    }
    .crt-insert-coin {
        background-color: var(--accent-pink);
        color: #FFFFFF;
        border: 3px solid #FFFFFF;
        box-shadow: 4px 4px 0px var(--ink-dark);
        font-family: 'Press Start 2P', monospace;
        font-size: 0.65rem;
        padding: 8px 12px;
        letter-spacing: 0.05em;
    }
    .crt-sub {
        font-family: 'Chakra Petch', sans-serif;
        font-size: 1.04rem;
        color: var(--text-main);
        margin: 10px 0 0 0;
    }

    /* Botonera Arcade de navegación */
    div[role="radiogroup"] {
        display: flex !important;
        flex-direction: row !important;
        flex-wrap: wrap !important;
        gap: 12px !important;
        margin-bottom: 18px !important;
    }
    div[role="radiogroup"] > label {
        background-color: var(--bg-btn-sec) !important;
        border-top: 3px solid #6374D4 !important;
        border-left: 3px solid #6374D4 !important;
        border-right: 3px solid var(--ink-dark) !important;
        border-bottom: 5px solid var(--ink-dark) !important;
        border-radius: 0px !important;
        box-shadow: 4px 4px 0px var(--ink-dark) !important;
        padding: 10px 15px !important;
        margin: 0 !important;
        cursor: pointer !important;
    }
    div[role="radiogroup"] > label p,
    div[role="radiogroup"] > label span:not([data-testid="stIconMaterial"]),
    div[role="radiogroup"] > label div {
        font-family: 'Press Start 2P', monospace !important;
        font-size: 0.62rem !important;
        line-height: 1.45 !important;
        color: #F5F7FF !important;
        text-shadow: none !important;
    }
    div[role="radiogroup"] > label:hover {
        background-color: var(--bg-btn-sec-hover) !important;
    }
    div[role="radiogroup"] > label:has(input:checked),
    div[role="radiogroup"] > label[data-checked="true"] {
        background-color: var(--accent-pink) !important;
        border-top: 3px solid #FF94B8 !important;
        border-left: 3px solid #FF94B8 !important;
        border-right: 3px solid #6B0024 !important;
        border-bottom: 3px solid #6B0024 !important;
        transform: translate(2px, 2px) !important;
        box-shadow: 2px 2px 0px var(--ink-dark) !important;
    }
    div[role="radiogroup"] > label:has(input:checked) p,
    div[role="radiogroup"] > label:has(input:checked) span:not([data-testid="stIconMaterial"]),
    div[role="radiogroup"] > label[data-checked="true"] p {
        color: #FFFFFF !important;
        text-shadow: 2px 2px 0px var(--ink-dark) !important;
    }
    div[role="radiogroup"] > label > div:first-child {
        display: none !important;
    }

    /* Monitores CRT individuales para KPIs */
    div[data-testid="stMetric"] {
        background: radial-gradient(circle at top left, #18204F 0%, #090C1F 100%) !important;
        border: 3px solid var(--accent-cyan) !important;
        border-radius: 0px !important;
        box-shadow:
            inset 0 0 0 3px var(--ink-dark),
            inset 0 0 18px rgba(5, 217, 232, 0.16),
            5px 5px 0px var(--ink-dark) !important;
        padding: 14px 16px !important;
    }
    div[data-testid="stMetricLabel"],
    div[data-testid="stMetricLabel"] p,
    div[data-testid="stMetricLabel"] div {
        font-family: 'Chakra Petch', sans-serif !important;
        font-size: 0.84rem !important;
        font-weight: 700 !important;
        letter-spacing: 0.05em !important;
        color: var(--text-soft) !important;
        text-transform: uppercase !important;
    }
    div[data-testid="stMetricValue"],
    div[data-testid="stMetricValue"] div {
        font-family: 'Chakra Petch', sans-serif !important;
        font-size: 1.55rem !important;
        font-weight: 700 !important;
        line-height: 1.3 !important;
        color: var(--accent-gold) !important;
        text-shadow: 2px 2px 0px var(--ink-dark) !important;
        margin-top: 4px !important;
    }
    div[data-testid="stMetricDelta"],
    div[data-testid="stMetricDelta"] div {
        font-family: 'Chakra Petch', sans-serif !important;
        font-size: 0.9rem !important;
        font-weight: 600 !important;
        color: var(--accent-green) !important;
    }
    div[data-testid="stMetricDelta"] svg {
        fill: var(--accent-green) !important;
    }

    /* Pestañas estilo selector de nivel */
    div[data-baseweb="tab-list"] {
        background-color: transparent !important;
        border-bottom: 2px solid #2A3570 !important;
    }
    button[data-baseweb="tab"] {
        background-color: transparent !important;
    }
    button[data-baseweb="tab"],
    button[data-baseweb="tab"] p,
    button[data-baseweb="tab"] div {
        font-family: 'Press Start 2P', monospace !important;
        font-size: 0.66rem !important;
        line-height: 1.45 !important;
        text-transform: uppercase !important;
        color: var(--text-soft) !important;
    }
    button[data-baseweb="tab"]:hover p,
    button[data-baseweb="tab"][aria-selected="true"],
    button[data-baseweb="tab"][aria-selected="true"] p,
    button[data-baseweb="tab"][aria-selected="true"] div {
        color: var(--accent-gold) !important;
        text-shadow: 2px 2px 0px var(--ink-dark) !important;
    }
    div[data-baseweb="tab-highlight"] {
        background-color: var(--accent-pink-bright) !important;
        height: 4px !important;
    }

    /* Cartucho / Ficha de juego */
    .crt-cartridge {
        position: relative;
        background: linear-gradient(180deg, #151B42 0%, #090C1F 100%) !important;
        color: var(--text-main) !important;
        border: 3px solid var(--accent-pink-bright);
        box-shadow:
            inset 0 0 0 3px var(--ink-dark),
            6px 6px 0px var(--ink-dark);
        padding: 16px 18px;
        margin: 10px 0 16px 0;
    }
    .crt-cartridge p {
        font-family: 'Chakra Petch', sans-serif !important;
        font-size: 0.98rem !important;
        line-height: 1.5 !important;
        color: var(--text-main) !important;
    }
    .pixel-badge {
        display: inline-block;
        font-family: 'Chakra Petch', sans-serif;
        font-weight: 700;
        background-color: #1D265B;
        color: #F5F7FF !important;
        border: 2px solid var(--accent-cyan);
        padding: 3px 9px;
        font-size: 0.78rem;
        line-height: 1.3;
        margin: 3px 5px 3px 0;
    }
    .pixel-badge-gold {
        background-color: var(--accent-gold);
        color: #050714 !important;
        border-color: #050714;
    }
    .crt-specs {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 10px 14px;
        margin-top: 12px;
        padding-top: 12px;
        border-top: 2px dashed #3B4687;
        font-family: 'Chakra Petch', sans-serif;
        font-size: 0.95rem;
        color: var(--text-main) !important;
    }
    .crt-k {
        font-family: 'Chakra Petch', sans-serif;
        color: var(--accent-cyan) !important;
        font-size: 0.76rem;
        font-weight: 700;
        letter-spacing: 0.05em;
        text-transform: uppercase;
        display: block;
        margin-bottom: 2px;
    }

    /* Botones secundarios y de descarga (oscuro + borde cian + texto blanco SIEMPRE) */
    button[kind="secondary"],
    button[data-testid="stBaseButton-secondary"],
    button[data-testid="baseButton-secondary"],
    button[data-testid="stBaseButton-secondaryFormSubmit"],
    div[data-testid="stDownloadButton"] button,
    div[data-testid="stButton"] > button:not([kind="primary"]):not([data-testid*="primary"]) {
        background-color: var(--bg-btn-sec) !important;
        border-top: 2px solid var(--accent-cyan) !important;
        border-left: 2px solid var(--accent-cyan) !important;
        border-right: 3px solid var(--ink-dark) !important;
        border-bottom: 5px solid var(--ink-dark) !important;
        border-radius: 0px !important;
        box-shadow: 3px 3px 0px var(--ink-dark) !important;
        color: #FFFFFF !important;
        font-family: 'Chakra Petch', sans-serif !important;
        font-size: 0.92rem !important;
        font-weight: 700 !important;
        letter-spacing: 0.03em !important;
        padding: 9px 15px !important;
    }
    button[kind="secondary"] p,
    button[kind="secondary"] span:not([data-testid="stIconMaterial"]),
    button[data-testid="stBaseButton-secondary"] p,
    button[data-testid="stBaseButton-secondary"] span:not([data-testid="stIconMaterial"]),
    button[data-testid="baseButton-secondary"] p,
    div[data-testid="stDownloadButton"] button p,
    div[data-testid="stDownloadButton"] button span:not([data-testid="stIconMaterial"]),
    div[data-testid="stButton"] > button:not([kind="primary"]):not([data-testid*="primary"]) p,
    div[data-testid="stButton"] > button:not([kind="primary"]):not([data-testid*="primary"]) span:not([data-testid="stIconMaterial"]) {
        font-family: 'Chakra Petch', sans-serif !important;
        font-size: 0.92rem !important;
        font-weight: 700 !important;
        color: #FFFFFF !important;
        text-shadow: none !important;
    }
    button[kind="secondary"]:hover,
    button[data-testid="stBaseButton-secondary"]:hover,
    div[data-testid="stDownloadButton"] button:hover,
    div[data-testid="stButton"] > button:not([kind="primary"]):not([data-testid*="primary"]):hover {
        background-color: var(--bg-btn-sec-hover) !important;
        border-color: var(--accent-gold) !important;
    }
    button[kind="secondary"]:active,
    button[data-testid="stBaseButton-secondary"]:active,
    div[data-testid="stDownloadButton"] button:active {
        transform: translate(2px, 2px) !important;
        border-bottom-width: 3px !important;
    }

    /* Botón Start Principal (magenta sólido + texto blanco SIEMPRE) */
    button[kind="primary"],
    button[data-testid="stBaseButton-primary"],
    button[data-testid="baseButton-primary"],
    button[data-testid="stBaseButton-primaryFormSubmit"] {
        background-color: var(--accent-pink) !important;
        border-top: 3px solid #FF94B8 !important;
        border-left: 3px solid #FF94B8 !important;
        border-right: 3px solid #6B0024 !important;
        border-bottom: 5px solid #6B0024 !important;
        border-radius: 0px !important;
        box-shadow: 4px 4px 0px var(--ink-dark) !important;
        color: #FFFFFF !important;
        font-family: 'Press Start 2P', monospace !important;
        font-size: 0.66rem !important;
        line-height: 1.5 !important;
        padding: 11px 16px !important;
        text-transform: uppercase !important;
    }
    button[kind="primary"] p,
    button[kind="primary"] span:not([data-testid="stIconMaterial"]),
    button[data-testid="stBaseButton-primary"] p,
    button[data-testid="stBaseButton-primary"] span:not([data-testid="stIconMaterial"]),
    button[data-testid="baseButton-primary"] p {
        font-family: 'Press Start 2P', monospace !important;
        font-size: 0.66rem !important;
        color: #FFFFFF !important;
        text-shadow: 2px 2px 0px var(--ink-dark) !important;
    }
    button[kind="primary"]:hover,
    button[data-testid="stBaseButton-primary"]:hover {
        background-color: #FF2A6D !important;
    }
    button[kind="primary"]:active,
    button[data-testid="stBaseButton-primary"]:active {
        transform: translate(2px, 2px) !important;
        border-bottom-width: 3px !important;
    }

    /* Inputs, Selectboxes, Multiselects y Textareas (un solo borde, fondo oscuro sólido) */
    div[data-baseweb="select"] > div,
    div[data-baseweb="input"],
    div[data-baseweb="textarea"] {
        background-color: var(--bg-panel) !important;
        border: 2px solid var(--accent-cyan) !important;
        border-radius: 0px !important;
        box-shadow: 3px 3px 0px var(--ink-dark) !important;
        color: var(--text-main) !important;
    }
    div[data-baseweb="base-input"],
    div[data-baseweb="input"] > div,
    div[data-baseweb="textarea"] > div,
    div[data-baseweb="select"] > div > div {
        background-color: transparent !important;
        border: none !important;
        box-shadow: none !important;
    }
    div[data-baseweb="select"] span:not([data-testid="stIconMaterial"]),
    div[data-baseweb="select"] input,
    input,
    textarea {
        color: var(--text-main) !important;
        -webkit-text-fill-color: var(--text-main) !important;
        background-color: transparent !important;
        font-family: 'Chakra Petch', sans-serif !important;
        font-size: 0.98rem !important;
        caret-color: var(--accent-cyan) !important;
    }
    div[data-baseweb="select"] svg {
        fill: var(--accent-cyan) !important;
        color: var(--accent-cyan) !important;
    }
    input::placeholder,
    textarea::placeholder {
        color: #94A3D8 !important;
        -webkit-text-fill-color: #94A3D8 !important;
        opacity: 1 !important;
    }

    /* Etiquetas dentro de multiselect */
    span[data-baseweb="tag"] {
        background-color: var(--accent-pink) !important;
        border: 2px solid #FFFFFF !important;
        border-radius: 0px !important;
    }
    span[data-baseweb="tag"] span:not([data-testid="stIconMaterial"]),
    span[data-baseweb="tag"] svg {
        color: #FFFFFF !important;
        fill: #FFFFFF !important;
        font-family: 'Chakra Petch', sans-serif !important;
        font-size: 0.88rem !important;
        font-weight: 700 !important;
    }

    /* Menús desplegables abiertos (renderizados en portal fuera de .stApp) */
    div[data-baseweb="popover"],
    div[data-baseweb="popover"] > div,
    ul[data-baseweb="menu"],
    ul[role="listbox"],
    div[role="listbox"] {
        background-color: var(--bg-panel) !important;
        border: 2px solid var(--accent-cyan) !important;
        border-radius: 0px !important;
        color: var(--text-main) !important;
    }
    li[role="option"],
    div[role="option"],
    ul[data-baseweb="menu"] li,
    ul[data-baseweb="menu"] li div,
    ul[data-baseweb="menu"] li span {
        background-color: transparent !important;
        color: var(--text-main) !important;
        font-family: 'Chakra Petch', sans-serif !important;
        font-size: 0.96rem !important;
    }
    li[role="option"]:hover,
    li[role="option"][aria-selected="true"],
    div[role="option"]:hover,
    div[role="option"][aria-selected="true"],
    ul[data-baseweb="menu"] li:hover {
        background-color: var(--accent-pink) !important;
        color: #FFFFFF !important;
    }
    li[role="option"]:hover *,
    li[role="option"][aria-selected="true"] *,
    ul[data-baseweb="menu"] li:hover * {
        color: #FFFFFF !important;
    }

    /* Botones + / - de number_input */
    button[data-testid="stNumberInputStepDown"],
    button[data-testid="stNumberInputStepUp"] {
        background-color: var(--bg-btn-sec) !important;
        color: #FFFFFF !important;
        border-radius: 0px !important;
    }
    button[data-testid="stNumberInputStepDown"]:hover,
    button[data-testid="stNumberInputStepUp"]:hover {
        background-color: var(--bg-btn-sec-hover) !important;
    }
    button[data-testid="stNumberInputStepDown"] svg,
    button[data-testid="stNumberInputStepUp"] svg {
        fill: var(--accent-gold) !important;
    }

    /* Módulos expandibles */
    div[data-testid="stExpander"] details,
    details {
        background-color: #0B0F26 !important;
        border: 3px solid var(--accent-cyan) !important;
        border-radius: 0px !important;
        box-shadow: 4px 4px 0px var(--ink-dark) !important;
    }
    div[data-testid="stExpander"] summary,
    details summary {
        display: flex !important;
        align-items: center !important;
        gap: 10px !important;
        background-color: #151C44 !important;
        color: var(--accent-gold) !important;
    }
    div[data-testid="stExpander"] summary:hover,
    details summary:hover {
        background-color: #1F2A61 !important;
        color: var(--accent-gold) !important;
    }
    details summary p,
    details summary span:not([data-testid="stIconMaterial"]) {
        color: var(--accent-gold) !important;
        font-family: 'Chakra Petch', sans-serif !important;
        font-size: 0.96rem !important;
        font-weight: 700 !important;
        letter-spacing: 0.04em !important;
        text-transform: uppercase !important;
        margin: 0 !important;
    }
    details summary svg {
        fill: var(--accent-cyan) !important;
        color: var(--accent-cyan) !important;
    }

    /* Cajas de alerta (success/info/warning/error) */
    div[data-testid="stAlert"],
    div[data-testid="stAlertContainer"] {
        background-color: var(--bg-panel) !important;
        border-radius: 0px !important;
        color: var(--text-main) !important;
    }
    div[data-testid="stAlert"] {
        border: 3px solid var(--accent-gold) !important;
        box-shadow: inset 0 0 0 3px var(--ink-dark), 5px 5px 0px var(--ink-dark) !important;
    }
    div[data-testid="stAlert"] p,
    div[data-testid="stAlert"] li,
    div[data-testid="stAlert"] h1,
    div[data-testid="stAlert"] h2,
    div[data-testid="stAlert"] h3,
    div[data-testid="stAlert"] h4,
    div[data-testid="stAlert"] span:not([data-testid="stIconMaterial"]),
    div[data-testid="stAlert"] code {
        font-family: 'Chakra Petch', sans-serif !important;
        font-size: 0.98rem !important;
        line-height: 1.55 !important;
        color: var(--text-main) !important;
    }
    div[data-testid="stAlert"] strong {
        color: var(--accent-gold) !important;
    }

    /* Tablas st.table y borde exterior de st.dataframe */
    div[data-testid="stDataFrame"],
    div[data-testid="stTable"] {
        background-color: var(--bg-panel) !important;
        border: 2px solid var(--accent-cyan) !important;
        color: var(--text-main) !important;
    }
    div[data-testid="stTable"] th {
        background-color: #1B2354 !important;
        color: var(--accent-gold) !important;
    }
    div[data-testid="stTable"] td {
        color: var(--text-main) !important;
        background-color: var(--bg-panel) !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ==========================================================
# MODO LECTURA RÁPIDA / ALTO CONTRASTE (A+)
# ==========================================================
if st.session_state.get("modo_lectura_aplus", False):
    st.markdown(
        """
        <style>
        .stApp, div[data-testid="stAppViewContainer"] {
            background-image: none !important;
            background-color: #070A18 !important;
        }
        h1, h2, h3, .crt-title, .crt-insert-coin,
        button[data-baseweb="tab"] p,
        div[role="radiogroup"] > label p,
        button[kind="primary"] p,
        button[data-testid="stBaseButton-primary"] p {
            font-family: Arial, Helvetica, sans-serif !important;
            letter-spacing: 0.02em !important;
            text-shadow: none !important;
        }
        div[data-testid="stMarkdownContainer"] p,
        div[data-testid="stMarkdownContainer"] li,
        div[data-testid="stAlert"] p,
        .crt-sub, .crt-cartridge p {
            font-family: Arial, Helvetica, sans-serif !important;
            font-size: 1.06rem !important;
            line-height: 1.6 !important;
        }
        .crt-marquee::after {
            display: none !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

# ==========================================================
# 1. CONFIGURACIÓN SILENCIOSA (Lee claves.py en local)
# ==========================================================
usar_secrets = False
try:
    if "gcp_service_account" in st.secrets:
        usar_secrets = True
except Exception:
    usar_secrets = False

if usar_secrets:
    credenciales = service_account.Credentials.from_service_account_info(
        st.secrets["gcp_service_account"]
    )
    PROJECT_ID = st.secrets["GCP_PROJECT_ID"]
    TWITCH_CLIENT_ID = st.secrets["TWITCH_CLIENT_ID"]
    TWITCH_CLIENT_SECRET = st.secrets["TWITCH_CLIENT_SECRET"]
    GEMINI_API_KEY = st.secrets.get("GEMINI_API_KEY", "")
    bq_client = bigquery.Client(credentials=credenciales, project=PROJECT_ID)
else:
    from claves import (
        PROJECT_ID,
        TWITCH_CLIENT_ID,
        TWITCH_CLIENT_SECRET,
        GEMINI_API_KEY,
    )
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "credenciales_gcp.json"
    bq_client = bigquery.Client(project=PROJECT_ID)

DATASET = "indie_market_radar"
PALETA_ARCADE = ["#FF2A6D", "#05D9E8", "#FFD700", "#4ADE80", "#C084FC", "#FF8A00", "#2DD4BF", "#F5F7FF"]


# ==========================================================
# 2. SINCRONIZACIÓN AUTOMÁTICA EN SEGUNDO PLANO (STEAM + TWITCH)
# ==========================================================
def ejecutar_actualizacion_automatica():
    """Actualiza jugadores de Steam y espectadores de Twitch cada 30 min sin bloquear la web."""
    tabla_pulso = f"{PROJECT_ID}.{DATASET}.pulso_tiempo_real"
    sql_check = f"""
    SELECT TIMESTAMP_DIFF(CURRENT_TIMESTAMP(), MAX(fecha_hora), MINUTE) AS minutos_desde_ultima
    FROM `{tabla_pulso}`
    """
    res = list(bq_client.query(sql_check).result())
    minutos = res[0].minutos_desde_ultima if res else None

    if minutos is not None and minutos < 30:
        return

    sql_lote = f"""
    SELECT c.app_id, c.nombre
    FROM `{PROJECT_ID}.{DATASET}.catalogo_juegos` c
    LEFT JOIN (
        SELECT app_id, MAX(fecha_hora) AS ultima_toma
        FROM `{tabla_pulso}`
        GROUP BY app_id
    ) p ON c.app_id = p.app_id
    WHERE c.nombre IS NOT NULL
    ORDER BY p.ultima_toma ASC NULLS FIRST, c.total_resenas DESC
    LIMIT 200
    """
    juegos_lote = list(bq_client.query(sql_lote).result())
    if not juegos_lote:
        return

    sess = requests.Session()
    sess.headers.update({"User-Agent": "Mozilla/5.0", "Accept": "application/json"})

    tok = sess.post(
        "https://id.twitch.tv/oauth2/token",
        params={
            "client_id": TWITCH_CLIENT_ID,
            "client_secret": TWITCH_CLIENT_SECRET,
            "grant_type": "client_credentials",
        },
        timeout=15,
    ).json().get("access_token")

    h_tw = {"Client-ID": TWITCH_CLIENT_ID, "Authorization": f"Bearer {tok}"} if tok else {}
    mapa_tw = {}
    if tok:
        nombres_lote = [r.nombre for r in juegos_lote]
        for i in range(0, len(nombres_lote), 100):
            try:
                r_g = sess.get(
                    "https://api.twitch.tv/helix/games",
                    headers=h_tw,
                    params={"name": nombres_lote[i : i + 100]},
                    timeout=15,
                )
                if r_g.status_code == 200:
                    for g in r_g.json().get("data", []):
                        mapa_tw[g["name"].strip().lower()] = g["id"]
            except Exception:
                pass

    ahora_iso = datetime.now(timezone.utc).isoformat()
    nuevas_filas = []

    for row in juegos_lote:
        aid = int(row.app_id)
        nom = row.nombre

        jug = 0
        try:
            rs = sess.get(
                f"https://api.steampowered.com/ISteamUserStats/GetNumberOfCurrentPlayers/v1/?appid={aid}",
                timeout=8,
            )
            if rs.status_code == 200 and rs.text.strip():
                jug = int(rs.json().get("response", {}).get("player_count", 0))
        except Exception:
            jug = 0

        esp, can = 0, 0
        gid = mapa_tw.get(nom.strip().lower())
        if gid and tok:
            try:
                rt = sess.get(
                    "https://api.twitch.tv/helix/streams",
                    headers=h_tw,
                    params={"game_id": gid, "first": 100},
                    timeout=8,
                )
                if rt.status_code == 200:
                    st_list = rt.json().get("data", [])
                    esp = sum(int(s.get("viewer_count", 0)) for s in st_list)
                    can = len(st_list)
            except Exception:
                pass

        nuevas_filas.append({
            "app_id": aid,
            "nombre_juego": nom,
            "jugadores_steam": jug,
            "espectadores_twitch": esp,
            "canales_emitiendo_twitch": can,
            "fecha_hora": ahora_iso,
        })
        time.sleep(0.08)

    if nuevas_filas:
        t_ref = bq_client.get_table(tabla_pulso)
        job_cfg = bigquery.LoadJobConfig(schema=t_ref.schema, write_disposition="WRITE_APPEND")
        bq_client.load_table_from_json(nuevas_filas, tabla_pulso, job_config=job_cfg).result()


@st.cache_resource
def iniciar_motor_automatico():
    def worker():
        while True:
            try:
                ejecutar_actualizacion_automatica()
            except Exception:
                pass
            time.sleep(900)

    hilo = threading.Thread(target=worker, daemon=True)
    hilo.start()
    return True


iniciar_motor_automatico()


# ==========================================================
# 3. LECTURA DE DATOS Y TOKEN TWITCH EN CACHÉ
# ==========================================================
@st.cache_data(ttl=3600)
def obtener_token_twitch(client_id, client_secret):
    try:
        resp = requests.post(
            "https://id.twitch.tv/oauth2/token",
            params={
                "client_id": client_id,
                "client_secret": client_secret,
                "grant_type": "client_credentials",
            },
            timeout=10,
        )
        if resp.status_code == 200:
            return resp.json().get("access_token", "")
    except Exception:
        pass
    return ""


@st.cache_data(ttl=300)
def cargar_catalogo():
    sql = f"""
    SELECT
      app_id,
      nombre,
      precio_eur,
      descuento_pct,
      es_indie,
      tags,
      total_resenas,
      porcentaje_positivas,
      ultima_actualizacion
    FROM `{PROJECT_ID}.{DATASET}.catalogo_juegos`
    """
    return bq_client.query(sql).to_dataframe()


@st.cache_data(ttl=300)
def cargar_pulso_vivo():
    sql = f"""
    SELECT * EXCEPT(fila)
    FROM (
      SELECT
        *,
        ROW_NUMBER() OVER (PARTITION BY app_id ORDER BY fecha_hora DESC) AS fila
      FROM `{PROJECT_ID}.{DATASET}.pulso_tiempo_real`
    )
    WHERE fila = 1
    ORDER BY jugadores_steam DESC
    """
    return bq_client.query(sql).to_dataframe()


@st.cache_data(ttl=300)
def cargar_historico_pulso(dias=14):
    sql = f"""
    SELECT
      app_id,
      ANY_VALUE(nombre_juego) AS nombre_juego,
      TIMESTAMP_SECONDS(DIV(UNIX_SECONDS(fecha_hora), 900) * 900) AS franja_horaria,
      ROUND(AVG(jugadores_steam)) AS jugadores_steam,
      ROUND(AVG(espectadores_twitch)) AS espectadores_twitch,
      ROUND(AVG(canales_emitiendo_twitch)) AS canales_twitch
    FROM `{PROJECT_ID}.{DATASET}.pulso_tiempo_real`
    WHERE fecha_hora >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL {int(dias)} DAY)
    GROUP BY app_id, franja_horaria
    ORDER BY franja_horaria ASC
    """
    return bq_client.query(sql).to_dataframe()


@st.cache_data(ttl=300)
def cargar_calendario():
    sql = f"""
    SELECT * EXCEPT(fila)
    FROM (
      SELECT
        *,
        ROW_NUMBER() OVER (PARTITION BY app_id ORDER BY fecha_captura DESC) AS fila
      FROM `{PROJECT_ID}.{DATASET}.calendario_proximos`
    )
    WHERE fila = 1
    """
    return bq_client.query(sql).to_dataframe()


# ==========================================================
# 4. CONSULTA EN TIEMPO REAL Y ESTIMADORES COMERCIALES
# ==========================================================
TRADUCCION_RESENAS = {
    "Overwhelmingly Positive": "Extremadamente positivas",
    "Very Positive": "Muy positivas",
    "Positive": "Positivas",
    "Mostly Positive": "Mayormente positivas",
    "Mixed": "Variadas",
    "Mostly Negative": "Mayormente negativas",
    "Negative": "Negativas",
    "Very Negative": "Muy negativas",
    "Overwhelmingly Negative": "Extremadamente negativas",
}


def clasificar_veredicto(pct, total):
    if total == 0:
        return "Sin reseñas suficientes"
    if total >= 500 and pct >= 95:
        return "Extremadamente positivas"
    if pct >= 80:
        return "Muy positivas"
    if pct >= 70:
        return "Mayormente positivas"
    if pct >= 40:
        return "Variadas"
    return "Mayormente negativas"


def formatear_compacto(valor):
    if valor >= 1_000_000:
        return f"{valor / 1_000_000:.2f}M"
    if valor >= 1_000:
        return f"{valor / 1_000:.1f}k"
    return f"{int(round(valor)):,}"


def satisfaccion_ponderada(df_grupo):
    """Calcula la media ponderada por volumen de reseñas ignorando ceros/nulos sin datos."""
    if df_grupo is None or df_grupo.empty:
        return 0.0
    vals = pd.to_numeric(df_grupo["porcentaje_positivas"], errors="coerce")
    res = pd.to_numeric(df_grupo.get("total_resenas", 1), errors="coerce").fillna(1.0)

    mask = vals.notnull() & (vals > 0)
    if not mask.any():
        return 0.0

    vals_ok = vals[mask].astype(float)
    if vals_ok.max() <= 1.0:
        vals_ok = vals_ok * 100.0

    pesos = np.log1p(np.maximum(0.0, res[mask].astype(float))) + 1.0
    return float(np.average(vals_ok, weights=pesos))


def estimar_rendimiento_comercial(total_resenas, precio_base, multiplicador_base=30.0):
    """Estima copias vendidas e ingresos netos del estudio aplicando horquilla de reseñas."""
    if precio_base <= 0:
        return {
            "copias_texto": "Modelo F2P",
            "ingresos_texto": "Monetización F2P",
            "copias_min": 0,
            "copias_max": 0,
            "ingresos_min": 0.0,
            "ingresos_max": 0.0,
        }
    if total_resenas <= 0:
        return {
            "copias_texto": "Sin reseñas",
            "ingresos_texto": "Sin datos",
            "copias_min": 0,
            "copias_max": 0,
            "ingresos_min": 0.0,
            "ingresos_max": 0.0,
        }

    mult_min = max(10.0, multiplicador_base * 0.67)
    mult_max = max(mult_min + 5.0, multiplicador_base * 1.33)
    copias_min = int(total_resenas * mult_min)
    copias_max = int(total_resenas * mult_max)
    ingresos_min = round(copias_min * precio_base * 0.56, 2)
    ingresos_max = round(copias_max * precio_base * 0.56, 2)

    return {
        "copias_texto": f"{formatear_compacto(copias_min)} – {formatear_compacto(copias_max)}",
        "ingresos_texto": f"{formatear_compacto(ingresos_min)} € – {formatear_compacto(ingresos_max)} €",
        "copias_min": copias_min,
        "copias_max": copias_max,
        "ingresos_min": ingresos_min,
        "ingresos_max": ingresos_max,
    }


def consultar_juego_en_vivo(termino_busqueda, mapa_nombres_bq=None, multiplicador_base=30.0):
    termino = termino_busqueda.strip()
    if not termino:
        return None

    if "cache_vivos_ok" not in st.session_state:
        st.session_state["cache_vivos_ok"] = {}

    clave_cache = f"{termino.lower()}_{multiplicador_base}"
    ahora_ts = time.time()
    if clave_cache in st.session_state["cache_vivos_ok"]:
        ts_guardado, datos_guardados = st.session_state["cache_vivos_ok"][clave_cache]
        if ahora_ts - ts_guardado < 180:
            return datos_guardados

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "application/json, text/html;q=0.9",
        "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
    }
    cookies_edad = {
        "birthtime": "283993201",
        "wants_mature_content": "1",
        "lastagecheckage": "1-0-1979",
    }

    app_id = None
    if termino.isdigit():
        app_id = int(termino)
    elif mapa_nombres_bq and termino.lower() in mapa_nombres_bq:
        app_id = int(mapa_nombres_bq[termino.lower()])
    else:
        for idioma_busq in ("english", "spanish"):
            try:
                resp_search = requests.get(
                    "https://store.steampowered.com/api/storesearch/",
                    params={"term": termino, "l": idioma_busq, "cc": "ES"},
                    headers=headers,
                    cookies=cookies_edad,
                    timeout=10,
                )
                resp_search.raise_for_status()
                items = resp_search.json().get("items", [])
            except Exception:
                items = []

            apps = [it for it in items if it.get("type") == "app" and it.get("id")]
            if apps:
                palabras_excluir = ("soundtrack", "demo", "playtest", "artbook", "prologue")
                quiere_extra = any(p in termino.lower() for p in palabras_excluir)
                apps_base = (
                    apps
                    if quiere_extra
                    else [
                        it
                        for it in apps
                        if not any(p in it.get("name", "").lower() for p in palabras_excluir)
                    ]
                )
                candidatos = apps_base if apps_base else apps
                exactos = [
                    it for it in candidatos if it.get("name", "").strip().lower() == termino.lower()
                ]
                elegido = exactos[0] if exactos else candidatos[0]
                app_id = int(elegido["id"])
                break

    if not app_id:
        return None

    try:
        resp_det = requests.get(
            f"https://store.steampowered.com/api/appdetails?appids={app_id}&cc=es&l=spanish",
            headers=headers,
            cookies=cookies_edad,
            timeout=10,
        )
        bloque = resp_det.json().get(str(app_id), {})
    except Exception:
        return None

    if not bloque.get("success"):
        return None

    info = bloque["data"]
    nombre = info.get("name", f"App {app_id}")
    descripcion = info.get("short_description", "")
    desarrolladores = info.get("developers", [])
    publishers = info.get("publishers", [])
    fecha_lanzamiento = (info.get("release_date") or {}).get("date", "N/D")

    plataformas_dict = info.get("platforms") or {}
    plataformas = [
        p
        for p, activo in [
            ("Windows", plataformas_dict.get("windows")),
            ("Mac", plataformas_dict.get("mac")),
            ("Linux", plataformas_dict.get("linux")),
        ]
        if activo
    ]

    es_gratis = bool(info.get("is_free", False))
    po = info.get("price_overview") or {}
    precio_final = 0.0 if es_gratis else po.get("final", 0) / 100.0
    precio_inicial = 0.0 if es_gratis else (po.get("initial", 0) / 100.0 or precio_final)
    descuento_pct = int(po.get("discount_percent", 0))

    generos = [g["description"] for g in info.get("genres", [])]
    categorias = [c["description"] for c in info.get("categories", [])[:6]]
    metacritic = (info.get("metacritic") or {}).get("score")
    logros = (info.get("achievements") or {}).get("total", 0)
    num_dlcs = len(info.get("dlc") or [])

    jugadores = 0
    try:
        resp_jug = requests.get(
            f"https://api.steampowered.com/ISteamUserStats/GetNumberOfCurrentPlayers/v1/?appid={app_id}",
            headers=headers,
            timeout=10,
        )
        if resp_jug.status_code == 200 and resp_jug.text.strip():
            jugadores = int(resp_jug.json().get("response", {}).get("player_count", 0))
    except Exception:
        jugadores = 0

    total_rev, pos_rev, neg_rev, pct_pos, veredicto_rev = 0, 0, 0, 0.0, "Sin reseñas suficientes"
    try:
        resp_rev = requests.get(
            f"https://store.steampowered.com/appreviews/{app_id}",
            params={
                "json": "1",
                "filter": "recent",
                "review_type": "all",
                "language": "all",
                "purchase_type": "all",
                "num_per_page": "1",
            },
            headers=headers,
            cookies=cookies_edad,
            timeout=10,
        )
        if resp_rev.status_code == 200 and resp_rev.text.strip():
            rev_res = resp_rev.json().get("query_summary", {})
            total_rev = int(rev_res.get("total_reviews", 0))
            pos_rev = int(rev_res.get("total_positive", 0))
            neg_rev = int(rev_res.get("total_negative", 0))
            pct_pos = round((pos_rev / total_rev) * 100, 1) if total_rev > 0 else 0.0
            desc_en = rev_res.get("review_score_desc", "")
            veredicto_rev = TRADUCCION_RESENAS.get(desc_en, clasificar_veredicto(pct_pos, total_rev))
    except Exception:
        pass

    if total_rev == 0 or pct_pos == 0.0:
        try:
            resp_html = requests.get(
                f"https://store.steampowered.com/app/{app_id}/",
                params={"l": "english"},
                headers=headers,
                cookies=cookies_edad,
                timeout=10,
            )
            if resp_html.status_code == 200:
                m_rev = re.search(
                    r"(\d+)%\s+of\s+the\s+([\d,]+)\s+user\s+reviews",
                    resp_html.text,
                    re.IGNORECASE,
                )
                if m_rev:
                    pct_pos = float(m_rev.group(1))
                    total_rev = int(m_rev.group(2).replace(",", ""))
                    pos_rev = int(round(total_rev * (pct_pos / 100.0)))
                    neg_rev = max(0, total_rev - pos_rev)
                    veredicto_rev = clasificar_veredicto(pct_pos, total_rev)
        except Exception:
            pass

    if total_rev == 0:
        rec_total = int((info.get("recommendations") or {}).get("total", 0))
        if rec_total > 0:
            total_rev = rec_total
            veredicto_rev = "Recomendaciones en Steam"

    espectadores, canales = 0, 0
    idiomas_top_str = "Sin directos activos"
    idioma_lider = "N/D"
    top_streams = []
    try:
        tok = obtener_token_twitch(TWITCH_CLIENT_ID, TWITCH_CLIENT_SECRET)
        if tok:
            h_tw = {"Client-ID": TWITCH_CLIENT_ID, "Authorization": f"Bearer {tok}"}
            g_data = requests.get(
                "https://api.twitch.tv/helix/games",
                headers=h_tw,
                params={"name": nombre},
                timeout=10,
            ).json().get("data", [])
            if g_data:
                s_data = requests.get(
                    "https://api.twitch.tv/helix/streams",
                    headers=h_tw,
                    params={"game_id": g_data[0]["id"], "first": 100},
                    timeout=10,
                ).json().get("data", [])
                espectadores = sum(int(s.get("viewer_count", 0)) for s in s_data)
                canales = len(s_data)
                if s_data:
                    viewers_por_idioma = Counter()
                    for s in s_data:
                        lang = (s.get("language") or "").upper()
                        if lang:
                            viewers_por_idioma[lang] += int(s.get("viewer_count", 0))
                    if viewers_por_idioma and espectadores > 0:
                        top_3 = viewers_por_idioma.most_common(3)
                        idioma_lider = top_3[0][0]
                        idiomas_top_str = " · ".join(
                            f"{lg} ({round((vw / espectadores) * 100)}%)" for lg, vw in top_3
                        )
                    for s in s_data[:15]:
                        login_tw = (s.get("user_login") or s.get("user_name") or "").strip().lower()
                        top_streams.append({
                            "Juego": nombre,
                            "Streamer": s.get("user_name", "N/D"),
                            "Espectadores": int(s.get("viewer_count", 0)),
                            "Idioma": s.get("language", "").upper(),
                            "Título del directo": s.get("title", ""),
                            "Canal": f"https://twitch.tv/{login_tw}" if login_tw else "",
                        })
    except Exception:
        pass

    ratio_tw = round(espectadores / jugadores, 2) if jugadores > 0 else 0.0
    estimacion = estimar_rendimiento_comercial(
        total_rev,
        precio_inicial if precio_inicial > 0 else precio_final,
        multiplicador_base=multiplicador_base,
    )

    resultado = {
        "app_id": app_id,
        "nombre": nombre,
        "descripcion": descripcion,
        "desarrolladores": desarrolladores,
        "publishers": publishers,
        "fecha_lanzamiento": fecha_lanzamiento,
        "plataformas": plataformas,
        "precio_eur": precio_final,
        "precio_inicial": precio_inicial,
        "descuento_pct": descuento_pct,
        "generos": generos,
        "categorias": categorias,
        "metacritic": metacritic,
        "logros": logros,
        "num_dlcs": num_dlcs,
        "jugadores_steam": jugadores,
        "total_resenas": total_rev,
        "positivas_resenas": pos_rev,
        "negativas_resenas": neg_rev,
        "porcentaje_positivas": pct_pos,
        "veredicto_resenas": veredicto_rev,
        "espectadores_twitch": espectadores,
        "canales_twitch": canales,
        "idiomas_top_str": idiomas_top_str,
        "idioma_lider": idioma_lider,
        "ratio_tw_steam": ratio_tw,
        "top_streams": top_streams,
        "estimacion": estimacion,
        "imagen": info.get("header_image"),
        "url_steam": f"https://store.steampowered.com/app/{app_id}",
    }

    if total_rev > 0 or jugadores > 0:
        st.session_state["cache_vivos_ok"][clave_cache] = (ahora_ts, resultado)

    return resultado


def estilar_grafico(fig):
    """Estila cada gráfico como un monitor CRT de 16 bits con texto siempre legible."""
    font_fam = "Arial, sans-serif" if st.session_state.get("modo_lectura_aplus", False) else "Chakra Petch, sans-serif"
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#080B1A",
        plot_bgcolor="#050714",
        font=dict(family=font_fam, color="#F5F7FF", size=13),
        title_font=dict(family=font_fam, color="#FFD700", size=15),
        hoverlabel=dict(bgcolor="#080B1A", font_size=13, font_color="#F5F7FF", bordercolor="#05D9E8"),
        margin=dict(l=16, r=16, t=42, b=16),
        xaxis=dict(
            gridcolor="#1B2354",
            linecolor="#05D9E8",
            zerolinecolor="#2E3B82",
            tickfont=dict(color="#F5F7FF", size=12),
            title=dict(font=dict(color="#C7D2FE", size=13)),
        ),
        yaxis=dict(
            gridcolor="#1B2354",
            linecolor="#05D9E8",
            zerolinecolor="#2E3B82",
            tickfont=dict(color="#F5F7FF", size=12),
            title=dict(font=dict(color="#C7D2FE", size=13)),
        ),
        coloraxis_colorbar=dict(
            tickfont=dict(color="#F5F7FF"),
            title=dict(font=dict(color="#C7D2FE")),
        ),
        legend=dict(
            bgcolor="rgba(8,11,26,0.92)",
            bordercolor="#05D9E8",
            borderwidth=1,
            font=dict(color="#F5F7FF", size=12),
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
        ),
    )
    return fig


# ==========================================================
# 4B. UTILIDADES DE VALOR B2B (INFORME HTML + SCORE + COPILOTO IA)
# ==========================================================
def calcular_score_nicho_arcade(valoracion_pct, num_juegos, audiencia_twitch=0):
    """Score 0-100 combinando aceptación ponderada, baja saturación y señal Twitch."""
    val_norm = min(100.0, max(0.0, float(valoracion_pct)))
    sat_norm = min(100.0, max(0.0, (float(num_juegos) / 120.0) * 100.0))
    tw_norm = min(100.0, max(0.0, (float(audiencia_twitch) / 15000.0) * 100.0))
    if audiencia_twitch > 0:
        score = (val_norm * 0.45) + ((100.0 - sat_norm) * 0.30) + (tw_norm * 0.25)
    else:
        score = (val_norm * 0.60) + ((100.0 - sat_norm) * 0.40)
    return round(score, 1)


def generar_diagnostico_arcade_ia(modulo, resumen_datos, fallback_texto=""):
    """Consulta Gemini/Groq usando la misma lógica de claves que el Simulador B2B."""
    clave_limpia = (GEMINI_API_KEY or "").strip()
    prompt = f"""
    Eres un analista senior de publicación indie B2B para IndiePulse Arcade.
    Módulo: {modulo}
    Datos reales filtrados en pantalla:
    {resumen_datos}

    Da 3 recomendaciones directas y accionables en español (máximo 110 palabras en total):
    1. Precio o posicionamiento competitivo.
    2. Ventana / saturación de mercado.
    3. Acción táctica en Steam / Twitch.
    """
    if clave_limpia.startswith("gsk_"):
        try:
            r_groq = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {clave_limpia}"},
                json={
                    "model": "llama-3.3-70b-versatile",
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.4,
                },
                timeout=20,
            )
            if r_groq.status_code == 200:
                return r_groq.json()["choices"][0]["message"]["content"]
        except Exception:
            pass
    elif clave_limpia:
        try:
            client_ai = genai.Client(api_key=clave_limpia)
            respuesta = client_ai.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
            )
            return respuesta.text
        except Exception:
            pass
    return fallback_texto or "Activa o revisa tu `GEMINI_API_KEY` en Secrets para obtener el diagnóstico IA en tiempo real."


def construir_informe_html_arcade(titulo_proyecto, kpis_dict, recomendaciones_txt, tabla_df=None):
    """Genera un informe HTML con estética Arcade oscura y versión limpia al imprimir (Ctrl+P -> PDF)."""
    fecha_str = datetime.now().strftime("%d/%m/%Y %H:%M")
    kpis_html = "".join(
        f'<div class="kpi"><div class="lbl">{html.escape(str(k))}</div><div class="val">{html.escape(str(v))}</div></div>'
        for k, v in kpis_dict.items()
    )
    rec_html = html.escape(recomendaciones_txt).replace("\n", "<br>")
    tabla_html = (
        tabla_df.to_html(index=False, border=0, classes="data-table")
        if tabla_df is not None and not tabla_df.empty
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>IndiePulse Arcade - {html.escape(titulo_proyecto)}</title>
<style>
  body {{ font-family: Arial, sans-serif; background: #0D1026; color: #F5F7FF; margin: 0; padding: 34px; }}
  .header {{ border-bottom: 4px solid #05D9E8; padding-bottom: 14px; margin-bottom: 24px; }}
  .brand {{ color: #FFD700; font-weight: bold; letter-spacing: 1px; font-size: 13px; }}
  h1 {{ margin: 6px 0 4px 0; font-size: 28px; color: #FFFFFF; }}
  .meta {{ color: #C7D2FE; font-size: 13px; }}
  .grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin: 20px 0; }}
  .kpi {{ background: #080B1A; border: 2px solid #05D9E8; padding: 14px; }}
  .lbl {{ color: #C7D2FE; font-size: 11px; text-transform: uppercase; font-weight: bold; }}
  .val {{ font-size: 21px; font-weight: bold; margin-top: 6px; color: #FFD700; }}
  .box {{ background: #080B1A; border-left: 5px solid #FF2A6D; padding: 16px; line-height: 1.55; color: #F5F7FF; }}
  table.data-table {{ width: 100%; border-collapse: collapse; margin-top: 18px; font-size: 13px; }}
  table.data-table th {{ background: #1B2354; color: #FFD700; text-align: left; padding: 10px; }}
  table.data-table td {{ border-bottom: 1px solid #2C3575; padding: 9px 10px; color: #F5F7FF; }}
  @media print {{
    body {{ background: #FFFFFF; color: #111827; padding: 18px; }}
    .kpi, .box {{ background: #F9FAFB; border-color: #CBD5E1; color: #111827; }}
    .val, .brand {{ color: #0F172A; }}
    table.data-table th {{ background: #E2E8F0; color: #0F172A; }}
    table.data-table td {{ color: #111827; }}
  }}
</style>
</head>
<body>
  <div class="header">
    <div class="brand">INDIEPULSE ARCADE // INFORME DE LANZAMIENTO B2B</div>
    <h1>{html.escape(titulo_proyecto)}</h1>
    <div class="meta">Generado el {fecha_str} · https://indiepulse-arcade-bc7vkf5xnz9w98hpaagj5d.streamlit.app/</div>
  </div>
  <div class="grid">{kpis_html}</div>
  <h3>Diagnóstico estratégico IA</h3>
  <div class="box">{rec_html}</div>
  {f"<h3>Referentes / Datos de apoyo</h3>{tabla_html}" if tabla_html else ""}
</body>
</html>"""


df_cat = cargar_catalogo()
df_pulso = cargar_pulso_vivo()
df_cal = cargar_calendario()
todas_etiquetas_global = sorted({tag for tags in df_cat["tags"].dropna() for tag in tags})
df_cat_unicos = df_cat.drop_duplicates(subset=["app_id"])
mapa_respaldo_cat = df_cat_unicos.set_index("app_id")[["total_resenas", "porcentaje_positivas"]].to_dict("index")
mapa_nombre_a_appid = {
    str(row["nombre"]).strip().lower(): int(row["app_id"])
    for _, row in df_cat_unicos.iterrows()
    if pd.notnull(row["nombre"])
}

# Cruce de pulso en vivo por app_id para enriquecer el catálogo y los nichos
df_pulso_resumen = (
    df_pulso[["app_id", "jugadores_steam", "espectadores_twitch", "canales_emitiendo_twitch"]]
    .drop_duplicates(subset=["app_id"])
    if not df_pulso.empty
    else pd.DataFrame(columns=["app_id", "jugadores_steam", "espectadores_twitch", "canales_emitiendo_twitch"])
)

# ==========================================================
# 5. MARQUESINA CRT Y BOTONERA ARCADE DE 16 BITS
# ==========================================================
ultima_pulso = pd.to_datetime(df_pulso["fecha_hora"]).max() if not df_pulso.empty else None
sync_txt = ultima_pulso.strftime("%d/%m %H:%M UTC") if pd.notnull(ultima_pulso) else "BOOTING"

st.markdown(
    f"""
    <div class="crt-marquee">
        <div class="crt-status-bar">
            <span><span class="pixel-coin"></span>1UP // STEAM + TWITCH + BIGQUERY</span>
            <span>ROM: {df_cat['app_id'].nunique():,} · LIVE: {df_pulso['app_id'].nunique():,} · SYNC: {sync_txt}</span>
        </div>
        <div class="crt-title-row">
            <div class="crt-title">INDIEPULSE ARCADE</div>
            <div class="crt-insert-coin">STAGE 2026</div>
        </div>
        <p class="crt-sub">Consola B2B de 16 bits para estudios independientes: benchmarks en vivo, elasticidad de precios, calendario de lanzamientos y radar de directos.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

nav_col, aplus_col, sync_col = st.columns([4.6, 0.9, 0.9])
with nav_col:
    seccion = st.radio(
        "Módulo",
        MODULOS_NAV,
        horizontal=True,
        label_visibility="collapsed",
        key="nav_modulo",
    )
with aplus_col:
    st.toggle("A+", key="modo_lectura_aplus", help="Modo lectura limpia sin scanlines ni fuentes pixel")
with sync_col:
    if st.button("↻ RESET", use_container_width=True):
        st.cache_data.clear()
        st.session_state.pop("cache_vivos_ok", None)
        st.rerun()

resumen_global_nichos = (
    df_cat.explode("tags")
    .rename(columns={"tags": "etiqueta"})
    .groupby("etiqueta", as_index=False)
    .agg(
        juegos_publicados=("app_id", "nunique"),
        valoracion_media=("porcentaje_positivas", "mean"),
        precio_medio=("precio_eur", "mean"),
        resenas_medias=("total_resenas", "mean"),
    )
)

pagos_global = df_cat[df_cat["precio_eur"] > 0]["precio_eur"]

# ==========================================================
# MÓDULO 01: VALIDAR IDEA Y COMPETIDOR
# ==========================================================
if seccion == "1P // BENCHMARK":
    st.subheader("STAGE 01 // Validar Idea y Competidor")

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Catálogo analizado", f"{df_cat['app_id'].nunique():,}")
    k2.metric("Precio mediano (pago)", f"{pagos_global.median():.2f} €")
    k3.metric("Precio medio (pago)", f"{pagos_global.mean():.2f} €")
    k4.metric("Satisfacción media", f"{df_cat[df_cat['total_resenas'] > 0]['porcentaje_positivas'].mean():.1f} %")

    st.write("")
    tab_comp, tab_sim = st.tabs([
        "VS Mode: Comparador en Vivo",
        "Quest Mode: Simulador B2B",
    ])

    with tab_comp:
        catalogo_nombres = sorted(df_cat["nombre"].dropna().unique().tolist())
        defaults_comp = [j for j in ["Balatro", "Hades"] if j in catalogo_nombres]
        if not defaults_comp and catalogo_nombres:
            defaults_comp = catalogo_nombres[:1]

        juego_salto = st.session_state.pop("saltar_a_juego", None)
        if juego_salto and juego_salto in catalogo_nombres:
            st.session_state["comp_sel_catalogo"] = [juego_salto]
            st.session_state["comp_juego_extra"] = ""
        elif juego_salto:
            st.session_state["comp_sel_catalogo"] = []
            st.session_state["comp_juego_extra"] = juego_salto

        c_sel, c_ext, c_mult = st.columns([2, 1.1, 0.9])
        seleccion_catalogo = c_sel.multiselect(
            "Referentes del catálogo (máx. 3 en total):",
            options=catalogo_nombres,
            default=st.session_state.get("comp_sel_catalogo", defaults_comp),
            max_selections=3,
            placeholder="Escribe para buscar...",
            key="comp_sel_catalogo",
        )
        juego_extra = c_ext.text_input(
            "Juego externo o AppID:",
            value=st.session_state.get("comp_juego_extra", ""),
            placeholder="Ej. Hollow Knight o 413150",
            key="comp_juego_extra",
        )
        escenario_mult = c_mult.selectbox(
            "Escenario copias/reseña:",
            options=[20.0, 30.0, 40.0],
            index=1,
            format_func=lambda m: f"Base {int(m)}x ({int(m*0.67)}–{int(m*1.33)}x)",
        )

        lista_objetivos = list(seleccion_catalogo)
        if juego_extra.strip() and juego_extra.strip() not in lista_objetivos:
            lista_objetivos.append(juego_extra.strip())
        lista_objetivos = lista_objetivos[:3]

        resultados_vivos = []
        if lista_objetivos:
            with st.spinner("LOADING DATA FROM STEAM & TWITCH..."):
                for termino in lista_objetivos:
                    info_j = consultar_juego_en_vivo(termino, mapa_nombre_a_appid, multiplicador_base=escenario_mult)
                    if info_j:
                        if info_j["porcentaje_positivas"] == 0.0 and info_j["app_id"] in mapa_respaldo_cat:
                            resp_bq = mapa_respaldo_cat[info_j["app_id"]]
                            if float(resp_bq["porcentaje_positivas"]) > 0:
                                info_j["porcentaje_positivas"] = round(float(resp_bq["porcentaje_positivas"]), 1)
                            if info_j["total_resenas"] == 0 and int(resp_bq["total_resenas"]) > 0:
                                info_j["total_resenas"] = int(resp_bq["total_resenas"])
                                info_j["estimacion"] = estimar_rendimiento_comercial(
                                    info_j["total_resenas"],
                                    info_j["precio_inicial"] if info_j["precio_inicial"] > 0 else info_j["precio_eur"],
                                    multiplicador_base=escenario_mult,
                                )
                        resultados_vivos.append(info_j)
                    else:
                        st.warning(f"GAME OVER: No se encontró '{termino}' en Steam. Prueba con su nombre exacto o su AppID.")

        if len(resultados_vivos) == 1:
            d = resultados_vivos[0]
            est = d["estimacion"]
            col_ficha, col_metricas = st.columns([1.15, 1], gap="large")

            with col_ficha:
                if d["imagen"]:
                    st.image(d["imagen"], use_container_width=True)

                pills_html = "".join(f'<span class="pixel-badge pixel-badge-gold">{html.escape(g)}</span>' for g in d["generos"])
                pills_html += "".join(f'<span class="pixel-badge">{html.escape(c)}</span>' for c in d["categorias"][:3])
                if d["metacritic"]:
                    pills_html += f'<span class="pixel-badge">MC {d["metacritic"]}/100</span>'
                pills_html += f'<span class="pixel-badge">TW: {html.escape(d["idiomas_top_str"])}</span>'

                devs = html.escape(", ".join(d["desarrolladores"]) or "N/D")
                pubs = html.escape(", ".join(d["publishers"]) or "N/D")
                plats = html.escape(" · ".join(d["plataformas"]) or "N/D")
                desc_safe = html.escape(d["descripcion"])

                st.markdown(
                    f"""
                    <div class="crt-cartridge">
                        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
                            <div style="font-family:'Press Start 2P', monospace; font-size:0.9rem; line-height:1.4; color:#FFD700;">{html.escape(d['nombre'])} <span style="font-family:'Chakra Petch', sans-serif; font-size:0.85rem; color:#C7D2FE;">#{d['app_id']}</span></div>
                            <a href="{d['url_steam']}" target="_blank" style="color:#4ADE80; text-decoration:none; font-family:'Press Start 2P', monospace; font-size:0.62rem;">[STEAM ↗]</a>
                        </div>
                        <p style="margin:10px 0 12px 0;">{desc_safe}</p>
                        <div>{pills_html}</div>
                        <div class="crt-specs">
                            <div><span class="crt-k">Desarrollador</span>{devs}</div>
                            <div><span class="crt-k">Publisher</span>{pubs}</div>
                            <div><span class="crt-k">Lanzamiento</span>{html.escape(d['fecha_lanzamiento'])}</div>
                            <div><span class="crt-k">Plataformas y Extras</span>{plats} · {d['logros']} logros · {d['num_dlcs']} DLCs</div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            with col_metricas:
                m1, m2 = st.columns(2)
                m1.metric("Jugadores Steam AHORA", f"{d['jugadores_steam']:,}")
                m2.metric("Espectadores Twitch AHORA", f"{d['espectadores_twitch']:,}", f"{d['canales_twitch']} canales activos")

                m3, m4 = st.columns(2)
                precio_txt = "Gratis (F2P)" if d["precio_eur"] == 0 else f"{d['precio_eur']:.2f} €"
                delta_precio = f"-{d['descuento_pct']}% (base {d['precio_inicial']:.2f} €)" if d["descuento_pct"] > 0 else "Precio estándar"
                m3.metric("Precio en Steam", precio_txt, delta_precio if d["precio_eur"] > 0 else None)
                m4.metric("Ratio Twitch / Steam", f"{d['ratio_tw_steam']}x", f"Idioma líder: {d['idioma_lider']}")

                m5, m6 = st.columns(2)
                m5.metric("Valoración Steam", f"{d['porcentaje_positivas']} %", d["veredicto_resenas"])
                m6.metric("Reseñas totales", f"{d['total_resenas']:,}", f"👍 {d['positivas_resenas']:,} · 👎 {d['negativas_resenas']:,}")

                m7, m8 = st.columns(2)
                m7.metric("Copias vendidas (est.)", est["copias_texto"], f"Escenario base {int(escenario_mult)}x")
                m8.metric("Ingresos netos (est.)", est["ingresos_texto"], "Tras ~30% Steam y rebajas")

        elif len(resultados_vivos) >= 2:
            cols_comp = st.columns(len(resultados_vivos), gap="medium")
            for idx, d in enumerate(resultados_vivos):
                est = d["estimacion"]
                with cols_comp[idx]:
                    if d["imagen"]:
                        st.image(d["imagen"], use_container_width=True)

                    pills_html = "".join(f'<span class="pixel-badge pixel-badge-gold">{html.escape(g)}</span>' for g in d["generos"][:3])
                    if d["metacritic"]:
                        pills_html += f'<span class="pixel-badge">MC {d["metacritic"]}</span>'

                    devs = html.escape(", ".join(d["desarrolladores"]) or "N/D")
                    st.markdown(
                        f"""
                        <div class="crt-cartridge">
                            <div style="display:flex; justify-content:space-between; align-items:center; gap:6px;">
                                <div style="font-family:'Press Start 2P', monospace; font-size:0.75rem; line-height:1.45; color:#FFD700;">{html.escape(d['nombre'])}</div>
                                <a href="{d['url_steam']}" target="_blank" style="color:#4ADE80; text-decoration:none; font-family:'Press Start 2P', monospace; font-size:0.58rem;">[STEAM ↗]</a>
                            </div>
                            <div style="font-family:'Chakra Petch', sans-serif; font-size:0.9rem; color:#C7D2FE; margin:6px 0 8px 0;">{devs} · {html.escape(d['fecha_lanzamiento'])}</div>
                            <div>{pills_html}</div>
                            <div style="margin-top:8px; font-family:'Chakra Petch', sans-serif; font-size:0.86rem; color:#F5F7FF;">TW: {html.escape(d['idiomas_top_str'])}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                    c_a, c_b = st.columns(2)
                    precio_txt = "Gratis" if d["precio_eur"] == 0 else f"{d['precio_eur']:.2f} €"
                    c_a.metric("Precio Steam", precio_txt)
                    c_b.metric("Valoración", f"{d['porcentaje_positivas']} %", f"{d['total_resenas']:,} rev.")

                    c_c, c_d = st.columns(2)
                    c_c.metric("Steam AHORA", f"{d['jugadores_steam']:,}")
                    c_d.metric("Twitch AHORA", f"{d['espectadores_twitch']:,}", f"Ratio {d['ratio_tw_steam']}x")

                    c_e, c_f = st.columns(2)
                    c_e.metric("Copias (est.)", est["copias_texto"])
                    c_f.metric("Neto estudio (est.)", est["ingresos_texto"])

        if resultados_vivos:
            st.caption(
                "Estimaciones orientativas basadas en el multiplicador elegido y un retorno neto medio cercano al 56 % del PVP (descontando ~30 % de Steam, IVA y dilución por rebajas/regiones)."
            )

            todos_streams = []
            for x in resultados_vivos:
                todos_streams.extend(x["top_streams"])

            if todos_streams:
                df_streamers_unificado = pd.DataFrame(todos_streams).sort_values("Espectadores", ascending=False)
                idiomas_disp = ["Todos"] + sorted([i for i in df_streamers_unificado["Idioma"].unique() if i])
                with st.expander("Streamers activos en los referentes seleccionados (PR & Claves)", expanded=False):
                    idioma_filtro = st.selectbox("Filtrar por idioma:", options=idiomas_disp, index=0)
                    df_st_vista = (
                        df_streamers_unificado
                        if idioma_filtro == "Todos"
                        else df_streamers_unificado[df_streamers_unificado["Idioma"] == idioma_filtro]
                    )
                    st.dataframe(
                        df_st_vista,
                        use_container_width=True,
                        hide_index=True,
                        column_config={
                            "Canal": st.column_config.LinkColumn("Canal Twitch", display_text="Abrir canal ↗"),
                            "Espectadores": st.column_config.NumberColumn("Espectadores", format="%d"),
                        },
                    )
                    st.download_button(
                        label="Descargar directorio de streamers (CSV)",
                        data=df_st_vista.to_csv(index=False).encode("utf-8-sig"),
                        file_name="directorio_streamers_referentes.csv",
                        mime="text/csv",
                    )

            with st.expander("Exportar tabla comparativa de referentes (CSV)", expanded=False):
                df_comp_export = pd.DataFrame([
                    {
                        "Juego": x["nombre"],
                        "AppID": x["app_id"],
                        "Desarrollador": ", ".join(x["desarrolladores"]),
                        "Lanzamiento": x["fecha_lanzamiento"],
                        "Precio_EUR": x["precio_eur"],
                        "Valoracion_Pct": x["porcentaje_positivas"],
                        "Total_Resenas": x["total_resenas"],
                        "Copias_Estimadas_Min": x["estimacion"]["copias_min"],
                        "Copias_Estimadas_Max": x["estimacion"]["copias_max"],
                        "Ingresos_Netos_Est_Min_EUR": x["estimacion"]["ingresos_min"],
                        "Ingresos_Netos_Est_Max_EUR": x["estimacion"]["ingresos_max"],
                        "Jugadores_Steam_Vivo": x["jugadores_steam"],
                        "Espectadores_Twitch_Vivo": x["espectadores_twitch"],
                        "Canales_Twitch": x["canales_twitch"],
                        "Ratio_Twitch_Steam": x["ratio_tw_steam"],
                        "Idiomas_Twitch": x["idiomas_top_str"],
                    }
                    for x in resultados_vivos
                ])
                st.download_button(
                    label="Descargar comparativa completa (CSV)",
                    data=df_comp_export.to_csv(index=False).encode("utf-8-sig"),
                    file_name="comparativa_referentes_steam_twitch.csv",
                    mime="text/csv",
                )

    with tab_sim:
        col_sim_izq, col_sim_der = st.columns([1, 1.25], gap="large")

        with col_sim_izq:
            default_tags_sim = [t for t in ["Indie", "Roguelike"] if t in todas_etiquetas_global]
            if not default_tags_sim and todas_etiquetas_global:
                default_tags_sim = todas_etiquetas_global[:2]

            tags_proyecto = st.multiselect(
                "Etiquetas principales del proyecto (hasta 4):",
                options=todas_etiquetas_global,
                default=default_tags_sim,
                max_selections=4,
            )
            precio_objetivo = st.number_input(
                "Precio de lanzamiento previsto (€):",
                min_value=0.0,
                max_value=79.99,
                value=14.99,
                step=1.0,
            )
            tiene_coop = st.toggle("Incluye modo Cooperativo / Multijugador", value=False)
            notas_proyecto = st.text_area(
                "Detalles del concepto (mecánica, estética, duración):",
                value="Construcción de mazos táctico por turnos con estética pixel art y partidas rejugables de 45 minutos.",
                height=90,
            )

        with col_sim_der:
            df_exp_sim = df_cat.explode("tags").rename(columns={"tags": "etiqueta"})
            if tags_proyecto:
                df_nicho_sim = df_exp_sim[df_exp_sim["etiqueta"].isin(tags_proyecto)].drop_duplicates(subset=["app_id"])
            else:
                df_nicho_sim = df_cat

            num_rivales = int(df_nicho_sim["app_id"].nunique())
            pagos_nicho = df_nicho_sim[df_nicho_sim["precio_eur"] > 0]["precio_eur"]
            mediana_nicho = float(pagos_nicho.median()) if not pagos_nicho.empty else float(pagos_global.median())
            aprobacion_nicho = satisfaccion_ponderada(df_nicho_sim[df_nicho_sim["total_resenas"] > 0])
            if aprobacion_nicho == 0.0:
                aprobacion_nicho = 85.0

            mediana_global_oferta = float(resumen_global_nichos["juegos_publicados"].median())
            if num_rivales <= mediana_global_oferta * 0.7:
                nivel_sat = "Baja (Nicho abierto)"
            elif num_rivales <= mediana_global_oferta * 1.4:
                nivel_sat = "Media (Equilibrado)"
            else:
                nivel_sat = "Alta (Muy competido)"

            dif_precio_pct = round(((precio_objetivo - mediana_nicho) / mediana_nicho) * 100, 1) if mediana_nicho > 0 else 0.0
            signo_p = "+" if dif_precio_pct > 0 else ""

            s1, s2, s3 = st.columns(3)
            s1.metric("Rivales en nicho", f"{num_rivales:,}", nivel_sat)
            s2.metric(
                "Precio vs. Mediana",
                f"{precio_objetivo:.2f} €",
                f"{signo_p}{dif_precio_pct}% (med. {mediana_nicho:.2f} €)",
            )
            s3.metric("Aceptación ponderada", f"{aprobacion_nicho:.1f} %", "Ajustada por reseñas")

            with st.expander("Simulador de rebajas, IVA, presupuesto y cobertura", expanded=True):
                calc_c1, calc_c2, calc_c3 = st.columns(3)
                iva_medio_pct = calc_c1.slider("IVA / impuestos medios (%):", 0, 27, 21, step=1)
                meta_presupuesto = calc_c2.number_input(
                    "Objetivo neto a recuperar (€):",
                    min_value=1000,
                    max_value=2_000_000,
                    value=50000,
                    step=5000,
                )
                unidades_previstas = calc_c3.number_input(
                    "Ventas estimadas en tramo (uds.):",
                    min_value=100,
                    max_value=500_000,
                    value=5000,
                    step=500,
                )

                tramos_descuento = [
                    ("0 % (Lanzamiento)", 0.0),
                    ("-20 % (Primeras rebajas)", 0.20),
                    ("-35 % (Rebajas estacionales)", 0.35),
                    ("-50 % (Catálogo maduro)", 0.50),
                ]
                filas_rebajas = []
                for etiqueta_tramo, d_pct in tramos_descuento:
                    pvp_tramo = round(precio_objetivo * (1.0 - d_pct), 2)
                    base_sin_iva = pvp_tramo / (1.0 + (iva_medio_pct / 100.0))
                    neto_estudio = round(base_sin_iva * 0.70, 2)
                    copias_breakeven = math.ceil(meta_presupuesto / neto_estudio) if neto_estudio > 0 else 0
                    cobertura_pct = round(((unidades_previstas * neto_estudio) / meta_presupuesto) * 100, 1) if meta_presupuesto > 0 else 0.0
                    filas_rebajas.append({
                        "Tramo comercial": etiqueta_tramo,
                        "PVP jugador (€)": f"{pvp_tramo:.2f} €",
                        "Neto estudio / copia (€)": f"{neto_estudio:.2f} €",
                        "Copias break-even": f"{copias_breakeven:,}" if copias_breakeven > 0 else "N/A",
                        f"Cobertura ({unidades_previstas:,} uds.)": f"{cobertura_pct} %",
                    })
                st.dataframe(pd.DataFrame(filas_rebajas), use_container_width=True, hide_index=True)

            if st.button("PRESS START // GENERAR INFORME", type="primary", use_container_width=True):
                resumen_contexto = resumen_global_nichos.round(2).to_string(index=False)
                modo_str = "Con modo cooperativo/multijugador" if tiene_coop else "Para un jugador (Singleplayer)"
                tags_str = ", ".join(tags_proyecto) if tags_proyecto else "General Indie"
                neto_lanzamiento = round((precio_objetivo / (1.0 + (iva_medio_pct / 100.0))) * 0.70, 2)

                prompt = f"""
                Eres un analista senior de mercado de videojuegos indie (B2B).
                Basándote EXCLUSIVAMENTE en estas métricas reales de Steam:
                {resumen_contexto}

                Y en los parámetros concretos del proyecto del estudio:
- Etiquetas: {tags_str} ({num_rivales} juegos competidores en catálogo, saturación: {nivel_sat})
- Precio previsto: {precio_objetivo:.2f} € (mediana real de este nicho: {mediana_nicho:.2f} €, ingreso neto estimado por copia en lanzamiento tras {iva_medio_pct}% IVA y 30% Steam: {neto_lanzamiento:.2f} €)
- Objetivo neto de recuperación: {meta_presupuesto:,} €
- Modalidad: {modo_str}
- Concepto: {notas_proyecto}

                Redacta un diagnóstico práctico, directo y con cifras concretas sobre: 1) viabilidad del precio y política de rebajas, 2) diferenciación frente a la competencia del nicho y 3) estrategia de visibilidad en Steam y Twitch.
                """

                texto_respuesta = None
                clave_limpia = (GEMINI_API_KEY or "").strip()

                with st.spinner("COMPUTING STRATEGY REPORT..."):
                    if clave_limpia.startswith("gsk_"):
                        try:
                            r_groq = requests.post(
                                "https://api.groq.com/openai/v1/chat/completions",
                                headers={"Authorization": f"Bearer {clave_limpia}"},
                                json={
                                    "model": "llama-3.3-70b-versatile",
                                    "messages": [{"role": "user", "content": prompt}],
                                    "temperature": 0.4,
                                },
                                timeout=20,
                            )
                            if r_groq.status_code == 200:
                                texto_respuesta = r_groq.json()["choices"][0]["message"]["content"]
                        except Exception:
                            texto_respuesta = None

                    elif clave_limpia:
                        try:
                            client_ai = genai.Client(api_key=clave_limpia)
                            respuesta = client_ai.models.generate_content(
                                model="gemini-2.5-flash",
                                contents=prompt,
                            )
                            texto_respuesta = respuesta.text
                        except Exception:
                            texto_respuesta = None

                    if not texto_respuesta:
                        franja_baja = max(4.99, round(mediana_nicho - 2.0, 2))
                        franja_alta = round(mediana_nicho + 2.0, 2)
                        copias_meta = math.ceil(meta_presupuesto / neto_lanzamiento) if neto_lanzamiento > 0 else 0
                        texto_respuesta = f"""
### Estudio de Posicionamiento B2B — {tags_str}

- **Análisis de Precio ({precio_objetivo:.2f} €) y Márgenes:** La mediana real de los títulos de pago en **{tags_str}** es de **{mediana_nicho:.2f} €** (tu propuesta está un **{signo_p}{dif_precio_pct}%** respecto a la mediana). Con un ingreso neto aproximado de **{neto_lanzamiento:.2f} € por copia** tras IVA ({iva_medio_pct}%) y la comisión habitual del 30 % de Steam, necesitarías alrededor de **{copias_meta:,} unidades** a precio de lanzamiento para alcanzar tu meta neta de **{meta_presupuesto:,} €**. La banda más competitiva del nicho se mueve entre **{franja_baja:.2f} € y {franja_alta:.2f} €**.
- **Densidad Competitiva ({num_rivales:,} títulos):** El segmento presenta una saturación **{nivel_sat.lower()}** con una aprobación ponderada del **{aprobacion_nicho:.1f} %**. Combinar una etiqueta de alto volumen con dos etiquetas de mecánica específica ayuda a captar tráfico orgánico en las listas de descubrimiento.
- **Tracción en Directos y Lanzamiento:** {"El enfoque cooperativo favorece la difusión en Twitch mediante partidas en grupo; prioriza el envío de claves a creadores medianos (50–500 espectadores) 10 días antes del estreno." if tiene_coop else "Al ser una experiencia para un jugador, apoya el lanzamiento en una demo jugable durante Steam Next Fest y en creadores especializados del subgénero."} Revisa el *Calendario* para evitar semanas congestionadas por estrenos del mismo género.
                        """

                st.session_state["ultimo_informe_b2b"] = texto_respuesta

            if "ultimo_informe_b2b" in st.session_state:
                st.success(st.session_state["ultimo_informe_b2b"])
                bloque_ref = ""
                if resultados_vivos:
                    lineas_ref = [
                        f"- {r['nombre']} (#{r['app_id']}): {r['precio_eur']:.2f} EUR | {r['porcentaje_positivas']}% ({r['total_resenas']:,} reseñas) | Steam vivo: {r['jugadores_steam']:,} | Twitch vivo: {r['espectadores_twitch']:,} ({r['idiomas_top_str']})"
                        for r in resultados_vivos
                    ]
                    bloque_ref = "\n## Referentes analizados en vivo\n" + "\n".join(lineas_ref) + "\n"

                informe_md = (
                    f"# Informe de Mercado IndiePulse B2B\n"
                    f"Fecha: {datetime.now().strftime('%d/%m/%Y')}\n"
                    f"Etiquetas analizadas: {', '.join(tags_proyecto)}\n"
                    f"Precio previsto: {precio_objetivo:.2f} EUR (Mediana del nicho: {mediana_nicho:.2f} EUR)\n"
                    f"Competidores en catálogo: {num_rivales} | Aprobación ponderada: {aprobacion_nicho:.1f}%\n"
                    f"{bloque_ref}\n"
                    f"{st.session_state['ultimo_informe_b2b']}\n"
                )
                d_c1, d_c2 = st.columns(2)
                d_c1.download_button(
                    label="Descargar estudio completo (.md)",
                    data=informe_md.encode("utf-8"),
                    file_name="estudio_posicionamiento_indie.md",
                    mime="text/markdown",
                    use_container_width=True,
                )
                informe_html_b2b = construir_informe_html_arcade(
                    titulo_proyecto=f"Estudio {tags_proyecto[0] if tags_proyecto else 'Indie'}",
                    kpis_dict={
                        "Rivales en nicho": f"{num_rivales:,}",
                        "Precio previsto": f"{precio_objetivo:.2f} €",
                        "Mediana nicho": f"{mediana_nicho:.2f} €",
                        "Aceptación pond.": f"{aprobacion_nicho:.1f} %",
                    },
                    recomendaciones_txt=st.session_state["ultimo_informe_b2b"],
                    tabla_df=pd.DataFrame(filas_rebajas),
                )
                d_c2.download_button(
                    label="📄 Descargar informe HTML / PDF",
                    data=informe_html_b2b.encode("utf-8"),
                    file_name="informe_lanzamiento_indiepulse.html",
                    mime="text/html",
                    help="Ábrelo en el navegador y pulsa Ctrl+P → Guardar como PDF",
                    use_container_width=True,
                )

# ==========================================================
# MÓDULO 02: PRECIOS Y SATURACIÓN POR NICHO + OCÉANOS AZULES
# ==========================================================
elif seccion == "2P // NICHOS":
    st.subheader("STAGE 02 // Precios y Saturación por Nicho")

    f1, f2, f3 = st.columns([2.2, 1.2, 1])
    etiquetas_sel = f1.multiselect(
        "Subgéneros a comparar:",
        options=todas_etiquetas_global,
        default=todas_etiquetas_global[:8] if len(todas_etiquetas_global) >= 8 else todas_etiquetas_global,
    )
    precio_max = f2.slider("Precio máximo (€):", 5.0, 70.0, 40.0, step=1.0)
    solo_pago = f3.toggle("Excluir juegos gratis (F2P)", value=True)

    df_exploded = (
        df_cat.explode("tags")
        .rename(columns={"tags": "etiqueta"})
        .merge(df_pulso_resumen, on="app_id", how="left")
    )
    df_exploded["jugadores_steam"] = df_exploded["jugadores_steam"].fillna(0)
    df_exploded["espectadores_twitch"] = df_exploded["espectadores_twitch"].fillna(0)

    condicion = (df_exploded["etiqueta"].isin(etiquetas_sel)) & (df_exploded["precio_eur"] <= precio_max)
    if solo_pago:
        condicion = condicion & (df_exploded["precio_eur"] > 0)
    df_filtrado = df_exploded[condicion]

    if df_filtrado.empty:
        st.warning("Selecciona al menos un subgénero en el selector superior para mostrar el análisis.")
    else:
        filas_nichos = []
        for et, grp in df_filtrado.groupby("etiqueta"):
            grp_unicos = grp.drop_duplicates(subset=["app_id"])
            tw_sum = int(grp_unicos["espectadores_twitch"].sum())
            st_sum = int(grp_unicos["jugadores_steam"].sum())
            val_p = round(satisfaccion_ponderada(grp), 1)
            n_j = grp_unicos["app_id"].nunique()
            filas_nichos.append({
                "etiqueta": et,
                "juegos_publicados": n_j,
                "valoracion_media": val_p,
                "precio_mediano": float(grp_unicos["precio_eur"].median()),
                "precio_medio": float(grp_unicos["precio_eur"].mean()),
                "jugadores_steam": st_sum,
                "espectadores_twitch": tw_sum,
                "score_arcade": calcular_score_nicho_arcade(val_p, n_j, audiencia_twitch=tw_sum),
            })
        resumen_nichos = pd.DataFrame(filas_nichos).sort_values("score_arcade", ascending=False)

        mejor_val = resumen_nichos.sort_values("valoracion_media", ascending=False).iloc[0]
        menor_comp = resumen_nichos.sort_values("juegos_publicados", ascending=True).iloc[0]
        top_score_row = resumen_nichos.iloc[0]
        sat_delta = f"{mejor_val['valoracion_media']:.1f} %" if mejor_val["valoracion_media"] > 0 else "Sin reseñas en BD"

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Juegos en la muestra", f"{df_filtrado['app_id'].nunique():,}")
        m2.metric("Mayor satisfacción", mejor_val["etiqueta"], sat_delta)
        m3.metric("Menor saturación", menor_comp["etiqueta"], f"{int(menor_comp['juegos_publicados'])} títulos")
        m4.metric(
            "Twitch en selección",
            f"{int(resumen_nichos['espectadores_twitch'].sum()):,}",
            f"Top: {top_score_row['etiqueta']}",
        )

        st.write("")
        col_g1, col_g2 = st.columns(2, gap="large")
        with col_g1:
            st.markdown("#### CRT Radar // Saturación vs. Satisfacción")
            fig_scatter = px.scatter(
                resumen_nichos,
                x="juegos_publicados",
                y="valoracion_media",
                size="precio_mediano",
                color="etiqueta",
                text="etiqueta",
                color_discrete_sequence=PALETA_ARCADE,
                hover_data={"espectadores_twitch": True, "jugadores_steam": True, "score_arcade": True},
                labels={
                    "juegos_publicados": "Competencia (Nº de juegos)",
                    "valoracion_media": "Satisfacción ponderada (%)",
                    "espectadores_twitch": "Twitch vivo",
                    "jugadores_steam": "Steam vivo",
                    "score_arcade": "Score Arcade",
                },
                height=420,
            )
            fig_scatter.add_hline(
                y=resumen_nichos["valoracion_media"].median(),
                line_dash="dot",
                line_color="#FF2A6D",
            )
            fig_scatter.add_vline(
                x=resumen_nichos["juegos_publicados"].median(),
                line_dash="dot",
                line_color="#FFD700",
            )
            fig_scatter.update_traces(textposition="top center", textfont=dict(color="#F5F7FF", size=12))
            st.plotly_chart(estilar_grafico(fig_scatter), use_container_width=True)

        with col_g2:
            st.markdown("#### CRT Spectrum // Distribución de Precios (€)")
            fig_box = px.box(
                df_filtrado,
                x="etiqueta",
                y="precio_eur",
                color="etiqueta",
                color_discrete_sequence=PALETA_ARCADE,
                labels={"etiqueta": "Subgénero", "precio_eur": "Precio (€)"},
                height=420,
            )
            fig_box.update_layout(showlegend=False)
            st.plotly_chart(estilar_grafico(fig_box), use_container_width=True)

        st.markdown("#### Sweet Spot // Tramos de Precio vs. Satisfacción y Audiencia")
        df_unicos_f = df_filtrado.drop_duplicates(subset=["app_id"]).copy()
        df_unicos_f["tramo_precio"] = pd.cut(
            df_unicos_f["precio_eur"],
            bins=[-0.01, 0.0, 9.99, 14.99, 19.99, 29.99, 1000.0],
            labels=["0 € (F2P)", "0,01–9,99 €", "10–14,99 €", "15–19,99 €", "20–29,99 €", "30+ €"],
        )
        filas_tramos = []
        for tramo, grp_t in df_unicos_f.groupby("tramo_precio", observed=False):
            if grp_t.empty:
                continue
            filas_tramos.append({
                "Tramo de precio": str(tramo),
                "Juegos": int(grp_t["app_id"].nunique()),
                "Satisfacción ponderada (%)": round(satisfaccion_ponderada(grp_t), 1),
                "Espectadores Twitch": int(grp_t["espectadores_twitch"].sum()),
            })
        df_tramos = pd.DataFrame(filas_tramos)
        if not df_tramos.empty:
            fig_sweet = px.bar(
                df_tramos,
                x="Tramo de precio",
                y="Satisfacción ponderada (%)",
                color="Juegos",
                text="Satisfacción ponderada (%)",
                color_continuous_scale=["#05D9E8", "#FFD700", "#FF2A6D"],
                hover_data={"Espectadores Twitch": True, "Juegos": True},
                height=320,
            )
            fig_sweet.update_traces(
                texttemplate="%{text:.1f}%",
                textposition="outside",
                textfont=dict(color="#F5F7FF", size=12),
            )
            st.plotly_chart(estilar_grafico(fig_sweet), use_container_width=True)

        exp_c1, exp_c2 = st.columns(2)
        exp_c1.download_button(
            label="Exportar métricas por subgénero (CSV)",
            data=resumen_nichos.round(2).to_csv(index=False).encode("utf-8-sig"),
            file_name="analisis_nichos_precios_steam.csv",
            mime="text/csv",
            use_container_width=True,
        )
        informe_html_nichos = construir_informe_html_arcade(
            titulo_proyecto="Análisis de Nichos y Precios",
            kpis_dict={
                "Juegos muestra": f"{df_filtrado['app_id'].nunique():,}",
                "Top Score Arcade": f"{top_score_row['score_arcade']} ({top_score_row['etiqueta']})",
                "Menor saturación": f"{menor_comp['etiqueta']} ({int(menor_comp['juegos_publicados'])})",
                "Audiencia Twitch": f"{int(resumen_nichos['espectadores_twitch'].sum()):,}",
            },
            recomendaciones_txt=st.session_state.get(
                "diagnostico_nichos_ia",
                f"Nicho líder por Score Arcade: {top_score_row['etiqueta']} ({top_score_row['score_arcade']}/100). "
                f"Menor saturación: {menor_comp['etiqueta']} con {int(menor_comp['juegos_publicados'])} títulos.",
            ),
            tabla_df=resumen_nichos.round(1),
        )
        exp_c2.download_button(
            label="📄 Descargar informe HTML / PDF",
            data=informe_html_nichos.encode("utf-8"),
            file_name="informe_nichos_indiepulse.html",
            mime="text/html",
            help="Ábrelo en el navegador y pulsa Ctrl+P → Guardar como PDF",
            use_container_width=True,
        )

        st.write("")
        n_c1, n_c2 = st.columns([1, 2.2])
        n_c1.metric(
            "SCORE ARCADE TOP NICHO",
            f"{top_score_row['score_arcade']} / 100",
            top_score_row["etiqueta"],
            help="Combina satisfacción ponderada, baja saturación y señal real de Twitch",
        )
        with n_c2:
            if st.button("🤖 DIAGNOSTICAR ESTOS NICHOS CON IA", use_container_width=True):
                resumen_ia_nichos = resumen_nichos.round(1).to_string(index=False)
                fallback_n = (
                    f"1. **Nicho destacado:** {top_score_row['etiqueta']} (Score {top_score_row['score_arcade']}/100).\n"
                    f"2. **Hueco menos saturado:** {menor_comp['etiqueta']} con {int(menor_comp['juegos_publicados'])} títulos.\n"
                    f"3. **Precio de referencia:** mueve el PVP cerca de la mediana de cada subgénero antes de aplicar rebajas."
                )
                st.session_state["diagnostico_nichos_ia"] = generar_diagnostico_arcade_ia(
                    "2P // Precios y Saturación por Nicho",
                    resumen_ia_nichos,
                    fallback_texto=fallback_n,
                )
            if "diagnostico_nichos_ia" in st.session_state:
                st.info(st.session_state["diagnostico_nichos_ia"])

    st.write("")
    with st.expander("Buscador de Océanos Azules (Cruce de 2 Etiquetas)", expanded=False):
        oa_c1, oa_c2 = st.columns([2, 1])
        tag_ancla = oa_c1.selectbox(
            "Filtrar combinaciones que incluyan una etiqueta:",
            options=["Todas las combinaciones"] + todas_etiquetas_global,
            index=0,
        )
        min_juegos_par = oa_c2.slider("Mínimo de juegos en la combinación:", 1, 20, 1, step=1)

        df_cat_precio = df_cat[df_cat["precio_eur"] <= precio_max].copy()
        if solo_pago:
            df_cat_precio = df_cat_precio[df_cat_precio["precio_eur"] > 0]

        juegos_agrupados = {}
        for _, fila_j in df_cat_precio.iterrows():
            aid = int(fila_j["app_id"])
            if aid not in juegos_agrupados:
                juegos_agrupados[aid] = {
                    "nombre": str(fila_j.get("nombre", "")),
                    "tags": set(),
                    "precio_eur": float(fila_j["precio_eur"]),
                    "total_resenas": float(fila_j["total_resenas"] or 0.0),
                    "porcentaje_positivas": float(fila_j["porcentaje_positivas"]) if fila_j["total_resenas"] > 0 else np.nan,
                }
            ts = fila_j["tags"]
            if hasattr(ts, "__iter__") and not isinstance(ts, str):
                for t in ts:
                    if str(t).strip():
                        juegos_agrupados[aid]["tags"].add(str(t).strip())
            elif pd.notnull(ts) and str(ts).strip():
                juegos_agrupados[aid]["tags"].add(str(ts).strip())

        registros_pares = []
        for aid, info_ag in juegos_agrupados.items():
            tags_limpios = sorted(info_ag["tags"])
            if len(tags_limpios) < 2:
                continue
            for t1, t2 in combinations(tags_limpios, 2):
                if tag_ancla != "Todas las combinaciones" and tag_ancla not in (t1, t2):
                    continue
                registros_pares.append({
                    "Combinación": f"{t1} + {t2}",
                    "Juego": info_ag["nombre"],
                    "precio_eur": info_ag["precio_eur"],
                    "total_resenas": info_ag["total_resenas"],
                    "porcentaje_positivas": info_ag["porcentaje_positivas"],
                })

        if not registros_pares:
            st.info("Los juegos actuales del catálogo tienen solo 1 etiqueta registrada por título. Añade múltiples etiquetas por juego en BigQuery para cruzar pares.")
        else:
            df_pares = pd.DataFrame(registros_pares)
            filas_pares = []
            for comb, grp in df_pares.groupby("Combinación"):
                if len(grp) < min_juegos_par:
                    continue
                val_pond = round(satisfaccion_ponderada(grp), 1)
                filas_pares.append({
                    "Combinación": comb,
                    "Juegos": int(len(grp)),
                    "Valoracion_Media": val_pond,
                    "Precio_Mediano": round(float(grp["precio_eur"].median()), 2),
                    "Ejemplos": ", ".join(list(dict.fromkeys(grp["Juego"]))[:3]),
                })

            if not filas_pares:
                st.info("Reduce el mínimo de juegos por combinación para visualizar más cruces de etiquetas.")
            else:
                resumen_pares = pd.DataFrame(filas_pares)
                resumen_pares["Índice Oportunidad"] = (
                    resumen_pares["Valoracion_Media"] / (1.0 + (resumen_pares["Juegos"] / 15.0))
                ).round(1)

                top_oceanos = resumen_pares.sort_values(
                    by=["Índice Oportunidad", "Valoracion_Media"], ascending=False
                ).head(25)

                st.dataframe(
                    top_oceanos.rename(columns={
                        "Juegos": "Juegos publicados",
                        "Valoracion_Media": "Satisfacción ponderada (%)",
                        "Precio_Mediano": "Precio mediano (€)",
                        "Ejemplos": "Ejemplos en catálogo",
                    }),
                    use_container_width=True,
                    hide_index=True,
                )
                st.download_button(
                    label="Exportar ranking de combinaciones híbridas (CSV)",
                    data=top_oceanos.to_csv(index=False).encode("utf-8-sig"),
                    file_name="oceanos_azules_combinaciones_steam.csv",
                    mime="text/csv",
                )

    if not df_filtrado.empty:
        with st.expander("Top 25 referentes con más tracción en los subgéneros seleccionados", expanded=False):
            top_tabla = (
                df_filtrado.drop_duplicates(subset=["app_id"])
                .sort_values(by=["total_resenas", "porcentaje_positivas"], ascending=False)
                .head(25)[["nombre", "etiqueta", "precio_eur", "descuento_pct", "total_resenas", "porcentaje_positivas", "espectadores_twitch"]]
            )
            st.dataframe(top_tabla, use_container_width=True, hide_index=True)

            opciones_salto_nicho = top_tabla["nombre"].dropna().unique().tolist()
            if opciones_salto_nicho:
                sn_c1, sn_c2 = st.columns([2.4, 1])
                juego_ir_n = sn_c1.selectbox("Analizar ficha completa en 1P // BENCHMARK:", options=opciones_salto_nicho, key="sel_salto_nicho")
                if sn_c2.button("↗ ANALIZAR EN 1P", key="btn_salto_nicho", use_container_width=True):
                    saltar_a_benchmark(juego_ir_n)
                    st.rerun()

# ==========================================================
# MÓDULO 03: CALENDARIO DE LANZAMIENTO
# ==========================================================
elif seccion == "3P // CALENDARIO":
    st.subheader("STAGE 03 // Calendario de Lanzamiento")

    if df_cal.empty:
        st.info("No hay próximos lanzamientos registrados todavía.")
    else:
        etiquetas_cal = sorted({
            tag
            for tags in df_cal["tags"].dropna()
            if hasattr(tags, "__iter__") and not isinstance(tags, str)
            for tag in tags
        })

        cal_c1, cal_c2 = st.columns([2.2, 1])
        tags_cal_sel = cal_c1.multiselect(
            "Filtrar por género o etiqueta (vacío = todos):",
            options=etiquetas_cal,
            default=[],
            placeholder="Ej. Horror, RPG, Roguelike, Simulation...",
        )
        horizonte_semanas = cal_c2.selectbox(
            "Horizonte temporal:",
            options=[0, 4, 8, 12],
            index=0,
            format_func=lambda s: "Todo el calendario" if s == 0 else f"Próximas {s} semanas",
        )

        df_cal_base = df_cal.copy()
        if horizonte_semanas > 0 and "fecha_prevista" in df_cal_base.columns:
            fechas_dt = pd.to_datetime(df_cal_base["fecha_prevista"], errors="coerce", utc=True)
            ahora_utc = pd.Timestamp.now(tz="UTC")
            limite_utc = ahora_utc + pd.Timedelta(weeks=horizonte_semanas)
            df_cal_base = df_cal_base[fechas_dt.notnull() & (fechas_dt >= ahora_utc - pd.Timedelta(days=1)) & (fechas_dt <= limite_utc)]
            if df_cal_base.empty:
                df_cal_base = df_cal.copy()

        if tags_cal_sel:
            mask_cal = df_cal_base["tags"].apply(
                lambda ts: any(t in ts for t in tags_cal_sel)
                if hasattr(ts, "__iter__") and not isinstance(ts, str)
                else False
            )
            df_cal_vista = df_cal_base[mask_cal]
        else:
            df_cal_vista = df_cal_base

        if df_cal_vista.empty:
            st.warning("No hay próximos estrenos registrados con esa etiqueta exacta. Prueba ampliando la selección.")
        else:
            resumen_sem = (
                df_cal_vista.groupby(["semana_anio", "categoria_competencia"], as_index=False)
                .agg(estrenos=("app_id", "nunique"))
                .sort_values("semana_anio")
            )

            c1, c2, c3 = st.columns(3)
            c1.metric("Próximos estrenos en vista", f"{df_cal_vista['app_id'].nunique()}")
            total_aaa = df_cal_vista[df_cal_vista["categoria_competencia"] == "AAA / Estudio Grande"]["app_id"].nunique()
            c2.metric("Estrenos AAA / Grandes", f"{total_aaa}")
            semana_libre = resumen_sem.sort_values("estrenos", ascending=True).iloc[0]
            c3.metric("Semana menos congestionada", str(semana_libre["semana_anio"]), f"{int(semana_libre['estrenos'])} estreno(s)")

            st.write("")
            fig_cal = px.bar(
                resumen_sem,
                x="semana_anio",
                y="estrenos",
                color="categoria_competencia",
                barmode="stack",
                color_discrete_map={"AAA / Estudio Grande": "#FF2A6D", "Indie": "#05D9E8"},
                labels={"semana_anio": "Semana del año", "estrenos": "Lanzamientos previstos", "categoria_competencia": "Segmento"},
                height=410,
            )
            st.plotly_chart(estilar_grafico(fig_cal), use_container_width=True)

            st.download_button(
                label="Exportar calendario de lanzamientos (CSV)",
                data=df_cal_vista[["nombre", "fecha_prevista", "semana_anio", "categoria_competencia"]].to_csv(index=False).encode("utf-8-sig"),
                file_name="calendario_lanzamientos_steam.csv",
                mime="text/csv",
            )

            with st.expander("Listado detallado de próximos lanzamientos", expanded=False):
                st.dataframe(
                    df_cal_vista[["nombre", "fecha_prevista", "semana_anio", "categoria_competencia", "tags"]],
                    use_container_width=True,
                    hide_index=True,
                )

# ==========================================================
# MÓDULO 04: TRACCIÓN STEAM VS. TWITCH + EVOLUCIÓN HISTÓRICA
# ==========================================================
elif seccion == "4P // RADAR VIVO":
    st.subheader("STAGE 04 // Tracción Steam vs. Twitch")

    if df_pulso.empty:
        st.info("El sincronizador automático está recopilando la primera muestra en vivo...")
    else:
        c1, c2, c3 = st.columns(3)
        c1.metric("Juegos monitorizados en vivo", f"{df_pulso['app_id'].nunique():,}")
        c2.metric("Jugadores activos en Steam", f"{int(df_pulso['jugadores_steam'].sum()):,}")
        c3.metric("Espectadores en vivo en Twitch", f"{int(df_pulso['espectadores_twitch'].sum()):,}")

        st.write("")
        df_pulso_plot = df_pulso[(df_pulso["jugadores_steam"] > 0) & (df_pulso["espectadores_twitch"] > 0)].copy()

        fig_pulso = px.scatter(
            df_pulso_plot if not df_pulso_plot.empty else df_pulso,
            x="jugadores_steam",
            y="espectadores_twitch",
            size="canales_emitiendo_twitch",
            color="canales_emitiendo_twitch",
            color_continuous_scale=["#05D9E8", "#FF2A6D", "#FFD700"],
            hover_name="nombre_juego",
            log_x=True,
            log_y=True,
            labels={
                "jugadores_steam": "Jugadores activos en Steam (escala log)",
                "espectadores_twitch": "Espectadores en directo en Twitch (escala log)",
                "canales_emitiendo_twitch": "Canales activos",
            },
            height=430,
        )

        fig_pulso.add_annotation(
            xref="paper",
            yref="paper",
            x=0.02,
            y=0.96,
            text="ALTO POTENCIAL EN DIRECTOS",
            showarrow=False,
            font=dict(size=12, color="#050714"),
            bgcolor="#FFD700",
            bordercolor="#050714",
            borderpad=5,
        )
        fig_pulso.add_annotation(
            xref="paper",
            yref="paper",
            x=0.98,
            y=0.96,
            text="BOSSES GLOBALES",
            showarrow=False,
            font=dict(size=12, color="#FFFFFF"),
            bgcolor="#E11D62",
            bordercolor="#050714",
            borderpad=5,
        )
        fig_pulso.add_annotation(
            xref="paper",
            yref="paper",
            x=0.98,
            y=0.04,
            text="TRACCIÓN ORGÁNICA STEAM",
            showarrow=False,
            font=dict(size=12, color="#050714"),
            bgcolor="#05D9E8",
            bordercolor="#050714",
            borderpad=5,
        )

        st.plotly_chart(estilar_grafico(fig_pulso), use_container_width=True)

        p_e1, p_e2 = st.columns(2)
        p_e1.download_button(
            label="Exportar foto actual Steam vs. Twitch (CSV)",
            data=df_pulso[["nombre_juego", "jugadores_steam", "espectadores_twitch", "canales_emitiendo_twitch", "fecha_hora"]]
            .to_csv(index=False)
            .encode("utf-8-sig"),
            file_name="traccion_steam_twitch_vivo.csv",
            mime="text/csv",
            use_container_width=True,
        )
        informe_html_pulso = construir_informe_html_arcade(
            titulo_proyecto="Radar Vivo Steam vs. Twitch",
            kpis_dict={
                "Juegos monitorizados": f"{df_pulso['app_id'].nunique():,}",
                "Jugadores Steam": f"{int(df_pulso['jugadores_steam'].sum()):,}",
                "Espectadores Twitch": f"{int(df_pulso['espectadores_twitch'].sum()):,}",
                "Canales activos": f"{int(df_pulso['canales_emitiendo_twitch'].sum()):,}",
            },
            recomendaciones_txt=st.session_state.get(
                "diagnostico_pulso_ia",
                "Prioriza contactar con creadores activos en los títulos con alta audiencia en Twitch "
                "y menor densidad de jugadores simultáneos en Steam.",
            ),
            tabla_df=df_pulso[["nombre_juego", "jugadores_steam", "espectadores_twitch", "canales_emitiendo_twitch"]].head(15),
        )
        p_e2.download_button(
            label="📄 Descargar informe HTML / PDF",
            data=informe_html_pulso.encode("utf-8"),
            file_name="informe_radar_vivo_indiepulse.html",
            mime="text/html",
            help="Ábrelo en el navegador y pulsa Ctrl+P → Guardar como PDF",
            use_container_width=True,
        )

        st.write("")
        if st.button("🤖 ANALIZAR TRACCIÓN STEAM VS. TWITCH CON IA", use_container_width=True):
            top5_pulso = df_pulso.head(5)[
                ["nombre_juego", "jugadores_steam", "espectadores_twitch", "canales_emitiendo_twitch"]
            ].to_string(index=False)
            fallback_p = (
                "Prioriza contactar con creadores activos en los títulos con alta audiencia en Twitch "
                "y menos jugadores simultáneos en Steam: suelen indicar un alto apetito de visualización en directo."
            )
            st.session_state["diagnostico_pulso_ia"] = generar_diagnostico_arcade_ia(
                "4P // Radar Vivo Steam vs. Twitch",
                top5_pulso,
                fallback_texto=fallback_p,
            )
        if "diagnostico_pulso_ia" in st.session_state:
            st.info(st.session_state["diagnostico_pulso_ia"])

        st.divider()

        st.subheader("BOSS LOG // Histórico Steam vs. Twitch")
        h_c1, h_c2 = st.columns([1, 2.2])
        dias_hist = h_c1.selectbox(
            "Ventana temporal:",
            options=[3, 7, 14, 30],
            index=2,
            format_func=lambda d: f"Últimos {d} días",
        )
        df_hist = cargar_historico_pulso(dias_hist)

        if df_hist.empty:
            st.info("Aún no hay suficientes muestras históricas acumuladas en ese periodo.")
        else:
            resumen_puntos = (
                df_hist.groupby("nombre_juego", as_index=False)
                .agg(
                    puntos=("franja_horaria", "nunique"),
                    max_jugadores=("jugadores_steam", "max"),
                )
                .sort_values(by=["puntos", "max_jugadores"], ascending=[False, False])
            )
            juegos_hist_disp = sorted(df_hist["nombre_juego"].dropna().unique().tolist())
            defaults_hist = resumen_puntos["nombre_juego"].dropna().head(3).tolist()
            max_puntos_disp = int(resumen_puntos["puntos"].max()) if not resumen_puntos.empty else 1

            juegos_hist_sel = h_c2.multiselect(
                "Juegos en la serie temporal (máx. 5):",
                options=juegos_hist_disp,
                default=defaults_hist,
                max_selections=5,
            )

            if max_puntos_disp <= 1:
                st.caption("Solo existe 1 franja temporal registrada por ahora; se añadirán nuevas tomas automáticamente.")

            if juegos_hist_sel:
                df_hist_vista = df_hist[df_hist["nombre_juego"].isin(juegos_hist_sel)].copy()
                df_hist_vista["franja_horaria"] = pd.to_datetime(df_hist_vista["franja_horaria"])
                num_franjas_vista = df_hist_vista["franja_horaria"].nunique()

                col_h1, col_h2 = st.columns(2, gap="large")

                with col_h1:
                    st.markdown("#### Jugadores activos en Steam")
                    fig_h_steam = px.line(
                        df_hist_vista,
                        x="franja_horaria",
                        y="jugadores_steam",
                        color="nombre_juego",
                        markers=True,
                        color_discrete_sequence=PALETA_ARCADE,
                        labels={
                            "franja_horaria": "Fecha / Hora (UTC)",
                            "jugadores_steam": "Jugadores Steam",
                            "nombre_juego": "Juego",
                        },
                        height=360,
                    )
                    if num_franjas_vista == 1:
                        fig_h_steam.update_xaxes(tickformat="%d %b %H:%M")
                    st.plotly_chart(estilar_grafico(fig_h_steam), use_container_width=True)

                with col_h2:
                    st.markdown("#### Espectadores en directo en Twitch")
                    fig_h_twitch = px.line(
                        df_hist_vista,
                        x="franja_horaria",
                        y="espectadores_twitch",
                        color="nombre_juego",
                        markers=True,
                        color_discrete_sequence=PALETA_ARCADE,
                        labels={
                            "franja_horaria": "Fecha / Hora (UTC)",
                            "espectadores_twitch": "Espectadores Twitch",
                            "nombre_juego": "Juego",
                        },
                        height=360,
                    )
                    if num_franjas_vista == 1:
                        fig_h_twitch.update_xaxes(tickformat="%d %b %H:%M")
                    st.plotly_chart(estilar_grafico(fig_h_twitch), use_container_width=True)

                st.download_button(
                    label="Descargar serie histórica Steam & Twitch (CSV)",
                    data=df_hist_vista.to_csv(index=False).encode("utf-8-sig"),
                    file_name=f"historico_steam_twitch_{dias_hist}d.csv",
                    mime="text/csv",
                )

        with st.expander("High-Scores // Ranking en tiempo real", expanded=False):
            st.dataframe(
                df_pulso[["nombre_juego", "jugadores_steam", "espectadores_twitch", "canales_emitiendo_twitch", "fecha_hora"]],
                use_container_width=True,
                hide_index=True,
            )
            opciones_salto_pulso = df_pulso["nombre_juego"].dropna().unique().tolist()
            if opciones_salto_pulso:
                sp_c1, sp_c2 = st.columns([2.4, 1])
                juego_ir_p = sp_c1.selectbox("Analizar ficha completa en 1P // BENCHMARK:", options=opciones_salto_pulso, key="sel_salto_pulso")
                if sp_c2.button("↗ ANALIZAR EN 1P", key="btn_salto_pulso", use_container_width=True):
                    saltar_a_benchmark(juego_ir_p)
                    st.rerun()
