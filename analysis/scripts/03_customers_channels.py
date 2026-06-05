"""
03_customers_channels.py
Customers, Channels & Concentration analysis for Granja Faria sales data.
Outputs:
  analysis/aggregates/cust_by_channel_yoy.csv
  analysis/aggregates/cust_top_groups_yoy.csv
  analysis/aggregates/cust_concentration.csv
  analysis/aggregates/cust_base_dynamics.csv
  analysis/insights/03_customers_channels.md
"""
import sys, os
sys.path.insert(0, 'analysis')
import lib
import pandas as pd
import numpy as np

# ── Load & prep ────────────────────────────────────────────────────────────────
df = lib.prep(lib.load())
lfl = lib.lfl_mask(df)
df_lfl = df[lfl].copy()

# ── Helpers ────────────────────────────────────────────────────────────────────
def fmt_m(x): return f"R${x/1e6:.1f}M"
def fmt_pct(x): return f"{x*100:.1f}%"

# ── CHANNEL (Ramo) analysis ────────────────────────────────────────────────────
# External only: exclude INTERCOMPANY
df_ext = df_lfl[df_lfl['Ramo'] != 'INTERCOMPANY'].copy()
df_ic  = df_lfl[df_lfl['Ramo'] == 'INTERCOMPANY'].copy()

# Revenue + volume by channel by year
chan_grp = df_ext.groupby(['Ramo','ano']).agg(
    net_rev=('net_rev','sum'),
    gross_sale=('gross_sale','sum'),
    return_val=('return_val','sum'),
    cx360=('CX360_IND','sum'),
    n_invoices=('Nota','nunique'),
    n_customers=('Cod_Cli_For','nunique'),
).reset_index()

# Pivot to wide for YoY
chan_25 = chan_grp[chan_grp['ano']==2025].set_index('Ramo')
chan_26 = chan_grp[chan_grp['ano']==2026].set_index('Ramo')

chan_yoy = pd.DataFrame({
    'net_rev_2025': chan_25['net_rev'],
    'net_rev_2026': chan_26['net_rev'],
    'gross_2025': chan_25['gross_sale'],
    'gross_2026': chan_26['gross_sale'],
    'cx360_2025': chan_25['cx360'],
    'cx360_2026': chan_26['cx360'],
    'n_invoices_2025': chan_25['n_invoices'],
    'n_invoices_2026': chan_26['n_invoices'],
    'n_customers_2025': chan_25['n_customers'],
    'n_customers_2026': chan_26['n_customers'],
}).fillna(0)

chan_yoy['net_rev_yoy_pct'] = (chan_yoy['net_rev_2026'] - chan_yoy['net_rev_2025']) / chan_yoy['net_rev_2025'].replace(0, np.nan)
chan_yoy['cx360_yoy_pct'] = (chan_yoy['cx360_2026'] - chan_yoy['cx360_2025']) / chan_yoy['cx360_2025'].replace(0, np.nan)
chan_yoy['avg_price_2025'] = chan_yoy['gross_2025'] / chan_yoy['cx360_2025'].replace(0, np.nan)
chan_yoy['avg_price_2026'] = chan_yoy['gross_2026'] / chan_yoy['cx360_2026'].replace(0, np.nan)
chan_yoy['price_yoy_pct'] = (chan_yoy['avg_price_2026'] - chan_yoy['avg_price_2025']) / chan_yoy['avg_price_2025'].replace(0, np.nan)
chan_yoy['share_2025'] = chan_yoy['net_rev_2025'] / chan_yoy['net_rev_2025'].sum()
chan_yoy['share_2026'] = chan_yoy['net_rev_2026'] / chan_yoy['net_rev_2026'].sum()
chan_yoy = chan_yoy.sort_values('net_rev_2026', ascending=False).reset_index()

# Intercompany summary
ic_25 = df_ic[df_ic['ano']==2025]['net_rev'].sum()
ic_26 = df_ic[df_ic['ano']==2026]['net_rev'].sum()

chan_yoy.to_csv('analysis/aggregates/cust_by_channel_yoy.csv', index=False)
print("cust_by_channel_yoy.csv written")

# ── CUSTOMER GROUP (chain) analysis ───────────────────────────────────────────
grp = df_ext.groupby(['Grupo','ano']).agg(
    net_rev=('net_rev','sum'),
    n_customers=('Cod_Cli_For','nunique'),
    n_invoices=('Nota','nunique'),
).reset_index()

g25 = grp[grp['ano']==2025].groupby('Grupo').agg({'net_rev':'sum','n_customers':'sum','n_invoices':'sum'})
g26 = grp[grp['ano']==2026].groupby('Grupo').agg({'net_rev':'sum','n_customers':'sum','n_invoices':'sum'})

# use outer join to capture all groups
top_groups = g25.join(g26, how='outer', lsuffix='_2025', rsuffix='_2026').fillna(0)

