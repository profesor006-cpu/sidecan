"""
Pestaña 4 — Estadísticas y Salud: distribución por especie, estacionalidad mensual,
trazabilidad clínica, comparativa FIELD vs. OTC e impacto de la distancia a clínicas.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from src.estadisticas import (
    MESES_ES,
    analizar_trazabilidad_clinica,
    calcular_estadisticas_distancia_dinamicas,
    calcular_field_vs_otc_seguro,
)
from ui.theme import estilizar_plotly


def render_tab_estadisticas(
    df_demo_f: pd.DataFrame,
    df_esp_f: pd.DataFrame,
    especies_sel: list[str],
    paleta: dict,
    rango_anios: tuple[int, int] | None = None,
) -> None:
    """Renderiza los análisis estadísticos, estacionales y de trazabilidad sanitaria."""
    if df_demo_f.empty:
        st.info("Sin registros demográficos para calcular estadísticas con los filtros actuales.")
        return

    # Gráfica comparativa cuando hay múltiples especies seleccionadas o especies distintas a DOG/CAT
    if len(especies_sel) > 1 or not set(df_demo_f["tipo_animal"].unique()).issubset({"DOG", "CAT"}):
        res_sp = (
            df_demo_f.groupby("especie_es", as_index=False)
            .agg(
                total_casos=("id_canil", "count"),
                pct_vulnerables=("es_vulnerable", lambda s: float(s.mean() * 100.0)),
                tasa_supervivencia_pct=("sobrevivio", lambda s: float(s.mean() * 100.0) if s.notna().any() else np.nan),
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
        st.plotly_chart(estilizar_plotly(fig_sp, paleta, altura=300), width="stretch", theme=None)

    c_e1, c_e2 = st.columns(2)

    # Serie mensual de estacionalidad y ventana preventiva (marzo-mayo)
    with c_e1:
        solo_2026 = rango_anios is not None and rango_anios[0] > 2025
        solo_completos = st.checkbox(
            "Estacionalidad sobre años calendario completos (2017–2025)",
            value=not solo_2026,
            disabled=solo_2026,
        )
        if solo_2026:
            st.caption("ℹ️ El rango seleccionado incluye únicamente 2026 (corte parcial del año).")
        df_est = df_demo_f[df_demo_f["anio_ingreso"] <= 2025] if (solo_completos and not solo_2026) else df_demo_f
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
            # Si hay muchas especies (>4), conserva las 3 de mayor volumen seleccionado y agrupa el resto
            if piv_sp.shape[1] > 4:
                principales = piv_sp.sum(axis=0).sort_values(ascending=False).head(3).index.tolist()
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
                title="Estacionalidad Mensual de Ingresos y Camadas",
                labels={"value": "Registros acumulados", "variable": ""},
            )
            fig_mes.add_vrect(
                x0="Mar", x1="May", fillcolor="rgba(56, 189, 248, 0.16)", line_width=0,
                annotation_text="Ventana preventiva", annotation_position="top left",
            )
            fig_mes.update_layout(
                legend=dict(orientation="h", yanchor="top", y=-0.34, xanchor="center", x=0.5, title_text=""),
                margin=dict(b=95),
            )
            st.plotly_chart(estilizar_plotly(fig_mes, paleta, altura=420), width="stretch", theme=None)

    # Trazabilidad clínica: supervivencia y mediana de estancia según condición de ingreso
    with c_e2:
        tbl_clin = analizar_trazabilidad_clinica(df_demo_f).dropna(subset=["tasa_supervivencia_pct"]).sort_values("tasa_supervivencia_pct", ascending=True)
        if tbl_clin.empty:
            st.info("Los registros filtrados aún no tienen desenlaces registrados para calcular supervivencia.")
        else:
            fig_cond = px.bar(
                tbl_clin,
                x="tasa_supervivencia_pct",
                y="grupo_condicion",
                color="estancia_mediana_dias",
                color_continuous_scale="Blues",
                orientation="h",
                title="Supervivencia (%) y Estancia según Condición",
                labels={
                    "tasa_supervivencia_pct": "Tasa de Supervivencia (%)",
                    "grupo_condicion": "",
                    "estancia_mediana_dias": "Estancia (días)",
                },
                hover_data=["total_casos", "pct_adopcion", "pct_eutanasia"],
            )
            fig_cond.update_yaxes(automargin=True)
            fig_cond.update_layout(margin=dict(l=175, r=20, t=54, b=50))
            st.plotly_chart(estilizar_plotly(fig_cond, paleta, altura=420), width="stretch", theme=None)

    c_e3, c_e4 = st.columns(2)

    # Contraste sanitario entre rescates en vía pública (FIELD) y entregas en mostrador (OTC)
    with c_e3:
        res_fo, pruebas_fo = calcular_field_vs_otc_seguro(df_demo_f)
        if res_fo.empty or res_fo["subtipo_ingreso"].nunique() < 2:
            st.info("Selecciona simultáneamente los canales FIELD y OTC para visualizar su comparativa.")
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
                title="Canal: Vía Pública (FIELD) vs. Mostrador (OTC)",
                labels={"subtipo_ingreso": ""},
            )
            fig_fo.update_layout(
                legend=dict(orientation="h", yanchor="top", y=-0.42, xanchor="center", x=0.5, title_text=""),
                margin=dict(b=115),
            )
            st.plotly_chart(estilizar_plotly(fig_fo, paleta, altura=430), width="stretch", theme=None)
            if not pruebas_fo.empty:
                st.dataframe(pruebas_fo, width="stretch", hide_index=True)

    # Evolución de esterilización, vulnerabilidad y supervivencia por tramos de distancia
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
                title="Distancia a Clínicas vs. Esterilización y Supervivencia",
                labels={"rango_distancia": "Tramo de Distancia a Clínica", "Indicador": ""},
            )
            fig_dist.update_layout(
                legend=dict(orientation="h", yanchor="top", y=-0.42, xanchor="center", x=0.5, title_text=""),
                margin=dict(b=115),
            )
            st.plotly_chart(estilizar_plotly(fig_dist, paleta, altura=430), width="stretch", theme=None)
            if not pruebas_dist.empty:
                st.dataframe(pruebas_dist, width="stretch", hide_index=True)
