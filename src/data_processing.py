"""
SIDECAN — Módulo de Limpieza y Preparación Multiespecie
=======================================================
Limpia y estandariza los registros del refugio de animales en situación de calle
(STRAY) para todas las especies y construye el directorio unificado de servicios
veterinarios.
"""

from __future__ import annotations

import os
import warnings
import numpy as np
import pandas as pd

# Límites geográficos (Bounding Box) para Long Beach y entorno inmediato
BBOX_LAT = (33.70, 33.90)
BBOX_LON = (-118.25, -118.00)

# Mapeo legible al español para todas las especies presentes en el refugio
ESPECIES_ES = {
    "DOG": "Perro (DOG)",
    "CAT": "Gato (CAT)",
    "RABBIT": "Conejo (RABBIT)",
    "BIRD": "Ave (BIRD)",
    "REPTILE": "Reptil (REPTILE)",
    "GUINEA PIG": "Cobayo (GUINEA PIG)",
    "WILD": "Fauna Silvestre (WILD)",
    "LIVESTOCK": "Ganado (LIVESTOCK)",
    "OTHER": "Otro (OTHER)",
    "AMPHIBIAN": "Anfibio (AMPHIBIAN)",
}

# Diccionario de traducción de columnas del dataset del refugio
RENOMBRAR_REFUGIO_ES = {
    "Kennel ID": "id_canil",
    "Animal ID": "id_animal",
    "Animal Type": "tipo_animal",
    "Sex": "sexo",
    "DOB": "fecha_nacimiento",
    "Intake Date": "fecha_ingreso",
    "Outcome Date": "fecha_salida",
    "Intake Condition": "condicion_ingreso",
    "Intake Subtype": "subtipo_ingreso",
    "Outcome Type": "tipo_salida",
    "intake_duration": "duracion_estancia",
    "was_outcome_alive": "salio_con_vida",
    "Jurisdiction": "jurisdiccion",
    "Crossing": "cruce_calle",
    "latitude": "latitud",
    "longitude": "longitud",
}

# Diccionario de traducción del padrón municipal de veterinarias de Long Beach
RENOMBRAR_VET_LB_ES = {
    "objectid": "id_objeto",
    "license #": "numero_licencia",
    "dba": "nombre_comercial",
    "owner name": "nombre_propietario",
    "license description": "descripcion_licencia",
    "site location": "direccion_sitio",
    "zip code": "codigo_postal",
    "latitude": "latitud",
    "longitude": "longitud",
    "x": "coordenada_x",
    "y": "coordenada_y",
    "license status": "estado_licencia",
    "start date": "fecha_inicio",
    "inactive date": "fecha_inactividad",
    "milestone date": "fecha_hito",
    "milestone": "hito",
    "company type": "tipo_empresa",
    "# employees": "num_empleados",
    "# units": "num_unidades",
    "business activity": "actividad_comercial",
    "home-based business": "negocio_desde_casa",
    "independent contractor": "contratista_independiente",
    "class description": "descripcion_clase",
    "exempt (nonprofit)": "exento_sin_fines_lucro",
    "outside city": "fuera_de_ciudad",
    "bid merchant": "distrito_comercial_comerciantes",
    "bid property": "distrito_comercial_propiedad",
    "bid tourism": "distrito_comercial_turismo",
    "council district": "distrito_municipal",
    "census tract": "sector_censal",
    "milestone simple": "hito_resumido",
    "former rda": "antigua_rda",
}


def parsear_booleano_serie(serie: pd.Series) -> pd.Series:
    """Convierte de forma segura booleanos, números o cadenas ('True'/'False') sin usar astype(bool)."""
    if pd.api.types.is_bool_dtype(serie):
        return serie.fillna(False)
    valores_true = {"true", "1", "1.0", "yes", "si", "sí", "t", "y"}
    return serie.astype(str).str.strip().str.lower().isin(valores_true)


