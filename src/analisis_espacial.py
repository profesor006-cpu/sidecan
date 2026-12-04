"""
SIDECAN — Módulo de Análisis Geoespacial Multiespecie
=====================================================
Calcula distancias geodésicas (Haversine), normalización segura ante especies
sin registro de esterilización, rankings zonales (cuadrantes y ZIP) y métricas
de cobertura veterinaria.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

try:
    from src.data_processing import (
        corregir_nombre_clinicas_lb,
        filtrar_registros_long_beach,
        parsear_booleano_serie,
    )
except ModuleNotFoundError:
    from data_processing import (
        corregir_nombre_clinicas_lb,
        filtrar_registros_long_beach,
        parsear_booleano_serie,
    )

# Pesos oficiales por defecto del Índice de Prioridad Zonal (suman 1.0)
PESOS_POR_DEFECTO = {
    "densidad": 0.20,          # w1: volumen total de rescates en la zona
    "no_esterilizados": 0.30,  # w2: déficit reproductivo (% sin esterilizar)
    "vulnerables": 0.20,       # w3: gravedad/vulnerabilidad clínica al ingreso
    "distancia": 0.30,         # w4: aislamiento geográfico (km a sede física cercana)
}

# Umbrales oficiales de clasificación del semáforo de prioridad: [0, baja_max), [baja_max, media_max), [media_max, 100]
UMBRALES_PRIORIDAD_CUAD = (35.0, 50.0)
UMBRALES_PRIORIDAD_ZIP = (35.0, 55.0)

# Etiquetas canónicas compartidas entre análisis espacial y gráficos de cobertura ZIP
ESTADOS_COBERTURA_ZIP = {
    "desierto": "🔴 Desierto Veterinario (0 sedes)",
    "critica": "🟠 Cobertura Crítica (1–2)",
    "moderada": "🟡 Cobertura Moderada (3–4)",
    "alta": "🟢 Cobertura Alta (5+)",
}


def _normalizar_cp_serie(serie: pd.Series) -> pd.Series:
    """Normaliza códigos postales a texto limpio sin '.0', preservando nulos como NaN."""
    s = serie.astype(str).str.replace(r"\.0$", "", regex=True).str.strip()
    return s.replace({"": np.nan, "nan": np.nan, "None": np.nan, "<NA>": np.nan})


def limpiar_coordenadas(
    df: pd.DataFrame,
    lat_col: str = "latitud",
    lon_col: str = "longitud",
    lat_bounds: tuple = (33.70, 33.90),
    lon_bounds: tuple = (-118.25, -118.00),
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Separa filas con coordenadas geográficas válidas dentro del área de estudio."""
    df_copy = df.copy()
    df_copy[lat_col] = pd.to_numeric(df_copy[lat_col], errors="coerce")
    df_copy[lon_col] = pd.to_numeric(df_copy[lon_col], errors="coerce")

    lat_min, lat_max = lat_bounds
    lon_min, lon_max = lon_bounds

    es_valida = (
        df_copy[lat_col].notna()
        & df_copy[lon_col].notna()
        & np.isfinite(df_copy[lat_col])
        & np.isfinite(df_copy[lon_col])
        & (df_copy[lat_col] != 0.0)
        & (df_copy[lon_col] != 0.0)
        & df_copy[lat_col].between(lat_min, lat_max)
        & df_copy[lon_col].between(lon_min, lon_max)
    )
    return df_copy.loc[es_valida].copy(), df_copy.loc[~es_valida].copy()


