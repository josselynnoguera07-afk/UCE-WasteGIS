# 🗑️ UCE WasteGIS

## Descripción

**UCE WasteGIS** es una plataforma desarrollada para la **Universidad Central del Ecuador** que permite monitorear y analizar el estado de los basureros del campus mediante un **Sistema de Información Geográfica (GIS)**.

La aplicación integra un mapa interactivo con mapas de calor, indicadores visuales y un dashboard estadístico que facilita la toma de decisiones para mejorar la gestión de residuos y optimizar la ubicación de los basureros.

---

## Características

* 🗺️ Mapa GIS interactivo.
* 🔥 Visualización mediante mapas de calor.
* 📍 Ubicación geográfica de cada basurero.
* 📷 Fotografías de cada punto registrado.
* 🗑️ Estado del basurero.
* 📊 Nivel de llenado.
* 📈 Dashboard con métricas y gráficos estadísticos.
* 🌍 Cambio entre vista de mapa y vista satelital.
* 🎨 Clasificación por colores:

  * 🟢 Verde: Buen estado.
  * 🟡 Amarillo: Estado regular.
  * 🔴 Rojo: Mal estado.
* 📌 Identificación de zonas con mayor deficiencia de basureros mediante la concentración de puntos en mal estado.

---

## Objetivo

Desarrollar una herramienta geoespacial que permita visualizar, analizar y monitorear el estado de los basureros de la Universidad Central del Ecuador, proporcionando información útil para mejorar la planificación del mantenimiento, la limpieza y la distribución de los puntos de recolección de residuos.

---

## Tecnologías utilizadas

* Python
* Folium
* Leaflet.js
* Pandas
* OpenPyXL
* HTML
* CSS
* JavaScript

---

## Funcionalidades principales

* Registro de información de cada basurero.
* Visualización sobre mapa GIS.
* Visualización mediante mapa de calor.
* Dashboard con indicadores.
* Fotografías asociadas a cada punto.
* Clasificación por estado.
* Consulta del nivel de llenado.
* Vista satelital.
* Estadísticas en tiempo real a partir de los datos recopilados.

---

## Dashboard

El dashboard permite visualizar información como:

* Número total de basureros.
* Estado general de los basureros.
* Distribución por estado.
* Nivel de llenado.
* Gráficos estadísticos.
* Indicadores de zonas críticas.
* Métricas generales del levantamiento.

---

## Interpretación de colores

| Color       | Estado         |
| ----------- | -------------- |
| 🟢 Verde    | Buen estado    |
| 🟡 Amarillo | Estado regular |
| 🔴 Rojo     | Mal estado     |

Una alta concentración de puntos rojos permite identificar sectores donde existe una mayor necesidad de mantenimiento o reemplazo de basureros.

---

## Estructura del proyecto

```text
UCE-WasteGIS/
│
├── datos/
│   └── datos_basureros.xlsx
│
├── imagenes/
│
├── dashboard/
│
├── mapas/
│
├── src/
│
├── main.py
├── requirements.txt
└── README.md
```

---

## Instalación

1. Clonar el repositorio.

```bash
git clone https://github.com/usuario/UCE-WasteGIS.git
```

2. Entrar al proyecto.

```bash
cd UCE-WasteGIS
```

3. Instalar las dependencias.

```bash
pip install -r requirements.txt
```

4. Ejecutar la aplicación.

```bash
python main.py
```

---

## Casos de uso

* Gestión de residuos universitarios.
* Monitoreo de infraestructura.
* Apoyo a decisiones institucionales.
* Identificación de zonas con déficit de basureros.
* Seguimiento del mantenimiento de los puntos de recolección.

---

## Capturas

Se recomienda agregar imágenes como:

* Dashboard.
* Mapa GIS.
* Vista satelital.
* Mapa de calor.
* Ventanas emergentes con fotografías e información de cada basurero.

---

## Futuras mejoras

* Actualización de datos en tiempo real.
* Integración con sensores IoT para medir el nivel de llenado.
* Aplicación móvil para el levantamiento de información.
* Alertas automáticas para basureros en mal estado.
* Reportes en PDF y Excel.
* Análisis histórico y comparativo.

---

## Autores

Proyecto desarrollado por Josselyn Noguera como parte de un trabajo académico de la **Universidad Central del Ecuador**.

**Proyecto:** UCE WasteGIS

