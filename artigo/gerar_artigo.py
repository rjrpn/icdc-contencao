#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gera o artigo da etapa (artigo.html, EM INGLÊS) e os slides (PT) a partir dos
DADOS REAIS já embutidos em contencao.html (nós, arestas, métricas, rankings e
curvas de alcance SIR). Tudo determinístico: grafo, gráficos SVG e tabelas vêm
dos números rodados pelo MainContencao. Rode:  python3 artigo/gerar_artigo.py
"""
import re, json, os, html
from decimal import Decimal, ROUND_HALF_UP

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def r1(x):  # 1 casa decimal em HALF_UP (igual ao printf do Java) — mantém os
            # números idênticos entre console Java, artigo e PDF (ex.: 3.55 -> 3.6)
    return str(Decimal(repr(float(x))).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))

def load_data():
    src = open(os.path.join(ROOT, "contencao.html"), encoding="utf-8").read()
    m = re.search(r'const DATA = (\{.*?\});\nconst PALETTE', src, re.S)
    return json.loads(m.group(1))

D = load_data()
N = D["n"]; MAXK = D["maxK"]
NODES = {n["data"]["label"]: n for n in D["nodes"]}   # label "13" -> node
ID2NODE = {int(k): v for k, v in NODES.items()}
PALETTE = {"Diretoria":"#7c3aed","Operacoes":"#2563eb","Financeiro":"#059669",
           "Compras":"#d97706","Comercial":"#db2777","RH":"#0891b2","TI":"#65a30d"}
STRAT_COLOR = {"ICDC":"#dc2626","Betweenness":"#7c3aed","DC":"#2563eb",
               "ISC":"#0891b2","CLC":"#d97706","Aleatorio":"#94a3b8"}
# rótulos PT (slides) e EN (artigo)
STRAT_LABEL = {"ICDC":"ICDC","Betweenness":"Betweenness","DC":"Grau (DC)",
               "ISC":"ISC","CLC":"CLC","Aleatorio":"Aleatório"}
STRAT_LABEL_EN = {"ICDC":"ICDC","Betweenness":"Betweenness","DC":"Degree (DC)",
                  "ISC":"ISC","CLC":"CLC","Aleatorio":"Random"}
# tradução dept/cargo só para a SAÍDA do artigo (a rede em Java segue em PT)
DEPT_EN = {"Diretoria":"Executive","Operacoes":"Operations","Financeiro":"Finance",
           "Compras":"Procurement","Comercial":"Sales","RH":"HR","TI":"IT"}
ROLE_EN = {"CEO":"CEO","Diretor Fin/Compras":"Fin/Proc Director","Assessor":"Adviser",
           "Operador":"Operator","Coordenador Ops":"Ops Coordinator","Terceirizado":"Contractor",
           "Analista Fin.":"Fin. Analyst","Analista-chefe (NF)":"Lead Analyst (invoices)",
           "Estagiário":"Intern","Comprador":"Buyer","Comprador-chave":"Key Buyer",
           "Assistente":"Assistant","Vendedor":"Salesperson","Key Account":"Key Account",
           "Analista RH":"HR Analyst","Gerente RH":"HR Manager","Jurídico":"Legal",
           "Suporte":"IT Support","Coordenador TI":"IT Coordinator"}

# adjacência
adj = {int(k.replace("n","")): [] for n in D["nodes"] for k in [n["data"]["id"]]}
for e in D["edges"]:
    u = int(e["data"]["source"][1:]); v = int(e["data"]["target"][1:])
    adj[u].append(v); adj[v].append(u)

def largest_component(removed):
    alive = [v for v in adj if v not in removed]
    seen = set(); best = 0
    for s in alive:
        if s in seen: continue
        sz = 0; st = [s]; seen.add(s)
        while st:
            c = st.pop(); sz += 1
            for nb in adj[c]:
                if nb not in removed and nb not in seen:
                    seen.add(nb); st.append(nb)
        best = max(best, sz)
    return best

# Curvas LCC vêm do JAVA (fonte única de verdade); para o Aleatório, o Java usa
# a MÉDIA de 50 ordens de remoção — não uma única amostra. Usar a média aqui
# evita que um sorteio "de sorte" faça o Aleatório parecer melhor que o ICDC.
LCC = {s: D["lcc"][s] for s in D["lcc"]}
REACH = {s: D["reach"][s] for s in D["reach"]}

# ---------------------------------------------------------------- SVG helpers
def line_chart(curves, ymax, ytitle, fmt="{:.0f}", xlabel="demissões (k)", labels=STRAT_LABEL):
    W,H,L,R,T,B = 560,300,52,150,18,40
    px = lambda k: L+(W-L-R)*(k/MAXK)
    py = lambda v: H-B-(H-B-T)*(v/ymax)
    s = [f'<svg viewBox="0 0 {W} {H}" class="chart" xmlns="http://www.w3.org/2000/svg">']
    for gy in range(0, int(ymax)+1, max(1,int(ymax)//5)):
        y=py(gy); s.append(f'<line x1="{L}" y1="{y:.1f}" x2="{W-R}" y2="{y:.1f}" stroke="#eef2f7"/>')
        s.append(f'<text x="{L-8}" y="{y+3:.1f}" font-size="10" fill="#64748b" text-anchor="end">{fmt.format(gy)}</text>')
    for k in range(MAXK+1):
        s.append(f'<text x="{px(k):.1f}" y="{H-B+14}" font-size="10" fill="#64748b" text-anchor="middle">{k}</text>')
    s.append(f'<text x="{(L+W-R)/2:.0f}" y="{H-4}" font-size="11" fill="#334155" text-anchor="middle">{xlabel}</text>')
    s.append(f'<text x="14" y="{(T+H-B)/2:.0f}" font-size="11" fill="#334155" text-anchor="middle" transform="rotate(-90 14 {(T+H-B)/2:.0f})">{ytitle}</text>')
    order = ["ICDC","Betweenness","ISC","DC","CLC","Aleatorio"]
    for i,st in enumerate([x for x in order if x in curves]):
        c = curves[st]; col = STRAT_COLOR[st]
        d = "".join(("M" if k==0 else "L")+f"{px(k):.1f} {py(c[k]):.1f} " for k in range(len(c)))
        s.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="2.4"/>')
        for k in range(len(c)):
            s.append(f'<circle cx="{px(k):.1f}" cy="{py(c[k]):.1f}" r="2.4" fill="{col}"/>')
        ly=T+8+i*20
        s.append(f'<line x1="{W-R+6}" y1="{ly}" x2="{W-R+24}" y2="{ly}" stroke="{col}" stroke-width="2.4"/>')
        s.append(f'<text x="{W-R+28}" y="{ly+3}" font-size="11" fill="#334155">{labels[st]}</text>')
    s.append('</svg>')
    return "".join(s)

def bar_chart(values, ytitle, fmt="{:.0f}%", labels=STRAT_LABEL):
    W,H,L,R,T,B = 560,300,48,16,18,54
    vmax = max(v for _,v in values)*1.15 or 1
    bw = (W-L-R)/len(values)*0.62
    px = lambda i: L+(W-L-R)*((i+0.5)/len(values))
    py = lambda v: H-B-(H-B-T)*(v/vmax)
    s=[f'<svg viewBox="0 0 {W} {H}" class="chart" xmlns="http://www.w3.org/2000/svg">']
    for gy in range(0, int(vmax)+1, max(1,int(vmax)//5)):
        y=py(gy); s.append(f'<line x1="{L}" y1="{y:.1f}" x2="{W-R}" y2="{y:.1f}" stroke="#eef2f7"/>')
        s.append(f'<text x="{L-8}" y="{y+3:.1f}" font-size="10" fill="#64748b" text-anchor="end">{fmt.format(gy)}</text>')
    for i,(st,v) in enumerate(values):
        x=px(i); y=py(v); col=STRAT_COLOR[st]
        s.append(f'<rect x="{x-bw/2:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{H-B-y:.1f}" rx="3" fill="{col}"/>')
        s.append(f'<text x="{x:.1f}" y="{y-5:.1f}" font-size="10.5" font-weight="700" fill="#334155" text-anchor="middle">{fmt.format(v)}</text>')
        s.append(f'<text x="{x:.1f}" y="{H-B+16:.1f}" font-size="10" fill="#475569" text-anchor="middle">{labels[st]}</text>')
    s.append(f'<text x="14" y="{(T+H-B)/2:.0f}" font-size="11" fill="#334155" text-anchor="middle" transform="rotate(-90 14 {(T+H-B)/2:.0f})">{ytitle}</text>')
    s.append('</svg>')
    return "".join(s)

def network_svg(highlight=None, dept_label=DEPT_EN):
    highlight = set(highlight or [])
    xs=[n["position"]["x"] for n in D["nodes"]]; ys=[n["position"]["y"] for n in D["nodes"]]
    minx,maxx,miny,maxy=min(xs),max(xs),min(ys),max(ys)
    pad=46; W=maxx-minx+2*pad; H=maxy-miny+2*pad
    tx=lambda x:x-minx+pad; ty=lambda y:y-miny+pad
    s=[f'<svg viewBox="0 0 {W} {H}" class="net" xmlns="http://www.w3.org/2000/svg">']
    for e in D["edges"]:
        u=int(e["data"]["source"][1:]); v=int(e["data"]["target"][1:])
        a=ID2NODE[u]["position"]; b=ID2NODE[v]["position"]
        s.append(f'<line x1="{tx(a["x"]):.0f}" y1="{ty(a["y"]):.0f}" x2="{tx(b["x"]):.0f}" y2="{ty(b["y"]):.0f}" stroke="#cbd5e1" stroke-width="1.4"/>')
    for n in D["nodes"]:
        d=n["data"]; x=tx(n["position"]["x"]); y=ty(n["position"]["y"])
        col=PALETTE.get(d["dept"],"#94a3b8")
        ring = (' stroke="#dc2626" stroke-width="4"' if int(d["label"]) in highlight else ' stroke="#0f172a" stroke-width="2.5"' if d["broker"] else ' stroke="#1e293b" stroke-width="1.5"')
        r = 17 if d["broker"] else 14
        if d["broker"]:
            s.append(f'<rect x="{x-r:.0f}" y="{y-r:.0f}" width="{2*r}" height="{2*r}" rx="4" transform="rotate(45 {x:.0f} {y:.0f})" fill="{col}"{ring}/>')
        else:
            s.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="{col}"{ring}/>')
        s.append(f'<text x="{x:.0f}" y="{y+4:.0f}" font-size="12" font-weight="700" fill="#fff" text-anchor="middle">{d["label"]}</text>')
    s.append('</svg>')
    return "".join(s)

# ---------------------------------------------------------------- tabelas
def topn(metric_key, n=6):
    items=[(int(lbl), nd["data"][metric_key]) for lbl,nd in NODES.items()]
    items.sort(key=lambda t:(-t[1], t[0]))
    return items[:n]

def fnum(v, dec=3): return f"{v:.{dec}f}"

def centralidade_rows(ids):
    rows=""
    for i in ids:
        d=ID2NODE[i]["data"]
        dept=DEPT_EN.get(d['dept'],d['dept']); role=ROLE_EN.get(d['role'],d['role'])
        rows+=(f"<tr><td>{i}</td><td>{dept}</td><td>{html.escape(role)}</td>"
               f"<td class='b'>{'♦' if d['broker'] else ''}</td>"
               f"<td>{d['degree']}</td><td>{fnum(d['dc'])}</td><td>{fnum(d['clc'])}</td>"
               f"<td>{d['isc']:.0f}</td><td>{d['betw']:.1f}</td><td class='hl'>{fnum(d['icdc'],4)}</td></tr>")
    return rows

brokers=[i for i in ID2NODE if ID2NODE[i]["data"]["broker"]]
ops=sorted([i for i in ID2NODE if ID2NODE[i]["data"]["dept"]=="Operacoes" and not ID2NODE[i]["data"]["broker"]],
           key=lambda i:-ID2NODE[i]["data"]["degree"])[:4]
tab_ids=sorted(set(brokers+ops))

def top6_table():
    metrics=[("dc","DC"),("isc","ISC"),("clc","CLC"),("betw","Betw"),("icdc","ICDC")]
    rows=""
    for key,lab in metrics:
        cells="".join(f"<td>{i}</td>" for i,_ in topn(key,6))
        rows+=f"<tr><th>{lab}</th>{cells}</tr>"
    return rows

K=3
reach0=REACH["Aleatorio"][0]
def veredito_rows():
    rows=""
    for st in ["ICDC","Betweenness","ISC","DC","CLC","Aleatorio"]:
        l3=LCC[st][K]; r3=REACH[st][K]
        dl=100*(N-l3)/N; dr=100*(reach0-r3)/reach0
        demit=", ".join(str(x) for x in D["rankings"][st][:K])
        rows+=(f"<tr><td>{STRAT_LABEL_EN[st]}</td><td>{l3}/{N}</td><td>−{dl:.0f}%</td>"
               f"<td>{r1(r3)}</td><td>−{dr:.0f}%</td><td>{demit}</td></tr>")
    return rows

icdc_lcc3=LCC["ICDC"][K]; dc_lcc3=LCC["DC"][K]
icdc_red=100*(N-icdc_lcc3)/N; dc_red=100*(N-dc_lcc3)/N
bar_lcc=[(st,100*(N-LCC[st][K])/N) for st in ["ICDC","Betweenness","ISC","DC","CLC","Aleatorio"]]
bar_reach=[(st,100*(reach0-REACH[st][K])/reach0) for st in ["ICDC","Betweenness","ISC","DC","CLC","Aleatorio"]]
n_edges=len(D["edges"]); n_depts=len(set(ID2NODE[i]["data"]["dept"] for i in ID2NODE))

# ---------------------------------------------------------------- ARTIGO (EN)
HTML = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<title>Containing a spread with ICDC</title>
<style>
 :root{{--ink:#1e293b;--mut:#64748b;--acc:#dc2626;--line:#e2e8f0}}
 *{{box-sizing:border-box}}
 body{{font-family:Georgia,"Times New Roman",serif;color:var(--ink);max-width:820px;margin:0 auto;padding:48px 40px 80px;line-height:1.6;background:#fff}}
 h1{{font-size:25px;line-height:1.25;margin:0 0 6px}}
 .sub{{color:var(--mut);font-size:14px;margin-bottom:4px}}
 .meta{{color:var(--mut);font-size:13px;font-style:italic;border-bottom:2px solid var(--ink);padding-bottom:14px;margin-bottom:22px}}
 h2{{font-size:17px;border-bottom:1px solid var(--line);padding-bottom:5px;margin:34px 0 12px}}
 h3{{font-size:14.5px;margin:20px 0 6px}}
 p{{margin:9px 0;text-align:justify}}
 .abstract{{background:#f8fafc;border-left:4px solid var(--acc);padding:14px 18px;font-size:14px;border-radius:0 6px 6px 0}}
 .abstract b{{letter-spacing:.04em}}
 .formula{{background:#0f172a;color:#f1f5f9;padding:12px 16px;border-radius:6px;font-family:"SF Mono",Consolas,monospace;font-size:13.5px;overflow-x:auto;text-align:center;margin:14px 0}}
 figure{{margin:20px 0;text-align:center}}
 figcaption{{font-size:12.5px;color:var(--mut);margin-top:8px;text-align:center}}
 .net{{width:100%;height:auto;border:1px solid var(--line);border-radius:8px;background:#fcfdfe}}
 .chart{{width:100%;max-width:620px;height:auto}}
 .charts2{{display:flex;gap:16px;flex-wrap:wrap;justify-content:center}}
 .charts2 figure{{flex:1;min-width:300px;margin:8px 0}}
 table{{border-collapse:collapse;width:100%;font-family:-apple-system,"Segoe UI",sans-serif;font-size:12.5px;margin:8px 0}}
 th,td{{border:1px solid var(--line);padding:5px 8px;text-align:center}}
 th{{background:#f1f5f9;font-weight:700}}
 td.hl,th.hl{{background:#fef2f2;font-weight:700}}
 td:nth-child(3){{text-align:left}}
 td.b{{color:var(--acc);font-weight:700}}
 .legend{{display:flex;flex-wrap:wrap;gap:8px 16px;justify-content:center;font-size:12px;color:#475569;margin-top:6px}}
 .legend .it{{display:flex;align-items:center;gap:6px}}
 .dot{{width:12px;height:12px;border-radius:50%;display:inline-block}}
 .key{{background:#fffbeb;border:1px solid #fde68a;border-radius:6px;padding:10px 14px;font-size:13.5px;margin:14px 0}}
 .ref{{font-size:12.5px;color:#334155}}
 code{{background:#f1f5f9;padding:1px 5px;border-radius:4px;font-size:12.5px}}
 @media print{{body{{padding:0 6mm;max-width:none}} h2{{page-break-after:avoid}} figure,table{{page-break-inside:avoid}}}}
</style></head>
<body>

<h1>Who to shut down to stop a spread:<br>containing corporate fraud with the ICDC centrality</h1>
<div class="sub">Applying the ICDC methodology (Chiranjeevi et al., IEEE Access 2023) to the node-removal immunization problem</div>
<div style="color:#1e293b;font-size:14.5px;font-weight:600;margin:6px 0 1px">Riron de Mesquita Gondim Pereira &middot; David Alencar Alexandria Dantas</div>
<div style="color:#64748b;font-size:12.5px;margin-bottom:2px">Advisor: Pedro Gabriel Caliope Dantas Pinheiro</div>
<div class="meta">Problem Solving with Graphs · 2026 · Application stage — case study</div>

<div class="abstract">
<b>ABSTRACT.</b> The <b>ICDC</b> centrality (<i>Isolating–Clustering–Distance Centrality</i>) was proposed to
rank the most influential nodes of a network — the best <i>starting points</i> for a spread. Here we apply the
same methodology to the <b>dual</b> problem: given a network of employees in which a <b>fraud scheme spreads
through collusion</b>, <b>who should we shut down (dismiss) to contain the spread</b> with the fewest dismissals?
We model a company of {N} employees across {n_depts} departments, rank the employees by DC, CLC, ISC,
Betweenness and ICDC, and simulate dismissing the <i>top-k</i> of each metric, measuring <b>network
fragmentation</b> (largest connected component) and <b>residual spread</b> (SIR model). With only
<b>k=3 dismissals</b>, removing the articulators that ICDC flags shrinks the largest component by
<b>{icdc_red:.0f}%</b>, versus only <b>{dc_red:.0f}%</b> when dismissing the most <b>popular</b> employees
(degree/DC). ICDC matches Betweenness (the gold standard for bridge detection) and far outperforms the
popularity metrics. Conclusion: <b>to stop a spread, shut down the bridge, not the popular node.</b>
</div>

<h2>1. Problem</h2>
<p>In the previous stage we used ICDC to answer “where does a spread <i>start strongest</i>” — choosing seeds
that <i>maximize</i> reach. Here we invert the question, which already appeared on the central-question slide:
<b>“who to shut down to stop a spread”</b>. This is the <b>node-removal immunization / containment</b> problem:
identifying and removing the employees whose absence most <i>breaks</i> the propagation paths.</p>
<p>The scenario: a company where a <b>fraud scheme</b> can only be sustained through <b>cross-department
collusion</b> (a fake invoice must pass through Procurement, Finance and Executive approval). The fraud spreads
from colleague to colleague. <b>Shutting down = dismissing = removing the node</b> (it takes its ties with it).
The goal is to contain the spread <b>while dismissing as few people as possible</b> — dismissals are costly and
disrupt operations.</p>

<h2>2. Methodology</h2>
<h3>2.1 The centralities</h3>
<p>We fully reuse the Part I/II engine. For each employee <code>v</code>:</p>
<div class="formula">
DC(v)=deg(v)/(n−1) &nbsp;·&nbsp; CLC(v)=2·e(v)/(k(v)(k(v)−1)) &nbsp;·&nbsp; ISC(v)=|N(v)∩D<sub>δ</sub>|·deg(v)
</div>
<div class="formula">
ICDC(v) = ( ISC(v) / n ) × Σ<sub>u≠v</sub> [ √CLC(u) / d(v,u) ] &nbsp;&nbsp;(eq. 7)
</div>
<p>We add <b>Betweenness</b> (Brandes’ algorithm) — the classic “bridge / broker” metric — as a strong
baseline, plus <b>Random</b> removal as a floor. Containment intuition: ISC measures how much <code>v</code>
isolates parts of the network, CLC measures neighborhood cohesion, and distance brings <code>v</code> closer to
the rest; ICDC fuses the three and tends to flag the <b>articulators</b> — exactly the nodes whose removal
fragments the network.</p>

<h3>2.2 The company model</h3>
<p>The network has {N} employees, {n_edges} interactions and {n_depts} departments. The topology is designed to
<b>separate degree from articulation</b> — the point that distinguishes a good strategy from a naive one:</p>
<ul>
<li><b>Workers</b> in each department form dense cliques: high degree and high CLC, yet the team stays connected
without any single one of them. Dismissing them barely fragments anything — this is the <b>DC trap</b>.</li>
<li><b>Brokers (♦)</b> are the <b>only links between departments</b> (bridges), of modest degree, each with one
intern (a leaf) attached. The leaf turns on ISC; the cohesive neighborhood turns on CLC; the bridge position
turns on articulation — which is why ICDC elects them. They are the “backbone of the collusion”.</li>
</ul>
<figure>{network_svg(highlight=D['rankings']['ICDC'][:3])}
<div class="legend">{''.join(f'<span class="it"><span class="dot" style="background:{c}"></span>{DEPT_EN[d]}</span>' for d,c in PALETTE.items())}
<span class="it"><span class="dot" style="background:#fff;border:2px solid #0f172a;border-radius:3px"></span>♦ articulator (broker)</span>
<span class="it"><span class="dot" style="background:#fff;border:3px solid #dc2626"></span>top-3 ICDC (dismissed)</span></div>
<figcaption><b>Figure 1.</b> The company network. Each color is a department; diamonds are articulators.
The red outline marks the 3 articulators ICDC tells us to dismiss.</figcaption></figure>

<h3>2.3 The containment experiment</h3>
<p>For each metric, we rank employees by dismissal priority and, for <code>k=0…{MAXK}</code>, remove the
<i>top-k</i> and measure:</p>
<ul>
<li><b>Fragmentation (structural):</b> size of the <b>largest connected component</b> (LCC) of the residual
network. Smaller = more broken = the fraud reaches fewer people. This is the headline metric (deterministic).</li>
<li><b>Residual spread (epidemiological):</b> average reach (<b>SIR</b> model, β=γ=0.15) of a fraud that breaks
out at a <b>random</b> surviving employee — averaged over many outbreaks, robust to where it starts.</li>
</ul>

<h2>3. Results</h2>
<p>Table 1 shows the centralities of the articulators and of the highest-degree workers. Note the dissociation:
operators 4–10 have <b>high degree/DC and CLC</b> but <b>ISC=0, low Betweenness and ICDC=0</b>; the brokers have
modest degree but <b>high ISC, Betweenness and ICDC</b>. ICDC, like Betweenness, “sees” the articulators that DC
ignores.</p>

<table>
<caption style="caption-side:top;text-align:left;font-size:12px;color:var(--mut);margin-bottom:4px">
<b>Table 1.</b> Centralities: articulators (♦) vs. the dense-clique workers.</caption>
<tr><th>id</th><th>dept</th><th>role</th><th>♦</th><th>deg</th><th>DC</th><th>CLC</th><th>ISC</th><th>Betw</th><th class="hl">ICDC</th></tr>
{centralidade_rows(tab_ids)}
</table>

<table>
<caption style="caption-side:top;text-align:left;font-size:12px;color:var(--mut);margin:10px 0 4px">
<b>Table 2.</b> Top-6 dismissal priorities by metric (employee ids).</caption>
<tr><th>metric</th><th>1st</th><th>2nd</th><th>3rd</th><th>4th</th><th>5th</th><th>6th</th></tr>
{top6_table()}
</table>
<p>DC and CLC spend their dismissals inside the Operations clique (4–10); ISC, Betweenness and ICDC point to the
brokers (11, 16, 21, 2, 26…) — the bridges of the collusion.</p>

<div class="charts2">
<figure>{line_chart(LCC, N, "largest component (LCC)", xlabel="employees dismissed (k)", labels=STRAT_LABEL_EN)}
<figcaption><b>Figure 2.</b> Fragmentation: largest connected component after dismissing the top-k.
The lower, the better the containment.</figcaption></figure>
<figure>{line_chart(REACH, max(max(v) for v in REACH.values()), "fraud reach (SIR)", "{:.0f}", xlabel="employees dismissed (k)", labels=STRAT_LABEL_EN)}
<figcaption><b>Figure 3.</b> Residual spread: average reach of a fraud after dismissing the top-k.</figcaption></figure>
</div>

<div class="charts2">
<figure>{bar_chart(bar_lcc, "largest-component reduction", labels=STRAT_LABEL_EN)}
<figcaption><b>Figure 4.</b> Largest-component reduction with <b>k={K}</b> dismissals.</figcaption></figure>
<figure>{bar_chart(bar_reach, "spread reduction", labels=STRAT_LABEL_EN)}
<figcaption><b>Figure 5.</b> Fraud-reach reduction with <b>k={K}</b> dismissals.</figcaption></figure>
</div>

<table>
<caption style="caption-side:top;text-align:left;font-size:12px;color:var(--mut);margin:10px 0 4px">
<b>Table 3.</b> Verdict at k={K} dismissals (network of {N} employees).</caption>
<tr><th>strategy</th><th>LCC</th><th>↓ fragment.</th><th>SIR reach</th><th>↓ spread</th><th>who is dismissed</th></tr>
{veredito_rows()}
</table>

<div class="key"><b>Reading.</b> With 3 dismissals, ICDC brings the largest component down from {N} to
{icdc_lcc3} ({icdc_red:.0f}%), and Betweenness/ISC go even further — all in the same elite tier. Dismissing the
<b>popular</b> employees (DC) only brings it to {dc_lcc3} ({dc_red:.0f}%), barely above <b>random</b>; CLC, which
targets the most cohesive clique, is the worst of all.</div>

<h2>4. Discussion</h2>
<p><b>Popular ≠ critical.</b> The central result is the dissociation between <b>degree</b> and <b>criticality</b>.
The employee with the most contacts is usually popular <i>within</i> their own group, where there is redundancy:
removing them cuts no path. What contains a spread is the <b>articulator</b> — the link between groups — even with
few contacts.</p>
<p><b>ICDC ≈ Betweenness, at the right cost.</b> Betweenness is the gold standard for finding bridges, but it
costs O(n·m). ICDC reaches the same containment tier by combining local signals (ISC, CLC) with distance, without
enumerating all shortest paths, and it additionally captures neighborhood cohesion that Betweenness ignores. Both
crush DC, CLC and Random.</p>
<p><b>Honest limitation.</b> ICDC scores only nodes adjacent to leaves (ISC requires a minimum-degree neighbor):
a “pure” articulator with no leaf nearby would get ISC=0 and fall into a blind spot that Betweenness still covers.
In this network the caveat is not triggered — every articulator has a subordinate/intern attached, so ICDC ranks
all seven of them at the top (the Director, node 2, included, at rank 4). The blind spot remains a known frontier
of the metric for graphs where an articulator has no low-degree neighbor.</p>

<h2>5. Conclusion</h2>
<p>Applying ICDC to the containment problem shows that the same centrality that flags the best <i>spreaders</i>
also flags the best <i>shut-down targets</i>. To stop a spread in a company, the effective strategy is not to cut
the most connected, but the <b>articulators</b> that stitch the groups together — and ICDC finds them
automatically, at the level of the most expensive bridge metric and far above popularity.
<b>Shut down the bridge, not the popular node.</b></p>

<h2>Reproducibility &amp; reference</h2>
<p class="ref">Numbers, graph and charts produced by <code>MainContencao</code> (Java) and
<code>artigo/gerar_artigo.py</code> from the network in <code>CompanyNetwork.java</code>.
Interactive demo: <code>contencao.html</code>. Engine (Graph, CentralityMetrics, ICDC, SIRSimulation)
reused from Part I/II.</p>
<p class="ref">M. Chiranjeevi, V. S. Dhuli, M. K. Enduri, and L. R. Cenkeramaddi,
&ldquo;ICDC: Ranking Influential Nodes in Complex Networks Based on Isolating and Clustering
Coefficient Centrality Measures,&rdquo; <i>IEEE Access</i>, vol. 11, pp. 126195&ndash;126208, 2023,
doi: 10.1109/ACCESS.2023.3328345.</p>

</body></html>"""

