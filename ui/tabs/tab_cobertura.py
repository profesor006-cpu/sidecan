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
from ui.config import COLOR_COBERTURA_ZIP
from ui.theme import estilizar_plotly


def render_tab_cobertura(
    df_esp_f: pd.DataFrame,
    df_dir_vet: pd.DataFrame,
    paleta: dict,
    incluir_periferia_dist: bool = False,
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

    if dist_desiertos or zips_desiertos:
        partes_msg = []
        if dist_desiertos:
            partes_msg.append(
                f"los **{', '.join(dist_desiertos)}** registran **0 sedes veterinarias con licencia activa en Long Beach**"
            )
        if zips_desiertos:
            partes_msg.append(
                f"a nivel postal, los sectores **{', '.join(zips_desiertos)}** carecen de sedes físicas"
            )
        st.warning(f"**Desiertos Veterinarios Detectados en Long Beach:** {'; '.join(partes_msg)}.")

    if incluir_periferia_dist:
        st.caption(
            "ℹ️ La distancia media por ZIP incluye clínicas físicas en municipios periféricos; "
            "el conteo de sedes físicas refleja únicamente las ubicadas dentro de Long Beach."
        )
    if not df_esp_f.empty:
        n_sin_zip = int(df_esp_f["codigo_postal_extraido"].isna().sum())
        if n_sin_zip > 0:
            st.caption(
                f"ℹ️ {n_sin_zip:,} de {len(df_esp_f):,} rescates geolocalizados no cuentan con código postal extraído para el cruce ZIP."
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
        # Añadir etiqueta visible "DESIERTO (0)" escalonada para evitar solapamientos en D6/D7
        for i_d, (_, dr) in enumerate(df_cob_dist[df_cob_dist["sedes_fisicas"] == 0].iterrows()):
            fig_dist_cob.add_annotation(
                x=dr["distrito_etiqueta"],
                y=0.45 + (i_d % 2) * 0.45,
                text="DESIERTO (0)",
                showarrow=False,
                font=dict(color="#EF4444", size=9.5, weight="bold"),
            )
        fig_dist_cob.update_layout(
            legend=dict(orientation="h", yanchor="top", y=-0.38, xanchor="center", x=0.5, title_text=""),
            margin=dict(b=105),
        )
        st.plotly_chart(estilizar_plotly(fig_dist_cob, paleta, altura=460), width="stretch", theme=None)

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
                color_discrete_map=COLOR_COBERTURA_ZIP,
                orientation="h",
                title="Demanda vs. Cobertura Veterinaria por ZIP",
                labels={"total_casos": "Rescates Filtrados", "codigo_postal": "Zona ZIP", "estado_cobertura": ""},
                hover_data=["sedes_fisicas", "ongs", "unidades_moviles", "distancia_media_km", "casos_por_sede"],
            )
            fig_zip_cob.update_layout(
                title_font_size=15,
                legend=dict(orientation="h", yanchor="top", y=-0.28, xanchor="center", x=0.5, title_text=""),
                margin=dict(b=95),
            )
            st.plotly_chart(estilizar_plotly(fig_zip_cob, paleta, altura=460), width="stretch", theme=None)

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
