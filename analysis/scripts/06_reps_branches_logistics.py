"""
Analysis script: Sales Reps, Branches & Logistics (Theme 06)
Produces: ops_reps_yoy.csv, ops_branches_yoy.csv, ops_carriers.csv, ops_freight_summary.csv
Output markdown: analysis/insights/06_reps_branches_logistics.md
"""
import sys, warnings
import pandas as pd
import numpy as np

sys.path.insert(0, 'analysis')
import lib

warnings.filterwarnings('ignore')

# ── Load & prep ──────────────────────────────────────────────────────────────
df = lib.prep(lib.load())
lfl = lib.lfl_mask(df)

# LFL subsets
df25 = df[lfl & (df['ano'] == 2025)].copy()
df26 = df[lfl & (df['ano'] == 2026)].copy()
df_lfl = df[lfl].copy()

print(f"Full dataset: {len(df):,} rows")
print(f"LFL 2025: {len(df25):,} rows | LFL 2026: {len(df26):,} rows")

# Headline anchors
net25 = df25['net_rev'].sum()
net26 = df26['net_rev'].sum()
print(f"LFL net_rev 2025: R${net25/1e6:.1f}M  2026: R${net26/1e6:.1f}M  YoY: {(net26/net25-1)*100:.1f}%")

# ═══════════════════════════════════════════════════════════════════════════════
# 1.  SALES REPS
# ═══════════════════════════════════════════════════════════════════════════════
HOUSE_REPS = ['URUAVES LTDA', 'GRANJA FARIA S.A']

def rep_kpis(sub):
    g = sub.groupby('Representante')
    net = g['net_rev'].sum()
    gross = g['gross_sale'].sum()
    ret = g['return_val'].sum()
    cx = g['CX360_IND'].sum()
    cust = g['Cod_Cli_For'].nunique()
    prods = g['Cod_Produto'].nunique()
    lines = g.size()
    ret_rate = ret / gross.replace(0, np.nan)
    # avg price per box (gross sales only, non-zero cx)
    def avg_price(grp):
        gs = grp.loc[grp['is_sale'], 'gross_sale'].sum()
        cx_ = grp.loc[grp['is_sale'] & (grp['CX360_IND'] > 0), 'CX360_IND'].sum()
        return gs / cx_ if cx_ > 0 else np.nan
    apb = sub.groupby('Representante').apply(avg_price)
    return pd.DataFrame({
        'net_rev': net, 'gross_sale': gross, 'return_val': ret,
        'cx360': cx, 'customers': cust, 'products': prods,
        'lines': lines, 'return_rate': ret_rate, 'avg_price_box': apb
    })

kpi25 = rep_kpis(df25)
kpi26 = rep_kpis(df26)

# Merge YoY
rep_yoy = kpi25.add_suffix('_2025').join(kpi26.add_suffix('_2026'), how='outer').fillna(0)
rep_yoy['net_rev_yoy_pct'] = (rep_yoy['net_rev_2026'] / rep_yoy['net_rev_2025'].replace(0, np.nan) - 1) * 100
rep_yoy['cx360_yoy_pct'] = (rep_yoy['cx360_2026'] / rep_yoy['cx360_2025'].replace(0, np.nan) - 1) * 100
rep_yoy = rep_yoy.sort_values('net_rev_2026', ascending=False).reset_index()
rep_yoy.rename(columns={'index': 'Representante'}, inplace=True)
rep_yoy['rank_2026'] = range(1, len(rep_yoy)+1)

# Flag house accounts
rep_yoy['is_house'] = rep_yoy['Representante'].isin(HOUSE_REPS)

rep_yoy.to_csv('analysis/aggregates/ops_reps_yoy.csv', index=False)
print(f"\nReps YoY CSV: {len(rep_yoy)} reps")

# Top-10 concentration (LFL 2026, excl. house)
ext_reps = rep_yoy[~rep_yoy['is_house']]
total_ext_rev = ext_reps['net_rev_2026'].sum()
top10_rev = ext_reps.head(10)['net_rev_2026'].sum()
top10_pct = top10_rev / total_ext_rev * 100
print(f"Top-10 reps (excl. house): R${top10_rev/1e6:.1f}M = {top10_pct:.1f}% of external rep revenue 2026 LFL")

# House account summary
house = rep_yoy[rep_yoy['is_house']][['Representante','net_rev_2025','net_rev_2026','cx360_2025','cx360_2026']]
print("\nHouse/non-rep accounts:")
print(house.to_string(index=False))

