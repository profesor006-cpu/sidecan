"""
SIDECAN — Orquestador del Pipeline de Datos Multiespecie
========================================================
Lee los datasets crudos desde data/raw/, ejecuta la limpieza y cálculo de
distancias Haversine en data/ y genera los gráficos estáticos del proyecto.
"""

from __future__ import annotations

from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.visualizaciones import ejecutar_pipeline_visualizaciones

from src.analisis_espacial import (
    calcular_distancia_minima_haversine,
    cargar_y_preparar_datos,
)
from src.data_processing import (
    construir_directorio_veterinario_completo,
    limpiar_dataset_refugio_multiespecie,
    preparar_veterinarias_long_beach,
)

# Rutas de entrada (datos crudos) y salida (archivos procesados)
RAW_DIR = BASE_DIR / "data" / "raw"
DATA_DIR = BASE_DIR / "data"


def main() -> None:
    """Ejecuta la limpieza multiespecie, directorio completo LB+periferia y distancias."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    ruta_refugio_raw = RAW_DIR / "animal-shelter-intakes-and-outcomes.csv"
    ruta_vet_lb_raw = RAW_DIR / "veterinarias_long_beach_filtradas.csv"
    ruta_vet_usa_raw = RAW_DIR / "animal_hospitals_usa.csv"
    ruta_periferia_extra = RAW_DIR / "servicios_externos_periferia.csv"
    if not ruta_periferia_extra.exists() and (DATA_DIR / "servicios_externos_periferia.csv").exists():
        ruta_periferia_extra = DATA_DIR / "servicios_externos_periferia.csv"

    ruta_sh_clean = DATA_DIR / "shelter_clean_multiespecie_espanol.csv"
    ruta_vet_lb_es = DATA_DIR / "veterinarias_long_beach_espanol.csv"
    ruta_directorio_completo = DATA_DIR / "directorio_veterinario_completo.csv"
    ruta_animales_dist = DATA_DIR / "animales_multiespecie_lb_con_distancia.csv"

    print("SIDECAN : GENERANDO DATASETS MULTIESPECIE Y DIRECTORIO AMPLIADO")
    # 1. Limpieza multiespecie del refugio
    df_sh = limpiar_dataset_refugio_multiespecie(str(ruta_refugio_raw), en_espanol=True)
    df_sh.to_csv(ruta_sh_clean, index=False)

    # 2. Estandarización del padrón municipal de Long Beach y directorio completo LB + Periferia
    df_vet = preparar_veterinarias_long_beach(str(ruta_vet_lb_raw))
    df_vet.to_csv(ruta_vet_lb_es, index=False)

    df_dir_completo = construir_directorio_veterinario_completo(
        ruta_vet_lb_es=str(ruta_vet_lb_es),
        ruta_vet_usa=str(ruta_vet_usa_raw),
        ruta_periferia_extra=str(ruta_periferia_extra),
    )
    df_dir_completo.to_csv(ruta_directorio_completo, index=False)

    # 3. Cruce espacial Haversine base (contra clínicas físicas de Long Beach)
    animales_lb, clinicas_lb = cargar_y_preparar_datos(
        ruta_animales=str(ruta_sh_clean),
        ruta_clinicas=str(ruta_vet_lb_es),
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
    animales_lb.to_csv(ruta_animales_dist, index=False)

    ejecutar_pipeline_visualizaciones(
        ruta_animales=ruta_sh_clean,
        ruta_clinicas=ruta_vet_lb_es,
        carpeta_salida=BASE_DIR / "entregables_sic",
    )
    print(f"[OK] Rescates limpios multiespecie: {len(df_sh):,}")
    print(f"[OK] Rescates LB geolocalizados: {len(animales_lb):,} | Especies: {animales_lb['tipo_animal'].nunique()}")
    print(f"[OK] Directorio veterinario completo: {len(df_dir_completo)} servicios (LB + Afueras)")
    print(f"[OK] Resultados guardados en {DATA_DIR} y gráficos en {BASE_DIR / 'entregables_sic'}")

if __name__ == "__main__":
    main()
