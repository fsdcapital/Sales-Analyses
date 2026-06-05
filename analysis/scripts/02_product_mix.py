"""
02_product_mix.py — Product & Portfolio Mix Analysis for Granja Faria
Produces:
  analysis/aggregates/prod_by_family_yoy.csv
  analysis/aggregates/prod_by_size_yoy.csv
  analysis/aggregates/prod_by_brand_yoy.csv
  analysis/aggregates/prod_segment_yoy.csv
  analysis/aggregates/prod_top_products.csv
  analysis/insights/02_product_mix.md
"""
import sys, os
sys.path.insert(0, 'analysis')
import lib
import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings('ignore')

# ── 0. Load data ──────────────────────────────────────────────────────────────
print("Loading data...")
cols_needed = [
    'Competencia','Situacao','Tipo_NF','Valor_Liquido',
    'Produto','Cod_Produto','Familia','Cod_Familia',
    'Nome_Marca','Agrupamento','COR','Embalagem',
    'CX360_IND','Ramo','Empresa','Pais'
]
df_raw = lib.load(cols=cols_needed)
df = lib.prep(df_raw)
print(f"Total rows after prep: {len(df):,}")

# ── 1. Apply LFL mask + exclude intercompany + clip Uruguay (net_rev≈0) ───────
lfl = lib.lfl_mask(df)
df_lfl = df[lfl].copy()
print(f"LFL rows (Jan-May both years): {len(df_lfl):,}")

# Exclude intercompany for consolidated external revenue
df_ext = df_lfl[df_lfl['Ramo'] != 'INTERCOMPANY'].copy()
print(f"After excluding INTERCOMPANY: {len(df_ext):,}")

# ── 2. Outlier handling for CX360_IND ────────────────────────────────────────
# Inspect distribution
q999 = df_ext['CX360_IND'].quantile(0.999)
q001 = df_ext['CX360_IND'].quantile(0.001)
print(f"CX360_IND range: {df_ext['CX360_IND'].min():.1f} .. {df_ext['CX360_IND'].max():.1f}")
print(f"99.9th pctile: {q999:.1f}, 0.1st pctile: {q001:.1f}")

# Winsorize CX360_IND at 1st/99th percentile per year (only for volume aggregation)
p01 = df_ext['CX360_IND'].quantile(0.01)
p99 = df_ext['CX360_IND'].quantile(0.99)
df_ext['cx_win'] = df_ext['CX360_IND'].clip(lower=p01, upper=p99)
print(f"Winsorized CX360_IND at [{p01:.2f}, {p99:.2f}]")

# ── 3. Segment classification ─────────────────────────────────────────────────
# Based on Agrupamento, Familia, Produto keywords
def classify_segment(row):
    agrup = str(row.get('Agrupamento', '') or '').upper()
    familia = str(row.get('Familia', '') or '').upper()
    produto = str(row.get('Produto', '') or '').upper()
    combined = agrup + ' ' + familia + ' ' + produto

    # BYPRODUCTS: manure/fertilizer, chicks, packaging, services
    byproduct_kw = ['ESTERCO', 'ADUBO', 'PINTO', 'EMBALAGEM', 'SERVICO', 'SERVIÇO',
                    'FERTIL', 'INCUBA', 'CHOCAD', 'PINTINHO']
    for kw in byproduct_kw:
        if kw in combined:
            return 'BYPRODUCT'

    # PREMIUM / SPECIALTY
    premium_kw = ['CAIPIRA', 'ORGANIC', 'OMEGA', 'ÔMEGA', 'SELENIO', 'SELÊNIO',
                  'PASTEURIZ', 'CODORNA', 'JUMBO', 'FORTIF', 'VITAM',
                  'ESPECIAL', 'GOURMET', 'PREMIUM', 'COLONIAL', 'GALINHA-DO-CAMPO',
                  'LIVRE', 'BIO', 'NATURAL']
    for kw in premium_kw:
        if kw in combined:
            return 'PREMIUM'

    # If Agrupamento is one of the standard sizes → COMMODITY
    commodity_sizes = ['GRANDE', 'EXTRA', 'MEDIO', 'MÉDIO', 'PEQUENO', 'GIGANTE']
    for kw in commodity_sizes:
        if kw in agrup:
            return 'COMMODITY'

    # Fallback by Tipo_NF / tipo — return/service rows
    if 'OVOS' in combined or 'OVO' in combined:
        return 'COMMODITY'

    return 'OTHER'

