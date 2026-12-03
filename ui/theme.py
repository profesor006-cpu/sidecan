"""
Estilos CSS de la aplicación Streamlit y tema uniforme para gráficos Plotly.
"""
from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st


def aplicar_tema_css(modo_oscuro: bool) -> dict:
    """Inyecta estilos CSS pastel (claro u oscuro) y retorna la paleta activa."""
    # Selección de colores base, tema de Plotly y teselas de mapa según el modo elegido
    if modo_oscuro:
        paleta = {
            "bg": "#1E1E2E",
            "panel": "#252638",
            "card": "rgba(42, 44, 65, 0.92)",
            "input_bg": "#2E3047",
            "btn_bg": "#3B3E5B",
            "border": "#4A4E69",
            "header_border": "#4A4E69",
            "text": "#F5EBE0",
            "muted": "#C9ADA7",
            "accent": "#F4ACB7",
            "plotly_template": "plotly_dark",
            "folium_tiles": "Esri_Dark",
            "patron_color": "%23F4ACB7",
            "patron_opacidad": "0.08",
            "tag_bg": "#F4ACB7",
            "tag_text": "#1E1E2E",
        }
    else:
        paleta = {
            "bg": "#F4FBF9",
            "panel": "#E3F4EF",
            "card": "rgba(255, 255, 255, 0.94)",
            "input_bg": "#FFFFFF",
            "btn_bg": "#D8F3DC",
            "border": "#B7E4C7",
            "header_border": "#FFC62AFF",
            "text": "#1B4332",
            "muted": "#40916C",
            "accent": "#52B788",
            "plotly_template": "plotly_white",
            "folium_tiles": "Esri_Light",
            "patron_color": "%2374C69D",
            "patron_opacidad": "0.24",
            "tag_bg": "#B7E4C7",
            "tag_text": "#1B4332",
        }

    # Patrón SVG repetitivo (huellitas y corazones) codificado como data URI para el fondo
    svg_animalitos = (
        f"data:image/svg+xml,%3Csvg width='100' height='100' viewBox='0 0 100 100' "
        f"xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='{paleta['patron_color']}' "
        f"fill-opacity='{paleta['patron_opacidad']}'%3E"
        f"%3Ccircle cx='25' cy='30' r='5.5'/%3E"
        f"%3Ccircle cx='17' cy='21' r='2.8'/%3E"
        f"%3Ccircle cx='25' cy='18' r='2.8'/%3E"
        f"%3Ccircle cx='33' cy='21' r='2.8'/%3E"
        f"%3Cpath d='M75 33 C75 33 65 26 65 20 C65 16 69 14 72 16 C74 17 75 19 75 19 C75 19 76 17 78 16 C81 14 85 16 85 20 C85 26 75 33 75 33 Z'/%3E"
        f"%3Cpath d='M25 83 C25 83 15 76 15 70 C15 66 19 64 22 66 C24 67 25 69 25 69 C25 69 26 67 28 66 C31 64 35 66 35 70 C35 76 25 83 25 83 Z'/%3E"
        f"%3Ccircle cx='75' cy='80' r='5.5'/%3E"
        f"%3Ccircle cx='67' cy='71' r='2.8'/%3E"
        f"%3Ccircle cx='75' cy='68' r='2.8'/%3E"
        f"%3Ccircle cx='83' cy='71' r='2.8'/%3E"
        f"%3C/g%3E%3C/svg%3E"
    )

    # Inyección de reglas CSS personalizadas sobre los contenedores de Streamlit
    st.markdown(
        f"""
        <style>
            /* Fondo general y tipografía */
            .stApp {{
                background-color: {paleta["bg"]};
                background-image: url("{svg_animalitos}");
                background-repeat: repeat;
                color: {paleta["text"]};
            }}
            /* Ajusta el ancho de la app al 100% y reduce el padding lateral de los contenedores */
            .block-container {{ 
            max-width: 100% !important;
            padding-left: 1.5rem !important;
            padding-right: 1.5rem !important;
            }}
            .stApp label, .stApp p, .stApp span, .stMarkdown {{
                color: {paleta["text"]};
            }}
            /* Barra lateral y cabecera transparente */
            [data-testid="stSidebar"] {{
                background-color: {paleta["panel"]};
                border-right: 1px solid {paleta["border"]};
            }}
            [data-testid="stHeader"] {{
                background-color: transparent;
            }}
            /* Botones principales */
            .stButton > button, .stDownloadButton > button {{
                background-color: {paleta["btn_bg"]} !important;
                color: {paleta["text"]} !important;
                border: 1px solid {paleta["accent"]} !important;
                border-radius: 12px !important;
                font-weight: 600 !important;
            }}
            .stButton > button:hover, .stDownloadButton > button:hover {{
                background-color: {paleta["accent"]} !important;
                color: #FFFFFF !important;
            }}
            /* Inputs y selectores */
            [data-testid="stTextInputRootElement"],
            [data-testid="stMultiSelect"] > div > div,
            [data-testid="stSelectbox"] > div > div {{
                background-color: {paleta["input_bg"]} !important;
                border-color: {paleta["border"]} !important;
                color: {paleta["text"]} !important;
                border-radius: 10px !important;
            }}
            input {{
                color: {paleta["text"]} !important;
                -webkit-text-fill-color: {paleta["text"]} !important;
            }}
            /* Etiquetas de selección múltiple */
            [data-baseweb="tag"] {{
                background-color: #B5EAD7 !important;
                color: #2B2D42 !important;
                border-radius: 8px !important;
            }}
            [data-baseweb="tag"] span {{
                color: #2B2D42 !important;
            }}
            /* Tarjetas de KPIs y contenedores de gráficos Plotly */
            [data-testid="stMetric"],
            [data-testid="stVerticalBlock"] > div:has(div.stPlotlyChart) {{
                background-color: {paleta["card"]};
                border: 1px solid {paleta["border"]};
                border-radius: 16px;
                padding: 12px 14px;
                box-shadow: 0 4px 12px rgba(0, 0, 0, 0.03);
            }}
            [data-testid="stMetricLabel"] {{
                color: {paleta["muted"]} !important;
                font-size: 0.80rem !important;
            }}
            [data-testid="stMetricValue"] {{
                color: {paleta["text"]} !important;
                font-size: 1.45rem !important;
            }}
            /* Delta de metricas */
            [data-testid="stMetricDelta"] {{
                background-color: #E8F4F2 !important;
                color: #2B2D42 !important;
                padding: 2px 8px !important;
                border-radius: 8px !important;
                width: fit-content !important;
            }}
            [data-testid="stMetricDelta"] * {{
                color: #2B2D42 !important;
            }}
            /* Encabezado principal y tarjetas resumen de zonas críticas */
            .sidecan-header {{
                background: {paleta["card"]};
                border: 1px solid {paleta["header_border"]};
                border-radius: 18px;
                padding: 16px 22px;
                margin-bottom: 14px;
                display: flex;
                justify-content: space-between;
                align-items: center;
                flex-wrap: wrap;
                gap: 12px;
            }}
            .sidecan-title {{
                margin: 0;
                font-size: 1.65rem;
                font-weight: 800;
                color: {paleta["text"]};
            }}
            .sidecan-sub {{
                margin: 2px 0 0 0;
                font-size: 0.90rem;
                color: {paleta["muted"]};
            }}
            .sidecan-badge {{
                background-color: {paleta["btn_bg"]};
                border: 1px solid {paleta["accent"]};
                color: {paleta["text"]};
                border-radius: 999px;
                padding: 6px 14px;
                font-size: 0.83rem;
                font-weight: 600;
            }}
            .zone-card {{
                background-color: {paleta["card"]};
                border: 1px solid {paleta["border"]};
                border-left: 6px solid #FF9AA2;
                border-radius: 12px;
                padding: 10px 14px;
                margin-bottom: 6px;
            }}
            .zone-card h4 {{
                margin: 0 0 4px 0;
                font-size: 0.95rem;
                color: {paleta["text"]};
            }}
            .zone-card p {{
                margin: 0;
                font-size: 0.82rem;
                color: {paleta["muted"]};
            }}
            /* Estilo de pestañas superiores */
            .stTabs [data-baseweb="tab-list"] {{
                gap: 6px;
            }}
            .stTabs [data-baseweb="tab"] {{
                background-color: {paleta["card"]};
                border: 1px solid {paleta["border"]};
                border-radius: 12px 12px 0 0;
                color: {paleta["muted"]};
                padding: 8px 16px;
            }}
            .stTabs [aria-selected="true"] {{
                color: {paleta["accent"]} !important;
                border-bottom: 3px solid {paleta["accent"]} !important;
                font-weight: 700;
            }}
            
        </style>
        """,
        unsafe_allow_html=True,
    )
    return paleta


def estilizar_plotly(fig: go.Figure, paleta: dict, altura: int = 380) -> go.Figure:
    """Aplica paleta pastel, fondo transparente y tipografía consistente a figuras Plotly."""
    paleta_graficos_pastel = [
        "#74C69D",
        "#95D5B2",
        "#80CED7",
        "#B7E4C7",
        "#FFD166",
        "#F4A261",
    ]
    fig.update_layout(
        template=paleta["plotly_template"],
        colorway=paleta_graficos_pastel,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=paleta["text"]),
        height=altura,
        margin=dict(l=20, r=20, t=48, b=25),
    )
    return fig
