# SIDECAN — Sistema de Integración de Datos, Estadística y Control Animal 

**Proyecto Final del Módulo Python — Samsung Innovation Campus (SIC 2025/2026)**

**SIDECAN** (*Sistema de Integración de Datos, Estadística y Control Animal*) es una plataforma analítica y geoespacial reproducible desarrollada en Python que cruza la demanda histórica de animales rescatados en situación de calle (`STRAY`, período **2017–2026**) en **Long Beach, California**, con la oferta georreferenciada de clínicas privadas, organizaciones sin fines de lucro (ONGs) y unidades móviles veterinarias tanto dentro de Long Beach como en municipios periféricos.

Su propósito es detectar **"desiertos veterinarios"**, cuantificar el **déficit de esterilización**, evaluar la **trazabilidad clínica y supervivencia** por especie y canal de ingreso, y generar un **Índice de Prioridad Zonal (0–100)** calibrable para orientar campañas de esterilización y jornadas móviles donde el impacto territorial es mayor.

---

## 1. Características Principales

* **Pipeline reproducible multiespecie (`main.py`):** Procesa **9 especies** en situación de calle (`CAT`, `DOG`, `RABBIT`, `BIRD`, `REPTILE`, `OTHER`, `GUINEA PIG`, `WILD`, `LIVESTOCK`), generando **40,351** registros limpios totales y **34,411** rescates geolocalizados válidos dentro de Long Beach (incluyendo jurisdicciones `DISTRICT1`–`DISTRICT9` y excluyendo direcciones explícitas de municipios limítrofes).
* **Auditoría de calidad:** Identifica y separa mediante la bandera booleana `es_coord_valida_mapa` los ingresos registrados sobre la sede física del refugio (`7700 E Spring St`: `33.8096/-118.0826` y `33.8093/-118.0826`), el centroide genérico de Long Beach (`33.7701/-118.1937`), los cruces nulos y los subtipos internos (`AT SHELTER`, `ABAN SHLTR`, `BORN@SHELT`), además de excluir direcciones pertenecientes a municipios vecinos (`Cerritos`, `Signal Hill`, `Los Alamitos`, `Seal Beach`, `Lakewood`).
* **Directorio veterinario unificado (97 servicios):** Combina el padrón municipal oficial de Long Beach (**34** licencias: 30 clínicas privadas, 2 ONGs, 2 unidades móviles), el directorio nacional filtrado al anillo metropolitano (**54** clínicas y ONGs deduplicadas) y un catálogo curado de servicios periféricos (**63** servicios externos en total: 54 clínicas, 5 ONGs y 4 unidades móviles), deduplicados espacialmente (`< 0.15 km`) y por nombre/código postal.
* **Cálculo geodésico vectorizado:** Implementa la fórmula de **Haversine** vectorizada en NumPy (`calcular_distancia_minima_haversine`) para medir la distancia mínima (km) desde cada rescate hasta la sede física más cercana, con soporte en vivo para incluir o excluir clínicas de la periferia.
* **Índice de Prioridad Zonal (0–100) calibrable:** Integra 4 indicadores normalizados mediante Min-Max (`min_max_norm` seguro frente a `NaN`) a dos niveles de agrupación (**Códigos Postales ZIP** y **Cuadrantes ~1.1 km**) con **6 perfiles de ponderación** predefinidos y modo personalizado.
* **Aplicación web interactiva (`app.py` en Streamlit + Folium + Plotly):** Incluye tema claro/oscuro, filtros dinámicos en barra lateral (búsqueda textual, selector multiespecie con inicio predeterminado en Perros y Gatos, rango de años, canal de ingreso, condición clínica, estado reproductivo, cálculo con periferia y calibrador de pesos) organizados en **5 pestañas**:
  1. **🗺️ Mapa Interactivo:** Mapa multicapa Folium (Mapa de Calor, Servicios Veterinarios diferenciados por icono/ámbito, y Zonas ZIP en polígonos *convex hull* o Cuadrantes ~1.1 km con enfoque por zona y exportación a HTML).
  2. **🏥 Cobertura y Desiertos:** Análisis de cobertura en los 9 Distritos Municipales (`D1–D9`), cruce demanda vs. oferta por Código Postal (ZIP) y resumen de apoyo en municipios limítrofes.
  3. **📊 Ranking Zonal:** Gráfica de barras Top 25 de prioridad, matriz de burbujas *Aislamiento Geográfico vs. Déficit Reproductivo* y tabla completa exportable/filtrable.
  4. **🩺 Estadísticas y Salud:** Distribución multiespecie, estacionalidad mensual (destacando la ventana preventiva **marzo–mayo**), trazabilidad clínica (supervivencia y estancia mediana), comparativa `FIELD` vs. `OTC` e impacto de la distancia a clínicas con pruebas $\chi^2$ de Pearson (corrección de Yates).
  5. **✨ Visualizaciones:** Galería integrada con las 4 figuras PNG generadas en `entregables_sic/`.

