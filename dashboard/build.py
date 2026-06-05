#!/usr/bin/env python3
"""Build the Granja Faria interactive sales dashboard (single self-contained HTML)."""
import sys, os, datetime
sys.path.insert(0, "dashboard")
import pandas as pd, numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from plotly.offline import get_plotlyjs
import dashlib as D
from dashlib import C, fig_div, kpi_card, insight_box, section, grid, card, fmt_brl_M, fmt_num, fmt_pct, _br

AGG = "analysis/aggregates"
def L(name): return pd.read_csv(f"{AGG}/{name}")

MESES = {1:"Jan",2:"Fev",3:"Mar",4:"Abr",5:"Mai",6:"Jun",7:"Jul",8:"Ago",9:"Set",10:"Out",11:"Nov",12:"Dez"}
def ym_lbl(ym):
    y,m = ym.split("-"); return f"{MESES[int(m)]}/{y[2:]}"

S = []  # sections

# ============================================================ SECTION 1: VISÃO GERAL
rev_m = L("rev_monthly.csv")
rev_m["lbl"] = rev_m["ym"].map(ym_lbl)
decomp = L("rev_price_volume_decomp.csv").set_index("segment")
egg = decomp.loc["Egg_only_External_corrected"]
alld = decomp.loc["All_raw_CX360"]
mom = L("rev_momentum.csv").iloc[0]

# KPI row
kpis = grid(
    kpi_card("R$ 2,79 bi", "Receita líquida 2025", sub="Ano completo · 739,8 mil linhas de NF"),
    kpi_card("R$ 995,6 mi", "Receita Jan–Mai 2026", delta=-22.2, delta_good=False, sub="vs R$ 1,28 bi em 2025 (LFL)"),
    kpi_card("15,0 mi cx", "Volume Jan–Mai 2026", delta=+26.4, delta_good=True, sub="Caixas de 360 ovos (equiv.)"),
    kpi_card("R$ 126/cx", "Preço médio (ovo comercial)", delta=-40.7, delta_good=False, sub="Era R$ 213/cx em 2025"),
    kpi_card("4,94%", "Taxa de devolução", delta=+0.25, delta_good=False, sub="+0,25 pp vs 2025 (pp, não %)"),
    kpi_card("−25,4%", "Momentum (Mar–Mai)", delta=-25.4, delta_good=False, sub="Queda acelerando vs −22,2% no acum."),
)

# Monthly revenue + price/box (dual axis)
f = make_subplots(specs=[[{"secondary_y": True}]])
colors = [C["green"] if y.startswith("2025") else C["gold"] for y in rev_m["ym"]]
f.add_bar(x=rev_m["lbl"], y=rev_m["net_rev_M"], name="Receita líq. (R$M)",
          marker_color=colors, hovertemplate="%{x}<br>R$ %{y:.1f}M<extra></extra>")
f.add_scatter(x=rev_m["lbl"], y=rev_m["price_per_box"], name="Preço/cx (R$, todos prod.)",
              mode="lines+markers", line=dict(color=C["red"], width=2.5), yaxis="y2",
              hovertemplate="%{x}<br>R$ %{y:.0f}/cx<extra></extra>", secondary_y=True)
f.update_yaxes(title_text="Receita líquida (R$ milhões)", secondary_y=False)
f.update_yaxes(title_text="Preço/caixa (R$)", secondary_y=True, showgrid=False)
f.add_vrect(x0=11.5, x1=16.5, fillcolor=C["gold"], opacity=0.06, line_width=0)
f.add_annotation(x=14, y=1, yref="paper", text="2026 (Jan–Mai)", showarrow=False, font=dict(size=11, color=C["gold_d"]))
ov_trend = fig_div(f, h=380, legend_bottom=True)

ov_insight = insight_box([
    "A receita líquida caiu <b>−22,2% YoY</b> (Jan–Mai: R$ 1,28 bi → R$ 996 mi), <b>apesar de o volume subir +26,4%</b>.",
    "A causa é um <b>colapso de preço</b>: o preço por caixa de ovo comercial despencou <b>−40,7%</b> (R$ 213 → R$ 126).",
    "O efeito-preço (−R$ 610 mi) é <b>1,8× maior</b> que o ganho de volume (+R$ 352 mi) — vender mais ovos não compensou a queda de preço.",
    "A tendência <b>piora</b>: o trimestre Mar–Mai/2026 está −25,4% YoY, sem sinal de recuperação de preço até Maio.",
    "É um choque <b>macro de mercado</b> (excesso de oferta de ovos no Brasil pós-gripe aviária), não perda de clientes — a base de clientes e o volume cresceram.",
])
S.append(section("visao", "1", "Visão Geral", "Os números-chave do Grupo Granja Faria e a história central de 2026",
    kpis + grid(card(ov_trend, "Receita mensal e preço por caixa (Jan/2025 – Mai/2026)", span=8),
                card(ov_insight, span=4))))

