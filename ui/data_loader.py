"""
Carga en caché de datasets procesados, filtrado multiespecie y normalización de pesos.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st

from src.analisis_espacial import (
    PESOS_POR_DEFECTO,
    calcular_poligonos_zonas_zip,
    recalcular_distancias_animales,
)
from src.data_processing import parsear_booleano_serie
from src.estadisticas import cargar_base_demografica
from ui.config import DATA_DIR


def datos_procesados_disponibles() -> bool:
    """Verifica que existan los CSV multiespecie y el directorio veterinario completo en data/."""
    requeridos = [
        DATA_DIR / "animales_multiespecie_lb_con_distancia.csv",
        DATA_DIR / "shelter_clean_multiespecie_espanol.csv",
        DATA_DIR / "directorio_veterinario_completo.csv",
    ]
    return all(p.exists() for p in requeridos)


@st.cache_data(show_spinner="Cargando datasets multiespecie y directorio veterinario...")
def cargar_datos_app() -> dict:
    """Carga en caché los rescates multiespecie, base demográfica y directorio completo LB + periferia."""
    ruta_esp = DATA_DIR / "animales_multiespecie_lb_con_distancia.csv"
    ruta_sh = DATA_DIR / "shelter_clean_multiespecie_espanol.csv"
    ruta_dir = DATA_DIR / "directorio_veterinario_completo.csv"

    # Carga de registros geolocalizados y normalización del código postal como texto
    df_esp = pd.read_csv(ruta_esp, low_memory=False)
    if "codigo_postal_extraido" in df_esp.columns:
        df_esp["codigo_postal_extraido"] = (
            df_esp["codigo_postal_extraido"]
            .astype(str)
            .str.replace(r"\.0$", "", regex=True)
            .replace("nan", np.nan)
        )
    # Conversión de columnas temporales a datetime
    for col in ("fecha_nacimiento", "fecha_ingreso", "fecha_salida"):
        if col in df_esp.columns:
            df_esp[col] = pd.to_datetime(df_esp[col], errors="coerce")

    # Banderas binarias para filtros y métricas de gravedad clínica
    df_esp["es_grave"] = df_esp["condicion_ingreso"].isin(["ILL SEVERE", "INJURED SEVERE"]).astype(int)
    df_esp["es_herido_o_enfermo"] = (
        df_esp["condicion_ingreso"].astype(str).str.startswith(("ILL", "INJURED")).astype(int)
    )
    df_esp["es_under_age"] = (df_esp["condicion_ingreso"] == "UNDER AGE/WEIGHT").astype(int)

    # Carga de la base demográfica completa (incluye registros sin coordenada válida en calle)
    df_demo = cargar_base_demografica(ruta_animales=str(ruta_sh), solo_long_beach=True)

    # Enriquecer la base demográfica con código postal y clínica más cercana por id_canil
    # para que las búsquedas textuales por ZIP o clínica coincidan en ambas bases
    cols_geo = ["id_canil", "codigo_postal_extraido", "clinica_mas_cercana"]
    if all(c in df_esp.columns for c in cols_geo):
        df_demo = df_demo.merge(
            df_esp[cols_geo].drop_duplicates(subset=["id_canil"]),
            on="id_canil",
            how="left",
        )

    # Carga y tipado seguro del directorio veterinario unificado (Long Beach + periferia)
    df_directorio = pd.read_csv(ruta_dir, low_memory=False)
    df_directorio["codigo_postal"] = (
        df_directorio["codigo_postal"].astype(str).str.replace(r"\.0$", "", regex=True).replace("nan", "N/D")
    )
    df_directorio["es_sede_fisica"] = parsear_booleano_serie(df_directorio["es_sede_fisica"])

    return {
        "espacial": df_esp,
        "demografico": df_demo,
        "directorio_vet": df_directorio,
    }


@st.cache_data(show_spinner=False)
def obtener_bases_con_distancia(incluir_periferia: bool) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Retorna (df_esp, df_demo) con distancias y clínica más cercana actualizadas según
    se incluyan o no clínicas de la periferia, cachéado por el estado booleano.
    """
    datos = cargar_datos_app()
    df_esp = datos["espacial"]
    df_demo = datos["demografico"]
    df_dir = datos["directorio_vet"]
    if not incluir_periferia or df_esp.empty:
        return df_esp, df_demo

    df_esp_rec = recalcular_distancias_animales(df_esp, df_dir, incluir_periferia=True)
    mapa_clin = df_esp_rec.drop_duplicates(subset=["id_canil"]).set_index("id_canil")["clinica_mas_cercana"]
    df_demo_rec = df_demo.copy()
    clin_actualizada = df_demo_rec["id_canil"].map(mapa_clin)
    df_demo_rec["clinica_mas_cercana"] = clin_actualizada.combine_first(df_demo_rec["clinica_mas_cercana"])
    return df_esp_rec, df_demo_rec


