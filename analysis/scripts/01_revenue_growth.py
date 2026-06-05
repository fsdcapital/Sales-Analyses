"""
Revenue, Growth & Seasonality Analysis — Granja Faria Sales Data
Generates CSVs in analysis/aggregates/ and insights in analysis/insights/

KEY CORRECTIONS vs original draft:
- Uses RAW CX360_IND (not winsorised) to match the DATA_DICTIONARY headline anchors.
- Corrected egg-only filter: uses explicit family whitelist that includes
  PRODUTO ACABADO COMERCIAL (missed by OVO/HUEVO string search but is the
  single largest egg product family, verified via Produto names).
- Excludes FERTIL from clean commercial-egg price analysis due to Global Hatch
  unit inconsistency (CX360_IND appears to be individual eggs not 360-egg boxes).
"""
import sys, warnings
sys.path.insert(0, 'analysis')
import lib
import pandas as pd
import numpy as np
warnings.filterwarnings('ignore')

# ── Load ──────────────────────────────────────────────────────────────────────
COLS = ['Competencia', 'Tipo_NF', 'Valor_Liquido', 'CX360_IND',
        'Situacao', 'Empresa', 'Familia', 'Ramo']
df = lib.prep(lib.load(cols=COLS))

print(f"Rows after prep: {len(df):,}")
print(f"Year distribution:\n{df['ano'].value_counts().sort_index()}")

# ── CX360_IND diagnostic (do NOT winsorise — raw matches headline anchors) ───
print(f"\nCX360_IND: min={df['CX360_IND'].min():.1f}, max={df['CX360_IND'].max():.1f}")
print(f"LFL 2025 raw sum: {df[lib.lfl_mask(df) & (df['ano']==2025)]['CX360_IND'].sum()/1e6:.2f}M  (expect 11.85M)")
print(f"LFL 2026 raw sum: {df[lib.lfl_mask(df) & (df['ano']==2026)]['CX360_IND'].sum()/1e6:.2f}M  (expect 14.99M)")

# ── FLAGS ─────────────────────────────────────────────────────────────────────
# INTERCOMPANY flag
df['is_interco'] = df['Ramo'].str.upper().str.contains('INTERCOMPANY|INTER', na=False)
print(f"\nIntercompany rows: {df['is_interco'].sum():,}")

# Corrected egg filter — explicit whitelist (verified all families contain egg products)
COMMERCIAL_EGG_FAM = [
    'PRODUTO ACABADO COMERCIAL',           # Gr.Faria, Vitagema, Tamago, GlobalHatch — verified OVO products
    'PRODUTO ACABADO OVO COMERCIAL',       # Katayama, GRANJA BL ES, ASA, BL GO, Josidith
    'PRODUTO ACABADO OVO CODORNA',         # Quail eggs
    'PRODUTO ACABADO OVO PASTEURIZADO',    # Pasteurized eggs
    'PRODUTO ACABADO OVO CAIPIRA',         # Free-range eggs
    'PRODUTO ACABADO OVO DESIDRATADO',     # Dehydrated eggs
    'OVO EM PROCESSAMENTO',                # In-process eggs
    'REVENDA OVO COMERCIAL',               # Egg resale
    'PRODUTO ACABADO OVO FERTIL',          # Hatching eggs (note: Global Hatch CX360_IND unreliable)
    'PRODUCTO TERMINADO COMERCIAL',        # Uruguay commercial (Uruave — revenue=0 data issue)
    'PRODUCTO HUEVO TERMINADO (MAPLE)',    # Uruguay MAPLE
]
# Clean commercial eggs = above MINUS FERTIL (for price analysis only)
COMMERCIAL_EGG_NO_FERTIL = [f for f in COMMERCIAL_EGG_FAM if 'FERTIL' not in f]

df['is_egg_all'] = df['Familia'].isin(COMMERCIAL_EGG_FAM)
df['is_egg_no_fertil'] = df['Familia'].isin(COMMERCIAL_EGG_NO_FERTIL)
print(f"\nAll commercial egg lines: {df['is_egg_all'].sum():,} ({df['is_egg_all'].mean()*100:.1f}%)")
print(f"Egg excl. FERTIL lines: {df['is_egg_no_fertil'].sum():,}")

