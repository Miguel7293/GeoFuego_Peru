<div align="center">

<img src="assets/logo.svg" alt="Logo de GeoFuego Perú" width="140">

# GeoFuego Perú

**Atlas geoespacial de focos de calor e incendios del Perú, 2003-2025, construido en QGIS**

![QGIS](https://img.shields.io/badge/QGIS-3.44-589632?logo=qgis&logoColor=white)
![Python](https://img.shields.io/badge/Python-GeoPandas-3776AB?logo=python&logoColor=white)
![Datos](https://img.shields.io/badge/datos-NASA%20FIRMS%20%C2%B7%20SERNANP%20%C2%B7%20Natural%20Earth-4F7361)
![Informe](https://img.shields.io/badge/informe-LaTeX%20%2F%20PDF-008080?logo=latex&logoColor=white)

Proyecto de fin de semestre · Ciencia de Datos · Universidad Nacional del Altiplano - Puno

[Informe (PDF)](informe/informe.pdf) · [Descargar proyecto listo para QGIS](https://github.com/Miguel7293/GeoFuego_Peru/releases/latest) · [Mapas](#mapas)

<img src="mapas/1_focos_por_altitud.png" alt="Focos de calor del Perú por altitud sobre imagen satelital" width="90%">

</div>

## La idea

Los satélites registran cada día los puntos calientes del planeta. Para el Perú son cientos de miles de filas en una tabla, donde no se ve **dónde** se concentra el fuego, **cuándo** llega a cada zona ni **qué** tiene cerca.

| | Pregunta | Mapa |
|---|---|---|
| P1 | ¿Cómo se reparten los focos según la altitud? | 1 |
| P2 | ¿Dónde ocurren los incendios más intensos? | 3 |
| P3 | ¿Qué departamentos tienen más focos por área? | 2 |
| P4 | ¿Qué relación tiene el fuego con las carreteras y las áreas protegidas? | 4 |
| P5 | ¿Cuándo arde cada zona? | Calendario |
| P6 | ¿Cómo es el fuego en Puno? | 6 |

## Cómo abrirlo

1. **Descarga la carpeta completa** (en GitHub: **Code → Download ZIP**) y **descomprímela**. El proyecto usa rutas relativas: el `.qgz` debe quedar junto a `datos/`.
2. **Abre `GeoFuego_Peru.qgz`** con **QGIS 3.44 o posterior** ([descargar QGIS](https://qgis.org/download/)).
3. **Ten internet** para ver la imagen satelital y OpenStreetMap. Las demás capas funcionan sin conexión.

| Para ver | Haz esto |
|---|---|
| Las capas | Panel **Capas**: 4 grupos (Fuego, Referencia, Resumen por departamento, Mapas base). |
| Los 5 mapas terminados | **Proyecto → Composiciones**. |
| La animación 2003-2025 | **Ver → Paneles → Controlador temporal**, modo animado y ▶. Los focos aparecen mes a mes. |
| El dato de un foco | **Identificar objetos** y clic sobre un punto: fecha, potencia, altitud, departamento y distancia a una carretera. |
| Otras capas | **Incendios extremos**, **Mapa de calor**, **Áreas protegidas**, **Carreteras**, **Puno**, **Coropleta** y **OpenStreetMap** vienen apagadas. |

## Hallazgos

1. **El fuego se concentra en el borde occidental de la selva.** Huánuco, San Martín, Pasco, Junín y Ucayali reúnen el 60 % de los focos en el 20 % del territorio.
2. **La mayoría de los incendios más intensos está en la sierra:** 13 de los 20 mayores ocurrieron sobre los 2500 m.
3. **Por área, destacan Huánuco (113) y San Martín (106)** focos por cada 100 km². Ucayali es el primero en cantidad y el quinto por área.
4. **En las tierras bajas el fuego sigue a las carreteras:** el 40 % de los focos está a 10 km o menos de una carretera principal, frente al 11 % de puntos al azar.
5. **Solo el 1,3 % de los focos cae en áreas protegidas,** que cubren el 14,5 % del país. Parte de la diferencia puede deberse a que son zonas remotas.
6. **Cada zona tiene su calendario.** En las tierras bajas, septiembre concentra el 41 % de los focos; la sierra arde antes y durante más meses.
7. **En Puno, el 78 % de los focos es altoandino,** y la mitad ocurre entre junio y agosto.

## Mapas

| | |
|---|---|
| ![Mapa 1](mapas/1_focos_por_altitud.png) **1. Focos por altitud** | ![Mapa 2](mapas/2_densidad_por_departamento.png) **2. Densidad por departamento** |
| ![Mapa 3](mapas/3_incendios_extremos.png) **3. Incendios extremos** | ![Mapa 4](mapas/4_carreteras_y_areas_protegidas.png) **4. Carreteras y áreas protegidas** |
| ![Mapa 6](mapas/6_puno_focos_altoandinos.png) **6. Acercamiento a Puno** | ![Calendario](mapas/5_calendario_del_fuego.png) **5. Calendario del fuego** |

<details>
<summary><b>Interfaz de QGIS con el proyecto abierto</b></summary>

![Interfaz de QGIS](mapas/0_interfaz_qgis.png)
</details>

## Datos

| Capa | Fuente | Contenido |
|---|---|---|
| `focos`, `extremos` | [NASA FIRMS](https://firms.modaps.eosdis.nasa.gov), MODIS Colección 6.1 | 323 880 focos válidos de 348 942 registros; 257 incendios de 500 MW o más |
| `anp` | [SERNANP](https://geo.sernanp.gob.pe) | 72 áreas naturales protegidas (parte terrestre) |
| `carreteras`, `departamentos`, `paises` | [Natural Earth](https://www.naturalearthdata.com) | Carreteras principales y límites políticos |
| Altitud (en `originales/`) | [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) | Modelo de elevación, píxel de unos 600 m |
| Mapas base | Esri World Imagery, OpenStreetMap | Imagen satelital y calles (en línea) |

**Limpieza:** se descartaron 4111 fuentes fijas, 595 detecciones en volcanes (casi todas en el Sabancaya), 150 en el mar y 20 206 de confianza menor que 30 %.

**`datos/originales/`:** los 23 CSV anuales de FIRMS están unidos en un solo archivo comprimido, las teselas de altitud en un GeoTIFF, y los departamentos y carreteras de Natural Earth recortados a la zona del Perú.

**Limitaciones:** un foco es un píxel de 1 km, no un incendio ni un área quemada. Terra y Aqua están al final de su vida útil, así que los años recientes, en especial 2025, deben compararse con cautela.

## Estructura

```
├── GeoFuego_Peru.qgz            Proyecto de QGIS (abrir este)
├── datos/
│   ├── focos_peru.gpkg          Datos procesados: 6 capas en un GeoPackage
│   └── originales/              Datos de partida
├── scripts/
│   ├── 1_preparar_datos.py      Limpieza, cruces espaciales y GeoPackage
│   ├── 2_crear_proyecto_qgis.py Capas, estilos, composiciones y exportación (PyQGIS)
│   └── 3_calendario_fuego.py    Gráfico mensual y anual
├── mapas/                       Mapas exportados (PNG)
├── informe/                     Informe en LaTeX y PDF
└── assets/logo.svg
```

## Rehacer todo desde cero

En la **OSGeo4W Shell** que instala QGIS, dentro de esta carpeta:

```bat
python-qgis-ltr scripts\1_preparar_datos.py
python-qgis-ltr scripts\2_crear_proyecto_qgis.py
python-qgis-ltr scripts\3_calendario_fuego.py
```

El informe se compila con [Tectonic](https://tectonic-typesetting.github.io): `tectonic informe/informe.tex`.

## Autora

**Maria Vanesa Yucra Mendoza** · Escuela Profesional de Ingeniería de Sistemas, UNA Puno
Docente: Dr. Pablo Cesar Tapia Catacora · Diciembre de 2026
