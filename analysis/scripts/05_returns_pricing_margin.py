"""
Theme 05: Returns, Discounts, Pricing & Margin Quality
Granja Faria Sales Analysis
"""
import sys, warnings
sys.path.insert(0, 'analysis')
import lib
import pandas as pd
import numpy as np

warnings.filterwarnings('ignore')

OUT_DIR = 'analysis/aggregates'
pd.options.display.float_format = '{:,.2f}'.format

# ─── Load & prep ──────────────────────────────────────────────────────────────
print("Loading data...")
df = lib.prep(lib.load())
print(f"  Total rows: {len(df):,}")

lfl = lib.lfl_mask(df)
df_lfl = df[lfl].copy()
df25 = df_lfl[df_lfl['ano'] == 2025]
df26 = df_lfl[df_lfl['ano'] == 2026]

print(f"  LFL 2025: {len(df25):,} rows | 2026: {len(df26):,} rows")

# ─── 1. RETURNS BY MONTH ──────────────────────────────────────────────────────
print("\n1. Returns by month...")
monthly = (
    df_lfl.groupby(['ano', 'mes', 'ym'])
    .agg(gross_sale=('gross_sale', 'sum'),
         return_val=('return_val', 'sum'),
         net_rev=('net_rev', 'sum'))
    .reset_index()
)
monthly['return_rate'] = monthly['return_val'] / monthly['gross_sale'].replace(0, np.nan)
monthly = monthly.sort_values(['ano', 'mes'])

# Add full 2025 months (non-LFL) for trend completeness
monthly_full = (
    df.groupby(['ano', 'mes', 'ym'])
    .agg(gross_sale=('gross_sale', 'sum'),
         return_val=('return_val', 'sum'),
         net_rev=('net_rev', 'sum'))
    .reset_index()
)
monthly_full['return_rate'] = monthly_full['return_val'] / monthly_full['gross_sale'].replace(0, np.nan)
monthly_full = monthly_full.sort_values(['ano', 'mes'])

monthly_full.to_csv(f'{OUT_DIR}/margin_returns_by_month.csv', index=False, float_format='%.4f')
print(f"  Saved margin_returns_by_month.csv ({len(monthly_full)} rows)")

print("\n  LFL Jan-May Return rates by year:")
for _, r in monthly.iterrows():
    print(f"    {r['ym']}: gross={r['gross_sale']/1e6:.1f}M  returns={r['return_val']/1e6:.2f}M  rate={r['return_rate']*100:.2f}%")

# ─── 2. RETURNS BY DIMENSION ─────────────────────────────────────────────────
print("\n2. Returns by dimension...")

def returns_by_dim(frame, dim_col, label):
    """Aggregate return metrics by a single dimension, LFL."""
    grp = (
        frame.groupby(dim_col)
        .agg(gross_sale=('gross_sale', 'sum'),
             return_val=('return_val', 'sum'),
             net_rev=('net_rev', 'sum'),
             return_lines=('is_return', 'sum'),
             total_lines=('Tipo_NF', 'count'))
        .reset_index()
    )
    grp['return_rate'] = grp['return_val'] / grp['gross_sale'].replace(0, np.nan)
    grp['dimension'] = label
    grp = grp.rename(columns={dim_col: 'value'})
    return grp[['dimension', 'value', 'gross_sale', 'return_val', 'net_rev',
                 'return_lines', 'total_lines', 'return_rate']]

dim_frames = []
for col, label in [('Ramo', 'channel'), ('Familia', 'family'), ('Agrupamento', 'size'),
                    ('Empresa', 'company'), ('Regiao', 'region')]:
    if col in df_lfl.columns:
        d = returns_by_dim(df_lfl, col, label)
        dim_frames.append(d)

# Top 20 customer groups
top_grp = (
    df_lfl.groupby('Grupo')
    .agg(gross_sale=('gross_sale', 'sum'),
         return_val=('return_val', 'sum'),
         net_rev=('net_rev', 'sum'),
         return_lines=('is_return', 'sum'),
         total_lines=('Tipo_NF', 'count'))
    .reset_index()
)
top_grp['return_rate'] = top_grp['return_val'] / top_grp['gross_sale'].replace(0, np.nan)
top_grp['dimension'] = 'customer_group'
top_grp = top_grp.rename(columns={'Grupo': 'value'})
top_grp = top_grp.sort_values('return_val', ascending=False).head(30)
dim_frames.append(top_grp[['dimension', 'value', 'gross_sale', 'return_val', 'net_rev',
                             'return_lines', 'total_lines', 'return_rate']])

