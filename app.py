"""
SIDECAN — Interfaz Web Interactiva (Streamlit + Folium + Plotly)
================================================================
Orquestador principal de la aplicación web. Configura la página, coordina la
carga de datos, la barra lateral de filtros, los KPIs superiores y el despacho
hacia las cinco pestañas modulares en ui/tabs/.
"""

from __future__ import annotations

# Librerías estándar y de datos
from pathlib import Path
import sys

import pandas as pd
import streamlit as st

# Asegura la resolución de importaciones locales desde la raíz del proyecto
BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

# Módulos analíticos y pipeline de generación de datos
from src.analisis_espacial import (
    calcular_ranking_cuadrantes,
    calcular_ranking_zip,
)
import main as pipeline

# Componentes modulares de interfaz (incluye re-exportaciones de compatibilidad)
from ui.config import ESPECIES_INICIALES
from ui.data_loader import (
    aplicar_filtros,
    cargar_datos_app,
    datos_procesados_disponibles,
    obtener_bases_con_distancia,
)
from ui.header import render_header, render_kpis
from ui.map_builder import (  # noqa: F401 (re-exportados para pruebas e importaciones externas)
    construir_leyenda_mapa_html,
    construir_mapa_folium,
    filtrar_servicios_veterinarios_mapa,
)
from ui.sidebar import render_sidebar
from ui.tabs.tab_cobertura import render_tab_cobertura
from ui.tabs.tab_estadisticas import render_tab_estadisticas
from ui.tabs.tab_mapa import render_tab_mapa
from ui.tabs.tab_ranking import render_tab_ranking
from ui.tabs.tab_visualizaciones import render_tab_visualizaciones

# Configuración inicial de la página en Streamlit (debe invocarse antes que cualquier otro widget)
st.set_page_config(
    page_title="SIDECAN — Inteligencia Geoespacial Veterinaria",
    page_icon="🐾",
    layout="wide",
    initial_sidebar_state="expanded",
)


def main_ui() -> None:
    """Orquesta el flujo completo de la interfaz principal de SIDECAN."""
    # Si faltan datasets procesados, ofrece ejecutar el pipeline directamente desde la UI
    if not datos_procesados_disponibles():
        st.title("🐾 SIDECAN")
        st.warning("No se encontraron los archivos procesados en `data/`.")
        if st.button("Generar datasets multiespecie ahora", type="primary"):
            with st.spinner("Ejecutando limpieza multiespecie..."):
                pipeline.main()
            st.rerun()
        return

    # Carga inicial desde caché de Streamlit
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
    filtros = render_sidebar(df_demo_all, especies_ordenadas, default_inicial)
    paleta = filtros["paleta"]
    busqueda = filtros["busqueda"]
    especies_sel = filtros["especies_sel"]
    rango_anios = filtros["rango_anios"]
    canales = filtros["canales"]
    condicion = filtros["condicion"]
    estado_repro = filtros["estado_repro"]
    incluir_periferia_dist = filtros["incluir_periferia_dist"]
    pesos = filtros["pesos"]

    # ==================== FILTRADO DINÁMICO ====================
    # Recalcula distancias y sincroniza clínica más cercana ANTES de aplicar búsqueda textual
    df_esp_base, df_demo_base = obtener_bases_con_distancia(incluir_periferia_dist)
    df_esp_f = aplicar_filtros(df_esp_base, especies_sel, rango_anios, canales, condicion, estado_repro, busqueda)
    df_demo_f = aplicar_filtros(df_demo_base, especies_sel, rango_anios, canales, condicion, estado_repro, busqueda)

    df_clinicas_ranking = (
        df_dir_vet[df_dir_vet["es_sede_fisica"]].copy()
        if incluir_periferia_dist
        else df_clinicas_lb
    )

    # ==================== HEADER Y KPIs ====================
    render_header(df_demo_f, df_esp_f, df_dir_vet, especies_sel)

    if df_demo_f.empty and df_esp_f.empty:
        st.warning("Ningún registro coincide con los filtros actuales. Selecciona al menos una especie y un canal, o ajusta los filtros.")
        return

    render_kpis(df_demo_f, df_demo_all, df_esp_f)

    # Umbrales mínimos adaptativos según el volumen de datos filtrados
    min_cuad = 30 if len(df_esp_f) >= 2000 else max(2, len(df_esp_f) // 60)
    min_zip = 100 if len(df_esp_f) >= 2000 else max(3, len(df_esp_f) // 30)

    # Cálculo previo de rankings zonales compartidos entre el mapa y la pestaña de ranking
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

    # --------------------  MAPA INTERACTIVO --------------------
    with tab_mapa:
        render_tab_mapa(df_esp_f, df_dir_vet, df_rank_cuad, df_rank_zip, paleta)

    # -------------------- COBERTURA Y DESIERTOS --------------------
    with tab_cobertura:
        render_tab_cobertura(df_esp_f, df_dir_vet, paleta, incluir_periferia_dist=incluir_periferia_dist)

    # --------------------  RANKING ZONAL --------------------
    with tab_rank:
        render_tab_ranking(df_esp_f, df_clinicas_ranking, pesos, paleta)

    # --------------------ESTADÍSTICAS Y SALUD --------------------
    with tab_eda:
        render_tab_estadisticas(df_demo_f, df_esp_f, especies_sel, paleta, rango_anios=rango_anios)

    # --------------------  VISUALIZACIONES GENERADAS --------------------
    with tab_visualizaciones:
        render_tab_visualizaciones(BASE_DIR)


if __name__ == "__main__":
    main_ui()
