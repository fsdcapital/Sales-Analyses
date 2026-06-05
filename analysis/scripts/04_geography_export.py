"""
Geography & Export Analysis — Granja Faria
Produces: geo_by_uf_yoy.csv, geo_by_region_yoy.csv, geo_top_cities_yoy.csv,
          geo_export_by_country_yoy.csv, geo_map_points.csv, geo_branches.csv
And insight file: analysis/insights/04_geography_export.md
"""
import sys, os
sys.path.insert(0, 'analysis')
import lib
import pandas as pd
import numpy as np

# ── Load & prep ────────────────────────────────────────────────────────────────
df = lib.prep(lib.load())

lfl = lib.lfl_mask(df)
d = df[lfl].copy()   # Jan–May both years

OUT_AGG = 'analysis/aggregates'
OUT_INS = 'analysis/insights'
os.makedirs(OUT_AGG, exist_ok=True)
os.makedirs(OUT_INS, exist_ok=True)

# ── Helpers ────────────────────────────────────────────────────────────────────
def yoy_pivot(grp, col='net_rev'):
    """Pivot group by ano, compute yoy % change."""
    p = grp.unstack('ano')[col].rename(columns={2025:'rev_2025', 2026:'rev_2026'})
    p['yoy_pct'] = (p['rev_2026'] - p['rev_2025']) / p['rev_2025'].abs() * 100
    return p.reset_index()

def agg_yoy(frame, keys, col='net_rev'):
    g = frame.groupby(keys + ['ano'])[col].sum().reset_index()
    p = g.pivot_table(index=keys, columns='ano', values=col).reset_index()
    p.columns = keys + ['rev_2025', 'rev_2026']
    p['yoy_pct'] = (p['rev_2026'] - p['rev_2025']) / p['rev_2025'].abs() * 100
    p['rev_2025_M'] = p['rev_2025'] / 1e6
    p['rev_2026_M'] = p['rev_2026'] / 1e6
    return p

# ═══════════════════════════════════════════════════════════════════════════════
# 0. HEADLINE CHECK — total & domestic/export split
# ═══════════════════════════════════════════════════════════════════════════════
total_lfl = d['net_rev'].sum()
total_25   = d[d.ano==2025]['net_rev'].sum()
total_26   = d[d.ano==2026]['net_rev'].sum()
print(f"LFL net_rev 2025: R${total_25/1e6:.1f}M  2026: R${total_26/1e6:.1f}M  YoY: {(total_26-total_25)/total_25*100:.1f}%")

# Domestic = Estado != 'EX' (and Pais==Brasil, but EX is the reliable flag)
dom   = d[d['Estado'] != 'EX']
exp_  = d[d['Estado'] == 'EX']
print(f"Domestic LFL 2025: R${dom[dom.ano==2025]['net_rev'].sum()/1e6:.1f}M  2026: R${dom[dom.ano==2026]['net_rev'].sum()/1e6:.1f}M")
print(f"Export   LFL 2025: R${exp_[exp_.ano==2025]['net_rev'].sum()/1e6:.1f}M  2026: R${exp_[exp_.ano==2026]['net_rev'].sum()/1e6:.1f}M")

# ═══════════════════════════════════════════════════════════════════════════════
# 1. URUGUAY / Uruave INVESTIGATION
# ═══════════════════════════════════════════════════════════════════════════════
print("\n── Uruguay Investigation ──")
uru_full = df[df['Pais'] == 'Uruguay'].copy()
print(f"Uruguay rows (all years): {len(uru_full)}")
print(f"Uruguay net_rev sum: R${uru_full['net_rev'].sum():,.0f}")
print(f"Valor_Liquido null: {uru_full['Valor_Liquido'].isna().sum()}")
print(f"Valor_Liquido zero: {(uru_full['Valor_Liquido']==0).sum()}")
print(f"Valor_Bruto null: {uru_full['Valor_Bruto'].isna().sum()}")
print(f"Valor_Bruto sum: R${uru_full['Valor_Bruto'].sum():,.0f}")
print(f"Valor_Bruto_Total null: {uru_full['Valor_Bruto_Total'].isna().sum()}")
print(f"Valor_Bruto_Total sum: R${uru_full['Valor_Bruto_Total'].sum():,.0f}")

# Check Preco_UN * Qtd_Faturada
uru_full['price_x_qty'] = uru_full['Preco_UN'] * uru_full['Qtd_Faturada']
print(f"Preco_UN*Qtd_Faturada sum: R${uru_full['price_x_qty'].sum():,.0f}")
print(f"Valor_Desconto sum: R${uru_full['Valor_Desconto'].sum():,.0f}")
print("\nUruguay sample value fields (first 5 non-zero Valor_Bruto rows):")
sample = uru_full[uru_full['Valor_Bruto']>0][['Valor_Liquido','Valor_Bruto','Valor_Bruto_Total',
                                               'Preco_UN','Qtd_Faturada','price_x_qty',
                                               'Valor_Desconto','Tipo_NF','Empresa','Competencia']].head(10)
