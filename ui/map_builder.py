"""
Construcción del mapa multicapa en Folium (mapa de calor, zonas y servicios veterinarios),
filtrado de servicios y generación de la leyenda HTML.
"""
from __future__ import annotations

import html

import folium
from folium.plugins import HeatMap
import numpy as np
import pandas as pd

from ui.config import COLOR_NIVEL, ESTILO_SERVICIO_VET


def _color_indice(nivel: object, indice: float, umbral_alto: float = 50.0) -> str:
    """Devuelve el color hexadecimal del semáforo de prioridad."""
    texto = str(nivel)
    if texto in COLOR_NIVEL:
        return COLOR_NIVEL[texto]
    if indice >= umbral_alto:
        return COLOR_NIVEL["Alta (Roja)"]
    if indice >= 35.0:
        return COLOR_NIVEL["Media (Amarilla)"]
    return COLOR_NIVEL["Baja (Verde)"]


def filtrar_servicios_veterinarios_mapa(
    df_dir_vet: pd.DataFrame,
    ver_clinicas_privadas: bool = True,
    ver_ongs: bool = True,
    ver_moviles: bool = True,
    incluir_afueras: bool = True,
) -> pd.DataFrame:
    """Filtra el directorio veterinario según categoría (Clínica, ONG, Móvil) y ámbito geográfico."""
    if df_dir_vet.empty:
        return df_dir_vet

    # Construcción de la lista de categorías activas según los checkboxes de la UI
    categorias_activas = []
    if ver_clinicas_privadas:
        categorias_activas.append("Clínica Veterinaria")
    if ver_ongs:
        categorias_activas.append("ONG / Sin Fines de Lucro")
    if ver_moviles:
        categorias_activas.append("Unidad Móvil")

    if not categorias_activas:
        return df_dir_vet.iloc[0:0].copy()

    mask = df_dir_vet["categoria_servicio"].isin(categorias_activas)
    if not incluir_afueras:
        mask &= df_dir_vet["ambito"] == "Long Beach"

    return df_dir_vet.loc[mask].copy()


def _color_zona_mapa(row: pd.Series, criterio_color: str) -> tuple[str, str]:
    """
    Devuelve (color_hex, etiqueta_estado) para una zona según el criterio elegido:
    Índice de Prioridad (semáforo) o Cobertura Veterinaria (resaltando desiertos).
    """
    if criterio_color.startswith("Cobertura"):
        # Modo ZIP: clasifica según el número de sedes físicas en el código postal
        if "clinicas_fisicas" in row.index and pd.notna(row["clinicas_fisicas"]):
            n_clin = int(row["clinicas_fisicas"])
            if n_clin == 0:
                return "#DC2626", "DESIERTO (0 clínicas)"
            if n_clin <= 2:
                return "#F59E0B", f"Crítica ({n_clin} clínicas)"
            if n_clin <= 4:
                return "#3B82F6", f"Moderada ({n_clin} clínicas)"
            return "#10B981", f"Alta ({n_clin} clínicas)"
        # Modo Cuadrantes: clasifica según la distancia media a la clínica más cercana
        dist = float(row.get("distancia_media_km", 0.0))
        if dist >= 2.0:
            return "#DC2626", f"Aislada ({dist:.1f} km)"
        if dist >= 1.2:
            return "#F59E0B", f"Media ({dist:.1f} km)"
        return "#10B981", f"Cubierta ({dist:.1f} km)"

    # Modo por defecto: usa el semáforo del Índice de Prioridad (0–100)
    color = _color_indice(row["nivel_prioridad"], float(row["indice_prioridad"]))
    return color, str(row["nivel_prioridad"])


