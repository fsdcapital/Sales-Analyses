"""Render key dashboard figures to PNG for visual verification."""
import sys; sys.path.insert(0,"dashboard")
import pandas as pd, numpy as np, plotly.graph_objects as go
from plotly.subplots import make_subplots
import dashlib as D; from dashlib import C, _br
AGG="analysis/aggregates"
def L(n): return pd.read_csv(f"{AGG}/{n}")
MESES={1:"Jan",2:"Fev",3:"Mar",4:"Abr",5:"Mai",6:"Jun",7:"Jul",8:"Ago",9:"Set",10:"Out",11:"Nov",12:"Dez"}
def ym_lbl(ym): y,m=ym.split("-");return f"{MESES[int(m)]}/{y[2:]}"

# 1 overview
rev_m=L("rev_monthly.csv"); rev_m["lbl"]=rev_m["ym"].map(ym_lbl)
f=make_subplots(specs=[[{"secondary_y":True}]])
cols=[C["green"] if y.startswith("2025") else C["gold"] for y in rev_m["ym"]]
f.add_bar(x=rev_m["lbl"],y=rev_m["net_rev_M"],name="Receita líq (R$M)",marker_color=cols)
f.add_scatter(x=rev_m["lbl"],y=rev_m["price_per_box"],name="Preço/cx",line=dict(color=C["red"],width=2.5),secondary_y=True)
D.style(f,h=360,title="1. Receita mensal & preço/cx"); f.write_image("/tmp/v1.png",width=900,height=360,scale=2)

# 2 waterfall
dec=L("rev_price_volume_decomp.csv").set_index("segment"); ext=dec.loc["External_excl_interco"]
f=go.Figure(go.Waterfall(orientation="v",measure=["absolute","relative","relative","total"],
  x=["Rec 2025","Volume","Preço","Rec 2026"],y=[ext["rev_2025_M"],ext["vol_effect_M"],ext["price_effect_M"],None],
  text=[f"{ext['rev_2025_M']:.0f}",f"+{ext['vol_effect_M']:.0f}",f"{ext['price_effect_M']:.0f}",f"{ext['rev_2026_M']:.0f}"],
  textposition="outside",increasing=dict(marker_color=C["green_l"]),decreasing=dict(marker_color=C["red"]),totals=dict(marker_color=C["slate"])))
D.style(f,h=360,title="2. Ponte receita YoY"); f.write_image("/tmp/v2.png",width=600,height=360,scale=2)

# 3 segment price
seg=L("prod_segment_yoy.csv").set_index("segment");order=["COMMODITY","PREMIUM","BYPRODUCT"]
f=go.Figure()
f.add_bar(x=order,y=[seg.loc[s,"price_box_2025"] for s in order],name="2025",marker_color=C["slate"])
f.add_bar(x=order,y=[seg.loc[s,"price_box_2026"] for s in order],name="2026",marker_color=C["red_l"])
f.update_layout(barmode="group");D.style(f,h=330,title="3. Preço/cx por segmento")
f.write_image("/tmp/v3.png",width=600,height=330,scale=2)

# 4 channel
ch=L("cust_by_channel_yoy.csv");ch=ch[ch["net_rev_2025"].notna()].sort_values("net_rev_2026",ascending=False).head(8)
f=go.Figure();f.add_bar(x=ch["Ramo"],y=ch["net_rev_2025"]/1e6,name="2025",marker_color=C["slate"])
f.add_bar(x=ch["Ramo"],y=ch["net_rev_2026"]/1e6,name="2026",marker_color=C["gold"])
f.update_layout(barmode="group");D.style(f,h=330,title="4. Receita por canal")
f.write_image("/tmp/v4.png",width=700,height=330,scale=2)

# 5 map
mp=L("geo_map_points.csv").dropna(subset=["lat","lon","net_rev_M"]);mp=mp[mp["net_rev_M"]>0.2]
f=go.Figure(go.Scattergeo(lon=mp["lon"],lat=mp["lat"],
  marker=dict(size=np.sqrt(mp["net_rev_M"])*3.2+3,color=mp["net_rev_M"],colorscale=[[0,C["gold"]],[1,C["green"]]],opacity=0.8)))
f.update_geos(scope="south america",showcountries=True,landcolor="#f3efe6",showocean=True,oceancolor="#eaf1f4",lataxis_range=[-34,7],lonaxis_range=[-75,-33])
D.style(f,h=460,title="5. Mapa receita");f.update_layout(margin=dict(l=0,r=0,t=30,b=0))
f.write_image("/tmp/v5.png",width=600,height=460,scale=2)

# 6 returns trend
rmo=L("margin_returns_by_month.csv");rmo["lbl"]=rmo["ym"].map(ym_lbl)
f=go.Figure(go.Scatter(x=rmo["lbl"],y=rmo["return_rate"]*100,mode="lines+markers",line=dict(color=C["red"],width=2.5),fill="tozeroy"))
D.style(f,h=300,title="6. Taxa de devolução mensal");f.write_image("/tmp/v6.png",width=900,height=300,scale=2)
print("rendered v1..v6")
