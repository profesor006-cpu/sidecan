"""
Prueba de validación del Paso 6:
Verifica la cobertura veterinaria por distrito municipal (D1–D9),
la detección de desiertos veterinarios (Distritos 6 y 7, y ZIPs 90806 y 90810)
y el resumen de municipios periféricos fuera de Long Beach.
"""

from pathlib import Path
import py_compile
import sys

V2_DIR = Path(__file__).resolve().parent.parent
if str(V2_DIR) not in sys.path:
    sys.path.insert(0, str(V2_DIR))

import app
from src.analisis_espacial import (
    calcular_cobertura_por_distrito,
    calcular_cobertura_por_zona_zip,
    calcular_resumen_periferia,
)


def test_step6() -> None:
    """Valida métricas de cobertura por distrito, zona ZIP y periferia."""
    py_compile.compile(str(V2_DIR / "app_v2.py"), doraise=True)
    datos = app.cargar_datos_app()
    df_esp = datos["espacial"]
    df_dir = datos["directorio_vet"]

    # 1. Cobertura por Distrito Municipal (exactamente 9 distritos)
    cob_dist = calcular_cobertura_por_distrito(df_dir)
    assert len(cob_dist) == 9, f"Se esperaban 9 distritos, se obtuvieron {len(cob_dist)}"
    assert cob_dist["total_servicios"].sum() == 34, "La suma de servicios en LB debe ser 34"
    d6 = cob_dist[cob_dist["distrito"] == 6].iloc[0]
    d7 = cob_dist[cob_dist["distrito"] == 7].iloc[0]
    assert d6["sedes_fisicas"] == 0 and "Desierto" in d6["estado_cobertura"]
    assert d7["sedes_fisicas"] == 0 and "Desierto" in d7["estado_cobertura"]

    # 2. Cobertura por Zona ZIP (90806 y 90810 deben aparecer como Desierto Veterinario)
    cob_zip = calcular_cobertura_por_zona_zip(df_esp, df_dir, min_casos=100)
    assert not cob_zip.empty
    desiertos_zip = set(cob_zip[cob_zip["sedes_fisicas"] == 0]["codigo_postal"].astype(str))
    assert {"90806", "90810"}.issubset(desiertos_zip), f"Faltan desiertos ZIP esperados: {desiertos_zip}"

    # 3. Resumen de cobertura en municipios periféricos
    cob_per = calcular_resumen_periferia(df_dir)
    ciudades_per = set(cob_per["ciudad"].astype(str))
    for esperada in ("Signal Hill", "San Pedro", "Seal Beach", "Bellflower", "Cerritos", "Carson"):
        assert esperada in ciudades_per, f"Falta ciudad periférica {esperada}"

    print(
        f"[OK Paso 6] Cobertura validada: 9 distritos (D6=0, D7=0), "
        f"desiertos ZIP={sorted(desiertos_zip)}, municipios periféricos={len(cob_per)}."
    )


if __name__ == "__main__":
    test_step6()
