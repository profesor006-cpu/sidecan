"""
Prueba de validación del Paso 5:
Verifica el cálculo de polígonos reales por zona ZIP (convex hull),
su visualización en Folium tanto por Índice de Prioridad como por
Cobertura Veterinaria (Desiertos), la vista de cuadrantes y el enfoque de zona.
"""

from pathlib import Path
import py_compile
import sys

V2_DIR = Path(__file__).resolve().parent.parent
if str(V2_DIR) not in sys.path:
    sys.path.insert(0, str(V2_DIR))

import app
from src.analisis_espacial import (
    PESOS_POR_DEFECTO,
    calcular_poligonos_zonas_zip,
    calcular_ranking_cuadrantes,
    calcular_ranking_zip,
)


def test_step5() -> None:
    """Valida generación de polígonos ZIP, colores de desierto, etiquetas y enfoque."""
    py_compile.compile(str(V2_DIR / "app_v2.py"), doraise=True)
    datos = app.cargar_datos_app()
    df_esp = datos["espacial"]
    df_dir = datos["directorio_vet"]
    df_lb_fis = df_dir[(df_dir["ambito"] == "Long Beach") & (df_dir["es_sede_fisica"])]

    df_zip = calcular_ranking_zip(df_esp, df_lb_fis, pesos=PESOS_POR_DEFECTO, min_casos=100)
    df_cuad = calcular_ranking_cuadrantes(df_esp, pesos=PESOS_POR_DEFECTO, min_casos=30)

    # 1. Polígonos convex hull para cada zona ZIP
    polis = calcular_poligonos_zonas_zip(df_esp)
    assert len(polis) >= 11, f"Se esperaban >= 11 polígonos ZIP, se obtuvieron {len(polis)}"
    for cp, coords in polis.items():
        assert len(coords) >= 3, f"Polígono inválido para ZIP {cp}"
        for lat, lon in coords:
            assert 33.65 <= lat <= 33.95 and -118.30 <= lon <= -117.95

    # 2. Mapa en modo Polígonos ZIP coloreado por Desiertos y enfocado en 90810
    html_zip = app.construir_mapa_folium(
        df_espacial=df_esp.head(2000),
        df_clinicas=df_dir,
        df_zonas=df_zip,
        modo_zona="Zonas por Código Postal (Polígonos ZIP)",
        mostrar_calor=True,
        mostrar_clinicas=True,
        mostrar_zonas=True,
        tiles="OpenStreetMap",
        poligonos_zip=polis,
        criterio_color="Cobertura Veterinaria (Desiertos)",
        mostrar_etiquetas_zonas=True,
        zona_enfocada="90810",
    )._repr_html_()
    assert "ZIP 90810" in html_zip and "DESIERTO" in html_zip, "Falta etiqueta de ZIP/DESIERTO en mapa"
    assert "L.polygon" in html_zip, "No se dibujaron polígonos en Folium"

    # 3. Mapa en modo Cuadrantes
    html_cuad = app.construir_mapa_folium(
        df_espacial=df_esp.head(2000),
        df_clinicas=df_dir,
        df_zonas=df_cuad,
        modo_zona="Cuadrantes (~1.1 km)",
        mostrar_calor=False,
        mostrar_clinicas=False,
        mostrar_zonas=True,
        tiles="OpenStreetMap",
        criterio_color="Índice de Prioridad (0–100)",
        mostrar_etiquetas_zonas=True,
    )._repr_html_()
    assert "L.rectangle" in html_cuad, "No se dibujaron rectángulos de cuadrantes"

    print(
        f"[OK Paso 5] Vista de zonas en mapa validada: {len(polis)} polígonos ZIP, "
        f"enfoque en 90810 y cuadrantes renderizados sin error."
    )


if __name__ == "__main__":
    test_step5()
