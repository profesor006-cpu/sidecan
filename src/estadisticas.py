"""
SIDECAN — Módulo de Estadística y Trazabilidad Sanitaria Multiespecie
====================================================================
Permite analizar cualquier subconjunto de especies seleccionadas (perros, gatos,
conejos, aves, reptiles, cobayos, fauna silvestre, etc.) con pruebas Chi2 seguras.
"""

from __future__ import annotations

import math
import numpy as np
import pandas as pd
from scipy.stats import fisher_exact

try:
    from src.data_processing import filtrar_registros_long_beach
except ModuleNotFoundError:
    from data_processing import filtrar_registros_long_beach

# Nombres cortos de los 12 meses en español
MESES_ES = {
    1: "Ene", 2: "Feb", 3: "Mar", 4: "Abr", 5: "May", 6: "Jun",
    7: "Jul", 8: "Ago", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dic",
}


def chi2_2x2(tabla: pd.DataFrame) -> tuple[float, float]:
    """Calcula Chi-cuadrado de Pearson con corrección de Yates y su p-valor exacto."""
    obs = tabla.to_numpy(dtype=np.float64)
    if obs.shape != (2, 2):
        raise ValueError("Se requiere una tabla de contingencia 2x2.")
    total = obs.sum()
    if total == 0:
        return 0.0, 1.0
    filas = obs.sum(axis=1, keepdims=True)
    cols = obs.sum(axis=0, keepdims=True)
    esperado = (filas @ cols) / total
    diff = np.maximum(np.abs(obs - esperado) - 0.5, 0.0)
    chi2 = float(np.sum((diff ** 2) / np.maximum(esperado, 1e-12)))
    p_valor = math.erfc(math.sqrt(chi2 / 2.0))
    return chi2, p_valor


def contraste_2x2_seguro(tabla: pd.DataFrame) -> tuple[float | None, float, str]:
    """
    Evalúa independencia en tablas 2x2 usando Chi² con corrección de Yates cuando todas
    las frecuencias esperadas son >= 5, o prueba exacta de Fisher en muestras pequeñas.
    """
    obs = tabla.to_numpy(dtype=np.float64)
    if obs.shape != (2, 2):
        raise ValueError("Se requiere una tabla de contingencia 2x2.")
    total = obs.sum()
    if total == 0:
        return 0.0, 1.0, "Chi² Yates"
    filas = obs.sum(axis=1, keepdims=True)
    cols = obs.sum(axis=0, keepdims=True)
    esperado = (filas @ cols) / total
    if float(np.min(esperado)) < 5.0:
        _, p_val = fisher_exact(obs)
        return None, float(p_val), "Fisher exacto (esp. < 5)"
    chi2_val, p_val = chi2_2x2(tabla)
    return chi2_val, p_val, "Chi² Yates"


def agrupar_condicion_clinica(condicion: str) -> str:
    """Agrupa los códigos detallados de ingreso en categorías clínicas legibles."""
    c = str(condicion).strip().upper()
    if c == "NORMAL":
        return "Sano / Normal"
    if c == "UNDER AGE/WEIGHT":
        return "Cría / Bajo peso"
    if c in ("ILL MILD", "ILL MODERATE"):
        return "Enfermo (Leve/Mod.)"
    if c == "ILL SEVERE":
        return "Enfermo (Grave)"
    if c in ("INJURED MILD", "INJURED MODERATE"):
        return "Herido (Leve/Mod.)"
    if c == "INJURED SEVERE":
        return "Herido (Grave)"
    if c in ("FERAL", "FRACTIOUS", "BEHAVIOR MILD", "BEHAVIOR MODERATE", "BEHAVIOR SEVERE"):
        return "Feral / Conducta"
    if c == "AGED":
        return "Edad avanzada"
    if c == "INTAKEEXAM":
        return "Evaluación de ingreso"
    return "Otra / Reporte I/I"