# ============================================================ SECTION 2: CRESCIMENTO & SAZONALIDADE
# Waterfall YoY (external excl interco)
ext = decomp.loc["External_excl_interco"]
fw = go.Figure(go.Waterfall(
    orientation="v",
    measure=["absolute","relative","relative","total"],
    x=["Receita<br>Jan–Mai 2025","Efeito<br>Volume","Efeito<br>Preço","Receita<br>Jan–Mai 2026"],
    y=[ext["rev_2025_M"], ext["vol_effect_M"], ext["price_effect_M"], None],
    text=[fmt_brl_M(ext["rev_2025_M"],0), f"+{_br(ext['vol_effect_M'],0)}", f"{_br(ext['price_effect_M'],0)}", fmt_brl_M(ext["rev_2026_M"],0)],
    textposition="outside",
    connector=dict(line=dict(color=C["muted"])),
    increasing=dict(marker_color=C["green_l"]), decreasing=dict(marker_color=C["red"]),
    totals=dict(marker_color=C["slate"]),
))
fw.update_yaxes(title_text="R$ milhões")
wf = fig_div(fw, h=360, title=None)

# Price vs volume scatter by company
cy = L("rev_by_company_yoy.csv").dropna(subset=["rev_chg_pct","vol_chg_pct"])
cy = cy[cy["rev_2025_M"]>2]
fsc = go.Figure()
fsc.add_scatter(x=cy["vol_chg_pct"], y=cy["rev_chg_pct"], mode="markers+text",
    text=cy["Empresa"], textposition="top center", textfont=dict(size=9, color=C["slate"]),
    marker=dict(size=np.sqrt(cy["rev_2025_M"])*3+6, color=cy["rev_chg_pct"],
                colorscale=[[0,C["red"]],[0.5,C["gold"]],[1,C["green"]]], cmid=0,
                line=dict(width=1,color="white"), showscale=False),
    hovertemplate="<b>%{text}</b><br>Volume: %{x:.0f}%<br>Receita: %{y:.0f}%<extra></extra>")
fsc.add_hline(y=0, line=dict(color=C["muted"], width=1, dash="dot"))
fsc.add_vline(x=0, line=dict(color=C["muted"], width=1, dash="dot"))
fsc.update_xaxes(title_text="Variação de volume YoY (%)")
fsc.update_yaxes(title_text="Variação de receita YoY (%)")
fsc.add_annotation(x=cy["vol_chg_pct"].max()*0.7, y=-5, text="Vende +volume,<br>fatura −receita", showarrow=False, font=dict(size=10,color=C["red"]))
scat = fig_div(fsc, h=360)

# Seasonality 2025
s25 = rev_m[rev_m["ym"].str.startswith("2025")].copy()
avg = s25["net_rev_M"].mean()
s25["idx"] = s25["net_rev_M"]/avg*100
fse = go.Figure()
fse.add_bar(x=[MESES[int(m.split("-")[1])] for m in s25["ym"]], y=s25["idx"]-100,
            base=100, marker_color=[C["green"] if v>=100 else C["gold"] for v in s25["idx"]],
            hovertemplate="%{x}<br>Índice %{y:.0f}<extra></extra>")
fse.add_hline(y=100, line=dict(color=C["slate"], width=1.5))
fse.update_yaxes(title_text="Índice (média 2025 = 100)")
seas = fig_div(fse, h=320)

# Company YoY bar
cyb = L("rev_by_company_yoy.csv").dropna(subset=["rev_chg_M"]).sort_values("rev_chg_M")
fcb = go.Figure(go.Bar(y=cyb["Empresa"], x=cyb["rev_chg_M"], orientation="h",
    marker_color=[C["green_l"] if v>=0 else C["red"] for v in cyb["rev_chg_M"]],
    text=[f"{'+' if v>=0 else ''}{_br(v,0)}" for v in cyb["rev_chg_M"]], textposition="outside",
    hovertemplate="%{y}<br>Δ R$ %{x:.1f}M<extra></extra>"))
fcb.update_xaxes(title_text="Variação de receita Jan–Mai (R$ milhões)")
compbar = fig_div(fcb, h=320)

g2_ins = insight_box([
    "<b>Decomposição:</b> a queda de R$ 257 mi vem de +R$ 352 mi de volume <b>menos</b> R$ 610 mi de preço.",
    "Quase <b>todas as empresas</b> ficam no quadrante 'mais volume, menos receita' — confirma choque de preço sistêmico.",
    "<b>Sazonalidade:</b> pico em Fev–Mai (Páscoa, +10 a +23% acima da média); vale em Dez–Jan. O colapso de 2026 atingiu justamente o pico.",
    "<b>ASA e Josidith</b> (juntas R$ 223 mi em 2025) foram absorvidas pela Gr. Faria em meados de 2025 — o '+5,9%' nominal da Gr. Faria é, ajustado, <b>−22,9%</b>.",
    "Maiores perdas absolutas: <b>Katayama −R$ 50 mi (−28%)</b>, GRANJA BL ES −R$ 44 mi (−40%), Prod.Rural −61%. <b>Tamago +125%</b> (base pequena).",
], title="Leitura")
S.append(section("cresc", "2", "Crescimento & Sazonalidade", "De onde vem a queda: preço vs volume, sazonalidade e desempenho por empresa",
    grid(card(wf, "Ponte da receita Jan–Mai: 2025 → 2026 (externa)", span=6),
         card(scat, "Preço × Volume por empresa (bolha = receita 2025)", span=6))
    + grid(card(seas, "Sazonalidade da receita (2025, índice)", span=4),
           card(compbar, "Variação de receita por empresa (R$M)", span=5),
           card(g2_ins, span=3))))

