"""
Pestaña 4 — Estadísticas y Salud: distribución por especie, estacionalidad mensual,
trazabilidad clínica, comparativa FIELD vs. OTC e impacto de la distancia a clínicas.
"""

from __future__ import annotations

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
) -> None:
    """Renderiza los análisis estadísticos, estacionales y de trazabilidad sanitaria."""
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

    # Serie mensual de estacionalidad y ventana preventiva (marzo-mayo)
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

    # Trazabilidad clínica: supervivencia y mediana de estancia según condición de ingreso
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

    # Contraste sanitario entre rescates en vía pública (FIELD) y entregas en mostrador (OTC)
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
                title="Impacto de la Distancia a Clínicas en Esterilización y Supervivencia",
                labels={"rango_distancia": "Tramo de Distancia a Clínica Física"},
            )
            st.plotly_chart(estilizar_plotly(fig_dist, paleta, altura=360), width="stretch")
            if not pruebas_dist.empty:
                st.dataframe(pruebas_dist, width="stretch", hide_index=True)