# Underperformers: present in 2025, revenue declined >30% or turned negative
decliners = rep_yoy[
    (rep_yoy['net_rev_2025'] > 1e5) &
    (rep_yoy['net_rev_yoy_pct'] < -30) &
    (~rep_yoy['is_house'])
].sort_values('net_rev_yoy_pct')
print(f"\nSignificant decliners (>-30% YoY, min 2025 rev R$100k): {len(decliners)}")
print(decliners[['Representante','net_rev_2025','net_rev_2026','net_rev_yoy_pct']].head(10).to_string(index=False))

# ═══════════════════════════════════════════════════════════════════════════════
# 2.  BRANCHES / PLANTS
# ═══════════════════════════════════════════════════════════════════════════════
def branch_kpis(sub):
    g = sub.groupby(['Filial', 'Empresa'])
    net = sub.groupby('Filial')['net_rev'].sum()
    gross = sub.groupby('Filial')['gross_sale'].sum()
    ret = sub.groupby('Filial')['return_val'].sum()
    cx = sub.groupby('Filial')['CX360_IND'].sum()
    cust = sub.groupby('Filial')['Cod_Cli_For'].nunique()
    lines = sub.groupby('Filial').size()
    empresa = sub.groupby('Filial')['Empresa'].agg(lambda x: x.mode().iloc[0] if len(x) > 0 else '')
    ret_rate = ret / gross.replace(0, np.nan)
    # avg price/box
    def avg_price(grp):
        gs = grp.loc[grp['is_sale'], 'gross_sale'].sum()
        cx_ = grp.loc[grp['is_sale'] & (grp['CX360_IND'] > 0), 'CX360_IND'].sum()
        return gs / cx_ if cx_ > 0 else np.nan
    apb = sub.groupby('Filial').apply(avg_price)
    return pd.DataFrame({
        'empresa': empresa, 'net_rev': net, 'gross_sale': gross,
        'return_val': ret, 'cx360': cx, 'customers': cust,
        'lines': lines, 'return_rate': ret_rate, 'avg_price_box': apb
    })

bkpi25 = branch_kpis(df25)
bkpi26 = branch_kpis(df26)

branch_yoy = bkpi25.add_suffix('_2025').join(bkpi26.add_suffix('_2026'), how='outer')
# empresa: pick non-null
branch_yoy['empresa'] = branch_yoy['empresa_2025'].fillna(branch_yoy['empresa_2026'])
branch_yoy = branch_yoy.drop(columns=['empresa_2025','empresa_2026'])
branch_yoy = branch_yoy.fillna({'net_rev_2025':0,'net_rev_2026':0,'cx360_2025':0,'cx360_2026':0,
                                  'gross_sale_2025':0,'gross_sale_2026':0,'return_val_2025':0,'return_val_2026':0})
branch_yoy['net_rev_yoy_pct'] = (branch_yoy['net_rev_2026'] / branch_yoy['net_rev_2025'].replace(0, np.nan) - 1) * 100
branch_yoy['cx360_yoy_pct'] = (branch_yoy['cx360_2026'] / branch_yoy['cx360_2025'].replace(0, np.nan) - 1) * 100
branch_yoy = branch_yoy.sort_values('net_rev_2026', ascending=False).reset_index()
branch_yoy.rename(columns={'index': 'Filial'}, inplace=True)
branch_yoy['rank_2026'] = range(1, len(branch_yoy)+1)

branch_yoy.to_csv('analysis/aggregates/ops_branches_yoy.csv', index=False)
print(f"\nBranches YoY CSV: {len(branch_yoy)} branches")

print("\nTop-10 branches by 2026 LFL net_rev:")
cols_show = ['Filial','empresa','net_rev_2025','net_rev_2026','net_rev_yoy_pct','cx360_2025','cx360_2026','return_rate_2026']
print(branch_yoy[cols_show].head(10).to_string(index=False))

print("\nBottom-10 branches by 2026 LFL net_rev (active):")
active_branches = branch_yoy[branch_yoy['net_rev_2026'].abs() > 0]
print(active_branches[cols_show].tail(10).to_string(index=False))

# ═══════════════════════════════════════════════════════════════════════════════
# 3.  LOGISTICS / FREIGHT
# ═══════════════════════════════════════════════════════════════════════════════

# Use full LFL data for freight
df_lfl_frt = df_lfl.copy()

# Overall freight summary
total_gross = df_lfl_frt['gross_sale'].sum()
frt25 = df25['frete_item'].sum()
frt26 = df26['frete_item'].sum()
frt_gross25 = df25['gross_sale'].sum()
frt_gross26 = df26['gross_sale'].sum()

print(f"\n=== FREIGHT SUMMARY ===")
print(f"2025 LFL freight: R${frt25/1e6:.2f}M | gross: R${frt_gross25/1e6:.1f}M | % = {frt25/frt_gross25*100:.2f}%")
print(f"2026 LFL freight: R${frt26/1e6:.2f}M | gross: R${frt_gross26/1e6:.1f}M | % = {frt26/frt_gross26*100:.2f}%")