def cargar_y_preparar_datos(
    ruta_animales: str,
    ruta_clinicas: str,
    solo_long_beach: bool = True,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Carga los rescates multiespecie válidos en calle y las clínicas físicas base de LB."""
    df_animales_raw = pd.read_csv(ruta_animales, low_memory=False)
    df_clinicas_raw = pd.read_csv(ruta_clinicas, low_memory=False)

    # Clínicas físicas activas dentro de Long Beach (para distancia base oficial)
    clinicas_ok, _ = limpiar_coordenadas(df_clinicas_raw)
    filtro_fisicas = (
        clinicas_ok["negocio_desde_casa"].astype(str).str.strip().str.lower() != "yes"
    ) & (
        clinicas_ok["descripcion_licencia"].astype(str).str.strip().str.lower()
        != "mobile services - misc."
    )
    clinicas_limpias = corregir_nombre_clinicas_lb(clinicas_ok.loc[filtro_fisicas].copy())
    clinicas_limpias["nombre_clinica"] = (
        clinicas_limpias["nombre_comercial"]
        .fillna(clinicas_limpias["nombre_propietario"])
        .astype(str)
        .str.strip()
    )
    clinicas_limpias = clinicas_limpias.drop_duplicates(
        subset=["latitud", "longitud"], keep="first"
    ).reset_index(drop=True)

    # Animales con coordenada válida en vía pública
    animales_ok, _ = limpiar_coordenadas(df_animales_raw)
    if "es_coord_valida_mapa" in animales_ok.columns:
        flag_mapa = animales_ok["es_coord_valida_mapa"].astype(str).str.lower() == "true"
        animales_ok = animales_ok.loc[flag_mapa].copy()

    # Filtro estricto a Long Beach (incluyendo DISTRICT1-9) y excluyendo municipios limítrofes
    if solo_long_beach and "jurisdiccion" in animales_ok.columns:
        animales_ok = filtrar_registros_long_beach(animales_ok)

    animales_ok["codigo_postal_extraido"] = (
        animales_ok["cruce_calle"].astype(str).str.extract(r"\b(908\d{2})\b")
    )
    return animales_ok.reset_index(drop=True), clinicas_limpias


def calcular_distancia_minima_haversine(
    lat_animales: np.ndarray,
    lon_animales: np.ndarray,
    lat_clinicas: np.ndarray,
    lon_clinicas: np.ndarray,
    radio_tierra_km: float = 6371.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Calcula vectorizadamente en NumPy la distancia mínima (km) al servicio más cercano."""
    lat_a = np.asarray(lat_animales, dtype=np.float64)
    lon_a = np.asarray(lon_animales, dtype=np.float64)
    lat_c = np.asarray(lat_clinicas, dtype=np.float64)
    lon_c = np.asarray(lon_clinicas, dtype=np.float64)

    if len(lat_a) == 0:
        return np.empty(0, dtype=np.float64), np.empty(0, dtype=np.int64)
    if len(lat_c) == 0:
        raise ValueError("Se requiere al menos una clínica con coordenadas válidas para calcular distancias.")

    lat1 = np.radians(lat_a)[:, np.newaxis]
    lon1 = np.radians(lon_a)[:, np.newaxis]
    lat2 = np.radians(lat_c)[np.newaxis, :]
    lon2 = np.radians(lon_c)[np.newaxis, :]

    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = np.sin(dlat / 2.0) ** 2 + np.cos(lat1) * np.cos(lat2) * (np.sin(dlon / 2.0) ** 2)
    distancias_km = 2.0 * radio_tierra_km * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0)))

    idx_min = np.argmin(distancias_km, axis=1)
    dist_min = distancias_km[np.arange(len(lat1)), idx_min]
    return dist_min, idx_min


def min_max_norm(serie: pd.Series) -> pd.Series:
    """
    Normaliza una serie numérica a [0, 1] con protección frente a valores NaN.
    Si todos los valores son NaN o constantes (rango == 0), retorna 0.0 para
    no invalidar el Índice de Prioridad en especies sin dato de esterilización.
    """
    if serie.empty or not serie.notna().any():
        return pd.Series(0.0, index=serie.index)
    # Relleno con la mediana del conjunto válido para preservar el orden relativo sin NaN
    serie_segura = serie.fillna(serie.median())
    rango = serie_segura.max() - serie_segura.min()
    if rango == 0 or pd.isna(rango):
        return pd.Series(0.0, index=serie.index)
    return (serie_segura - serie_segura.min()) / rango


def validar_pesos(pesos: dict) -> tuple[float, float, float, float]:
    """Valida que los cuatro pesos existan, no sean negativos y sumen 1.0."""
    w1 = float(pesos["densidad"])
    w2 = float(pesos["no_esterilizados"])
    w3 = float(pesos["vulnerables"])
    w4 = float(pesos["distancia"])
    if any(w < 0.0 for w in (w1, w2, w3, w4)):
        raise ValueError("Los pesos no pueden ser negativos.")
    suma = w1 + w2 + w3 + w4
    if not np.isclose(suma, 1.0, atol=1e-6):
        raise ValueError(f"Los pesos deben sumar 1.0, pero suman {suma:.4f}")
    return w1, w2, w3, w4