# ══════════════════════════════════════════════════════════════════════════════
# 1. MONTHLY NET REVENUE TIME SERIES (full window 2025-01 to 2026-05)
# ══════════════════════════════════════════════════════════════════════════════
monthly = df.groupby('ym').agg(
    net_rev=('net_rev', 'sum'),
    gross=('gross_sale', 'sum'),
    returns=('return_val', 'sum'),
    boxes=('CX360_IND', 'sum')   # raw CX360_IND
).reset_index()
monthly = monthly.sort_values('ym')
monthly['price_per_box'] = (monthly['net_rev'] / monthly['boxes']).where(monthly['boxes'] > 0)
monthly['net_rev_M'] = monthly['net_rev'] / 1e6
monthly['gross_M']   = monthly['gross'] / 1e6
monthly['returns_M'] = monthly['returns'] / 1e6

print("\n── Monthly Net Revenue (R$M) ──")
print(monthly[['ym', 'net_rev_M', 'gross_M', 'returns_M', 'boxes', 'price_per_box']].to_string(index=False))

monthly.to_csv('analysis/aggregates/rev_monthly.csv', index=False, float_format='%.2f')
print("Written: analysis/aggregates/rev_monthly.csv")

# ══════════════════════════════════════════════════════════════════════════════
# 2. YoY LIKE-FOR-LIKE Jan-May (four segments)
# ══════════════════════════════════════════════════════════════════════════════
lfl = df[lib.lfl_mask(df)]
lfl_ext = lfl[~lfl['is_interco']]
lfl_egg_ext = lfl_ext[lfl_ext['is_egg_no_fertil']]  # cleanest commercial eggs for price analysis

def yoy_summary(frame, label):
    g = frame.groupby('ano').agg(
        net_rev=('net_rev', 'sum'),
        gross=('gross_sale', 'sum'),
        returns=('return_val', 'sum'),
        boxes=('CX360_IND', 'sum')
    )
    g['price_per_box'] = g['net_rev'] / g['boxes']
    if 2025 in g.index and 2026 in g.index:
        rv = (g.loc[2026, 'net_rev'] - g.loc[2025, 'net_rev']) / abs(g.loc[2025, 'net_rev'])
        vv = (g.loc[2026, 'boxes'] - g.loc[2025, 'boxes']) / abs(g.loc[2025, 'boxes'])
        pp = (g.loc[2026, 'price_per_box'] - g.loc[2025, 'price_per_box']) / abs(g.loc[2025, 'price_per_box'])
        print(f"\n── YoY LFL [{label}] ──")
        print(f"  Net rev 2025: R${g.loc[2025,'net_rev']/1e6:.1f}M  → 2026: R${g.loc[2026,'net_rev']/1e6:.1f}M  ({rv:+.1%})")
        print(f"  Boxes   2025: {g.loc[2025,'boxes']/1e6:.2f}M  → 2026: {g.loc[2026,'boxes']/1e6:.2f}M  ({vv:+.1%})")
        print(f"  Price/box 2025: R${g.loc[2025,'price_per_box']:.2f} → 2026: R${g.loc[2026,'price_per_box']:.2f} ({pp:+.1%})")
    return g

g_all  = yoy_summary(lfl,          'All (raw CX360, incl. interco)')
g_ext  = yoy_summary(lfl_ext,      'External (excl. interco)')
g_egg  = yoy_summary(lfl_egg_ext,  'Egg-only External (excl. FERTIL)')

# Save YoY table
def build_yoy_rows(g, label):
    rows = []
    for yr in [2025, 2026]:
        if yr in g.index:
            rows.append({
                'segment': label, 'ano': yr,
                'net_rev': g.loc[yr, 'net_rev'], 'gross': g.loc[yr, 'gross'],
                'returns': g.loc[yr, 'returns'], 'boxes': g.loc[yr, 'boxes'],
                'price_per_box': g.loc[yr, 'price_per_box']
            })
    return rows