# Avg freight per invoice (note: group by NF)
def avg_per_invoice(sub):
    # frete_item is per line; we want per invoice
    nf_freight = sub[sub['frete_item'] > 0].groupby(['Empresa','Nota'])['frete_item'].sum()
    return nf_freight.mean(), len(nf_freight)

avg25, n25 = avg_per_invoice(df25)
avg26, n26 = avg_per_invoice(df26)
print(f"Avg freight per invoice 2025: R${avg25:.2f} (n={n25:,}) | 2026: R${avg26:.2f} (n={n26:,})")

# Avg freight per cx360
cx25 = df25.loc[df25['CX360_IND'] > 0, 'CX360_IND'].sum()
cx26 = df26.loc[df26['CX360_IND'] > 0, 'CX360_IND'].sum()
print(f"Avg freight per box 2025: R${frt25/cx25:.4f} | 2026: R${frt26/cx26:.4f}")

# Carrier null rate
null_carrier_25 = df25['nome_transportadora'].isna().mean() * 100
null_carrier_26 = df26['nome_transportadora'].isna().mean() * 100
print(f"Null carrier rate: 2025={null_carrier_25:.1f}% | 2026={null_carrier_26:.1f}%")

# Self-transport
self_carrier_name = 'GRANJA FARIA S.A'
# Use lines, revenue, and freight
def carrier_analysis(sub):
    sub = sub.copy()
    sub['carrier_clean'] = sub['nome_transportadora'].fillna('(not informed)')
    g = sub.groupby('carrier_clean')
    net = g['net_rev'].sum()
    gross = g['gross_sale'].sum()
    frt = g['frete_item'].sum()
    cx = g['CX360_IND'].sum()
    lines = g.size()
    out = pd.DataFrame({'net_rev': net, 'gross_sale': gross, 'freight': frt,
                         'cx360': cx, 'lines': lines})
    return out

carr25 = carrier_analysis(df25)
carr26 = carrier_analysis(df26)

# Merge
carr_yoy = carr25.add_suffix('_2025').join(carr26.add_suffix('_2026'), how='outer').fillna(0)
carr_yoy = carr_yoy.sort_values('net_rev_2026', ascending=False).reset_index()
carr_yoy.rename(columns={'carrier_clean': 'carrier'}, inplace=True)
carr_yoy['freight_pct_gross_2025'] = carr_yoy['freight_2025'] / carr_yoy['gross_sale_2025'].replace(0, np.nan) * 100
carr_yoy['freight_pct_gross_2026'] = carr_yoy['freight_2026'] / carr_yoy['gross_sale_2026'].replace(0, np.nan) * 100
carr_yoy.to_csv('analysis/aggregates/ops_carriers.csv', index=False)
print(f"\nCarriers CSV: {len(carr_yoy)} carriers (incl. null bucket)")

print("\nTop-15 carriers by 2026 net_rev:")
print(carr_yoy[['carrier','net_rev_2026','freight_2026','freight_pct_gross_2026','cx360_2026']].head(15).to_string(index=False))

# Self vs third-party
self_mask25 = carr25.index.str.upper().str.contains('GRANJA FARIA', na=False)
self_mask26 = carr26.index.str.upper().str.contains('GRANJA FARIA', na=False)
self_net25 = carr25.loc[self_mask25, 'net_rev'].sum()
self_net26 = carr26.loc[self_mask26, 'net_rev'].sum()
third_net25 = carr25.loc[~self_mask25 & (carr25.index != '(not informed)'), 'net_rev'].sum()
third_net26 = carr26.loc[~self_mask26 & (carr26.index != '(not informed)'), 'net_rev'].sum()
uninf_net25 = carr25.loc[carr25.index == '(not informed)', 'net_rev'].sum()
uninf_net26 = carr26.loc[carr26.index == '(not informed)', 'net_rev'].sum()
print(f"\nSelf-transport (GRANJA FARIA carrier) revenue served:")
print(f"  2025: R${self_net25/1e6:.1f}M | 2026: R${self_net26/1e6:.1f}M")
print(f"Third-party: 2025: R${third_net25/1e6:.1f}M | 2026: R${third_net26/1e6:.1f}M")
print(f"Not informed: 2025: R${uninf_net25/1e6:.1f}M | 2026: R${uninf_net26/1e6:.1f}M")

# KM analysis
print("\n=== KM ANALYSIS ===")
df_km = df_lfl[df_lfl['km'].notna() & (df_lfl['km'] > 0) & (df_lfl['km'] < 5000)].copy()
print(f"Rows with valid km (<5000): {len(df_km):,} / {len(df_lfl):,} ({len(df_km)/len(df_lfl)*100:.1f}%)")
print(f"km stats: mean={df_km['km'].mean():.0f} | median={df_km['km'].median():.0f} | max={df_km['km'].max():.0f}")