top_groups['net_rev_yoy_pct'] = (top_groups['net_rev_2026'] - top_groups['net_rev_2025']) / top_groups['net_rev_2025'].replace(0, np.nan)
top_groups['rev_delta'] = top_groups['net_rev_2026'] - top_groups['net_rev_2025']

# Sort by 2026 revenue
top_groups = top_groups.sort_values('net_rev_2026', ascending=False).reset_index()
top20 = top_groups.head(20).copy()
top20.to_csv('analysis/aggregates/cust_top_groups_yoy.csv', index=False)
print("cust_top_groups_yoy.csv written")

# ── CUSTOMER CONCENTRATION ─────────────────────────────────────────────────────
# At individual customer level (Cod_Cli_For)
cust_rev = df_ext.groupby(['Cod_Cli_For','Cliente_Fornecedor','ano'])['net_rev'].sum().reset_index()
cust_25  = cust_rev[cust_rev['ano']==2025].sort_values('net_rev', ascending=False)
cust_26  = cust_rev[cust_rev['ano']==2026].sort_values('net_rev', ascending=False)

def concentration_metrics(rev_series, label):
    rev = rev_series[rev_series > 0].values
    total = rev.sum()
    n = len(rev)
    top1  = rev[0]/total if n>=1 else np.nan
    top5  = rev[:5].sum()/total if n>=5 else np.nan
    top10 = rev[:10].sum()/total if n>=10 else np.nan
    top20 = rev[:20].sum()/total if n>=20 else np.nan
    hhi   = np.sum((rev/total)**2)
    return {
        'period': label,
        'n_customers': n,
        'total_net_rev': total,
        'top1_share': top1,
        'top5_share': top5,
        'top10_share': top10,
        'top20_share': top20,
        'hhi': hhi,
        'top1_name': rev_series.index[0] if n>=1 else None,
    }

# Group-level concentration
grp_rev25 = top_groups.set_index('Grupo')['net_rev_2025'].sort_values(ascending=False)
grp_rev26 = top_groups.set_index('Grupo')['net_rev_2026'].sort_values(ascending=False)

conc_rows = []
# Individual customer
cust_25_idx = cust_25.set_index('Cliente_Fornecedor')['net_rev']
cust_26_idx = cust_26.set_index('Cliente_Fornecedor')['net_rev']
conc_rows.append({**concentration_metrics(cust_25_idx, '2025_lfl_customers'), 'level':'customer'})
conc_rows.append({**concentration_metrics(cust_26_idx, '2026_lfl_customers'), 'level':'customer'})
# Group level
conc_rows.append({**concentration_metrics(grp_rev25, '2025_lfl_groups'), 'level':'group'})
conc_rows.append({**concentration_metrics(grp_rev26, '2026_lfl_groups'), 'level':'group'})

conc_df = pd.DataFrame(conc_rows)
conc_df.to_csv('analysis/aggregates/cust_concentration.csv', index=False)
print("cust_concentration.csv written")

# ── CUSTOMER BASE DYNAMICS ─────────────────────────────────────────────────────
# Distinct active customers by period
cust_rev_all = df_ext.groupby(['Cod_Cli_For','Cliente_Fornecedor','ano'])['net_rev'].sum().reset_index()
set25 = set(cust_rev_all[cust_rev_all['ano']==2025]['Cod_Cli_For'])
set26 = set(cust_rev_all[cust_rev_all['ano']==2026]['Cod_Cli_For'])

new_custs     = set26 - set25
lost_custs    = set25 - set26
retained_custs = set25 & set26

def cohort_rev(cust_set, year_df):
    return year_df[year_df['Cod_Cli_For'].isin(cust_set)]['net_rev'].sum()

c26 = cust_rev_all[cust_rev_all['ano']==2026]
c25 = cust_rev_all[cust_rev_all['ano']==2025]

dynamics = pd.DataFrame([
    {
        'cohort': 'retained',
        'n_customers_2025': len(retained_custs),
        'n_customers_2026': len(retained_custs),
        'net_rev_2025': cohort_rev(retained_custs, c25),
        'net_rev_2026': cohort_rev(retained_custs, c26),
    },
    {
        'cohort': 'new_2026',
        'n_customers_2025': 0,
        'n_customers_2026': len(new_custs),
        'net_rev_2025': 0,
        'net_rev_2026': cohort_rev(new_custs, c26),
    },
    {
        'cohort': 'lost_in_2026',
        'n_customers_2025': len(lost_custs),
        'n_customers_2026': 0,
        'net_rev_2025': cohort_rev(lost_custs, c25),
        'net_rev_2026': 0,
    },
])
dynamics['rev_change'] = dynamics['net_rev_2026'] - dynamics['net_rev_2025']
dynamics['n_change']   = dynamics['n_customers_2026'] - dynamics['n_customers_2025']

# Also compute per-customer and per-invoice averages
total_rev_25_ext = c25['net_rev'].sum()
total_rev_26_ext = c26['net_rev'].sum()
total_custs_25 = len(set25)
total_custs_26 = len(set26)