out = os.path.join(ROOT, "artigo", "artigo.html")
open(out, "w", encoding="utf-8").write(HTML)
print("Article generated:", out, f"({len(HTML)} bytes)")
print(f"ICDC LCC@k3={icdc_lcc3} (-{icdc_red:.0f}%) | DC LCC@k3={dc_lcc3} (-{dc_red:.0f}%)")

# ============================================================================
# SLIDES — deck reusando deck-stage.js (mesmo componente da Parte I/II) — PT
# ============================================================================
def chips(ids):
    return " ".join(f'<span class="chip">{i}</span>' for i in ids)

SLIDES = []
def slide(label, body, cls=""):
    SLIDES.append(f'<section data-label="{label}"{" class="+chr(34)+cls+chr(34) if cls else ""}>{body}</section>')

slide("01 Capa", """
  <div class="pad center">
    <div class="eyebrow">Resolução de Problemas com Grafos · 2026 · Etapa de aplicação</div>
    <h1 class="big">Quem desligar<br>para impedir um <span class="acc">alastramento</span></h1>
    <p class="lead">Aplicando a centralidade <b>ICDC</b> à contenção de uma fraude que se
    alastra por conluio numa empresa. <span class="mut">Desligar = demitir = remover o nó.</span></p>
    <div class="foot">ICDC · Chiranjeevi et al., IEEE Access 2023 — problema dual: imunização por remoção de nós</div>
  </div>""", "cover")