def calcular_ranking_cuadrantes(
    df_animales: pd.DataFrame,
    pesos: dict = None,
    step_lat: float = 0.010,
    step_lon: float = 0.012,
    lat_origen: float = 33.70,
    lon_origen: float = -118.25,
    min_casos: int = 30,
) -> pd.DataFrame:
    """Agrupa los rescates seleccionados en cuadrantes (~1.1 km) y calcula el Índice Zonal."""
    if df_animales.empty:
        return pd.DataFrame()

    pesos = pesos or PESOS_POR_DEFECTO
    w1, w2, w3, w4 = validar_pesos(pesos)

    df = df_animales.copy()
    df["grid_lat"] = np.floor((df["latitud"] - lat_origen) / step_lat).astype(int)
    df["grid_lon"] = np.floor((df["longitud"] - lon_origen) / step_lon).astype(int)
    fmt_lat = df["grid_lat"].apply(lambda v: f"N{abs(v):02d}" if v < 0 else f"{v:02d}")
    fmt_lon = df["grid_lon"].apply(lambda v: f"N{abs(v):02d}" if v < 0 else f"{v:02d}")
    df["zona_id"] = "Z_" + fmt_lat + "_" + fmt_lon

    zonas = df.groupby(["zona_id", "grid_lat", "grid_lon"], as_index=False).agg(
        total_casos=("id_canil", "count"),
        casos_perros=("tipo_animal", lambda s: int((s == "DOG").sum())),
        casos_gatos=("tipo_animal", lambda s: int((s == "CAT").sum())),
        casos_otras_especies=("tipo_animal", lambda s: int((~s.isin(["DOG", "CAT"])).sum())),
        tasa_esterilizados=("esta_esterilizado", lambda s: float(s.mean()) if s.notna().any() else np.nan),
        pct_vulnerables=("es_vulnerable", lambda s: float(s.mean() * 100.0)),
        distancia_media_km=("distancia_clinica_km", "mean"),
        distancia_mediana_km=("distancia_clinica_km", "median"),
        lat_centro=("latitud", "mean"),
        lon_centro=("longitud", "mean"),
        cruce_referencia=("cruce_calle", lambda s: s.mode().iloc[0] if len(s.mode()) > 0 else "N/A"),
        zip_principal=(
            "codigo_postal_extraido",
            lambda s: s.dropna().mode().iloc[0] if len(s.dropna().mode()) > 0 else "Sin ZIP",
        ),
        clinica_mas_cercana_frecuente=(
            "clinica_mas_cercana",
            lambda s: s.mode().iloc[0] if len(s.mode()) > 0 else "N/A",
        ),
    )

    zonas["pct_no_esterilizados"] = (1.0 - zonas["tasa_esterilizados"]) * 100.0
    zonas["lat_min_celda"] = lat_origen + zonas["grid_lat"] * step_lat
    zonas["lat_max_celda"] = zonas["lat_min_celda"] + step_lat
    zonas["lon_min_celda"] = lon_origen + zonas["grid_lon"] * step_lon
    zonas["lon_max_celda"] = zonas["lon_min_celda"] + step_lon

    zonas = zonas[zonas["total_casos"] >= min_casos].copy()
    if zonas.empty:
        return pd.DataFrame()

    zonas["norm_densidad"] = min_max_norm(zonas["total_casos"])
    zonas["norm_no_esterilizados"] = min_max_norm(zonas["pct_no_esterilizados"])
    zonas["norm_vulnerables"] = min_max_norm(zonas["pct_vulnerables"])
    zonas["norm_distancia"] = min_max_norm(zonas["distancia_media_km"])

    zonas["indice_prioridad"] = (
        w1 * zonas["norm_densidad"]
        + w2 * zonas["norm_no_esterilizados"]
        + w3 * zonas["norm_vulnerables"]
        + w4 * zonas["norm_distancia"]
    ) * 100.0

    zonas["nivel_prioridad"] = pd.cut(
        zonas["indice_prioridad"],
        bins=[0.0, UMBRALES_PRIORIDAD_CUAD[0], UMBRALES_PRIORIDAD_CUAD[1], 100.01],
        right=False,
        include_lowest=True,
        labels=["Baja (Verde)", "Media (Amarilla)", "Alta (Roja)"],
    )

    zonas = zonas.sort_values("indice_prioridad", ascending=False).reset_index(drop=True)
    zonas.insert(0, "ranking", np.arange(1, len(zonas) + 1))

    cols_orden = [
        "ranking", "zona_id", "zip_principal", "nivel_prioridad", "indice_prioridad",
        "total_casos", "casos_perros", "casos_gatos", "casos_otras_especies",
        "pct_no_esterilizados", "pct_vulnerables",
        "distancia_media_km", "distancia_mediana_km",
        "norm_densidad", "norm_no_esterilizados", "norm_vulnerables", "norm_distancia",
        "cruce_referencia", "clinica_mas_cercana_frecuente",
        "lat_centro", "lon_centro",
        "lat_min_celda", "lat_max_celda", "lon_min_celda", "lon_max_celda",
    ]
    return zonas[cols_orden].round(4)


