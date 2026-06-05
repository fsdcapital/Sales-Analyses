# Granja Faria — Sales Data Dictionary & Analysis Context

## What this is
Transactional **invoice line-item** data for a **group of Brazilian egg-producer companies**
("Gr. Faria" / Granja Faria and affiliates). One line = one product line on one fiscal note (NF).
File: `data/sales.parquet` (739,831 rows × 80 cols; converted from a 275MB xlsx, sheet `Consulta1`).
Load it with the shared lib: `import sys; sys.path.insert(0,'analysis'); import lib; df = lib.prep(lib.load())`.

## Business
Products: chicken eggs by size/color/brand (commercial, caipira/free-range, organic, omega-enriched,
quail/codorna, pasteurized, fertile/hatching) **plus byproducts**: manure/fertilizer (ESTERCO/ADUBO),
day-old chicks (PINTO), packaging (EMBALAGENS). Channels: retail, wholesale, foodservice, B2B, CEASA
(public markets), export. Sells to big Brazilian chains (Assaí, Mateus, Atacadão, Carrefour, Sendas/GPA).
14 companies, 84 branches/plants, ~5,300 customers, 106 sales reps, exports to 11 countries.

## Period coverage  ⚠️
`Competencia` (accrual month) spans **2025-01 .. 2026-05**.
- **2025 = full 12 months** (486,292 lines, R$2,787.3M net).
- **2026 = PARTIAL, Jan–May only** (253,506 lines, R$995.6M net). May 2026 itself looks partial.
- 2 stray rows in 2026-10/11 (data errors) — `lib.prep` already clips to <2026-06-01.
- **ALWAYS compare YoY like-for-like Jan–May (months 1..5)** — use `lib.lfl_mask(df)`. Never compare full-2025 vs partial-2026.

## Sign conventions & metrics (use lib helpers)
- **Net revenue** = `sum(Valor_Liquido)`. Returns (`Tipo_NF=='NF Devolução'`) already have **NEGATIVE** Valor_Liquido.
- `lib.prep` adds: `net_rev` (signed), `gross_sale` (sales only), `return_val` (positive return magnitude),
  `ano`, `mes`, `ym`, `is_return`, `is_sale`, `Regiao`.
- **Gross sales** = sum(gross_sale). **Returns** = sum(return_val). **Return rate** = returns/gross.
- **Volume (eggs)** = `CX360_IND` (equivalent boxes of 360 eggs; industry standard). Has outliers — winsorize/inspect. `CX_360` is dirtier (huge outliers); prefer CX360_IND.
- Drafts (`Situacao=='Digitada'`, 31 rows) dropped by lib.prep.

## VALIDATED headline numbers (anchor to these)
- Net rev: 2025 R$2,787.3M (full yr) | 2026 R$995.6M (Jan–May).
- **Like-for-like Jan–May: 2025 R$1,279.3M → 2026 R$995.6M = −22.2% YoY**.
- **Like-for-like volume: 11.85M → 14.99M boxes = +26.4% YoY** ⇒ avg price/box ≈ R$108 → R$66 (**price crash ~−38%**). VERIFY on egg-only lines, with outlier handling.
- Return rate: 2025 4.19% → 2026 4.94% (rising).
- Net rev by company: Gr. Faria 2,124.6 (56%), Katayama 507, GRANJA BL ES 287, Vitagema 188, ASA 171, Prod.Rural 160, GRANJA BL GO 120, Josidith 99, Tamago 72, Global Hatch 39, OVOS BL 9.5, Iana Adubo 5.4, Uruave ~0.
- Net rev by channel (Ramo): VAREJO 1,917 (51%), ATACADO 908 (24%), B2B 304, EXPORTAÇÃO 186, INTERCOMPANY 102, CEASA 96, AGRICOLA 80, INDUSTRIA 74, FOOD SERVICE 46.

## Key CAVEATS to handle / investigate
1. **Uruave (Uruguay, 46.7k lines) net_rev ≈ R$0** — Valor_Liquido appears empty/zero for Uruguay. Its revenue is likely in another field/currency. Flag; don't treat Uruguay as zero sales. (Pais=Uruguay 46,753 lines.)
2. **INTERCOMPANY** (Ramo, R$102M, 7,420 lines) = internal transfers ⇒ EXCLUDE for consolidated *external* revenue to avoid double counting. Report both with/without.
3. Big outliers: Valor_Liquido/Preco_UN range from −7.45M to +35.3M; CX_360 to 236M; treat extremes carefully.
4. `tipo` field: FATURAMENTO (billing), DEVOLUÇÃO (returns), ESTORNO (reversals), BONIFICADO (free/promo goods, rev≈0), PERDA (losses), plus NaN. `Tipo_NF`: NF Venda / NF Devolução / NF Serviço.
5. Currency = BRL (R$) for Brazil. Export (EX state / Pais≠Brasil) values may be BRL-converted.

## Column glossary (80 cols)
- **Identity/fiscal**: Tipo_NF, Serie, Nota (invoice #), Item, Transacao (CFOP-like op code), Pedido_OC (order), Situacao/Cod_Situacao, tipo.
- **Org**: Codigo_Empresa/Empresa (company), Codigo_Filial/Filial (branch/plant).
- **Dates**: Competencia (accrual month — primary), Emissao (issue), Entrada, Data_Cadastro, Dia_Competencia.
- **Customer**: Cod_Cli_For/Cliente_Fornecedor, Cod_Grupo/Grupo (chain/group), Codigo_Ramo/Ramo (channel/sector),
  CNPJ_Cliente, IE_Cliente. Address: Endereco,Numero,Bairro,Estado(UF),Cidade,CEP,Pais. longitude/latitude (customer).
- **Product**: Cod_Produto/Produto, Cod_Familia/Familia, Nome_Marca (brand), Agrupamento (egg SIZE: GRANDE/EXTRA/JUMBO/MEDIO/PEQUENO/CAIPIRA/CODORNA/OMEGA...), COR (egg color), Embalagem (packaging: POLPA/PVC/GRANEL...), Derivacao/Qtde_Derivacao/Cod_Derivacao (pack format e.g. 360 ovos), Qtd_Embalgem, agrupamento_embalagem, Deposito.
- **Quantity**: Qtd_Estoque/UN_Estoque, Qtd_Faturada/UN_Faturada (CX/UN/BDJ/KG...), CX_360, CX360_IND, Qtde_Nova, VlrCnv2_der.
- **Money (BRL)**: Preco_UN, Preco_Faturado, Valor_Bruto, Valor_Desconto, Perc_Desconto, Valor_Liquido, Valor_Bruto_Total,
  Valor_Icms, Valor_Pis, Valor_Cofins, Valor_ICMSREDUZIDO, Valor_ISS, Desc_SellOut.
- **Sales/Logistics**: Representante/Cod_Representante (sales rep), cod_transportadora/nome_transportadora (carrier),
  km, frete_item, Frete_terceiro (constant=0, useless), longitudeFilial/latitudeFilial (plant geo).