print("Classifying segments (this may take a moment)...")
df_ext['segment'] = df_ext.apply(classify_segment, axis=1)
print(df_ext['segment'].value_counts())

# ── Helper: pivot YoY (2025 vs 2026) ─────────────────────────────────────────
def yoy_pivot(grp, dim_col, df_in=df_ext):
    """Aggregate by dim_col × ano, then pivot to get 2025/2026 side by side."""
    agg = (df_in
           .groupby([dim_col, 'ano'])
           .agg(
               net_rev=('net_rev', 'sum'),
               gross_sale=('gross_sale', 'sum'),
               return_val=('return_val', 'sum'),
               boxes=('cx_win', 'sum')
           )
           .reset_index())
    p = agg.pivot(index=dim_col, columns='ano', values=['net_rev','gross_sale','return_val','boxes'])
    p.columns = [f"{v}_{yr}" for v, yr in p.columns]
    p = p.reset_index()
    # YoY revenue change
    if 'net_rev_2025' in p.columns and 'net_rev_2026' in p.columns:
        p['rev_yoy_pct'] = (p['net_rev_2026'] - p['net_rev_2025']) / p['net_rev_2025'].abs() * 100
        p['rev_yoy_abs'] = p['net_rev_2026'] - p['net_rev_2025']
    if 'boxes_2025' in p.columns and 'boxes_2026' in p.columns:
        p['boxes_yoy_pct'] = (p['boxes_2026'] - p['boxes_2025']) / p['boxes_2025'].abs() * 100
    # Price per box
    for yr in [2025, 2026]:
        rev_col = f'net_rev_{yr}'
        box_col = f'boxes_{yr}'
        if rev_col in p.columns and box_col in p.columns:
            p[f'price_box_{yr}'] = p[rev_col] / p[box_col].replace(0, np.nan)
    if 'price_box_2025' in p.columns and 'price_box_2026' in p.columns:
        p['price_yoy_pct'] = (p['price_box_2026'] - p['price_box_2025']) / p['price_box_2025'].abs() * 100
    return p.sort_values('net_rev_2026', ascending=False, na_position='last')

# ── 4. By Familia ─────────────────────────────────────────────────────────────
print("Aggregating by Familia...")
fam_yoy = yoy_pivot('Familia', 'Familia')
# Add revenue share 2025 and 2026
total_2025 = fam_yoy['net_rev_2025'].sum()
total_2026 = fam_yoy['net_rev_2026'].sum()
fam_yoy['rev_share_2025_pct'] = fam_yoy['net_rev_2025'] / total_2025 * 100
fam_yoy['rev_share_2026_pct'] = fam_yoy['net_rev_2026'] / total_2026 * 100
fam_yoy['share_shift_pp'] = fam_yoy['rev_share_2026_pct'] - fam_yoy['rev_share_2025_pct']
fam_yoy.to_csv('analysis/aggregates/prod_by_family_yoy.csv', index=False, float_format='%.4f')
print(f"  prod_by_family_yoy.csv: {len(fam_yoy)} rows")

# ── 5. By Agrupamento (egg size) ──────────────────────────────────────────────
print("Aggregating by Agrupamento...")
size_yoy = yoy_pivot('Agrupamento', 'Agrupamento')
total_2025 = size_yoy['net_rev_2025'].sum()
total_2026 = size_yoy['net_rev_2026'].sum()
size_yoy['rev_share_2025_pct'] = size_yoy['net_rev_2025'] / total_2025 * 100
size_yoy['rev_share_2026_pct'] = size_yoy['net_rev_2026'] / total_2026 * 100
size_yoy['share_shift_pp'] = size_yoy['rev_share_2026_pct'] - size_yoy['rev_share_2025_pct']
size_yoy.to_csv('analysis/aggregates/prod_by_size_yoy.csv', index=False, float_format='%.4f')
print(f"  prod_by_size_yoy.csv: {len(size_yoy)} rows")

