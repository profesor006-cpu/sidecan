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
    # KPI #2 dinámico: muestra Perros / Gatos o la especie dominante cuando hay otras especies
    tipos_activos = set(df_demo_f["tipo_animal"].unique()) if not df_demo_f.empty else set()
    if tipos_activos and tipos_activos.issubset({"DOG", "CAT"}):
        pct_dog = (df_demo_f["tipo_animal"] == "DOG").mean() * 100.0
        pct_cat = (df_demo_f["tipo_animal"] == "CAT").mean() * 100.0
        kpi2_label, kpi2_val, kpi2_delta = "Perros / Gatos", f"{pct_dog:.1f}% / {pct_cat:.1f}%", None
    elif tipos_activos:
        top_sp = df_demo_f["tipo_animal"].value_counts()
        dom_nombre = top_sp.index[0]
        dom_pct = (top_sp.iloc[0] / len(df_demo_f)) * 100.0
        kpi2_label = "Especies Activas"
        kpi2_val = f"{len(tipos_activos)} selecc."
        kpi2_delta = f"Mayor: {dom_nombre} ({dom_pct:.1f}%)"
    else:
        kpi2_label, kpi2_val, kpi2_delta = "Especies Activas", "0", None

    # Cálculo seguro de indicadores con "N/D" cuando no existen registros observables
    tiene_repro = (not df_demo_f.empty) and df_demo_f["esta_esterilizado"].notna().any()
    val_no_est = f"{(1.0 - df_demo_f['esta_esterilizado'].mean()) * 100.0:.1f}%" if tiene_repro else "N/D"
    delta_no_est = "Sobre sexo conocido" if tiene_repro else "Sin registro de sexo"

    val_vuln = f"{df_demo_f['es_vulnerable'].mean() * 100.0:.1f}%" if not df_demo_f.empty else "N/D"
    tiene_surv = (not df_demo_f.empty) and df_demo_f["sobrevivio"].notna().any()
    val_surv = f"{df_demo_f['sobrevivio'].mean() * 100.0:.1f}%" if tiene_surv else "N/D"
    val_dist = f"{df_esp_f['distancia_clinica_km'].median():.2f} km" if not df_esp_f.empty else "N/D"

    total_base = max(len(df_demo_all), 1)
    k1, k2, k3, k4, k5, k6 = st.columns(6)
    k1.metric("Rescates", f"{len(df_demo_f):,}", f"{(len(df_demo_f)/total_base)*100:.1f}% del total")
    k2.metric(kpi2_label, kpi2_val, kpi2_delta)
    k3.metric("Sin Esterilizar", val_no_est, delta_no_est, delta_color="off")
    k4.metric("Vulnerables", val_vuln)
    k5.metric("Supervivencia", val_surv)
    k6.metric("Dist. Mediana", val_dist)
