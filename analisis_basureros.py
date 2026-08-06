"""
====================================================================
 ANÁLISIS DE SOSTENIBILIDAD DE BASUREROS - UNIVERSIDAD CENTRAL
====================================================================
Programa que implementa los métodos de análisis e indicadores
solicitados a partir de la base de datos de campo:

MÉTODOS DE ANÁLISIS
  1. Elaboración de mapas GIS
  2. Mapas de calor
  3. Identificación de zonas con déficit de contenedores
  4. Tomar fotos y geoposición de los basureros
  5. Organización (resumen por facultad / tipo / estado)

INDICADORES
  1. Distancia promedio entre basureros
  2. Porcentaje de áreas cubiertas
  3. Número de usuarios por basurero (requiere población; ver abajo)

SALIDAS (carpeta "resultados/"):
  - mapa_basureros.html        -> mapa GIS interactivo (capas: puntos,
                                   calor y zonas de déficit)
  - dashboard_indicadores.png  -> gráficos resumen
  - resumen_por_facultad.csv   -> tabla de organización
  - indicadores.csv            -> tabla de indicadores calculados
  - fotos_geoposicion.csv      -> listado de fotos + coordenadas
====================================================================
"""
import math
import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.offsetbox import OffsetImage, AnnotationBbox
import folium
from folium.plugins import HeatMap

# --------------------------------------------------------------
# CONFIGURACIÓN POR DEFECTO
# --------------------------------------------------------------
RADIO_COBERTURA_M_DEF = 40
PASO_GRID_DEF = 0.00025
POBLACION_POR_FACULTAD_DEF = {}   # diccionario vacío por defecto

COLOR_ESTADO = {
    "Bueno": "green",
    "Regular": "orange",
    "Malo": "red",
}

# --------------------------------------------------------------
# 0. CARGA Y LIMPIEZA DE DATOS
# --------------------------------------------------------------

def cargar_datos(ruta_excel: str) -> pd.DataFrame:
    df = pd.read_excel(ruta_excel, sheet_name=0)

    columnas = {
        "Facultad/Sector": "facultad",
        "Número de grupo": "grupo",
        "_Localizacion de basureros_latitude": "lat",
        "_Localizacion de basureros_longitude": "lon",
        "Tipo de basurero ": "tipo",
        "Estado físico general": "estado",
        "Material de fabricación": "material",
        "Capacidad aproximada ": "capacidad",
        "Nivel de llenado Aproximado": "llenado",
        "Zona/Area donde está ubicado": "zona",
        "Etiqueta del basurero": "etiqueta",
        "Foto del basurero": "foto_archivo",
        "Foto del basurero_URL": "foto_url",
        "Notas De Campo": "notas",
    }
    # Renombrar solo columnas existentes
    columnas_existentes = {k: v for k, v in columnas.items() if k in df.columns}
    df = df.rename(columns=columnas_existentes)
    # Asegurar que las columnas requeridas estén presentes
    for col in ["facultad", "tipo", "estado", "material", "capacidad", "llenado", "zona"]:
        if col not in df.columns:
            df[col] = ""

    # limpiar textos
    for c in ["facultad", "tipo", "estado", "material", "capacidad", "llenado", "zona"]:
        df[c] = df[c].astype(str).str.strip()

    # descartar filas sin coordenadas válidas
    df = df.dropna(subset=["lat", "lon"])
    df = df[(df["lat"] != 0) & (df["lon"] != 0)]

    return df.reset_index(drop=True)


# --------------------------------------------------------------
# UTILIDADES GEOGRÁFICAS
# --------------------------------------------------------------