# km vs freight correlation
df_km_frt = df_km[df_km['frete_item'] > 0]
corr = df_km_frt[['km','frete_item']].corr().loc['km','frete_item']
print(f"Correlation km vs frete_item (lines with both >0): {corr:.3f}")

# Freight per box by km bucket
df_km['km_bucket'] = pd.cut(df_km['km'], bins=[0,100,300,600,1000,5000],
                              labels=['0-100km','100-300km','300-600km','600-1000km','1000km+'])
km_agg = df_km.groupby('km_bucket').agg(
    lines=('net_rev','count'),
    net_rev=('net_rev','sum'),
    freight=('frete_item','sum'),
    cx360=('CX360_IND','sum')
).reset_index()
km_agg['freight_per_box'] = km_agg['freight'] / km_agg['cx360'].replace(0, np.nan)
km_agg['freight_pct_rev'] = km_agg['freight'] / km_agg['net_rev'].abs().replace(0, np.nan) * 100
print("\nFreight by distance bucket:")
print(km_agg.to_string(index=False))

# State-level freight analysis
state_frt = df_lfl.groupby('Estado').agg(
    net_rev=('net_rev','sum'),
    gross_sale=('gross_sale','sum'),
    freight=('frete_item','sum'),
    cx360=('CX360_IND','sum'),
    avg_km=('km', lambda x: x[x.between(0,5000)].mean())
).reset_index()
state_frt['freight_pct_gross'] = state_frt['freight'] / state_frt['gross_sale'].replace(0,np.nan) * 100
state_frt['freight_per_box'] = state_frt['freight'] / state_frt['cx360'].replace(0,np.nan)
state_frt = state_frt[state_frt['gross_sale'] > 1e5].sort_values('freight_pct_gross', ascending=False)
print("\nTop-10 states by freight % of gross (min R$100k gross):")
print(state_frt.head(10).to_string(index=False))

# ── Freight Summary CSV ──────────────────────────────────────────────────────
frt_summary = pd.DataFrame({
    'metric': [
        'freight_total_2025', 'freight_total_2026',
        'gross_sales_2025', 'gross_sales_2026',
        'freight_pct_gross_2025', 'freight_pct_gross_2026',
        'avg_freight_per_invoice_2025', 'avg_freight_per_invoice_2026',
        'avg_freight_per_box_2025', 'avg_freight_per_box_2026',
        'null_carrier_pct_2025', 'null_carrier_pct_2026',
    ],
    'value': [
        frt25, frt26,
        frt_gross25, frt_gross26,
        frt25/frt_gross25*100, frt26/frt_gross26*100,
        avg25, avg26,
        frt25/cx25, frt26/cx26,
        null_carrier_25, null_carrier_26,
    ]
})
frt_summary.to_csv('analysis/aggregates/ops_freight_summary.csv', index=False)
print("\nFreight summary CSV written.")

# ═══════════════════════════════════════════════════════════════════════════════
# FINAL PRINT: key numbers for MD
# ═══════════════════════════════════════════════════════════════════════════════
print("\n\n=== KEY NUMBERS FOR MARKDOWN ===")

# Reps
total_reps_active26 = (rep_yoy['net_rev_2026'].abs() > 0).sum()
print(f"\nActive reps (2026 LFL): {total_reps_active26}")

# Top-5 reps 2026
print("\nTop-10 reps 2026 LFL:")
print(rep_yoy[~rep_yoy['is_house']][['Representante','net_rev_2025','net_rev_2026','net_rev_yoy_pct',
                                      'cx360_2025','cx360_2026','customers_2026',
                                      'return_rate_2025','return_rate_2026','avg_price_box_2026']].head(10).to_string(index=False))

print(f"\nTop-10 rep concentration (excl. house): {top10_pct:.1f}%")

print("\nTop-10 branches 2026 LFL:")
print(branch_yoy[cols_show].head(10).to_string(index=False))

# Total branches active
active_b26 = (branch_yoy['net_rev_2026'].abs() > 0).sum()
print(f"\nActive branches 2026 LFL: {active_b26}")

# Declining branches
dec_branches = branch_yoy[
    (branch_yoy['net_rev_2025'] > 1e5) &
    (branch_yoy['net_rev_yoy_pct'] < -30)
]
print(f"\nBranches declining >30% YoY: {len(dec_branches)}")
print(dec_branches[['Filial','empresa','net_rev_2025','net_rev_2026','net_rev_yoy_pct']].head(10).to_string(index=False))

print("\nDone.")