def construir_leyenda_mapa_html(
    criterio_color: str = "Índice de Prioridad (0–100)",
    resumen_servicios: dict[str, int] | None = None,
    modo_oscuro: bool = False,
    modo_zona: str = "Zonas por Código Postal (Polígonos ZIP)",
    titulo_resumen: str = "Resumen operativo · Servicios visibles en Long Beach",
) -> str:
    """Genera el resumen operativo y la leyenda HTML externa adaptados al tema y modo de zona."""
    if modo_oscuro:
        fondo_caja = "rgba(37,38,56,0.96)"
        borde_caja = "#4A4E69"
        texto_caja = "#F5EBE0"
        titulo_caja = "#C9ADA7"
        fondo_tarjeta_servicio = "#2E3047"
        borde_tarjeta_servicio = "#4A4E69"
        color_valor_tarjeta = "#F5EBE0"
        color_sep = "#4A4E69"
    else:
        fondo_caja = "rgba(255,253,249,0.96)"
        borde_caja = "#9EF0CDFF"
        texto_caja = "#3D405B"
        titulo_caja = "#5C677D"
        fondo_tarjeta_servicio = "#BDF5DDFF"
        borde_tarjeta_servicio = "#9EF0CDFF"
        color_valor_tarjeta = "#1B4332"
        color_sep = "#E2ECE9"

    if criterio_color.startswith("Cobertura"):
        if modo_zona.startswith("Cuadrantes"):
            bloque_zonas = (
                f"<div style='font-weight:700;margin-bottom:3px;color:{titulo_caja};'>Zonas (Distancia a clínica)</div>"
                "<div>🔴 <b>Aislada</b> (≥2.0 km) · 🟠 Media (1.2–2.0 km)</div>"
                "<div>🟢 Cubierta (&lt;1.2 km)</div>"
            )
        else:
            bloque_zonas = (
                f"<div style='font-weight:700;margin-bottom:3px;color:{titulo_caja};'>Zonas (Cobertura Vet. ZIP)</div>"
                "<div>🔴 <b>Desierto</b> (0 sedes) · 🟠 Crítica (1–2)</div>"
                "<div>🔵 Moderada (3–4) · 🟢 Alta (5+)</div>"
            )
    else:
        if modo_zona.startswith("Cuadrantes"):
            lbl_alta, lbl_media = "Alta (≥50)", "Media (35–50)"
        else:
            lbl_alta, lbl_media = "Alta (≥55)", "Media (35–55)"
        bloque_zonas = (
            "<div style='grid-column:1 / -1;display:flex;align-items:center;flex-wrap:wrap;gap:4px 12px;'>"
            f"<div style='font-weight:700;color:{titulo_caja};white-space:nowrap;'>Zonas / Índice Prioridad</div>"
            f"<div style='white-space:nowrap;'>🔴 {lbl_alta}</div>"
            f"<div style='white-space:nowrap;'>🟡 {lbl_media}</div>"
            "<div style='white-space:nowrap;'>🟢 Baja (&lt;35)</div>"
            "</div>"
        )

    bloque_resumen = ""
    if resumen_servicios is not None:
        bloque_resumen = f"""
        <div style="
            background:{fondo_caja};
            color:{texto_caja};
            border:1px solid {borde_caja};
            border-radius:14px;
            padding:10px 14px;
            font-family:sans-serif;
            font-size:11.5px;
            line-height:1.45;
            width:100%;
            box-sizing:border-box;
            display:grid;
            grid-template-columns:repeat(auto-fit,minmax(220px,1fr));
            gap:4px 14px;
            box-shadow:0 4px 12px rgba(0,0,0,0.04);
        ">
            <div style="font-weight:700;margin-bottom:5px;color:{titulo_caja};grid-column:1 / -1;">
                {html.escape(titulo_resumen)}
            </div>
            <div style="grid-column:1 / -1;display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:8px;">
                <div style="background:{fondo_tarjeta_servicio};border:1px solid {borde_tarjeta_servicio};border-radius:10px;padding:8px;">
                    🏥 <b>Veterinarias</b><br>
                    <span style="font-size:20px;font-weight:700;color:{color_valor_tarjeta}">{resumen_servicios["clinicas"]}</span>
                </div>
                <div style="background:{fondo_tarjeta_servicio};border:1px solid {borde_tarjeta_servicio};border-radius:10px;padding:8px;">
                    🤝 <b>ONG / Sin fines de lucro</b><br>
                    <span style="font-size:20px;font-weight:700;color:{color_valor_tarjeta}">{resumen_servicios["ongs"]}</span>
                </div>
                <div style="background:{fondo_tarjeta_servicio};border:1px solid {borde_tarjeta_servicio};border-radius:10px;padding:8px;">
                    🚐 <b>Unidades móviles</b><br>
                    <span style="font-size:20px;font-weight:700;color:{color_valor_tarjeta}">{resumen_servicios["moviles"]}</span>
                </div>
            </div>
        </div>
        """.strip()

    return f"""
    <div style="display:flex;flex-direction:column;gap:12px;width:100%;margin-top:12px;box-sizing:border-box;">
        {bloque_resumen}
        <div style="
            background:{fondo_caja};
            color:{texto_caja};
            border:1px solid {borde_caja};
            border-radius:14px;
            padding:10px 14px;
            font-family:sans-serif;
            font-size:11.5px;
            line-height:1.45;
            width:100%;
            box-sizing:border-box;
            display:grid;
            grid-template-columns:repeat(auto-fit,minmax(220px,1fr));
            gap:4px 14px;
            box-shadow:0 4px 12px rgba(0,0,0,0.04);
        ">
            <div style="font-weight:700;margin-bottom:5px;color:{titulo_caja};grid-column:1 / -1;">Simbología del mapa</div>
            <div><span style="color:#729EA1;">✚</span> <b>Clínica Veterinaria</b> (Azul: LB · Celeste: Afueras)</div>
            <div><span style="color:#84A59D;">♥</span> <b>ONG / Sin Fines de Lucro</b> (Verde: subsidiada)</div>
            <div><span style="color:#F28482;">🚑</span> <b>Unidad Móvil</b> (Coral: atención móvil)</div>
            <hr style="border:none;border-top:1px solid {color_sep};margin:6px 0;grid-column:1 / -1;">
            {bloque_zonas}
        </div>
    </div>
    """.strip()

