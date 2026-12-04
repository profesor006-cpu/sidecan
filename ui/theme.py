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

    # Reglas adicionales exclusivas del modo oscuro para evitar herencia de textColor claro de config.toml
    dark_mode_css = ""
    if modo_oscuro:
        dark_mode_css = """
            .stTabs button[data-baseweb="tab"][aria-selected="false"],
            [data-testid="stTabs"] button[role="tab"][aria-selected="false"],
            [data-testid="stTab"][aria-selected="false"] {
                background-color: rgba(42, 44, 65, 0.78) !important;
                color: #CBD5E1 !important;
            }
            .stTabs button[data-baseweb="tab"][aria-selected="false"] *,
            [data-testid="stTabs"] button[role="tab"][aria-selected="false"] *,
            [data-testid="stTab"][aria-selected="false"] * {
                color: #CBD5E1 !important;
            }
            .stTabs button[data-baseweb="tab"][aria-selected="false"]:hover,
            [data-testid="stTabs"] button[role="tab"][aria-selected="false"]:hover,
            [data-testid="stTab"][aria-selected="false"]:hover,
            .stTabs button[data-baseweb="tab"][aria-selected="false"]:hover *,
            [data-testid="stTabs"] button[role="tab"][aria-selected="false"]:hover *,
            [data-testid="stTab"][aria-selected="false"]:hover * {
                color: #F5EBE0 !important;
                border-color: #F4ACB7 !important;
            }
            .stTabs button[aria-selected="true"],
            [data-testid="stTabs"] button[aria-selected="true"],
            [data-testid="stTab"][aria-selected="true"],
            .stTabs button[aria-selected="true"] *,
            [data-testid="stTabs"] button[aria-selected="true"] *,
            [data-testid="stTab"][aria-selected="true"] * {
                color: #F4ACB7 !important;
                border-bottom-color: #F4ACB7 !important;
                font-weight: 700 !important;
            }
            [data-testid="stRadio"] label,
            [data-testid="stRadio"] label p,
            [data-testid="stRadio"] label span,
            [data-testid="stRadio"] label div,
            [data-testid="stRadioOption"] p,
            [data-testid="stRadioOption"] div,
            [role="radiogroup"] label,
            [role="radiogroup"] label p,
            [role="radiogroup"] label span,
            [role="radiogroup"] label div {
                color: #F5EBE0 !important;
            }
            [data-testid="stRadio"]:has(input:disabled) label,
            [data-testid="stRadio"]:has(input:disabled) label p,
            [data-testid="stRadio"]:has(input:disabled) label span,
            [data-testid="stRadio"]:has(input:disabled) label div {
                color: #9CA3AF !important;
            }
            [data-testid="stRadioCaption"],
            [data-testid="stRadioCaption"] p {
                color: #C9ADA7 !important;
            }
            [data-testid="stMetricDelta"][data-sidecan-delta="green"] {
                background-color: rgba(74, 222, 128, 0.16) !important;
                color: #6EE7B7 !important;
            }
            [data-testid="stMetricDelta"][data-sidecan-delta="green"] *,
            [data-testid="stMetricDelta"][data-sidecan-delta="green"] p,
            [data-testid="stMetricDelta"][data-sidecan-delta="green"] span,
            [data-testid="stMetricDelta"][data-sidecan-delta="green"] div,
            [data-testid="stMetricDelta"][data-sidecan-delta="green"] svg {
                color: #6EE7B7 !important;
            }
            [data-testid="stMetricDelta"][data-sidecan-delta="green"] svg path:not([fill="none"]) {
                fill: #6EE7B7 !important;
            }
            [data-testid="stMetricDelta"][data-sidecan-delta="red"] {
                background-color: rgba(248, 113, 113, 0.18) !important;
                color: #FCA5A5 !important;
            }
            [data-testid="stMetricDelta"][data-sidecan-delta="red"] *,
            [data-testid="stMetricDelta"][data-sidecan-delta="red"] p,
            [data-testid="stMetricDelta"][data-sidecan-delta="red"] span,
            [data-testid="stMetricDelta"][data-sidecan-delta="red"] div,
            [data-testid="stMetricDelta"][data-sidecan-delta="red"] svg {
                color: #FCA5A5 !important;
            }
            [data-testid="stMetricDelta"][data-sidecan-delta="red"] svg path:not([fill="none"]) {
                fill: #FCA5A5 !important;
            }
            [data-testid="stMetricDelta"][data-sidecan-delta="off"],
            [data-testid="stMetricDelta"]:not(:has(svg)) {
                background-color: rgba(148, 163, 184, 0.22) !important;
                color: #E2E8F0 !important;
            }
            [data-testid="stMetricDelta"][data-sidecan-delta="off"] *,
            [data-testid="stMetricDelta"]:not(:has(svg)) *,
            [data-testid="stMetricDelta"]:not(:has(svg)) p,
            [data-testid="stMetricDelta"]:not(:has(svg)) span,
            [data-testid="stMetricDelta"]:not(:has(svg)) div,
            [data-testid="stMetricDelta"]:not(:has(svg)) [data-testid="stMetricDeltaDescription"] {
                color: #E2E8F0 !important;
            }
            [data-testid="stWidgetLabel"],
            [data-testid="stWidgetLabel"] p,
            [data-testid="stWidgetLabel"] span,
            [data-testid="stCaptionContainer"],
            [data-testid="stCaptionContainer"] p,
            [data-testid="stCaptionContainer"] span {
                color: #F5EBE0 !important;
            }
            [data-testid="stCheckbox"] label,
            [data-testid="stCheckbox"] label p,
            [data-testid="stCheckbox"] label span,
            [data-testid="stCheckbox"] label div {
                color: #F5EBE0 !important;
            }
            [data-testid="stCheckbox"]:has(input:disabled) label,
            [data-testid="stCheckbox"]:has(input:disabled) label p,
            [data-testid="stCheckbox"]:has(input:disabled) label span,
            [data-testid="stCheckbox"]:has(input:disabled) label div {
                color: #9CA3AF !important;
            }
            [data-testid="stSelectbox"] [data-baseweb="select"] span,
            [data-testid="stSelectbox"] [data-baseweb="select"] div,
            [data-testid="stSelectbox"] [data-baseweb="select"] p,
            [data-testid="stMultiSelect"] [data-baseweb="select"] input,
            [data-testid="stMultiSelect"] [data-baseweb="select"] [data-baseweb="input"] {
                color: #F5EBE0 !important;
            }
            [data-testid="stMultiSelect"] [data-baseweb="tag"],
            [data-testid="stMultiSelect"] [data-baseweb="tag"] span,
            [data-testid="stMultiSelect"] [data-baseweb="tag"] svg {
                color: #1E1E2E !important;
                fill: #1E1E2E !important;
            }
            [data-testid="stSliderThumbValue"],
            [data-testid="stSlider"] [data-testid="stSliderTickBar"],
            [data-testid="stSlider"] [data-testid="stSliderTickBar"] * {
                color: #F5EBE0 !important;
            }
            [data-testid="stExpander"] {
                background-color: rgba(42, 44, 65, 0.92) !important;
                border-color: #4A4E69 !important;
            }
            [data-testid="stExpander"] summary,
            [data-testid="stExpander"] summary *,
            [data-testid="stExpanderDetails"] * {
                color: #F5EBE0 !important;
            }
        """

    # Inyección directa con st.html (evita que el parser Markdown rompa reglas CSS)
    st.html(
        f"""
        <style id="{"sidecan-dark-theme-style" if modo_oscuro else "sidecan-light-theme-style"}">
            .stApp {{
                background-color: {paleta["bg"]};
                background-image: url("{svg_animalitos}");
                background-repeat: repeat;
                color: {paleta["text"]};
            }}
            section[data-testid="stMain"] .block-container,
            section[data-testid="stMain"] [data-testid="stMainBlockContainer"],
            [data-testid="stMainBlockContainer"] {{
                width: 100% !important;
                max-width: none !important;
                padding-left: 1.25rem !important;
                padding-right: 1.25rem !important;
            }}
            .stMarkdown,
            .stMarkdown h1, .stMarkdown h2, .stMarkdown h3, .stMarkdown h4,
            [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3,
            [data-testid="stWidgetLabel"] p,
            [data-testid="stCaptionContainer"] p {{
                color: {paleta["text"]};
            }}
            [data-testid="stAlert"] p,
            [data-testid="stAlert"] span,
            [data-testid="stAlert"] strong {{
                color: #1F2937 !important;
            }}
            [data-testid="stSidebar"] {{
                background-color: {paleta["panel"]};
                border-right: 1px solid {paleta["border"]};
            }}
            [data-testid="stHeader"] {{
                background-color: transparent;
            }}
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
            [data-testid="stTextInputRootElement"],
            [data-testid="stMultiSelect"] > div > div,
            [data-testid="stSelectbox"] > div > div {{
                background-color: {paleta["input_bg"]} !important;
                border-color: {paleta["border"]} !important;
                color: {paleta["text"]} !important;
                border-radius: 10px !important;
            }}
            [data-testid="stSelectbox"] [data-baseweb="select"] span,
            [data-testid="stSelectbox"] [data-baseweb="select"] div,
            [data-testid="stMultiSelect"] [data-baseweb="select"] input {{
                color: {paleta["text"]} !important;
            }}
            [data-testid="stSelectbox"] svg,
            [data-testid="stMultiSelect"] svg,
            [data-testid="stTooltipIcon"] svg {{
                fill: {paleta["muted"]} !important;
                color: {paleta["muted"]} !important;
            }}
            input {{
                color: {paleta["text"]} !important;
                -webkit-text-fill-color: {paleta["text"]} !important;
            }}
            [data-baseweb="tag"] {{
                background-color: {paleta["tag_bg"]} !important;
                color: {paleta["tag_text"]} !important;
                border-radius: 8px !important;
            }}
            [data-baseweb="tag"] span,
            [data-baseweb="tag"] svg {{
                color: {paleta["tag_text"]} !important;
                fill: {paleta["tag_text"]} !important;
            }}
            [data-testid="stMetric"],
            [data-testid="stVerticalBlock"] > div:has(div.stPlotlyChart) {{
                background-color: {paleta["card"]};
                border: 1px solid {paleta["border"]};
                border-radius: 16px;
                padding: 10px 12px;
                box-shadow: 0 4px 12px rgba(0, 0, 0, 0.03);
            }}
            [data-testid="stMetricLabel"] {{
                color: {paleta["muted"]} !important;
                font-size: 0.76rem !important;
            }}
            [data-testid="stMetricValue"] {{
                color: {paleta["text"]} !important;
                font-size: 1.28rem !important;
            }}
            [data-testid="stMetricDelta"] {{
                {"background-color: #E8F4F2 !important;" if not modo_oscuro else ""}
                padding: 2px 8px !important;
                border-radius: 8px !important;
                width: fit-content !important;
            }}
            {"" if modo_oscuro else '[data-testid="stMetricDelta"]:not(:has(svg)) > div { color: #1B4332 !important; }'}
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
            .stTabs [data-baseweb="tab-list"] {{
                gap: 6px;
            }}
            .stTabs button[data-baseweb="tab"],
            [data-testid="stTabs"] button[role="tab"] {{
                background-color: {paleta["card"]} !important;
                border: 1px solid {paleta["border"]} !important;
                border-radius: 12px 12px 0 0 !important;
                color: {paleta["text"]} !important;
                padding: 8px 14px !important;
            }}
            .stTabs button[data-baseweb="tab"] *,
            [data-testid="stTabs"] button[role="tab"] * {{
                color: {paleta["text"]} !important;
            }}
            .stTabs button[aria-selected="true"],
            [data-testid="stTabs"] button[aria-selected="true"],
            .stTabs button[aria-selected="true"] *,
            [data-testid="stTabs"] button[aria-selected="true"] * {{
                color: {paleta["accent"]} !important;
                border-bottom-color: {paleta["accent"]} !important;
                font-weight: 700 !important;
            }}
            {dark_mode_css}
        </style>
        """
    )
    if modo_oscuro:
        st.html(
            r"""
            <script>
            (function() {
                var clasificarDeltas = function() {
                    var enModoOscuro = !!document.getElementById("sidecan-dark-theme-style");
                    var deltas = document.querySelectorAll('[data-testid="stMetricDelta"]');
                    deltas.forEach(function(el) {
                        if (!enModoOscuro) {
                            el.removeAttribute("data-sidecan-delta");
                            return;
                        }
                        if (!el.querySelector("svg")) {
                            el.setAttribute("data-sidecan-delta", "off");
                            return;
                        }
                        var prev = el.getAttribute("data-sidecan-delta");
                        if (prev) {
                            el.removeAttribute("data-sidecan-delta");
                        }
                        var colorStr = window.getComputedStyle(el).color || "";
                        var m = colorStr.match(/rgba?\((\d+),\s*(\d+),\s*(\d+)/);
                        var tipo = "off";
                        if (m) {
                            var r = parseInt(m[1], 10);
                            var g = parseInt(m[2], 10);
                            var b = parseInt(m[3], 10);
                            if (r > g + 20 && r > b + 15) {
                                tipo = "red";
                            } else if (g > r + 20) {
                                tipo = "green";
                            }
                        }
                        el.setAttribute("data-sidecan-delta", tipo);
                    });
                };
                clasificarDeltas();
                if (!window.__sidecanDeltaObserver) {
                    var timer = null;
                    window.__sidecanDeltaObserver = new MutationObserver(function() {
                        if (timer) {
                            cancelAnimationFrame(timer);
                        }
                        timer = requestAnimationFrame(clasificarDeltas);
                    });
                    window.__sidecanDeltaObserver.observe(document.body, {
                        childList: true,
                        subtree: true,
                    });
                }
            })();
            </script>
            """,
            unsafe_allow_javascript=True,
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
    margin_l = fig.layout.margin.l if fig.layout.margin and fig.layout.margin.l else 25
    margin_b = fig.layout.margin.b if fig.layout.margin and fig.layout.margin.b else 75
    fig.update_layout(
        template=paleta["plotly_template"],
        colorway=paleta_graficos_pastel,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=paleta["text"]),
        title=dict(font=dict(color=paleta["text"])),
        legend=dict(font=dict(color=paleta["text"])),
        height=altura,
        margin=dict(l=margin_l, r=20, t=54, b=margin_b),
    )
    return fig