def distancia_haversine_m(lat1, lon1, lat2, lon2):
    r = 6371000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (math.sin(dphi / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(dlambda / 2) ** 2)
    return 2 * r * math.asin(math.sqrt(a))


# --------------------------------------------------------------
# 1. MAPA GIS + 2. MAPA DE CALOR + 3. ZONAS DE DÉFICIT
# --------------------------------------------------------------

def construir_mapa(df: pd.DataFrame, radio_cobertura_m: float, paso_grid: float, ruta_salida: str):
    centro = [df["lat"].mean(), df["lon"].mean()]
    mapa = folium.Map(location=centro, zoom_start=17, tiles=None)

    # Capa base satelital
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Esri, Maxar, Earthstar Geographics",
        name="Satelital",
        overlay=False,
        control=True,
    ).add_to(mapa)

    # Capa base de calles
    folium.TileLayer(
        tiles="CartoDB positron",
        name="Mapa de calles",
        overlay=False,
        control=True,
    ).add_to(mapa)

    # Capa 1: puntos GIS
    capa_puntos = folium.FeatureGroup(name="1. Mapa GIS - Basureros", show=True)
    for idx, fila in df.iterrows():
        color = COLOR_ESTADO.get(fila["estado"], "gray")
        foto_html = ""
        if pd.notna(fila.get("foto_url", "")):
            foto_html = f"""
            <br>
            <img src="{fila['foto_url']}" width="240"
                 onerror="this.style.display='none';
                          document.getElementById('link-{idx}').style.display='block';"
                 style="border-radius:6px;margin-top:4px;"><br>
            <a id="link-{idx}" href="{fila['foto_url']}" target="_blank"
               style="display:none;">Ver foto (requiere sesión en KoboToolbox)</a>
            """
        popup_html = f"""
        <b>Facultad:</b> {fila['facultad']}<br>
        <b>Tipo:</b> {fila['tipo']}<br>
        <b>Estado:</b> {fila['estado']}<br>
        <b>Capacidad:</b> {fila['capacidad']}<br>
        <b>Nivel de llenado:</b> {fila['llenado']}<br>
        <b>Zona:</b> {fila['zona']}<br>
        <b>Etiqueta:</b> {fila['etiqueta']}<br>
        {foto_html}
        """
        folium.CircleMarker(
            location=[fila["lat"], fila["lon"]],
            radius=6,
            color=color,
            fill=True,
            fill_color=color,
            fill_opacity=0.85,
            popup=folium.Popup(popup_html, max_width=280, lazy=False),
        ).add_to(capa_puntos)
    capa_puntos.add_to(mapa)

    # Capa 2: mapa de calor
    puntos_calor = df[["lat", "lon"]].values.tolist()
    capa_calor = folium.FeatureGroup(name="2. Mapa de calor (densidad de basureros)", show=False)
    HeatMap(puntos_calor, radius=22, blur=18).add_to(capa_calor)
    capa_calor.add_to(mapa)

    # Capa 3: zonas con déficit
    capa_deficit = folium.FeatureGroup(
        name=f"3. Zonas con déficit (> {radio_cobertura_m:.0f} m sin basurero cercano)",
        show=True,
    )
    lat_min, lat_max = df["lat"].min(), df["lat"].max()
    lon_min, lon_max = df["lon"].min(), df["lon"].max()
    margen = paso_grid * 4
    lat = lat_min - margen
    puntos_deficit = 0
    puntos_totales_grid = 0
    while lat <= lat_max + margen:
        lon = lon_min - margen
        while lon <= lon_max + margen:
            dist_min = min(
                distancia_haversine_m(lat, lon, r.lat, r.lon)
                for r in df.itertuples()
            )
            puntos_totales_grid += 1
            if dist_min > radio_cobertura_m:
                puntos_deficit += 1
                folium.CircleMarker(
                    location=[lat, lon],
                    radius=3,
                    color="crimson",
                    fill=True,
                    fill_opacity=0.5,
                    opacity=0.5,
                ).add_to(capa_deficit)
            lon += paso_grid
        lat += paso_grid
    capa_deficit.add_to(mapa)

    folium.LayerControl(collapsed=False).add_to(mapa)
    mapa.save(ruta_salida)
    return puntos_deficit, puntos_totales_grid


# --------------------------------------------------------------
# 4. EXPORTAR FOTOS Y GEOPOSICIÓN
# --------------------------------------------------------------

def exportar_fotos_geoposicion(df: pd.DataFrame, ruta_csv: str):
    tabla = df[["etiqueta", "facultad", "lat", "lon", "foto_archivo", "foto_url"]]
    tabla.to_csv(ruta_csv, index=False, encoding="utf-8-sig")
    return tabla


# --------------------------------------------------------------
# 5. RESUMEN POR FACULTAD
# --------------------------------------------------------------

def resumen_por_facultad(df: pd.DataFrame) -> pd.DataFrame:
    resumen = (
        df.groupby("facultad")
        .agg(
            n_basureros=("etiqueta", "count"),
            buen_estado=("estado", lambda s: (s == "Bueno").sum()),
            estado_regular=("estado", lambda s: (s == "Regular").sum()),
            mal_estado=("estado", lambda s: (s == "Malo").sum()),
            tipos_distintos=("tipo", "nunique"),
        )
        .sort_values("n_basureros", ascending=False)
        .reset_index()
    )
    return resumen


