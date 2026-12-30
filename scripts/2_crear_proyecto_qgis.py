"""Arma GeoFuego_Peru.qgz (capas, estilos y composiciones) y exporta los mapas a PNG.
Uso: python-qgis-ltr.bat scripts/2_crear_proyecto_qgis.py"""
import os, sys
from pathlib import Path
from qgis.core import *
from qgis.PyQt.QtCore import QDateTime
from qgis.PyQt.QtGui import QColor, QFont

sys.stdout.reconfigure(encoding='utf-8')
RAIZ = Path(__file__).resolve().parents[1]
GPKG = (RAIZ / 'datos/focos_peru.gpkg').as_posix()
COL = {'Tierras bajas': '#eda100', 'Laderas': '#e34948', 'Zona altoandina': '#2a78d6'}
ETQ = {'Tierras bajas': 'Tierras bajas (hasta 500 m)', 'Laderas': 'Laderas (500 a 2500 m)', 'Zona altoandina': 'Zona altoandina (más de 2500 m)'}

app = QgsApplication([], False); app.initQgis()
QgsSettings().setValue('qgis/walForSqlite3', False)   # evita bloqueos al abrir varias capas del mismo GPKG
P = QgsProject.instance(); P.clear()
P.setTitle('Focos de calor e incendios en el Perú, 2003-2025')
P.setFilePathStorage(Qgis.FilePathType.Relative)
MERC, WGS = QgsCoordinateReferenceSystem('EPSG:3857'), QgsCoordinateReferenceSystem('EPSG:4326')
P.setCrs(MERC)

def vec(tabla, nombre, filtro=''):
    l = QgsVectorLayer(f'{GPKG}|layername={tabla}', nombre, 'ogr')
    assert l.isValid(), nombre
    if filtro: assert l.setSubsetString(filtro)
    return l
def xyz(url, nombre, z):
    l = QgsRasterLayer(f'type=xyz&url={url}&zmin=0&zmax={z}', nombre, 'wms')
    assert l.isValid(), nombre
    return l
def punto(color, tam, borde='#ffffff', ancho=0.1, alfa=1.0):
    p = {'name': 'circle', 'color': color, 'size': str(tam), 'outline_color': borde, 'outline_width': str(ancho)}
    if ancho == 0: p['outline_style'] = 'no'
    s = QgsMarkerSymbol.createSimple(p); s.setOpacity(alfa); return s
def relleno(**p):
    return QgsFillSymbol.createSimple(p)
def etiquetar(l, expr, tam=8, color='#ffffff', halo='#1a1a19', dist=1.2, poligono=False):
    c = QgsPalLayerSettings(); c.fieldName = expr; c.isExpression = True
    f = QgsTextFormat(); f.setFont(QFont('Arial', 8, QFont.Bold)); f.setSize(tam); f.setColor(QColor(color))
    b = QgsTextBufferSettings(); b.setEnabled(True); b.setSize(0.7); b.setColor(QColor(halo)); f.setBuffer(b); c.setFormat(f)
    if not poligono:
        c.placement = Qgis.LabelPlacement.OrderedPositionsAroundPoint; c.dist = dist
    l.setLabeling(QgsVectorLayerSimpleLabeling(c)); l.setLabelsEnabled(True)

sat = xyz('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/%7Bz%7D/%7By%7D/%7Bx%7D', 'Imagen satelital (Esri World Imagery)', 17)
osm = xyz('https://tile.openstreetmap.org/%7Bz%7D/%7Bx%7D/%7By%7D.png', 'OpenStreetMap', 19)

# Focos por zona altitudinal
def capa_focos(tam, alfa, nombre='Focos de calor por altitud'):
    l = vec('focos', nombre)
    cats = []
    for k in COL:
        s = punto(COL[k], 2.4, ancho=0, alfa=alfa)      # en la leyenda no hay foco (frp nulo): 2,4 mm
        s.symbolLayer(0).setDataDefinedProperty(QgsSymbolLayer.PropertySize, QgsProperty.fromExpression(f'if("frp_mw" is null, 2.4, {tam})'))
        cats.append(QgsRendererCategory(k, s, ETQ[k]))
    l.setRenderer(QgsCategorizedSymbolRenderer('zona', cats))
    l.setMapTipTemplate('<b>[% format_date("fecha_utc",\'dd/MM/yyyy\') %]</b><br>FRP: [% "frp_mw" %] MW<br>Altitud: [% "altitud_m" %] m<br>[% "departamento" %]')
    return l