def calcular_ranking_zip(
    df_animales: pd.DataFrame,
    df_clinicas: pd.DataFrame,
    pesos: dict = None,
    min_casos: int = 100,
) -> pd.DataFrame:
    """Genera el ranking macro por Código Postal (ZIP) con conteo de clínicas físicas."""
    if df_animales.empty:
        return pd.DataFrame()

    pesos = pesos or PESOS_POR_DEFECTO
    w1, w2, w3, w4 = validar_pesos(pesos)

    # Normaliza códigos postales de clínicas y animales a texto limpio sin '.0'
    clin_zips = _normalizar_cp_serie(df_clinicas["codigo_postal"]).dropna()
    clin_por_zip = clin_zips.value_counts().to_dict()

    zips_validos = df_animales.copy()
    zips_validos["codigo_postal_extraido"] = _normalizar_cp_serie(zips_validos["codigo_postal_extraido"])
    zips_validos = zips_validos.dropna(subset=["codigo_postal_extraido"])
    if zips_validos.empty:
        return pd.DataFrame()

    zips = (
        zips_validos.groupby("codigo_postal_extraido", as_index=False)
        .agg(
            total_casos=("id_canil", "count"),
            casos_perros=("tipo_animal", lambda s: int((s == "DOG").sum())),
            casos_gatos=("tipo_animal", lambda s: int((s == "CAT").sum())),
            casos_otras_especies=("tipo_animal", lambda s: int((~s.isin(["DOG", "CAT"])).sum())),
            pct_no_esterilizados=(
                "esta_esterilizado",
                lambda s: float((1.0 - s.mean()) * 100.0) if s.notna().any() else np.nan,
            ),
            pct_vulnerables=("es_vulnerable", lambda s: float(s.mean() * 100.0)),
            distancia_media_km=("distancia_clinica_km", "mean"),
            distancia_mediana_km=("distancia_clinica_km", "median"),
            lat_centro=("latitud", "mean"),
            lon_centro=("longitud", "mean"),
        )
    )
    zips = zips.rename(columns={"codigo_postal_extraido": "codigo_postal"})
    zips = zips[zips["total_casos"] >= min_casos].copy()
    if zips.empty:
        return pd.DataFrame()

    zips["clinicas_fisicas"] = zips["codigo_postal"].map(clin_por_zip).fillna(0).astype(int)

    zips["indice_prioridad"] = (
        w1 * min_max_norm(zips["total_casos"])
        + w2 * min_max_norm(zips["pct_no_esterilizados"])
        + w3 * min_max_norm(zips["pct_vulnerables"])
        + w4 * min_max_norm(zips["distancia_media_km"])
    ) * 100.0

    zips["nivel_prioridad"] = pd.cut(
        zips["indice_prioridad"],
        bins=[0.0, UMBRALES_PRIORIDAD_ZIP[0], UMBRALES_PRIORIDAD_ZIP[1], 100.01],
        right=False,
        include_lowest=True,
        labels=["Baja (Verde)", "Media (Amarilla)", "Alta (Roja)"],
    )

    zips = zips.sort_values("indice_prioridad", ascending=False).reset_index(drop=True)
    zips.insert(0, "ranking", np.arange(1, len(zips) + 1))

    cols = [
        "ranking", "codigo_postal", "nivel_prioridad", "indice_prioridad",
        "clinicas_fisicas", "total_casos", "casos_perros", "casos_gatos", "casos_otras_especies",
        "pct_no_esterilizados", "pct_vulnerables",
        "distancia_media_km", "distancia_mediana_km",
        "lat_centro", "lon_centro",
    ]
    return zips[cols].round(4)