yoy_rows = []
for g, lbl in [
    (g_all,  'All'),
    (g_ext,  'External_excl_interco'),
    (g_egg,  'Egg_only_External_corrected'),
]:
    yoy_rows.extend(build_yoy_rows(g, lbl))

yoy_df = pd.DataFrame(yoy_rows)
yoy_df.to_csv('analysis/aggregates/rev_yoy_lfl.csv', index=False, float_format='%.2f')
print("\nWritten: analysis/aggregates/rev_yoy_lfl.csv")

# ══════════════════════════════════════════════════════════════════════════════
# 3. PRICE-VOLUME DECOMPOSITION
# ══════════════════════════════════════════════════════════════════════════════
print("\n── Price-Volume Decomposition ──")
decomp_rows = []
for label, g in [
    ('All_raw_CX360', g_all),
    ('External_excl_interco', g_ext),
    ('Egg_only_External_corrected', g_egg),
]:
    if 2025 in g.index and 2026 in g.index:
        R25, R26 = g.loc[2025, 'net_rev'], g.loc[2026, 'net_rev']
        V25, V26 = g.loc[2025, 'boxes'], g.loc[2026, 'boxes']
        P25, P26 = g.loc[2025, 'price_per_box'], g.loc[2026, 'price_per_box']
        dV, dP = V26 - V25, P26 - P25
        vol_eff, price_eff = dV * P25, dP * V26
        tot = R26 - R25
        print(f"\n  [{label}]")
        print(f"    Rev: R${R25/1e6:.1f}M → R${R26/1e6:.1f}M = {tot/1e6:+.1f}M ({tot/R25:+.1%})")
        print(f"    Vol effect (at P25): R${vol_eff/1e6:+.1f}M | Price effect (at V26): R${price_eff/1e6:+.1f}M")
        decomp_rows.append({
            'segment': label,
            'rev_2025_M': R25/1e6, 'rev_2026_M': R26/1e6,
            'rev_chg_M': tot/1e6, 'rev_chg_pct': tot/R25*100,
            'boxes_2025_M': V25/1e6, 'boxes_2026_M': V26/1e6,
            'vol_chg_pct': dV/V25*100,
            'price_2025': P25, 'price_2026': P26, 'price_chg_pct': dP/P25*100,
            'vol_effect_M': vol_eff/1e6, 'price_effect_M': price_eff/1e6,
            'interaction_M': (tot - vol_eff - price_eff)/1e6
        })

pd.DataFrame(decomp_rows).to_csv(
    'analysis/aggregates/rev_price_volume_decomp.csv', index=False, float_format='%.4f')
print("\nWritten: analysis/aggregates/rev_price_volume_decomp.csv")

# ══════════════════════════════════════════════════════════════════════════════
# 4. SEASONALITY (2025 full year)
# ══════════════════════════════════════════════════════════════════════════════
seas = df[df['ano'] == 2025].groupby('mes').agg(
    net_rev=('net_rev', 'sum'),
    gross=('gross_sale', 'sum'),
    returns=('return_val', 'sum'),
    boxes=('CX360_IND', 'sum')
).reset_index()
seas['price_per_box'] = seas['net_rev'] / seas['boxes']
seas['net_rev_M'] = seas['net_rev'] / 1e6
avg = seas['net_rev_M'].mean()
seas['vs_avg_pct'] = (seas['net_rev_M'] - avg) / avg * 100

print("\n── 2025 Monthly Seasonality ──")
print(seas[['mes', 'net_rev_M', 'boxes', 'price_per_box', 'vs_avg_pct']].to_string(index=False))