print(sample.to_string())
print("\nUruguay Empresa breakdown:")
print(uru_full.groupby('Empresa')['net_rev'].agg(['sum','count']))
print("\nUruguay Tipo_NF breakdown:")
print(uru_full.groupby('Tipo_NF')[['net_rev','Valor_Bruto','Valor_Bruto_Total']].sum())

# LFL Uruguay
uru_lfl = d[d['Pais'] == 'Uruguay'].copy()
print(f"\nUruguay LFL rows: {len(uru_lfl)}")
print(f"Uruguay LFL Valor_Bruto_Total: R${uru_lfl['Valor_Bruto_Total'].sum():,.0f}")
print(f"Uruguay LFL Valor_Bruto:       R${uru_lfl['Valor_Bruto'].sum():,.0f}")
uru_lfl['price_x_qty'] = uru_lfl['Preco_UN'] * uru_lfl['Qtd_Faturada']
print(f"Uruguay LFL PriceXQty:          R${uru_lfl['price_x_qty'].sum():,.0f}")

# Best estimate for Uruguay: use Valor_Bruto_Total (if non-null/non-zero) else Valor_Bruto
print("\nUruguay: is Valor_Bruto_Total the right proxy?")
print(uru_lfl[['Valor_Liquido','Valor_Bruto','Valor_Bruto_Total']].describe())

# Check other zero-netrev countries/companies
print("\n── Other Pais with net_rev ≈ 0 ──")
pais_summary = df.groupby('Pais').agg(
    rows=('net_rev','count'),
    net_rev=('net_rev','sum'),
    vb=('Valor_Bruto','sum'),
    vbt=('Valor_Bruto_Total','sum')
).sort_values('rows', ascending=False)
print(pais_summary[pais_summary['net_rev'].abs() < 1e4])

# ═══════════════════════════════════════════════════════════════════════════════
# 2. BY REGION (Regiao) — LFL
# ═══════════════════════════════════════════════════════════════════════════════
reg = agg_yoy(d[d['Estado']!='EX'], ['Regiao'])
reg = reg.sort_values('rev_2026', ascending=False)
reg.to_csv(f'{OUT_AGG}/geo_by_region_yoy.csv', index=False, float_format='%.2f')
print("\n── By Region ──")
print(reg[['Regiao','rev_2025_M','rev_2026_M','yoy_pct']].to_string())

# ═══════════════════════════════════════════════════════════════════════════════
# 3. BY UF (Estado) — LFL — domestic only
# ═══════════════════════════════════════════════════════════════════════════════
uf = agg_yoy(d[d['Estado']!='EX'], ['Estado','Regiao'])
uf = uf.sort_values('rev_2026', ascending=False)
# share of total domestic 2026
dom_2026 = uf['rev_2026'].sum()
uf['share_2026_pct'] = uf['rev_2026'] / dom_2026 * 100
uf.to_csv(f'{OUT_AGG}/geo_by_uf_yoy.csv', index=False, float_format='%.2f')
print("\n── Top 15 UFs by 2026 rev ──")
print(uf[['Estado','Regiao','rev_2025_M','rev_2026_M','yoy_pct','share_2026_pct']].head(15).to_string())

# ═══════════════════════════════════════════════════════════════════════════════
# 4. TOP 20 CITIES — LFL domestic
# ═══════════════════════════════════════════════════════════════════════════════
cities = agg_yoy(d[d['Estado']!='EX'], ['Cidade','Estado','Regiao'])
cities = cities.sort_values('rev_2026', ascending=False).head(20)
cities['share_2026_pct'] = cities['rev_2026'] / dom_2026 * 100
cities.to_csv(f'{OUT_AGG}/geo_top_cities_yoy.csv', index=False, float_format='%.2f')
print("\n── Top 20 Cities ──")
print(cities[['Cidade','Estado','rev_2025_M','rev_2026_M','yoy_pct']].to_string())

# ═══════════════════════════════════════════════════════════════════════════════
# 5. EXPORT — by country, YoY, monthly trend
# ═══════════════════════════════════════════════════════════════════════════════
exp_d = d[d['Estado']=='EX'].copy()

# Uruguay fix: Valor_Liquido is zero but Valor_Bruto_Total may carry value
# Assess which field is best proxy for Uruguay
print("\n── Export rows by Pais (LFL) ──")
exp_pais_raw = exp_d.groupby('Pais').agg(
    rows=('net_rev','count'),
    net_rev=('net_rev','sum'),
    vb=('Valor_Bruto','sum'),
    vbt=('Valor_Bruto_Total','sum')
).sort_values('net_rev', ascending=False)
print(exp_pais_raw)