# --------------------------------------------------------------
# INDICADORES
# --------------------------------------------------------------

def indicador_distancia_promedio(df: pd.DataFrame) -> float:
    distancias_min = []
    coords = list(zip(df["lat"], df["lon"]))
    for i, (lat1, lon1) in enumerate(coords):
        mejores = [
            distancia_haversine_m(lat1, lon1, lat2, lon2)
            for j, (lat2, lon2) in enumerate(coords) if j != i
        ]
        if mejores:
            distancias_min.append(min(mejores))
    if not distancias_min:
        return 0.0
    return sum(distancias_min) / len(distancias_min)


def indicador_porcentaje_area_cubierta(puntos_deficit, puntos_totales_grid) -> float:
    if puntos_totales_grid == 0:
        return 0.0
    cubiertos = puntos_totales_grid - puntos_deficit
    return 100 * cubiertos / puntos_totales_grid


def indicador_usuarios_por_basurero(df: pd.DataFrame, poblacion: dict) -> pd.DataFrame:
    filas = []
    for facultad, grupo in df.groupby("facultad"):
        n_basureros = len(grupo)
        pob = poblacion.get(facultad.strip())
        usuarios_por_basurero = (pob / n_basureros) if pob else None
        filas.append({
            "facultad": facultad,
            "n_basureros": n_basureros,
            "poblacion_estimada": pob,
            "usuarios_por_basurero": usuarios_por_basurero,
        })
    return pd.DataFrame(filas)


# --------------------------------------------------------------
# DASHBOARD DE GRÁFICOS CON INDICADORES Y EXPLICACIONES
# --------------------------------------------------------------

