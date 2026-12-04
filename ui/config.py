"""
Constantes globales, rutas de datos y diccionarios de estilo para la interfaz de SIDECAN.
"""

from __future__ import annotations

from pathlib import Path

from src.analisis_espacial import ESTADOS_COBERTURA_ZIP

# Raíz del proyecto (dos niveles arriba de ui/config.py) y carpeta de datos procesados
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

# Especies seleccionadas por defecto al iniciar la aplicación
ESPECIES_INICIALES = ["Perro (DOG)", "Gato (CAT)"]

# Paleta semafórica unificada para los tres niveles de prioridad zonal
COLOR_NIVEL = {
    "Alta (Roja)": "#DC2626",
    "Media (Amarilla)": "#F59E0B",
    "Baja (Verde)": "#16A34A",
}

# Mapa de colores canónico para cobertura por ZIP (compartido con src.analisis_espacial)
COLOR_COBERTURA_ZIP = {
    ESTADOS_COBERTURA_ZIP["desierto"]: "#DC2626",
    ESTADOS_COBERTURA_ZIP["critica"]: "#F59E0B",
    ESTADOS_COBERTURA_ZIP["moderada"]: "#3B82F6",
    ESTADOS_COBERTURA_ZIP["alta"]: "#10B981",
}

# Configuración visual de iconos FontAwesome y descripciones por tipo de servicio y ámbito
ESTILO_SERVICIO_VET = {
    ("Clínica Veterinaria", "Long Beach"): {
        "color": "blue",
        "icon": "plus-square",
        "etiqueta": "Clínica Veterinaria (Long Beach)",
        "desc": "Clínica veterinaria privada con sede física fija dentro de Long Beach.",
    },
    ("Clínica Veterinaria", "Afueras de Long Beach"): {
        "color": "cadetblue",
        "icon": "plus-square",
        "etiqueta": "Clínica Veterinaria (Afueras de LB)",
        "desc": "Clínica física en municipio vecino que apoya la cobertura perimetral.",
    },
    ("ONG / Sin Fines de Lucro", "Long Beach"): {
        "color": "green",
        "icon": "heart",
        "etiqueta": "ONG / Sin Fines de Lucro (Long Beach)",
        "desc": "Organización sin fines de lucro con servicios veterinarios y esterilización subsidiada.",
    },
    ("ONG / Sin Fines de Lucro", "Afueras de Long Beach"): {
        "color": "darkgreen",
        "icon": "heart",
        "etiqueta": "ONG / Sin Fines de Lucro (Afueras de LB)",
        "desc": "ONG o centro comunitario en municipio limítrofe con atención de bajo costo.",
    },
    ("Unidad Móvil", "Long Beach"): {
        "color": "orange",
        "icon": "ambulance",
        "etiqueta": "Unidad Móvil (Long Beach)",
        "desc": "Servicio veterinario móvil o domiciliario con licencia municipal en Long Beach.",
    },
    ("Unidad Móvil", "Afueras de Long Beach"): {
        "color": "lightred",
        "icon": "ambulance",
        "etiqueta": "Unidad Móvil (Afueras de LB)",
        "desc": "Unidad veterinaria móvil regional que cubre corredores periféricos.",
    },
}

# Perfiles preconfigurados (w1, w2, w3, w4) para el calibrador del Índice Zonal
PERFILES_PESOS = {
    "Oficial SIDECAN (20/30/20/30)": (20, 30, 20, 30),
    "Equilibrado (25/25/25/25)": (25, 25, 25, 25),
    "Control Reproductivo (15/45/15/25)": (15, 45, 15, 25),
    "Emergencia Clínica (15/20/45/20)": (15, 20, 45, 20),
    "Desiertos Veterinarios (15/25/15/45)": (15, 25, 15, 45),
    "Personalizado": None,
}