slide("02 Recap", """
  <div class="pad">
    <div class="eyebrow">§ 1 · de onde viemos</div>
    <h2>Antes: <span class="mut">por onde a propagação começa mais forte</span></h2>
    <p class="lead">Na Parte I/II o ICDC escolheu as <b>sementes</b> que <b>maximizam</b> o alcance —
    as pontes espalham mais que os clusters densos.</p>
    <div class="flip">
      <div class="card"><div class="k">Parte I/II</div><div class="v">maximizar</div><div class="d">quem <b>infectar</b> para espalhar?</div></div>
      <div class="arrow">→</div>
      <div class="card hot"><div class="k">esta etapa</div><div class="v">minimizar</div><div class="d">quem <b>desligar</b> para conter?</div></div>
    </div>
    <p class="lead">Mesma intuição, invertida: os nós que mais <b>habilitam</b> a propagação são os
    que, <b>removidos</b>, mais a <b>contêm</b>.</p>
    <div class="foot">ICDC aplicado · Contenção</div>
  </div>""")

slide("03 Cenario", """
  <div class="pad">
    <div class="eyebrow">§ 2 · o cenário</div>
    <h2>Uma fraude que se alastra por <span class="acc">conluio</span></h2>
    <div class="cols">
      <div>
        <p class="lead"><b>Nós</b> = funcionários. <b>Arestas</b> = quem interage com quem.
        A fraude (nota fria) só se sustenta cruzando áreas: Compras → Financeiro → aprovação da Diretoria.</p>
        <p class="lead"><b>Desligar = demitir = remover o nó</b> — ele leva os laços junto.</p>
      </div>
      <div class="big-q">
        <div class="q">A pergunta</div>
        <div class="qbig">Quem demitir para conter o alastramento com o <span class="acc">menor número</span> de desligamentos?</div>
      </div>
    </div>
    <div class="foot">ICDC aplicado · Contenção</div>
  </div>""")

