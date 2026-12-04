"""
Pestaña 3 — Ranking Zonal: barras Top 25 del Índice de Prioridad, matriz de
burbujas (aislamiento geográfico vs. déficit reproductivo) y tabla completa.
"""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from src.analisis_espacial import calcular_ranking_cuadrantes, calcular_ranking_zip
from ui.config import COLOR_NIVEL
from ui.theme import estilizar_plotly


def render_tab_ranking(
    df_esp_f: pd.DataFrame,
    df_clinicas_ranking: pd.DataFrame,
    pesos: dict,
    paleta: dict,
) -> None:
    """Renderiza controles de agrupación, gráficos de prioridad y tabla del ranking zonal."""
    # Selector de nivel de agrupación (ZIP vs Cuadrantes) y umbral mínimo persistente por modo
    c_r1, c_r2 = st.columns([2, 1])
    unidad_r = c_r1.radio("Nivel de agrupación", ["Códigos Postales (ZIP)", "Cuadrantes (~1.1 km)"], horizontal=True)
    es_zip_r = unidad_r.startswith("Códigos")
    min_def = 100 if es_zip_r else 30
    total_esp = len(df_esp_f)
    if total_esp < 2:
        min_r = 1
        c_r2.caption("Mínimo de casos por zona: **1**")
    else:
        max_slider = max(2, min(300, total_esp))
        key_slider = f"ranking_min_casos_{'zip' if es_zip_r else 'cuad'}"
        default_val = min(min_def, max(1, total_esp // 5), max_slider)
        if key_slider not in st.session_state:
            st.session_state[key_slider] = default_val
        elif st.session_state[key_slider] > max_slider:
            st.session_state[key_slider] = max_slider
        min_r = c_r2.slider("Mínimo de casos por zona", 1, max_slider, key=key_slider)

    df_r = (
        calcular_ranking_zip(df_esp_f, df_clinicas_ranking, pesos=pesos, min_casos=min_r)
        if es_zip_r
        else calcular_ranking_cuadrantes(df_esp_f, pesos=pesos, min_casos=min_r)
    )

    if es_zip_r and not df_esp_f.empty:
        n_sin_zip = int(df_esp_f["codigo_postal_extraido"].isna().sum())
        if n_sin_zip > 0:
            st.caption(
                f"ℹ️ {n_sin_zip:,} de {len(df_esp_f):,} rescates no tienen código postal extraído (usa Cuadrantes para cubrir el 100%)."
            )

    if df_r.empty:
        st.info("Reduce el mínimo de casos o amplía los filtros para visualizar el ranking.")
        return

    if len(df_r) == 1:
        st.info(
            "Solo existe 1 zona que cumple el mínimo de casos bajo los filtros actuales; "
            "el Índice Min-Max es comparativo (0.0) y requiere ≥2 zonas para establecer prioridades relativas."
        )

    etiqueta_col = "codigo_postal" if es_zip_r else "zona_id"
    df_r[etiqueta_col] = df_r[etiqueta_col].astype(str)
    df_plot = df_r.head(25).iloc[::-1]

    col_g1, col_g2 = st.columns(2)
    # Gráfico de barras horizontales con el Top 25 del Índice de Prioridad
    with col_g1:
        fig_bar = px.bar(
            df_plot,
            x="indice_prioridad",
            y=etiqueta_col,
            color="nivel_prioridad",
            color_discrete_map=COLOR_NIVEL,
            orientation="h",
            title=f"Prioridad Zonal (Top {len(df_plot)}) — Escala 0–100",
            labels={"indice_prioridad": "Índice de Prioridad (0–100)", etiqueta_col: "Zona", "nivel_prioridad": ""},
            hover_data=["total_casos", "pct_no_esterilizados", "pct_vulnerables", "distancia_media_km"],
        )
        fig_bar.update_layout(
            legend=dict(orientation="h", yanchor="top", y=-0.22, xanchor="center", x=0.5, title_text=""),
        )
        st.plotly_chart(estilizar_plotly(fig_bar, paleta, altura=470), width="stretch", theme=None)

    # Matriz de burbujas: distancia media (X), % sin esterilizar (Y), volumen (tamaño) e índice (color)
    with col_g2:
        if df_r["pct_no_esterilizados"].notna().any():
            n_sin_ester = int(df_r["pct_no_esterilizados"].isna().sum())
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
                title="Aislamiento Geográfico vs. Déficit Reproductivo",
                labels={
                    "distancia_media_km": "Distancia Media a Clínica (km)",
                    "pct_no_esterilizados": "% Sin Esterilizar",
                    "indice_prioridad": "Índice",
                },
            )
            st.plotly_chart(estilizar_plotly(fig_scat, paleta, altura=470), width="stretch", theme=None)
            if n_sin_ester > 0:
                st.caption(f"Nota: {n_sin_ester} zona(s) sin dato de esterilización se omiten de la matriz reproductiva.")
        else:
            st.info("Las especies seleccionadas no cuentan con registro de esterilización para graficar la matriz reproductiva.")

    # Tabla legible ocultando columnas técnicas internas de normalización/geometría
    cols_ocultar = {
        "norm_densidad", "norm_no_esterilizados", "norm_vulnerables", "norm_distancia",
        "lat_centro", "lon_centro", "lat_min_celda", "lat_max_celda", "lon_min_celda", "lon_max_celda",
    }
    cols_mostrar = [c for c in df_r.columns if c not in cols_ocultar]
    st.dataframe(
        df_r[cols_mostrar],
        width="stretch",
        hide_index=True,
        column_config={
            "ranking": st.column_config.NumberColumn("#", format="%d"),
            "codigo_postal": st.column_config.TextColumn("Código Postal"),
            "zona_id": st.column_config.TextColumn("Cuadrante"),
            "zip_principal": st.column_config.TextColumn("ZIP Principal"),
            "nivel_prioridad": st.column_config.TextColumn("Nivel Prioridad"),
            "indice_prioridad": st.column_config.NumberColumn("Índice (0–100)", format="%.2f"),
            "clinicas_fisicas": st.column_config.NumberColumn("Clínicas LB", format="%d"),
            "total_casos": st.column_config.NumberColumn("Total Casos", format="%d"),
            "casos_perros": st.column_config.NumberColumn("Perros", format="%d"),
            "casos_gatos": st.column_config.NumberColumn("Gatos", format="%d"),
            "casos_otras_especies": st.column_config.NumberColumn("Otras Especies", format="%d"),
            "pct_no_esterilizados": st.column_config.NumberColumn("% Sin Esterilizar", format="%.1f%%"),
            "pct_vulnerables": st.column_config.NumberColumn("% Vulnerables", format="%.1f%%"),
            "distancia_media_km": st.column_config.NumberColumn("Dist. Media (km)", format="%.2f"),
            "distancia_mediana_km": st.column_config.NumberColumn("Dist. Mediana (km)", format="%.2f"),
            "cruce_referencia": st.column_config.TextColumn("Cruce de Referencia"),
            "clinica_mas_cercana_frecuente": st.column_config.TextColumn("Clínica Más Cercana"),
        },
    )
