"""Calendario del fuego: reparto mensual de los focos por zona altitudinal y total por año."""
import sys
from pathlib import Path
import geopandas as gpd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.stdout.reconfigure(encoding='utf-8')
RAIZ = Path(__file__).resolve().parents[1]
f = gpd.read_file(RAIZ / 'datos/focos_peru.gpkg', layer='focos', ignore_geometry=True)
ZONAS = [('Tierras bajas', 'hasta 500 m', '#eda100'), ('Laderas', '500 a 2500 m', '#e34948'), ('Zona altoandina', 'más de 2500 m', '#2a78d6')]
MESES = list('EFMAMJJASOND')
miles = lambda v: f'{v:,}'.replace(',', ' ')
plt.rcParams.update({'font.family': 'Arial', 'font.size': 10, 'text.color': '#0b0b0b', 'axes.edgecolor': '#c3c2b7',
                     'xtick.color': '#52514e', 'ytick.color': '#52514e', 'axes.labelcolor': '#52514e'})
fig = plt.figure(figsize=(11, 8), facecolor='#fcfcfb')
gs = fig.add_gridspec(2, 3, height_ratios=[1.15, 1], hspace=.42, wspace=.1, left=.065, right=.985, top=.85, bottom=.09)

def limpiar(ax):
    ax.set_facecolor('#fcfcfb'); ax.grid(axis='y', color='#e1e0d9', lw=.6); ax.set_axisbelow(True); ax.tick_params(length=0)
    for l in ('top', 'right', 'left'): ax.spines[l].set_visible(False)
eje = None
for i, (z, rango, c) in enumerate(ZONAS):
    ax = fig.add_subplot(gs[0, i], sharey=eje); eje = eje or ax; limpiar(ax)
    q = f[f.zona == z]; p = q.mes.value_counts(normalize=True).reindex(range(1, 13), fill_value=0) * 100
    ax.bar(range(12), p, color=c, width=.78); ax.set_xticks(range(12), MESES)
    k = int(p.values.argmax()); ax.text(k, p.max() + .8, f'{p.max():.0f} %', ha='center', fontsize=10, weight='bold')
    ax.set_title(f'{z} ({rango})\n', loc='left', fontsize=11, weight='bold')
    ax.text(0, 1.03, f'{miles(len(q))} focos', transform=ax.transAxes, fontsize=9, color='#52514e')
    if i: ax.tick_params(labelleft=False)
    else: ax.set_ylabel('% de los focos de la zona')
    print(z, 'jun-ago', round(p.loc[6:8].sum(), 1), 'ago-oct', round(p.loc[8:10].sum(), 1), 'nov', round(p[11], 1))
eje.set_ylim(0, 46)
ax = fig.add_subplot(gs[1, :]); limpiar(ax)
a = f.anio.value_counts().sort_index(); med = a.median()
ax.bar(a.index, a, color='#8fa89b', width=.78); ax.axhline(med, color='#0b0b0b', lw=1, ls='--')
for y in (2005, 2010, 2016, 2024, 2025): ax.text(y, a[y] + 300, miles(a[y]), ha='center', fontsize=9, weight='bold')
ax.set_xticks(range(2003, 2026)); ax.set_xticklabels([str(y)[2:] if y % 5 else str(y) for y in range(2003, 2026)])
ax.set_xlim(2002.4, 2025.6); ax.set_ylim(0, 23500); ax.yaxis.set_major_formatter(lambda v, _: miles(int(v)))
ax.set_title(f'Focos por año, todo el Perú (línea: mediana, {miles(int(med))})', loc='left', fontsize=11, weight='bold'); ax.set_ylabel('Focos')
fig.suptitle('El fuego llega antes a la sierra que a la selva baja', x=.012, y=.975, ha='left', fontsize=14, weight='bold')
fig.text(.012, .015, 'Focos MODIS de vegetación con confianza ≥ 30 %, 2003-2025. Fuente: NASA FIRMS, Colección 6.1.', fontsize=8, color='#52514e')
fig.savefig(RAIZ / 'mapas/5_calendario_del_fuego.png', dpi=170)
print('mediana anual', med, a.to_dict())