slide("04 Rede", f"""
  <div class="pad">
    <div class="eyebrow">§ 3 · a rede da empresa · {N} funcionários · {n_edges} interações · {n_depts} departamentos</div>
    <h2>Panelinhas densas, ligadas por <span class="acc">articuladores</span></h2>
    <div class="netwrap">{network_svg(highlight=D['rankings']['ICDC'][:3], dept_label=None)}</div>
    <div class="foot">cada cor = departamento · losango ♦ = articulador (única ponte entre grupos) · contorno vermelho = top-3 ICDC</div>
  </div>""", "tight")

slide("05 Popular", """
  <div class="pad">
    <div class="eyebrow">§ 4 · a chave de tudo</div>
    <h2>Popular <span class="mut">≠</span> <span class="acc">crítico</span></h2>
    <div class="flip">
      <div class="card"><div class="k">o popular (grau alto)</div><div class="d">muitos contatos <b>dentro</b> do próprio grupo. Há redundância: tirá-lo não corta caminho nenhum.</div><div class="tag">demitir ⇒ rede quase intacta</div></div>
      <div class="card hot"><div class="k">o articulador (ponte)</div><div class="d">poucos contatos, mas é o <b>único elo</b> entre grupos. Tirá-lo <b>parte a rede em pedaços</b>.</div><div class="tag hot">demitir ⇒ alastramento contido</div></div>
    </div>
    <p class="lead">Toda métrica de contenção se resume a: ela acha o <b>popular</b> ou o <b>articulador</b>?</p>
    <div class="foot">ICDC aplicado · Contenção</div>
  </div>""")