def cargar_base_demografica(
    ruta_animales: str,
    solo_long_beach: bool = True,
) -> pd.DataFrame:
    """
    Carga el historial limpio multiespecie y construye las variables analíticas
    para demografía, estacionalidad y trazabilidad clínica.
    """
    df = pd.read_csv(ruta_animales, low_memory=False)

    # Filtro estricto a Long Beach (incluyendo DISTRICT1-9) y excluyendo municipios limítrofes
    if solo_long_beach and "jurisdiccion" in df.columns:
        df = filtrar_registros_long_beach(df)

    for col in ("fecha_nacimiento", "fecha_ingreso", "fecha_salida"):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], format="mixed", errors="coerce")

    if "edad_meses" not in df.columns:
        df["edad_meses"] = ((df["fecha_ingreso"] - df["fecha_nacimiento"]).dt.days / 30.4375).round(1)

    if "esta_esterilizado" not in df.columns and "sexo" in df.columns:
        df["esta_esterilizado"] = df["sexo"].map({
            "Spayed": 1.0, "Neutered": 1.0, "Female": 0.0, "Male": 0.0, "Unknown": np.nan
        })

    df["anio_ingreso"] = df["fecha_ingreso"].dt.year
    df["mes_ingreso"] = df["fecha_ingreso"].dt.month
    q = df["fecha_ingreso"].dt.quarter.astype("Int64")
    df["trimestre"] = np.where(q.notna(), "T" + q.astype(str), pd.NA)
    df["grupo_condicion"] = df["condicion_ingreso"].apply(agrupar_condicion_clinica)
    df["es_grave"] = df["condicion_ingreso"].isin(["ILL SEVERE", "INJURED SEVERE"]).astype(int)
    df["es_herido_o_enfermo"] = df["condicion_ingreso"].astype(str).str.startswith(("ILL", "INJURED")).astype(int)
    df["es_under_age"] = (df["condicion_ingreso"] == "UNDER AGE/WEIGHT").astype(int)

    return df.reset_index(drop=True)


def analizar_trazabilidad_clinica(df: pd.DataFrame) -> pd.DataFrame:
    """Cruza la condición clínica de ingreso con estancia, supervivencia y desenlaces."""
    if df.empty:
        return pd.DataFrame()

    tabla = df.groupby("grupo_condicion", as_index=False).agg(
        total_casos=("id_canil", "count"),
        pct_no_esterilizados=(
            "esta_esterilizado",
            lambda s: float((1.0 - s.mean()) * 100.0) if s.notna().any() else np.nan,
        ),
        estancia_mediana_dias=("duracion_estancia", "median"),
        tasa_supervivencia_pct=(
            "sobrevivio",
            lambda s: float(s.mean() * 100.0) if s.notna().any() else np.nan,
        ),
        pct_adopcion=("tipo_salida", lambda s: float((s == "ADOPTION").mean() * 100.0)),
        pct_eutanasia=("tipo_salida", lambda s: float((s == "EUTHANASIA").mean() * 100.0)),
    )
    tabla["pct_del_total"] = (tabla["total_casos"] / max(len(df), 1)) * 100.0
    return tabla.sort_values("total_casos", ascending=False).reset_index(drop=True).round(2)