# Build export country table
# For Uruguay: use Valor_Bruto_Total as best proxy (same as Valor_Bruto appears non-zero)
# Determine best proxy: if vbt > vb use vbt, else vb
# We'll produce two versions: one with net_rev only, one with estimated Uruguay
exp_country = exp_d.groupby(['Pais','ano']).agg(
    net_rev=('net_rev','sum'),
    vbt=('Valor_Bruto_Total','sum'),
    vb=('Valor_Bruto','sum'),
    rows=('net_rev','count')
).reset_index()

# For non-Uruguay countries, net_rev is the right field
# For Uruguay, VBT is best proxy
exp_country['rev_best'] = np.where(
    exp_country['Pais']=='Uruguay',
    exp_country['vbt'],
    exp_country['net_rev']
)

exp_cty_pivot = exp_country.pivot_table(
    index='Pais', columns='ano',
    values=['net_rev','rev_best','vbt','rows']
).reset_index()
exp_cty_pivot.columns = ['_'.join(str(c) for c in col).strip('_') for col in exp_cty_pivot.columns]

# Rename for clarity
exp_cty_pivot = exp_cty_pivot.rename(columns={
    'net_rev_2025':'net_rev_2025','net_rev_2026':'net_rev_2026',
    'rev_best_2025':'est_rev_2025','rev_best_2026':'est_rev_2026',
    'vbt_2025':'vbt_2025','vbt_2026':'vbt_2026',
    'rows_2025':'rows_2025','rows_2026':'rows_2026'
})

cols_present = exp_cty_pivot.columns.tolist()
print(f"Export pivot cols: {cols_present}")

# Compute YoY on estimated revenue
for c in ['est_rev_2025','est_rev_2026']:
    if c not in exp_cty_pivot.columns:
        exp_cty_pivot[c] = np.nan

exp_cty_pivot['est_yoy_pct'] = (
    (exp_cty_pivot['est_rev_2026'] - exp_cty_pivot['est_rev_2025'])
    / exp_cty_pivot['est_rev_2025'].abs() * 100
)
exp_cty_pivot['est_rev_2025_M'] = exp_cty_pivot['est_rev_2025'] / 1e6
exp_cty_pivot['est_rev_2026_M'] = exp_cty_pivot['est_rev_2026'] / 1e6
exp_cty_pivot = exp_cty_pivot.sort_values('est_rev_2026', ascending=False)
exp_cty_pivot.to_csv(f'{OUT_AGG}/geo_export_by_country_yoy.csv', index=False, float_format='%.2f')
print("\n── Export by Country ──")
print(exp_cty_pivot[['Pais','est_rev_2025_M','est_rev_2026_M','est_yoy_pct']].to_string())

# Export share of total (using estimated Uruguay)
exp_25_est = exp_cty_pivot['est_rev_2025'].sum()
exp_26_est = exp_cty_pivot['est_rev_2026'].sum()
print(f"\nExport est total 2025: R${exp_25_est/1e6:.1f}M  2026: R${exp_26_est/1e6:.1f}M")
print(f"Export share 2025: {exp_25_est/total_25*100:.1f}%  2026: {exp_26_est/total_26*100:.1f}%")

# Monthly export trend
exp_monthly = exp_d.groupby(['ym','ano','mes']).agg(
    net_rev=('net_rev','sum'),
    vbt=('Valor_Bruto_Total','sum')
).reset_index().sort_values('ym')
print("\n── Export monthly trend ──")
print(exp_monthly.to_string())

# ═══════════════════════════════════════════════════════════════════════════════
# 6. MAP POINTS — customer lat/lon bubble map (BR only, ~0.5° grid)
# ═══════════════════════════════════════════════════════════════════════════════
dom_lfl = d[(d['Estado']!='EX') & d['latitude'].notna() & d['longitude'].notna()].copy()
# Filter to plausible BR coordinates
dom_lfl = dom_lfl[
    (dom_lfl['latitude'].between(-35, 5)) &
    (dom_lfl['longitude'].between(-75, -30))
]
print(f"\nValid BR coord rows: {len(dom_lfl)}")

# Round to 0.5° grid
dom_lfl['lat_grid'] = (dom_lfl['latitude'] / 0.5).round() * 0.5
dom_lfl['lon_grid'] = (dom_lfl['longitude'] / 0.5).round() * 0.5