foc = capa_focos(0.55, .6)
foc2 = capa_focos(1.1, .8, 'Focos de calor (punto grande, para acercamientos)')
t = foc.temporalProperties(); t.setIsActive(True)
t.setMode(Qgis.VectorTemporalMode.FeatureDateTimeInstantFromField); t.setStartField('fecha_utc'); t.setAccumulateFeatures(False)

calor = vec('focos', 'Mapa de calor (densidad de focos)')
h = QgsHeatmapRenderer(); h.setRadius(4)
h.setColorRamp(QgsGradientColorRamp(QColor(237, 161, 0, 0), QColor(227, 73, 72, 230))); calor.setRenderer(h)

# Incendios extremos: un punto por evento; área del círculo proporcional a la potencia
ext_ = vec('extremos', 'Incendios extremos (FRP ≥ 500 MW)')
cats = []
for k in COL:
    s = punto(COL[k], 3.2, ancho=.25, alfa=.9)
    s.symbolLayer(0).setDataDefinedProperty(QgsSymbolLayer.PropertySize, QgsProperty.fromExpression('0.095 * sqrt("frp_mw")'))
    cats.append(QgsRendererCategory(k, s, ETQ[k]))
r = QgsCategorizedSymbolRenderer('zona', cats)
r.setOrderBy(QgsFeatureRequest.OrderBy([QgsFeatureRequest.OrderByClause('frp_mw', False)])); r.setOrderByEnabled(True)
ext_.setRenderer(r)
etiquetar(ext_, "if(\"frp_mw\" >= 1600, \"anio\" || ' · ' || round(\"frp_mw\") || ' MW', '')", 7.5)

anp = vec('anp', 'Áreas naturales protegidas (SERNANP)')
anp.renderer().setSymbol(relleno(color='60,200,120,45', outline_color='#5fe39a', outline_width='0.45'))
etiquetar(anp, 'if("area_km2" >= 1000, "nombre", \'\')', 7, '#d8ffe6', '#0e3b22', poligono=True)
anp.setLabelsEnabled(True)
car = vec('carreteras', 'Carreteras principales')
car.renderer().setSymbol(QgsLineSymbol.createSimple({'color': '#ffffff', 'width': '0.5'}))
dlin = vec('departamentos', 'Límites departamentales')
dlin.renderer().setSymbol(relleno(style='no', outline_color='255,255,255,170', outline_width='0.2'))

# Coropleta: focos por 100 km2 (una sola tonalidad, claro -> oscuro)
cor = vec('departamentos', 'Focos por cada 100 km², 2003-2025', '"departamento" <> \'Callao\'')
cortes = [(0, 5, '#fdebd8'), (5, 15, '#fbc99a'), (15, 30, '#f0934e'), (30, 60, '#c9541c'), (60, 115, '#7a2a08')]
cor.setRenderer(QgsGraduatedSymbolRenderer('focos_100km2', [QgsRendererRange(a, b,
    relleno(color=c, outline_color='#ffffff', outline_width='0.3'), f'{a} a {b}') for a, b, c in cortes]))
etiquetar(cor, "\"departamento\" || '\\n' || round(\"focos_100km2\")", 6.5, '#0b0b0b', '#ffffff', poligono=True)
puno = vec('departamentos', 'Departamento de Puno', '"departamento" = \'Puno\'')
puno.renderer().setSymbol(relleno(style='no', outline_color='#ffffff', outline_width='0.9'))
pai = vec('paises', 'Países vecinos')
pai.renderer().setSymbol(relleno(color='#ecebe6', outline_color='#c3c2b7', outline_width='0.2'))

raiz = P.layerTreeRoot()
grupos = [('Fuego', [(ext_, 0), (foc, 1), (foc2, 0), (calor, 0)]), ('Referencia', [(puno, 0), (anp, 0), (car, 0), (dlin, 1)]),
          ('Resumen por departamento', [(cor, 0), (pai, 0)]), ('Mapas base', [(sat, 1), (osm, 0)])]
for g, capas in grupos:
    n = raiz.addGroup(g)
    for l, visible in capas:
        P.addMapLayer(l, False); nodo = n.addLayer(l)
        nodo.setItemVisibilityChecked(bool(visible)); nodo.setExpanded(l is foc)
