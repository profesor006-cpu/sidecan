"""
Encabezado principal y tarjetas de indicadores clave (KPIs) de SIDECAN.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st


def render_header(
    df_demo_f: pd.DataFrame,
    df_esp_f: pd.DataFrame,
    df_dir_vet: pd.DataFrame,
    especies_sel: list[str],
) -> None:
    """Renderiza el encabezado institucional con el resumen de registros y servicios activos."""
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


def render_kpis(
    df_demo_f: pd.DataFrame,
    df_demo_all: pd.DataFrame,
    df_esp_f: pd.DataFrame,
) -> None:
    """Renderiza las 6 tarjetas superiores de KPIs sobre los registros filtrados."""
    # KPI #2 dinámico: muestra % Perros / % Gatos o la especie dominante cuando hay otras especies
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

    # Cálculo de los indicadores principales mostrados en las 6 tarjetas superiores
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
