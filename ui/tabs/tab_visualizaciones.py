"""
Pestaña 5 — Visualizaciones: galería en cuadrícula con las figuras estáticas
generadas por el pipeline analítico.
"""

from __future__ import annotations

from pathlib import Path

import streamlit as st


def render_tab_visualizaciones(base_dir: Path) -> None:
    """Renderiza la galería de gráficos PNG generados en entregables_sic/."""
    st.markdown("### Galería de visualizaciones")
    st.caption(
        "Gráficos estáticos complementarios del análisis espacial, las distancias y la prioridad zonal."
    )
    st.info(
        "Estas figuras son entregables estáticos globales generados por `main.py` sobre todas las "
        "9 especies completas (2017–2026) y no cambian con los filtros de la barra lateral."
    )

    # Catálogo de imágenes estáticas generadas por el pipeline de visualizaciones
    entregables_dir = base_dir / "entregables_sic"
    graficos = [
        (
            "fig1_distancia_clinicas.png",
            "Distancia a clínicas veterinarias",
            "Distribución de distancias a la clínica física más cercana y las ocho clínicas "
            "que con mayor frecuencia aparecen como la más próxima.",
        ),
        (
            "fig2_espacial_especie.png",
            "Rescates, clínicas y distancia por especie",
            "Ubicación de rescates y clínicas físicas en Long Beach, junto con la comparación "
            "de distancias mínimas entre las especies presentes.",
        ),
        (
            "fig3_zips_metricas.png",
            "Distancia y esterilización por código postal",
            "Compara los códigos postales con mayor distancia mediana y mayor proporción de "
            "animales sin esterilizar.",
        ),
        (
            "fig4_ranking_prioridad.png",
            "Ranking de prioridad zonal (9 especies)",
            "Resume las zonas de mayor prioridad en cuadrantes y códigos postales sobre todas las "
            "especies (2017–2026), considerando el índice zonal y la cobertura veterinaria.",
        ),
    ]
    # Separa las figuras ya generadas de las pendientes por crear
    graficos_disponibles = [
        (nombre, titulo, descripcion, entregables_dir / nombre)
        for nombre, titulo, descripcion in graficos
        if (entregables_dir / nombre).is_file()
    ]
    graficos_faltantes = [
        titulo
        for nombre, titulo, _ in graficos
        if not (entregables_dir / nombre).is_file()
    ]

    if not graficos_disponibles:
        st.info(
            "Todavía no hay imágenes generadas. Ejecuta `main.py` para crear los gráficos "
            "en la carpeta `entregables_sic`."
        )
        return

    if graficos_faltantes:
        st.info(
            "Aún no se generaron todos los gráficos: "
            + ", ".join(graficos_faltantes)
            + ". Ejecuta `main.py` para actualizarlos."
        )

    # Renderizado de la galería en cuadrícula de 2 columnas
    for inicio in range(0, len(graficos_disponibles), 2):
        columnas_graficos = st.columns(2, gap="large")
        for columna, grafico in zip(
            columnas_graficos,
            graficos_disponibles[inicio : inicio + 2],
        ):
            nombre, titulo, descripcion, ruta_imagen = grafico
            with columna:
                with st.container(border=True):
                    st.markdown(f"#### {titulo}")
                    st.caption(descripcion)
                    st.image(
                        str(ruta_imagen),
                        caption=nombre,
                        width="stretch",
                    )