def graficar_dashboard(df: pd.DataFrame, resumen_fac: pd.DataFrame,
                       distancia_promedio: float, porcentaje_area: float,
                       usuarios_df: pd.DataFrame,
                       ruta_png: str):
    """
    Crea un dashboard profesional con gráficos y cuadros de indicadores.
    Incluye explicaciones de los colores y el mapa de calor.
    """
    fig = plt.figure(figsize=(16, 12))
    gs = fig.add_gridspec(4, 3, height_ratios=[0.5, 1.2, 1.2, 0.7])

    # ======== FILA 0: Título y logo ========
    ax_logo = fig.add_subplot(gs[0, 0])
    # Dibujar logo simple (reciclaje)
    ax_logo.set_xlim(-1.5, 1.5)
    ax_logo.set_ylim(-1.5, 1.5)
    ax_logo.axis("off")
    ax_logo.set_aspect("equal")
    for i in range(3):
        angulo = 90 + i * 120
        t = (plt.matplotlib.transforms.Affine2D()
             .rotate_deg_around(0, 0, angulo) + ax_logo.transData)
        flecha = mpatches.FancyArrow(
            0, 0.6, 0.6, 0,
            width=0.2, head_width=0.45, head_length=0.35,
            length_includes_head=True, color="#2e7d32",
        )
        flecha.set_transform(t)
        ax_logo.add_patch(flecha)

    ax_titulo = fig.add_subplot(gs[0, 1:])
    ax_titulo.axis("off")
    ax_titulo.text(0.5, 0.7, "Sostenibilidad de Basureros", fontsize=24,
                   fontweight="bold", ha="center", va="center")
    ax_titulo.text(0.5, 0.3, "Universidad Central del Ecuador - Reporte de campo",
                   fontsize=14, color="gray", ha="center", va="center")

    # ======== FILA 1: Indicadores destacados ========
    ax_indicadores = fig.add_subplot(gs[1, :])
    ax_indicadores.axis("off")
    # Crear tres recuadros con los indicadores
    textos = [
        f"📏 Distancia promedio entre basureros\n{distancia_promedio:.1f} m",
        f"📊 Área cubierta (radio {RADIO_COBERTURA_M_DEF} m)\n{porcentaje_area:.1f}%",
        f"👥 Usuarios por basurero\n{usuarios_df['usuarios_por_basurero'].mean():.1f} (promedio)" if not usuarios_df['usuarios_por_basurero'].isna().all() else "No disponible"
    ]
    colores_fondo = ["#e8f5e9", "#e3f2fd", "#fff3e0"]
    for i, txt in enumerate(textos):
        x = 0.05 + i * 0.32
        y = 0.2
        rect = plt.Rectangle((x, y-0.05), 0.28, 0.6, facecolor=colores_fondo[i],
                             edgecolor="#333", linewidth=1.5, alpha=0.8)
        ax_indicadores.add_patch(rect)
        ax_indicadores.text(x+0.14, y+0.45, txt, ha="center", va="center",
                            fontsize=12, fontweight="bold", wrap=True)

    # ======== FILA 2: Gráficos principales ========
    # Gráfico 1: Basureros por facultad (top 10)
    ax1 = fig.add_subplot(gs[2, 0])
    top10 = resumen_fac.head(10)
    ax1.barh(top10["facultad"], top10["n_basureros"], color="#3a7d44")
    ax1.invert_yaxis()
    ax1.set_title("N° de basureros por facultad (top 10)")
    ax1.set_xlabel("Cantidad")
    ax1.tick_params(axis='y', labelsize=8)

    # Gráfico 2: Estado físico
    ax2 = fig.add_subplot(gs[2, 1])
    conteo_estado = df["estado"].value_counts()
    colores_estado = [COLOR_ESTADO.get(e, "gray") for e in conteo_estado.index]
    wedges, texts, autotexts = ax2.pie(conteo_estado.values, labels=conteo_estado.index,
                                        autopct="%1.0f%%", colors=colores_estado,
                                        startangle=90, textprops={'fontsize': 10})
    ax2.set_title("Estado físico general")
    # Leyenda de colores
    ax2.text(-0.3, -1.2, "🔴 Malo   🟠 Regular   🟢 Bueno",
             fontsize=9, ha="center", va="center")

    # Gráfico 3: Tipo de basurero
    ax3 = fig.add_subplot(gs[2, 2])
    conteo_tipo = df["tipo"].value_counts()
    ax3.barh(conteo_tipo.index, conteo_tipo.values, color="#2c6e91")
    ax3.invert_yaxis()
    ax3.set_title("Tipo de basurero")
    ax3.set_xlabel("Cantidad")
    ax3.tick_params(axis='y', labelsize=8)

    # ======== FILA 3: Nivel de llenado + explicación mapa de calor ========
    ax4 = fig.add_subplot(gs[3, 0])
    orden_llenado = ["25%", "50%", "75%", "100% o más"]
    conteo_llenado = df["llenado"].value_counts().reindex(orden_llenado).fillna(0)
    ax4.bar(conteo_llenado.index, conteo_llenado.values, color="#c1440e")
    ax4.set_title("Nivel de llenado aproximado")
    ax4.set_ylabel("Cantidad")
    ax4.tick_params(axis='x', rotation=45)

    # Explicación de colores de puntos (mapa GIS)
    ax5 = fig.add_subplot(gs[3, 1])
    ax5.axis("off")
    ax5.set_title("Significado de colores en el mapa", fontsize=11, fontweight="bold")
    ax5.text(0.05, 0.8, "🟢 Verde  = Estado Bueno", fontsize=10, va="center")
    ax5.text(0.05, 0.6, "🟠 Naranja = Estado Regular", fontsize=10, va="center")
    ax5.text(0.05, 0.4, "🔴 Rojo   = Estado Malo", fontsize=10, va="center")
    ax5.text(0.05, 0.2, "🔥 Mapa de calor: muestra zonas de mayor\n   concentración de basureros.", fontsize=10, va="center")

    # Explicación de zonas de déficit
    ax6 = fig.add_subplot(gs[3, 2])
    ax6.axis("off")
    ax6.set_title("Zonas con déficit", fontsize=11, fontweight="bold")
    ax6.text(0.05, 0.8, "🔴 Puntos rojos: áreas que no tienen\n   un basurero en un radio de 40 m.", fontsize=10, va="center")
    ax6.text(0.05, 0.5, "Estas zonas necesitan nuevos\n   contenedores para mejorar la cobertura.", fontsize=10, va="center")

    plt.tight_layout()
    plt.savefig(ruta_png, dpi=150, bbox_inches='tight')
    plt.close(fig)


# --------------------------------------------------------------
# FUNCIÓN PRINCIPAL PARAMETRIZABLE
# --------------------------------------------------------------

