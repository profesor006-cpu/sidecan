"""
SIDECAN — Interfaz Web Interactiva (Streamlit + Folium + Plotly)
Versión independiente en SIDECAN/ con soporte multiespecie y filtro
predeterminado en Perros y Gatos.
"""

from __future__ import annotations

from pathlib import Path
import html
import sys

import folium
from folium.plugins import HeatMap
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.analisis_espacial import (
    PESOS_POR_DEFECTO,
    calcular_cobertura_por_distrito,
    calcular_cobertura_por_zona_zip,
    calcular_poligonos_zonas_zip,
    calcular_ranking_cuadrantes,
    calcular_ranking_zip,
    calcular_resumen_periferia,
    recalcular_distancias_animales,
)
from src.estadisticas import (
    MESES_ES,
    analizar_trazabilidad_clinica,
    cargar_base_demografica,
    chi2_2x2,
)
import main as pipeline

# Rutas propias de SIDECAN
DATA_DIR = BASE_DIR / "data"

# Selección inicial solicitada: empezar mostrando solo perros y gatos
ESPECIES_INICIALES = ["Perro (DOG)", "Gato (CAT)"]

# Paleta semafórica oficial para los tres niveles de prioridad zonal
COLOR_NIVEL = {
    "Alta (Roja)": "#F4A261",     
    "Media (Amarilla)": "#E9C46A", 
    "Baja (Verde)": "#76C893",   
}

# Configuración visual de iconos FontAwesome y descripciones por tipo de servicio y ámbito
ESTILO_SERVICIO_VET = {
    ("Clínica Veterinaria", "Long Beach"): {
        "color": "blue",
        "icon": "plus-square",
        "etiqueta": "Clínica Veterinaria (Long Beach)",
        "desc": "Clínica veterinaria privada con sede física fija dentro de Long Beach.",
    },
    ("Clínica Veterinaria", "Afueras de Long Beach"): {
        "color": "cadetblue",
        "icon": "plus-square",
        "etiqueta": "Clínica Veterinaria (Afueras de LB)",
        "desc": "Clínica física en municipio vecino que apoya la cobertura perimetral.",
    },
    ("ONG / Sin Fines de Lucro", "Long Beach"): {
        "color": "green",
        "icon": "heart",
        "etiqueta": "ONG / Sin Fines de Lucro (Long Beach)",
        "desc": "Organización sin fines de lucro con servicios veterinarios y esterilización subsidiada.",
    },
    ("ONG / Sin Fines de Lucro", "Afueras de Long Beach"): {
        "color": "darkgreen",
        "icon": "heart",
        "etiqueta": "ONG / Sin Fines de Lucro (Afueras de LB)",
        "desc": "ONG o centro comunitario en municipio limítrofe con atención de bajo costo.",
    },
    ("Unidad Móvil", "Long Beach"): {
        "color": "orange",
        "icon": "ambulance",
        "etiqueta": "Unidad Móvil (Long Beach)",
        "desc": "Servicio veterinario móvil o domiciliario con licencia municipal en Long Beach.",
    },
    ("Unidad Móvil", "Afueras de Long Beach"): {
        "color": "lightred",
        "icon": "ambulance",
        "etiqueta": "Unidad Móvil (Afueras de LB)",
        "desc": "Unidad veterinaria móvil regional que cubre corredores periféricos.",
    },
}

# Perfiles preconfigurados para el calibrador del Índice Zonal (w1..w4)
PERFILES_PESOS = {
    "Oficial SIDECAN (20/30/20/30)": (20, 30, 20, 30),
    "Equilibrado (25/25/25/25)": (25, 25, 25, 25),
    "Control Reproductivo (15/45/15/25)": (15, 45, 15, 25),
    "Emergencia Clínica (15/20/45/20)": (15, 20, 45, 20),
    "Desiertos Veterinarios (15/25/15/45)": (15, 25, 15, 45),
    "Personalizado": None,
}

st.set_page_config(
    page_title="SIDECAN — Inteligencia Geoespacial Veterinaria",
    page_icon="🐾",
    layout="wide",
    initial_sidebar_state="expanded",
)