---

## 2. Estructura del Proyecto

```text
sidecan/
├── README.md                                        # Documentación completa del proyecto
├── requirements.txt                                 # Dependencias Python del proyecto
├── .gitignore                                       # Reglas de exclusión para control de versiones
├── main.py                                          # Orquestador del pipeline completo (limpieza + Haversine + gráficos)
├── app.py                                           # Aplicación web interactiva (Streamlit + Folium + Plotly)
├── .streamlit/
│   └── config.toml                                  # Configuración de paleta y tema base de Streamlit
├── data/
│   ├── raw/                                         # Datasets crudos de entrada (solo lectura)
│   │   ├── animal-shelter-intakes-and-outcomes.csv  # Historial original de ingresos y salidas del refugio
│   │   ├── animal_hospitals_usa.csv                 # Directorio nacional de hospitales/clínicas veterinarias
│   │   └── veterinarias_long_beach_filtradas.csv    # Padrón municipal activo de licencias veterinarias de Long Beach
│   ├── servicios_externos_periferia.csv             # Catálogo curado de ONGs y unidades móviles en la periferia
│   ├── shelter_clean_multiespecie_espanol.csv       # [Generado] 40,351 rescates limpios multiespecie (2017–2026)
│   ├── veterinarias_long_beach_espanol.csv          # [Generado] Padrón municipal de Long Beach en español (34)
│   ├── directorio_veterinario_completo.csv          # [Generado] Directorio unificado LB + Periferia (97 servicios)
│   └── animales_multiespecie_lb_con_distancia.csv   # [Generado] 34,411 rescates geolocalizados LB + distancia Haversine
├── src/
│   ├── __init__.py                                  # Inicialización del paquete analítico
│   ├── data_processing.py                           # Limpieza multiespecie, auditoría geográfica y directorio unificado
│   ├── analisis_espacial.py                         # Haversine, Índice Zonal, rankings (ZIP/cuadrantes), convex hull y cobertura
│   ├── estadisticas.py                              # Demografía, estacionalidad, trazabilidad clínica y Chi²/Fisher 2x2
│   └── visualizaciones.py                           # Generación de las 4 figuras PNG en entregables_sic/
├── ui/
│   ├── __init__.py                                  # Paquete modular de interfaz Streamlit
│   ├── config.py                                    # Constantes visuales, paletas y perfiles de ponderación
│   ├── data_loader.py                               # Carga cacheada, recálculo dinámico y filtros multiespecie
│   ├── header.py                                    # Encabezado y tarjetas KPI superiores
│   ├── map_builder.py                               # Construcción del mapa Folium multicapa, leyenda y exportación HTML5
│   ├── sidebar.py                                   # Barra lateral de filtros, tema y calibrador de pesos
│   ├── theme.py                                     # Estilos CSS (claro/oscuro) y tematización Plotly
│   └── tabs/
│       ├── __init__.py
│       ├── tab_mapa.py                              # Pestaña 1: Mapa Interactivo
│       ├── tab_cobertura.py                         # Pestaña 2: Cobertura y Desiertos
│       ├── tab_ranking.py                           # Pestaña 3: Ranking Zonal
│       ├── tab_estadisticas.py                      # Pestaña 4: Estadísticas y Salud
│       └── tab_visualizaciones.py                   # Pestaña 5: Galería de Visualizaciones
└── entregables_sic/
    ├── fig1_distancia_clinicas.png                  # [Generado] Histograma de distancias y Top 8 clínicas más cercanas
    ├── fig2_espacial_especie.png                    # [Generado] Dispersión espacial y boxplot de distancia por especie
    ├── fig3_zips_metricas.png                       # [Generado] Top 10 ZIPs por distancia mediana y % sin esterilizar
    └── fig4_ranking_prioridad.png                   # [Generado] Top 10 cuadrantes y ranking ZIP completo (9 especies)
```

