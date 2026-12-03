
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path

# Se importan las funciones principales del modulo de analisis geoespacial
try:
    from src.analisis_espacial import (
    cargar_y_preparar_datos,
    calcular_distancia_minima_haversine,
    calcular_ranking_cuadrantes,
    calcular_ranking_zip,
    )
except ModuleNotFoundError:
    from analisis_espacial import(
        cargar_y_preparar_datos,
        calcular_distancia_minima_haversine,
        calcular_ranking_cuadrantes,
        calcular_ranking_zip,
    )
# Directorio raíz del proyecto y rutas por defecto de entrada/salida
raiz_proyecto = Path(__file__).resolve().parent.parent
data_processed = raiz_proyecto / "data" / "processed"
carpeta_entregables = raiz_proyecto / "entregables_sic"

def ejecutar_pipeline_visualizaciones(
    ruta_animales: str | Path = data_processed / "shelter_clean_multiespecie.csv",
    ruta_clinicas: str | Path = data_processed / "veterinarias_long_beach_espanol.csv",
    carpeta_salida: str | Path = carpeta_entregables,
) -> Path:
    # Crea la carpeta de salida si aún no existe
    carpeta_entregables = Path(carpeta_salida)
    carpeta_entregables.mkdir(parents=True, exist_ok=True)
    # Se cargan y filtran los registros de animales y clinicas fisicas en Long Beach
    animales_lb, clinicas_lb = cargar_y_preparar_datos(
        ruta_animales= str(ruta_animales ),
        ruta_clinicas=str(ruta_clinicas),
        solo_long_beach=True,
    )

    # Se calcula la distancia minima en km y el indice de la clinica mas cercana mediante Haversine vectorizado
    dist_min, idx_min = calcular_distancia_minima_haversine(
        animales_lb["latitud"].to_numpy(),
        animales_lb["longitud"].to_numpy(),
        clinicas_lb["latitud"].to_numpy(),
        clinicas_lb["longitud"].to_numpy(),
    )

    # Se incorpora la distancia minima calculada como nueva columna en el DataFrame de animales
    animales_lb["distancia_clinica_km"] = dist_min

    # Se asigna el nombre de la clinica fisica mas proxima segun el indice minimo obtenido
    animales_lb["clinica_mas_cercana"] = clinicas_lb["nombre_clinica"].iloc[idx_min].to_numpy()

    # Se generan los rankings de cuadrantes (>=30 casos) y codigos postales (>=100 casos)
    rc = calcular_ranking_cuadrantes(animales_lb, min_casos=30)
    rz = calcular_ranking_zip(animales_lb, clinicas_lb, min_casos=100)


    """
    Grafico 1: Distribucion de distancia minima y Top 8 clinicas mas cercanas en Long Beach.
    Este grafico evalua el resultado del calculo vectorizado de Haversine sobre los rescates validos
    de Long Beach frente a las clinicas fisicas activas . El panel
    izquierdo muestra el histograma de `distancia_clinica_km` junto con su mediana y media para ver
    la concentracion de cercania y la cola hacia distancias mayores. El panel derecho muestra las 8
    clinicas fisicas que aparecen como mas cercanas con mayor frecuencia, evidenciando que sedes
    concentran mayor proximidad geografica respecto a los puntos de rescate.
    """
    # Se crea una figura de 1 fila y 2 columnas para el diagnostico de distancias y clinicas
    fig1, ax1 = plt.subplots(1, 2, figsize=(12.5, 5.0))

    # Se dibuja el histograma de distancias minimas hacia la clinica fisica mas cercana
    ax1[0].hist(
        animales_lb["distancia_clinica_km"],
        bins=35,
        color="#2b6cb0",
        edgecolor="white",
        alpha=0.9,
    )

    # Se calculan la mediana y la media para ubicarlas como lineas de referencia
    mediana_dist = animales_lb["distancia_clinica_km"].median()
    media_dist = animales_lb["distancia_clinica_km"].mean()

    # Se trazan las lineas verticales de mediana y media y se configura el panel izquierdo
    ax1[0].axvline(mediana_dist, color="#d97706", linestyle="--", linewidth=2, label=f"Mediana: {mediana_dist:.2f} km")
    ax1[0].axvline(media_dist, color="#dc2626", linestyle=":", linewidth=2, label=f"Media: {media_dist:.2f} km")
    ax1[0].set_title("Distancia a clinica mas cercana (Long Beach)")
    ax1[0].set_xlabel("Distancia minima (km)")
    ax1[0].set_ylabel("Numero de rescates")
    ax1[0].legend()

    # Se obtienen las 8 clinicas asignadas como mas cercanas con mayor frecuencia y se ordenan de menor a mayor
    top_clinicas = animales_lb["clinica_mas_cercana"].value_counts().head(8).sort_values()

    # Se grafica la barra horizontal del Top 8 de clinicas y se etiquetan los ejes
    ax1[1].barh(top_clinicas.index, top_clinicas.values, color="#0f766e", alpha=0.9)
    ax1[1].set_title("Top 8 clinicas fisicas mas cercanas (Long Beach)")
    ax1[1].set_xlabel("Casos asignados como mas cercanos")
    ax1[1].set_ylabel("Clinica")

    plt.tight_layout(rect=[0.0, 0.16, 1.0,1.0])
    # Agrega pie descriptivo al gráfico
    descripcion_fig_1=(
        "\nDistancia minima de rescates en long beach a clinicas fisicas\n"
        "Top 8 sedes con mayor proximidad."
    )
    fig1.text(
        0.01,
        0.015,
        descripcion_fig_1,
        ha="left",
        va="bottom",
        fontsize=10.7,
        color="#374151",
        style="italic"
    )
    plt.savefig(carpeta_entregables / "fig1_distancia_clinicas.png", dpi=150)
    plt.close(fig1)

    """
    Grafico 2 : Dispersion espacial de rescates y clinicas fisicas, y distancia por especie en Long Beach.
    El panel izquierdo representa en coordenadas geograficas los rescates filtrados de Long Beach
    (`animales_lb`) junto a las clinicas fisicas depuradas (`clinicas_lb`), permitiendo observar la
    distribucion espacial y detectar sectores con menor presencia de clinicas cercanas. El panel
    derecho compara mediante boxplots la distancia minima a la clinica mas cercana entre especies
    (`tipo_animal`, como DOG y CAT), facilitando detectar diferencias en la mediana, dispersion y
    valores extremos de distancia segun el tipo de animal.
    """
    # Se crea una segunda figura de 1 fila y 2 columnas para el analisis espacial y por especie
    fig2, ax2 = plt.subplots(1, 2, figsize=(13, 5))

    # Se grafican los puntos de rescates en Long Beach como nube de dispersion semitransparente
    ax2[0].scatter(
        animales_lb["longitud"],
        animales_lb["latitud"],
        s=3,
        alpha=0.18,
        color="#3b82f6",
        label=f"Rescates LB ({len(animales_lb):,})",
    )

    # Se superponen las ubicaciones de las clinicas fisicas activas con marcadores triangulares rojos
    ax2[0].scatter(
        clinicas_lb["longitud"],
        clinicas_lb["latitud"],
        s=55,
        marker="^",
        color="#dc2626",
        edgecolor="black",
        linewidth=0.6,
        label=f"Clinicas fisicas ({len(clinicas_lb)})",
    )

    # Se configuran titulo, etiquetas de ejes y leyenda del mapa de dispersion
    ax2[0].set_title("Dispersion espacial: rescates vs. clinicas en Long Beach")
    ax2[0].set_xlabel("Longitud")
    ax2[0].set_ylabel("Latitud")
    ax2[0].legend(loc="best")

    # Se extraen las especies presentes y se agrupan sus arreglos de distancia minima
    especies = animales_lb["tipo_animal"].dropna().unique()
    datos_especie = [
        animales_lb.loc[animales_lb["tipo_animal"] == esp, "distancia_clinica_km"].to_numpy()
        for esp in especies
    ]

    # Se genera el boxplot comparativo por especie y se configuran sus titulos y ejes
    ax2[1].boxplot(datos_especie, tick_labels=especies, patch_artist=True)
    ax2[1].set_title("Distancia minima a clinica por especie (Long Beach)")
    ax2[1].set_xlabel("Tipo de animal")
    ax2[1].set_ylabel("Distancia minima (km)")

    plt.tight_layout(rect=[0.0, 0.16, 1.0,1.0])
    # Agrega pie descriptivo al gráfico
    descripcion_fig_1=(
        "\nMapa de dispersion de los rescates registrados en L.B. superpuestos con la ubicacion de las clinicas fisicas activas para identificar zonas con menor cobertura cercana\n"
        "Diagrama de cajas que compara la distribucion, mediana y valores extremos de la distancia minima a la clinica segun el tipo de animal"
    )
    fig2.text(
        0.01,
        0.015,
        descripcion_fig_1,
        ha="left",
        va="bottom",
        fontsize=10.2,
        color="#374151",
        style="italic"
    )
    plt.savefig(carpeta_entregables / "fig2_espacial_especie.png", dpi=150)
    plt.close(fig2)
    """
    Grafico 3:Comparativa de codigos postales (`codigo_postal_extraido`, >=50 casos) en distancia y esterilizacion.
    Este grafico agrupa `animales_lb` por codigo postal (`908XX`) exigiendo un minimo de 50 casos
    para dar estabilidad estadistica. El panel izquierdo ordena los 10 codigos postales con mayor
    mediana de distancia a una clinica fisica, y el panel derecho muestra los 10 codigos postales con
    mayor porcentaje de animales sin esterilizar (`esta_esterilizado == 0.0`, excluyendo nulos).
    Permite comparar si los sectores con mayor brecha de distancia coinciden o no con los de mayor
    deficit de esterilizacion.
    """
    # Se trabaja sobre una copia filtrando registros que tengan codigo postal extraido valido
    df_zip50 = animales_lb.dropna(subset=["codigo_postal_extraido"]).copy()

    # Se crea una variable indicadora de no esterilizado (1.0 si es 0.0, NaN si el dato falta)
    df_zip50["no_esterilizado"] = np.where(
        df_zip50["esta_esterilizado"].isna(),
        np.nan,
        (df_zip50["esta_esterilizado"] == 0.0).astype(float),
    )

    # Se agrupan los registros por codigo postal para calcular volumen, mediana de distancia y % sin esterilizar
    resumen_zip50 = (
        df_zip50.groupby("codigo_postal_extraido", as_index=False)
        .agg(
            total_casos=("id_canil", "count"),
            mediana_km=("distancia_clinica_km", "median"),
            pct_no_est=("no_esterilizado", lambda s: s.mean() * 100.0),
        )
    )

    # Se conservan unicamente los codigos postales con al menos 50 casos registrados
    resumen_zip50 = resumen_zip50[resumen_zip50["total_casos"] >= 50]

    # Se seleccionan los Top 10 por distancia mediana y los Top 10 por porcentaje sin esterilizar
    top_dist = resumen_zip50.sort_values("mediana_km", ascending=False).head(10).sort_values("mediana_km")
    top_no_est = resumen_zip50.sort_values("pct_no_est", ascending=False).head(10).sort_values("pct_no_est")

    # Se crea la figura de dos paneles para comparar ambas metricas zonales
    fig3, ax3 = plt.subplots(1, 2, figsize=(13, 5))

    # Se grafica el panel izquierdo de distancia mediana por codigo postal
    ax3[0].barh(top_dist["codigo_postal_extraido"], top_dist["mediana_km"], color="#d97706", alpha=0.9)
    ax3[0].set_title("Top 10 ZIPs (>=50 casos) por distancia mediana")
    ax3[0].set_xlabel("Distancia mediana (km)")
    ax3[0].set_ylabel("Codigo Postal (ZIP)")

    # Se grafica el panel derecho de porcentaje sin esterilizar por codigo postal
    ax3[1].barh(top_no_est["codigo_postal_extraido"], top_no_est["pct_no_est"], color="#7c3aed", alpha=0.9)
    ax3[1].set_title("Top 10 ZIPs (>=50 casos) por % sin esterilizar")
    ax3[1].set_xlabel("Porcentaje sin esterilizar (%)")
    ax3[1].set_ylabel("Codigo Postal (ZIP)")

    plt.tight_layout(rect=[0.0, 0.16, 1.0,1.0])
    # Agrega pie descriptivo al gráfico
    descripcion_fig_1=(
        "\nComparacion entre los 10 codigos postales de L.B. (con al menos 50 casos registrados) que presentan mayor mediana de distancia hacia una clinica fisica\n"
        "Codigo postales con mayor '%' de animales sin esterelizar - contrasta si la brecha de cercania coincide con un mayor deficit de esterilizacion"
    )
    fig3.text(
        0.01,
        0.015,
        descripcion_fig_1,
        ha="left",
        va="bottom",
        fontsize=10.0,
        color="#374151",
        style="italic"
    )
    plt.savefig(carpeta_entregables / "fig3_zips_metricas.png", dpi=150)
    plt.close(fig3)


    """
    Grafico 4 : Ranking de cuadrantes (>=30 casos) y codigos postales (>=100 casos) segun indice de Prioridad.
    Este grafico resume la salida del modelado zonal (`rc` y `rz`) calculado con normalizacion Min-Max
    y los pesos calibrados del modulo (`0.20` densidad, `0.30` no esterilizados, `0.20` vulnerables,
    `0.30` distancia). El panel izquierdo presenta los 10 cuadrantes (`Z_XX_YY`) con mayor
    `indice_prioridad` (0- 100) junto a su codigo postal principal. El panel derecho muestra todos los
    codigos postales evaluados en Long Beach con su numero de clinicas fisicas y coloreados por nivel
    de prioridad (rojo >= 55, ambar entre 35 y 55, verde < 35) para identificar zonas criticas.
    """
    # Se crea la figura final con dos paneles para el ranking de cuadrantes y codigos postales
    fig4, ax4 = plt.subplots(1, 2, figsize=(13.5, 5.2))

    # Se toman los 10 cuadrantes con mayor indice de prioridad y se ordenan para la barra horizontal
    top10_cuad = rc.head(10).sort_values("indice_prioridad")
    etiquetas_cuad = [f"{r.zona_id} ({r.zip_principal})" for r in top10_cuad.itertuples()]

    # Se dibuja el panel izquierdo con el ranking de los 10 cuadrantes prioritarios
    ax4[0].barh(etiquetas_cuad, top10_cuad["indice_prioridad"], color="#dc2626", alpha=0.88)
    ax4[0].set_title("Top 10 cuadrantes (>=30 casos) - indice de Prioridad")
    ax4[0].set_xlabel("indice de Prioridad Zonal (0-100)")
    ax4[0].set_ylabel("Cuadrante (ZIP principal)")

    # Se ordena el ranking de codigos postales y se construyen etiquetas con el conteo de clinicas fisicas
    rz_plot = rz.sort_values("indice_prioridad")
    etiquetas_zip = [f"{r.codigo_postal} ({r.clinicas_fisicas} clin.)" for r in rz_plot.itertuples()]

    # Se asignan colores segun el umbral de prioridad del indice (rojo >= 55, ambar >= 35, verde < 35)
    colores_zip = [
        "#dc2626" if val >= 55 else ("#d97706" if val >= 35 else "#16a34a")
        for val in rz_plot["indice_prioridad"]
    ]

    # Se dibuja el panel derecho con el ranking completo de codigos postales evaluados
    ax4[1].barh(etiquetas_zip, rz_plot["indice_prioridad"], color=colores_zip, alpha=0.88)
    ax4[1].set_title("Ranking ZIPs (>=100 casos) - indice de Prioridad")
    ax4[1].set_xlabel("indice de Prioridad Zonal (0–100)")
    ax4[1].set_ylabel("Codigo Postal (Clinicas fisicas)")

    plt.tight_layout(rect=[0.0, 0.16, 1.0,1.0])
    # Agrega pie descriptivo al gráfico
    descripcion_fig_1=(
        "\nResultados del modelado de prioridad zonal para los 10 cuadrantes con mayor puntaje (minimo 30 casos)\n"
        "Para todos los codigos postales evaluados (minimo 100 casos), indicando el numero de clinicas fisicas y clasificandolas en niveles de prioridad alta, media y baja."
    )
    fig4.text(
        0.01,
        0.015,
        descripcion_fig_1,
        ha="left",
        va="bottom",
        fontsize=10.4,
        color="#374151",
        style="italic"
    )
    plt.savefig(carpeta_entregables / "fig4_ranking_prioridad.png", dpi=150)
    plt.close(fig4)
    return carpeta_entregables
if __name__ == "__main__":
    ejecutar_pipeline_visualizaciones()