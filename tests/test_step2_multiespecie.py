"""
Prueba de validación del Paso 2:
Verifica el soporte multiespecie en datos, filtrado selectivo por especies
(incluyendo especies sin registro de esterilización como aves o reptiles)
y cálculo seguro de rankings sin valores NaN en el índice.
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
    calcular_ranking_cuadrantes,
    calcular_ranking_zip,
)


def test_step2() -> None:
    """Valida limpieza multiespecie, filtro selectivo y cálculo de rankings."""
    py_compile.compile(str(V2_DIR / "app_v2.py"), doraise=True)
    datos = app.cargar_datos_app()
    df_esp = datos["espacial"]
    df_demo = datos["demografico"]
    df_dir = datos["directorio_vet"]
    df_clinicas = df_dir[(df_dir["ambito"] == "Long Beach") & (df_dir["es_sede_fisica"])]

    # 1. Verificar que están las 9 especies esperadas en Long Beach STRAY
    especies_demo = set(df_demo["tipo_animal"].unique())
    esperadas = {"DOG", "CAT", "RABBIT", "BIRD", "REPTILE", "GUINEA PIG", "WILD", "LIVESTOCK", "OTHER"}
    assert esperadas.issubset(especies_demo), f"Faltan especies: {esperadas - especies_demo}"

    # 2. Verificar que la configuración inicial arranca en Perros y Gatos
    assert app.ESPECIES_INICIALES == ["Perro (DOG)", "Gato (CAT)"]

    anios = (int(df_demo["anio_ingreso"].min()), int(df_demo["anio_ingreso"].max()))
    canales = df_demo["subtipo_ingreso"].dropna().unique().tolist()

    # 3. Probar combinaciones de especies incluyendo aves (sin esterilización registrada)
    pruebas = [
        (["Perro (DOG)", "Gato (CAT)"], 30, 100),
        (["Ave (BIRD)"], 2, 3),
        (["Conejo (RABBIT)", "Gato (CAT)"], 10, 20),
        (df_demo["especie_es"].unique().tolist(), 30, 100),
    ]
    for sel, min_c, min_z in pruebas:
        f_esp = app.aplicar_filtros(df_esp, sel, anios, canales, "Todas", "Todos", "")
        f_demo = app.aplicar_filtros(df_demo, sel, anios, canales, "Todas", "Todos", "")
        assert not f_demo.empty, f"Filtro demo vacío para {sel}"
        assert set(f_demo["especie_es"].unique()).issubset(set(sel))

        rc = calcular_ranking_cuadrantes(f_esp, pesos=PESOS_POR_DEFECTO, min_casos=min_c)
        rz = calcular_ranking_zip(f_esp, df_clinicas, pesos=PESOS_POR_DEFECTO, min_casos=min_z)
        if not rc.empty:
            assert rc["indice_prioridad"].notna().all(), f"NaN en cuadrantes para {sel}"
        if not rz.empty:
            assert rz["indice_prioridad"].notna().all(), f"NaN en ZIP para {sel}"

    print(
        f"[OK Paso 2] Multiespecie validada ({len(especies_demo)} especies, "
        f"{len(df_demo):,} demo / {len(df_esp):,} espacial) y filtro selectivo sin NaN."
    )


if __name__ == "__main__":
    test_step2()