# ============================================================ SECTION 3: PRODUTOS & MIX
seg = L("prod_segment_yoy.csv").set_index("segment")
segnames = {"COMMODITY":"Commodity (ovo branco)","PREMIUM":"Premium/especiais","BYPRODUCT":"Subprodutos (pinto, fértil, adubo)"}
order = ["COMMODITY","PREMIUM","BYPRODUCT"]
fsg = go.Figure()
fsg.add_bar(x=[segnames[s] for s in order], y=[seg.loc[s,"net_rev_2025"]/1e6 for s in order], name="2025", marker_color=C["slate"])
fsg.add_bar(x=[segnames[s] for s in order], y=[seg.loc[s,"net_rev_2026"]/1e6 for s in order], name="2026", marker_color=C["gold"])
fsg.update_yaxes(title_text="Receita líquida (R$M)")
fsg.update_layout(barmode="group")
segbar = fig_div(fsg, h=330, legend_bottom=True)

# price/box by segment
fps = go.Figure()
fps.add_bar(x=[segnames[s] for s in order], y=[seg.loc[s,"price_box_2025"] for s in order], name="2025", marker_color=C["slate"])
fps.add_bar(x=[segnames[s] for s in order], y=[seg.loc[s,"price_box_2026"] for s in order], name="2026", marker_color=C["red_l"])
fps.update_yaxes(title_text="Preço por caixa (R$)")
fps.update_layout(barmode="group")
pricebar = fig_div(fps, h=330, legend_bottom=True)

# top families by abs change
fam = L("prod_by_family_yoy.csv").dropna(subset=["rev_yoy_abs"])
fam = fam[(fam["net_rev_2025"]>5e6)|(fam["net_rev_2026"]>5e6)]
famg = pd.concat([fam.nlargest(6,"rev_yoy_abs"), fam.nsmallest(6,"rev_yoy_abs")]).drop_duplicates("Familia").sort_values("rev_yoy_abs")
def short(s):
    return (s.replace("PRODUTO ACABADO ","").replace("PRODUCTO ","").title())[:28]
ff = go.Figure(go.Bar(y=[short(x) for x in famg["Familia"]], x=famg["rev_yoy_abs"]/1e6, orientation="h",
    marker_color=[C["green_l"] if v>=0 else C["red"] for v in famg["rev_yoy_abs"]],
    hovertemplate="%{y}<br>Δ R$ %{x:.1f}M<extra></extra>"))
ff.update_xaxes(title_text="Variação de receita Jan–Mai (R$M)")
fambar = fig_div(ff, h=360)

# Pareto
par = L("prod_full_pareto.csv").reset_index(drop=True)
par["rank"]=range(1,len(par)+1)
n80 = int((par["cum_share_2026"]<=80).sum())+1
fp = go.Figure()
fp.add_bar(x=par["rank"], y=par["net_rev_2026"]/1e6, marker_color=C["gold"], name="Receita/SKU", hovertemplate="SKU #%{x}<br>R$ %{y:.1f}M<extra></extra>")
fp.add_scatter(x=par["rank"], y=par["cum_share_2026"], yaxis="y2", line=dict(color=C["green"],width=2.5), name="% acumulado")
fp.add_vline(x=n80, line=dict(color=C["red"],dash="dash",width=1.5))
fp.add_annotation(x=n80, y=80, yref="y2", text=f" {n80} SKUs = 80%", showarrow=False, xanchor="left", font=dict(color=C["red"],size=11))
fp.update_layout(yaxis2=dict(overlaying="y", side="right", range=[0,101], showgrid=False, title="% acum."))
fp.update_xaxes(title_text="SKUs ordenados por receita (2026)")
fp.update_yaxes(title_text="Receita (R$M)")
pareto = fig_div(fp, h=330, legend_bottom=True)

p3_ins = insight_box([
    "<b>Subprodutos</b> (ovo fértil, pintos, adubo) são o <b>único pilar de crescimento</b>: +5,6% YoY, ganhando +5,9 pp de share (agora ~24% da receita).",
    "Eles mantêm <b>poder de preço</b>: R$ 534/cx vs R$ 178/cx do commodity — prêmio de ~200%, protegido do colapso do ovo.",
    "O <b>premium/especiais</b> foi o mais castigado: preço −45%, apagando quase todo o prêmio sobre o commodity.",
    "<b>Concentração de SKU extrema:</b> apenas <b>54 de 611 SKUs</b> geram 80% da receita; o top 4 (ovo branco GRANDE/EXTRA PVC) ~24%.",
    "Mix migrando para ovo <b>menor e mais barato</b> (EXTRA ganha share, GRANDE perde); CODORNA −39%, especiais em queda.",
], title="Leitura")
S.append(section("prod", "3", "Produtos & Portfólio", "Onde o preço caiu, o que ainda cresce e a concentração de SKUs",
    grid(card(segbar, "Receita por segmento (2025 vs 2026)", span=4),
         card(pricebar, "Preço por caixa por segmento — o prêmio premium evaporou", span=4),
         card(fambar, "Famílias: maiores ganhos e perdas (R$M)", span=4))
    + grid(card(pareto, "Pareto de SKUs — concentração de receita 2026", span=8),
           card(p3_ins, span=4))))