peak   = seas.loc[seas['net_rev_M'].idxmax(), 'mes']
trough = seas.loc[seas['net_rev_M'].idxmin(), 'mes']
print(f"\n  Peak month: {peak} = R${seas.loc[seas['mes']==peak,'net_rev_M'].values[0]:.1f}M ({seas.loc[seas['mes']==peak,'vs_avg_pct'].values[0]:+.1f}% vs avg)")
print(f"  Trough month: {trough} = R${seas.loc[seas['mes']==trough,'net_rev_M'].values[0]:.1f}M ({seas.loc[seas['mes']==trough,'vs_avg_pct'].values[0]:+.1f}% vs avg)")
print(f"  Peak/Trough ratio: {seas['net_rev_M'].max()/seas['net_rev_M'].min():.2f}x")

# ══════════════════════════════════════════════════════════════════════════════
# 5. PER-COMPANY MONTHLY + YoY LFL
# ══════════════════════════════════════════════════════════════════════════════
co_monthly = df.groupby(['Empresa', 'ym', 'ano', 'mes']).agg(
    net_rev=('net_rev', 'sum'),
    gross=('gross_sale', 'sum'),
    returns=('return_val', 'sum'),
    boxes=('CX360_IND', 'sum')
).reset_index()
co_monthly['price_per_box'] = (co_monthly['net_rev'] / co_monthly['boxes']).where(co_monthly['boxes'] > 0)
co_monthly.to_csv('analysis/aggregates/rev_by_company_month.csv', index=False, float_format='%.2f')
print("\nWritten: analysis/aggregates/rev_by_company_month.csv")

# YoY per company (LFL)
co_lfl = co_monthly[co_monthly['mes'].between(1, 5)]
co_yoy = co_lfl.groupby(['Empresa', 'ano']).agg(
    net_rev=('net_rev', 'sum'),
    gross=('gross', 'sum'),
    returns=('returns', 'sum'),
    boxes=('boxes', 'sum')
).reset_index()
co_yoy_wide = co_yoy.pivot(index='Empresa', columns='ano',
                            values=['net_rev', 'gross', 'returns', 'boxes'])
co_yoy_wide.columns = [f"{m}_{y}" for m, y in co_yoy_wide.columns]
co_yoy_wide = co_yoy_wide.reset_index()
if 'net_rev_2025' in co_yoy_wide.columns and 'net_rev_2026' in co_yoy_wide.columns:
    co_yoy_wide['rev_2025_M']  = co_yoy_wide['net_rev_2025'] / 1e6
    co_yoy_wide['rev_2026_M']  = co_yoy_wide['net_rev_2026'] / 1e6
    co_yoy_wide['rev_chg_pct'] = ((co_yoy_wide['net_rev_2026'] - co_yoy_wide['net_rev_2025'])
                                   / co_yoy_wide['net_rev_2025'].abs() * 100)
    co_yoy_wide['rev_chg_M']   = (co_yoy_wide['net_rev_2026'] - co_yoy_wide['net_rev_2025']) / 1e6
if 'boxes_2025' in co_yoy_wide.columns and 'boxes_2026' in co_yoy_wide.columns:
    co_yoy_wide['vol_chg_pct'] = ((co_yoy_wide['boxes_2026'] - co_yoy_wide['boxes_2025'])
                                   / co_yoy_wide['boxes_2025'].abs() * 100)
co_yoy_wide.to_csv('analysis/aggregates/rev_by_company_yoy.csv', index=False, float_format='%.2f')

print("\n── Company YoY LFL ──")
cols_show = ['Empresa', 'rev_2025_M', 'rev_2026_M', 'rev_chg_pct', 'rev_chg_M', 'vol_chg_pct']
cols_avail = [c for c in cols_show if c in co_yoy_wide.columns]
print(co_yoy_wide[cols_avail].sort_values('rev_2025_M', ascending=False).to_string(index=False))
print("\nWritten: analysis/aggregates/rev_by_company_yoy.csv")

