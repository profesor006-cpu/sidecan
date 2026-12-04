"""
Pestaña 1 — Mapa Interactivo: controles de capas, visor Folium, exportación HTML
y tarjetas resumen del Top 3 de zonas más críticas.
"""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from ui.data_loader import calcular_poligonos_zonas_zip_cached
from ui.map_builder import (
    _color_indice,
    construir_leyenda_mapa_html,
    construir_mapa_folium,
    exportar_mapa_html_completo,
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
        if ver_calor and len(df_esp_f) > 10000:
            st.caption(f"Mapa de calor muestreado a 10,000 de {len(df_esp_f):,} puntos.")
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
        df_servicios_visibles = df_servicios_mapa if ver_servicios else df_servicios_mapa.iloc[0:0]
        resumen_servicios = {
            "clinicas": int((df_servicios_visibles["categoria_servicio"] == "Clínica Veterinaria").sum()),
            "ongs": int((df_servicios_visibles["categoria_servicio"] == "ONG / Sin Fines de Lucro").sum()),
            "moviles": int((df_servicios_visibles["categoria_servicio"] == "Unidad Móvil").sum()),
        }
        titulo_resumen = (
            "Resumen operativo · Servicios visibles (Long Beach + Afueras)"
            if ver_afueras
            else "Resumen operativo · Servicios visibles (Solo Long Beach)"
        )
        if ver_servicios:
            st.caption(f"Mostrando **{len(df_servicios_visibles)}** servicios veterinarios")
        else:
            st.caption("Capa de servicios desactivada (**0** visibles)")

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

    # Cálculo cacheado de polígonos convex hull (solo cuando la vista activa es por ZIP)
    poligonos_zip = (
        calcular_poligonos_zonas_zip_cached(df_esp_f)
        if (ver_zonas and not modo_zona.startswith("Cuadrantes") and not df_esp_f.empty)
        else {}
    )
    zona_foco_efectiva = zona_enfocada if ver_zonas else "Todas (Vista completa)"
    mapa = construir_mapa_folium(
        df_espacial=df_esp_f,
        df_clinicas=df_servicios_visibles,
        df_zonas=df_zonas_mapa,
        modo_zona=modo_zona,
        mostrar_calor=ver_calor,
        mostrar_clinicas=ver_servicios,
        mostrar_zonas=ver_zonas,
        tiles=tiles_map,
        poligonos_zip=poligonos_zip,
        criterio_color=criterio_color,
        mostrar_etiquetas_zonas=ver_etiquetas_zonas,
        zona_enfocada=zona_foco_efectiva,
    )
    leyenda_html = construir_leyenda_mapa_html(
        criterio_color=criterio_color,
        resumen_servicios=resumen_servicios,
        modo_oscuro=modo_oscuro,
        modo_zona=modo_zona,
        titulo_resumen=titulo_resumen,
    )

    # Botón de descarga del mapa HTML5 completo con su leyenda adjunta
    with col_ctrl:
        html_exportado = (
            exportar_mapa_html_completo(mapa, leyenda_html, modo_oscuro=modo_oscuro)
            if not df_esp_f.empty
            else ""
        )
        st.download_button(
            "📥 Exportar HTML",
            data=html_exportado.encode("utf-8"),
            file_name="sidecan_mapa_interactivo.html",
            mime="text/html",
            width="stretch",
            disabled=df_esp_f.empty,
        )

    # Renderizado del mapa interactivo mediante st.iframe y leyenda adaptada debajo
    with col_mapa:
        if df_esp_f.empty:
            st.info("No hay coordenadas válidas en calle para el filtro seleccionado.")
        else:
            st.iframe(mapa.get_root().render(), width="stretch", height=540)
            st.markdown(leyenda_html, unsafe_allow_html=True)

    # Tarjetas resumen con las 3 zonas más críticas de la unidad geográfica activa
    es_cuad = modo_zona.startswith("Cuadrantes")
    umbral_alto = 50.0 if es_cuad else 55.0
    texto_umbral = (
        "🔴 **Alta (≥50)** · 🟡 **Media (35–50)** · 🟢 **Baja (<35)**"
        if es_cuad
        else "🔴 **Alta (≥55)** · 🟡 **Media (35–55)** · 🟢 **Baja (<35)**"
    )
    with st.container(border=True):
        st.markdown(
            f"**Semáforo Índice Zonal (0–100):** {texto_umbral} &nbsp;|&nbsp; "
            f"**Top 3 Zonas Más Críticas ({html.escape(modo_zona)}):**"
        )
        if not es_cuad and not df_esp_f.empty:
            n_sin_zip = int(df_esp_f["codigo_postal_extraido"].isna().sum())
            if n_sin_zip > 0:
                st.caption(
                    f"ℹ️ {n_sin_zip:,} de {len(df_esp_f):,} rescates geolocalizados no tienen ZIP extraído y se excluyen de la capa ZIP (usa Cuadrantes para el 100%)."
                )
        if df_zonas_mapa.empty:
            st.info("No hay suficientes casos agrupados bajo los filtros actuales para calcular zonas.")
        else:
            if len(df_zonas_mapa) == 1:
                st.info("Solo hay 1 zona comparable con el filtro actual; el Índice Min-Max es relativo (0.0) y requiere ≥2 zonas para diferenciar prioridades.")
            top3 = df_zonas_mapa.head(3)
            cols_top = st.columns(3)
            for idx, (_, zr) in enumerate(top3.iterrows()):
                titulo = (
                    f"#{int(zr['ranking'])} · {zr['zona_id']} (ZIP {zr['zip_principal']})"
                    if es_cuad
                    else f"#{int(zr['ranking'])} · ZIP {zr['codigo_postal']} ({int(zr['clinicas_fisicas'])} clínicas)"
                )
                borde = _color_indice(zr["nivel_prioridad"], float(zr["indice_prioridad"]), umbral_alto=umbral_alto)
                pct_ne_card = f"{zr['pct_no_esterilizados']:.1f}%" if pd.notna(zr["pct_no_esterilizados"]) else "N/D"
                with cols_top[idx]:
                    st.markdown(
                        f"""
                        <div class="zone-card" style="border-left-color:{borde}">
                            <h4>{html.escape(titulo)} — Índice {zr['indice_prioridad']:.1f}</h4>
                            <p>Casos: <b>{int(zr['total_casos']):,}</b> · Sin esterilizar: <b>{html.escape(pct_ne_card)}</b> ·
                            Vulnerables: <b>{zr['pct_vulnerables']:.1f}%</b> · Dist.: <b>{zr['distancia_media_km']:.2f} km</b></p>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
