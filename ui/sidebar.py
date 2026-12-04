"""
Barra lateral de Streamlit: selector de tema, filtros de exploración,
cobertura externa y calibrador del Índice de Prioridad Zonal.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from ui.config import PERFILES_PESOS
from ui.data_loader import normalizar_pesos_desde_sliders
from ui.theme import aplicar_tema_css


def render_sidebar(
    df_demo_all: pd.DataFrame,
    especies_ordenadas: list[str],
    default_inicial: list[str],
) -> dict:
    """Renderiza todos los controles de la barra lateral y retorna los filtros activos."""
    with st.sidebar:
        st.markdown("## 🐾 SIDECAN")
        modo_oscuro = st.toggle("Modo oscuro", value=False)
        paleta = aplicar_tema_css(modo_oscuro)

        st.divider()
        st.subheader("Filtros de Exploración")
        busqueda = st.text_input(
            "Buscar cruce, ZIP o clínica",
            placeholder="Ej. 90810, ATLANTIC, UPTOWN...",
        )

        # Botones rápidos de selección de especies y selector multiespecie
        st.markdown("**Especies animales**")
        b_sp1, b_sp2 = st.columns(2)
        if b_sp1.button("Perros y Gatos", width="stretch"):
            st.session_state["especies_sel"] = default_inicial
        if b_sp2.button("Todas", width="stretch"):
            st.session_state["especies_sel"] = especies_ordenadas

        especies_sel = st.multiselect(
            "Mostrar únicamente seleccionadas",
            options=especies_ordenadas,
            key="especies_sel",
            help="Por defecto inicia en Perros y Gatos. Puedes agregar conejos, aves, reptiles, etc.",
        )

        # Controles temporales, canal de ingreso y condición clínica/reproductiva
        anio_min = int(df_demo_all["anio_ingreso"].min())
        anio_max = int(df_demo_all["anio_ingreso"].max())
        if anio_min < anio_max:
            rango_anios = st.slider("Rango de años", anio_min, anio_max, (anio_min, anio_max))
        else:
            st.caption(f"Año disponible: **{anio_min}**")
            rango_anios = (anio_min, anio_max)

        canales_disp = sorted(df_demo_all["subtipo_ingreso"].dropna().unique().tolist())
        canales = st.multiselect("Canal de ingreso", canales_disp, default=canales_disp)

        condicion = st.selectbox("Condición clínica", ["Todas", "Solo Vulnerables", "Solo Cuadros Graves"])
        estado_repro = st.selectbox("Estado reproductivo", ["Todos", "Sin Esterilizar", "Esterilizados"])

        # Alternador para incluir o excluir sedes físicas de municipios vecinos en Haversine
        st.divider()
        st.subheader("Cobertura Externa (Distancia)")
        incluir_periferia_dist = st.toggle(
            "Incluir clínicas de las afueras en cálculo de distancia",
            value=False,
            help="Desactivado mide distancia solo a clínicas dentro de Long Beach (índice municipal). Activado incluye Signal Hill, Carson, Bellflower, Cerritos, Seal Beach, etc.",
        )

        # Calibrador interactivo de los 4 pesos (w1..w4) del Índice de Prioridad Zonal
        st.divider()
        st.subheader("Calibrador Índice Zonal (0–100)")
        perfil = st.selectbox("Perfil de priorización", list(PERFILES_PESOS.keys()), index=0)
        base_w = PERFILES_PESOS[perfil] or (20, 30, 20, 30)

        disabled_sliders = perfil != "Personalizado"
        w_den = st.slider("w1 · Densidad de casos", 0, 100, base_w[0], disabled=disabled_sliders)
        w_est = st.slider("w2 · % Sin esterilizar", 0, 100, base_w[1], disabled=disabled_sliders)
        w_vul = st.slider("w3 · % Vulnerables", 0, 100, base_w[2], disabled=disabled_sliders)
        w_dist = st.slider("w4 · Distancia a clínica", 0, 100, base_w[3], disabled=disabled_sliders)

        pesos = normalizar_pesos_desde_sliders(w_den, w_est, w_vul, w_dist)
        if perfil == "Personalizado" and (w_den + w_est + w_vul + w_dist) == 0:
            st.warning("La suma de pesos es 0; se aplican temporalmente los pesos oficiales (20/30/20/30).")
        st.caption(
            f"Pesos activos: Densidad **{pesos['densidad']*100:.0f}%** · "
            f"Sin esterilizar **{pesos['no_esterilizados']*100:.0f}%** · "
            f"Vulnerabilidad **{pesos['vulnerables']*100:.0f}%** · "
            f"Distancia **{pesos['distancia']*100:.0f}%**"
        )

    return {
        "paleta": paleta,
        "busqueda": busqueda,
        "especies_sel": especies_sel,
        "rango_anios": rango_anios,
        "canales": canales,
        "condicion": condicion,
        "estado_repro": estado_repro,
        "incluir_periferia_dist": incluir_periferia_dist,
        "pesos": pesos,
    }