# Filial
top_fil = (
    df_lfl.groupby('Filial')
    .agg(gross_sale=('gross_sale', 'sum'),
         return_val=('return_val', 'sum'),
         net_rev=('net_rev', 'sum'),
         return_lines=('is_return', 'sum'),
         total_lines=('Tipo_NF', 'count'))
    .reset_index()
)
top_fil['return_rate'] = top_fil['return_val'] / top_fil['gross_sale'].replace(0, np.nan)
top_fil['dimension'] = 'branch'
top_fil = top_fil.rename(columns={'Filial': 'value'})
top_fil = top_fil.sort_values('return_val', ascending=False).head(30)
dim_frames.append(top_fil[['dimension', 'value', 'gross_sale', 'return_val', 'net_rev',
                             'return_lines', 'total_lines', 'return_rate']])

returns_dim = pd.concat(dim_frames, ignore_index=True)
returns_dim.to_csv(f'{OUT_DIR}/margin_returns_by_dim.csv', index=False, float_format='%.4f')
print(f"  Saved margin_returns_by_dim.csv ({len(returns_dim)} rows)")

# Print key findings
print("\n  Return rate by channel (LFL all years):")
ch = returns_dim[returns_dim['dimension'] == 'channel'].sort_values('return_rate', ascending=False)
for _, r in ch.iterrows():
    print(f"    {r['value']:30s} gross={r['gross_sale']/1e6:6.1f}M  ret={r['return_val']/1e6:5.2f}M  rate={r['return_rate']*100:.2f}%")

# YoY return rate by channel
print("\n  Return rate by channel YoY:")
def ret_by_dim_yr(frame, col):
    g = frame.groupby([col, 'ano']).agg(
        gross=('gross_sale','sum'), ret=('return_val','sum')).reset_index()
    g['rate'] = g['ret'] / g['gross'].replace(0, np.nan)
    return g

ch_yr = ret_by_dim_yr(df_lfl, 'Ramo')
ch_pivot = ch_yr.pivot_table(index='Ramo', columns='ano', values='rate')
print(ch_pivot.to_string())

# ─── 3. DISCOUNTS ────────────────────────────────────────────────────────────
print("\n3. Discount analysis...")

# Only sales rows (NF Venda)
sales_only = df_lfl[df_lfl['is_sale']].copy()

def discount_by_dim(frame, dim_col, label):
    grp = (
        frame.groupby(dim_col)
        .agg(gross_bruto=('Valor_Bruto', 'sum'),
             valor_desconto=('Valor_Desconto', 'sum'),
             gross_sale=('gross_sale', 'sum'),
             perc_desc_mean=('Perc_Desconto', 'mean'),
             lines=('Tipo_NF', 'count'))
        .reset_index()
    )
    grp['discount_pct_realized'] = grp['valor_desconto'] / grp['gross_bruto'].replace(0, np.nan) * 100
    grp['dimension'] = label
    grp = grp.rename(columns={dim_col: 'value'})
    return grp[['dimension', 'value', 'gross_bruto', 'valor_desconto',
                 'gross_sale', 'perc_desc_mean', 'discount_pct_realized', 'lines']]

disc_frames = []
for col, label in [('Ramo', 'channel'), ('Familia', 'family'), ('Empresa', 'company'), ('Regiao', 'region')]:
    if col in sales_only.columns:
        d = discount_by_dim(sales_only, col, label)
        disc_frames.append(d)

# YoY discount deepening
disc_yr = (
    sales_only.groupby('ano')
    .agg(gross_bruto=('Valor_Bruto', 'sum'),
         valor_desconto=('Valor_Desconto', 'sum'),
         gross_sale=('gross_sale', 'sum'))
    .reset_index()
)
disc_yr['discount_pct_realized'] = disc_yr['valor_desconto'] / disc_yr['gross_bruto'].replace(0, np.nan) * 100
disc_yr['dimension'] = 'year'
disc_yr = disc_yr.rename(columns={'ano': 'value'})
disc_yr['value'] = disc_yr['value'].astype(str)
disc_yr['perc_desc_mean'] = np.nan
disc_yr['lines'] = np.nan
disc_frames.append(disc_yr[['dimension', 'value', 'gross_bruto', 'valor_desconto',
                              'gross_sale', 'perc_desc_mean', 'discount_pct_realized', 'lines']])

