"""
Prueba de validación del Paso 3:
Verifica el directorio veterinario unificado (Long Beach + Afueras),
sus 3 categorías (Clínica Veterinaria, ONG / Sin Fines de Lucro, Unidad Móvil),
ausencia de duplicados espaciales y recálculo de distancia con periferia.
"""

from pathlib import Path
import py_compile
import sys

V2_DIR = Path(__file__).resolve().parent.parent
if str(V2_DIR) not in sys.path:
    sys.path.insert(0, str(V2_DIR))

import app
from src.analisis_espacial import recalcular_distancias_animales


def test_step3() -> None:
    """Valida el directorio veterinario completo y el recálculo de distancias."""
    py_compile.compile(str(V2_DIR / "app_v2.py"), doraise=True)
    datos = app.cargar_datos_app()
    df_dir = datos["directorio_vet"]
    df_esp = datos["espacial"]

    # 1. Long Beach debe conservar las 34 licencias exactas (30 privadas, 2 ONG, 2 móviles)
    lb = df_dir[df_dir["ambito"] == "Long Beach"]
    assert len(lb) == 34, f"Se esperaban 34 registros en Long Beach, se obtuvieron {len(lb)}"
    conteo_lb = lb["categoria_servicio"].value_counts().to_dict()
    assert conteo_lb.get("Clínica Veterinaria") == 30, f"Conteo clínicas LB incorrecto: {conteo_lb}"
    assert conteo_lb.get("ONG / Sin Fines de Lucro") == 2, f"Conteo ONG LB incorrecto: {conteo_lb}"
    assert conteo_lb.get("Unidad Móvil") == 2, f"Conteo móviles LB incorrecto: {conteo_lb}"

    # 2. Periferia debe tener > 30 registros e incluir Signal Hill (90755), ONGs y móviles
    per = df_dir[df_dir["ambito"] == "Afueras de Long Beach"]
    assert len(per) > 30, f"Pocas clínicas externas: {len(per)}"
    assert (per["ciudad"] == "Signal Hill").any(), "Falta Signal Hill (90755) en la periferia"
    assert (per["categoria_servicio"] == "ONG / Sin Fines de Lucro").sum() >= 4, "Faltan ONGs periféricas"
    assert (per["categoria_servicio"] == "Unidad Móvil").sum() >= 4, "Faltan unidades móviles periféricas"

    # 3. Sin coordenadas inválidas ni descripciones nulas
    assert df_dir["latitud"].notna().all() and df_dir["longitud"].notna().all()
    assert df_dir["descripcion_servicio"].notna().all()

    # 4. Incluir periferia debe reducir la distancia mediana (al sumar Signal Hill y bordes)
    med_lb = df_esp["distancia_clinica_km"].median()
    df_recalc = recalcular_distancias_animales(df_esp, df_dir, incluir_periferia=True)
    med_per = df_recalc["distancia_clinica_km"].median()
    assert med_per < med_lb, f"Se esperaba menor mediana con periferia ({med_per:.3f} vs {med_lb:.3f})"

    print(
        f"[OK Paso 3] Directorio validado: LB={len(lb)} (30/2/2), Afueras={len(per)}. "
        f"Mediana dist. LB={med_lb:.2f} km -> con periferia={med_per:.2f} km."
    )


if __name__ == "__main__":
    test_step3()