def main(archivo_excel="datos_basureros.xlsx",
         radio_cobertura_m=RADIO_COBERTURA_M_DEF,
         paso_grid=PASO_GRID_DEF,
         poblacion_por_facultad=None,
         callback=None):
    """
    Ejecuta todo el análisis y devuelve un dict con las rutas de salida.
    """
    if callback:
        callback("Cargando datos...")

    df = cargar_datos(archivo_excel)
    if callback:
        callback(f"  {len(df)} basureros con coordenadas válidas.")

    # Crear carpeta de resultados
    carpeta_salida = "resultados"
    os.makedirs(carpeta_salida, exist_ok=True)

    # 1-2-3: Mapa GIS + calor + déficit
    if callback:
        callback("Generando mapa GIS + mapa de calor + zonas de déficit...")
    ruta_mapa = os.path.join(carpeta_salida, "mapa_basureros.html")
    puntos_deficit, puntos_totales = construir_mapa(
        df, radio_cobertura_m, paso_grid, ruta_mapa
    )
    if callback:
        callback(f"  Mapa guardado en: {ruta_mapa}")

    # 4: Fotos y geoposición
    if callback:
        callback("Exportando fotos y geoposición...")
    ruta_fotos = os.path.join(carpeta_salida, "fotos_geoposicion.csv")
    exportar_fotos_geoposicion(df, ruta_fotos)
    if callback:
        callback(f"  Tabla guardada en: {ruta_fotos}")

    # 5: Resumen por facultad
    if callback:
        callback("Organizando resumen por facultad...")
    resumen_fac = resumen_por_facultad(df)
    ruta_resumen = os.path.join(carpeta_salida, "resumen_por_facultad.csv")
    resumen_fac.to_csv(ruta_resumen, index=False, encoding="utf-8-sig")
    if callback:
        callback(f"  Tabla guardada en: {ruta_resumen}")

    # Indicadores
    if callback:
        callback("Calculando indicadores...")
    dist_prom = indicador_distancia_promedio(df)
    pct_area = indicador_porcentaje_area_cubierta(puntos_deficit, puntos_totales)

    if poblacion_por_facultad is None:
        poblacion_por_facultad = {}
    usuarios_df = indicador_usuarios_por_basurero(df, poblacion_por_facultad)
    ruta_usuarios = os.path.join(carpeta_salida, "usuarios_por_basurero.csv")
    usuarios_df.to_csv(ruta_usuarios, index=False, encoding="utf-8-sig")

    # Guardar indicadores principales
    tabla_indicadores = pd.DataFrame([
        {"indicador": "Distancia promedio entre basureros (m)",
         "valor": round(dist_prom, 1)},
        {"indicador": f"Porcentaje de área cubierta (radio {radio_cobertura_m} m)",
         "valor": f"{pct_area:.1f}%"},
        {"indicador": "N° usuarios por basurero",
         "valor": ("ver 'usuarios_por_basurero.csv'"
                    if not poblacion_por_facultad else "calculado por facultad")},
    ])
    ruta_indicadores = os.path.join(carpeta_salida, "indicadores.csv")
    tabla_indicadores.to_csv(ruta_indicadores, index=False, encoding="utf-8-sig")

    # Dashboard mejorado
    if callback:
        callback("Generando dashboard de gráficos con indicadores...")
    ruta_png = os.path.join(carpeta_salida, "dashboard_indicadores.png")
    graficar_dashboard(df, resumen_fac, dist_prom, pct_area, usuarios_df, ruta_png)
    if callback:
        callback(f"  Dashboard guardado en: {ruta_png}")

    if callback:
        callback("✅ Análisis completado.")

    return {
        'mapa': ruta_mapa,
        'dashboard': ruta_png,
        'resumen': ruta_resumen,
        'indicadores': ruta_indicadores,
        'fotos': ruta_fotos,
        'usuarios': ruta_usuarios,
        'distancia_promedio': dist_prom,
        'porcentaje_area_cubierta': pct_area,
    }


# --------------------------------------------------------------
# PUNTO DE ENTRADA PARA LÍNEA DE COMANDOS (opcional)
# --------------------------------------------------------------
if __name__ == "__main__":
    # Si se ejecuta directamente, usar valores por defecto
    resultado = main()
    print("\nRESUMEN DE INDICADORES")
    print("=" * 60)
    print(f"Distancia promedio entre basureros : {resultado['distancia_promedio']:.1f} m")
    print(f"Porcentaje de área cubierta         : {resultado['porcentaje_area_cubierta']:.1f}%")
    print("=" * 60)
    print(f"\nTodos los archivos generados en la carpeta 'resultados/'")