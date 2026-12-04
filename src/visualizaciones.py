"""
SIDECAN — Generador de Figuras Estáticas de Diagnóstico
======================================================
Genera los cuatro gráficos PNG de entregables en `entregables_sic/` a partir de
los datasets procesados en `data/`.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

try:
    from src.analisis_espacial import (
        calcular_distancia_minima_haversine,
        calcular_ranking_cuadrantes,
        calcular_ranking_zip,
        cargar_y_preparar_datos,
    )
except ModuleNotFoundError:
    from analisis_espacial import (
        calcular_distancia_minima_haversine,
        calcular_ranking_cuadrantes,
        calcular_ranking_zip,
        cargar_y_preparar_datos,
    )

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
DATA_DIR = RAIZ_PROYECTO / "data"
ENTREGABLES_DIR = RAIZ_PROYECTO / "entregables_sic"


def ejecutar_pipeline_visualizaciones(
    ruta_animales: str | Path = DATA_DIR / "shelter_clean_multiespecie_espanol.csv",
    ruta_clinicas: str | Path = DATA_DIR / "veterinarias_long_beach_espanol.csv",
    carpeta_salida: str | Path = ENTREGABLES_DIR,
) -> Path:
    """Genera las cuatro figuras estáticas (fig1–fig4) en `carpeta_salida`."""
    salida_dir = Path(carpeta_salida)
    salida_dir.mkdir(parents=True, exist_ok=True)

    animales_lb, clinicas_lb = cargar_y_preparar_datos(
        ruta_animales=str(ruta_animales),
        ruta_clinicas=str(ruta_clinicas),
        solo_long_beach=True,
    )

    dist_min, idx_min = calcular_distancia_minima_haversine(
        animales_lb["latitud"].to_numpy(),
        animales_lb["longitud"].to_numpy(),
        clinicas_lb["latitud"].to_numpy(),
        clinicas_lb["longitud"].to_numpy(),
    )
    animales_lb["distancia_clinica_km"] = dist_min
    animales_lb["clinica_mas_cercana"] = clinicas_lb["nombre_clinica"].iloc[idx_min].to_numpy()

    rc = calcular_ranking_cuadrantes(animales_lb, min_casos=30)
    rz = calcular_ranking_zip(animales_lb, clinicas_lb, min_casos=100)

    # Figura 1: Distribución de distancia mínima y Top 8 clínicas más cercanas
    fig1, ax1 = plt.subplots(1, 2, figsize=(12.5, 5.0))
    ax1[0].hist(
        animales_lb["distancia_clinica_km"],
        bins=35,
        color="#2b6cb0",
        edgecolor="white",
        alpha=0.9,
    )
    mediana_dist = animales_lb["distancia_clinica_km"].median()
    media_dist = animales_lb["distancia_clinica_km"].mean()
    ax1[0].axvline(mediana_dist, color="#d97706", linestyle="--", linewidth=2, label=f"Mediana: {mediana_dist:.2f} km")
    ax1[0].axvline(media_dist, color="#dc2626", linestyle=":", linewidth=2, label=f"Media: {media_dist:.2f} km")
    ax1[0].set_title("Distancia a clínica más cercana (Long Beach)")
    ax1[0].set_xlabel("Distancia mínima (km)")
    ax1[0].set_ylabel("Número de rescates")
    ax1[0].legend()

    top_clinicas = animales_lb["clinica_mas_cercana"].value_counts().head(8).sort_values()
    ax1[1].barh(top_clinicas.index, top_clinicas.values, color="#0f766e", alpha=0.9)
    ax1[1].set_title("Top 8 clínicas físicas más cercanas (Long Beach)")
    ax1[1].set_xlabel("Casos asignados como más cercanos")
    ax1[1].set_ylabel("Clínica")

    plt.tight_layout(rect=[0.0, 0.16, 1.0, 1.0])
    descripcion_fig_1 = (
        "\nDistancia mínima de rescates en Long Beach a clínicas físicas (9 especies).\n"
        "Top 8 sedes con mayor proximidad geográfica."
    )
    fig1.text(0.01, 0.015, descripcion_fig_1, ha="left", va="bottom", fontsize=10.7, color="#374151", style="italic")
    plt.savefig(salida_dir / "fig1_distancia_clinicas.png", dpi=150)
    plt.close(fig1)

    # Figura 2: Dispersión espacial y distancia mínima por especie
    fig2, ax2 = plt.subplots(1, 2, figsize=(13, 5))
    ax2[0].scatter(
        animales_lb["longitud"],
        animales_lb["latitud"],
        s=3,
        alpha=0.18,
        color="#3b82f6",
        label=f"Rescates LB ({len(animales_lb):,})",
    )
    ax2[0].scatter(
        clinicas_lb["longitud"],
        clinicas_lb["latitud"],
        s=55,
        marker="^",
        color="#dc2626",
        edgecolor="black",
        linewidth=0.6,
        label=f"Clínicas físicas ({len(clinicas_lb)})",
    )
    ax2[0].set_title("Dispersión espacial: rescates vs. clínicas en Long Beach")
    ax2[0].set_xlabel("Longitud")
    ax2[0].set_ylabel("Latitud")
    ax2[0].legend(loc="best")

    especies = animales_lb["tipo_animal"].dropna().unique()
    datos_especie = [
        animales_lb.loc[animales_lb["tipo_animal"] == esp, "distancia_clinica_km"].to_numpy()
        for esp in especies
    ]
    if datos_especie:
        ax2[1].boxplot(datos_especie, tick_labels=especies, patch_artist=True)
        ax2[1].tick_params(axis="x", labelrotation=30, labelsize=9)
        ax2[1].set_xlabel("Tipo de animal")
        ax2[1].set_ylabel("Distancia mínima (km)")
    else:
        ax2[1].text(0.5, 0.5, "Sin registros por especie", ha="center", va="center", fontsize=11, color="#6b7280")
        ax2[1].set_xticks([])
        ax2[1].set_yticks([])
    ax2[1].set_title("Distancia mínima a clínica por especie (Long Beach)")

    plt.tight_layout(rect=[0.0, 0.16, 1.0, 1.0])
    descripcion_fig_2 = (
        "\nMapa de dispersión de los rescates registrados en Long Beach superpuestos con clínicas físicas activas.\n"
        "Diagrama de cajas que compara la distribución, mediana y valores extremos de distancia mínima por especie."
    )
    fig2.text(0.01, 0.015, descripcion_fig_2, ha="left", va="bottom", fontsize=10.2, color="#374151", style="italic")
    plt.savefig(salida_dir / "fig2_espacial_especie.png", dpi=150)
    plt.close(fig2)

    # Figura 3: Comparativa de códigos postales (>=50 casos) en distancia y esterilización
    df_zip50 = animales_lb.dropna(subset=["codigo_postal_extraido"]).copy()
    df_zip50["no_esterilizado"] = np.where(
        df_zip50["esta_esterilizado"].isna(),
        np.nan,
        (df_zip50["esta_esterilizado"] == 0.0).astype(float),
    )
    resumen_zip50 = (
        df_zip50.groupby("codigo_postal_extraido", as_index=False)
        .agg(
            total_casos=("id_canil", "count"),
            mediana_km=("distancia_clinica_km", "median"),
            pct_no_est=("no_esterilizado", lambda s: s.mean() * 100.0),
        )
    )
    resumen_zip50 = resumen_zip50[resumen_zip50["total_casos"] >= 50]

    fig3, ax3 = plt.subplots(1, 2, figsize=(13, 5))
    if resumen_zip50.empty:
        for ax, ttl in zip(
            ax3,
            ["Top 10 ZIPs (>=50 casos) por distancia mediana", "Top 10 ZIPs (>=50 casos) por % sin esterilizar"],
        ):
            ax.text(0.5, 0.5, "Sin ZIPs con muestra >= 50 casos", ha="center", va="center", fontsize=11, color="#6b7280")
            ax.set_title(ttl)
            ax.set_xticks([])
            ax.set_yticks([])
    else:
        top_dist = resumen_zip50.sort_values("mediana_km", ascending=False).head(10).sort_values("mediana_km")
        top_no_est = (
            resumen_zip50.dropna(subset=["pct_no_est"])
            .sort_values("pct_no_est", ascending=False)
            .head(10)
            .sort_values("pct_no_est")
        )
        ax3[0].barh(top_dist["codigo_postal_extraido"], top_dist["mediana_km"], color="#d97706", alpha=0.9)
        ax3[0].set_title("Top 10 ZIPs (>=50 casos) por distancia mediana")
        ax3[0].set_xlabel("Distancia mediana (km)")
        ax3[0].set_ylabel("Código Postal (ZIP)")

        if top_no_est.empty:
            ax3[1].text(0.5, 0.5, "Sin registros de esterilización", ha="center", va="center", fontsize=11, color="#6b7280")
            ax3[1].set_xticks([])
            ax3[1].set_yticks([])
        else:
            ax3[1].barh(top_no_est["codigo_postal_extraido"], top_no_est["pct_no_est"], color="#7c3aed", alpha=0.9)
            ax3[1].set_xlabel("Porcentaje sin esterilizar (%)")
            ax3[1].set_ylabel("Código Postal (ZIP)")
        ax3[1].set_title("Top 10 ZIPs (>=50 casos) por % sin esterilizar")

    plt.tight_layout(rect=[0.0, 0.16, 1.0, 1.0])
    descripcion_fig_3 = (
        "\nComparación entre los 10 códigos postales de Long Beach (>=50 casos) con mayor mediana de distancia a clínica física.\n"
        "Códigos postales con mayor % de animales sin esterilizar: contrasta si la brecha de cercanía coincide con el déficit reproductivo."
    )
    fig3.text(0.01, 0.015, descripcion_fig_3, ha="left", va="bottom", fontsize=10.0, color="#374151", style="italic")
    plt.savefig(salida_dir / "fig3_zips_metricas.png", dpi=150)
    plt.close(fig3)

    # Figura 4: Ranking de cuadrantes (>=30 casos) y códigos postales (>=100 casos)
    fig4, ax4 = plt.subplots(1, 2, figsize=(13.5, 5.2))
    colores_nivel = {"Alta (Roja)": "#dc2626", "Media (Amarilla)": "#d97706", "Baja (Verde)": "#16a34a"}

    if rc.empty:
        ax4[0].text(0.5, 0.5, "Sin cuadrantes con muestra >= 30 casos", ha="center", va="center", fontsize=11, color="#6b7280")
        ax4[0].set_xticks([])
        ax4[0].set_yticks([])
    else:
        top10_cuad = rc.head(10).sort_values("indice_prioridad")
        etiquetas_cuad = [f"{r.zona_id} ({r.zip_principal})" for r in top10_cuad.itertuples()]
        colores_cuad = [colores_nivel.get(str(n), "#dc2626") for n in top10_cuad["nivel_prioridad"]]
        ax4[0].barh(etiquetas_cuad, top10_cuad["indice_prioridad"], color=colores_cuad, alpha=0.88)
        ax4[0].set_xlabel("Índice de Prioridad Zonal (0–100)")
        ax4[0].set_ylabel("Cuadrante (ZIP principal)")
    ax4[0].set_title("Top 10 cuadrantes (>=30 casos, 9 especies) — Índice de Prioridad")

    if rz.empty:
        ax4[1].text(0.5, 0.5, "Sin ZIPs con muestra >= 100 casos", ha="center", va="center", fontsize=11, color="#6b7280")
        ax4[1].set_xticks([])
        ax4[1].set_yticks([])
    else:
        rz_plot = rz.sort_values("indice_prioridad")
        etiquetas_zip = [f"{r.codigo_postal} ({r.clinicas_fisicas} clín.)" for r in rz_plot.itertuples()]
        colores_zip = [colores_nivel.get(str(n), "#16a34a") for n in rz_plot["nivel_prioridad"]]
        ax4[1].barh(etiquetas_zip, rz_plot["indice_prioridad"], color=colores_zip, alpha=0.88)
        ax4[1].set_xlabel("Índice de Prioridad Zonal (0–100)")
        ax4[1].set_ylabel("Código Postal (Clínicas físicas)")
    ax4[1].set_title("Ranking ZIPs (>=100 casos, 9 especies) — Índice de Prioridad")

    plt.tight_layout(rect=[0.0, 0.16, 1.0, 1.0])
    descripcion_fig_4 = (
        "\nModelado de prioridad zonal sobre las 9 especies completas (2017–2026): Top 10 cuadrantes (Alta ≥50) y\n"
        "ranking de códigos postales con clínicas físicas en Long Beach (Alta ≥55, Media 35–55, Baja <35)."
    )
    fig4.text(0.01, 0.015, descripcion_fig_4, ha="left", va="bottom", fontsize=10.4, color="#374151", style="italic")
    plt.savefig(salida_dir / "fig4_ranking_prioridad.png", dpi=150)
    plt.close(fig4)
    return salida_dir


if __name__ == "__main__":
    ejecutar_pipeline_visualizaciones()
