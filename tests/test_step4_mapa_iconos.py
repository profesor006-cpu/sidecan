"""
Prueba de validación del Paso 4:
Verifica los filtros de servicios veterinarios en el mapa (Clínicas, ONGs,
Unidades Móviles y Afueras de Long Beach), los iconos diferenciados y la leyenda
externa al mapa.
"""

from pathlib import Path
import py_compile
import sys

V2_DIR = Path(__file__).resolve().parent.parent
if str(V2_DIR) not in sys.path:
    sys.path.insert(0, str(V2_DIR))

import app
from src.analisis_espacial import PESOS_POR_DEFECTO, calcular_ranking_zip


def test_step4() -> None:
    """Valida filtros de servicios e iconos FontAwesome diferenciados en Folium."""
    py_compile.compile(str(V2_DIR / "app_v2.py"), doraise=True)
    datos = app.cargar_datos_app()
    df_esp = datos["espacial"].head(1500).copy()
    df_dir = datos["directorio_vet"]
    df_zonas = calcular_ranking_zip(df_esp, df_dir, pesos=PESOS_POR_DEFECTO, min_casos=10)

    # 1. Todos los filtros activos (Clínicas + ONGs + Móviles + Afueras)
    srv_todos = app.filtrar_servicios_veterinarios_mapa(df_dir, True, True, True, True)
    assert len(srv_todos) == len(df_dir)

    mapa_todos = app.construir_mapa_folium(
        df_espacial=df_esp,
        df_clinicas=srv_todos,
        df_zonas=df_zonas,
        modo_zona="Códigos Postales (ZIP)",
        mostrar_calor=True,
        mostrar_clinicas=True,
        mostrar_zonas=True,
        tiles="OpenStreetMap",
    )
    html_todos = mapa_todos._repr_html_()
    assert "plus-square" in html_todos, "Falta ícono FontAwesome de Clínica Veterinaria"
    assert "heart" in html_todos, "Falta ícono FontAwesome de ONG"
    assert "ambulance" in html_todos, "Falta ícono FontAwesome de Unidad Móvil"
    assert "Servicios Veterinarios" not in html_todos, "La leyenda no debe cubrir el mapa"
    leyenda = app.construir_leyenda_mapa_html()
    assert "Servicios Veterinarios" in leyenda, "Falta leyenda debajo del mapa"
    assert "position: fixed" not in leyenda, "La leyenda no debe quedar flotante"

    # 2. Solo ONGs
    srv_ong = app.filtrar_servicios_veterinarios_mapa(df_dir, False, True, False, True)
    assert not srv_ong.empty and (srv_ong["categoria_servicio"] == "ONG / Sin Fines de Lucro").all()
    html_ong = app.construir_mapa_folium(
        df_esp, srv_ong, df_zonas, "Códigos Postales (ZIP)", False, True, False, "OpenStreetMap"
    )._repr_html_()
    assert "heart" in html_ong and "ambulance" not in html_ong

    # 3. Solo Unidades Móviles
    srv_mov = app.filtrar_servicios_veterinarios_mapa(df_dir, False, False, True, True)
    assert not srv_mov.empty and (srv_mov["categoria_servicio"] == "Unidad Móvil").all()
    html_mov = app.construir_mapa_folium(
        df_esp, srv_mov, df_zonas, "Códigos Postales (ZIP)", False, True, False, "OpenStreetMap"
    )._repr_html_()
    assert "ambulance" in html_mov

    # 4. Solo dentro de Long Beach (sin afueras)
    srv_lb = app.filtrar_servicios_veterinarios_mapa(df_dir, True, True, True, False)
    assert len(srv_lb) == 34 and (srv_lb["ambito"] == "Long Beach").all()

    print(
        f"[OK Paso 4] Filtros e iconos diferenciados validados: "
        f"Total={len(srv_todos)}, ONG={len(srv_ong)}, Móviles={len(srv_mov)}, Solo LB={len(srv_lb)}."
    )


if __name__ == "__main__":
    test_step4()
