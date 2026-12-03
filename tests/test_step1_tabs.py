"""
Prueba de validación del Paso 1:
Verifica compilación sintáctica y ausencia total de las pestañas
'Datos y Exportación' y 'Metodología' en SIDECAN_V2/app_v2.py.
"""

from pathlib import Path
import ast
import py_compile

APP_PATH = Path(__file__).resolve().parent.parent / "app_v2.py"


def test_step1() -> None:
    """Ejecuta las aserciones de estructura de pestañas para el Paso 1."""
    # 1. Validar que app_v2.py compila sin errores de sintaxis
    py_compile.compile(str(APP_PATH), doraise=True)

    # 2. Revisar cadenas literales del AST para confirmar las pestañas definidas
    codigo = APP_PATH.read_text(encoding="utf-8")
    assert "Datos y Exportación" not in codigo, "Error: aún aparece 'Datos y Exportación' en app_v2.py"
    assert "Metodología" not in codigo, "Error: aún aparece 'Metodología' en app_v2.py"

    # 3. Confirmar que existen las 4 pestañas objetivo en st.tabs(...)
    tree = ast.parse(codigo)
    literales = {node.value for node in ast.walk(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str)}
    esperadas = {
        "🗺️ Mapa Interactivo",
        "🏥 Cobertura y Desiertos",
        "📊 Ranking Zonal",
        "🩺 Estadísticas y Salud",
    }
    faltantes = esperadas - literales
    assert not faltantes, f"Faltan pestañas esperadas: {faltantes}"
    print("[OK Paso 1] app_v2.py compila y eliminó correctamente Datos/Exportación y Metodología.")


if __name__ == "__main__":
    test_step1()