# ============================================================ SECTION 4: CLIENTES & CANAIS
ch = L("cust_by_channel_yoy.csv")
ch = ch[ch["net_rev_2025"].notna()].copy()
ch = ch.sort_values("net_rev_2026", ascending=False).head(8)
fch = go.Figure()
fch.add_bar(x=ch["Ramo"], y=ch["net_rev_2025"]/1e6, name="2025", marker_color=C["slate"])
fch.add_bar(x=ch["Ramo"], y=ch["net_rev_2026"]/1e6, name="2026", marker_color=C["gold"])
fch.update_layout(barmode="group"); fch.update_yaxes(title_text="Receita líquida (R$M)")
chbar = fig_div(fch, h=330, legend_bottom=True)

# Cohort bridge
cd = L("cust_base_dynamics.csv")
cd = cd.dropna(subset=["cohort"])
ret = cd[cd["cohort"]=="retained"].iloc[0]
new = cd[cd["cohort"]=="new_2026"].iloc[0]
lost = cd[cd["cohort"]=="lost_in_2026"].iloc[0]
retdrop = (ret["net_rev_2026"]-ret["net_rev_2025"])/1e6
fco = go.Figure(go.Waterfall(orientation="v",
    measure=["absolute","relative","relative","relative","total"],
    x=["Receita<br>2025","Clientes<br>perdidos","Clientes<br>retidos<br>(gasto menor)","Novos<br>clientes","Receita<br>2026"],
    y=[ret["net_rev_2025"]/1e6 + lost["net_rev_2025"]/1e6, -lost["net_rev_2025"]/1e6, retdrop, new["net_rev_2026"]/1e6, None],
    text=[fmt_brl_M(1233.7,0), f"−{_br(lost['net_rev_2025']/1e6,0)}", f"{_br(retdrop,0)}", f"+{_br(new['net_rev_2026']/1e6,0)}", fmt_brl_M(976.3,0)],
    textposition="outside", connector=dict(line=dict(color=C["muted"])),
    increasing=dict(marker_color=C["green_l"]), decreasing=dict(marker_color=C["red"]), totals=dict(marker_color=C["slate"])))
fco.update_yaxes(title_text="R$ milhões")
cohort = fig_div(fco, h=340)

# top groups movers
tg = L("cust_top_groups_yoy.csv").dropna(subset=["rev_delta"])
tgm = pd.concat([tg.nlargest(6,"rev_delta"), tg.nsmallest(6,"rev_delta")]).drop_duplicates("Grupo").sort_values("rev_delta")
def shg(s): return s.title()[:24]
ftg = go.Figure(go.Bar(y=[shg(x) for x in tgm["Grupo"]], x=tgm["rev_delta"]/1e6, orientation="h",
    marker_color=[C["green_l"] if v>=0 else C["red"] for v in tgm["rev_delta"]],
    hovertemplate="%{y}<br>Δ R$ %{x:.1f}M<extra></extra>"))
ftg.update_xaxes(title_text="Variação de receita Jan–Mai (R$M)")
grpbar = fig_div(ftg, h=340)

p4_ins = insight_box([
    "A queda é de <b>preço, não de clientes</b>: nº de notas +26% (56k→70k), mas receita/nota −37% (R$ 22k→R$ 14k).",
    "<b>Ponte de clientes:</b> −R$ 293 mi de clientes perdidos, +R$ 193 mi de novos (churn líq. −R$ 100 mi); −R$ 157 mi de retidos gastando menos.",
    "<b>B2B é o único canal em alta: +126%</b> (R$ 52→117 mi) — pivô estratégico para integradoras avícolas (Aurora, LAR, Copacol) comprando pintos/ovo fértil.",
    "Quedas relevantes: <b>BRF −71%</b>, Mateus −36%, Seara −36%, Grupo Amigão −40%.",
    "Concentração <b>moderada e estável</b> (HHI 0,024): Assaí lidera com 10% (R$ 100 mi, −13%); top-20 redes = 53% da receita.",
], title="Leitura")
S.append(section("cli", "4", "Clientes & Canais", "Preço vs base de clientes, o pivô para B2B e a dinâmica das grandes redes",
    grid(card(chbar, "Receita por canal (Ramo): 2025 vs 2026", span=6),
         card(cohort, "Ponte da base de clientes (externa)", span=6))
    + grid(card(grpbar, "Grandes redes: maiores ganhos e quedas (R$M)", span=8),
           card(p4_ins, span=4))))

