"""
Pestaña 2 — Cobertura y Desiertos: análisis por distrito municipal (D1–D9),
cruce oferta/demanda por código postal (ZIP) y apoyo veterinario periférico.
"""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from src.analisis_espacial import (
    calcular_cobertura_por_distrito,
    calcular_cobertura_por_zona_zip,
    calcular_resumen_periferia,
)
from ui.theme import estilizar_plotly


def render_tab_cobertura(
    df_esp_f: pd.DataFrame,
    df_dir_vet: pd.DataFrame,
    paleta: dict,
) -> None:
    """Renderiza KPIs, gráficos y tablas de cobertura veterinaria y desiertos."""
    # Calcula oferta por distrito municipal (D1-D9), cruce oferta/demanda por ZIP y resumen periférico
    df_cob_dist = calcular_cobertura_por_distrito(df_dir_vet)
    min_zip_cob = 50 if len(df_esp_f) >= 2000 else max(3, len(df_esp_f) // 40)
    df_cob_zip = calcular_cobertura_por_zona_zip(df_esp_f, df_dir_vet, min_casos=min_zip_cob)
    df_cob_per = calcular_resumen_periferia(df_dir_vet)

    # Identifica distritos y códigos postales sin sedes físicas (desiertos veterinarios)
    dist_desiertos = df_cob_dist.loc[df_cob_dist["sedes_fisicas"] == 0, "distrito_etiqueta"].tolist()
    zips_desiertos = (
        df_cob_zip.loc[df_cob_zip["sedes_fisicas"] == 0, "codigo_postal"].tolist()
        if not df_cob_zip.empty
        else []
    )
    lb_total = df_dir_vet[df_dir_vet["ambito"] == "Long Beach"]
    per_total = df_dir_vet[df_dir_vet["ambito"] == "Afueras de Long Beach"]

    # Métricas resumen de cobertura y alerta de desiertos detectados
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
        # Gráfico horizontal comparando volumen de rescates vs. nivel de cobertura por ZIP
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

    # Tablas detalladas por distrito, código postal y municipios limítrofes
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
