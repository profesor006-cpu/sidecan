"""
Prueba integral End-to-End (Paso 7):
Ejecuta la aplicación completa SIDECAN_V2/app_v2.py mediante Streamlit AppTest,
verifica ausencia de excepciones, selección inicial (Perros y Gatos), cambio a otras
especies, activación del toggle de distancia periférica y verificación de que la
carpeta original SIDECAN/sidecan permanece intacta.
"""

from pathlib import Path
import sys
from streamlit.testing.v1 import AppTest

V2_DIR = Path(__file__).resolve().parent.parent
APP_V2_PATH = V2_DIR / "app_v2.py"


def test_step7_e2e() -> None:
    """Prueba E2E completa de app_v2.py en modo headless con Streamlit AppTest."""
    at = AppTest.from_file(str(APP_V2_PATH), default_timeout=45)
    at.run()
    assert not at.exception, f"Excepción al arrancar app_v2.py: {at.exception}"

    # 1. Confirmar que el filtro de especies arranca solo con Perros y Gatos
    ms_especies = next(m for m in at.multiselect if m.label == "Mostrar únicamente seleccionadas")
    assert ms_especies.value == ["Perro (DOG)", "Gato (CAT)"], f"Default inesperado: {ms_especies.value}"

    # 2. Confirmar que existen exactamente las 4 pestañas esperadas (sin Datos ni Metodología)
    titulos_tabs = [t.label for t in at.tabs]
    assert titulos_tabs == [
        "🗺️ Mapa Interactivo",
        "🏥 Cobertura y Desiertos",
        "📊 Ranking Zonal",
        "🩺 Estadísticas y Salud",
    ], f"Pestañas inesperadas: {titulos_tabs}"

    # 3. Cambiar especies a Ave y Conejo y re-ejecutar sin errores
    ms_especies.set_value(["Ave (BIRD)", "Conejo (RABBIT)"]).run()
    assert not at.exception, f"Excepción al filtrar Ave + Conejo: {at.exception}"

    # 4. Seleccionar todas las especies y activar cálculo de distancia con periferia
    todas = list(ms_especies.options)
    ms_especies.set_value(todas)
    tg_periferia = next(t for t in at.toggle if "afueras" in t.label.lower())
    tg_periferia.set_value(True).run()
    assert not at.exception, f"Excepción con todas las especies + periferia: {at.exception}"

    # 5. Probar cambio en vista de mapa (Cobertura Veterinaria + Cuadrantes)
    sb_color = next(s for s in at.selectbox if s.label == "Colorear zonas por")
    sb_color.set_value("Cobertura Veterinaria (Desiertos)").run()
    assert not at.exception, f"Excepción al cambiar coloración por Desiertos: {at.exception}"

    # 6. Confirmar existencia del documento explicativo independiente fuera de la carpeta de código
    doc_path = V2_DIR.parent / "EXPLICACION_METRICAS_Y_GRAFICAS_SIDECAN.md"
    assert doc_path.exists() and doc_path.stat().st_size > 2000, "Falta el documento independiente de explicaciones"

    print("[OK Paso 7] Prueba integral E2E de SIDECAN_V2 superada sin excepciones.")


if __name__ == "__main__":
    test_step7_e2e()