def _determinar_centro_y_zoom(
    df_espacial: pd.DataFrame,
    df_zonas: pd.DataFrame,
    zona_enfocada: str,
) -> tuple[list[float], int]:
    """Determina las coordenadas centrales y el zoom inicial del mapa."""
    zoom_inicial = 12
    if not df_zonas.empty and zona_enfocada != "Todas (Vista completa)":
        col_id = "codigo_postal" if "codigo_postal" in df_zonas.columns else "zona_id"
        match_z = df_zonas[df_zonas[col_id].astype(str) == str(zona_enfocada)]
        if not match_z.empty:
            centro = [float(match_z["lat_centro"].iloc[0]), float(match_z["lon_centro"].iloc[0])]
            zoom_inicial = 14
        else:
            centro = [33.805, -118.165]
    elif not df_espacial.empty:
        centro = [float(df_espacial["latitud"].mean()), float(df_espacial["longitud"].mean())]
    else:
        centro = [33.805, -118.165]
    return centro, zoom_inicial


def _crear_mapa_base(centro: list[float], zoom_inicial: int, tiles: str) -> folium.Map:
    """Inicializa el objeto folium.Map con el proveedor de teselas elegido."""
    if tiles == "Esri_Dark":
        mapa = folium.Map(
            location=centro,
            zoom_start=zoom_inicial,
            tiles="https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}",
            attr="Tiles &copy; Esri",
            control_scale=True,
        )
        folium.TileLayer(
            tiles="https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}",
            attr="Esri",
            name="Etiquetas",
            overlay=True,
            control=False,
        ).add_to(mapa)
        return mapa
    if tiles == "Esri_Light":
        mapa = folium.Map(
            location=centro,
            zoom_start=zoom_inicial,
            tiles="https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
            attr="Tiles &copy; Esri",
            control_scale=True,
        )
        folium.TileLayer(
            tiles="https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}",
            attr="Esri",
            name="Etiquetas",
            overlay=True,
            control=False,
        ).add_to(mapa)
        return mapa
    if tiles == "Esri_Street":
        return folium.Map(
            location=centro,
            zoom_start=zoom_inicial,
            tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
            attr="Tiles &copy; Esri",
            control_scale=True,
        )
    return folium.Map(location=centro, zoom_start=zoom_inicial, tiles=tiles, control_scale=True)


def _agregar_capa_calor(mapa: folium.Map, df_espacial: pd.DataFrame) -> None:
    """Añade la capa de mapa de calor de rescates (muestreada a 10,000 puntos máximo)."""
    capa_calor = folium.FeatureGroup(name="Capa 1: Mapa de Calor (Vía Pública)", show=True)
    muestra = df_espacial.sample(n=10000, random_state=42) if len(df_espacial) > 10000 else df_espacial
    puntos = muestra[["latitud", "longitud"]].dropna().values.tolist()
    if puntos:
        HeatMap(puntos, radius=13, blur=16, min_opacity=0.35, max_zoom=15).add_to(capa_calor)
    capa_calor.add_to(mapa)


