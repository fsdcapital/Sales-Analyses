"""Shared metrics library for the Granja Faria sales analysis.
ALL agents must import this to guarantee consistent definitions.

Headline conventions (validated):
- Net revenue = sum(Valor_Liquido). Returns (NF Devolucao) already carry NEGATIVE Valor_Liquido.
- Gross sales = sum(Valor_Liquido) restricted to Tipo_NF == 'NF Venda'.
- Returns value (positive magnitude) = -sum(Valor_Liquido) for Tipo_NF == 'NF Devolucao'.
- Return rate = returns_value / gross_sales.
- Period coverage: Competencia 2025-01 .. 2026-05 (2026 is PARTIAL: Jan-May).
  => For YoY, use LIKE-FOR-LIKE Jan-May (months 1..5).
- Drafts: Situacao == 'Digitada' (31 rows) are dropped.
- Egg-equivalent volume: CX360_IND = boxes of 360 eggs (industry standard). Use for egg lines.
"""
import pandas as pd, numpy as np

PARQUET = "data/sales.parquet"

# Brazilian region map
UF2REGION = {
 'AC':'Norte','AP':'Norte','AM':'Norte','PA':'Norte','RO':'Norte','RR':'Norte','TO':'Norte',
 'AL':'Nordeste','BA':'Nordeste','CE':'Nordeste','MA':'Nordeste','PB':'Nordeste','PE':'Nordeste','PI':'Nordeste','RN':'Nordeste','SE':'Nordeste',
 'DF':'Centro-Oeste','GO':'Centro-Oeste','MT':'Centro-Oeste','MS':'Centro-Oeste',
 'ES':'Sudeste','MG':'Sudeste','RJ':'Sudeste','SP':'Sudeste',
 'PR':'Sul','RS':'Sul','SC':'Sul',
 'EX':'Exterior'}

def load(cols=None):
    return pd.read_parquet(PARQUET, columns=cols)

def prep(df):
    """Standard cleaning + derived columns. Input must contain at least the columns used here."""
    df = df.copy()
    if 'Situacao' in df.columns:
        df = df[df['Situacao'] != 'Digitada']
    if 'Competencia' in df.columns:
        df = df[(df['Competencia'] >= '2025-01-01') & (df['Competencia'] < '2026-06-01')]
        df['ano'] = df['Competencia'].dt.year
        df['mes'] = df['Competencia'].dt.month
        df['ym']  = df['Competencia'].dt.to_period('M').astype(str)
    if 'Tipo_NF' in df.columns:
        df['is_return'] = df['Tipo_NF'].eq('NF Devolução')
        df['is_sale']   = df['Tipo_NF'].eq('NF Venda')
    if 'Valor_Liquido' in df.columns:
        df['net_rev'] = df['Valor_Liquido']             # signed (returns negative)
        if 'Tipo_NF' in df.columns:
            df['gross_sale'] = np.where(df['Tipo_NF'].eq('NF Venda'), df['Valor_Liquido'], 0.0)
            df['return_val'] = np.where(df['Tipo_NF'].eq('NF Devolução'), -df['Valor_Liquido'], 0.0)
    if 'Estado' in df.columns:
        df['Regiao'] = df['Estado'].map(UF2REGION).fillna('Outros')
    return df

def lfl_mask(df):
    """Like-for-like Jan-May mask (months 1..5), for fair YoY 2025 vs 2026."""
    return df['mes'].between(1, 5)

def kpis(df):
    """Return a dict of headline KPIs for a prepped frame."""
    g = df.groupby('ano')
    out = {}
    out['net_rev_by_year'] = g['net_rev'].sum().to_dict()
    out['gross_by_year']   = g['gross_sale'].sum().to_dict()
    out['returns_by_year'] = g['return_val'].sum().to_dict()
    out['lines_by_year']   = g.size().to_dict()
    return out