slide("06 Metricas", f"""
  <div class="pad">
    <div class="eyebrow">§ 5 · as métricas comparadas</div>
    <h2>Quem cada métrica manda demitir</h2>
    <table class="t">
      <tr><th>métrica</th><th>o que vê</th><th>top-3</th><th>acha…</th></tr>
      <tr><td>DC (grau)</td><td>nº de contatos</td><td>{chips(D['rankings']['DC'][:3])}</td><td class="bad">o popular</td></tr>
      <tr><td>CLC</td><td>coesão local</td><td>{chips(D['rankings']['CLC'][:3])}</td><td class="bad">o do grupo</td></tr>
      <tr><td>ISC</td><td>isolamento/ponte</td><td>{chips(D['rankings']['ISC'][:3])}</td><td class="good">o articulador</td></tr>
      <tr><td>Betweenness</td><td>caminhos mínimos</td><td>{chips(D['rankings']['Betweenness'][:3])}</td><td class="good">o articulador</td></tr>
      <tr class="hl"><td><b>ICDC</b></td><td>ponte+coesão+distância</td><td>{chips(D['rankings']['ICDC'][:3])}</td><td class="good"><b>o articulador</b></td></tr>
    </table>
    <div class="formula">ICDC(v) = ( ISC(v) / n ) × Σ<sub>u≠v</sub> [ √CLC(u) / d(v,u) ]&nbsp;&nbsp;(eq. 7)</div>
    <div class="foot">ICDC aplicado · Contenção</div>
  </div>""")