# ── 6. By Nome_Marca (brand) ──────────────────────────────────────────────────
print("Aggregating by Nome_Marca...")
brand_yoy = yoy_pivot('Nome_Marca', 'Nome_Marca')
total_2025 = brand_yoy['net_rev_2025'].sum()
total_2026 = brand_yoy['net_rev_2026'].sum()
brand_yoy['rev_share_2025_pct'] = brand_yoy['net_rev_2025'] / total_2025 * 100
brand_yoy['rev_share_2026_pct'] = brand_yoy['net_rev_2026'] / total_2026 * 100
brand_yoy['share_shift_pp'] = brand_yoy['rev_share_2026_pct'] - brand_yoy['rev_share_2025_pct']
brand_yoy.to_csv('analysis/aggregates/prod_by_brand_yoy.csv', index=False, float_format='%.4f')
print(f"  prod_by_brand_yoy.csv: {len(brand_yoy)} rows")

# ── 7. By segment ─────────────────────────────────────────────────────────────
print("Aggregating by segment...")
seg_yoy = yoy_pivot('segment', 'segment')
total_2025 = seg_yoy['net_rev_2025'].sum()
total_2026 = seg_yoy['net_rev_2026'].sum()
seg_yoy['rev_share_2025_pct'] = seg_yoy['net_rev_2025'] / total_2025 * 100
seg_yoy['rev_share_2026_pct'] = seg_yoy['net_rev_2026'] / total_2026 * 100
seg_yoy['share_shift_pp'] = seg_yoy['rev_share_2026_pct'] - seg_yoy['rev_share_2025_pct']
seg_yoy.to_csv('analysis/aggregates/prod_segment_yoy.csv', index=False, float_format='%.4f')
print("Segment YoY:\n", seg_yoy[['segment','net_rev_2025','net_rev_2026','rev_yoy_pct','price_box_2025','price_box_2026']].to_string())

# Premium price premium vs commodity
if 'COMMODITY' in seg_yoy['segment'].values and 'PREMIUM' in seg_yoy['segment'].values:
    comm_price_25 = seg_yoy.loc[seg_yoy['segment']=='COMMODITY','price_box_2025'].values[0]
    prem_price_25 = seg_yoy.loc[seg_yoy['segment']=='PREMIUM','price_box_2025'].values[0]
    comm_price_26 = seg_yoy.loc[seg_yoy['segment']=='COMMODITY','price_box_2026'].values[0]
    prem_price_26 = seg_yoy.loc[seg_yoy['segment']=='PREMIUM','price_box_2026'].values[0]
    print(f"Price premium PREMIUM vs COMMODITY 2025: {(prem_price_25/comm_price_25-1)*100:.1f}%")
    print(f"Price premium PREMIUM vs COMMODITY 2026: {(prem_price_26/comm_price_26-1)*100:.1f}%")

# ── 8. Top products Pareto ────────────────────────────────────────────────────
print("Computing top products...")
prod_agg = (df_ext
    .groupby(['Produto', 'Cod_Produto', 'Familia', 'Agrupamento', 'Nome_Marca', 'segment', 'ano'])
    .agg(
        net_rev=('net_rev', 'sum'),
        boxes=('cx_win', 'sum')
    )
    .reset_index())

prod_p = prod_agg.pivot_table(
    index=['Produto','Cod_Produto','Familia','Agrupamento','Nome_Marca','segment'],
    columns='ano',
    values=['net_rev','boxes']
)
prod_p.columns = [f"{v}_{yr}" for v, yr in prod_p.columns]
prod_p = prod_p.reset_index()
for yr in [2025, 2026]:
    rev_col = f'net_rev_{yr}'
    box_col = f'boxes_{yr}'
    if rev_col in prod_p.columns and box_col in prod_p.columns:
        prod_p[f'price_box_{yr}'] = prod_p[rev_col] / prod_p[box_col].replace(0, np.nan)

if 'net_rev_2025' in prod_p.columns and 'net_rev_2026' in prod_p.columns:
    prod_p['rev_yoy_pct'] = (prod_p['net_rev_2026'] - prod_p['net_rev_2025']) / prod_p['net_rev_2025'].abs() * 100
    prod_p['rev_yoy_abs'] = prod_p['net_rev_2026'] - prod_p['net_rev_2025']

# Pareto on 2026 revenue
prod_p_sorted = prod_p.sort_values('net_rev_2026', ascending=False, na_position='last')
prod_p_sorted['cum_rev_2026'] = prod_p_sorted['net_rev_2026'].cumsum()
total_rev_2026 = prod_p_sorted['net_rev_2026'].sum()
prod_p_sorted['cum_share_2026'] = prod_p_sorted['cum_rev_2026'] / total_rev_2026 * 100

