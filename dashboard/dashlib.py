"""Reusable building blocks for the Granja Faria sales dashboard (self-contained HTML)."""
import plotly.graph_objects as go
import plotly.io as pio

# ---- Palette (warm agribusiness: egg-yolk gold, shell cream, deep green, slate) ----
C = {
    "gold":   "#E8A33D",
    "gold_d": "#C8842A",
    "green":  "#2E6E4E",
    "green_l":"#5BA37C",
    "red":    "#C2453A",
    "red_l":  "#E07A6F",
    "blue":   "#2F6E8F",
    "slate":  "#33404A",
    "ink":    "#1d262e",
    "muted":  "#6b7785",
    "cream":  "#FBF7EF",
    "card":   "#FFFFFF",
    "line":   "#E9E2D4",
    "bg":     "#F4EFE6",
}
SEQ = ["#E8A33D","#2E6E4E","#2F6E8F","#C2453A","#9B6BB3","#5BA37C","#C8842A","#7A8B99","#E07A6F","#3FA7A0","#B0substr"]
SEQ = ["#E8A33D","#2E6E4E","#2F6E8F","#C2453A","#9B6BB3","#5BA37C","#C8842A","#7A8B99","#E07A6F","#3FA7A0"]

PLOTLY_TEMPLATE = go.layout.Template(
    layout=dict(
        font=dict(family="Inter, -apple-system, Segoe UI, Roboto, sans-serif", size=13, color=C["ink"]),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        colorway=SEQ,
        margin=dict(l=60, r=24, t=48, b=44),
        xaxis=dict(gridcolor=C["line"], zerolinecolor=C["line"], linecolor=C["line"]),
        yaxis=dict(gridcolor=C["line"], zerolinecolor=C["line"], linecolor=C["line"]),
        title=dict(font=dict(size=15, color=C["slate"]), x=0.01, xanchor="left"),
        legend=dict(bgcolor="rgba(255,255,255,0.6)", bordercolor=C["line"], borderwidth=1),
        hoverlabel=dict(font_size=12),
    )
)
pio.templates["gf"] = PLOTLY_TEMPLATE

def style(fig, h=360, title=None, legend_bottom=False):
    fig.update_layout(template="gf", height=h)
    if title is not None:
        fig.update_layout(title=title)
    if legend_bottom:
        fig.update_layout(legend=dict(orientation="h", y=-0.18, x=0))
    return fig

def fig_div(fig, h=360, title=None, legend_bottom=False):
    style(fig, h=h, title=title, legend_bottom=legend_bottom)
    return fig.to_html(include_plotlyjs=False, full_html=False,
                       config={"displayModeBar": False, "responsive": True})

def _br(v, dec=1):
    """PT-BR number: thousands '.' decimal ','."""
    s = f"{v:,.{dec}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")

def fmt_brl(v, dec=1):
    """Format a number (in R$) with mi/bi suffix, PT-BR style."""
    a = abs(v)
    if a >= 1e9:  return f"R$ {_br(v/1e9,dec)} bi"
    if a >= 1e6:  return f"R$ {_br(v/1e6,dec)} mi"
    if a >= 1e3:  return f"R$ {_br(v/1e3,0)} mil"
    return f"R$ {_br(v,0)}"

def fmt_brl_M(v_in_millions, dec=1):
    """Input already in R$ millions."""
    return fmt_brl(v_in_millions*1e6, dec)

def fmt_num(v, dec=1):
    a = abs(v)
    if a >= 1e6:  return f"{_br(v/1e6,dec)} mi"
    if a >= 1e3:  return f"{_br(v/1e3,0)} mil"
    return _br(v,0)

def fmt_pct(v, dec=1, signed=True):
    sign = "+" if (v >= 0 and signed) else ""
    return f"{sign}{_br(v,dec)}%"