---

## 3. Fuentes de Datos y Salidas Generadas

### Datos de Entrada (`data/`)
| Archivo | Descripción |
| :--- | :--- |
| `data/raw/animal-shelter-intakes-and-outcomes.csv` | Historial original del refugio de Long Beach (admisiones, especie, sexo, condición clínica, coordenadas y desenlaces). |
| `data/raw/veterinarias_long_beach_filtradas.csv` | Padrón municipal oficial de licencias veterinarias activas dentro de Long Beach (34 registros, incluyendo distrito municipal). |
| `data/raw/animal_hospitals_usa.csv` | Directorio nacional de hospitales y clínicas veterinarias en EE. UU. filtrado al entorno metropolitano de Long Beach. |
| `data/servicios_externos_periferia.csv` | Catálogo curado de ONGs y unidades móviles en municipios limítrofes fuera de Long Beach. |

### Tablas y Gráficos Generados por `main.py`
| Archivo | Contenido |
| :--- | :--- |
| `data/shelter_clean_multiespecie_espanol.csv` | **40,351** rescates limpios en situación de calle (`STRAY`) desde 2017, con variables derivadas (`edad_meses`, `esta_esterilizado`, `es_vulnerable`, `sobrevivio`, `es_coord_valida_mapa`). |
| `data/veterinarias_long_beach_espanol.csv` | Padrón municipal de Long Beach estandarizado al español (**34** licencias). |
| `data/directorio_veterinario_completo.csv` | Directorio unificado de **97** servicios veterinarios (**34** en Long Beach y **63** en municipios periféricos), clasificados en Clínica Veterinaria, ONG / Sin Fines de Lucro y Unidad Móvil. |
| `data/animales_multiespecie_lb_con_distancia.csv` | **34,411** rescates geolocalizados válidos dentro de Long Beach con `distancia_clinica_km`, `clinica_mas_cercana` y `codigo_postal_extraido`. |
| `entregables_sic/fig1_distancia_clinicas.png` | Histograma de distancia mínima a clínica física (media y mediana) y Top 8 clínicas más próximas. |
| `entregables_sic/fig2_espacial_especie.png` | Mapa de dispersión espacial rescates vs. clínicas y boxplot de distancia mínima por especie. |
| `entregables_sic/fig3_zips_metricas.png` | Comparativa Top 10 ZIPs ($\ge 50$ casos) por distancia mediana y por % de animales sin esterilizar. |
| `entregables_sic/fig4_ranking_prioridad.png` | Top 10 cuadrantes ($\ge 30$ casos) y ranking completo de códigos postales ($\ge 100$ casos) según el Índice de Prioridad. |

---

## 4. Metodología Analítica e Índice de Prioridad Zonal

### Fórmula del Índice (Escala 0–100)
Cada indicador se estandariza al rango $[0, 1]$ mediante normalización **Min-Max** (`min_max_norm`, con relleno de mediana ante `NaN` y retorno `0.0` si todas las filas carecen de registro, como ocurre en especies exóticas o silvestres sin dato de esterilización):

$$\text{Índice} = \left( w_1 \cdot \text{norm}_{\text{densidad}} + w_2 \cdot \text{norm}_{\text{no\_esterilizados}} + w_3 \cdot \text{norm}_{\text{vulnerables}} + w_4 \cdot \text{norm}_{\text{distancia}} \right) \times 100$$

| Peso | Dimensión | Variable | Peso Oficial (`PESOS_POR_DEFECTO`) |
| :---: | :--- | :--- | :---: |
| $w_1$ | Volumen / Demanda | `total_casos` | **20%** (`0.20`) |
| $w_2$ | Déficit Reproductivo | `pct_no_esterilizados` | **30%** (`0.30`) |
| $w_3$ | Gravedad / Riesgo Clínico | `pct_vulnerables` | **20%** (`0.20`) |
| $w_4$ | Aislamiento Geográfico | `distancia_media_km` | **30%** (`0.30`) |