disc_dim = pd.concat(disc_frames, ignore_index=True)
disc_dim.to_csv(f'{OUT_DIR}/margin_discount_by_dim.csv', index=False, float_format='%.4f')
print(f"  Saved margin_discount_by_dim.csv ({len(disc_dim)} rows)")

print("\n  Discount by channel:")
ch_disc = disc_dim[disc_dim['dimension'] == 'channel'].sort_values('discount_pct_realized', ascending=False)
for _, r in ch_disc.iterrows():
    print(f"    {r['value']:30s}  bruto={r['gross_bruto']/1e6:6.1f}M  desc={r['valor_desconto']/1e6:5.2f}M  realized_disc%={r['discount_pct_realized']:.2f}%")

print("\n  Discount YoY:")
yr_disc = disc_dim[disc_dim['dimension'] == 'year']
for _, r in yr_disc.iterrows():
    print(f"    {r['value']}: gross_bruto={r['gross_bruto']/1e6:.1f}M  discount={r['valor_desconto']/1e6:.1f}M  disc%={r['discount_pct_realized']:.2f}%")

# Discount by channel and year
disc_ch_yr = (
    sales_only.groupby(['Ramo', 'ano'])
    .agg(gross_bruto=('Valor_Bruto', 'sum'),
         valor_desconto=('Valor_Desconto', 'sum'))
    .reset_index()
)
disc_ch_yr['disc_pct'] = disc_ch_yr['valor_desconto'] / disc_ch_yr['gross_bruto'].replace(0, np.nan) * 100
print("\n  Discount % by channel and year:")
print(disc_ch_yr.pivot_table(index='Ramo', columns='ano', values='disc_pct').to_string())

# ─── 4. GROSS-TO-NET BRIDGE ──────────────────────────────────────────────────
print("\n4. Gross-to-net bridge...")

# For each year in LFL
bridge_rows = []
for yr in [2025, 2026]:
    sub = df_lfl[df_lfl['ano'] == yr]
    sales_sub = sub[sub['is_sale']]

    gross_bruto = sales_sub['Valor_Bruto'].sum()
    val_desconto = sales_sub['Valor_Desconto'].sum()
    gross_sale_sum = sales_sub['gross_sale'].sum()  # = Valor_Liquido for sales
    return_v = sub['return_val'].sum()
    net = sub['net_rev'].sum()

    # Taxes on sales
    val_icms = sales_sub['Valor_Icms'].sum() if 'Valor_Icms' in sales_sub else 0
    val_pis  = sales_sub['Valor_Pis'].sum()  if 'Valor_Pis'  in sales_sub else 0
    val_cof  = sales_sub['Valor_Cofins'].sum() if 'Valor_Cofins' in sales_sub else 0
    val_iss  = sales_sub['Valor_ISS'].sum() if 'Valor_ISS' in sales_sub else 0

    bridge_rows.append({
        'year': yr,
        'gross_bruto_R$M': gross_bruto / 1e6,
        'minus_discount_R$M': val_desconto / 1e6,
        'gross_sale_net_of_disc_R$M': gross_sale_sum / 1e6,
        'minus_returns_R$M': return_v / 1e6,
        'net_revenue_R$M': net / 1e6,
        'icms_R$M': val_icms / 1e6,
        'pis_R$M': val_pis / 1e6,
        'cofins_R$M': val_cof / 1e6,
        'iss_R$M': val_iss / 1e6,
        'total_tax_R$M': (val_icms + val_pis + val_cof + val_iss) / 1e6,
        'discount_pct_of_bruto': val_desconto / gross_bruto * 100 if gross_bruto > 0 else 0,
        'return_rate_pct': return_v / gross_sale_sum * 100 if gross_sale_sum > 0 else 0,
        'tax_pct_of_gross_sale': (val_icms + val_pis + val_cof + val_iss) / gross_sale_sum * 100 if gross_sale_sum > 0 else 0,
    })

bridge = pd.DataFrame(bridge_rows)
bridge.to_csv(f'{OUT_DIR}/margin_gross_to_net_bridge.csv', index=False, float_format='%.4f')
print(f"  Saved margin_gross_to_net_bridge.csv")
print(bridge[['year','gross_bruto_R$M','minus_discount_R$M','gross_sale_net_of_disc_R$M',
               'minus_returns_R$M','net_revenue_R$M',
               'discount_pct_of_bruto','return_rate_pct','tax_pct_of_gross_sale']].to_string())