def _agregar_capa_zonas(
    mapa: folium.Map,
    df_zonas: pd.DataFrame,
    modo_zona: str,
    poligonos_zip: dict[str, list[list[float]]],
    criterio_color: str,
    mostrar_etiquetas_zonas: bool,
    zona_enfocada: str,
) -> None:
    """Dibuja los cuadrantes (~1.1 km) o polígonos ZIP con popups y etiquetas opcionales."""
    capa_zonas = folium.FeatureGroup(name=f"Capa 3: Zonas ({modo_zona})", show=True)

    for _, row in df_zonas.iterrows():
        color, estado_lbl = _color_zona_mapa(row, criterio_color)
        pct_no_est_txt = f"{row['pct_no_esterilizados']:.1f}%" if pd.notna(row["pct_no_esterilizados"]) else "N/D"
        otras_txt = f" · Otras: {int(row['casos_otras_especies']):,}" if row.get("casos_otras_especies", 0) > 0 else ""

        if modo_zona.startswith("Cuadrantes") and "lat_min_celda" in df_zonas.columns:
            # Renderizado de cuadrante (~1.1 km) como rectángulo con popup y etiqueta en el Top 10
            z_id = str(row["zona_id"])
            es_foco = zona_enfocada == z_id
            popup_html = (
                f"<div style='font-family:sans-serif;font-size:12px;min-width:215px'>"
                f"<b>Ranking #{int(row['ranking'])} — {html.escape(z_id)}</b><br>"
                f"ZIP principal: <b>{html.escape(str(row['zip_principal']))}</b><br>"
                f"Índice Prioridad: <b>{row['indice_prioridad']:.1f}/100</b> ({html.escape(estado_lbl)})<br>"
                f"Casos: <b>{int(row['total_casos']):,}</b> (DOG: {int(row['casos_perros']):,} · CAT: {int(row['casos_gatos']):,}{otras_txt})<br>"
                f"Sin esterilizar: <b>{pct_no_est_txt}</b><br>"
                f"Vulnerables: <b>{row['pct_vulnerables']:.1f}%</b><br>"
                f"Distancia media: <b>{row['distancia_media_km']:.2f} km</b><br>"
                f"Cruce ref.: {html.escape(str(row['cruce_referencia']))}"
                f"</div>"
            )
            folium.Rectangle(
                bounds=[
                    [float(row["lat_min_celda"]), float(row["lon_min_celda"])],
                    [float(row["lat_max_celda"]), float(row["lon_max_celda"])],
                ],
                color="#FACC15" if es_foco else color,
                weight=3.5 if es_foco else 1.5,
                fill=True,
                fill_color=color,
                fill_opacity=0.48 if es_foco else 0.30,
                popup=folium.Popup(popup_html, max_width=290),
                tooltip=f"#{int(row['ranking'])} {z_id} ({row['zip_principal']}) · Índice {row['indice_prioridad']:.1f}",
            ).add_to(capa_zonas)

            if mostrar_etiquetas_zonas and (int(row["ranking"]) <= 10 or es_foco):
                folium.Marker(
                    location=[float(row["lat_centro"]), float(row["lon_centro"])],
                    icon=folium.DivIcon(
                        icon_size=(115, 24),
                        icon_anchor=(57, 12),
                        html=(
                            f"<div style='background:rgba(255,253,249,0.94);color:#3D405B;"
                            f"border:1.5px solid {color};border-radius:6px;padding:2px 6px;"
                            f"font-size:10.5px;font-weight:700;text-align:center;white-space:nowrap;"
                            f"box-shadow:0 2px 5px rgba(0,0,0,0.12);'>"
                            f"#{int(row['ranking'])} · {html.escape(z_id)}</div>"
                        ),
                    ),
                ).add_to(capa_zonas)
        else:
            # Renderizado de zona ZIP como polígono convex hull (o círculo proporcional de respaldo)
            cp = str(row["codigo_postal"])
            es_foco = zona_enfocada == cp
            n_clin = int(row["clinicas_fisicas"])
            es_desierto = n_clin == 0
            popup_html = (
                f"<div style='font-family:sans-serif;font-size:12px;min-width:220px'>"
                f"<b>Ranking #{int(row['ranking'])} — Zona ZIP {html.escape(cp)}</b><br>"
                f"Clínicas físicas en zona: <b>{n_clin}</b>"
                + (" <span style='color:#EF4444;font-weight:700'>(DESIERTO VETERINARIO)</span>" if es_desierto else "")
                + f"<br>Estado: <b>{html.escape(estado_lbl)}</b><br>"
                f"Índice Prioridad: <b>{row['indice_prioridad']:.1f}/100</b><br>"
                f"Casos: <b>{int(row['total_casos']):,}</b> (DOG: {int(row['casos_perros']):,} · CAT: {int(row['casos_gatos']):,}{otras_txt})<br>"
                f"Sin esterilizar: <b>{pct_no_est_txt}</b><br>"
                f"Vulnerables: <b>{row['pct_vulnerables']:.1f}%</b><br>"
                f"Distancia media: <b>{row['distancia_media_km']:.2f} km</b>"
                f"</div>"
            )

            coords_poly = poligonos_zip.get(cp)
            if coords_poly and len(coords_poly) >= 3:
                folium.Polygon(
                    locations=coords_poly,
                    color="#FACC15" if es_foco else color,
                    weight=3.8 if es_foco else 2.2,
                    fill=True,
                    fill_color=color,
                    fill_opacity=0.40 if es_foco else 0.24,
                    popup=folium.Popup(popup_html, max_width=300),
                    tooltip=f"Zona ZIP {cp} · {estado_lbl} · Índice {row['indice_prioridad']:.1f}",
                ).add_to(capa_zonas)
            else:
                radio = float(np.clip(12 + np.sqrt(row["total_casos"]) * 0.28, 14, 34))
                folium.CircleMarker(
                    location=[float(row["lat_centro"]), float(row["lon_centro"])],
                    radius=radio,
                    color="#FACC15" if es_foco else color,
                    weight=3.0 if es_foco else 2.2,
                    fill=True,
                    fill_color=color,
                    fill_opacity=0.35,
                    popup=folium.Popup(popup_html, max_width=300),
                    tooltip=f"Zona ZIP {cp} · {estado_lbl} · Índice {row['indice_prioridad']:.1f}",
                ).add_to(capa_zonas)

            if mostrar_etiquetas_zonas:
                badge_desierto = " · DESIERTO" if es_desierto else ""
                folium.Marker(
                    location=[float(row["lat_centro"]), float(row["lon_centro"])],
                    icon=folium.DivIcon(
                        icon_size=(125, 24),
                        icon_anchor=(62, 12),
                        html=(
                            f"<div style='background:rgba(15,23,42,0.85);color:#F8FAFC;"
                            f"border:1.5px solid {color};border-radius:6px;padding:2px 6px;"
                            f"font-size:10.5px;font-weight:700;text-align:center;white-space:nowrap;'>"
                            f"ZIP {html.escape(cp)}{badge_desierto}</div>"
                        ),
                    ),
                ).add_to(capa_zonas)
    capa_zonas.add_to(mapa)


