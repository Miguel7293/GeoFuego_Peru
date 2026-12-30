"""Limpia los focos de calor MODIS (NASA FIRMS), los cruza con altitud, departamentos,
áreas naturales protegidas y carreteras, y genera datos/focos_peru.gpkg (base del proyecto de QGIS)."""
import sys
from pathlib import Path
import geopandas as gpd
import numpy as np
import pandas as pd
from osgeo import gdal

gdal.UseExceptions()
sys.stdout.reconfigure(encoding='utf-8')
RAIZ = Path(__file__).resolve().parents[1]
ORI, GPKG = RAIZ / 'datos/originales', RAIZ / 'datos/focos_peru.gpkg'
CONF_MIN = 30                  # FIRMS llama "baja" a la confianza menor que 30 %
FRP_EXTREMO = 500              # MW: focos extremos
UTM = 'EPSG:32718'             # metros, para distancias
ALBERS = 'ESRI:102033'         # áreas iguales de Sudamérica, para superficies
ORDEN = ['Tierras bajas', 'Laderas', 'Zona altoandina']
CORTES = [-1000, 500, 2500, 9000]

# --- 1. Focos: limpieza ----------------------------------------------------
d = pd.read_csv(ORI / 'focos_modis_peru_2003_2025.csv.gz')
n0 = len(d)
d = d.drop_duplicates()
print(f'Registros: {n0} | duplicados: {n0 - len(d)}')
print('Por tipo (0 vegetación, 1 volcán, 2 fuente fija, 3 mar):', d.type.value_counts().to_dict())
d = d[d.type == 0]
print('Tipo 0:', len(d), '| confianza baja descartada:', (d.confidence < CONF_MIN).sum())
d = d[d.confidence >= CONF_MIN].reset_index(drop=True)
print('Focos válidos:', len(d))
d['fecha_utc'] = pd.to_datetime(d.acq_date, format='%Y-%m-%d')
d['anio'], d['mes'] = d.fecha_utc.dt.year, d.fecha_utc.dt.month
f = gpd.GeoDataFrame({'fecha_utc': d.fecha_utc, 'anio': d.anio, 'mes': d.mes,
                      'confianza': d.confidence, 'frp_mw': d.frp},
                     geometry=gpd.points_from_xy(d.longitude, d.latitude), crs=4326)

# --- 2. Altitud (modelo de elevación en Web Mercator) ----------------------
dem = gdal.Open(str(ORI / 'altitud_terrain_tiles_z8.tif'))
Z, gt = dem.ReadAsArray(), dem.GetGeoTransform()
def altitud(puntos):
    p = puntos.to_crs(3857)
    return Z[((p.y - gt[3]) / gt[5]).astype(int), ((p.x - gt[0]) / gt[1]).astype(int)].astype(int)
f['altitud_m'] = altitud(f.geometry)
f['zona'] = pd.cut(f.altitud_m, CORTES, labels=ORDEN).astype(str)

# --- 3. Departamentos (Lima Metropolitana se une a Lima) -------------------
dep = gpd.read_file(ORI / 'departamentos_ne.geojson')
dep = dep[dep.adm0_a3 == 'PER'][['name', 'geometry']].rename(columns={'name': 'departamento'})
dep['departamento'] = dep.departamento.replace({'Lima Province': 'Lima'})
dep = dep.dissolve('departamento').reset_index()
assert len(dep) == 25, len(dep)
f = gpd.sjoin(f, dep, how='left', predicate='within').drop(columns='index_right')
f = f[~f.index.duplicated()]
assert f.departamento.notna().all()          # todos los focos caen dentro de un departamento

# --- 4. Áreas naturales protegidas (ANP) -----------------------------------
anp = gpd.read_file(ORI / 'anp_sernanp.geojson')[['anp_nomb', 'anp_cate', 'geometry']]
anp.columns = ['nombre', 'categoria', 'geometry']
anp['geometry'] = anp.buffer(0)
anp = anp.dissolve(['categoria', 'nombre']).reset_index()
peru = dep.geometry.union_all()
anp['geometry'] = anp.intersection(peru).buffer(0)      # solo la parte terrestre
anp = anp[~anp.is_empty].reset_index(drop=True)
anp['area_km2'] = (anp.to_crs(ALBERS).area / 1e6).round(1)
anp = anp[anp.area_km2 >= 1].reset_index(drop=True)
j = gpd.sjoin(f[['geometry']], anp[['nombre', 'geometry']], predicate='within')
f['anp'] = j[~j.index.duplicated()].nombre
g = f.groupby('anp')
anp['focos'] = anp.nombre.map(g.size()).fillna(0).astype(int)
anp['focos_100km2'] = (anp.focos / anp.area_km2 * 100).round(1)
anp['nombre'] = anp.nombre.str.replace('^(de la|del|de|los) ', '', regex=True)
f['anp'] = f.anp.str.replace('^(de la|del|de|los) ', '', regex=True)         # vacío = fuera de ANP