# ─── 5. TAX SUMMARY ──────────────────────────────────────────────────────────
print("\n5. Tax summary...")

def tax_by_dim(frame, dim_col, label):
    sales_f = frame[frame['is_sale']]
    grp = sales_f.groupby(dim_col).agg(
        gross_sale=('gross_sale', 'sum'),
        icms=('Valor_Icms', 'sum'),
        pis=('Valor_Pis', 'sum'),
        cofins=('Valor_Cofins', 'sum'),
        iss=('Valor_ISS', 'sum'),
    ).reset_index()
    grp['total_tax'] = grp['icms'] + grp['pis'] + grp['cofins'] + grp['iss']
    grp['tax_pct'] = grp['total_tax'] / grp['gross_sale'].replace(0, np.nan) * 100
    grp['icms_pct'] = grp['icms'] / grp['gross_sale'].replace(0, np.nan) * 100
    grp['pis_pct'] = grp['pis'] / grp['gross_sale'].replace(0, np.nan) * 100
    grp['cofins_pct'] = grp['cofins'] / grp['gross_sale'].replace(0, np.nan) * 100
    grp['dimension'] = label
    grp = grp.rename(columns={dim_col: 'value'})
    return grp[['dimension','value','gross_sale','icms','pis','cofins','iss',
                 'total_tax','tax_pct','icms_pct','pis_pct','cofins_pct']]

tax_frames = []
for col, label in [('Ramo', 'channel'), ('Regiao', 'region'), ('Empresa', 'company')]:
    tax_frames.append(tax_by_dim(df_lfl, col, label))

# YoY
tax_yr_rows = []
for yr in [2025, 2026]:
    sub = df_lfl[(df_lfl['ano'] == yr) & df_lfl['is_sale']]
    gs = sub['gross_sale'].sum()
    icms = sub['Valor_Icms'].sum()
    pis  = sub['Valor_Pis'].sum()
    cof  = sub['Valor_Cofins'].sum()
    iss  = sub['Valor_ISS'].sum()
    tot  = icms + pis + cof + iss
    tax_yr_rows.append({
        'dimension': 'year', 'value': str(yr),
        'gross_sale': gs, 'icms': icms, 'pis': pis, 'cofins': cof, 'iss': iss,
        'total_tax': tot,
        'tax_pct': tot/gs*100 if gs > 0 else 0,
        'icms_pct': icms/gs*100 if gs > 0 else 0,
        'pis_pct': pis/gs*100 if gs > 0 else 0,
        'cofins_pct': cof/gs*100 if gs > 0 else 0,
    })
tax_frames.append(pd.DataFrame(tax_yr_rows))

tax_summary = pd.concat(tax_frames, ignore_index=True)
tax_summary.to_csv(f'{OUT_DIR}/margin_tax_summary.csv', index=False, float_format='%.4f')
print(f"  Saved margin_tax_summary.csv ({len(tax_summary)} rows)")

print("\n  Tax % of gross by channel (LFL combined):")
tc = tax_summary[tax_summary['dimension']=='channel'].sort_values('tax_pct', ascending=False)
for _, r in tc.iterrows():
    print(f"    {r['value']:30s}  gross={r['gross_sale']/1e6:6.1f}M  tax%={r['tax_pct']:.2f}%  ICMS%={r['icms_pct']:.2f}%")

print("\n  Tax % YoY:")
ty = tax_summary[tax_summary['dimension']=='year']
for _, r in ty.iterrows():
    print(f"    {r['value']}: gross={r['gross_sale']/1e6:.1f}M  total_tax={r['total_tax']/1e6:.1f}M  tax%={r['tax_pct']:.2f}%")

# ─── 6. TIPO FIELD (BONIFICADO, ESTORNO, PERDA) ──────────────────────────────
print("\n6. Tipo field analysis...")
tipo_lfl = (
    df_lfl.groupby(['tipo', 'ano'])
    .agg(count=('Tipo_NF', 'count'),
         net_rev=('net_rev', 'sum'),
         gross_sale=('gross_sale', 'sum'),
         return_val=('return_val', 'sum'))
    .reset_index()
)
print(tipo_lfl.to_string())