def aplicar_tema_css(modo_oscuro: bool) -> dict:
    """Inyecta estilos CSS y paleta de colores para modo claro u oscuro."""
    if modo_oscuro:
        paleta = {
            "bg": "#1E1E2E",
            "panel": "#252638",
            "card": "rgba(42, 44, 65, 0.92)",
            "input_bg": "#2E3047",
            "btn_bg": "#3B3E5B",
            "border": "#4A4E69",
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

    st.markdown(
        f"""
        <style>
            .stApp {{
                background-color: {paleta["bg"]};
                background-image: url("{svg_animalitos}");
                background-repeat: repeat;
                color: {paleta["text"]};
            }}
            .block-container {{ 
            max-width: 100% !important;
            padding-left: 1.5rem !important;
            padding-right: 1.5rem !important;
            }}
            .stApp label, .stApp p, .stApp span, .stMarkdown {{
            color: {paleta["text"]};
            }}
            /* Texto en alertas */
            [data-testid="stAlert"] p,
            [data-testid="stAlert"] span,
            [data-testid="stAlert"] strong {{
                color: #2B2D42 !important;
            }}
            [data-testid="stSidebar"] {{
             background-color: {paleta["panel"]} !important;
             border-right: 1px solid {paleta["border"]} !important;
            }}
            [data-testid="stSidebar"] * {{
                color: {paleta["text"]} !important;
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
            [data-baseweb="tag"] {{
                background-color: #B5EAD7 !important;
                color: #2B2D42 !important;
                border-radius: 8px !important;
            }}
            [data-baseweb="tag"] span {{
                color: #2B2D42 !important;
            }}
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
            .sidecan-header {{
                background: {paleta["card"]};
                border: 1px solid {paleta["border"]};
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


def datos_procesados_disponibles() -> bool:
    """Verifica que existan los CSV multiespecie y el directorio veterinario completo en data/."""
    requeridos = [
        DATA_DIR / "animales_multiespecie_lb_con_distancia.csv",
        DATA_DIR / "shelter_clean_multiespecie_espanol.csv",
        DATA_DIR / "directorio_veterinario_completo.csv",
    ]
    return all(p.exists() for p in requeridos)


@st.cache_data(show_spinner="Cargando datasets multiespecie y directorio veterinario...")
def cargar_datos_app() -> dict:
    """Carga en caché los rescates multiespecie, base demográfica y directorio completo LB + periferia."""
    ruta_esp = DATA_DIR / "animales_multiespecie_lb_con_distancia.csv"
    ruta_sh = DATA_DIR / "shelter_clean_multiespecie_espanol.csv"
    ruta_dir = DATA_DIR / "directorio_veterinario_completo.csv"

    df_esp = pd.read_csv(ruta_esp, low_memory=False)
    if "codigo_postal_extraido" in df_esp.columns:
        df_esp["codigo_postal_extraido"] = (
            df_esp["codigo_postal_extraido"]
            .astype(str)
            .str.replace(r"\.0$", "", regex=True)
            .replace("nan", np.nan)
        )
    for col in ("fecha_nacimiento", "fecha_ingreso", "fecha_salida"):
        if col in df_esp.columns:
            df_esp[col] = pd.to_datetime(df_esp[col], errors="coerce")

    df_esp["es_grave"] = df_esp["condicion_ingreso"].isin(["ILL SEVERE", "INJURED SEVERE"]).astype(int)
    df_esp["es_herido_o_enfermo"] = (
        df_esp["condicion_ingreso"].astype(str).str.startswith(("ILL", "INJURED")).astype(int)
    )
    df_esp["es_under_age"] = (df_esp["condicion_ingreso"] == "UNDER AGE/WEIGHT").astype(int)

    df_demo = cargar_base_demografica(ruta_animales=str(ruta_sh), solo_long_beach=True)

    df_directorio = pd.read_csv(ruta_dir, low_memory=False)
    df_directorio["codigo_postal"] = (
        df_directorio["codigo_postal"].astype(str).str.replace(r"\.0$", "", regex=True).replace("nan", "N/D")
    )
    df_directorio["es_sede_fisica"] = df_directorio["es_sede_fisica"].astype(bool)

    return {
        "espacial": df_esp,
        "demografico": df_demo,
        "directorio_vet": df_directorio,
    }


def aplicar_filtros(
    df: pd.DataFrame,
    especies_sel: list[str],
    rango_anios: tuple,
    canales: list,
    condicion: str,
    estado_repro: str,
    busqueda: str,
) -> pd.DataFrame:
    """
    Filtra el DataFrame (espacial o demográfico) conservando únicamente
    las especies seleccionadas por el usuario y los criterios clínicos/temporales.
    """
    if not especies_sel:
        return df.iloc[0:0].copy()

    mask = df["anio_ingreso"].between(rango_anios[0], rango_anios[1])

    # Filtrado multiespecie sobre la etiqueta legible en español
    if "especie_es" in df.columns:
        mask &= df["especie_es"].isin(especies_sel)

    if canales:
        mask &= df["subtipo_ingreso"].isin(canales)

    if condicion == "Solo Vulnerables":
        mask &= df["es_vulnerable"] == 1
    elif condicion == "Solo Cuadros Graves":
        mask &= df["es_grave"] == 1

    if estado_repro == "Sin Esterilizar":
        mask &= df["esta_esterilizado"] == 0.0
    elif estado_repro == "Esterilizados":
        mask &= df["esta_esterilizado"] == 1.0

    texto = busqueda.strip()
    if texto:
        cols_busq = [c for c in ("cruce_calle", "codigo_postal_extraido", "clinica_mas_cercana") if c in df.columns]
        if cols_busq:
            mask_txt = pd.Series(False, index=df.index)
            for col in cols_busq:
                mask_txt |= df[col].astype(str).str.contains(texto, case=False, regex=False, na=False)
            mask &= mask_txt

    return df.loc[mask].copy()


def normalizar_pesos_desde_sliders(w_den: int, w_est: int, w_vul: int, w_dist: int) -> dict:
    """Normaliza 4 pesos enteros de barra lateral para que sumen exactamente 1.0."""
    total = w_den + w_est + w_vul + w_dist
    if total <= 0:
        return dict(PESOS_POR_DEFECTO)
    return {
        "densidad": w_den / total,
        "no_esterilizados": w_est / total,
        "vulnerables": w_vul / total,
        "distancia": w_dist / total,
    }


def _color_indice(nivel: object, indice: float) -> str:
    """Devuelve el color hexadecimal del semáforo de prioridad."""
    texto = str(nivel)
    if texto in COLOR_NIVEL:
        return COLOR_NIVEL[texto]
    if indice >= 50.0:
        return "#EF4444"
    if indice >= 35.0:
        return "#F59E0B"
    return "#10B981"


def filtrar_servicios_veterinarios_mapa(
    df_dir_vet: pd.DataFrame,
    ver_clinicas_privadas: bool = True,
    ver_ongs: bool = True,
    ver_moviles: bool = True,
    incluir_afueras: bool = True,
) -> pd.DataFrame:
    """Filtra el directorio veterinario según categoría (Clínica, ONG, Móvil) y ámbito geográfico."""
    if df_dir_vet.empty:
        return df_dir_vet

    categorias_activas = []
    if ver_clinicas_privadas:
        categorias_activas.append("Clínica Veterinaria")
    if ver_ongs:
        categorias_activas.append("ONG / Sin Fines de Lucro")
    if ver_moviles:
        categorias_activas.append("Unidad Móvil")

    if not categorias_activas:
        return df_dir_vet.iloc[0:0].copy()

    mask = df_dir_vet["categoria_servicio"].isin(categorias_activas)
    if not incluir_afueras:
        mask &= df_dir_vet["ambito"] == "Long Beach"

    return df_dir_vet.loc[mask].copy()


def _color_zona_mapa(row: pd.Series, criterio_color: str) -> tuple[str, str]:
    """
    Devuelve (color_hex, etiqueta_estado) para una zona según el criterio elegido:
    Índice de Prioridad (semáforo) o Cobertura Veterinaria (resaltando desiertos).
    """
    if criterio_color.startswith("Cobertura"):
        if "clinicas_fisicas" in row.index and pd.notna(row["clinicas_fisicas"]):
            n_clin = int(row["clinicas_fisicas"])
            if n_clin == 0:
                return "#DC2626", "DESIERTO (0 clínicas)"
            if n_clin <= 2:
                return "#F59E0B", f"Crítica ({n_clin} clínicas)"
            if n_clin <= 4:
                return "#3B82F6", f"Moderada ({n_clin} clínicas)"
            return "#10B981", f"Alta ({n_clin} clínicas)"
        dist = float(row.get("distancia_media_km", 0.0))
        if dist >= 2.0:
            return "#DC2626", f"Aislada ({dist:.1f} km)"
        if dist >= 1.2:
            return "#F59E0B", f"Media ({dist:.1f} km)"
        return "#10B981", f"Cubierta ({dist:.1f} km)"

    color = _color_indice(row["nivel_prioridad"], float(row["indice_prioridad"]))
    return color, str(row["nivel_prioridad"])


def construir_leyenda_mapa_html(
    criterio_color: str,
    resumen_servicios: dict[str, int],
) -> str:
    """Presenta los conteos de servicios visibles en Long Beach y la simbología en dos cuadros separados."""
    if criterio_color.startswith("Cobertura"):
        bloque_zonas = (
            "<div style='font-weight:700;margin-bottom:3px;color:#5C677D;'>Zonas (Cobertura Vet.)</div>"
            "<div>🔴 <b>Desierto</b> (0 sedes) · 🟠 Crítica (1–2)</div>"
            "<div>🔵 Moderada (3–4) · 🟢 Alta (5+)</div>"
        )
    else:
        bloque_zonas = (
            "<div style='font-weight:700;margin-bottom:3px;color:#5C677D;'>Zonas / Índice Prioridad</div>"
            "<div>❤️ Alta (≥50) · 🧡 Media (35–50) · 💚 Baja (&lt;35)</div>"
        )

    bloque_resumen = f"""
        <div style="font-weight:700;margin-bottom:5px;color:#5C677D;grid-column:1 / -1;">
            Resumen operativo · Servicios visibles en Long Beach
        </div>
        <div style="grid-column:1 / -1;display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:8px;">
            <div style="background:#F4FBF9;border:1px solid #D8E2DC;border-radius:10px;padding:8px;">
                🏥 <b>Veterinarias</b><br>
                <span style="font-size:20px;font-weight:700;color:#1B4332">{resumen_servicios["clinicas"]}</span>
            </div>
            <div style="background:#F4FBF9;border:1px solid #D8E2DC;border-radius:10px;padding:8px;">
                🤝 <b>ONG / Sin fines de lucro</b><br>
                <span style="font-size:20px;font-weight:700;color:#1B4332">{resumen_servicios["ongs"]}</span>
            </div>
            <div style="background:#F4FBF9;border:1px solid #D8E2DC;border-radius:10px;padding:8px;">
                🚐 <b>Unidades móviles</b><br>
                <span style="font-size:20px;font-weight:700;color:#1B4332">{resumen_servicios["moviles"]}</span>
            </div>
        </div>
    """.strip()

    return f"""
    <div style="display:flex;flex-direction:column;gap:12px;width:100%;margin-top:12px;box-sizing:border-box;">
        <div style="
            background:rgba(255,253,249,0.95);
            color:#3D405B;
            border:1px solid #D8E2DC;
            border-radius:14px;
            padding:10px 14px;
            font-family:sans-serif;
            font-size:11.5px;
            line-height:1.45;
            width:100%;
            box-sizing:border-box;
            display:grid;
            grid-template-columns:repeat(auto-fit,minmax(220px,1fr));
            gap:4px 14px;
            box-shadow:0 4px 12px rgba(0,0,0,0.04);
        ">
            {bloque_resumen}
        </div>
        <div style="
            background:rgba(255,253,249,0.95);
            color:#3D405B;
            border:1px solid #D8E2DC;
            border-radius:14px;
            padding:10px 14px;
            font-family:sans-serif;
            font-size:11.5px;
            line-height:1.45;
            width:100%;
            box-sizing:border-box;
            display:grid;
            grid-template-columns:repeat(auto-fit,minmax(220px,1fr));
            gap:4px 14px;
            box-shadow:0 4px 12px rgba(0,0,0,0.04);
        ">
            <div style="font-weight:700;margin-bottom:5px;color:#5C677D;grid-column:1 / -1;">Simbología del mapa</div>
            <div><span style="color:#729EA1;">✚</span> <b>Clínica Veterinaria</b> (Azul: LB · Celeste: Afueras)</div>
            <div><span style="color:#84A59D;">♥</span> <b>ONG / Sin Fines de Lucro</b> (Verde: subsidiada)</div>
            <div><span style="color:#F28482;">🚑</span> <b>Unidad Móvil</b> (Coral: atención móvil)</div>
            <hr style="border:none;border-top:1px solid #E2ECE9;margin:6px 0;grid-column:1 / -1;">
            {bloque_zonas}
        </div>
    </div>
    """.strip()


def construir_mapa_folium(
    df_espacial: pd.DataFrame,
    df_clinicas: pd.DataFrame,
    df_zonas: pd.DataFrame,
    modo_zona: str,
    mostrar_calor: bool,
    mostrar_clinicas: bool,
    mostrar_zonas: bool,
    tiles: str,
    poligonos_zip: dict[str, list[list[float]]] | None = None,
    criterio_color: str = "Índice de Prioridad (0–100)",
    mostrar_etiquetas_zonas: bool = True,
    zona_enfocada: str = "Todas (Vista completa)",
) -> folium.Map:
    """
    Construye el mapa Folium multicapa con mapa de calor, vista de zonas
    (Polígonos ZIP o Cuadrantes ~1.1 km) con enfoque y servicios veterinarios.
    """
    zoom_inicial = 12
    if not df_zonas.empty and zona_enfocada != "Todas (Vista completa)":
        col_id = "codigo_postal" if "codigo_postal" in df_zonas.columns else "zona_id"
        match_z = df_zonas[df_zonas[col_id].astype(str) == str(zona_enfocada)]
        if not match_z.empty:
            centro = [float(match_z["lat_centro"].iloc[0]), float(match_z["lon_centro"].iloc[0])]
            zoom_inicial = 14
        else:
            centro = [33.805, -118.165]
    elif not df_espacial.empty:
        centro = [float(df_espacial["latitud"].mean()), float(df_espacial["longitud"].mean())]
    else:
        centro = [33.805, -118.165]

    if tiles == "Esri_Dark":
        mapa = folium.Map(
            location=centro,
            zoom_start=zoom_inicial,
            tiles="https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}",
            attr="Tiles &copy; Esri",
            control_scale=True,
        )
        folium.TileLayer(
            tiles="https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}",
            attr="Esri",
            name="Etiquetas",
            overlay=True,
            control=False,
        ).add_to(mapa)
    elif tiles == "Esri_Light":
        mapa = folium.Map(
            location=centro,
            zoom_start=zoom_inicial,
            tiles="https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
            attr="Tiles &copy; Esri",
            control_scale=True,
        )
        folium.TileLayer(
            tiles="https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}",
            attr="Esri",
            name="Etiquetas",
            overlay=True,
            control=False,
        ).add_to(mapa)
    elif tiles == "Esri_Street":
        mapa = folium.Map(
            location=centro,
            zoom_start=zoom_inicial,
            tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
            attr="Tiles &copy; Esri",
            control_scale=True,
        )
    else:
        mapa = folium.Map(location=centro, zoom_start=zoom_inicial, tiles=tiles, control_scale=True)

    # Capa 1: Mapa de calor
    if mostrar_calor and not df_espacial.empty:
        capa_calor = folium.FeatureGroup(name="Capa 1: Mapa de Calor (Vía Pública)", show=True)
        muestra = df_espacial.sample(n=10000, random_state=42) if len(df_espacial) > 10000 else df_espacial
        puntos = muestra[["latitud", "longitud"]].dropna().values.tolist()
        if puntos:
            HeatMap(puntos, radius=13, blur=16, min_opacity=0.35, max_zoom=15).add_to(capa_calor)
        capa_calor.add_to(mapa)

    # Capa 3: Vista de zonas (Polígonos ZIP o Cuadrantes)
    if mostrar_zonas and not df_zonas.empty:
        capa_zonas = folium.FeatureGroup(name=f"Capa 3: Zonas ({modo_zona})", show=True)
        poligonos_zip = poligonos_zip or {}

        for _, row in df_zonas.iterrows():
            color, estado_lbl = _color_zona_mapa(row, criterio_color)
            pct_no_est_txt = f"{row['pct_no_esterilizados']:.1f}%" if pd.notna(row["pct_no_esterilizados"]) else "N/D"
            otras_txt = f" · Otras: {int(row['casos_otras_especies']):,}" if row.get("casos_otras_especies", 0) > 0 else ""

            if modo_zona.startswith("Cuadrantes") and "lat_min_celda" in df_zonas.columns:
                z_id = str(row["zona_id"])
                es_foco = zona_enfocada == z_id
                popup_html = (
                    f"<div style='font-family:sans-serif;font-size:12px;min-width:215px'>"
                    f"<b>Ranking #{int(row['ranking'])} — {html.escape(z_id)}</b><br>"
                    f"ZIP principal: <b>{html.escape(str(row['zip_principal']))}</b><br>"
                    f"Índice Prioridad: <b>{row['indice_prioridad']:.1f}/100</b> ({html.escape(estado_lbl)})<br>"
                    f"Casos: <b>{int(row['total_casos']):,}</b> (DOG: {int(row['casos_perros']):,} · CAT: {int(row['casos_gatos']):,}{otras_txt})<br>"
                    f"Sin esterilizar: <b>{pct_no_est_txt}</b><br>"
                    f"Vulnerables: <b>{row['pct_vulnerables']:.1f}%</b><br>"
                    f"Distancia media: <b>{row['distancia_media_km']:.2f} km</b><br>"
                    f"Cruce ref.: {html.escape(str(row['cruce_referencia']))}"
                    f"</div>"
                )
                folium.Rectangle(
                    bounds=[
                        [float(row["lat_min_celda"]), float(row["lon_min_celda"])],
                        [float(row["lat_max_celda"]), float(row["lon_max_celda"])],
                    ],
                    color="#FACC15" if es_foco else color,
                    weight=3.5 if es_foco else 1.5,
                    fill=True,
                    fill_color=color,
                    fill_opacity=0.48 if es_foco else 0.30,
                    popup=folium.Popup(popup_html, max_width=290),
                    tooltip=f"#{int(row['ranking'])} {z_id} ({row['zip_principal']}) · Índice {row['indice_prioridad']:.1f}",
                ).add_to(capa_zonas)

                if mostrar_etiquetas_zonas and (int(row["ranking"]) <= 10 or es_foco):
                    folium.Marker(
                        location=[float(row["lat_centro"]), float(row["lon_centro"])],
                        icon=folium.DivIcon(
                            icon_size=(90, 22),
                            icon_anchor=(45, 11),
                            html=(
                                f"<div style='background:rgba(255,253,249,0.92);color:#3D405B;"
                                f"border:1.5px solid {color};border-radius:6px;padding:2px 6px;"
                                f"font-size:10.5px;font-weight:700;text-align:center;white-space:nowrap;"
                                f"box-shadow:0 2px 5px rgba(0,0,0,0.12);'>"
                                f"ZIP {int(row['ranking'])} {html.escape(z_id)}</div>"
                            ),
                        ),
                    ).add_to(capa_zonas)
            else:
                cp = str(row["codigo_postal"])
                es_foco = zona_enfocada == cp
                n_clin = int(row["clinicas_fisicas"])
                es_desierto = n_clin == 0
                popup_html = (
                    f"<div style='font-family:sans-serif;font-size:12px;min-width:220px'>"
                    f"<b>Ranking #{int(row['ranking'])} — Zona ZIP {html.escape(cp)}</b><br>"
                    f"Clínicas físicas en zona: <b>{n_clin}</b>"
                    + (" <span style='color:#EF4444;font-weight:700'>(DESIERTO VETERINARIO)</span>" if es_desierto else "")
                    + f"<br>Estado: <b>{html.escape(estado_lbl)}</b><br>"
                    f"Índice Prioridad: <b>{row['indice_prioridad']:.1f}/100</b><br>"
                    f"Casos: <b>{int(row['total_casos']):,}</b> (DOG: {int(row['casos_perros']):,} · CAT: {int(row['casos_gatos']):,}{otras_txt})<br>"
                    f"Sin esterilizar: <b>{pct_no_est_txt}</b><br>"
                    f"Vulnerables: <b>{row['pct_vulnerables']:.1f}%</b><br>"
                    f"Distancia media: <b>{row['distancia_media_km']:.2f} km</b>"
                    f"</div>"
                )

                coords_poly = poligonos_zip.get(cp)
                if coords_poly and len(coords_poly) >= 3:
                    folium.Polygon(
                        locations=coords_poly,
                        color="#FACC15" if es_foco else color,
                        weight=3.8 if es_foco else 2.2,
                        fill=True,
                        fill_color=color,
                        fill_opacity=0.40 if es_foco else 0.24,
                        popup=folium.Popup(popup_html, max_width=300),
                        tooltip=f"Zona ZIP {cp} · {estado_lbl} · Índice {row['indice_prioridad']:.1f}",
                    ).add_to(capa_zonas)
                else:
                    radio = float(np.clip(12 + np.sqrt(row["total_casos"]) * 0.28, 14, 34))
                    folium.CircleMarker(
                        location=[float(row["lat_centro"]), float(row["lon_centro"])],
                        radius=radio,
                        color="#FACC15" if es_foco else color,
                        weight=3.0 if es_foco else 2.2,
                        fill=True,
                        fill_color=color,
                        fill_opacity=0.35,
                        popup=folium.Popup(popup_html, max_width=300),
                        tooltip=f"Zona ZIP {cp} · {estado_lbl} · Índice {row['indice_prioridad']:.1f}",
                    ).add_to(capa_zonas)

                if mostrar_etiquetas_zonas:
                    badge_desierto = " · DESIERTO" if es_desierto else ""
                    folium.Marker(
                        location=[float(row["lat_centro"]), float(row["lon_centro"])],
                        icon=folium.DivIcon(
                            icon_size=(125, 24),
                            icon_anchor=(62, 12),
                            html=(
                                f"<div style='background:rgba(15,23,42,0.85);color:#F8FAFC;"
                                f"border:1.5px solid {color};border-radius:6px;padding:2px 6px;"
                                f"font-size:10.5px;font-weight:700;text-align:center;white-space:nowrap;'>"
                                f"ZIP {html.escape(cp)}{badge_desierto}</div>"
                            ),
                        ),
                    ).add_to(capa_zonas)
        capa_zonas.add_to(mapa)

    # Capa 2: Servicios veterinarios con capas e iconos diferenciados por categoría
    if mostrar_clinicas and not df_clinicas.empty:
        grupos_cat = {
            "Clínica Veterinaria": folium.FeatureGroup(name="Servicios: Clínicas Veterinarias", show=True),
            "ONG / Sin Fines de Lucro": folium.FeatureGroup(name="Servicios: ONGs / Sin Fines de Lucro", show=True),
            "Unidad Móvil": folium.FeatureGroup(name="Servicios: Unidades Móviles", show=True),
        }
        conteos_cat = {k: 0 for k in grupos_cat}

        for _, srv in df_clinicas.iterrows():
            cat = str(srv.get("categoria_servicio", "Clínica Veterinaria"))
            ambito = str(srv.get("ambito", "Long Beach"))
            estilo = ESTILO_SERVICIO_VET.get(
                (cat, ambito),
                ESTILO_SERVICIO_VET[("Clínica Veterinaria", "Long Beach")],
            )

            # Formatear distrito municipal si existe (aplica dentro de Long Beach)
            dist_val = srv.get("distrito_municipal", np.nan)
            dist_txt = f"Distrito {int(dist_val)}" if pd.notna(dist_val) else "Zona Externa"
            desc_srv = str(srv.get("descripcion_servicio", estilo["desc"]))

            popup_html = (
                f"<div style='font-family:sans-serif;font-size:12px;min-width:220px;max-width:280px'>"
                f"<div style='font-weight:700;font-size:13px;margin-bottom:4px'>{html.escape(str(srv['nombre_clinica']))}</div>"
                f"<div style='color:#0284C7;font-weight:600;margin-bottom:4px'>{html.escape(estilo['etiqueta'])}</div>"
                f"<div style='margin-bottom:6px;color:#334155'>{html.escape(desc_srv)}</div>"
                f"<b>Ámbito:</b> {html.escape(ambito)} ({html.escape(str(srv.get('ciudad', 'N/D')))})<br>"
                f"<b>Dirección:</b> {html.escape(str(srv.get('direccion_sitio', 'N/D')))}<br>"
                f"<b>ZIP:</b> {html.escape(str(srv.get('codigo_postal', 'N/D')))} · <b>{html.escape(dist_txt)}</b><br>"
                f"<b>Teléfono:</b> {html.escape(str(srv.get('telefono', 'N/D')))}<br>"
                f"<span style='font-size:10.5px;color:#64748B'>Fuente: {html.escape(str(srv.get('fuente_datos', 'N/D')))}</span>"
                f"</div>"
            )

            grupo_destino = grupos_cat.get(cat, grupos_cat["Clínica Veterinaria"])
            folium.Marker(
                location=[float(srv["latitud"]), float(srv["longitud"])],
                icon=folium.Icon(color=estilo["color"], icon=estilo["icon"], prefix="fa"),
                popup=folium.Popup(popup_html, max_width=300),
                tooltip=f"{srv['nombre_clinica']} ({cat} · {srv.get('ciudad', ambito)})",
            ).add_to(grupo_destino)
            conteos_cat[cat] = conteos_cat.get(cat, 0) + 1

        for cat, grupo in grupos_cat.items():
            if conteos_cat.get(cat, 0) > 0:
                grupo.add_to(mapa)

    # Añadir interruptor nativo de capas, pero solo si el mapa base es OpenStreetMap (no Esri)
    if tiles == "OpenStreetMap":
        folium.LayerControl(collapsed=True).add_to(mapa)
    return mapa


def calcular_estadisticas_distancia_dinamicas(df_esp: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Calcula tabla de tramos de distancia y pruebas Chi2 sobre el subconjunto filtrado."""
    if df_esp.empty:
        return pd.DataFrame(), pd.DataFrame()

    df = df_esp.copy()
    df["rango_distancia"] = pd.cut(
        df["distancia_clinica_km"],
        bins=[-0.001, 0.75, 1.5, 2.5, 50.0],
        labels=["< 0.75 km", "0.75 - 1.5 km", "1.5 - 2.5 km", "> 2.5 km"],
    )
    tabla = df.groupby("rango_distancia", observed=False, as_index=False).agg(
        total_casos=("id_canil", "count"),
        pct_no_esterilizados=("esta_esterilizado", lambda s: float((1.0 - s.mean()) * 100.0) if s.notna().any() else np.nan),
        pct_vulnerables=("es_vulnerable", lambda s: float(s.mean() * 100.0)),
        pct_graves=("es_grave", lambda s: float(s.mean() * 100.0)),
        tasa_supervivencia_pct=("sobrevivio", lambda s: float(s.mean() * 100.0) if s.notna().any() else np.nan),
    ).round(2)

    extremos = df[(df["distancia_clinica_km"] < 0.75) | (df["distancia_clinica_km"] > 2.5)].copy()
    extremos["grupo_dist"] = np.where(extremos["distancia_clinica_km"] > 2.5, "> 2.5 km", "< 0.75 km")

    pruebas = []
    for col, nombre in [
        ("sobrevivio", "Supervivencia"),
        ("es_grave", "Condición grave al ingreso"),
        ("es_vulnerable", "Vulnerabilidad clínica"),
        ("esta_esterilizado", "Tasa de esterilización"),
    ]:
        sub = extremos.dropna(subset=[col])
        ct = pd.crosstab(sub["grupo_dist"], sub[col]) if not sub.empty else pd.DataFrame()
        if ct.shape == (2, 2):
            chi2_val, p_val = chi2_2x2(ct)
            tasas = sub.groupby("grupo_dist")[col].mean() * 100.0
            pruebas.append({
                "Indicador": nombre,
                "< 0.75 km (%)": round(float(tasas.get("< 0.75 km", np.nan)), 2),
                "> 2.5 km (%)": round(float(tasas.get("> 2.5 km", np.nan)), 2),
                "Diferencia (pp)": round(float(tasas.get("> 2.5 km", 0) - tasas.get("< 0.75 km", 0)), 2),
                "Chi²": round(chi2_val, 2),
                "p-valor": f"{p_val:.2e}",
            })
    return tabla, pd.DataFrame(pruebas)


def calcular_field_vs_otc_seguro(df_demo: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compara canales FIELD vs OTC de forma segura ante filtros restrictivos."""
    fo = df_demo[df_demo["subtipo_ingreso"].isin(["FIELD", "OTC"])].copy()
    if fo.empty:
        return pd.DataFrame(), pd.DataFrame()

    resumen = fo.groupby("subtipo_ingreso", as_index=False).agg(
        total_casos=("id_canil", "count"),
        pct_no_esterilizados=("esta_esterilizado", lambda s: float((1.0 - s.mean()) * 100.0) if s.notna().any() else np.nan),
        pct_vulnerables=("es_vulnerable", lambda s: float(s.mean() * 100.0)),
        pct_herido_o_enfermo=("es_herido_o_enfermo", lambda s: float(s.mean() * 100.0)),
        pct_graves=("es_grave", lambda s: float(s.mean() * 100.0)),
        estancia_mediana_dias=("duracion_estancia", "median"),
        tasa_supervivencia_pct=("sobrevivio", lambda s: float(s.mean() * 100.0) if s.notna().any() else np.nan),
    ).round(2)

    pruebas = []
    for col, nombre in [("es_grave", "Cuadros graves"), ("es_vulnerable", "Vulnerabilidad clínica"), ("sobrevivio", "Supervivencia")]:
        sub = fo.dropna(subset=[col])
        ct = pd.crosstab(sub["subtipo_ingreso"], sub[col]) if not sub.empty else pd.DataFrame()
        if ct.shape == (2, 2):
            chi2_val, p_val = chi2_2x2(ct)
            pruebas.append({"Contraste FIELD vs OTC": nombre, "Chi²": round(chi2_val, 2), "p-valor": f"{p_val:.2e}"})
    return resumen, pd.DataFrame(pruebas)


def estilizar_plotly(fig: go.Figure, paleta: dict, altura: int = 380) -> go.Figure:
    """Aplica la paleta de colores y el tema activo a las figuras de Plotly."""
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
        title=dict(font=dict(color=paleta["text"])),
        legend=dict(font=dict(color=paleta["text"])),
        height=altura,
        margin=dict(l=20, r=20, t=48, b=25),
    )
    fig.update_xaxes(title_font=dict(color=paleta["text"]), tickfont=dict(color=paleta["text"]))
    fig.update_yaxes(title_font=dict(color=paleta["text"]), tickfont=dict(color=paleta["text"]))
    
    return fig


def main_ui() -> None:
    """Renderiza la interfaz principal de SIDECAN con filtro multiespecie."""
    if not datos_procesados_disponibles():
        st.title("🐾 SIDECAN")
        st.warning("No se encontraron los archivos procesados en `SIDECAN/data/`.")
        if st.button("Generar datasets multiespecie ahora", type="primary"):
            with st.spinner("Ejecutando limpieza multiespecie..."):
                pipeline.main()
            st.rerun()
        return

    datos = cargar_datos_app()
    df_esp_all = datos["espacial"]
    df_demo_all = datos["demografico"]
    df_dir_vet = datos["directorio_vet"]
    # Sedes físicas dentro de Long Beach para el conteo oficial base
    df_clinicas_lb = df_dir_vet[
        (df_dir_vet["ambito"] == "Long Beach") & (df_dir_vet["es_sede_fisica"])
    ].copy()

    # Ordena las especies disponibles por volumen para facilitar la selección al usuario
    especies_ordenadas = df_demo_all["especie_es"].value_counts().index.tolist()
    default_inicial = [e for e in ESPECIES_INICIALES if e in especies_ordenadas]
    if "especies_sel" not in st.session_state:
        st.session_state["especies_sel"] = default_inicial

    # ==================== BARRA LATERAL ====================
    with st.sidebar:
        st.markdown("## 🐾 SIDECAN")
        modo_oscuro = st.toggle("Modo oscuro", value=False)
        paleta = aplicar_tema_css(modo_oscuro)

        st.divider()
        st.subheader("Filtros de Exploración")
        busqueda = st.text_input(
            "Buscar cruce, ZIP o clínica",
            placeholder="Ej. 90810, ATLANTIC, UPTOWN...",
        )

        # Botones rápidos de selección de especies + multiselect (Perros y Gatos por defecto)
        st.markdown("**Especies animales**")
        b_sp1, b_sp2 = st.columns(2)
        if b_sp1.button("Perros y Gatos", use_container_width=True):
            st.session_state["especies_sel"] = default_inicial
        if b_sp2.button("Todas", use_container_width=True):
            st.session_state["especies_sel"] = especies_ordenadas

        especies_sel = st.multiselect(
            "Mostrar únicamente seleccionadas",
            options=especies_ordenadas,
            key="especies_sel",
            help="Por defecto inicia en Perros y Gatos. Puedes agregar conejos, aves, reptiles, etc.",
        )

        anio_min = int(df_demo_all["anio_ingreso"].min())
        anio_max = int(df_demo_all["anio_ingreso"].max())
        rango_anios = st.slider("Rango de años", anio_min, anio_max, (anio_min, anio_max))

        canales_disp = sorted(df_demo_all["subtipo_ingreso"].dropna().unique().tolist())
        canales = st.multiselect("Canal de ingreso", canales_disp, default=canales_disp)

        condicion = st.selectbox("Condición clínica", ["Todas", "Solo Vulnerables", "Solo Cuadros Graves"])
        estado_repro = st.selectbox("Estado reproductivo", ["Todos", "Sin Esterilizar", "Esterilizados"])

        st.divider()
        st.subheader("Cobertura Externa (Distancia)")
        incluir_periferia_dist = st.toggle(
            "Incluir clínicas de las afueras en cálculo de distancia",
            value=False,
            help="Desactivado mide distancia solo a clínicas dentro de Long Beach (índice municipal). Activado incluye Signal Hill, Carson, Bellflower, Cerritos, Seal Beach, etc.",
        )

        st.divider()
        st.subheader("Calibrador Índice Zonal (0–100)")
        perfil = st.selectbox("Perfil de priorización", list(PERFILES_PESOS.keys()), index=0)
        base_w = PERFILES_PESOS[perfil] or (20, 30, 20, 30)

        disabled_sliders = perfil != "Personalizado"
        w_den = st.slider("w1 · Densidad de casos", 0, 100, base_w[0], disabled=disabled_sliders)
        w_est = st.slider("w2 · % Sin esterilizar", 0, 100, base_w[1], disabled=disabled_sliders)
        w_vul = st.slider("w3 · % Vulnerables", 0, 100, base_w[2], disabled=disabled_sliders)
        w_dist = st.slider("w4 · Distancia a clínica", 0, 100, base_w[3], disabled=disabled_sliders)

        pesos = normalizar_pesos_desde_sliders(w_den, w_est, w_vul, w_dist)
        st.caption(
            f"Pesos activos: Densidad **{pesos['densidad']*100:.0f}%** · "
            f"Sin esterilizar **{pesos['no_esterilizados']*100:.0f}%** · "
            f"Vulnerabilidad **{pesos['vulnerables']*100:.0f}%** · "
            f"Distancia **{pesos['distancia']*100:.0f}%**"
        )

    # ==================== FILTRADO DINÁMICO ====================
    df_esp_f = aplicar_filtros(df_esp_all, especies_sel, rango_anios, canales, condicion, estado_repro, busqueda)
    df_demo_f = aplicar_filtros(df_demo_all, especies_sel, rango_anios, canales, condicion, estado_repro, busqueda)

    # Si el usuario activa el cálculo con periferia, recalcula Haversine en vivo sobre los registros filtrados
    if incluir_periferia_dist and not df_esp_f.empty:
        df_esp_f = recalcular_distancias_animales(df_esp_f, df_dir_vet, incluir_periferia=True)

    df_clinicas_ranking = (
        df_dir_vet[df_dir_vet["es_sede_fisica"]].copy()
        if incluir_periferia_dist
        else df_clinicas_lb
    )

    # ==================== HEADER Y KPIs ====================
    st.markdown(
        f"""
        <div class="sidecan-header">
            <div>
                <h1 class="sidecan-title">🐾 SIDECAN — Long Beach, CA</h1>
                <p class="sidecan-sub">Sistema de Integración de Datos, Estadística y Control Animal · Inteligencia Geoespacial y Cobertura Veterinaria</p>
            </div>
            <div class="sidecan-badge">
                {len(df_demo_f):,} registros ({len(especies_sel)} especies) · {len(df_esp_f):,} geolocalizados · {len(df_dir_vet)} servicios vet. (LB + Periferia)
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if df_demo_f.empty:
        st.warning("Ningún registro coincide con los filtros actuales. Selecciona al menos una especie o ajusta los filtros.")
        return

    # KPI #2 dinámico: si solo hay DOG/CAT muestra el clásico % Perros / % Gatos; si hay más, la especie dominante
    tipos_activos = set(df_demo_f["tipo_animal"].unique())
    if tipos_activos.issubset({"DOG", "CAT"}):
        pct_dog = (df_demo_f["tipo_animal"] == "DOG").mean() * 100.0
        pct_cat = (df_demo_f["tipo_animal"] == "CAT").mean() * 100.0
        kpi2_label, kpi2_val, kpi2_delta = "% Perros / % Gatos", f"{pct_dog:.1f}% / {pct_cat:.1f}%", None
    else:
        top_sp = df_demo_f["tipo_animal"].value_counts()
        dom_nombre = top_sp.index[0]
        dom_pct = (top_sp.iloc[0] / len(df_demo_f)) * 100.0
        kpi2_label = "Especies Activas"
        kpi2_val = f"{len(tipos_activos)} selecc."
        kpi2_delta = f"Mayor: {dom_nombre} ({dom_pct:.1f}%)"

    pct_no_est = (1.0 - df_demo_f["esta_esterilizado"].mean()) * 100.0 if df_demo_f["esta_esterilizado"].notna().any() else 0.0
    pct_vuln = df_demo_f["es_vulnerable"].mean() * 100.0
    pct_surv = df_demo_f["sobrevivio"].mean() * 100.0 if df_demo_f["sobrevivio"].notna().any() else 0.0
    dist_med = df_esp_f["distancia_clinica_km"].median() if not df_esp_f.empty else 0.0

    k1, k2, k3, k4, k5, k6 = st.columns(6)
    k1.metric("Rescates Filtrados", f"{len(df_demo_f):,}", f"{(len(df_demo_f)/len(df_demo_all))*100:.1f}% del total")
    k2.metric(kpi2_label, kpi2_val, kpi2_delta)
    k3.metric("Sin Esterilizar", f"{pct_no_est:.1f}%", "Sobre sexo conocido", delta_color="off")
    k4.metric("Condición Vulnerable", f"{pct_vuln:.1f}%")
    k5.metric("Supervivencia", f"{pct_surv:.1f}%")
    k6.metric("Dist. Mediana Clínica", f"{dist_med:.2f} km")

    min_cuad = 30 if len(df_esp_f) >= 2000 else max(2, len(df_esp_f) // 60)
    min_zip = 100 if len(df_esp_f) >= 2000 else max(3, len(df_esp_f) // 30)

    df_rank_cuad = calcular_ranking_cuadrantes(df_esp_f, pesos=pesos, min_casos=min_cuad) if not df_esp_f.empty else pd.DataFrame()
    df_rank_zip = calcular_ranking_zip(df_esp_f, df_clinicas_ranking, pesos=pesos, min_casos=min_zip) if not df_esp_f.empty else pd.DataFrame()

    # ==================== PESTAÑAS PRINCIPALES ====================
    tab_mapa, tab_cobertura, tab_rank, tab_eda, tab_visualizaciones = st.tabs([
        "🗺️ Mapa Interactivo",
        "🏥 Cobertura y Desiertos",
        "📊 Ranking Zonal",
        "🩺 Estadísticas y Salud",
        "✨ Visualizaciones",
    ])

    # -------------------- TAB 1: MAPA INTERACTIVO --------------------
    with tab_mapa:
        col_mapa, col_ctrl = st.columns([4.2, 1.15], gap="medium")

        with col_ctrl:
            st.markdown("#### Capas del Mapa")
            ver_calor = st.toggle("Capa 1: Mapa de Calor", value=True)
            ver_servicios = st.toggle("Capa 2: Servicios Veterinarios", value=True)

            # Subfiltros independientes por tipo de servicio y ámbito (LB vs. Afueras)
            st.markdown("**Filtrar servicios en mapa**")
            ver_privadas = st.checkbox("🏥🐾 Clínicas Veterinarias", value=True, disabled=not ver_servicios)
            ver_ongs = st.checkbox("🤝 ONGs / Sin Fines de Lucro", value=True, disabled=not ver_servicios)
            ver_moviles = st.checkbox("🚐 Unidades Móviles", value=True, disabled=not ver_servicios)
            ver_afueras = st.checkbox("🗺️ Incluir afueras de Long Beach", value=True, disabled=not ver_servicios)

            df_servicios_mapa = filtrar_servicios_veterinarios_mapa(
                df_dir_vet,
                ver_clinicas_privadas=ver_privadas,
                ver_ongs=ver_ongs,
                ver_moviles=ver_moviles,
                incluir_afueras=ver_afueras,
            )
            servicios_lb_resumen = (
                df_servicios_mapa.loc[df_servicios_mapa["ambito"] == "Long Beach"]
                if ver_servicios
                else df_servicios_mapa.iloc[0:0]
            )
            resumen_servicios = {
                "clinicas": int((servicios_lb_resumen["categoria_servicio"] == "Clínica Veterinaria").sum()),
                "ongs": int((servicios_lb_resumen["categoria_servicio"] == "ONG / Sin Fines de Lucro").sum()),
                "moviles": int((servicios_lb_resumen["categoria_servicio"] == "Unidad Móvil").sum()),
            }
            st.caption(f"Mostrando **{len(df_servicios_mapa)}** servicios veterinarios")

            ver_zonas = st.toggle("Capa 3: Vista de Zonas", value=True)
            modo_zona = st.radio(
                "Unidad de zonas",
                ["Zonas por Código Postal (Polígonos ZIP)", "Cuadrantes (~1.1 km)"],
                disabled=not ver_zonas,
            )
            criterio_color = st.selectbox(
                "Colorear zonas por",
                ["Índice de Prioridad (0–100)", "Cobertura Veterinaria (Desiertos)"],
                disabled=not ver_zonas,
            )
            ver_etiquetas_zonas = st.checkbox(
                "Mostrar etiquetas de zonas",
                value=True,
                disabled=not ver_zonas,
            )

            df_zonas_mapa = df_rank_cuad if modo_zona.startswith("Cuadrantes") else df_rank_zip
            col_id_zona = "zona_id" if modo_zona.startswith("Cuadrantes") else "codigo_postal"
            opciones_foco = ["Todas (Vista completa)"]
            if not df_zonas_mapa.empty:
                opciones_foco += df_zonas_mapa[col_id_zona].astype(str).tolist()
            zona_enfocada = st.selectbox(
                "Enfocar zona en el mapa",
                opciones_foco,
                disabled=not ver_zonas,
            )

            opcion_tiles = st.selectbox(
                "Mapa base",
                [
                    "Automático (tema)",
                    "Calles (OpenStreetMap)",
                    "Calles Detalladas (Esri)",
                    "Claro Minimalista (Esri)",
                    "Oscuro Minimalista (Esri)",
                ],
            )
            tiles_map = {
                "Automático (tema)": paleta["folium_tiles"],
                "Calles (OpenStreetMap)": "OpenStreetMap",
                "Calles Detalladas (Esri)": "Esri_Street",
                "Claro Minimalista (Esri)": "Esri_Light",
                "Oscuro Minimalista (Esri)": "Esri_Dark",
            }[opcion_tiles]

        poligonos_zip = (
            calcular_poligonos_zonas_zip(df_esp_f)
            if (ver_zonas and not modo_zona.startswith("Cuadrantes") and not df_esp_f.empty)
            else {}
        )
        mapa = construir_mapa_folium(
            df_espacial=df_esp_f,
            df_clinicas=df_servicios_mapa,
            df_zonas=df_zonas_mapa,
            modo_zona=modo_zona,
            mostrar_calor=ver_calor,
            mostrar_clinicas=ver_servicios,
            mostrar_zonas=ver_zonas,
            tiles=tiles_map,
            poligonos_zip=poligonos_zip,
            criterio_color=criterio_color,
            mostrar_etiquetas_zonas=ver_etiquetas_zonas,
            zona_enfocada=zona_enfocada,
        )
        mapa_html = mapa._repr_html_()

        with col_ctrl:
            st.download_button(
                "📥 Exportar HTML",
                data=(mapa_html + construir_leyenda_mapa_html(criterio_color, resumen_servicios)).encode("utf-8"),
                file_name="sidecan_mapa_interactivo.html",
                mime="text/html",
                width="stretch",
            )

        with col_mapa:
            if df_esp_f.empty:
                st.info("No hay coordenadas válidas en calle para el filtro seleccionado.")
            else:
                components.html(mapa_html, height=540, scrolling=False)
                st.markdown(
                    construir_leyenda_mapa_html(criterio_color, resumen_servicios),
                    unsafe_allow_html=True,
                )

        with st.container(border=True):
            st.markdown(
                "**Semáforo Índice Zonal (0–100):** "
                "❤️ **Alta (≥50)** · 💛 **Media (35–50)** · 💚 **Baja (<35)** &nbsp;|&nbsp; "
                f"**Top 3 Zonas Más Críticas ({modo_zona}):**"
            )
            if df_zonas_mapa.empty:
                st.info("No hay suficientes casos agrupados bajo los filtros actuales para calcular zonas.")
            else:
                top3 = df_zonas_mapa.head(3)
                cols_top = st.columns(3)
                for idx, (_, zr) in enumerate(top3.iterrows()):
                    titulo = (
                        f"#{int(zr['ranking'])} · {zr['zona_id']} (ZIP {zr['zip_principal']})"
                        if modo_zona.startswith("Cuadrantes")
                        else f"#{int(zr['ranking'])} · ZIP {zr['codigo_postal']} ({int(zr['clinicas_fisicas'])} clínicas)"
                    )
                    borde = _color_indice(zr["nivel_prioridad"], float(zr["indice_prioridad"]))
                    pct_ne_card = f"{zr['pct_no_esterilizados']:.1f}%" if pd.notna(zr["pct_no_esterilizados"]) else "N/D"
                    with cols_top[idx]:
                        st.markdown(
                            f"""
                            <div class="zone-card" style="border-left-color:{borde}">
                                <h4>{titulo} — Índice {zr['indice_prioridad']:.1f}</h4>
                                <p>Casos: <b>{int(zr['total_casos']):,}</b> · Sin esterilizar: <b>{pct_ne_card}</b> ·
                                Vulnerables: <b>{zr['pct_vulnerables']:.1f}%</b> · Dist.: <b>{zr['distancia_media_km']:.2f} km</b></p>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )

    # -------------------- TAB 2: COBERTURA Y DESIERTOS --------------------
    with tab_cobertura:
        df_cob_dist = calcular_cobertura_por_distrito(df_dir_vet)
        min_zip_cob = 50 if len(df_esp_f) >= 2000 else max(3, len(df_esp_f) // 40)
        df_cob_zip = calcular_cobertura_por_zona_zip(df_esp_f, df_dir_vet, min_casos=min_zip_cob)
        df_cob_per = calcular_resumen_periferia(df_dir_vet)

        dist_desiertos = df_cob_dist.loc[df_cob_dist["sedes_fisicas"] == 0, "distrito_etiqueta"].tolist()
        zips_desiertos = (
            df_cob_zip.loc[df_cob_zip["sedes_fisicas"] == 0, "codigo_postal"].tolist()
            if not df_cob_zip.empty
            else []
        )
        lb_total = df_dir_vet[df_dir_vet["ambito"] == "Long Beach"]
        per_total = df_dir_vet[df_dir_vet["ambito"] == "Afueras de Long Beach"]

        c_k1, c_k2, c_k3, c_k4 = st.columns(4)
        c_k1.metric(
            "Distritos Sin Cobertura",
            f"{len(dist_desiertos)} / 9",
            ", ".join(dist_desiertos) if dist_desiertos else "Ninguno",
            delta_color="inverse",
        )
        c_k2.metric(
            "Zonas ZIP Desierto",
            f"{len(zips_desiertos)}",
            ", ".join(zips_desiertos) if zips_desiertos else "Sin desiertos",
            delta_color="inverse",
        )
        c_k3.metric(
            "Servicios en Long Beach",
            f"{len(lb_total)}",
            f"{int((lb_total['categoria_servicio']=='Clínica Veterinaria').sum())} priv. · "
            f"{int((lb_total['categoria_servicio']=='ONG / Sin Fines de Lucro').sum())} ONG · "
            f"{int((lb_total['categoria_servicio']=='Unidad Móvil').sum())} móviles",
        )
        c_k4.metric(
            "Servicios en Afueras de LB",
            f"{len(per_total)}",
            f"{df_cob_per['ciudad'].nunique() if not df_cob_per.empty else 0} municipios limítrofes",
        )

        st.error(
            f"**Desiertos Veterinarios Detectados en Long Beach:** "
            f"Los **{', '.join(dist_desiertos)}** registran **0 clínicas veterinarias municipales**; "
            f"a nivel de zona postal, los sectores **{', '.join(zips_desiertos) if zips_desiertos else 'N/D'}** "
            f"carecen de sedes físicas y dependen de clínicas vecinas o jornadas móviles."
        )

        col_c1, col_c2 = st.columns(2)

        with col_c1:
            # Gráfico de barras apiladas por Distrito Municipal (D1–D9)
            dist_melt = df_cob_dist.melt(
                id_vars=["distrito_etiqueta", "estado_cobertura", "total_servicios"],
                value_vars=["clinicas_privadas", "ongs", "unidades_moviles"],
                var_name="Tipo de Servicio",
                value_name="Cantidad",
            )
            dist_melt["Tipo de Servicio"] = dist_melt["Tipo de Servicio"].map({
                "clinicas_privadas": "Clínica Veterinaria",
                "ongs": "ONG / Sin Fines de Lucro",
                "unidades_moviles": "Unidad Móvil",
            })
            fig_dist_cob = px.bar(
                dist_melt,
                x="distrito_etiqueta",
                y="Cantidad",
                color="Tipo de Servicio",
                color_discrete_map={
                    "Clínica Veterinaria": "#3B82F6",
                    "ONG / Sin Fines de Lucro": "#22C55E",
                    "Unidad Móvil": "#F97316",
                },
                title="Cobertura Veterinaria por Distrito Municipal (D1–D9)",
                labels={"distrito_etiqueta": "Distrito Municipal", "Cantidad": "N° de Servicios"},
            )
            # Añadir etiqueta visible "DESIERTO (0)" sobre distritos sin cobertura
            for _, dr in df_cob_dist[df_cob_dist["sedes_fisicas"] == 0].iterrows():
                fig_dist_cob.add_annotation(
                    x=dr["distrito_etiqueta"],
                    y=0.4,
                    text="DESIERTO (0)",
                    showarrow=False,
                    font=dict(color="#EF4444", size=11, weight="bold"),
                )
            st.plotly_chart(estilizar_plotly(fig_dist_cob, paleta, altura=400), width="stretch")

        with col_c2:
            if df_cob_zip.empty:
                st.info("Sin suficientes registros con código postal para evaluar cobertura por zona.")
            else:
                fig_zip_cob = px.bar(
                    df_cob_zip.iloc[::-1],
                    x="total_casos",
                    y="codigo_postal",
                    color="estado_cobertura",
                    color_discrete_map={
                        "❤️ Desierto Veterinario (0 sedes)": "#DC2626",
                        "🧡 Cobertura Crítica (1–2)": "#F59E0B",
                        "💛 Cobertura Moderada (3–4)": "#3B82F6",
                        "💚 Cobertura Alta (5+)": "#10B981",
                    },
                    orientation="h",
                    title="Demanda de Rescates vs. Cobertura Veterinaria por Zona (ZIP)",
                    labels={"total_casos": "Rescates Filtrados", "codigo_postal": "Zona ZIP", "estado_cobertura": "Estado"},
                    hover_data=["sedes_fisicas", "ongs", "unidades_moviles", "distancia_media_km", "casos_por_sede"],
                )
                fig_zip_cob.update_layout(title_font_size=15.5)
                st.plotly_chart(estilizar_plotly(fig_zip_cob, paleta, altura=400), width="stretch")

        st.markdown("#### Detalle por Distrito, Zona (ZIP) y Municipios Periféricos")
        t_c1, t_c2, t_c3 = st.columns([1.1, 1.3, 1.0])
        with t_c1:
            st.caption("Cobertura Municipal por Distrito (D1–D9)")
            st.dataframe(
                df_cob_dist[["distrito_etiqueta", "sedes_fisicas", "ongs", "unidades_moviles", "estado_cobertura"]],
                width="stretch",
                hide_index=True,
            )
        with t_c2:
            st.caption("Cobertura vs. Rescates por Código Postal (ZIP)")
            if not df_cob_zip.empty:
                st.dataframe(
                    df_cob_zip[["codigo_postal", "sedes_fisicas", "total_casos", "distancia_media_km", "estado_cobertura"]],
                    width="stretch",
                    hide_index=True,
                )
        with t_c3:
            st.caption("Apoyo Externo (Afueras de Long Beach)")
            if not df_cob_per.empty:
                st.dataframe(df_cob_per, width="stretch", hide_index=True)

    # -------------------- TAB 3: RANKING ZONAL --------------------
    with tab_rank:
        c_r1, c_r2 = st.columns([2, 1])
        unidad_r = c_r1.radio("Nivel de agrupación", ["Códigos Postales (ZIP)", "Cuadrantes (~1.1 km)"], horizontal=True)
        es_zip_r = unidad_r.startswith("Códigos")
        min_def = 100 if es_zip_r else 30
        min_max_val = max(5, min(300, len(df_esp_f) // 2)) if len(df_esp_f) > 10 else 5
        min_r = c_r2.slider("Mínimo de casos por zona", 1, max(min_max_val, min_def), min(min_def, max(1, len(df_esp_f) // 5)))

        df_r = (
            calcular_ranking_zip(df_esp_f, df_clinicas_ranking, pesos=pesos, min_casos=min_r)
            if es_zip_r
            else calcular_ranking_cuadrantes(df_esp_f, pesos=pesos, min_casos=min_r)
        )

        if df_r.empty:
            st.info("Reduce el mínimo de casos o amplía los filtros para visualizar el ranking.")
        else:
            etiqueta_col = "codigo_postal" if es_zip_r else "zona_id"
            df_r[etiqueta_col] = df_r[etiqueta_col].astype(str)
            df_plot = df_r.head(25).iloc[::-1]

            col_g1, col_g2 = st.columns(2)
            with col_g1:
                fig_bar = px.bar(
                    df_plot,
                    x="indice_prioridad",
                    y=etiqueta_col,
                    color="nivel_prioridad",
                    color_discrete_map=COLOR_NIVEL,
                    orientation="h",
                    title=f"Prioridad Zonal (Top {len(df_plot)}) — Escala 0–100",
                    labels={"indice_prioridad": "Índice de Prioridad (0–100)", etiqueta_col: "Zona", "nivel_prioridad": "Prioridad"},
                    hover_data=["total_casos", "pct_no_esterilizados", "pct_vulnerables", "distancia_media_km"],
                )
                st.plotly_chart(estilizar_plotly(fig_bar, paleta, altura=460), width="stretch")

            with col_g2:
                if df_r["pct_no_esterilizados"].notna().any():
                    hover_extra = ["clinicas_fisicas", "total_casos"] if es_zip_r else ["zip_principal", "cruce_referencia", "total_casos"]
                    fig_scat = px.scatter(
                        df_r.dropna(subset=["pct_no_esterilizados"]),
                        x="distancia_media_km",
                        y="pct_no_esterilizados",
                        size="total_casos",
                        color="indice_prioridad",
                        color_continuous_scale="RdYlGn_r",
                        hover_name=etiqueta_col,
                        hover_data=hover_extra,
                        title="Matriz: Aislamiento Geográfico vs. Déficit Reproductivo",
                        labels={
                            "distancia_media_km": "Distancia Media a Clínica (km)",
                            "pct_no_esterilizados": "% Sin Esterilizar",
                            "indice_prioridad": "Índice",
                        },
                    )
                    st.plotly_chart(estilizar_plotly(fig_scat, paleta, altura=460), width="stretch")
                else:
                    st.info("Las especies seleccionadas no cuentan con registro de esterilización para graficar la matriz reproductiva.")

            st.dataframe(df_r, width="stretch", hide_index=True)

    # -------------------- TAB 4: ESTADÍSTICAS Y SALUD --------------------
    with tab_eda:
        # Gráfica adicional cuando hay múltiples especies seleccionadas fuera de solo DOG/CAT
        if len(especies_sel) > 1 or not set(df_demo_f["tipo_animal"].unique()).issubset({"DOG", "CAT"}):
            res_sp = (
                df_demo_f.groupby("especie_es", as_index=False)
                .agg(
                    total_casos=("id_canil", "count"),
                    pct_vulnerables=("es_vulnerable", lambda s: float(s.mean() * 100.0)),
                    tasa_supervivencia_pct=("sobrevivio", lambda s: float(s.mean() * 100.0) if s.notna().any() else 0.0),
                )
                .sort_values("total_casos", ascending=True)
            )
            fig_sp = px.bar(
                res_sp,
                x="total_casos",
                y="especie_es",
                color="tasa_supervivencia_pct",
                color_continuous_scale="Tealgrn",
                orientation="h",
                title="Distribución de Rescates y Supervivencia por Especie Seleccionada",
                labels={"total_casos": "Registros", "especie_es": "Especie", "tasa_supervivencia_pct": "Supervivencia (%)"},
                hover_data=["pct_vulnerables"],
            )
            st.plotly_chart(estilizar_plotly(fig_sp, paleta, altura=300), width="stretch")

        c_e1, c_e2 = st.columns(2)

        with c_e1:
            solo_completos = st.checkbox("Estacionalidad sobre años calendario completos (2017–2025)", value=True)
            df_est = df_demo_f[df_demo_f["anio_ingreso"] <= 2025] if solo_completos else df_demo_f
            if df_est.empty:
                st.info("Sin registros para estacionalidad con los filtros actuales.")
            else:
                # Construye dinámicamente las series mensuales según las especies seleccionadas
                piv_sp = (
                    df_est.groupby(["mes_ingreso", "especie_es"])
                    .size()
                    .unstack(fill_value=0)
                    .reindex(range(1, 13), fill_value=0)
                )
                # Si hay muchas especies (>4), consolida las minoritarias en "Otras especies" para legibilidad
                if piv_sp.shape[1] > 4:
                    principales = [c for c in ["Perro (DOG)", "Gato (CAT)"] if c in piv_sp.columns]
                    otras_cols = [c for c in piv_sp.columns if c not in principales]
                    mensual = piv_sp[principales].copy()
                    if otras_cols:
                        mensual["Otras especies"] = piv_sp[otras_cols].sum(axis=1)
                else:
                    mensual = piv_sp.copy()

                crias_mes = df_est.groupby("mes_ingreso")["es_under_age"].sum().reindex(range(1, 13), fill_value=0)
                mensual["Crías / Bajo peso"] = crias_mes
                mensual = mensual.reset_index()
                mensual["Mes"] = mensual["mes_ingreso"].map(MESES_ES)

                cols_y = [c for c in mensual.columns if c not in ("mes_ingreso", "Mes")]
                fig_mes = px.line(
                    mensual,
                    x="Mes",
                    y=cols_y,
                    markers=True,
                    title="Estacionalidad Mensual de Ingresos y Camadas Vulnerables",
                    labels={"value": "Registros acumulados", "variable": "Indicador"},
                )
                fig_mes.add_vrect(
                    x0="Mar", x1="May", fillcolor="rgba(56, 189, 248, 0.16)", line_width=0,
                    annotation_text="Ventana preventiva", annotation_position="top left",
                )
                st.plotly_chart(estilizar_plotly(fig_mes, paleta, altura=380), width="stretch")

        with c_e2:
            tbl_clin = analizar_trazabilidad_clinica(df_demo_f).sort_values("tasa_supervivencia_pct", ascending=True)
            fig_cond = px.bar(
                tbl_clin,
                x="tasa_supervivencia_pct",
                y="grupo_condicion",
                color="estancia_mediana_dias",
                color_continuous_scale="Blues",
                orientation="h",
                title="Supervivencia (%) y Estancia Mediana según Condición de Ingreso",
                labels={
                    "tasa_supervivencia_pct": "Tasa de Supervivencia (%)",
                    "grupo_condicion": "Condición Clínica",
                    "estancia_mediana_dias": "Estancia Mediana (días)",
                },
                hover_data=["total_casos", "pct_adopcion", "pct_eutanasia"],
            )
            st.plotly_chart(estilizar_plotly(fig_cond, paleta, altura=380), width="stretch")

        c_e3, c_e4 = st.columns(2)

        with c_e3:
            res_fo, pruebas_fo = calcular_field_vs_otc_seguro(df_demo_f)
            if res_fo.empty:
                st.info("Selecciona canales FIELD y OTC para visualizar su comparativa.")
            else:
                fo_melt = res_fo.melt(
                    id_vars="subtipo_ingreso",
                    value_vars=["pct_herido_o_enfermo", "pct_graves", "tasa_supervivencia_pct"],
                    var_name="Métrica",
                    value_name="Porcentaje",
                )
                fo_melt["Métrica"] = fo_melt["Métrica"].map({
                    "pct_herido_o_enfermo": "% Herido / Enfermo",
                    "pct_graves": "% Cuadros Graves",
                    "tasa_supervivencia_pct": "% Supervivencia",
                })
                fig_fo = px.bar(
                    fo_melt,
                    x="Métrica",
                    y="Porcentaje",
                    color="subtipo_ingreso",
                    barmode="group",
                    title="Canal de Rescate: Vía Pública (FIELD) vs. Mostrador (OTC)",
                )
                st.plotly_chart(estilizar_plotly(fig_fo, paleta, altura=360), width="stretch")
                if not pruebas_fo.empty:
                    st.dataframe(pruebas_fo, width="stretch", hide_index=True)

        with c_e4:
            tbl_dist, pruebas_dist = calcular_estadisticas_distancia_dinamicas(df_esp_f)
            if tbl_dist.empty:
                st.info("Sin registros geolocalizados para analizar distancia vs. sanidad.")
            else:
                dist_melt = tbl_dist.melt(
                    id_vars="rango_distancia",
                    value_vars=["pct_no_esterilizados", "pct_vulnerables", "tasa_supervivencia_pct"],
                    var_name="Indicador",
                    value_name="Porcentaje",
                )
                dist_melt["Indicador"] = dist_melt["Indicador"].map({
                    "pct_no_esterilizados": "% Sin Esterilizar",
                    "pct_vulnerables": "% Vulnerables",
                    "tasa_supervivencia_pct": "% Supervivencia",
                })
                fig_dist = px.line(
                    dist_melt,
                    x="rango_distancia",
                    y="Porcentaje",
                    color="Indicador",
                    markers=True,
                    title="Impacto de la Distancia a Clínicas en Esterilización y Supervivencia",
                    labels={"rango_distancia": "Tramo de Distancia a Clínica Física"},
                )
                st.plotly_chart(estilizar_plotly(fig_dist, paleta, altura=360), width="stretch")
                if not pruebas_dist.empty:
                    st.dataframe(pruebas_dist, width="stretch", hide_index=True)

    # -------------------- TAB 5: VISUALIZACIONES GENERADAS --------------------
    with tab_visualizaciones:
        st.markdown("### Galería de visualizaciones")
        st.caption(
            "Gráficos complementarios del análisis espacial, las distancias y la prioridad zonal."
        )

        entregables_dir = BASE_DIR / "entregables_sic"
        graficos = [
            (
                "fig1_distancia_clinicas.png",
                "Distancia a clínicas veterinarias",
                "Distribución de distancias a la clínica física más cercana y las ocho clínicas "
                "que con mayor frecuencia aparecen como la más próxima.",
            ),
            (
                "fig2_espacial_especie.png",
                "Rescates, clínicas y distancia por especie",
                "Ubicación de rescates y clínicas físicas en Long Beach, junto con la comparación "
                "de distancias mínimas entre las especies presentes.",
            ),
            (
                "fig3_zips_metricas.png",
                "Distancia y esterilización por código postal",
                "Compara los códigos postales con mayor distancia mediana y mayor proporción de "
                "animales sin esterilizar.",
            ),
            (
                "fig4_ranking_prioridad.png",
                "Ranking de prioridad zonal",
                "Resume las zonas de mayor prioridad en cuadrantes y códigos postales, considerando "
                "el índice zonal y la cobertura veterinaria.",
            ),
        ]
        graficos_disponibles = [
            (nombre, titulo, descripcion, entregables_dir / nombre)
            for nombre, titulo, descripcion in graficos
            if (entregables_dir / nombre).is_file()
        ]
        graficos_faltantes = [
            titulo
            for nombre, titulo, _ in graficos
            if not (entregables_dir / nombre).is_file()
        ]

        if not graficos_disponibles:
            st.info(
                "Todavía no hay imágenes generadas. Ejecuta `main.py` para crear los gráficos "
                "en la carpeta `entregables_sic`."
            )
        else:
            if graficos_faltantes:
                st.info(
                    "Aún no se generaron todos los gráficos: "
                    + ", ".join(graficos_faltantes)
                    + ". Ejecuta `main.py` para actualizarlos."
                )

            for inicio in range(0, len(graficos_disponibles), 2):
                columnas_graficos = st.columns(2, gap="large")
                for columna, grafico in zip(
                    columnas_graficos,
                    graficos_disponibles[inicio : inicio + 2],
                ):
                    nombre, titulo, descripcion, ruta_imagen = grafico
                    with columna:
                        with st.container(border=True):
                            st.markdown(f"#### {titulo}")
                            st.caption(descripcion)
                            st.image(
                                str(ruta_imagen),
                                caption=nombre,
                                width="stretch",
                            )


if __name__ == "__main__":
    main_ui()