def corregir_nombre_clinicas_lb(df: pd.DataFrame) -> pd.DataFrame:
    """Corrige registros municipales con nombre comercial y propietario invertidos."""
    df_out = df.copy()
    col_com = "nombre_comercial" if "nombre_comercial" in df_out.columns else "dba"
    col_prop = "nombre_propietario" if "nombre_propietario" in df_out.columns else "owner name"
    if col_com in df_out.columns and col_prop in df_out.columns:
        mask_gentle = df_out[col_prop].astype(str).str.upper().str.contains("GENTLE CARE PET CLINIC", na=False)
        df_out.loc[mask_gentle, col_com] = "GENTLE CARE PET CLINIC"
    return df_out


def filtrar_registros_long_beach(df: pd.DataFrame) -> pd.DataFrame:
    """Conserva únicamente registros de Long Beach (incluyendo DISTRICT1–9) y excluye municipios vecinos."""
    if df.empty or "jurisdiccion" not in df.columns:
        return df.copy()

    jur = df["jurisdiccion"].astype(str).str.strip().str.upper()
    mask_lb = (jur == "LONG BEACH") | jur.str.match(r"^DISTRICT\s*[1-9]$", na=False)
    df_lb = df.loc[mask_lb].copy()

    if "cruce_calle" in df_lb.columns:
        cruce = df_lb["cruce_calle"].astype(str)
        patron_vecino = (
            r"(?:,\s*CERRITOS|\bCERRITOS\s+CA|\bCERR\s+CA|"
            r"\bSIGNAL\s+HILL\b|\bLOS\s+ALAMITOS\b|\bSEAL\s+BEACH\b|\bLAKEWOOD\b|\b907\d{2}\b)"
        )
        mask_vecino = (
            cruce.str.contains(patron_vecino, case=False, regex=True, na=False)
            & ~cruce.str.contains(r"LONG\s+BEACH|\b908\d{2}\b", case=False, regex=True, na=False)
        )
        df_lb = df_lb.loc[~mask_vecino].copy()

    return df_lb


