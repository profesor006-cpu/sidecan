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
    # Selector de nivel de agrupación (ZIP vs Cuadrantes) y umbral mínimo de muestra por zona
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
        return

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
            labels={"indice_prioridad": "Índice de Prioridad (0–100)", etiqueta_col: "Zona", "nivel_prioridad": "Prioridad"},
            hover_data=["total_casos", "pct_no_esterilizados", "pct_vulnerables", "distancia_media_km"],
        )
        st.plotly_chart(estilizar_plotly(fig_bar, paleta, altura=460), width="stretch")

    # Matriz de burbujas: distancia media (X), % sin esterilizar (Y), volumen (tamaño) e índice (color)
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

    # Tabla completa con todos los indicadores calculados por zona
    st.dataframe(df_r, width="stretch", hide_index=True)
