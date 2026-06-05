import pandas as pd, numpy as np, json, sys
pd.set_option('display.width', 200); pd.set_option('display.max_columns', 100)
df = pd.read_parquet("data/sales.parquet")
out = []
def p(*a):
    s = " ".join(str(x) for x in a)
    out.append(s); print(s, flush=True)

p("="*80); p("SHAPE:", df.shape); p("="*80)

# 1. dtypes + null %
p("\n### COLUMNS: dtype | non-null | null% | nunique ###")
n = len(df)
for c in df.columns:
    nn = df[c].notna().sum()
    try: nu = df[c].nunique(dropna=True)
    except Exception: nu = "?"
    p(f"  {c:30s} {str(df[c].dtype):16s} nn={nn:7d} null%={100*(n-nn)/n:5.1f} nunique={nu}")

# 2. date columns range
p("\n### DATE RANGES ###")
for c in df.columns:
    if pd.api.types.is_datetime64_any_dtype(df[c]):
        p(f"  {c}: {df[c].min()} -> {df[c].max()}")

# 3. revenue by competencia year/month
if 'Competencia' in df.columns:
    df['_ano'] = df['Competencia'].dt.year
    df['_ym'] = df['Competencia'].dt.to_period('M').astype(str)
    p("\n### ROWS by Competencia YEAR ###")
    p(df['_ano'].value_counts().sort_index().to_string())
    p("\n### ROWS by Competencia MONTH ###")
    p(df['_ym'].value_counts().sort_index().to_string())

# 4. key categorical breakdowns
def cat(c, topn=15):
    if c in df.columns:
        p(f"\n### {c} (nunique={df[c].nunique()}) top{topn} ###")
        p(df[c].value_counts(dropna=False).head(topn).to_string())
for c in ['Tipo_NF','tipo','Situacao','Cod_Situacao','Empresa','Filial','Ramo','Grupo','Pais','Estado','Familia','Nome_Marca','UN_Faturada','Embalagem','Agrupamento','Derivacao']:
    cat(c)

# high-cardinality
for c in ['Cliente_Fornecedor','Produto','Representante','Cidade','nome_transportadora']:
    if c in df.columns:
        p(f"\n### {c}: nunique={df[c].nunique()} | top10 by count ###")
        p(df[c].value_counts().head(10).to_string())

# 5. numeric summaries (value/qty cols)
numcols = ['Preco_UN','Qtd_Faturada','Preco_Faturado','Valor_Bruto','Valor_Desconto','Valor_Liquido',
           'Perc_Desconto','Valor_Icms','Valor_Pis','Valor_Cofins','CX_360','CX360_IND','Valor_Bruto_Total',
           'frete_item','km','Qtde_Nova','VlrCnv2_der']
numcols = [c for c in numcols if c in df.columns]
p("\n### NUMERIC SUMMARY ###")
p(df[numcols].describe().T.to_string())

# 6. revenue by year (Valor_Liquido)
if 'Valor_Liquido' in df.columns and '_ano' in df.columns:
    p("\n### Valor_Liquido SUM by year ###")
    p(df.groupby('_ano')['Valor_Liquido'].agg(['sum','mean','count']).to_string())
    p("\n### Valor_Liquido SUM by Tipo_NF x year ###")
    p(df.pivot_table(index='Tipo_NF', columns='_ano', values='Valor_Liquido', aggfunc='sum').to_string())

with open("analysis/profile_report.txt","w") as f:
    f.write("\n".join(out))
p("\n[saved analysis/profile_report.txt]")