def kpi_card(value, label, delta=None, delta_good=True, sub=None):
    d = ""
    if delta is not None:
        cls = "pos" if delta_good else "neg"
        arrow = "▲" if (delta >= 0) else "▼"
        d = f'<div class="kpi-delta {cls}">{arrow} {abs(delta):.1f}% <span>vs ano ant.</span></div>'
    s = f'<div class="kpi-sub">{sub}</div>' if sub else ""
    return f'''<div class="kpi">
      <div class="kpi-label">{label}</div>
      <div class="kpi-value">{value}</div>
      {d}{s}
    </div>'''

def insight_box(items, title="Principais insights"):
    lis = "".join(f"<li>{x}</li>" for x in items)
    return f'<div class="insights"><h4>{title}</h4><ul>{lis}</ul></div>'

def section(sid, num, title, subtitle, body_html):
    return f'''<section id="{sid}" class="section">
      <div class="section-head"><span class="snum">{num}</span><div>
        <h2>{title}</h2><p class="sub">{subtitle}</p></div></div>
      {body_html}
    </section>'''

def grid(*cards, cols=None):
    style = f'style="grid-template-columns:repeat({cols},1fr)"' if cols else ""
    return f'<div class="grid" {style}>{"".join(cards)}</div>'

def card(body, title=None, span=1, note=None):
    t = f'<div class="card-title">{title}</div>' if title else ""
    n = f'<div class="card-note">{note}</div>' if note else ""
    return f'<div class="card" style="grid-column:span {span}">{t}{body}{n}</div>'

