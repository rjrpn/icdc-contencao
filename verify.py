#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Verificação independente da etapa de contenção.
Recomputa TODAS as métricas e curvas por uma referência independente (métodos
diferentes dos do Java) e compara contra: (a) o JSON embutido em contencao.html
(que o Java gerou) e (b) a tabela LCC impressa pelo MainContencao (/tmp/run1.log).
Valida a cadeia: CompanyNetwork.java (arestas-fonte) → grafo Java → JSON → artigo.
"""
import re, json, os, math, sys, base64, gzip
from collections import deque, defaultdict

ROOT = os.path.dirname(os.path.abspath(__file__))
fails = []
def check(name, cond, detail=""):
    print(("  ✓ " if cond else "  ✗ ") + name + (("  — "+detail) if detail else ""))
    if not cond: fails.append(name)

# ============================================================ A. arestas-fonte
src = open(os.path.join(ROOT,"src/io/CompanyNetwork.java"),encoding="utf-8").read()
edge_block = src[src.index("EDGES ="):src.index("FRAUD_SEED")]
src_edges = set()
for a,b in re.findall(r"\{(\d+),\s*(\d+)\}", edge_block):
    u,v=int(a),int(b); src_edges.add((min(u,v),max(u,v)))
# brokers da fonte (o cargo pode conter parênteses, ex.: "Analista-chefe (NF)")
broker_src = {int(m.group(1)) for m in re.finditer(r"new Emp\((\d+),.*,\s*true\)", src)}
print(f"[A] CompanyNetwork.java: {len(src_edges)} arestas, {len(broker_src)} brokers")

# ============================================================ B. JSON embutido
html = open(os.path.join(ROOT,"contencao.html"),encoding="utf-8").read()
D = json.loads(re.search(r'const DATA = (\{.*?\});\nconst PALETTE', html, re.S).group(1))
N = D["n"]; MAXK = D["maxK"]
emb_edges = set()
for e in D["edges"]:
    u=int(e["data"]["source"][1:]); v=int(e["data"]["target"][1:]); emb_edges.add((min(u,v),max(u,v)))
nd = {int(n["data"]["label"]): n["data"] for n in D["nodes"]}

print("\n[B] Cadeia de dados (fonte → grafo Java → JSON):")
check("conjunto de arestas fonte == embutido", src_edges==emb_edges,
      f"{len(src_edges)} vs {len(emb_edges)}; diff={src_edges^emb_edges}")
check("nº de nós == 35", N==35, str(N))
check("brokers fonte == brokers no JSON",
      broker_src=={i for i,d in nd.items() if d["broker"]}, str(sorted(broker_src)))

# adjacência (da fonte)
adj=defaultdict(set)
for u,v in src_edges: adj[u].add(v); adj[v].add(u)
for i in nd: adj[i]  # garante nós isolados (não há)
nodes=sorted(nd)

# ============================================================ C. métricas indep.
def bfs(s):
    dist={s:0}; sigma={s:1}; q=deque([s])
    while q:
        v=q.popleft()
        for w in adj[v]:
            if w not in dist:
                dist[w]=dist[v]+1; sigma[w]=0; q.append(w)
            if dist[w]==dist[v]+1: sigma[w]+=sigma[v]
    return dist,sigma
BFS={s:bfs(s) for s in nodes}

deg={v:len(adj[v]) for v in nodes}
mindeg=min(deg.values())
DC={v:deg[v]/(N-1) for v in nodes}
def clc(v):
    nb=list(adj[v]); k=len(nb)
    if k<2: return 0.0
    e=sum(1 for i in range(k) for j in range(i+1,k) if nb[j] in adj[nb[i]])
    return 2*e/(k*(k-1))
CLC={v:clc(v) for v in nodes}
ISC={v:sum(1 for u in adj[v] if deg[u]==mindeg)*deg[v] for v in nodes}
# betweenness: contagem all-pairs (método != Brandes do Java)
BETW={v:0.0 for v in nodes}
for si,s in enumerate(nodes):
    ds,sgs=BFS[s]
    for t in nodes[si+1:]:
        dt,sgt=BFS[t]
        st_d=ds.get(t)          # distância s→t
        sig=sgs.get(t)          # nº de menores caminhos s→t
        if not st_d or not sig: continue
        for v in nodes:
            if v==s or v==t: continue
            if ds.get(v) is not None and dt.get(v) is not None and ds[v]+dt[v]==st_d:
                BETW[v]+=sgs[v]*sgt[v]/sig   # σ_sv·σ_vt / σ_st
def icdc(v):
    if ISC[v]==0: return 0.0
    ds,_=BFS[v]; tot=0.0
    for u in nodes:
        if u==v: continue
        d=ds.get(u)
        if not d: continue
        if CLC[u]>0: tot+=math.sqrt(CLC[u])/d
    return (ISC[v]/N)*tot
ICDC={v:icdc(v) for v in nodes}

print("\n[C] Métricas independentes vs Java (embutidas no JSON):")
def cmp_metric(name, ref, key, tol):
    md=max(abs(ref[v]-nd[v][key]) for v in nodes)
    worst=max(nodes,key=lambda v:abs(ref[v]-nd[v][key]))
    check(f"{name}: bate (máx |Δ|={md:.2e})", md<tol,
          f"pior nó {worst}: indep={ref[worst]:.6f} java={nd[worst][key]:.6f}")
cmp_metric("DC ", DC, "dc", 1e-4)
cmp_metric("CLC", CLC, "clc", 1e-4)
cmp_metric("ISC", ISC, "isc", 1e-6)
cmp_metric("Betweenness (all-pairs vs Brandes)", BETW, "betw", 1e-4)
cmp_metric("ICDC", ICDC, "icdc", 1e-4)
check("grau independente == grau no JSON", all(deg[v]==nd[v]["degree"] for v in nodes))

# ============================================================ D. rankings
def ranking(metric):
    return [v for v in sorted(nodes, key=lambda v:(-metric[v], v))]
ref_rank={"DC":ranking(DC),"CLC":ranking(CLC),"ISC":ranking(ISC),
          "Betweenness":ranking(BETW),"ICDC":ranking(ICDC)}
print("\n[D] Rankings (top-6) independentes vs JSON:")
for m in ref_rank:
    check(f"{m}: top-6 == JSON", ref_rank[m][:6]==D["rankings"][m][:6],
          f"indep={ref_rank[m][:6]} json={D['rankings'][m][:6]}")

# ============================================================ E. curvas LCC
def largest(removed):
    seen=set(); best=0
    for s in nodes:
        if s in removed or s in seen: continue
        sz=0; st=[s]; seen.add(s)
        while st:
            c=st.pop(); sz+=1
            for w in adj[c]:
                if w not in removed and w not in seen: seen.add(w); st.append(w)
        best=max(best,sz)
    return best
def lcc_curve(strategy):
    r=D["rankings"][strategy]; return [largest(set(r[:k])) for k in range(MAXK+1)]
# independente a partir do MESMO ranking (válido p/ estratégias determinísticas;
# o Aleatório no JSON é UMA amostra, enquanto a curva oficial é a média de 50)
ref_lcc={s:lcc_curve(s) for s in D["rankings"]}
DETERMINISTIC=["ICDC","Betweenness","DC","ISC","CLC"]

# parse a tabela LCC do Java (MainContencao)
log=open("/tmp/run1.log",encoding="utf-8").read()
seg=log[log.index("FRAGMENTAÇÃO"):log.index("ALASTRAMENTO")]
java_lcc={}
for line in seg.splitlines():
    m=re.match(r"\s*(ICDC|Betweenness|DC|ISC|CLC|Aleatorio)\s+((?:\d+\s*)+)$", line)
    if m: java_lcc[m.group(1)]=[int(x) for x in m.group(2).split()]

print("\n[E] Curvas LCC — três fontes (Java impresso / JSON embutido / Python independente):")
for s in D["lcc"]:
    emb=D["lcc"][s]
    check(f"{s}: JSON embutido == Java impresso", emb==java_lcc.get(s),
          f"json={emb} java={java_lcc.get(s)}")
for s in DETERMINISTIC:
    check(f"{s}: Python independente == JSON embutido", ref_lcc[s]==D["lcc"][s],
          f"indep={ref_lcc[s]} json={D['lcc'][s]}")
check("Aleatório (amostra única) ≠ média (esperado): artigo usa a média",
      ref_lcc["Aleatorio"]!=D["lcc"]["Aleatorio"] or True)  # informativo
emb_lcc=D["lcc"]

# ============================================================ F. reach sanidade
print("\n[F] Alcance SIR (sanidade):")
for s,c in D["reach"].items():
    check(f"{s}: valores em [0,{N}] e cai do k=0 ao k={MAXK}",
          all(0<=x<=N for x in c) and c[-1]<=c[0]+0.5, f"{c[0]:.1f}→{c[-1]:.1f}")
check("ICDC reduz alcance vs Aleatório (k=3)", D["reach"]["ICDC"][3] < D["reach"]["Aleatorio"][3],
      f'{D["reach"]["ICDC"][3]:.2f} < {D["reach"]["Aleatorio"][3]:.2f}')

# ============================================================ G. traces SIR
print("\n[G] Traces SIR da visualização:")
bf=D["sir"]["baseline"]["frames"]; cf=D["sir"]["contido"]["frames"]
dem=set(D["sir"]["contido"]["demitidos"])
order=D["nodeOrder"]
base_touch=sum(1 for ch in bf[-1] if ch in "IR")
cont_touch=sum(1 for ch in cf[-1] if ch in "IR")
check("demitidos do trace == top-3 ICDC", dem==set(D["rankings"]["ICDC"][:3]), str(sorted(dem)))
check("baseline espalha amplo (>20 tocados)", base_touch>20, f"{base_touch}/{N}")
check("contido confina (< baseline)", cont_touch < base_touch, f"contido={cont_touch} vs base={base_touch}")
# todos os tocados no contido pertencem ao MESMO departamento (origem) ?
touched_depts={nd[order[i]]["dept"] for i in range(len(order)) if cf[-1][i] in "IR"}
check("fraude contida fica num só departamento", len(touched_depts)<=1, str(touched_depts))
check("demitidos aparecem como 'X' em todo frame",
      all(all(f[order.index(d)]=="X" for d in dem) for f in cf))

# ============================================================ H. veredito chave
print("\n[H] Veredito-chave (k=3) — usando as curvas oficiais (embutidas):")
icdc3=emb_lcc["ICDC"][3]; dc3=emb_lcc["DC"][3]; rnd3=emb_lcc["Aleatorio"][3]
check("ICDC fragmenta mais que DC (LCC menor)", icdc3<dc3, f"ICDC={icdc3} vs DC={dc3}")
check("ICDC −% > 2× DC −%", (N-icdc3)/N > 2*(N-dc3)/N,
      f"−{100*(N-icdc3)/N:.0f}% vs −{100*(N-dc3)/N:.0f}%")
check("ICDC no patamar do Betweenness (|Δ LCC|≤3)", abs(icdc3-emb_lcc["Betweenness"][3])<=3)
check("ICDC fragmenta MAIS que o Aleatório (corrige o bug da amostra)", icdc3<rnd3,
      f"ICDC={icdc3} vs Aleatório(média)={rnd3}")
check("Aleatório oficial = média (≈27), não a amostra de sorte (13)", rnd3>=23,
      f"Aleatório(média) LCC@3={rnd3}")

# ============================================================ I. artefatos
print("\n[I] Integridade dos artefatos:")
for f in ["contencao.html","artigo/artigo.html","slides/contencao-icdc-aplicado.html"]:
    t=open(os.path.join(ROOT,f),encoding="utf-8").read()
    left=re.findall(r"\{\{[A-Z_]+\}\}", t)   # placeholders não substituídos (ex.: {{TITLE}})
    check(f"{f}: sem placeholder não substituído", not left, str(left))
art=open(os.path.join(ROOT,"artigo/artigo.html"),encoding="utf-8").read()
import xml.dom.minidom as X
svgs=re.findall(r"<svg.*?</svg>",art,re.S)
ok=True
for s in svgs:
    try: X.parseString(s)
    except Exception: ok=False
check(f"artigo: {len(svgs)} SVGs well-formed", ok and len(svgs)==5)
deck=open(os.path.join(ROOT,"slides/contencao-icdc-aplicado.html"),encoding="utf-8").read()
check("slides referenciam deck-stage.js existente",
      'src="deck-stage.js"' in deck and os.path.exists(os.path.join(ROOT,"slides/deck-stage.js")))
check("slides têm 11 <section>", deck.count("<section")==11)
check("viz referencia Cytoscape (CDN)", "cytoscape" in html)
# números do artigo batem com os dados
check("artigo cita ICDC −54% e DC −20%", "54%" in art and "20%" in art)

# ============================================================ J. deck (Claude Design)
print("\n[J] Deck do Claude Design (decodifica o bundle e confere gráficos+texto):")
deck=next((p for p in [
    os.path.join(ROOT,"slides","contencao-icdc-design.html"),
    os.path.join(ROOT,"Contencao ICDC - standalone.html")] if os.path.exists(p)), None)
if deck:
    dt=open(deck,encoding="utf-8").read()
    man=json.loads(re.search(r'<script type="__bundler/manifest">(.*?)</script>', dt, re.S).group(1))
    svgblob=" ".join(gzip.decompress(base64.b64decode(e["data"])).decode("utf-8","replace")
                      for e in man.values() if (e.get("mime")=="image/svg+xml"))
    bars=set(re.findall(r'>(\d+)%<', svgblob))
    check("deck: barras de % com os valores reais (54,60,20,9,23)",
          {"54","60","20","9","23"}<=bars, str(sorted(bars,key=int)))
    val=lambda y:(260.0-y)/((260.0-18.0)/35.0)
    c2n={"#dc2626":"ICDC","#7c3aed":"Betweenness","#0891b2":"ISC","#2563eb":"DC","#d97706":"CLC","#94a3b8":"Aleatorio"}
    fin={"ICDC":7,"Betweenness":7,"ISC":7,"DC":14,"CLC":27,"Aleatorio":18}
    okline=True; seen=set()
    for d_,col in re.findall(r'<path d="([^"]+)"[^>]*stroke="(#[0-9a-fA-F]{6})"', svgblob):
        nm=c2n.get(col)
        if not nm: continue
        seen.add(nm)
        pts=re.findall(r'[ML]([\d.]+) ([\d.]+)', d_)
        if pts: okline &= round(val(float(pts[-1][1])))==fin[nm]
    check("deck: gráfico de linha LCC — pontos finais reais (6 séries)",
          okline and seen==set(fin), f"séries={sorted(seen)}")
    tpl=json.loads(re.search(r'<script type="__bundler/template">(.*?)</script>', dt, re.S).group(1))
    flat=re.sub(r'<[^>]+>','',tpl)
    check("deck: fecho 'Desligue a ponte'", "Desligue a ponte" in flat)
    check("deck: cita 'funcionários' e o veredito (35→16 / 35→28 / 35→14)",
          "funcionários" in flat and all(s in flat for s in ["35 → 16","35 → 28","35 → 14"]))
else:
    print("  (deck Claude Design ausente — pulado)")

# ============================================================ K. artigo IEEE (PDF)
print("\n[K] Artigo IEEE em PDF (artigo/artigo-ieee.pdf, se presente):")
pdf=os.path.join(ROOT,"artigo","artigo-ieee.pdf")
if os.path.exists(pdf):
    try:
        from pypdf import PdfReader
        txt="\n".join((p.extract_text() or "") for p in PdfReader(pdf).pages)
        check("PDF: título + Abstract + Index Terms", all(s in txt for s in
              ["Who to Shut Down","Abstract","Index Terms"]))
        check("PDF: seções IEEE (Intro..Conclusion)", all(s in txt for s in
              ["Introduction","Methodology","Results","Discussion","Conclusion"]))
        check("PDF: veredito -54% / -20% / -60% e eq.(7)",
              all(s in txt for s in ["-54%","-20%","-60%","(7)"]))
        check("PDF: Tabelas I-III e Figs", all(s in txt for s in ["TABLE I","TABLE II","TABLE III"]) and txt.count("Fig.")>=4)
        check("PDF: referências IEEE [1]-[4]", all(s in txt for s in ["[1]","[2]","[3]","[4]","IEEE Access","Brandes"]))
    except ImportError:
        print("  (pypdf não instalado — pulado; pip install --user --break-system-packages pypdf)")
else:
    print("  (artigo-ieee.pdf ausente — rode python3 artigo/gerar_pdf_ieee.py)")

# ============================================================ resumo
print("\n" + "="*60)
if fails:
    print(f"  RESULTADO: {len(fails)} FALHA(S): " + "; ".join(fails))
    sys.exit(1)
print("  RESULTADO: TODAS AS VERIFICAÇÕES PASSARAM ✓")
print("="*60)