# ══════════════════════════════════════════════════════════════════════════════
# 6. MOMENTUM & RUN-RATE (LABELED AS ESTIMATES)
# ══════════════════════════════════════════════════════════════════════════════
recent_months = [3, 4, 5]
df_r26 = df[(df['ano'] == 2026) & (df['mes'].isin(recent_months))]
df_r25 = df[(df['ano'] == 2025) & (df['mes'].isin(recent_months))]
r26 = df_r26['net_rev'].sum(); r25 = df_r25['net_rev'].sum()
v26 = df_r26['CX360_IND'].sum(); v25 = df_r25['CX360_IND'].sum()

jan_apr_rev = df[(df['ano'] == 2026) & (df['mes'].between(1, 4))]['net_rev'].sum()
ann_jan_apr = jan_apr_rev / 4 * 12

mar_apr_rev = df[(df['ano'] == 2026) & (df['mes'].isin([3, 4]))]['net_rev'].sum()
ann_mar_apr = mar_apr_rev / 2 * 12

print(f"\n── Momentum ──")
print(f"  Mar-May 2026: R${r26/1e6:.1f}M | Mar-May 2025: R${r25/1e6:.1f}M | YoY: {(r26-r25)/r25:+.1%}")
print(f"  Vol YoY: {(v26-v25)/v25:+.1%}")
print(f"  Ann. est. (Jan-Apr ×3, ESTIMATE): R${ann_jan_apr/1e6:.0f}M")
print(f"  Ann. est. (Mar-Apr ×6, ESTIMATE): R${ann_mar_apr/1e6:.0f}M")
print(f"  2025 actual full year: R${df[df['ano']==2025]['net_rev'].sum()/1e6:.1f}M")

may26_rev = df[(df['ano'] == 2026) & (df['mes'] == 5)]['net_rev'].sum()
may25_rev = df[(df['ano'] == 2025) & (df['mes'] == 5)]['net_rev'].sum()
print(f"\n  May 2026: R${may26_rev/1e6:.1f}M vs May 2025: R${may25_rev/1e6:.1f}M = {may26_rev/may25_rev:.1%} (PARTIAL MONTH)")

momentum = pd.DataFrame([{
    'recent_months': '2026-03 to 2026-05',
    'rev_2026_3m_M': r26/1e6, 'rev_2025_same_M': r25/1e6,
    'rev_yoy_3m_pct': (r26-r25)/r25*100,
    'vol_2026_3m_M': v26/1e6, 'vol_2025_same_M': v25/1e6,
    'vol_yoy_3m_pct': (v26-v25)/v25*100,
    'ytd_2026_M': df[df['ano']==2026]['net_rev'].sum()/1e6,
    'n_months_obs': 5,
    'ann_jan_apr_M_ESTIMATE': ann_jan_apr/1e6,
    'ann_mar_apr_M_ESTIMATE': ann_mar_apr/1e6,
    'full_2025_actual_M': df[df['ano']==2025]['net_rev'].sum()/1e6
}])
momentum.to_csv('analysis/aggregates/rev_momentum.csv', index=False, float_format='%.1f')
print("\nWritten: analysis/aggregates/rev_momentum.csv")

# ══════════════════════════════════════════════════════════════════════════════
# 7. VALIDATION — anchor to DATA_DICTIONARY headline numbers
# ══════════════════════════════════════════════════════════════════════════════
print("\n── VALIDATION ──")
print(f"  LFL 2025 net rev: R${lfl[lfl['ano']==2025]['net_rev'].sum()/1e6:.1f}M  (expect 1,279.3M)")
print(f"  LFL 2026 net rev: R${lfl[lfl['ano']==2026]['net_rev'].sum()/1e6:.1f}M  (expect 995.6M)")
print(f"  Full 2025 net rev: R${df[df['ano']==2025]['net_rev'].sum()/1e6:.1f}M  (expect 2,787.3M)")
print(f"  LFL 2025 raw CX360: {lfl[lfl['ano']==2025]['CX360_IND'].sum()/1e6:.2f}M  (expect 11.85M)")
print(f"  LFL 2026 raw CX360: {lfl[lfl['ano']==2026]['CX360_IND'].sum()/1e6:.2f}M  (expect 14.99M)")

print("\nDone. All CSVs written to analysis/aggregates/")