slide("07 Experimento", """
  <div class="pad">
    <div class="eyebrow">§ 6 · como medir</div>
    <h2>Demitir os <span class="acc">top-k</span> e medir o estrago contido</h2>
    <div class="flip">
      <div class="card"><div class="k">fragmentação · estrutural</div><div class="v">maior componente (LCC)</div><div class="d">tamanho do maior pedaço conexo da rede que sobra. Menor = mais quebrada.</div></div>
      <div class="card"><div class="k">alastramento · SIR</div><div class="v">alcance da fraude</div><div class="d">quão longe uma fraude com origem aleatória chega na rede residual (β=γ=0,15).</div></div>
    </div>
    <p class="lead">Para cada métrica, k = 0…8 demissões. <b>A melhor é a que derruba mais, demitindo menos.</b></p>
    <div class="foot">ICDC aplicado · Contenção</div>
  </div>""")

slide("08 Fragmentacao", f"""
  <div class="pad">
    <div class="eyebrow">§ 7 · resultado · fragmentação</div>
    <h2>O maior componente após demitir os top-k</h2>
    <div class="chartwrap">{line_chart(LCC, N, "maior componente (LCC)")}</div>
    <div class="foot">vermelho ICDC e roxo Betweenness despencam · azul DC resiste (demitiu os populares) · cinza aleatório</div>
  </div>""", "tight")

