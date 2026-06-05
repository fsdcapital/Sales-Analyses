# Granja Faria — Análise de Vendas 2025–2026

Análise profunda e **dashboard interativo** das vendas do Grupo Granja Faria (produtor de ovos),
a partir de uma base transacional de **739.831 linhas de nota fiscal × 80 colunas** (Jan/2025 – Mai/2026),
originalmente um Excel de 275 MB no Google Drive.

## 🥚 A história central
No acumulado **Jan–Mai (like-for-like)**, o volume cresceu **+26%** mas a receita líquida caiu **−22%**
(R$ 1,28 bi → R$ 996 mi), porque o **preço por caixa de ovo comercial despencou ~41%** (R$ 213 → R$ 126)
num cenário de excesso de oferta no mercado brasileiro. Não é perda de clientes — é um **choque de preço de
commodity**. As defesas que funcionam: **mix** (subprodutos de maior valor: ovo fértil, pintos, adubo) e
**canal** (B2B com integradoras avícolas, +126%).

## 📊 O dashboard
Abra **[`dashboard/index.html`](dashboard/index.html)** em qualquer navegador (arquivo único, ~5,8 MB,
funciona offline — Plotly e o mapa do Brasil estão embutidos). 8 seções:
1. Visão Geral · 2. Crescimento & Sazonalidade · 3. Produtos & Mix · 4. Clientes & Canais ·
5. Geografia & Exportação · 6. Devoluções & Margem · 7. Representantes & Logística · 8. Síntese & Recomendações.

## 🧠 Método (múltiplos agentes)
A análise foi feita por **6 agentes especialistas em paralelo**, cada um cobrindo um tema, todos usando
definições idênticas via [`analysis/lib.py`](analysis/lib.py) e o contexto de
[`analysis/DATA_DICTIONARY.md`](analysis/DATA_DICTIONARY.md). Relatórios em
[`analysis/insights/`](analysis/insights/); dados agregados (que alimentam o dashboard) em
[`analysis/aggregates/`](analysis/aggregates/).

## 🗂 Estrutura
```
analysis/
  DATA_DICTIONARY.md      # contexto de negócio, convenções, ressalvas
  lib.py                  # métricas padronizadas (receita líq., devolução, like-for-like…)
  insights/01..06_*.md    # 6 relatórios dos agentes
  aggregates/*.csv        # tabelas agregadas (fonte do dashboard)
  scripts/*.py            # scripts de cada agente
dashboard/
  dashlib.py              # tema + componentes
  build.py                # monta o dashboard a partir dos aggregates
  assets/br_states.min.geojson
  index.html              # ⭐ dashboard final
data/                     # NÃO versionado (dados brutos sensíveis) — ver .gitignore
```

## ▶️ Reproduzir
```bash
pip install pandas python-calamine pyarrow openpyxl plotly
# 1) baixar o xlsx do Drive para data/sales.xlsx (arquivo compartilhado por link)
python3 data/convert.py        # xlsx -> data/sales.parquet (29 MB)
python3 analysis/profile.py    # perfil dos dados
# 2) (re)rodar os scripts dos agentes em analysis/scripts/*.py -> analysis/aggregates/
python3 dashboard/build.py     # -> dashboard/index.html
```

## ⚠️ Ressalvas principais
- **2026 é parcial (Jan–Mai)** → toda comparação é like-for-like Jan–Mai. Maio/2026 parece incompleto.
- **Uruguai (Uruave):** receita real (~R$ 311 mi) está em `Valor_Bruto_Total`, não em `Valor_Liquido` (=0).
- **ASA e Josidith** foram absorvidas pela Gr. Faria em meados de 2025 (ajustar comparações por empresa).
- Preço/caixa acionável é o do **ovo comercial (R$ 126)**; o "todos os produtos" mistura unidades.