# ============================================================ SECTION 5: GEOGRAFIA & EXPORTAÇÃO
import json
def _h2r(h): h=h.lstrip("#"); return tuple(int(h[i:i+2],16) for i in (0,2,4))
def _div_color(t):  # t in [0,1]; diverging red->cream->green
    red,cream,green=_h2r(C["red"]),_h2r("#f1ead7"),_h2r(C["green"])
    if t<=0.5:
        u=t/0.5; a,b=red,cream
    else:
        u=(t-0.5)/0.5; a,b=cream,green
    rgb=tuple(int(a[i]+(b[i]-a[i])*u) for i in range(3))
    return f"rgb({rgb[0]},{rgb[1]},{rgb[2]})"
geoj = json.load(open("dashboard/assets/br_states.min.geojson", encoding="utf-8"))
ufa = L("geo_by_uf_yoy.csv"); ufa = ufa[ufa["Estado"]!="EX"].copy()
val = {r.Estado:(r.yoy_pct, r.rev_2026_M) for r in ufa.itertuples()}
VMIN,VMAX = -50.0, 50.0
fm = go.Figure()
for ft in geoj["features"]:
    uf = ft["id"]
    if uf in val and pd.notna(val[uf][0]):
        yoy, rev = val[uf]
        t = (max(VMIN, min(VMAX, yoy)) - VMIN)/(VMAX-VMIN)
        col = _div_color(t)
        ht = f"<b>{uf}</b><br>Receita 2026: R$ {rev:.0f}M<br>YoY: {yoy:+.1f}%<extra></extra>"
    else:
        col = "#e6e0d4"; ht = f"<b>{uf}</b><br>sem dados<extra></extra>"
    geom = ft["geometry"]
    polys = geom["coordinates"] if geom["type"]=="MultiPolygon" else [geom["coordinates"]]
    for poly in polys:
        ring = poly[0]  # exterior
        xs=[p[0] for p in ring]; ys=[p[1] for p in ring]
        fm.add_scatter(x=xs, y=ys, fill="toself", fillcolor=col, mode="lines",
            line=dict(color="white", width=0.6), hoveron="fills",
            hovertemplate=ht, showlegend=False)
# colorbar proxy
fm.add_scatter(x=[None], y=[None], mode="markers", showlegend=False,
    marker=dict(color=[VMIN,VMAX], colorscale=[[0,C["red"]],[0.5,"#f1ead7"],[1,C["green"]]],
        cmin=VMIN, cmax=VMAX, showscale=True, colorbar=dict(title="YoY %", thickness=12, len=0.7, x=1.0)))
fm.update_xaxes(visible=False)
fm.update_yaxes(visible=False, scaleanchor="x", scaleratio=1.0)
fm.update_layout(margin=dict(l=0,r=0,t=8,b=0), plot_bgcolor="rgba(0,0,0,0)")
mapdiv = fig_div(fm, h=460)

uf = L("geo_by_uf_yoy.csv").sort_values("rev_2026_M", ascending=False).head(12).sort_values("rev_2026_M")
fuf = go.Figure(go.Bar(y=uf["Estado"], x=uf["rev_2026_M"], orientation="h",
    marker_color=[C["green_l"] if v>=0 else C["red"] for v in uf["yoy_pct"]],
    text=[f"{'+' if v>=0 else ''}{_br(v,0)}%" for v in uf["yoy_pct"]], textposition="outside",
    hovertemplate="%{y}<br>R$ %{x:.0f}M (YoY %{text})<extra></extra>"))
fuf.update_xaxes(title_text="Receita 2026 (R$M) · rótulo = YoY")
ufbar = fig_div(fuf, h=460)

# export
exp = L("geo_export_by_country_yoy.csv")
exp = exp.dropna(subset=["rev_2026_M"]).sort_values("rev_2026_M", ascending=False).head(8).sort_values("rev_2026_M")
fex = go.Figure(go.Bar(y=exp["Pais"], x=exp["rev_2026_M"], orientation="h",
    marker_color=[C["blue"] if p=="Uruguay" else C["gold"] for p in exp["Pais"]],
    hovertemplate="%{y}<br>R$ %{x:.1f}M<extra></extra>"))
fex.update_xaxes(title_text="Receita exportação 2026 (R$M)")
expbar = fig_div(fex, h=300)

p5_ins = insight_box([
    "<b>SP é a ilha de estabilidade</b>: +2,6% (R$ 272 mi, 29% do mercado interno). Top-5 estados = 68% da receita doméstica.",
    "<b>MG é o pior estado: −40%</b> (R$ 124→74 mi), com churn de grandes clientes. <b>CE é o destaque: +15,5%</b>.",
    "<b>Anomalia Uruguai resolvida:</b> Uruave tem 46,7k linhas com Valor_Liquido=0, mas <b>R$ 311 mi</b> em Valor_Bruto_Total — receita real não capturada no campo padrão.",
    "Exportação declarada caiu −64% (EUA e Espanha zeraram), mas o timing sugere que <b>os fluxos foram redirecionados via Uruguai</b> em 2026.",
    "Incluindo o Uruguai, a exportação real saltaria para ~38% da receita externa — o oposto da leitura declarada.",
], title="Leitura")
S.append(section("geo", "5", "Geografia & Exportação", "Concentração regional, o melhor/pior estado e a anomalia do Uruguai",
    grid(card(mapdiv, "Crescimento por estado (cor = YoY %; receita no hover)", span=6),
         card(ufbar, "Top estados por receita 2026 (cor = YoY)", span=6))
    + grid(card(expbar, "Exportação por país (Uruguai = est. via Valor_Bruto)", span=7),
           card(p5_ins, span=5))))