def recalcular_distancias_animales(
    df_animales: pd.DataFrame,
    df_directorio_vet: pd.DataFrame,
    incluir_periferia: bool = False,
) -> pd.DataFrame:
    """
    Recalcula dinámicamente distancia_clinica_km y clinica_mas_cercana para cada
    rescate frente a las sedes físicas activas (solo Long Beach o incluyendo periferia).
    """
    if df_animales.empty or df_directorio_vet.empty:
        return df_animales

    sedes = df_directorio_vet[parsear_booleano_serie(df_directorio_vet["es_sede_fisica"])].copy()
    if not incluir_periferia and "ambito" in sedes.columns:
        sedes = sedes[sedes["ambito"] == "Long Beach"].copy()

    if sedes.empty:
        return df_animales

    dist_min, idx_min = calcular_distancia_minima_haversine(
        df_animales["latitud"].to_numpy(),
        df_animales["longitud"].to_numpy(),
        sedes["latitud"].to_numpy(),
        sedes["longitud"].to_numpy(),
    )
    df_out = df_animales.copy()
    df_out["distancia_clinica_km"] = dist_min
    df_out["clinica_mas_cercana"] = sedes["nombre_clinica"].iloc[idx_min].to_numpy()
    return df_out


def convex_hull_2d(puntos: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """
    Calcula la envolvente convexa (Andrew's monotone chain) en Python puro
    sobre coordenadas (lat, lon) para dibujar polígonos reales de zonas ZIP.
    """
    pts = sorted(set((float(p[0]), float(p[1])) for p in puntos))
    if len(pts) <= 2:
        return pts

    def cross(o: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower: list[tuple[float, float]] = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)

    upper: list[tuple[float, float]] = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)

    return lower[:-1] + upper[:-1]


def calcular_poligonos_zonas_zip(
    df_espacial: pd.DataFrame,
    min_puntos: int = 10,
) -> dict[str, list[list[float]]]:
    """
    Construye un diccionario {codigo_postal: [[lat, lon], ...]} con los polígonos
    aproximados de cada zona ZIP en Long Beach tras depurar valores atípicos (2%-98%).
    """
    poligonos: dict[str, list[list[float]]] = {}
    if df_espacial.empty or "codigo_postal_extraido" not in df_espacial.columns:
        return poligonos

    sub = df_espacial.dropna(subset=["codigo_postal_extraido", "latitud", "longitud"]).copy()
    sub["codigo_postal_extraido"] = (
        sub["codigo_postal_extraido"].astype(str).str.replace(r"\.0$", "", regex=True)
    )

    for zp, grp in sub.groupby("codigo_postal_extraido"):
        if len(grp) < min_puntos:
            continue
        # Recorte de percentiles extremos (2%-98%) cuando hay muestra suficiente para evitar polígonos deformados
        if len(grp) >= 30:
            lat_lo, lat_hi = grp["latitud"].quantile([0.02, 0.98])
            lon_lo, lon_hi = grp["longitud"].quantile([0.02, 0.98])
            grp_clean = grp[
                grp["latitud"].between(lat_lo, lat_hi) & grp["longitud"].between(lon_lo, lon_hi)
            ]
            if len(grp_clean) >= 3:
                grp = grp_clean

        hull = convex_hull_2d(list(zip(grp["latitud"].tolist(), grp["longitud"].tolist())))
        if len(hull) >= 3:
            poligonos[str(zp)] = [[float(lat), float(lon)] for lat, lon in hull]

    return poligonos


def calcular_cobertura_por_distrito(df_directorio_vet: pd.DataFrame) -> pd.DataFrame:
    """
    Calcula la cobertura veterinaria de los 9 Distritos Municipales de Long Beach (D1–D9),
    garantizando que los distritos sin servicios (D6 y D7) aparezcan explícitamente como
    'Desierto Veterinario'.
    """
    lb = df_directorio_vet[df_directorio_vet["ambito"] == "Long Beach"].copy()
    lb["distrito_int"] = pd.to_numeric(lb["distrito_municipal"], errors="coerce")

    filas = []
    for d in range(1, 10):
        sub = lb[lb["distrito_int"] == d]
        priv = int((sub["categoria_servicio"] == "Clínica Veterinaria").sum())
        ong = int((sub["categoria_servicio"] == "ONG / Sin Fines de Lucro").sum())
        mov = int((sub["categoria_servicio"] == "Unidad Móvil").sum())
        sedes = int(parsear_booleano_serie(sub["es_sede_fisica"]).sum()) if not sub.empty else 0
        total = priv + ong + mov

        if sedes == 0:
            estado = "🔴 Desierto Veterinario"
        elif sedes <= 2:
            estado = "🟠 Cobertura Baja"
        elif sedes <= 5:
            estado = "🟡 Cobertura Media"
        else:
            estado = "🟢 Cobertura Alta"

        filas.append({
            "distrito": d,
            "distrito_etiqueta": f"Distrito {d}",
            "total_servicios": total,
            "sedes_fisicas": sedes,
            "clinicas_privadas": priv,
            "ongs": ong,
            "unidades_moviles": mov,
            "estado_cobertura": estado,
        })

    return pd.DataFrame(filas)