# --- 5. Carreteras principales y distancia de cada foco ---------------------
car = gpd.read_file(ORI / 'carreteras_ne.geojson')
car = car[~car.type.str.contains('Ferry', na=False)]
red = car.to_crs(UTM).geometry.union_all()
def dist_km(puntos):
    lineas = gpd.GeoDataFrame(geometry=gpd.GeoSeries([red], crs=UTM).explode(ignore_index=True))
    r = gpd.sjoin_nearest(gpd.GeoDataFrame(geometry=puntos.to_crs(UTM)), lineas, distance_col='d')
    return (r[~r.index.duplicated()].d / 1000).round(1)
f['dist_carretera_km'] = dist_km(f.geometry)
car = car.clip(peru.buffer(.05))[['type', 'name', 'geometry']].rename(columns={'type': 'tipo', 'name': 'ruta'})
car = car[car.geom_type.str.contains('Line')]

# --- 6. Incendios extremos: un punto por evento -----------------------------
# Varios píxeles vecinos ven el mismo incendio: se conserva el de mayor FRP a menos de 15 km y 7 días.
x = f[f.frp_mw >= FRP_EXTREMO].sort_values('frp_mw', ascending=False)
xy = x.to_crs(UTM).geometry
queda = []
for i in x.index:
    if not any(xy[i].distance(xy[k]) < 15000 and abs((x.fecha_utc[i] - x.fecha_utc[k]).days) <= 7 for k in queda):
        queda.append(i)
ext = x.loc[queda].copy()

# --- 7. Resumen por departamento ---------------------------------------------
g = f.groupby('departamento')
dep['area_km2'] = (dep.to_crs(ALBERS).area / 1e6).round(0)
dep['focos'] = dep.departamento.map(g.size()).fillna(0).astype(int)
dep['focos_100km2'] = (dep.focos / dep.area_km2 * 100).round(1)
dep['frp_mediana_mw'] = dep.departamento.map(g.frp_mw.median())
dep['pct_ago_oct'] = dep.departamento.map(g.mes.apply(lambda m: m.between(8, 10).mean() * 100)).round(1)

pais = gpd.read_file(ORI / 'paises_ne.geojson')
pais = pais[pais.CONTINENT == 'South America'][['NAME_ES', 'geometry']].rename(columns={'NAME_ES': 'pais'})

GPKG.unlink(missing_ok=True)
for nombre, capa in [('focos', f), ('extremos', ext), ('departamentos', dep), ('anp', anp), ('carreteras', car), ('paises', pais)]:
    if 'fecha_utc' in capa: capa = capa.assign(fecha_utc=capa.fecha_utc.dt.date)
    capa.to_file(GPKG, layer=nombre, driver='GPKG')
    print('capa', nombre, len(capa))

# --- 8. Cifras para el informe ------------------------------------------------
pd.set_option('display.width', 220); pd.set_option('display.max_columns', 30)
rng = np.random.default_rng(42)                       # puntos al azar en el Perú: línea base para comparar
b = dep.total_bounds
r = gpd.GeoSeries(gpd.points_from_xy(rng.uniform(b[0], b[2], 90000), np.degrees(np.arcsin(rng.uniform(*np.sin(np.radians([b[1], b[3]])), 90000)))), crs=4326)
r = gpd.sjoin(gpd.GeoDataFrame(geometry=r), dep[['departamento', 'geometry']], predicate='within')[['geometry', 'departamento']]
r = r[~r.index.duplicated()]
r['zona'] = pd.cut(altitud(r.geometry), CORTES, labels=ORDEN).astype(str)
r['dist'] = dist_km(r.geometry)
r['en_anp'] = r.index.isin(gpd.sjoin(r[['geometry']], anp[['geometry']], predicate='within').index)
f['en_anp'] = f.anp.notna()
z = f.groupby('zona')
print('\nZonas:\n', pd.DataFrame({'focos': z.size(), 'pct': z.size() / len(f) * 100, 'pct_area': r.zona.value_counts(normalize=True) * 100,
      'frp_mediana': z.frp_mw.median(), 'frp_p99': z.frp_mw.quantile(.99), 'n500': z.frp_mw.apply(lambda v: (v >= 500).sum()),
      'por_mil_500': z.frp_mw.apply(lambda v: (v >= 500).mean() * 1000)}).loc[ORDEN].round(2))