def _agregar_capa_servicios(mapa: folium.Map, df_clinicas: pd.DataFrame) -> None:
    """Agrupa los servicios veterinarios en FeatureGroups y añade sus marcadores FontAwesome."""
    grupos_cat = {
        "Clínica Veterinaria": folium.FeatureGroup(name="Servicios: Clínicas Veterinarias", show=True),
        "ONG / Sin Fines de Lucro": folium.FeatureGroup(name="Servicios: ONGs / Sin Fines de Lucro", show=True),
        "Unidad Móvil": folium.FeatureGroup(name="Servicios: Unidades Móviles", show=True),
    }
    conteos_cat = {k: 0 for k in grupos_cat}

    for _, srv in df_clinicas.iterrows():
        cat = str(srv.get("categoria_servicio", "Clínica Veterinaria"))
        ambito = str(srv.get("ambito", "Long Beach"))
        estilo = ESTILO_SERVICIO_VET.get(
            (cat, ambito),
            ESTILO_SERVICIO_VET[("Clínica Veterinaria", "Long Beach")],
        )

        # Formatea el distrito municipal cuando el servicio está dentro de Long Beach
        dist_val = srv.get("distrito_municipal", np.nan)
        dist_txt = f"Distrito {int(dist_val)}" if pd.notna(dist_val) else "Zona Externa"
        desc_srv = str(srv.get("descripcion_servicio", estilo["desc"]))

        popup_html = (
            f"<div style='font-family:sans-serif;font-size:12px;min-width:220px;max-width:280px'>"
            f"<div style='font-weight:700;font-size:13px;margin-bottom:4px'>{html.escape(str(srv['nombre_clinica']))}</div>"
            f"<div style='color:#0284C7;font-weight:600;margin-bottom:4px'>{html.escape(estilo['etiqueta'])}</div>"
            f"<div style='margin-bottom:6px;color:#334155'>{html.escape(desc_srv)}</div>"
            f"<b>Ámbito:</b> {html.escape(ambito)} ({html.escape(str(srv.get('ciudad', 'N/D')))})<br>"
            f"<b>Dirección:</b> {html.escape(str(srv.get('direccion_sitio', 'N/D')))}<br>"
            f"<b>ZIP:</b> {html.escape(str(srv.get('codigo_postal', 'N/D')))} · <b>{html.escape(dist_txt)}</b><br>"
            f"<b>Teléfono:</b> {html.escape(str(srv.get('telefono', 'N/D')))}<br>"
            f"<span style='font-size:10.5px;color:#64748B'>Fuente: {html.escape(str(srv.get('fuente_datos', 'N/D')))}</span>"
            f"</div>"
        )

        grupo_destino = grupos_cat.get(cat, grupos_cat["Clínica Veterinaria"])
        folium.Marker(
            location=[float(srv["latitud"]), float(srv["longitud"])],
            icon=folium.Icon(color=estilo["color"], icon=estilo["icon"], prefix="fa"),
            popup=folium.Popup(popup_html, max_width=300),
            tooltip=f"{srv['nombre_clinica']} ({cat} · {srv.get('ciudad', ambito)})",
        ).add_to(grupo_destino)
        conteos_cat[cat] = conteos_cat.get(cat, 0) + 1

    # Añade al mapa únicamente los grupos que contienen al menos un servicio
    for cat, grupo in grupos_cat.items():
        if conteos_cat.get(cat, 0) > 0:
            grupo.add_to(mapa)