def limpiar_dataset_refugio_multiespecie(ruta_csv: str, en_espanol: bool = True) -> pd.DataFrame:
    """
    Limpia el historial del refugio conservando TODAS las especies animales
    en situación de calle (Intake Type == 'STRAY').
    """
    df_raw = pd.read_csv(ruta_csv, low_memory=False)

    # 1. Filtro base: todos los animales en situación de calle
    df = df_raw[df_raw["Intake Type"] == "STRAY"].copy()
    df["Animal Type"] = df["Animal Type"].astype(str).str.strip().str.upper()

    # 2. Eliminar duplicados administrativos conservando reingresos por Animal ID
    df = df[df["Outcome Type"] != "DUPLICATE"].copy()
    df = df.drop_duplicates(subset=["Kennel ID", "Intake Date"]).copy()

    # 3. Parseo estricto y coherencia de fechas
    for col in ["DOB", "Intake Date", "Outcome Date"]:
        df[col] = pd.to_datetime(df[col], format="mixed", errors="coerce")

    # Conservar serie histórica sistemática desde 2017
    df = df[df["Intake Date"] >= "2017-01-01"].copy()
    df = df[df["Outcome Date"].isna() | (df["Outcome Date"] >= df["Intake Date"])].copy()

    # Anular fechas de nacimiento posteriores al ingreso (errores de captura)
    df.loc[df["DOB"] > df["Intake Date"], "DOB"] = pd.NaT

    # Variables temporales derivadas para análisis de cohortes y estacionalidad
    df["edad_meses"] = ((df["Intake Date"] - df["DOB"]).dt.days / 30.4375).round(1)
    df["anio_ingreso"] = df["Intake Date"].dt.year
    df["mes_ingreso"] = df["Intake Date"].dt.month

    # 4. Validar duración de estadía no negativa
    df = df[df["intake_duration"].isna() | (df["intake_duration"] >= 0)].copy()

    # 5. Separar sexo biológico y estado de esterilización (NaN para sexo desconocido)
    df["sexo_biologico"] = df["Sex"].map({
        "Spayed": "Female",
        "Neutered": "Male",
        "Female": "Female",
        "Male": "Male",
        "Unknown": "Unknown",
    }).fillna("Unknown")

    df["esta_esterilizado"] = df["Sex"].map({
        "Spayed": 1.0,
        "Neutered": 1.0,
        "Female": 0.0,
        "Male": 0.0,
        "Unknown": np.nan,
    })

    # 6. Normalizar condición clínica al ingreso y bandera de vulnerabilidad
    df["Intake Condition"] = (
        df["Intake Condition"]
        .astype(str)
        .str.upper()
        .str.strip()
        .str.replace(r"\s+", " ", regex=True)
        .replace({"ILL MODERATETE": "ILL MODERATE"})
    )

    condiciones_vulnerables = {
        "UNDER AGE/WEIGHT",
        "ILL MILD", "ILL MODERATE", "ILL SEVERE",
        "INJURED MILD", "INJURED MODERATE", "INJURED SEVERE",
        "AGED", "WELFARE SEIZURES",
    }
    df["es_vulnerable"] = df["Intake Condition"].isin(condiciones_vulnerables).astype(int)
    df["Intake Subtype"] = df["Intake Subtype"].fillna("UNKNOWN").astype(str).str.upper().str.strip()

    # 7. Indicador depurado de supervivencia (evita falsos vivos en salidas DISPOSAL)
    df["sobrevivio"] = np.where(
        df["outcome_is_dead"], 0.0,
        np.where(df["outcome_is_alive"] & df["Outcome Type"].notna(), 1.0, np.nan),
    )
    df["was_outcome_alive"] = np.where(df["sobrevivio"].notna(), df["sobrevivio"], 0).astype(int)

    # 8. Depuración geográfica dentro del bounding box regional
    df = df.dropna(subset=["latitude", "longitude"]).copy()
    df = df[(df["latitude"] != 0) & (df["longitude"] != 0)].copy()
    df = df[
        df["latitude"].between(*BBOX_LAT) &
        df["longitude"].between(*BBOX_LON)
    ].copy()

    # 9. Auditoría de la "Trampa del Refugio" y coordenadas genéricas
    lat_r = df["latitude"].round(4)
    lon_r = df["longitude"].round(4)

    mask_refugio_real = (
        ((lat_r == 33.8096) & (lon_r == -118.0826)) |
        ((lat_r == 33.8093) & (lon_r == -118.0826)) |
        df["Crossing"].astype(str).str.contains(r"7700.*SPRING", case=False, regex=True, na=False) |
        df["Intake Subtype"].isin(["AT SHELTER", "ABAN SHLTR", "BORN@SHELT"])
    )
    mask_centroide_lb = (lat_r == 33.7701) & (lon_r == -118.1937)
    mask_crossing_nulo = df["Crossing"].isna()
    df["es_coord_valida_mapa"] = ~(mask_refugio_real | mask_centroide_lb | mask_crossing_nulo)

    # Etiqueta legible de especie en español para los filtros de la interfaz
    df["especie_es"] = df["Animal Type"].map(ESPECIES_ES).fillna(df["Animal Type"])

    cols_finales = [
        "Kennel ID", "Animal ID", "Animal Type", "especie_es",
        "Sex", "sexo_biologico", "esta_esterilizado",
        "DOB", "Intake Date", "Outcome Date", "anio_ingreso", "mes_ingreso", "edad_meses",
        "Intake Condition", "es_vulnerable", "Intake Subtype",
        "Outcome Type", "intake_duration", "was_outcome_alive", "sobrevivio",
        "Jurisdiction", "Crossing", "latitude", "longitude", "es_coord_valida_mapa",
    ]
    df_out = df[cols_finales].reset_index(drop=True)
    if en_espanol:
        df_out = df_out.rename(columns=RENOMBRAR_REFUGIO_ES)
    return df_out