# ============================================================ SECTION 6: DEVOLUÇÕES & MARGEM
rmo = L("margin_returns_by_month.csv")
rmo["lbl"]=rmo["ym"].map(ym_lbl)
frt = go.Figure()
frt.add_scatter(x=rmo["lbl"], y=rmo["return_rate"]*100, mode="lines+markers",
    line=dict(color=C["red"],width=2.5), fill="tozeroy", fillcolor="rgba(194,69,58,0.08)",
    hovertemplate="%{x}<br>%{y:.2f}%<extra></extra>")
frt.add_hline(y=4.94, line=dict(color=C["muted"],dash="dot"))
frt.update_yaxes(title_text="Taxa de devolução (%)", rangemode="tozero")
rtrend = fig_div(frt, h=300)

rdim = L("margin_returns_by_dim.csv")
rch = rdim[rdim["dimension"]=="channel"].copy()
rch = rch[rch["gross_sale"]>5e6].sort_values("return_rate", ascending=True).tail(8)
frc = go.Figure(go.Bar(y=rch["value"], x=rch["return_rate"]*100, orientation="h",
    marker_color=[C["red"] if v>0.06 else C["gold"] for v in rch["return_rate"]],
    text=[f"{v*100:.1f}%" for v in rch["return_rate"]], textposition="outside",
    hovertemplate="%{y}<br>%{x:.2f}%<extra></extra>"))
frc.update_xaxes(title_text="Taxa de devolução por canal (%)")
rchan = fig_div(frc, h=300)

# top return offenders (groups)
rgr = rdim[rdim["dimension"]=="group"].copy().sort_values("return_val", ascending=False).head(8).sort_values("return_val")
frg = go.Figure(go.Bar(y=[shg(x) for x in rgr["value"]], x=rgr["return_val"]/1e6, orientation="h",
    marker_color=C["red_l"], hovertemplate="%{y}<br>R$ %{x:.1f}M devolvido<extra></extra>"))
frg.update_xaxes(title_text="Valor devolvido 2025+2026 (R$M)")
roff = fig_div(frg, h=300)

# discount by channel
dch = L("margin_discount_by_dim.csv")
dch = dch[dch["dimension"]=="channel"].copy()
dch = dch[dch["gross_sale"]>5e6].sort_values("discount_pct_realized").tail(8)
fdc = go.Figure(go.Bar(y=dch["value"], x=dch["discount_pct_realized"], orientation="h",
    marker_color=C["gold"], text=[f"{v:.1f}%" for v in dch["discount_pct_realized"]], textposition="outside",
    hovertemplate="%{y}<br>%{x:.2f}%<extra></extra>"))
fdc.update_xaxes(title_text="Desconto realizado por canal (%)")
disc = fig_div(fdc, h=300)

p6_ins = insight_box([
    "Taxa de devolução subiu de <b>4,69% → 4,94%</b> (LFL); o <b>ATACADO disparou para 7,3%</b> (+210 bps) e FOOD SERVICE quase dobrou.",
    "Devoluções <b>concentradas</b>: top-5 redes (Assaí, Atacadão, Seara, Mateus, Angeloni) = 39% de todas as devoluções.",
    "Descontos <b>aprofundaram</b> no varejo (VAREJO +60 bps → 5,86%); GPA/Pão de Açúcar carrega 21,8% de desconto (suporte a sell-out).",
    "<b>Bonificação (brindes) explodiu 16×</b> (15k→251k caixas) — gasto promocional relevante sem reconhecimento de receita.",
    "Carga tributária aparente caiu (1,49%→0,90%), mas é <b>artefato de mix</b>: INDÚSTRIA e FOOD SERVICE pagam ~14% vs <1% no varejo.",
], title="Leitura")
S.append(section("marg", "6", "Devoluções, Descontos & Margem", "Qualidade da receita: o que corrói a margem líquida",
    grid(card(rtrend, "Taxa de devolução mensal", span=6),
         card(rchan, "Devolução por canal (vermelho = >6%)", span=6))
    + grid(card(roff, "Maiores geradores de devolução (R$M)", span=4),
           card(disc, "Desconto realizado por canal", span=4),
           card(p6_ins, span=4))))

# ============================================================ SECTION 7: REPS & LOGÍSTICA
rp = L("ops_reps_yoy.csv")
rpf = rp[(rp["is_house"]==False) & (rp["net_rev_2026"].notna())].sort_values("net_rev_2026", ascending=False).head(12).sort_values("net_rev_2026")
frp = go.Figure()
frp.add_bar(y=[r.title()[:22] for r in rpf["Representante"]], x=rpf["net_rev_2026"]/1e6, orientation="h",
    marker_color=[C["green_l"] if v>=0 else C["red"] for v in rpf["net_rev_yoy_pct"]],
    text=[f"{'+' if v>=0 else ''}{_br(v,0)}%" for v in rpf["net_rev_yoy_pct"]], textposition="outside",
    hovertemplate="%{y}<br>R$ %{x:.1f}M (YoY %{text})<extra></extra>")