@st.cache_data(max_entries=16, show_spinner=False)
def calcular_poligonos_zonas_zip_cached(df_esp_f: pd.DataFrame) -> dict[str, list[list[float]]]:
    """Versión cacheada del cálculo de envolventes convexas por código postal."""
    return calcular_poligonos_zonas_zip(df_esp_f)


def aplicar_filtros(
    df: pd.DataFrame,
    especies_sel: list[str],
    rango_anios: tuple,
    canales: list | None,
    condicion: str,
    estado_repro: str,
    busqueda: str,
) -> pd.DataFrame:
    """
    Filtra el DataFrame (espacial o demográfico) conservando únicamente
    las especies seleccionadas por el usuario y los criterios clínicos/temporales.
    """
    if not especies_sel or (canales is not None and len(canales) == 0):
        return df.iloc[0:0].copy()

    # Filtro temporal por rango de años de ingreso
    mask = df["anio_ingreso"].between(rango_anios[0], rango_anios[1])

    # Filtrado multiespecie sobre la etiqueta legible en español
    if "especie_es" in df.columns:
        mask &= df["especie_es"].isin(especies_sel)

    # Filtro por canal de ingreso (si es None no filtra; si es [] ya retornó vacío)
    if canales is not None:
        mask &= df["subtipo_ingreso"].isin(canales)

    # Filtro por severidad o vulnerabilidad clínica al ingreso
    if condicion == "Solo Vulnerables":
        mask &= df["es_vulnerable"] == 1
    elif condicion == "Solo Cuadros Graves":
        mask &= df["es_grave"] == 1

    # Filtro por estado reproductivo conocido
    if estado_repro == "Sin Esterilizar":
        mask &= df["esta_esterilizado"] == 0.0
    elif estado_repro == "Esterilizados":
        mask &= df["esta_esterilizado"] == 1.0

    # Búsqueda textual insensible a mayúsculas sobre cruce, ZIP o clínica cercana
    texto = busqueda.strip()
    if texto:
        cols_busq = [c for c in ("cruce_calle", "codigo_postal_extraido", "clinica_mas_cercana") if c in df.columns]
        if cols_busq:
            mask_txt = pd.Series(False, index=df.index)
            for col in cols_busq:
                mask_txt |= df[col].astype(str).str.contains(texto, case=False, regex=False, na=False)
            mask &= mask_txt

    return df.loc[mask].copy()


def normalizar_pesos_desde_sliders(w_den: int, w_est: int, w_vul: int, w_dist: int) -> dict:
    """Normaliza 4 pesos no negativos de barra lateral para que sumen exactamente 1.0."""
    w_den = max(0, int(w_den))
    w_est = max(0, int(w_est))
    w_vul = max(0, int(w_vul))
    w_dist = max(0, int(w_dist))
    total = w_den + w_est + w_vul + w_dist
    if total <= 0:
        return dict(PESOS_POR_DEFECTO)
    return {
        "densidad": w_den / total,
        "no_esterilizados": w_est / total,
        "vulnerables": w_vul / total,
        "distancia": w_dist / total,
    }