map_pts = dom_lfl.groupby(['lat_grid','lon_grid','Estado','Regiao']).agg(
    net_rev=('net_rev','sum'),
    rows=('net_rev','count')
).reset_index()
map_pts = map_pts[map_pts['net_rev'] > 0].sort_values('net_rev', ascending=False)
map_pts.columns = ['lat','lon','Estado','Regiao','net_rev','rows']
map_pts['net_rev_M'] = map_pts['net_rev'] / 1e6
map_pts.to_csv(f'{OUT_AGG}/geo_map_points.csv', index=False, float_format='%.4f')
print(f"Map grid points: {len(map_pts)}")
print(map_pts.head(15).to_string())

# ═══════════════════════════════════════════════════════════════════════════════
# 7. BRANCH LOCATIONS
# ═══════════════════════════════════════════════════════════════════════════════
branches = d[d['latitudeFilial'].notna() & d['longitudeFilial'].notna()].copy()
branches = branches[
    (branches['latitudeFilial'].between(-35, 5)) &
    (branches['longitudeFilial'].between(-75, -30))
]
branch_agg = branches.groupby(['Empresa','Filial','latitudeFilial','longitudeFilial']).agg(
    net_rev=('net_rev','sum'),
    rows=('net_rev','count')
).reset_index().sort_values('net_rev', ascending=False)
branch_agg.columns = ['Empresa','Filial','lat','lon','net_rev','rows']
branch_agg['net_rev_M'] = branch_agg['net_rev'] / 1e6
branch_agg.to_csv(f'{OUT_AGG}/geo_branches.csv', index=False, float_format='%.4f')
print(f"\nBranch locations: {len(branch_agg)}")
print(branch_agg[['Empresa','Filial','lat','lon','net_rev_M']].head(20).to_string())

# ═══════════════════════════════════════════════════════════════════════════════
# 8. CONCENTRATION — top UFs cumulative share
# ═══════════════════════════════════════════════════════════════════════════════
uf_sorted = uf.sort_values('rev_2026', ascending=False).copy()
uf_sorted['cum_share'] = uf_sorted['rev_2026'].cumsum() / uf_sorted['rev_2026'].sum() * 100
top5_share = uf_sorted.head(5)['share_2026_pct'].sum()
top3_share = uf_sorted.head(3)['share_2026_pct'].sum()
print(f"\nTop 3 UFs = {top3_share:.1f}% of domestic 2026 net rev")
print(f"Top 5 UFs = {top5_share:.1f}% of domestic 2026 net rev")

# ═══════════════════════════════════════════════════════════════════════════════
# 9. Export — with & without intercompany
# ═══════════════════════════════════════════════════════════════════════════════
interco = d[d['Ramo']=='INTERCOMPANY']
print(f"\nIntercompany LFL 2025: R${interco[interco.ano==2025]['net_rev'].sum()/1e6:.1f}M  "
      f"2026: R${interco[interco.ano==2026]['net_rev'].sum()/1e6:.1f}M")

# Total ex-intercompany
d_ext = d[d['Ramo']!='INTERCOMPANY']
ext_25 = d_ext[d_ext.ano==2025]['net_rev'].sum()
ext_26 = d_ext[d_ext.ano==2026]['net_rev'].sum()
print(f"External-only LFL 2025: R${ext_25/1e6:.1f}M  2026: R${ext_26/1e6:.1f}M  YoY: {(ext_26-ext_25)/ext_25*100:.1f}%")

# Export as % of external total
exp_25_net = exp_d[exp_d.ano==2025]['net_rev'].sum()
exp_26_net = exp_d[exp_d.ano==2026]['net_rev'].sum()
print(f"Export net_rev (EX state) LFL 2025: R${exp_25_net/1e6:.1f}M  2026: R${exp_26_net/1e6:.1f}M")

# ═══════════════════════════════════════════════════════════════════════════════
# Collect all numbers for MD
# ═══════════════════════════════════════════════════════════════════════════════
# Region summary
print("\n\n===== FINAL SUMMARY FOR MD =====")
print(f"Total LFL 2025: R${total_25/1e6:.1f}M  2026: R${total_26/1e6:.1f}M  YoY: {(total_26-total_25)/total_25*100:.1f}%")
print("\nBy Region:")
print(reg[['Regiao','rev_2025_M','rev_2026_M','yoy_pct']].to_string())
print("\nTop 10 UFs:")
print(uf[['Estado','Regiao','rev_2025_M','rev_2026_M','yoy_pct','share_2026_pct']].head(10).to_string())
print("\nTop 10 Cities:")
print(cities[['Cidade','Estado','rev_2025_M','rev_2026_M','yoy_pct']].head(10).to_string())
print("\nExport by Country:")
print(exp_cty_pivot[['Pais','est_rev_2025_M','est_rev_2026_M','est_yoy_pct']].to_string())
