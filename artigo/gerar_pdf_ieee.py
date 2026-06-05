#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gera o artigo em FORMATO IEEE (duas colunas) como PDF — artigo/artigo-ieee.pdf —
a partir dos DADOS REAIS embutidos em contencao.html. As figuras são desenhadas
nativamente com reportlab.graphics (sem depender de SVG/conversores). Pure-python:
só precisa de `reportlab`. Rode:  python3 artigo/gerar_pdf_ieee.py
"""
import re, json, os
from decimal import Decimal, ROUND_HALF_UP
from reportlab.lib.pagesizes import letter
from reportlab.lib.colors import HexColor, white, black
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER, TA_LEFT
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph,
                                Spacer, Table, TableStyle, FrameBreak, NextPageTemplate, KeepTogether)
from reportlab.graphics.shapes import Drawing, Line, Circle, Rect, String, PolyLine, Polygon, Group

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUTHORS = "Riron de Mesquita Gondim Pereira and David Alencar Alexandria Dantas"
ADVISOR = "Pedro Gabriel Caliope Dantas Pinheiro"
COURSE  = "Problem Solving with Graphs, 2026"

# ----------------------------------------------------------------- dados reais
src = open(os.path.join(ROOT, "contencao.html"), encoding="utf-8").read()
DATA = json.loads(re.search(r'const DATA = (\{.*?\});\nconst PALETTE', src, re.S).group(1))
N, MAXK, K = DATA["n"], DATA["maxK"], 3
ID2NODE = {int(n["data"]["label"]): n for n in DATA["nodes"]}
LCC, REACH = DATA["lcc"], DATA["reach"]
reach0 = REACH["Aleatorio"][0]

PALETTE = {"Diretoria":"#7c3aed","Operacoes":"#2563eb","Financeiro":"#059669",
           "Compras":"#d97706","Comercial":"#db2777","RH":"#0891b2","TI":"#65a30d"}
STRAT_COLOR = {"ICDC":"#dc2626","Betweenness":"#7c3aed","DC":"#2563eb",
               "ISC":"#0891b2","CLC":"#d97706","Aleatorio":"#94a3b8"}
STRAT_EN = {"ICDC":"ICDC","Betweenness":"Betw.","DC":"Degree","ISC":"ISC","CLC":"CLC","Aleatorio":"Random"}
DEPT_EN = {"Diretoria":"Exec","Operacoes":"Ops","Financeiro":"Fin","Compras":"Proc",
           "Comercial":"Sales","RH":"HR","TI":"IT"}
ROLE_EN = {"CEO":"CEO","Diretor Fin/Compras":"Fin/Proc Director","Assessor":"Adviser",
           "Operador":"Operator","Coordenador Ops":"Ops Coordinator","Terceirizado":"Contractor",
           "Analista Fin.":"Fin. Analyst","Analista-chefe (NF)":"Lead Analyst","Estagiário":"Intern",
           "Comprador":"Buyer","Comprador-chave":"Key Buyer","Assistente":"Assistant",
           "Vendedor":"Salesperson","Key Account":"Key Account","Analista RH":"HR Analyst",
           "Gerente RH":"HR Manager","Jurídico":"Legal","Suporte":"IT Support","Coordenador TI":"IT Coordinator"}
INK, GREY, LINEC = HexColor("#1e293b"), HexColor("#64748b"), HexColor("#e5e9f0")
USABLE = letter[0] - 90   # largura útil da página (lm=rm=45) — p/ a Fig.1 full-width

icdc3, dc3, bw3 = LCC["ICDC"][K], LCC["DC"][K], LCC["Betweenness"][K]
red = lambda x: 100*(N-x)/N
bar_lcc  = [(s, red(LCC[s][K]))                       for s in ["ICDC","Betweenness","ISC","DC","CLC","Aleatorio"]]
bar_reach= [(s, 100*(reach0-REACH[s][K])/reach0)      for s in ["ICDC","Betweenness","ISC","DC","CLC","Aleatorio"]]

def r1(x):  # 1 casa decimal em HALF_UP (igual ao printf do Java) — números idênticos
            # entre console Java, artigo.html e PDF (ex.: ISC reach 3.55 -> 3.6)
    return str(Decimal(repr(float(x))).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))

def topn(key, n=6):
    items=[(int(l), nd["data"][key]) for l,nd in ((str(i),ID2NODE[i]) for i in ID2NODE)]
    items.sort(key=lambda t:(-t[1], t[0])); return [i for i,_ in items[:n]]

# --------------------------------------------------------------- figuras (RL)
def line_chart(curves, ymax, ytitle, xlabel):
    W,H,L,R,T,B = 248,150,28,72,12,22
    x0,x1,y0,y1 = L, W-R, B, H-T
    px=lambda k: x0+(x1-x0)*k/MAXK
    py=lambda v: y0+(y1-y0)*(v/ymax)
    d=Drawing(W,H)
    step=max(1,int(round(ymax))//5); gy=0
    while gy<=ymax+1e-6:
        y=py(gy); d.add(Line(x0,y,x1,y,strokeColor=LINEC,strokeWidth=0.5))
        d.add(String(x0-3,y-2,str(int(round(gy))),fontName="Times-Roman",fontSize=5,fillColor=GREY,textAnchor="end"))
        gy+=step
    for k in range(MAXK+1):
        d.add(String(px(k),y0-8,str(k),fontName="Times-Roman",fontSize=5,fillColor=GREY,textAnchor="middle"))
    d.add(String((x0+x1)/2,2,xlabel,fontName="Times-Roman",fontSize=5.5,fillColor=INK,textAnchor="middle"))
    g=Group(String(0,0,ytitle,fontName="Times-Roman",fontSize=5.5,fillColor=INK,textAnchor="middle"))
    g.translate(8,(y0+y1)/2); g.rotate(90); d.add(g)
    for i,st in enumerate([s for s in ["ICDC","Betweenness","ISC","DC","CLC","Aleatorio"] if s in curves]):
        c=curves[st]; col=HexColor(STRAT_COLOR[st]); pts=[]
        for k in range(len(c)): pts += [px(k),py(c[k])]
        d.add(PolyLine(pts,strokeColor=col,strokeWidth=1.2))
        ly=y1-2-i*8
        d.add(Line(x1+6,ly,x1+15,ly,strokeColor=col,strokeWidth=1.4))
        d.add(String(x1+18,ly-2,STRAT_EN[st],fontName="Times-Roman",fontSize=5,fillColor=INK))
    return d

def bar_chart(values, ytitle):
    W,H,L,R,T,B = 248,150,28,8,12,30
    x0,x1,y0,y1 = L, W-R, B, H-T
    vmax=max(v for _,v in values)*1.16 or 1
    n=len(values); slot=(x1-x0)/n; bw=slot*0.6
    d=Drawing(W,H)
    step=max(1,int(round(vmax))//5); gy=0
    while gy<=vmax+1e-6:
        y=y0+(y1-y0)*(gy/vmax); d.add(Line(x0,y,x1,y,strokeColor=LINEC,strokeWidth=0.5))
        d.add(String(x0-3,y-2,str(int(round(gy)))+"%",fontName="Times-Roman",fontSize=5,fillColor=GREY,textAnchor="end"))
        gy+=step
    for i,(st,v) in enumerate(values):
        cx=x0+slot*(i+0.5); y=y0+(y1-y0)*(v/vmax); col=HexColor(STRAT_COLOR[st])
        d.add(Rect(cx-bw/2,y0,bw,y-y0,fillColor=col,strokeColor=None))
        d.add(String(cx,y+2,f"{v:.0f}%",fontName="Times-Bold",fontSize=5.5,fillColor=INK,textAnchor="middle"))
        d.add(String(cx,y0-9,STRAT_EN[st],fontName="Times-Roman",fontSize=5,fillColor=GREY,textAnchor="middle"))
    g=Group(String(0,0,ytitle,fontName="Times-Roman",fontSize=5.5,fillColor=INK,textAnchor="middle"))
    g.translate(8,(y0+y1)/2); g.rotate(90); d.add(g)
    return d

def network(W=248, labels="targets"):
    """Desenha a rede. W=largura em pt; node sizes/fonte escalam com a figura.
    labels='all' rotula todos os nós (id branco centrado, p/ figura grande);
    labels='targets' rotula só o top-3 ICDC (p/ figura pequena em coluna)."""
    nodes=DATA["nodes"]
    xs=[n["position"]["x"] for n in nodes]; ys=[n["position"]["y"] for n in nodes]
    minx,maxx,miny,maxy=min(xs),max(xs),min(ys),max(ys)
    pad=10; sx=(W-2*pad)/(maxx-minx); Hh=(maxy-miny)*sx+2*pad
    tx=lambda x:(x-minx)*sx+pad; ty=lambda y:Hh-((y-miny)*sx+pad)
    d=Drawing(W,Hh)
    rc=max(2.5, 12.5*sx); rd=max(3.4, 15.5*sx)        # raios (círculo/losango) escalam
    fs=max(5.0, 12.5*sx); ew=max(0.4, 1.5*sx)         # fonte do rótulo / largura da aresta
    for e in DATA["edges"]:
        u=int(e["data"]["source"][1:]); v=int(e["data"]["target"][1:])
        a=ID2NODE[u]["position"]; b=ID2NODE[v]["position"]
        d.add(Line(tx(a["x"]),ty(a["y"]),tx(b["x"]),ty(b["y"]),strokeColor=HexColor("#cbd5e1"),strokeWidth=ew))
    tgt={11,16,21}
    for n in nodes:
        dd=n["data"]; x=tx(n["position"]["x"]); y=ty(n["position"]["y"]); col=HexColor(PALETTE.get(dd["dept"],"#94a3b8"))
        lab=int(dd["label"])
        if dd["broker"]:
            r=rd; ring = HexColor("#dc2626") if lab in tgt else HexColor("#0f172a")
            d.add(Polygon([x,y+r, x+r,y, x,y-r, x-r,y], fillColor=col, strokeColor=ring,
                          strokeWidth=(1.8 if lab in tgt else 0.6) if W>300 else (1.3 if lab in tgt else 0.5)))
        else:
            r=rc
            d.add(Circle(x,y,r, fillColor=col, strokeColor=HexColor("#1e293b"), strokeWidth=max(0.3,0.6*sx)))
        if labels=="all":
            d.add(String(x,y-fs*0.34,str(lab),fontName="Times-Bold",fontSize=fs,fillColor=white,textAnchor="middle"))
        elif lab in tgt:   # figura pequena: só os 3 alvos, rótulo vermelho acima do nó
            d.add(String(x,y+r+1.5,str(lab),fontName="Times-Bold",fontSize=5,fillColor=HexColor("#dc2626"),textAnchor="middle"))
    return d

# ------------------------------------------------------------------- estilos
def S(**k): return ParagraphStyle(**k)
st_title = S(name="t", fontName="Times-Bold", fontSize=17, leading=20, alignment=TA_CENTER, spaceAfter=4)
st_auth  = S(name="a", fontName="Times-Roman", fontSize=10, leading=12, alignment=TA_CENTER, spaceAfter=2)
st_abs   = S(name="abs", fontName="Times-Roman", fontSize=9, leading=11, alignment=TA_JUSTIFY)
st_h1    = S(name="h1", fontName="Times-Bold", fontSize=9.5, leading=12, alignment=TA_CENTER, spaceBefore=8, spaceAfter=3)
st_h2    = S(name="h2", fontName="Times-BoldItalic", fontSize=9.5, leading=12, alignment=TA_LEFT, spaceBefore=4, spaceAfter=2)
st_body  = S(name="b", fontName="Times-Roman", fontSize=9.3, leading=11.2, alignment=TA_JUSTIFY, firstLineIndent=10)
st_eq    = S(name="eq", fontName="Times-Italic", fontSize=9.3, leading=12, alignment=TA_CENTER, spaceBefore=3, spaceAfter=3)
st_cap   = S(name="cap", fontName="Times-Roman", fontSize=7.5, leading=9, alignment=TA_CENTER, spaceBefore=2, spaceAfter=6)
st_tcap  = S(name="tcap", fontName="Times-Roman", fontSize=7.5, leading=9, alignment=TA_CENTER, spaceBefore=4, spaceAfter=2)
st_ref   = S(name="ref", fontName="Times-Roman", fontSize=8, leading=9.6, alignment=TA_JUSTIFY, leftIndent=11, firstLineIndent=-11, spaceAfter=1.5)

def P(t,s=st_body): return Paragraph(t,s)

# --------------------------------------------------------------------- tabelas
def fig(drawing, caption):
    drawing.hAlign="CENTER"
    return KeepTogether([drawing, P(caption, st_cap)])

def table_centralities():
    head=["id","dept","♦","deg","DC","CLC","ISC","Betw","ICDC"]
    brokers=[i for i in ID2NODE if ID2NODE[i]["data"]["broker"]]
    ops=sorted([i for i in ID2NODE if ID2NODE[i]["data"]["dept"]=="Operacoes" and not ID2NODE[i]["data"]["broker"]],
               key=lambda i:-ID2NODE[i]["data"]["degree"])[:4]
    rows=[head]
    for i in sorted(set(brokers+ops)):
        d=ID2NODE[i]["data"]
        rows.append([str(i),DEPT_EN.get(d["dept"],d["dept"]),"♦" if d["broker"] else "",
                     str(d["degree"]),f'{d["dc"]:.3f}',f'{d["clc"]:.2f}',f'{d["isc"]:.0f}',
                     f'{d["betw"]:.0f}',f'{d["icdc"]:.3f}'])
    t=Table(rows, colWidths=[14,30,12,18,30,26,22,28,32])
    t.setStyle(TableStyle([
        ("FONTNAME",(0,0),(-1,-1),"Times-Roman"),("FONTSIZE",(0,0),(-1,-1),6.2),
        ("FONTNAME",(0,0),(-1,0),"Times-Bold"),("BACKGROUND",(0,0),(-1,0),HexColor("#f1f5f9")),
        ("BACKGROUND",(-1,1),(-1,-1),HexColor("#fef2f2")),("TEXTCOLOR",(2,1),(2,-1),HexColor("#dc2626")),
        ("ALIGN",(0,0),(-1,-1),"CENTER"),("ALIGN",(1,1),(1,-1),"LEFT"),
        ("GRID",(0,0),(-1,-1),0.3,LINEC),("TOPPADDING",(0,0),(-1,-1),1.4),("BOTTOMPADDING",(0,0),(-1,-1),1.4)]))
    return t

def table_top6():
    rows=[["metric","1","2","3","4","5","6"]]
    for key,lab in [("dc","DC"),("isc","ISC"),("clc","CLC"),("betw","Betw"),("icdc","ICDC")]:
        rows.append([lab]+[str(i) for i in topn(key,6)])
    t=Table(rows, colWidths=[34,30,30,30,30,30,30])
    t.setStyle(TableStyle([
        ("FONTNAME",(0,0),(-1,-1),"Times-Roman"),("FONTSIZE",(0,0),(-1,-1),6.6),
        ("FONTNAME",(0,0),(-1,0),"Times-Bold"),("FONTNAME",(0,1),(0,-1),"Times-Bold"),
        ("BACKGROUND",(0,0),(-1,0),HexColor("#f1f5f9")),("BACKGROUND",(0,5),(-1,5),HexColor("#fef2f2")),
        ("ALIGN",(0,0),(-1,-1),"CENTER"),("GRID",(0,0),(-1,-1),0.3,LINEC),
        ("TOPPADDING",(0,0),(-1,-1),1.6),("BOTTOMPADDING",(0,0),(-1,-1),1.6)]))
    return t

def table_verdict():
    rows=[["strategy","LCC","frag.","SIR","spread","dismiss"]]
    for s in ["ICDC","Betweenness","ISC","DC","CLC","Aleatorio"]:
        l3=LCC[s][K]; r3=REACH[s][K]
        rows.append([{"Aleatorio":"Random","DC":"Degree"}.get(s,s), f"{l3}/{N}",
                     f"-{red(l3):.0f}%", r1(r3), f"-{100*(reach0-r3)/reach0:.0f}%",
                     ", ".join(str(x) for x in DATA["rankings"][s][:K])])
    t=Table(rows, colWidths=[44,28,26,22,30,52])
    t.setStyle(TableStyle([
        ("FONTNAME",(0,0),(-1,-1),"Times-Roman"),("FONTSIZE",(0,0),(-1,-1),6.4),
        ("FONTNAME",(0,0),(-1,0),"Times-Bold"),("BACKGROUND",(0,0),(-1,0),HexColor("#f1f5f9")),
        ("BACKGROUND",(0,1),(-1,1),HexColor("#fef2f2")),
        ("ALIGN",(0,0),(-1,-1),"CENTER"),("ALIGN",(0,1),(0,-1),"LEFT"),("ALIGN",(-1,1),(-1,-1),"LEFT"),
        ("GRID",(0,0),(-1,-1),0.3,LINEC),("TOPPADDING",(0,0),(-1,-1),1.4),("BOTTOMPADDING",(0,0),(-1,-1),1.4)]))
    return t

# --------------------------------------------------------------------- corpo
story=[NextPageTemplate("main")]
story += [P("Who to Shut Down to Stop a Spread:<br/>Containing Corporate Fraud with the ICDC Centrality", st_title)]
story += [P(f"{AUTHORS}<br/><font size=9>{COURSE} &middot; Advisor: {ADVISOR}</font>", st_auth), Spacer(1,4)]
story += [P("<b>Abstract</b>—The ICDC centrality (Isolating-Clustering-Distance Centrality) ranks the most "
            "influential nodes of a network. We apply the same methodology to the dual problem: in a company "
            "where a fraud scheme spreads through collusion, who should be dismissed to contain it with the "
            f"fewest dismissals? We model a firm of {N} employees in 7 departments, rank them by DC, CLC, ISC, "
            "Betweenness and ICDC, and dismiss the top-k of each, measuring network fragmentation (largest "
            "connected component) and residual spread (SIR). With only k=3 dismissals, removing the articulators "
            f"ICDC flags shrinks the largest component by {red(icdc3):.0f}%, versus {red(dc3):.0f}% for the most "
            "popular employees (degree). ICDC matches Betweenness, the gold standard for bridge detection, and "
            "far outperforms popularity metrics. Shut down the bridge, not the popular node.", st_abs)]
story += [Spacer(1,3), P("<b><i>Index Terms</i></b>—complex networks, node centrality, ICDC, network "
            "immunization, betweenness, SIR model, fraud containment.", st_abs)]
story += [FrameBreak()]   # -> moldura full-width da Fig. 1 (banner sob o cabeçalho)
story += [fig(network(USABLE, labels="all"),
              "Fig. 1. The company network: each color is a department; diamonds mark the seven "
              "articulators (brokers) that bridge departments. The red-ringed nodes 11, 16, 21 are "
              "the top-3 ICDC dismissal targets.")]
story += [FrameBreak()]   # -> coluna 1 do corpo

story += [P("I.&nbsp;&nbsp;Introduction", st_h1)]
story += [P("In the seminal use of ICDC [1], the goal is to find where a spread <i>starts strongest</i> — "
            "seeds that <i>maximize</i> reach. Here we invert the question into its dual: <i>who to shut down to "
            "stop a spread</i>. This is the node-removal immunization problem [3]: identifying and removing the "
            "nodes whose absence most breaks the propagation paths.")]
story += [P("The scenario is a company in which a fraud scheme is sustained only through cross-department "
            "collusion (a fake invoice must pass through Procurement, Finance, and executive approval). The "
            "fraud spreads from colleague to colleague; shutting someone down means dismissing them — removing "
            "the node and its ties. The objective is to contain the spread while dismissing as few people as "
            "possible, since dismissals are costly and disruptive.")]

story += [P("II.&nbsp;&nbsp;Background and Metrics", st_h1)]
story += [P("<i>A. Classic centralities.</i> Degree centrality DC(v)=deg(v)/(n-1) counts direct contacts; "
            "clustering CLC(v) measures local cohesion; betweenness [2] counts how often v lies on shortest "
            "paths — the classic bridge/broker metric. Each captures one aspect only.", st_body)]
story += [P("<i>B. The ICDC metric.</i> The isolating centrality ISC(v) = |N(v) &cap; D&delta;|&middot;deg(v) "
            "weights how much v isolates low-degree parts of the network. ICDC [1] fuses isolation, neighbor "
            "cohesion, and distance into a single score (eq. 7):", st_body)]
story += [P("ICDC(v) = (ISC(v) / n) &middot; sum<sub>u&ne;v</sub> [ sqrt(CLC(u)) / d(v,u) ]&nbsp;&nbsp;&nbsp;(7)", st_eq)]
story += [P("We add Betweenness [2] as a strong baseline and random removal as a floor. Intuitively, ISC, "
            "Betweenness and ICDC should flag the <i>articulators</i> — the nodes whose removal fragments the "
            "network — whereas DC and CLC flag locally popular nodes.", st_body)]

story += [P("III.&nbsp;&nbsp;Methodology", st_h1)]
story += [P(f"<i>A. Company model.</i> The network has {N} employees, {len(DATA['edges'])} interactions and 7 "
            "departments. The topology deliberately separates degree from articulation: department <i>workers</i> "
            "form dense cliques (high degree and CLC, but redundant — removing one keeps the team connected), "
            "while <i>brokers</i> are the only links between departments (bridges of modest degree, each with an "
            "intern attached so ISC turns on). This is why DC wastes its budget on the popular while ISC/"
            "Betweenness/ICDC target the bridges (Fig. 1).", st_body)]
story += [P("<i>B. Containment experiment.</i> For each metric we rank employees and, for k=0..8, remove the "
            "top-k and measure: (i) fragmentation — the largest connected component (LCC) of the residual "
            "network, deterministic; (ii) residual spread — the average reach of a fraud breaking out at a "
            "random surviving employee, under an SIR model with &beta;=&gamma;=0.15.", st_body)]

story += [P("IV.&nbsp;&nbsp;Results", st_h1)]
story += [P("Table I shows the dissociation: Operations workers 4-10 have high degree/DC and CLC but ISC=0 and "
            "ICDC=0, whereas brokers have modest degree yet high ISC, Betweenness and ICDC. Table II lists the "
            "top-6 dismissal priorities of each metric.", st_body)]
story += [P("TABLE I<br/>Centralities: articulators (&#9830;) vs. dense-clique workers", st_tcap), table_centralities()]
story += [P("TABLE II<br/>Top-6 dismissal priorities by metric (employee ids)", st_tcap), table_top6()]
story += [fig(line_chart(LCC, N, "largest component (LCC)", "employees dismissed (k)"),
              "Fig. 2. Fragmentation: largest connected component after dismissing the top-k. Lower is better.")]
story += [fig(line_chart(REACH, max(max(v) for v in REACH.values()), "fraud reach (SIR)", "employees dismissed (k)"),
              "Fig. 3. Residual spread: average fraud reach after dismissing the top-k.")]
story += [fig(bar_chart(bar_lcc, "largest-component reduction"),
              f"Fig. 4. Largest-component reduction at k={K} dismissals.")]
story += [fig(bar_chart(bar_reach, "spread reduction"),
              f"Fig. 5. Fraud-reach reduction at k={K} dismissals.")]
story += [P(f"With three dismissals (Table III), ICDC drops the largest component from {N} to {icdc3} "
            f"(-{red(icdc3):.0f}%) and Betweenness/ISC go further still; dismissing the popular employees (DC) "
            f"only reaches {dc3} (-{red(dc3):.0f}%), barely above random, and CLC is the worst.", st_body)]
story += [P(f"TABLE III<br/>Verdict at k={K} dismissals (network of {N})", st_tcap), table_verdict()]

story += [P("V.&nbsp;&nbsp;Discussion", st_h1)]
story += [P("<i>Popular is not critical.</i> The most-connected employee is usually popular <i>within</i> their "
            "own group, where ties are redundant: removing them cuts no path. What contains a spread is the "
            "<i>articulator</i> — the link between groups — even with few contacts.", st_body)]
story += [P("<i>ICDC at the right cost.</i> Betweenness is the gold standard for bridges but costs O(n&middot;m). "
            "ICDC reaches the same containment tier by combining local signals (ISC, CLC) with distance, without "
            "enumerating all shortest paths, and it also captures neighborhood cohesion that Betweenness ignores. "
            "An honest limitation: ICDC scores only nodes adjacent to a leaf (ISC requires a minimum-degree "
            "neighbor), so a leaf-less articulator would get ISC=0 and fall into a blind spot that Betweenness "
            "still covers. Here the caveat is not triggered — every articulator has an intern attached, so "
            "ICDC ranks all seven of them at the top (the Director, node 2, included, at rank 4).", st_body)]

story += [P("VI.&nbsp;&nbsp;Conclusion", st_h1)]
story += [P("Applying ICDC to containment shows that the centrality flagging the best spreaders also flags the "
            "best shut-down targets. To stop a spread in a company, the effective target is not the most "
            "connected employee but the articulators that stitch the groups together — and ICDC finds them "
            "automatically, at the level of the most expensive bridge metric and far above popularity. "
            "<b>Shut down the bridge, not the popular node.</b>", st_body)]

story += [P("References", st_h1)]
refs=[ '[1] M. Chiranjeevi, V. S. Dhuli, M. K. Enduri, and L. R. Cenkeramaddi, "ICDC: Ranking Influential '
      'Nodes in Complex Networks Based on Isolating and Clustering Coefficient Centrality Measures," '
      '<i>IEEE Access</i>, vol. 11, pp. 126195-126208, 2023, doi: 10.1109/ACCESS.2023.3328345.',
      '[2] U. Brandes, "A faster algorithm for betweenness centrality," <i>J. Math. Sociol.</i>, vol. 25, '
      'no. 2, pp. 163-177, 2001.',
      '[3] R. Pastor-Satorras and A. Vespignani, "Immunization of complex networks," <i>Phys. Rev. E</i>, '
      'vol. 65, no. 3, 036104, 2002.',
      '[4] M. E. J. Newman, "The structure and function of complex networks," <i>SIAM Review</i>, vol. 45, '
      'no. 2, pp. 167-256, 2003.']
story += [P(r, st_ref) for r in refs]

# --------------------------------------------------------------------- doc
def build():
    W,H = letter
    lm,rm,tm,bm = 45,45,54,54
    usable=W-lm-rm; gap=18; colW=(usable-gap)/2
    headerH=210
    header=Frame(lm, H-tm-headerH, usable, headerH, id="h", leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0)
    # Fig. 1 full-width: moldura que ocupa a largura toda, logo abaixo do cabeçalho
    figH=250; figTop=H-tm-headerH-12
    figFrame=Frame(lm, figTop-figH, usable, figH, id="fig", leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=2)
    cTop=figTop-figH-12; cH=cTop-bm
    f1=Frame(lm, bm, colW, cH, id="c1", leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=2)
    f2=Frame(lm+colW+gap, bm, colW, cH, id="c2", leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=2)
    g1=Frame(lm, bm, colW, H-tm-bm, id="m1", leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=2)
    g2=Frame(lm+colW+gap, bm, colW, H-tm-bm, id="m2", leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=2)
    out=os.path.join(ROOT,"artigo","artigo-ieee.pdf")
    doc=BaseDocTemplate(out, pagesize=letter, leftMargin=lm,rightMargin=rm,topMargin=tm,bottomMargin=bm)
    doc.addPageTemplates([PageTemplate(id="first", frames=[header,figFrame,f1,f2]),
                          PageTemplate(id="main",  frames=[g1,g2])])
    doc.build(story)
    return out, doc.page

out, pages = build()
print("PDF gerado:", out, f"({os.path.getsize(out)} bytes, {pages} páginas)")
print(f"Veredito: ICDC -{red(icdc3):.0f}% (35->{icdc3}) | DC -{red(dc3):.0f}% | Betw -{red(bw3):.0f}%")