frp.update_xaxes(title_text="Receita 2026 (R$M) · rótulo = YoY")
repbar = fig_div(frp, h=380)

# rep return alerts
ra = rp[(rp["net_rev_2026"]>3e6)].sort_values("return_rate_2026", ascending=False).head(8).sort_values("return_rate_2026")
fra = go.Figure(go.Bar(y=[r.title()[:22] for r in ra["Representante"]], x=ra["return_rate_2026"]*100, orientation="h",
    marker_color=[C["red"] if v>0.1 else C["gold"] for v in ra["return_rate_2026"]],
    text=[f"{v*100:.0f}%" for v in ra["return_rate_2026"]], textposition="outside",
    hovertemplate="%{y}<br>%{x:.1f}% devolução<extra></extra>"))
fra.add_vline(x=4.94, line=dict(color=C["muted"],dash="dot"))
fra.update_xaxes(title_text="Taxa de devolução por representante (%)")
repret = fig_div(fra, h=380)

# branches top/bottom
br = L("ops_branches_yoy.csv").dropna(subset=["net_rev_yoy_pct"])
br = br[(br["net_rev_2025"]>10e6)|(br["net_rev_2026"]>10e6)]
brm = pd.concat([br.nlargest(5,"net_rev_yoy_pct"), br.nsmallest(5,"net_rev_yoy_pct")]).drop_duplicates("Filial").sort_values("net_rev_yoy_pct")
fbr = go.Figure(go.Bar(y=[b[:24] for b in brm["Filial"]], x=brm["net_rev_yoy_pct"], orientation="h",
    marker_color=[C["green_l"] if v>=0 else C["red"] for v in brm["net_rev_yoy_pct"]],
    hovertemplate="%{y}<br>YoY %{x:.0f}%<extra></extra>"))
fbr.update_xaxes(title_text="Variação de receita YoY (%)")
brbar = fig_div(fbr, h=300)

p7_ins = insight_box([
    "<b>Concentração + atrito:</b> top-10 representantes = 53% da receita; 34 reps com ≥R$ 100k caíram >30% YoY (maior perda: Marcos Domingues, R$ 42 mi → 0).",
    "<b>Alertas de devolução por rep:</b> Rodrigo N. Neves 30%, Silvio Barbosa 26%, Melania 14% — muito acima dos 4,9% do grupo.",
    "<b>Filial Granja Faria TO +182%</b> (R$ 74 mi), mas com 11,9% de devolução — crescimento com risco de qualidade.",
    "10 filiais (todas as plantas ASA/CEASA, ~R$ 107 mi) zeraram — reestruturação societária.",
    "<b>Frete é quase só exportação</b>; custo de frete export subiu de 13,7%→17,0% do bruto. Transporte próprio dobrou para 26% da receita servida.",
], title="Leitura")
S.append(section("ops", "7", "Representantes, Filiais & Logística", "Quem vende, onde se produz e o custo de levar o produto ao cliente",
    grid(card(repbar, "Top representantes por receita 2026 (cor = YoY)", span=6),
         card(repret, "Alertas: maiores taxas de devolução por rep", span=6))
    + grid(card(brbar, "Filiais: maiores altas e quedas (YoY %)", span=8),
           card(p7_ins, span=4))))