ts = P.timeSettings()
ts.setTemporalRange(QgsDateTimeRange(QDateTime(2003, 1, 1, 0, 0, 0), QDateTime(2025, 12, 31, 0, 0, 0)))
ts.setTimeStep(1); ts.setTimeStepUnit(Qgis.TemporalUnit.Months); ts.setFramesPerSecond(3)

def ext(x0, y0, x1, y1):
    return QgsCoordinateTransform(WGS, MERC, P).transformBoundingBox(QgsRectangle(x0, y0, x1, y1))
PERU = ext(-84, -19.6, -67.3, 1)
P.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(PERU, MERC))

# --- Composiciones (A4 horizontal: mapa a la izquierda, lectura a la derecha) ---
def texto(L, s, x, y, w, h, tam, color='#0b0b0b', negrita=False):
    i = QgsLayoutItemLabel(L); i.setText(s)
    f = QgsTextFormat(); f.setFont(QFont('Arial', 10, QFont.Bold if negrita else QFont.Normal)); f.setSize(tam); f.setColor(QColor(color))
    i.setTextFormat(f); L.addLayoutItem(i)
    i.attemptMove(QgsLayoutPoint(x, y)); i.attemptResize(QgsLayoutSize(w, h))
def mapa(archivo, titulo, lectura, capas, leyenda, extension, fuente, paso):
    L = QgsPrintLayout(P); L.initializeDefaults(); L.setName(titulo)
    m = QgsLayoutItemMap(L); L.addLayoutItem(m); m.setId('Mapa'); m.setCrs(MERC)
    m.attemptMove(QgsLayoutPoint(8, 8)); m.attemptResize(QgsLayoutSize(184, 194))
    m.setBackgroundColor(QColor('#dfe9f0')); m.setLayers(capas); m.setKeepLayerSet(True); m.setKeepLayerStyles(True)
    m.setFrameEnabled(True); m.zoomToExtent(extension)
    g = m.grid(); g.setEnabled(True); g.setCrs(WGS); g.setIntervalX(paso); g.setIntervalY(paso)
    g.setStyle(QgsLayoutItemMapGrid.FrameAnnotationsOnly); g.setAnnotationEnabled(True)
    g.setAnnotationFormat(QgsLayoutItemMapGrid.DegreeMinuteNoSuffix); g.setAnnotationPrecision(0)
    g.setAnnotationDisplay(QgsLayoutItemMapGrid.HideAll, QgsLayoutItemMapGrid.Right)   # el lado derecho queda libre para el texto
    af = QgsTextFormat(); af.setSize(6); af.setColor(QColor('#52514e')); g.setAnnotationTextFormat(af)
    texto(L, titulo, 201, 10, 90, 26, 16, negrita=True)
    texto(L, lectura, 201, 34, 88, 68, 10, '#33322f')
    lg = QgsLayoutItemLegend(L); L.addLayoutItem(lg); lg.setAutoUpdateModel(False)
    raizl = lg.model().rootGroup(); raizl.clear()
    for l in leyenda:
        nodo = raizl.addLayer(l)
        if l is foc2: nodo.setCustomProperty('legend/title-label', foc.name())
    for estilo, tam in [(QgsLegendStyle.Subgroup, 9), (QgsLegendStyle.SymbolLabel, 8.5)]:
        st = lg.style(estilo); tf = QgsTextFormat(); tf.setFont(QFont('Arial', 9, QFont.Bold if tam == 9 else QFont.Normal)); tf.setSize(tam); st.setTextFormat(tf); lg.setStyle(estilo, st)
    # Las carreteras y contornos son blancos: la leyenda lleva fondo gris para que se vean
    lg.setBackgroundEnabled(True); lg.setBackgroundColor(QColor('#c4c9c6')); lg.attemptMove(QgsLayoutPoint(201, 108)); lg.adjustBoxSize()
    sb = QgsLayoutItemScaleBar(L); sb.setStyle('Single Box'); sb.setLinkedMap(m); L.addLayoutItem(sb)
    sb.applyDefaultSize(Qgis.DistanceUnit.Kilometers); sb.setUnitsPerSegment(200 if paso > 1 else 50); sb.setNumberOfSegments(2); sb.setNumberOfSegmentsLeft(0)
    sf = QgsTextFormat(); sf.setSize(8); sb.setTextFormat(sf); sb.attemptMove(QgsLayoutPoint(201, 170))
    n = QgsLayoutItemPicture(L); n.setPicturePath(QgsApplication.svgPaths()[0] + 'arrows/NorthArrow_02.svg'); L.addLayoutItem(n)
    n.attemptMove(QgsLayoutPoint(274, 166)); n.attemptResize(QgsLayoutSize(14, 16))
    texto(L, fuente, 201, 187, 88, 16, 6.5, '#52514e')
    P.layoutManager().addLayout(L)
    o = QgsLayoutExporter.ImageExportSettings(); o.dpi = 200
    e = QgsLayoutExporter(L).exportToImage(str(RAIZ / 'mapas' / archivo), o)
    assert e == QgsLayoutExporter.Success, e
    print('exportado', archivo, 'escala 1:%d' % m.scale())