n80 = (prod_p_sorted['cum_share_2026'] <= 80).sum() + 1
print(f"Number of SKUs for 80% of 2026 revenue: {n80} / {len(prod_p_sorted)}")

# Top 15 products
top15 = prod_p_sorted.head(15).copy()
top15.to_csv('analysis/aggregates/prod_top_products.csv', index=False, float_format='%.4f')
print(f"  prod_top_products.csv: 15 rows saved")

# Full product table
prod_p_sorted.to_csv('analysis/aggregates/prod_full_pareto.csv', index=False, float_format='%.4f')
print(f"  prod_full_pareto.csv: {len(prod_p_sorted)} SKUs")

# ── 9. By COR (egg color) ─────────────────────────────────────────────────────
print("Aggregating by COR...")
cor_yoy = yoy_pivot('COR', 'COR')
total_2025 = cor_yoy['net_rev_2025'].sum()
total_2026 = cor_yoy['net_rev_2026'].sum()
cor_yoy['rev_share_2025_pct'] = cor_yoy['net_rev_2025'] / total_2025 * 100
cor_yoy['rev_share_2026_pct'] = cor_yoy['net_rev_2026'] / total_2026 * 100
cor_yoy['share_shift_pp'] = cor_yoy['rev_share_2026_pct'] - cor_yoy['rev_share_2025_pct']
cor_yoy.to_csv('analysis/aggregates/prod_by_color_yoy.csv', index=False, float_format='%.4f')
print("COR YoY:\n", cor_yoy[['COR','net_rev_2025','net_rev_2026','rev_yoy_pct','price_box_2025','price_box_2026','share_shift_pp']].to_string())

# ── 10. By Embalagem (packaging) ─────────────────────────────────────────────
print("Aggregating by Embalagem...")
emb_yoy = yoy_pivot('Embalagem', 'Embalagem')
emb_yoy.to_csv('analysis/aggregates/prod_by_embalagem_yoy.csv', index=False, float_format='%.4f')

# ── 11. Summary numbers for markdown ─────────────────────────────────────────
print("\n=== SUMMARY FOR MARKDOWN ===")

# Headline LFL
tot25 = df_ext[df_ext['ano']==2025]['net_rev'].sum()
tot26 = df_ext[df_ext['ano']==2026]['net_rev'].sum()
print(f"LFL net_rev ext: 2025 R${tot25/1e6:.1f}M -> 2026 R${tot26/1e6:.1f}M ({(tot26-tot25)/tot25*100:.1f}%)")

# Volume
vol25 = df_ext[df_ext['ano']==2025]['cx_win'].sum()
vol26 = df_ext[df_ext['ano']==2026]['cx_win'].sum()
print(f"LFL volume ext: 2025 {vol25/1e6:.2f}M boxes -> 2026 {vol26/1e6:.2f}M boxes ({(vol26-vol25)/vol25*100:.1f}%)")
print(f"Avg price/box: 2025 R${tot25/vol25:.1f} -> 2026 R${tot26/vol26:.1f} ({(tot26/vol26)/(tot25/vol25)-1:.1%})")

# Top families
print("\nTop 10 families by 2026 net_rev:")
print(fam_yoy[['Familia','net_rev_2025','net_rev_2026','rev_yoy_pct','rev_share_2026_pct','share_shift_pp','price_box_2025','price_box_2026']].head(10).to_string())

# Top sizes
print("\nTop sizes by 2026:")
print(size_yoy[['Agrupamento','net_rev_2025','net_rev_2026','rev_yoy_pct','rev_share_2026_pct','share_shift_pp','price_box_2025','price_box_2026']].to_string())

# Brand summary
print("\nTop 10 brands by 2026:")
print(brand_yoy[['Nome_Marca','net_rev_2025','net_rev_2026','rev_yoy_pct','rev_share_2026_pct','share_shift_pp','price_box_2025','price_box_2026']].head(10).to_string())

# Segment
print("\nSegment summary:")
print(seg_yoy[['segment','net_rev_2025','net_rev_2026','rev_yoy_pct','rev_share_2025_pct','rev_share_2026_pct','price_box_2025','price_box_2026']].to_string())

# Top 15 products
print("\nTop 15 products 2026:")
print(top15[['Produto','Familia','segment','net_rev_2025','net_rev_2026','rev_yoy_pct','boxes_2025','boxes_2026','price_box_2025','price_box_2026']].to_string())

print("\nDone!")