slide("09 Veredito", f"""
  <div class="pad">
    <div class="eyebrow">§ 8 · o veredito · k=3 demissões</div>
    <h2>Mesmas <span class="acc">3 demissões</span>, resultados opostos</h2>
    <div class="bigstats">
      <div class="bs"><div class="bsk">demitir os populares · DC</div><div class="bsv bad">−{dc_red:.0f}%</div><div class="bsd">maior componente {N}→{dc_lcc3}</div></div>
      <div class="bs hot"><div class="bsk">demitir os articuladores · ICDC</div><div class="bsv good">−{icdc_red:.0f}%</div><div class="bsd">maior componente {N}→{icdc_lcc3}</div></div>
      <div class="bs"><div class="bsk">padrão-ouro · Betweenness</div><div class="bsv good">−{100*(N-LCC['Betweenness'][3])/N:.0f}%</div><div class="bsd">maior componente {N}→{LCC['Betweenness'][3]}</div></div>
    </div>
    <div class="chartwrap small">{bar_chart(bar_lcc, "redução do maior componente")}</div>
    <div class="foot">ICDC aplicado · Contenção</div>
  </div>""", "tight")

slide("10 Contida", f"""
  <div class="pad">
    <div class="eyebrow">§ 9 · a fraude contida</div>
    <h2>Demita os 3 articuladores <span class="mut">→</span> a fraude fica <span class="acc">presa</span></h2>
    <div class="cols">
      <div class="netwrap small">{network_svg(highlight=D['rankings']['ICDC'][:3], dept_label=None)}</div>
      <div>
        <p class="lead">Sem demissão, a fraude alcança a rede inteira passando pelos articuladores.</p>
        <p class="lead">Demitindo os 3 que o ICDC aponta (contorno vermelho), o conluio perde as pontes:
        a fraude fica <b>confinada ao departamento de origem</b>.</p>
        <p class="lead mut">Veja ao vivo em <b>contencao.html</b> (tour guiado + simulação SIR).</p>
      </div>
    </div>
    <div class="foot">ICDC aplicado · Contenção</div>
  </div>""", "tight")