def page(title, subtitle, nav_items, sections_html, plotly_js, generated_on, footnote=""):
    nav = "".join(f'<a href="#{sid}"><span>{n}</span>{label}</a>' for sid,n,label in nav_items)
    return f'''<!doctype html><html lang="pt-BR"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<script>{plotly_js}</script>
<style>
:root{{--gold:{C['gold']};--green:{C['green']};--red:{C['red']};--ink:{C['ink']};--muted:{C['muted']};
--card:{C['card']};--line:{C['line']};--bg:{C['bg']};--cream:{C['cream']};--slate:{C['slate']};}}
*{{box-sizing:border-box}}
body{{margin:0;font-family:Inter,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--ink);-webkit-font-smoothing:antialiased}}
.wrap{{display:flex;min-height:100vh}}
/* sidebar */
.side{{width:248px;flex:0 0 248px;background:linear-gradient(180deg,#243b2f,#1c2e25);color:#e8efe9;position:sticky;top:0;height:100vh;overflow:auto;padding:22px 16px}}
.side .brand{{display:flex;align-items:center;gap:10px;margin-bottom:6px}}
.side .logo{{width:38px;height:38px;border-radius:10px;background:radial-gradient(circle at 35% 30%,#ffd97a,#E8A33D);display:flex;align-items:center;justify-content:center;font-size:20px}}
.side h1{{font-size:15px;margin:0;font-weight:800;letter-spacing:.2px}}
.side .tag{{font-size:11px;color:#9fc4ad;margin:2px 0 18px;text-transform:uppercase;letter-spacing:.12em}}
.side a{{display:flex;align-items:center;gap:10px;color:#cfe0d5;text-decoration:none;padding:9px 11px;border-radius:9px;font-size:13.5px;font-weight:500;margin-bottom:3px;transition:.15s}}
.side a span{{width:22px;height:22px;border-radius:6px;background:rgba(255,255,255,.08);display:inline-flex;align-items:center;justify-content:center;font-size:12px;font-weight:700;color:#ffd97a}}
.side a:hover{{background:rgba(255,255,255,.08);color:#fff}}
.side .foot{{margin-top:20px;font-size:11px;color:#7fa890;line-height:1.5;border-top:1px solid rgba(255,255,255,.1);padding-top:12px}}
/* main */
.main{{flex:1;min-width:0;padding:0 0 60px}}
.hero{{background:linear-gradient(110deg,#2E6E4E,#23583e 60%,#1c2e25);color:#fff;padding:30px 38px 26px}}
.hero h1{{margin:0 0 4px;font-size:25px;font-weight:800}}
.hero p{{margin:0;color:#bfe0cc;font-size:14px;max-width:880px;line-height:1.5}}
.hero .pills{{margin-top:14px;display:flex;gap:8px;flex-wrap:wrap}}
.hero .pill{{background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.18);padding:5px 11px;border-radius:20px;font-size:12px;font-weight:600}}
.section{{padding:30px 38px 6px;scroll-margin-top:10px}}
.section-head{{display:flex;align-items:flex-start;gap:14px;margin-bottom:16px}}
.snum{{flex:0 0 34px;width:34px;height:34px;border-radius:9px;background:var(--gold);color:#fff;font-weight:800;display:flex;align-items:center;justify-content:center;font-size:15px;margin-top:2px}}
.section h2{{margin:0;font-size:20px;font-weight:800;color:var(--slate)}}
.section .sub{{margin:2px 0 0;color:var(--muted);font-size:13.5px}}
.grid{{display:grid;grid-template-columns:repeat(12,1fr);gap:16px;margin-bottom:8px}}
.kpi{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px 18px;box-shadow:0 1px 2px rgba(0,0,0,.03)}}
.kpi-label{{font-size:12px;color:var(--muted);font-weight:600;text-transform:uppercase;letter-spacing:.05em}}
.kpi-value{{font-size:25px;font-weight:800;margin-top:6px;color:var(--ink);line-height:1.1}}
.kpi-delta{{font-size:12.5px;font-weight:700;margin-top:6px}}
.kpi-delta.pos{{color:#1f8a4c}} .kpi-delta.neg{{color:#c2453a}}
.kpi-delta span{{color:var(--muted);font-weight:500}}
.kpi-sub{{font-size:12px;color:var(--muted);margin-top:4px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px;box-shadow:0 1px 2px rgba(0,0,0,.03);min-width:0}}
.card-title{{font-size:14px;font-weight:700;color:var(--slate);margin-bottom:6px}}
.card-note{{font-size:11.5px;color:var(--muted);margin-top:6px;font-style:italic}}
.insights{{background:linear-gradient(180deg,#fff,#fbf7ef);border:1px solid var(--line);border-left:4px solid var(--gold);border-radius:12px;padding:14px 18px;margin-bottom:8px}}
.insights h4{{margin:0 0 8px;font-size:13.5px;color:var(--gold-d,#C8842A);text-transform:uppercase;letter-spacing:.06em}}
.insights ul{{margin:0;padding-left:18px}} .insights li{{margin:5px 0;font-size:13.5px;line-height:1.5}}
.insights b{{color:var(--green)}}
.kbig{{grid-column:span 6}} @media(max-width:1100px){{.side{{display:none}}.grid{{grid-template-columns:repeat(6,1fr)}}}}
table.tbl{{width:100%;border-collapse:collapse;font-size:12.5px}}
table.tbl th,table.tbl td{{padding:6px 8px;border-bottom:1px solid var(--line);text-align:right}}
table.tbl th:first-child,table.tbl td:first-child{{text-align:left}}
table.tbl th{{color:var(--muted);font-weight:600;text-transform:uppercase;font-size:11px;letter-spacing:.04em}}
table.tbl tr:hover td{{background:#fbf7ef}}
.pos-t{{color:#1f8a4c;font-weight:600}}.neg-t{{color:#c2453a;font-weight:600}}
</style></head>
<body><div class="wrap">
<aside class="side">
  <div class="brand"><div class="logo">🥚</div><div><h1>Granja Faria</h1></div></div>
  <div class="tag">Sales Analytics</div>
  {nav}
  <div class="foot">Gerado em {generated_on}<br>Período: Jan/2025 – Mai/2026<br>739.831 linhas de NF</div>
</aside>
<main class="main">
  <div class="hero">
    <h1>{title}</h1>
    <p>{subtitle}</p>
    <div class="pills">{footnote}</div>
  </div>
  {sections_html}
</main></div></body></html>'''