En `app.py` el usuario también puede alternar entre los perfiles *Equilibrado (25/25/25/25)*, *Control Reproductivo (15/45/15/25)*, *Emergencia Clínica (15/20/45/20)*, *Desiertos Veterinarios (15/25/15/45)* o *Personalizado*.

### Niveles de Agrupación y Semáforo de Prioridad
1. **Códigos Postales (`calcular_ranking_zip`):**
   * Agrupa por `codigo_postal_extraido` (`908XX`), exige por defecto **`min_casos = 100`** para filtrar códigos especiales o con muestra insuficiente, y cuenta las `clinicas_fisicas` dentro de cada ZIP.
   * **Umbrales:** Baja (Verde) $< 35$ · Media (Amarilla) $[35, 55)$ · Alta (Roja) $\ge 55$.
2. **Cuadrantes ~1.1 km (`calcular_ranking_cuadrantes`):**
   * Divide el territorio en celdas de `step_lat = 0.010°` ($\approx 1.11\text{ km}$) y `step_lon = 0.012°` ($\approx 1.11\text{ km}$ a latitud $33.8^\circ\text{ N}$) desde `(33.70, -118.25)`, identificando cada celda como `Z_XX_YY` con su `zip_principal` y `cruce_referencia`. Exige por defecto **`min_casos = 30`**.
   * **Umbrales:** Baja (Verde) $< 35$ · Media (Amarilla) $[35, 50)$ · Alta (Roja) $\ge 50$.

---

## 5. Hallazgos Clave (Long Beach, CA — Perros y Gatos)

Con el filtro predeterminado (`Perro (DOG)` y `Gato (CAT)`) y los pesos oficiales (`20/30/20/30`):

* **Desiertos Veterinarios:** Los **Distritos Municipales 6 y 7** registran **0 sedes físicas con licencia activa en Long Beach**. A nivel postal, los ZIPs **`90810`** (West Long Beach: 2,331 rescates, 2.83 km de distancia media) y **`90806`** (Central/Wrigley: 3,795 rescates, 1.77 km de distancia media) carecen de sedes físicas.
* **Top 4 Códigos Postales en Prioridad Alta (`≥ 55`):**
  1. **`90810`** — Índice **81.77** (`0` clínicas físicas, 2,331 casos, 57.9% sin esterilizar, 2.83 km).
  2. **`90806`** — Índice **68.35** (`0` clínicas físicas, 3,795 casos, 55.7% sin esterilizar, 1.77 km).
  3. **`90805`** — Índice **66.92** (`5` clínicas físicas pero mayor saturación de la ciudad: 8,730 casos).
  4. **`90813`** — Índice **65.80** (`1` clínica física para 4,491 casos, 58.4% sin esterilizar).
* **Estacionalidad:** El gráfico mensual destaca la ventana preventiva **marzo–mayo** para anticipar el repunte de camadas vulnerables (`UNDER AGE/WEIGHT`) e ingresos estivales.

---

## 6. Instalación y Ejecución

### Requisitos
* **Python 3.10+**
* Librerías principales: `pandas >= 2.0`, `numpy >= 1.24`, `matplotlib >= 3.7`, `folium >= 0.15`, `streamlit >= 1.35`, `plotly >= 5.20`, `scipy >= 1.11`.

### Pasos

```bash
# Instalar dependencias
pip install -r requirements.txt

# (Opcional / Regenerar datos y gráficos) Ejecutar el pipeline completo
python main.py

# Lanzar la aplicación web interactiva
streamlit run app.py
```

Para regenerar únicamente las 4 figuras estáticas en `entregables_sic/` (una vez generados los CSV limpios):

```bash
python src/visualizaciones.py
```

---

## 7. Consideraciones Metodológicas y Replicabilidad

* **Subregistro y alcance:** Los datos reflejan únicamente animales ingresados o reportados al refugio de Long Beach; el año **2026** corresponde a un corte parcial. Las variables sanitarias se restringen a las registradas en el dataset (`Intake Condition`, `duracion_estancia`, `sobrevivio`) sin inferir diagnósticos médicos ausentes.
* **Replicabilidad:** El diseño modular en `src/` permite replicar el sistema en otra ciudad sustituyendo los CSV de `data/raw/` y ajustando los límites geográficos (`BBOX_LAT`, `BBOX_LON`) y coordenadas de origen en `src/data_processing.py` y `src/analisis_espacial.py`.