F = 'Fuentes: focos MODIS Colección 6.1, NASA FIRMS (vegetación, confianza ≥ 30 %); altitud Terrain Tiles; límites Natural Earth.'
S = ' Imagen: Esri World Imagery.'
mapa('1_focos_por_altitud.png', 'El fuego se concentra en el borde de la selva',
     'Cada punto es un foco de calor visto por satélite entre 2003 y 2025 (323 880 en total).\n\nHuánuco, San Martín, Pasco, Junín y Ucayali reúnen el 60 % de los focos en el 20 % del territorio. En la sierra (azul) son menos, pero siguen toda la cordillera.',
     [dlin, foc, sat], [foc], PERU, F + S, 4)
mapa('2_densidad_por_departamento.png', 'Huánuco y San Martín arden más por área',
     'Focos de calor por cada 100 km² en cada departamento, 2003-2025.\n\nUcayali tiene más focos en total (56 456), pero al dividir por el área pasa al quinto lugar. Loreto suma 27 246 y queda entre los menos densos. Callao se omite: no tiene focos.',
     [cor, pai], [cor], PERU, F.replace(' altitud Terrain Tiles;', ''), 4)
mapa('3_incendios_extremos.png', 'La mayoría de los incendios más intensos está en la sierra',
     '257 incendios con una potencia radiativa (FRP) de 500 MW o más. El área del círculo crece con la potencia; se rotulan algunos de los mayores.\n\nDe los 20 más intensos, 13 están sobre los 2500 m. En la selva hay más incendios extremos, pero también muchos más focos.',
     [ext_, dlin, sat], [ext_], PERU, F + S, 4)
mapa('4_carreteras_y_areas_protegidas.png', 'El fuego sigue a las carreteras y casi no entra en las áreas protegidas',
     '\nSelva central: Huánuco, Ucayali y Pasco.\n\nEn las tierras bajas del país, el 40 % de los focos está a 10 km o menos de una carretera principal; de un punto al azar se esperaría el 11 %. Solo el 1,3 % de los focos cae en áreas protegidas, que cubren el 14,5 % del territorio.',
     [anp, car, dlin, foc, sat], [foc, car, anp], ext(-77.0, -11.3, -73.4, -7.5), F + ' Áreas protegidas: SERNANP. Carreteras: Natural Earth.' + S, 1)
mapa('6_puno_focos_altoandinos.png', 'En Puno, tres de cada cuatro focos son altoandinos',
     'Zoom al departamento de Puno (contorno grueso), sede de la UNAP.\n\nDe sus 6507 focos, 5043 (78 %) están sobre los 2500 m. La temporada se adelanta: la mitad ocurre entre junio y agosto, frente al 40 % en el país. La Reserva Nacional del Titicaca acumula 182 focos.',
     [puno, dlin, foc2, sat], [foc2, puno], ext(-71.6, -17.6, -68.4, -12.9), F + S, 1)

QgsSettings().setValue('projects/anonymize_saved_projects', True, QgsSettings.Core)   # no guardar el usuario de Windows
assert P.write(str(RAIZ / 'GeoFuego_Peru.qgz'))
QgsSettings().remove('projects/anonymize_saved_projects', QgsSettings.Core); QgsSettings().remove('qgis/walForSqlite3'); QgsSettings().sync()   # no dejar el ajuste en el perfil
print('proyecto guardado')
sys.stdout.flush(); os._exit(0)