tipo_overall = (
    df_lfl.groupby('tipo')
    .agg(count=('Tipo_NF', 'count'),
         net_rev=('net_rev', 'sum'))
    .reset_index()
)
print("\n  Tipo overall (LFL):")
print(tipo_overall.to_string())

# ─── 7. DATA QUALITY ─────────────────────────────────────────────────────────
print("\n7. Data quality...")

# Zero price / extreme prices
sales_only_all = df[df['is_sale']].copy()
print(f"  Total sales lines: {len(sales_only_all):,}")
zero_price = (sales_only_all['Preco_UN'] == 0) | (sales_only_all['Preco_UN'].isna())
print(f"  Zero/null Preco_UN: {zero_price.sum():,} ({zero_price.mean()*100:.2f}%)")
zero_val = sales_only_all['Valor_Liquido'] == 0
print(f"  Zero Valor_Liquido on sales: {zero_val.sum():,} ({zero_val.mean()*100:.2f}%)")

# Negative Valor_Liquido on sales (should not happen)
neg_val_sales = sales_only_all['Valor_Liquido'] < 0
print(f"  Negative Valor_Liquido on sales (NF Venda): {neg_val_sales.sum():,} ({neg_val_sales.mean()*100:.3f}%)")

# Extreme values
for col in ['Preco_UN', 'Valor_Liquido', 'CX_360']:
    if col in df.columns:
        q99 = df[col].quantile(0.99)
        q01 = df[col].quantile(0.01)
        extreme_hi = (df[col] > q99 * 10).sum()
        print(f"  {col}: min={df[col].min():.2f} max={df[col].max():.2f} q01={q01:.2f} q99={q99:.2f} extreme_hi(>10xP99)={extreme_hi}")

# Uruave / Uruguay
uru = df[df['Pais'] == 'Uruguay'] if 'Pais' in df.columns else pd.DataFrame()
if len(uru) > 0:
    print(f"\n  Uruguay rows: {len(uru):,}  net_rev={uru['net_rev'].sum()/1e6:.2f}M  gross={uru['gross_sale'].sum()/1e6:.2f}M")

# INTERCOMPANY
ic = df_lfl[df_lfl['Ramo'] == 'INTERCOMPANY'] if 'Ramo' in df_lfl.columns else pd.DataFrame()
if len(ic) > 0:
    print(f"  INTERCOMPANY (LFL): {len(ic):,} lines  net_rev={ic['net_rev'].sum()/1e6:.2f}M")

# Bonificado (zero revenue sale lines)
bonif = df_lfl[df_lfl['tipo'] == 'BONIFICADO'] if 'tipo' in df_lfl.columns else pd.DataFrame()
if len(bonif) > 0:
    print(f"  BONIFICADO (LFL): {len(bonif):,} lines  gross={bonif['gross_sale'].sum()/1e6:.2f}M  net={bonif['net_rev'].sum()/1e6:.2f}M")

# ─── 8. RETURN RATE BY FAMILY/SIZE (TOP OFFENDERS) ───────────────────────────
print("\n8. Top return offenders by family/size...")
fam_ret = (
    df_lfl.groupby('Familia')
    .agg(gross_sale=('gross_sale', 'sum'),
         return_val=('return_val', 'sum'))
    .reset_index()
)
fam_ret['return_rate'] = fam_ret['return_val'] / fam_ret['gross_sale'].replace(0, np.nan)
fam_ret = fam_ret[fam_ret['gross_sale'] > 1e6].sort_values('return_rate', ascending=False)
print(fam_ret.head(20).to_string())

# ─── 9. RETURN CONCENTRATION ─────────────────────────────────────────────────
print("\n9. Return concentration...")
total_ret = df_lfl['return_val'].sum()
# By customer group
cg_ret = (
    df_lfl.groupby('Grupo')
    .agg(return_val=('return_val', 'sum'))
    .reset_index()
    .sort_values('return_val', ascending=False)
)
cg_ret['cumulative'] = cg_ret['return_val'].cumsum() / total_ret * 100
top5_pct = cg_ret.head(5)['return_val'].sum() / total_ret * 100
top10_pct = cg_ret.head(10)['return_val'].sum() / total_ret * 100
print(f"  Top 5 customer groups = {top5_pct:.1f}% of all returns")
print(f"  Top 10 customer groups = {top10_pct:.1f}% of all returns")
print(cg_ret.head(15).to_string())

print("\nDone!")