print('Spearman altitud-FRP:', round(f[['altitud_m', 'frp_mw']].corr('spearman').iloc[0, 1], 3))
print('\nMes % por zona:\n', (pd.crosstab(f.mes, f.zona, normalize='columns') * 100)[ORDEN].round(1))
print('Ago-oct %:', round(f.mes.between(8, 10).mean() * 100, 1), '| ago-sep %:', round(f.mes.between(8, 9).mean() * 100, 1))
print('\nPor año:', f.anio.value_counts().sort_index().to_dict())
print('\nPor año y zona:\n', pd.crosstab(f.anio, f.zona)[ORDEN].T.to_string())
print('\nDepartamentos:\n', dep.drop(columns='geometry').sort_values('focos_100km2', ascending=False).to_string(index=False))
print('\nExtremos (eventos):', len(ext), ext.zona.value_counts().to_dict(), '| píxeles', len(x))
print(ext.head(30)[['fecha_utc', 'frp_mw', 'altitud_m', 'zona', 'departamento', 'anp']].assign(y=ext.geometry.y, x=ext.geometry.x).to_string(index=False))
print('Extremos por departamento:', ext.departamento.value_counts().to_dict())
print('\nANP: % focos dentro', round(f.en_anp.mean() * 100, 2), '| % área', round(r.en_anp.mean() * 100, 2), 'n', f.en_anp.sum(), 'capas', len(anp), 'suma km2', anp.area_km2.sum())
print(' por zona focos', (f.groupby('zona').en_anp.mean() * 100).round(2).to_dict(), 'área', (r.groupby('zona').en_anp.mean() * 100).round(2).to_dict())
print(anp.drop(columns='geometry').sort_values('focos', ascending=False).head(12).to_string(index=False))
print(anp[anp.area_km2 > 50].drop(columns='geometry').sort_values('focos_100km2', ascending=False).head(10).to_string(index=False))
for k in ORDEN + ['Todo']:
    a, c = (f, r) if k == 'Todo' else (f[f.zona == k], r[r.zona == k])
    print(f'Carreteras {k}: focos a <=10 km {(a.dist_carretera_km <= 10).mean():.1%}, azar {(c.dist <= 10).mean():.1%}; <=25: {(a.dist_carretera_km <= 25).mean():.1%} / {(c.dist <= 25).mean():.1%}; mediana {a.dist_carretera_km.median()} / {c.dist.median()}')
p = f[f.departamento == 'Puno']
top = ext.head(20)
print('20 más intensos por zona:', top.zona.value_counts().to_dict())
cinco = dep.sort_values('focos_100km2', ascending=False).head(5)
print('5 primeros dep.: % focos', round(cinco.focos.sum() / len(f) * 100, 1), '% área', round(cinco.area_km2.sum() / dep.area_km2.sum() * 100, 1))
cn = f[f.departamento.isin(['Tumbes', 'Piura', 'Lambayeque', 'La Libertad']) & (f.altitud_m < 500)]
print('Costa norte <500 m:', len(cn), (cn.mes.value_counts(normalize=True).sort_index() * 100).round(1).to_dict())
print('Focos de 2003-2025 por mes:', f.mes.value_counts().sort_index().to_dict())
print('\nPuno:', len(p), 'zonas', p.zona.value_counts().to_dict(), 'mes', p.mes.value_counts().sort_index().to_dict(), 'año', p.anio.value_counts().sort_index().to_dict())
print(' FRP mediana', p.groupby('zona').frp_mw.median().to_dict(), 'máx', p.nlargest(3, 'frp_mw')[['fecha_utc', 'frp_mw', 'altitud_m']].to_string(), 'ANP', p.anp.notna().sum(), p.anp.value_counts().head(5).to_dict())
print(' mes por zona\n', pd.crosstab(p.mes, p.zona).T.to_string())