slide("11 Conclusao", """
  <div class="pad center">
    <div class="eyebrow">§ 10 · conclusão</div>
    <h1 class="big2">Desligue a <span class="acc">ponte</span>,<br>não o popular.</h1>
    <p class="lead2">A mesma centralidade que aponta os melhores espalhadores aponta os melhores alvos
    de desligamento. O <b>ICDC</b> encontra os articuladores automaticamente — no nível do
    <b>Betweenness</b> (padrão-ouro, mais caro) e muito acima da popularidade (DC).</p>
    <div class="foot">ICDC · Chiranjeevi et al., IEEE Access vol. 11, 2023 · DOI 10.1109/ACCESS.2023.3328345</div>
  </div>""", "cover")

DECK = """<!DOCTYPE html><html lang="pt-BR"><head><meta charset="UTF-8">
<title>Contenção de alastramento — ICDC aplicado</title>
<style>
 deck-stage:not(:defined){visibility:hidden}
 :root{--ink:#0f172a;--mut:#94a3b8;--acc:#dc2626;--line:#e2e8f0;--bg:#fff}
 section{background:var(--bg);color:var(--ink);font-family:-apple-system,"Segoe UI",Roboto,sans-serif;overflow:hidden}
 .pad{position:absolute;inset:0;padding:96px 120px;display:flex;flex-direction:column}
 .pad.center{justify-content:center;align-items:flex-start}
 .eyebrow{font-size:26px;letter-spacing:.06em;text-transform:uppercase;color:var(--acc);font-weight:700;margin-bottom:18px}
 h1.big{font-family:Georgia,serif;font-size:104px;line-height:1.04;margin:0 0 28px;font-weight:700}
 h1.big2{font-family:Georgia,serif;font-size:120px;line-height:1.02;margin:0 0 30px;font-weight:700}
 h2{font-family:Georgia,serif;font-size:62px;line-height:1.08;margin:0 0 26px;font-weight:700}
 .acc{color:var(--acc)} .mut{color:var(--mut)}
 .lead{font-size:33px;line-height:1.5;max-width:1500px;margin:10px 0;color:#334155}
 .lead2{font-size:38px;line-height:1.45;max-width:1500px;color:#334155}
 .foot{position:absolute;left:120px;bottom:54px;font-size:22px;color:var(--mut)}
 .cover .foot{position:static;margin-top:40px}
 .flip{display:flex;align-items:center;gap:34px;margin:30px 0}
 .card{flex:1;background:#f8fafc;border:1px solid var(--line);border-radius:18px;padding:34px 38px}
 .card.hot{background:#fef2f2;border-color:#fecaca}
 .card .k{font-size:24px;color:var(--mut);text-transform:uppercase;letter-spacing:.05em;margin-bottom:10px}
 .card .v{font-size:50px;font-weight:800;font-family:Georgia,serif;margin-bottom:8px}
 .card .d{font-size:29px;line-height:1.4;color:#334155}
 .card .tag{margin-top:16px;font-size:24px;font-weight:700;color:#64748b}
 .card .tag.hot{color:var(--acc)}
 .arrow{font-size:70px;color:var(--mut);font-weight:300}
 .cols{display:flex;gap:54px;align-items:center;flex:1}
 .cols>div{flex:1}
 .big-q .q{font-size:26px;color:var(--mut);text-transform:uppercase;letter-spacing:.05em}
 .big-q .qbig{font-family:Georgia,serif;font-size:58px;line-height:1.12;font-weight:700;margin-top:12px}
 .netwrap{flex:1;display:flex;align-items:center;justify-content:center;margin:8px 0}
 .netwrap svg{max-height:660px;width:auto;max-width:100%}
 .netwrap.small svg{max-height:560px}
 .chartwrap{flex:1;display:flex;align-items:center;justify-content:center}
 .chartwrap svg{max-height:660px;width:auto}
 .chartwrap.small svg{max-height:300px}
 table.t{border-collapse:collapse;width:100%;font-size:30px;margin:8px 0}
 table.t th,table.t td{border:1px solid var(--line);padding:12px 18px;text-align:left}
 table.t th{background:#f1f5f9}
 table.t tr.hl td{background:#fef2f2;font-weight:700}
 table.t .good{color:#16a34a;font-weight:700} table.t .bad{color:#dc2626;font-weight:700}
 .chip{display:inline-block;background:#e0e7ff;color:#3730a3;border-radius:8px;padding:2px 12px;margin:2px;font-weight:700;font-size:26px}
 .formula{background:#0f172a;color:#f1f5f9;padding:18px 24px;border-radius:12px;font-family:Consolas,monospace;font-size:30px;text-align:center;margin-top:20px}
 .bigstats{display:flex;gap:30px;margin:18px 0 26px}
 .bs{flex:1;background:#f8fafc;border:1px solid var(--line);border-radius:18px;padding:26px 30px;text-align:center}
 .bs.hot{background:#fef2f2;border-color:#fecaca}
 .bsk{font-size:23px;color:var(--mut);text-transform:uppercase;letter-spacing:.04em}
 .bsv{font-size:88px;font-weight:800;font-family:Georgia,serif;line-height:1.1}
 .bsv.good{color:#16a34a} .bsv.bad{color:#dc2626}
 .bsd{font-size:25px;color:#475569}
</style></head><body>
<deck-stage width="1920" height="1080">
""" + "\n".join(SLIDES) + """
</deck-stage>
<script src="deck-stage.js"></script>
</body></html>"""

deck_out = os.path.join(ROOT, "slides", "contencao-icdc-aplicado.html")
open(deck_out, "w", encoding="utf-8").write(DECK)
print("Slides generated:", deck_out, f"({len(SLIDES)} slides, {len(DECK)} bytes)")
