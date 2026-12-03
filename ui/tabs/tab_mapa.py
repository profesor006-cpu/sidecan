"""
Pestaña 1 — Mapa Interactivo: controles de capas, visor Folium, exportación HTML
y tarjetas resumen del Top 3 de zonas más críticas.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from src.analisis_espacial import calcular_poligonos_zonas_zip
from ui.map_builder import (
    _color_indice,
    construir_leyenda_mapa_html,
    construir_mapa_folium,
    filtrar_servicios_veterinarios_mapa,
)


def render_tab_mapa(
    df_esp_f: pd.DataFrame,
    df_dir_vet: pd.DataFrame,
    df_rank_cuad: pd.DataFrame,
    df_rank_zip: pd.DataFrame,
    paleta: dict,
) -> None:
    """Renderiza el mapa interactivo multicapa, panel de control y Top 3 zonas críticas."""
    modo_oscuro = paleta["plotly_template"] == "plotly_dark"
    col_mapa, col_ctrl = st.columns([4.2, 1.15], gap="medium")

    # Panel lateral derecho de control de capas, filtros de servicios y mapa base
    with col_ctrl:
        st.markdown("#### Capas del Mapa")
        ver_calor = st.toggle("Capa 1: Mapa de Calor", value=True)
        ver_servicios = st.toggle("Capa 2: Servicios Veterinarios", value=True)

        # Subfiltros independientes por tipo de servicio y ámbito (Long Beach vs. Afueras)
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

        # Controles de la capa de zonas (unidad, criterio de color, etiquetas y enfoque)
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

        # Selector del estilo de mapa base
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

    # Cálculo de polígonos convex hull (solo cuando la vista activa es por ZIP) y render HTML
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

    # Botón de descarga del mapa completo con su leyenda HTML adjunta
    with col_ctrl:
        st.download_button(
            "📥 Exportar HTML",
            data=(
                mapa_html
                + construir_leyenda_mapa_html(
                    criterio_color,
                    resumen_servicios,
                    modo_oscuro=modo_oscuro,
                )
            ).encode("utf-8"),
            file_name="sidecan_mapa_interactivo.html",
            mime="text/html",
            width="stretch",
        )

    # Renderizado del mapa interactivo y su leyenda fija debajo del visor
    with col_mapa:
        if df_esp_f.empty:
            st.info("No hay coordenadas válidas en calle para el filtro seleccionado.")
        else:
            components.html(mapa_html, height=540, scrolling=False)
            st.markdown(
                construir_leyenda_mapa_html(
                    criterio_color,
                    resumen_servicios,
                    modo_oscuro=modo_oscuro,
                ),
                unsafe_allow_html=True,
            )

    # Tarjetas resumen con las 3 zonas más críticas de la unidad geográfica activa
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