inv25 = df_ext[df_ext['ano']==2025]['Nota'].nunique()
inv26 = df_ext[df_ext['ano']==2026]['Nota'].nunique()

print(f"\n--- Base KPIs ---")
print(f"Active customers 2025: {total_custs_25}, 2026: {total_custs_26}, change: {total_custs_26-total_custs_25} ({(total_custs_26/total_custs_25-1)*100:.1f}%)")
print(f"New 2026: {len(new_custs)}, Lost: {len(lost_custs)}, Retained: {len(retained_custs)}")
print(f"Net rev ext 2025: {fmt_m(total_rev_25_ext)}, 2026: {fmt_m(total_rev_26_ext)}")
print(f"Avg rev/customer 2025: {fmt_m(total_rev_25_ext/total_custs_25)}, 2026: {fmt_m(total_rev_26_ext/total_custs_26)}")
print(f"Unique invoices 2025: {inv25}, 2026: {inv26}")
print(f"Avg rev/invoice 2025: R${total_rev_25_ext/inv25:,.0f}, 2026: R${total_rev_26_ext/inv26:,.0f}")

summary_row = pd.DataFrame([{
    'metric': 'total_active_customers', 'val_2025': total_custs_25, 'val_2026': total_custs_26,
    'change': total_custs_26-total_custs_25, 'pct_change': (total_custs_26/total_custs_25-1)
},{
    'metric': 'new_customers_2026', 'val_2025': 0, 'val_2026': len(new_custs), 'change': len(new_custs), 'pct_change': np.nan
},{
    'metric': 'lost_customers_2026', 'val_2025': len(lost_custs), 'val_2026': 0, 'change': -len(lost_custs), 'pct_change': np.nan
},{
    'metric': 'retained_customers', 'val_2025': len(retained_custs), 'val_2026': len(retained_custs), 'change': 0, 'pct_change': np.nan
},{
    'metric': 'avg_rev_per_customer_R$', 'val_2025': total_rev_25_ext/total_custs_25, 'val_2026': total_rev_26_ext/total_custs_26,
    'change': total_rev_26_ext/total_custs_26 - total_rev_25_ext/total_custs_25,
    'pct_change': (total_rev_26_ext/total_custs_26)/(total_rev_25_ext/total_custs_25)-1
},{
    'metric': 'n_unique_invoices', 'val_2025': inv25, 'val_2026': inv26,
    'change': inv26-inv25, 'pct_change': (inv26/inv25-1)
},{
    'metric': 'avg_rev_per_invoice_R$', 'val_2025': total_rev_25_ext/inv25, 'val_2026': total_rev_26_ext/inv26,
    'change': total_rev_26_ext/inv26 - total_rev_25_ext/inv25,
    'pct_change': (total_rev_26_ext/inv26)/(total_rev_25_ext/inv25)-1
}])
dynamics_full = pd.concat([dynamics, summary_row], ignore_index=True)
dynamics_full.to_csv('analysis/aggregates/cust_base_dynamics.csv', index=False)
print("cust_base_dynamics.csv written")

# ── PRINT DETAILED FINDINGS ────────────────────────────────────────────────────
print("\n=== CHANNEL YOY ===")
for _, r in chan_yoy.iterrows():
    print(f"  {r['Ramo']:20s}  2025={fmt_m(r['net_rev_2025'])}  2026={fmt_m(r['net_rev_2026'])}  YoY={fmt_pct(r['net_rev_yoy_pct']) if not pd.isna(r['net_rev_yoy_pct']) else 'N/A'}  AvgPx25=R${r['avg_price_2025']:.0f}  AvgPx26=R${r['avg_price_2026']:.0f}")
print(f"\n  INTERCOMPANY 2025: {fmt_m(ic_25)}  2026: {fmt_m(ic_26)}")

print("\n=== TOP 20 CUSTOMER GROUPS ===")
for _, r in top20.iterrows():
    yoy = fmt_pct(r['net_rev_yoy_pct']) if not pd.isna(r['net_rev_yoy_pct']) else 'NEW'
    print(f"  {r['Grupo']:40s}  2025={fmt_m(r['net_rev_2025'])}  2026={fmt_m(r['net_rev_2026'])}  YoY={yoy}  delta={fmt_m(r['rev_delta'])}")

print("\n=== CONCENTRATION (individual customers) ===")
for _, r in conc_df.iterrows():
    print(f"  {r['period']:30s}  n={r['n_customers']:,}  top1={fmt_pct(r['top1_share'])}  top10={fmt_pct(r['top10_share'])}  top20={fmt_pct(r['top20_share'])}  HHI={r['hhi']:.4f}")

print("\n=== CUSTOMER COHORT DYNAMICS ===")
for _, r in dynamics.iterrows():
    print(f"  {r['cohort']:20s}  n25={r['n_customers_2025']}  n26={r['n_customers_2026']}  rev25={fmt_m(r['net_rev_2025'])}  rev26={fmt_m(r['net_rev_2026'])}")

print("\nAll CSVs written successfully.")