# ============================================================ SECTION 8: SÍNTESE
synth = '''
<div class="grid">
<div class="card" style="grid-column:span 7">
  <div class="card-title">O quadro em uma frase</div>
  <p style="font-size:14.5px;line-height:1.6;margin:6px 0 0">
  O Grupo Granja Faria <b>vendeu mais ovos e perdeu receita</b>: no acumulado Jan–Mai, o volume cresceu +26% mas a
  receita líquida caiu −22% (R$ 1,28 bi → R$ 996 mi), porque o <b>preço por caixa despencou ~41%</b> num cenário de
  excesso de oferta no mercado brasileiro. A queda <b>acelera</b> (Mar–Mai −25%) e atinge o pico sazonal de Páscoa.
  Não é um problema comercial de perda de clientes — é um <b>choque de preço de commodity</b>. As defesas que funcionam
  são <b>mix</b> (subprodutos de maior valor — ovo fértil, pintos, adubo — +6% e ~200% de prêmio) e <b>canal</b>
  (B2B com integradoras avícolas +126%).
  </p>
</div>
<div class="card" style="grid-column:span 5">
  <div class="card-title">Riscos a monitorar</div>
  <ul style="font-size:13px;line-height:1.55;margin:6px 0 0;padding-left:18px">
    <li><b>Devoluções subindo</b> (4,9%), concentradas no ATACADO (7,3%) e em 5 redes (39%).</li>
    <li><b>Descontos mais profundos</b> no varejo + bonificação 16× — pressão sobre margem.</li>
    <li><b>Dependência de SP</b> (29%) e de poucas redes (top-20 = 53%); MG −40%.</li>
    <li><b>Concentração de reps</b> (top-10 = 53%) com forte atrito.</li>
  </ul>
</div>
</div>
<div class="grid">
<div class="card" style="grid-column:span 12">
  <div class="card-title">Recomendações priorizadas</div>
  <div class="recs">
    <div class="rec"><span>1</span><div><b>Defender preço/mix, não volume.</b> Acelerar a migração para subprodutos e linhas premium com poder de preço; revisar a estratégia de "vender mais barato" que está destruindo receita sem ganho proporcional de volume.</div></div>
    <div class="rec"><span>2</span><div><b>Escalar o canal B2B</b> (integradoras avícolas — Aurora, LAR, Copacol). É o único canal crescendo (+126%) e ancora os subprodutos (pinto/ovo fértil).</div></div>
    <div class="rec"><span>3</span><div><b>Atacar devoluções no ATACADO</b> e nas 5 redes que concentram 39% — auditar acordos comerciais, logística e qualidade; meta de voltar a <5%.</div></div>
    <div class="rec"><span>4</span><div><b>Corrigir o dado do Uruguai</b> (R$ 311 mi não capturados em Valor_Liquido) e consolidar a exportação real — provável redirecionamento de EUA/Espanha via Uruave.</div></div>
    <div class="rec"><span>5</span><div><b>Revisar carteira de representantes:</b> reter os top-10 (53% da receita), recuperar contas perdidas (Marcos Domingues, BRF, Mateus) e tratar reps com devolução >10%.</div></div>
    <div class="rec"><span>6</span><div><b>Diversificar geografia:</b> reduzir dependência de SP, replicar o caso de sucesso do CE (+15%) e estancar MG (−40%).</div></div>
  </div>
</div>
</div>
<div class="grid">
<div class="card" style="grid-column:span 12;background:#fbf7ef">
  <div class="card-title">⚠️ Ressalvas metodológicas (ler antes de decidir)</div>
  <ul style="font-size:12.5px;line-height:1.55;margin:6px 0 0;padding-left:18px;color:#5a4a2e">
    <li><b>2026 é parcial (Jan–Mai)</b>; toda comparação YoY é like-for-like Jan–Mai. Maio/2026 parece incompleto (use Jan–Abr para run-rate).</li>
    <li><b>Uruguai (Uruave):</b> Valor_Liquido = 0 em 46,7k linhas; receita real (~R$ 311 mi) estimada via Valor_Bruto_Total. Excluída das receitas líquidas — subestima o grupo.</li>
    <li><b>ASA e Josidith</b> foram absorvidas pela Gr. Faria em meados de 2025; o crescimento nominal da Gr. Faria é, ajustado, negativo.</li>
    <li><b>Preço/caixa "todos os produtos" (R$ 66)</b> mistura unidades (matrizes, frango, ovo fértil). A métrica acionável é o <b>ovo comercial (R$ 126)</b>.</li>
    <li><b>Devoluções</b>: ESTORNOS inflam a métrica; a devolução física pura é ~2,2%. Outliers extremos foram tratados pelos agentes.</li>
  </ul>
</div>
</div>
'''
S.append(section("sint", "8", "Síntese & Recomendações", "O que fazer com tudo isso", synth))

# ============================================================ ASSEMBLE
NAV = [("visao","1","Visão Geral"),("cresc","2","Crescimento"),("prod","3","Produtos & Mix"),
       ("cli","4","Clientes & Canais"),("geo","5","Geografia"),("marg","6","Devoluções & Margem"),
       ("ops","7","Reps & Logística"),("sint","8","Síntese")]
pills = ('<span class="pill">739.831 linhas de NF</span><span class="pill">14 empresas · 84 filiais</span>'
         '<span class="pill">~5.300 clientes · 106 reps</span><span class="pill">Jan/2025 – Mai/2026</span>'
         '<span class="pill">Análise por 6 agentes</span>')
subtitle = ("Receita, preço, produtos, clientes, geografia, margem e operações do grupo produtor de ovos — "
            "com a história central de 2026: <b>volume em alta, preço em colapso</b>.")

# extra CSS for recs
extra_css = '''<style>
.recs{display:grid;grid-template-columns:1fr 1fr;gap:10px 22px;margin-top:8px}
.rec{display:flex;gap:10px;align-items:flex-start;font-size:13px;line-height:1.5}
.rec span{flex:0 0 24px;width:24px;height:24px;border-radius:50%;background:var(--green);color:#fff;font-weight:700;display:flex;align-items:center;justify-content:center;font-size:12px}
@media(max-width:900px){.recs{grid-template-columns:1fr}}
</style>'''

html = D.page(
    title="Análise de Vendas — Grupo Granja Faria",
    subtitle=subtitle, nav_items=NAV, sections_html="".join(S),
    plotly_js=get_plotlyjs(), generated_on=datetime.date.today().strftime("%d/%m/%Y"),
    footnote=pills,
)
html = html.replace("</head>", extra_css + "</head>")

out = "dashboard/index.html"
with open(out, "w", encoding="utf-8") as fh:
    fh.write(html)
print(f"WROTE {out}  ({os.path.getsize(out)/1e6:.2f} MB)")