def _inyectar_proteccion_visibilidad_mapa(mapa: folium.Map) -> None:
    """
    Protege el inicializado de Leaflet/HeatMap cuando el iframe se monta dentro de
    una pestaña oculta (0x0 px) y fuerza invalidateSize al volver a ser visible.
    """
    guard_heatmap = folium.Element(
        """
        <script>
        (function() {
            if (window.L && L.HeatLayer && L.HeatLayer.prototype && !L.HeatLayer.prototype._sidecanPatched) {
                var origRedraw = L.HeatLayer.prototype._redraw;
                L.HeatLayer.prototype._redraw = function() {
                    if (!this._map || !this._canvas) {
                        return;
                    }
                    var sz = this._map.getSize ? this._map.getSize() : {x: 0, y: 0};
                    if (sz.x <= 0 || sz.y <= 0 || this._canvas.width <= 0 || this._canvas.height <= 0) {
                        return;
                    }
                    if (this._heat && (this._heat._width <= 0 || this._heat._height <= 0)) {
                        return;
                    }
                    return origRedraw.apply(this, arguments);
                };
                L.HeatLayer.prototype._sidecanPatched = true;
            }
        })();
        </script>
        """
    )
    mapa.get_root().html.add_child(guard_heatmap)

    map_name = mapa.get_name()
    observer_visibilidad = folium.Element(
        f"""
        (function() {{
            var initObserver = function() {{
                var mapObj = window["{map_name}"];
                if (!mapObj || typeof mapObj.getContainer !== "function") {{
                    return;
                }}
                var container = mapObj.getContainer();
                var lastW = container ? container.clientWidth : 0;
                var lastH = container ? container.clientHeight : 0;
                var refrescarMapa = function() {{
                    if (!container || container.clientWidth <= 0 || container.clientHeight <= 0) {{
                        return;
                    }}
                    var w = container.clientWidth;
                    var h = container.clientHeight;
                    var cambio = (w !== lastW || h !== lastH);
                    lastW = w;
                    lastH = h;
                    mapObj.invalidateSize({{animate: false, pan: false}});
                    mapObj.eachLayer(function(layer) {{
                        if (layer && layer._canvas && typeof layer._reset === "function") {{
                            if (cambio || layer._canvas.width <= 0 || layer._canvas.height <= 0) {{
                                layer._reset();
                            }}
                        }}
                    }});
                }};
                if (typeof ResizeObserver !== "undefined" && container) {{
                    var ro = new ResizeObserver(function() {{
                        requestAnimationFrame(refrescarMapa);
                    }});
                    ro.observe(container);
                    if (document.documentElement) {{
                        ro.observe(document.documentElement);
                    }}
                }}
                if (typeof IntersectionObserver !== "undefined" && container) {{
                    var io = new IntersectionObserver(function(entries) {{
                        if (entries.some(function(entry) {{ return entry.isIntersecting; }})) {{
                            requestAnimationFrame(refrescarMapa);
                        }}
                    }});
                    io.observe(container);
                }}
                window.addEventListener("resize", function() {{
                    requestAnimationFrame(refrescarMapa);
                }});
                document.addEventListener("visibilitychange", function() {{
                    if (!document.hidden) {{
                        requestAnimationFrame(refrescarMapa);
                    }}
                }});
                requestAnimationFrame(refrescarMapa);
            }};
            if (document.readyState === "loading") {{
                document.addEventListener("DOMContentLoaded", initObserver);
            }} else {{
                setTimeout(initObserver, 0);
            }}
        }})();
        """
    )
    mapa.get_root().script.add_child(observer_visibilidad)