def calcular_estadisticas_distancia_dinamicas(df_esp: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Calcula tabla de tramos de distancia y pruebas Chi2 sobre el subconjunto filtrado."""
    if df_esp.empty:
        return pd.DataFrame(), pd.DataFrame()

    # Agrupación en cuatro tramos semiabiertos [a, b) de distancia hacia la clínica más cercana
    df = df_esp.copy()
    df["rango_distancia"] = pd.cut(
        df["distancia_clinica_km"],
        bins=[0.0, 0.75, 1.5, 2.5, np.inf],
        right=False,
        include_lowest=True,
        labels=["< 0.75 km", "0.75 - 1.5 km", "1.5 - 2.5 km", "≥ 2.5 km"],
    )
    tabla = df.groupby("rango_distancia", observed=False, as_index=False).agg(
        total_casos=("id_canil", "count"),
        pct_no_esterilizados=("esta_esterilizado", lambda s: float((1.0 - s.mean()) * 100.0) if s.notna().any() else np.nan),
        pct_vulnerables=("es_vulnerable", lambda s: float(s.mean() * 100.0)),
        pct_graves=("es_grave", lambda s: float(s.mean() * 100.0)),
        tasa_supervivencia_pct=("sobrevivio", lambda s: float(s.mean() * 100.0) if s.notna().any() else np.nan),
    ).round(2)

    # Contraste estadístico entre los dos extremos geográficos (< 0.75 km vs ≥ 2.5 km)
    extremos = df[(df["distancia_clinica_km"] < 0.75) | (df["distancia_clinica_km"] >= 2.5)].copy()
    extremos["grupo_dist"] = np.where(extremos["distancia_clinica_km"] >= 2.5, "≥ 2.5 km", "< 0.75 km")

    pruebas = []
    for col, nombre in [
        ("sobrevivio", "Supervivencia"),
        ("es_grave", "Condición grave al ingreso"),
        ("es_vulnerable", "Vulnerabilidad clínica"),
        ("esta_esterilizado", "Tasa de esterilización"),
    ]:
        sub = extremos.dropna(subset=[col])
        ct = pd.crosstab(sub["grupo_dist"], sub[col]) if not sub.empty else pd.DataFrame()
        if ct.shape == (2, 2):
            chi2_val, p_val, metodo = contraste_2x2_seguro(ct)
            tasas = sub.groupby("grupo_dist")[col].mean() * 100.0
            pruebas.append({
                "Indicador": nombre,
                "< 0.75 km (%)": round(float(tasas.get("< 0.75 km", np.nan)), 2),
                "≥ 2.5 km (%)": round(float(tasas.get("≥ 2.5 km", np.nan)), 2),
                "Diferencia (pp)": round(float(tasas.get("≥ 2.5 km", 0) - tasas.get("< 0.75 km", 0)), 2),
                "Estadístico": f"{chi2_val:.2f}" if chi2_val is not None else "N/A",
                "p-valor": f"{p_val:.2e}",
                "Método": metodo,
            })
    return tabla, pd.DataFrame(pruebas)


def calcular_field_vs_otc_seguro(df_demo: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compara canales FIELD vs OTC de forma segura ante filtros restrictivos."""
    fo = df_demo[df_demo["subtipo_ingreso"].isin(["FIELD", "OTC"])].copy()
    if fo.empty:
        return pd.DataFrame(), pd.DataFrame()

    # Métricas clínicas y de estancia agregadas por canal de ingreso
    resumen = fo.groupby("subtipo_ingreso", as_index=False).agg(
        total_casos=("id_canil", "count"),
        pct_no_esterilizados=("esta_esterilizado", lambda s: float((1.0 - s.mean()) * 100.0) if s.notna().any() else np.nan),
        pct_vulnerables=("es_vulnerable", lambda s: float(s.mean() * 100.0)),
        pct_herido_o_enfermo=("es_herido_o_enfermo", lambda s: float(s.mean() * 100.0)),
        pct_graves=("es_grave", lambda s: float(s.mean() * 100.0)),
        estancia_mediana_dias=("duracion_estancia", "median"),
        tasa_supervivencia_pct=("sobrevivio", lambda s: float(s.mean() * 100.0) if s.notna().any() else np.nan),
    ).round(2)

    # Pruebas de independencia 2x2 (Chi² Yates o Fisher exacto en muestras pequeñas)
    pruebas = []
    for col, nombre in [("es_grave", "Cuadros graves"), ("es_vulnerable", "Vulnerabilidad clínica"), ("sobrevivio", "Supervivencia")]:
        sub = fo.dropna(subset=[col])
        ct = pd.crosstab(sub["subtipo_ingreso"], sub[col]) if not sub.empty else pd.DataFrame()
        if ct.shape == (2, 2):
            chi2_val, p_val, metodo = contraste_2x2_seguro(ct)
            pruebas.append({
                "Contraste FIELD vs OTC": nombre,
                "Estadístico": f"{chi2_val:.2f}" if chi2_val is not None else "N/A",
                "p-valor": f"{p_val:.2e}",
                "Método": metodo,
            })
    return resumen, pd.DataFrame(pruebas)