def preparar_veterinarias_long_beach(ruta_csv: str) -> pd.DataFrame:
    """Estandariza al esquema en español el padrón municipal de veterinarias de Long Beach."""
    df_raw = pd.read_csv(ruta_csv, low_memory=False)
    df_es = df_raw.rename(columns=RENOMBRAR_VET_LB_ES)
    return corregir_nombre_clinicas_lb(df_es)


def _haversine_matriz_km(
    lat1: np.ndarray,
    lon1: np.ndarray,
    lat2: np.ndarray,
    lon2: np.ndarray,
) -> np.ndarray:
    """Calcula la matriz de distancias Haversine (km) entre dos arreglos de coordenadas."""
    r = 6371.0
    la1 = np.radians(lat1)[:, np.newaxis]
    lo1 = np.radians(lon1)[:, np.newaxis]
    la2 = np.radians(lat2)[np.newaxis, :]
    lo2 = np.radians(lon2)[np.newaxis, :]
    dlat = la2 - la1
    dlon = lo2 - lo1
    a = np.sin(dlat / 2.0) ** 2 + np.cos(la1) * np.cos(la2) * (np.sin(dlon / 2.0) ** 2)
    return 2.0 * r * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0)))


def construir_directorio_veterinario_completo(
    ruta_vet_lb_es: str,
    ruta_vet_usa: str,
    ruta_periferia_extra: str | None = None,
) -> pd.DataFrame:
    """
    Construye el directorio unificado de servicios veterinarios combinando:
    1) Padrón municipal oficial de Long Beach (34 licencias: Clínicas, ONGs y Unidades Móviles).
    2) Clínicas veterinarias de municipios vecinos (Signal Hill 90755, Bellflower, Cerritos,
       Carson, Compton, Cypress, Los Alamitos, San Pedro, etc.) desde animal_hospitals_usa.csv.
    3) Catálogo verificado de ONGs y Unidades Móviles en la periferia de Long Beach.
    """
    # --- BLOQUE A: Padrón municipal oficial de Long Beach (34 licencias activas) ---
    df_lb = pd.read_csv(ruta_vet_lb_es, low_memory=False)
    df_lb["latitud"] = pd.to_numeric(df_lb["latitud"], errors="coerce")
    df_lb["longitud"] = pd.to_numeric(df_lb["longitud"], errors="coerce")
    df_lb = df_lb.dropna(subset=["latitud", "longitud"]).copy()

    # Corrige el registro donde nombre_comercial y nombre_propietario venían invertidos
    df_lb = corregir_nombre_clinicas_lb(df_lb)

    df_lb["nombre_clinica"] = (
        df_lb["nombre_comercial"]
        .fillna(df_lb["nombre_propietario"])
        .astype(str)
        .str.strip()
    )

    # Clasificación exclusiva en 3 categorías: ONG, Unidad Móvil o Clínica Veterinaria
    es_ong_lb = df_lb["exento_sin_fines_lucro"].astype(str).str.strip().str.lower() == "yes"
    es_movil_lb = (
        (df_lb["descripcion_licencia"].astype(str).str.strip().str.lower() == "mobile services - misc.")
        | (df_lb["negocio_desde_casa"].astype(str).str.strip().str.lower() == "yes")
    )

    df_lb["categoria_servicio"] = np.where(
        es_ong_lb,
        "ONG / Sin Fines de Lucro",
        np.where(es_movil_lb, "Unidad Móvil", "Clínica Veterinaria"),
    )

    # Descripción legible del servicio para popups informativos en el mapa
    desc_lb = np.where(
        es_ong_lb,
        "Organización sin fines de lucro con servicios veterinarios / esterilización subsidiada en Long Beach.",
        np.where(
            es_movil_lb,
            "Servicio veterinario móvil o domiciliario con licencia activa en Long Beach ("
            + df_lb["descripcion_licencia"].fillna("Móvil").astype(str)
            + ").",
            "Clínica veterinaria privada con sede física fija ("
            + df_lb["descripcion_licencia"].fillna("Veterinaria").astype(str)
            + ").",
        ),
    )

    bloque_lb = pd.DataFrame({
        "nombre_clinica": df_lb["nombre_clinica"],
        "categoria_servicio": df_lb["categoria_servicio"],
        "ambito": "Long Beach",
        "ciudad": "Long Beach",
        "direccion_sitio": df_lb["direccion_sitio"].fillna("N/D").astype(str).str.strip(),
        "codigo_postal": df_lb["codigo_postal"].astype(str).str.replace(r"\.0$", "", regex=True).str.strip(),
        "distrito_municipal": pd.to_numeric(df_lb["distrito_municipal"], errors="coerce"),
        "telefono": "N/D",
        "num_empleados": pd.to_numeric(df_lb["num_empleados"], errors="coerce"),
        "es_sede_fisica": ~es_movil_lb,
        "descripcion_servicio": desc_lb,
        "fuente_datos": "Padrón Municipal Long Beach",
        "latitud": df_lb["latitud"],
        "longitud": df_lb["longitud"],
    })

    # --- BLOQUE B: Clínicas externas en el anillo metropolitano alrededor de Long Beach ---
    df_usa = pd.read_csv(ruta_vet_usa, low_memory=False)
    df_usa = df_usa[df_usa["state"].astype(str).str.strip().str.upper().isin(["CA", "CALIFORNIA"])].copy()
    df_usa["latitude"] = pd.to_numeric(df_usa["latitude"], errors="coerce")
    df_usa["longitude"] = pd.to_numeric(df_usa["longitude"], errors="coerce")
    df_usa = df_usa.dropna(subset=["latitude", "longitude"]).copy()

    # Anillo geográfico que abarca municipios limítrofes (Signal Hill, Carson, Bellflower, Cerritos, San Pedro, etc.)
    df_usa = df_usa[
        df_usa["latitude"].between(33.70, 33.93)
        & df_usa["longitude"].between(-118.32, -118.02)
    ].copy()

    # Conservar clínicas fuera de Long Beach + Signal Hill (90755, enclave independiente que USPS etiqueta Long Beach)
    cp_str = df_usa["postal_code"].astype(str).str.replace(r"\.0$", "", regex=True).str.strip()
    ciudad_str = df_usa["city"].astype(str).str.strip()
    es_signal_hill = cp_str == "90755"
    df_usa = df_usa[(ciudad_str.str.upper() != "LONG BEACH") | es_signal_hill].copy()

    # Excluir instalaciones no aplicables a animales de compañía o ya curadas manualmente
    patron_excluir = r"Equine|Animal Care Contrl|Animal Removal|Los Angeles County Animal"
    df_usa = df_usa[~df_usa["name"].astype(str).str.contains(patron_excluir, case=False, regex=True, na=False)].copy()
    # Normalizar erratas tipográficas conocidas y capitalización de redes
    df_usa["name"] = (
        df_usa["name"]
        .astype(str)
        .str.strip()
        .str.replace(r"\bBanfirld\b", "Banfield", regex=True)
        .str.replace(r"^Vca\b", "VCA", regex=True)
    )
    df_usa["_cp_norm"] = df_usa["postal_code"].astype(str).str.replace(r"\.0$", "", regex=True).str.strip()
    df_usa["_name_norm"] = df_usa["name"].str.lower()
    # Priorizar direcciones físicas frente a apartados postales (PO Box) al deduplicar por nombre+ZIP
    df_usa["_es_pobox"] = df_usa["address"].astype(str).str.contains(r"\bP\.?\s*O\.?\s*Box\b", case=False, regex=True, na=False)
    df_usa = df_usa.sort_values("_es_pobox", ascending=True)
    df_usa = df_usa.drop_duplicates(subset=["_name_norm", "_cp_norm"], keep="first")
    df_usa = df_usa.drop_duplicates(subset=["name", "address"], keep="first")
    df_usa = df_usa.drop_duplicates(subset=["latitude", "longitude"], keep="first").copy()
    df_usa = df_usa.drop(columns=["_cp_norm", "_name_norm", "_es_pobox"])

    # Deduplicar espacialmente (< 0.15 km) contra las sedes ya registradas en el padrón de Long Beach
    if not df_usa.empty and not bloque_lb.empty:
        dist_m = _haversine_matriz_km(
            df_usa["latitude"].to_numpy(),
            df_usa["longitude"].to_numpy(),
            bloque_lb["latitud"].to_numpy(),
            bloque_lb["longitud"].to_numpy(),
        )
        df_usa = df_usa.loc[dist_m.min(axis=1) >= 0.15].copy()

    ciudad_limpia = np.where(
        df_usa["postal_code"].astype(str).str.replace(r"\.0$", "", regex=True).str.strip() == "90755",
        "Signal Hill",
        df_usa["city"].astype(str).str.strip(),
    )
    es_ong_usa = df_usa["name"].astype(str).str.contains(
        r"Rescue|Humane|SPCA|Society", case=False, regex=True, na=False
    )

    bloque_usa = pd.DataFrame({
        "nombre_clinica": df_usa["name"].astype(str).str.strip(),
        "categoria_servicio": np.where(es_ong_usa, "ONG / Sin Fines de Lucro", "Clínica Veterinaria"),
        "ambito": "Afueras de Long Beach",
        "ciudad": ciudad_limpia,
        "direccion_sitio": df_usa["address"].fillna("N/D").astype(str).str.strip(),
        "codigo_postal": df_usa["postal_code"].astype(str).str.replace(r"\.0$", "", regex=True).str.strip(),
        "distrito_municipal": np.nan,
        "telefono": df_usa["phone"].fillna("N/D").astype(str).str.strip(),
        "num_empleados": np.nan,
        "es_sede_fisica": True,
        "descripcion_servicio": np.where(
            es_ong_usa,
            "Organización sin fines de lucro o centro de rescate en municipio limítrofe (" + pd.Series(ciudad_limpia, index=df_usa.index) + ").",
            "Clínica veterinaria privada en municipio vecino (" + pd.Series(ciudad_limpia, index=df_usa.index) + ") con cobertura perimetral.",
        ),
        "fuente_datos": "Directorio Veterinario USA (Periferia)",
        "latitud": df_usa["latitude"],
        "longitud": df_usa["longitude"],
    })

    # --- BLOQUE C: Catálogo curado de ONGs y Unidades Móviles en la periferia ---
    bloques = [bloque_lb]
    if ruta_periferia_extra and os.path.exists(ruta_periferia_extra):
        bloque_extra = pd.read_csv(ruta_periferia_extra, low_memory=False)
        bloque_extra["codigo_postal"] = (
            bloque_extra["codigo_postal"].astype(str).str.replace(r"\.0$", "", regex=True).str.strip()
        )
        bloque_extra["distrito_municipal"] = pd.to_numeric(bloque_extra["distrito_municipal"], errors="coerce")
        bloque_extra["num_empleados"] = pd.to_numeric(bloque_extra["num_empleados"], errors="coerce")
        bloque_extra["es_sede_fisica"] = parsear_booleano_serie(bloque_extra["es_sede_fisica"])
        if not bloque_extra.empty:
            bloques.append(bloque_extra)
    elif ruta_periferia_extra:
        warnings.warn(
            f"No se encontró el catálogo opcional de periferia '{ruta_periferia_extra}'; "
            "se construirá el directorio únicamente con Padrón LB y Directorio USA.",
            stacklevel=2,
        )
    bloques.append(bloque_usa)

    # Unificar bloques manteniendo prioridad: Padrón LB > Catálogo periferia > USA
    directorio = pd.concat(bloques, ignore_index=True)
    directorio["telefono"] = (
        directorio["telefono"]
        .fillna("N/D")
        .astype(str)
        .str.strip()
        .replace({"": "N/D", "nan": "N/D", "None": "N/D"})
    )
    directorio = directorio.drop_duplicates(subset=["latitud", "longitud"], keep="first").reset_index(drop=True)
    return directorio