def construir_mapa_folium(
    df_espacial: pd.DataFrame,
    df_clinicas: pd.DataFrame,
    df_zonas: pd.DataFrame,
    modo_zona: str,
    mostrar_calor: bool,
    mostrar_clinicas: bool,
    mostrar_zonas: bool,
    tiles: str,
    poligonos_zip: dict[str, list[list[float]]] | None = None,
    criterio_color: str = "Índice de Prioridad (0–100)",
    mostrar_etiquetas_zonas: bool = True,
    zona_enfocada: str = "Todas (Vista completa)",
) -> folium.Map:
    """
    Construye el mapa Folium multicapa con mapa de calor, vista de zonas
    (Polígonos ZIP o Cuadrantes ~1.1 km) con enfoque y servicios veterinarios.
    """
    centro, zoom_inicial = _determinar_centro_y_zoom(df_espacial, df_zonas, zona_enfocada)
    mapa = _crear_mapa_base(centro, zoom_inicial, tiles)

    # Capa 1: Mapa de calor de rescates en vía pública
    if mostrar_calor and not df_espacial.empty:
        _agregar_capa_calor(mapa, df_espacial)

    # Capa 3: Vista de zonas (Cuadrantes en rectángulos o ZIPs en polígonos convex hull)
    if mostrar_zonas and not df_zonas.empty:
        _agregar_capa_zonas(
            mapa=mapa,
            df_zonas=df_zonas,
            modo_zona=modo_zona,
            poligonos_zip=poligonos_zip or {},
            criterio_color=criterio_color,
            mostrar_etiquetas_zonas=mostrar_etiquetas_zonas,
            zona_enfocada=zona_enfocada,
        )

    # Capa 2: Servicios veterinarios agrupados en FeatureGroups por categoría
    if mostrar_clinicas and not df_clinicas.empty:
        _agregar_capa_servicios(mapa, df_clinicas)

    # Control nativo de capas disponible solo en openstreetmap por error de mapa
    if tiles == "OpenStreetMap":
        folium.LayerControl(collapsed=True).add_to(mapa)
    _inyectar_proteccion_visibilidad_mapa(mapa)
    return mapa


def exportar_mapa_html_completo(
    mapa: folium.Map,
    leyenda_html: str,
    modo_oscuro: bool = False,
) -> str:
    """
    Genera un documento HTML5 completo y autocontenido (con DOCTYPE, meta charset UTF-8
    y sin avisos de Jupyter) combinando el mapa Folium y la leyenda operativa.
    """
    doc = mapa.get_root().render()
    bg_page = "#1E1E2E" if modo_oscuro else "#F4FBF9"
    estilo_export = (
        f"<style>"
        f"html, body {{ height: auto !important; min-height: 100%; overflow-y: auto !important; "
        f"background: {bg_page}; margin: 0; padding: 0; font-family: sans-serif; }}"
        f".folium-map {{ height: 72vh !important; min-height: 520px !important; }}"
        f"</style>"
    )
    if "</head>" in doc:
        doc = doc.replace("</head>", f"{estilo_export}</head>", 1)

    bloque_leyenda = f"<div style='padding: 12px 18px 22px 18px;'>{leyenda_html}</div>"
    if "</body>" in doc:
        doc = doc.replace("</body>", f"{bloque_leyenda}</body>", 1)
    else:
        doc += bloque_leyenda
    return doc
