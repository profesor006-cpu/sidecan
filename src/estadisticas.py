"""
SIDECAN v2 — Módulo de Estadística y Trazabilidad Sanitaria Multiespecie
=======================================================================
Permite analizar cualquier subconjunto de especies seleccionadas (perros, gatos,
conejos, aves, reptiles, cobayos, fauna silvestre, etc.) con pruebas Chi2 seguras.
"""

from __future__ import annotations

import math
import numpy as np
import pandas as pd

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

    # Filtro estricto a Long Beach excluyendo direcciones explícitas de Cerritos
    if solo_long_beach and "jurisdiccion" in df.columns:
        df = df[df["jurisdiccion"].astype(str).str.strip().str.upper() == "LONG BEACH"].copy()
        mask_cerritos = (
            df["cruce_calle"]
            .astype(str)
            .str.contains(r"(?:,\s*CERRITOS|\bCERRITOS\s+CA|\bCERR\s+CA)", case=False, regex=True, na=False)
            & ~df["cruce_calle"]
            .astype(str)
            .str.contains(r"LONG\s+BEACH", case=False, regex=True, na=False)
        )
        df = df.loc[~mask_cerritos].copy()

    for col in ("fecha_nacimiento", "fecha_ingreso", "fecha_salida"):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")

    if "edad_meses" not in df.columns:
        df["edad_meses"] = ((df["fecha_ingreso"] - df["fecha_nacimiento"]).dt.days / 30.4375).round(1)

    if "esta_esterilizado" not in df.columns and "sexo" in df.columns:
        df["esta_esterilizado"] = df["sexo"].map({
            "Spayed": 1.0, "Neutered": 1.0, "Female": 0.0, "Male": 0.0, "Unknown": np.nan
        })

    df["anio_ingreso"] = df["fecha_ingreso"].dt.year
    df["mes_ingreso"] = df["fecha_ingreso"].dt.month
    df["trimestre"] = "T" + df["fecha_ingreso"].dt.quarter.astype(str)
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
            lambda s: float(s.mean() * 100.0) if s.notna().any() else 0.0,
        ),
        pct_adopcion=("tipo_salida", lambda s: float((s == "ADOPTION").mean() * 100.0)),
        pct_eutanasia=("tipo_salida", lambda s: float((s == "EUTHANASIA").mean() * 100.0)),
    )
    tabla["pct_del_total"] = (tabla["total_casos"] / max(len(df), 1)) * 100.0
    return tabla.sort_values("total_casos", ascending=False).reset_index(drop=True).round(2)