def calcular_cobertura_por_zona_zip(
    df_espacial: pd.DataFrame,
    df_directorio_vet: pd.DataFrame,
    min_casos: int = 50,
) -> pd.DataFrame:
    """
    Cruza la oferta veterinaria dentro de Long Beach (Clínicas, ONGs y Unidades Móviles)
    frente al volumen de rescates por Código Postal (ZIP) para detectar desiertos zonales.
    """
    if df_espacial.empty:
        return pd.DataFrame()

    lb_srv = df_directorio_vet[df_directorio_vet["ambito"] == "Long Beach"].copy()
    lb_srv["cp_limpio"] = lb_srv["codigo_postal"].astype(str).str.replace(r"\.0$", "", regex=True).str.strip()

    esp = df_espacial.dropna(subset=["codigo_postal_extraido"]).copy()
    esp["cp_limpio"] = esp["codigo_postal_extraido"].astype(str).str.replace(r"\.0$", "", regex=True).str.strip()

    demanda = esp.groupby("cp_limpio", as_index=False).agg(
        total_casos=("id_canil", "count"),
        distancia_media_km=("distancia_clinica_km", "mean"),
    )
    demanda = demanda[demanda["total_casos"] >= min_casos].copy()

    filas = []
    for _, row in demanda.iterrows():
        cp = str(row["cp_limpio"])
        sub_srv = lb_srv[lb_srv["cp_limpio"] == cp]
        priv = int((sub_srv["categoria_servicio"] == "Clínica Veterinaria").sum())
        ong = int((sub_srv["categoria_servicio"] == "ONG / Sin Fines de Lucro").sum())
        mov = int((sub_srv["categoria_servicio"] == "Unidad Móvil").sum())
        sedes = int(parsear_booleano_serie(sub_srv["es_sede_fisica"]).sum()) if not sub_srv.empty else 0
        total_srv = priv + ong + mov
        casos = int(row["total_casos"])
        casos_por_sede = round(casos / sedes, 1) if sedes > 0 else np.nan

        if sedes == 0:
            estado = ESTADOS_COBERTURA_ZIP["desierto"]
        elif sedes <= 2:
            estado = ESTADOS_COBERTURA_ZIP["critica"]
        elif sedes <= 4:
            estado = ESTADOS_COBERTURA_ZIP["moderada"]
        else:
            estado = ESTADOS_COBERTURA_ZIP["alta"]

        filas.append({
            "codigo_postal": cp,
            "total_casos": casos,
            "sedes_fisicas": sedes,
            "clinicas_privadas": priv,
            "ongs": ong,
            "unidades_moviles": mov,
            "total_servicios": total_srv,
            "casos_por_sede": casos_por_sede,
            "distancia_media_km": round(float(row["distancia_media_km"]), 2),
            "estado_cobertura": estado,
        })

    df_out = pd.DataFrame(filas)
    if df_out.empty:
        return df_out
    return df_out.sort_values(["sedes_fisicas", "total_casos"], ascending=[True, False]).reset_index(drop=True)


def calcular_resumen_periferia(df_directorio_vet: pd.DataFrame) -> pd.DataFrame:
    """Resume los servicios veterinarios en municipios limítrofes fuera de Long Beach."""
    per = df_directorio_vet[df_directorio_vet["ambito"] == "Afueras de Long Beach"].copy()
    if per.empty:
        return pd.DataFrame()

    res = per.groupby("ciudad", as_index=False).agg(
        total_servicios=("nombre_clinica", "count"),
        clinicas_privadas=("categoria_servicio", lambda s: int((s == "Clínica Veterinaria").sum())),
        ongs=("categoria_servicio", lambda s: int((s == "ONG / Sin Fines de Lucro").sum())),
        unidades_moviles=("categoria_servicio", lambda s: int((s == "Unidad Móvil").sum())),
    )
    return res.sort_values("total_servicios", ascending=False).reset_index(drop=True)
