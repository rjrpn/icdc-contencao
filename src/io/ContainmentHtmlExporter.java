package io;

import model.Graph;

import java.io.IOException;
import java.nio.file.*;
import java.util.*;

/**
 * Exporta a visualização interativa da CONTENÇÃO ("quem desligar para impedir
 * um alastramento") como página HTML standalone (Cytoscape.js via CDN, dados
 * embutidos). Segue a abordagem de visualização HTML da Parte I/II.
 *
 * Recursos:
 *   - Rede colorida por DEPARTAMENTO; brokers (pontes) com borda destacada.
 *   - Tamanho do nó por métrica (grau / DC / ISC / Betweenness / ICDC).
 *   - Painel "Demissão": escolhe a estratégia (ICDC, Betweenness, DC, ISC, CLC,
 *     Aleatório) e um k; demite os top-k, esmaece-os, e RECALCULA ao vivo o
 *     maior componente conexo (LCC) e o nº de componentes (BFS em JS). Mostra o
 *     alcance SIR residual (curva pré-computada) e um mini-gráfico LCC×k.
 *   - Animação SIR da fraude, comparando SEM demissão × COM demissão (ICDC top-3).
 *   - Tour guiado contrastando "demitir os populares" × "demitir os articuladores".
 */
public final class ContainmentHtmlExporter {

    private ContainmentHtmlExporter() {}

    public static Path export(
            Graph g,
            Map<Integer, Double> dc, Map<Integer, Double> clc, Map<Integer, Double> isc,
            Map<Integer, Double> betw, Map<Integer, Double> icdc,
            Map<String, List<Integer>> rankings,
            Map<String, double[]> reachCurves,
            Map<String, int[]> lccCurves, Map<String, int[]> compCurves,
            List<Integer> nodeOrder,
            List<String> baselineFrames,
            List<String> contidoFrames, List<Integer> contidoDemitidos,
            int maxK, String title, Path out) throws IOException {

        String json = buildJson(g, dc, clc, isc, betw, icdc, rankings, reachCurves,
                lccCurves, compCurves, nodeOrder, baselineFrames, contidoFrames, contidoDemitidos, maxK);
        String html = TEMPLATE
                .replace("{{TITLE}}", esc(title))
                .replace("{{DATA_JSON}}", json);
        Path parent = out.toAbsolutePath().getParent();
        if (parent != null) Files.createDirectories(parent);
        Files.writeString(out, html);
        return out.toAbsolutePath();
    }

    private static String buildJson(
            Graph g,
            Map<Integer, Double> dc, Map<Integer, Double> clc, Map<Integer, Double> isc,
            Map<Integer, Double> betw, Map<Integer, Double> icdc,
            Map<String, List<Integer>> rankings, Map<String, double[]> reachCurves,
            Map<String, int[]> lccCurves, Map<String, int[]> compCurves,
            List<Integer> nodeOrder, List<String> baselineFrames,
            List<String> contidoFrames, List<Integer> contidoDemitidos, int maxK) {

        StringBuilder sb = new StringBuilder(8192);
        sb.append("{\n\"maxK\": ").append(maxK).append(", \"n\": ").append(g.getNodeCount()).append(",\n");

        // nós
        sb.append("\"nodes\": [\n");
        List<Integer> nodes = new ArrayList<>(g.getNodes());
        Collections.sort(nodes);
        for (int i = 0; i < nodes.size(); i++) {
            int v = nodes.get(i);
            int[] p = CompanyNetwork.POS.get(v);
            sb.append("  {\"data\":{")
              .append("\"id\":\"n").append(v).append("\",")
              .append("\"label\":\"").append(v).append("\",")
              .append("\"dept\":\"").append(esc(CompanyNetwork.DEPT.get(v))).append("\",")
              .append("\"role\":\"").append(esc(CompanyNetwork.ROLE.get(v))).append("\",")
              .append("\"broker\":").append(CompanyNetwork.BROKER.get(v)).append(",")
              .append("\"degree\":").append(g.getDegree(v)).append(",")
              .append("\"dc\":").append(fmt(dc.get(v))).append(",")
              .append("\"clc\":").append(fmt(clc.get(v))).append(",")
              .append("\"isc\":").append(fmt(isc.get(v))).append(",")
              .append("\"betw\":").append(fmt(betw.get(v))).append(",")
              .append("\"icdc\":").append(fmt(icdc.get(v)))
              .append("},\"position\":{\"x\":").append(p[0]).append(",\"y\":").append(p[1]).append("}}");
            if (i < nodes.size() - 1) sb.append(",");
            sb.append("\n");
        }
        sb.append("],\n");

        // arestas
        sb.append("\"edges\": [\n");
        List<int[]> edges = new ArrayList<>();
        for (int u : nodes) for (int w : g.getNeighbors(u)) if (u < w) edges.add(new int[]{u, w});
        edges.sort((a, b) -> a[0] != b[0] ? Integer.compare(a[0], b[0]) : Integer.compare(a[1], b[1]));
        for (int i = 0; i < edges.size(); i++) {
            int[] e = edges.get(i);
            sb.append("  {\"data\":{\"id\":\"e").append(e[0]).append("_").append(e[1])
              .append("\",\"source\":\"n").append(e[0]).append("\",\"target\":\"n").append(e[1]).append("\"}}");
            if (i < edges.size() - 1) sb.append(",");
            sb.append("\n");
        }
        sb.append("],\n");

        // rankings
        sb.append("\"rankings\": {");
        appendMapOfIntList(sb, rankings);
        sb.append("},\n");

        // reach curves
        sb.append("\"reach\": {");
        boolean first = true;
        for (var e : reachCurves.entrySet()) {
            if (!first) sb.append(",");
            first = false;
            sb.append("\"").append(e.getKey()).append("\":[");
            double[] c = e.getValue();
            for (int k = 0; k < c.length; k++) { if (k > 0) sb.append(","); sb.append(fmt(c[k])); }
            sb.append("]");
        }
        sb.append("},\n");

        // curvas LCC e nº de componentes (do Java; Aleatório = média de 50 ordens)
        sb.append("\"lcc\": {");
        appendMapOfIntArray(sb, lccCurves);
        sb.append("},\n\"components\": {");
        appendMapOfIntArray(sb, compCurves);
        sb.append("},\n");

        // ordem de nós (para os frames SIR)
        sb.append("\"nodeOrder\": [");
        for (int i = 0; i < nodeOrder.size(); i++) { if (i > 0) sb.append(","); sb.append(nodeOrder.get(i)); }
        sb.append("],\n");

        // traces SIR
        sb.append("\"sir\": {\n");
        sb.append("  \"baseline\": {\"frames\":[");
        appendStrList(sb, baselineFrames);
        sb.append("]},\n");
        sb.append("  \"contido\": {\"demitidos\":[");
        for (int i = 0; i < contidoDemitidos.size(); i++) { if (i > 0) sb.append(","); sb.append(contidoDemitidos.get(i)); }
        sb.append("], \"frames\":[");
        appendStrList(sb, contidoFrames);
        sb.append("]}\n}\n");

        sb.append("}");
        return sb.toString();
    }

    private static void appendMapOfIntList(StringBuilder sb, Map<String, List<Integer>> m) {
        boolean first = true;
        for (var e : m.entrySet()) {
            if (!first) sb.append(",");
            first = false;
            sb.append("\"").append(e.getKey()).append("\":[");
            List<Integer> l = e.getValue();
            for (int i = 0; i < l.size(); i++) { if (i > 0) sb.append(","); sb.append(l.get(i)); }
            sb.append("]");
        }
    }

    private static void appendMapOfIntArray(StringBuilder sb, Map<String, int[]> m) {
        boolean first = true;
        for (var e : m.entrySet()) {
            if (!first) sb.append(",");
            first = false;
            sb.append("\"").append(e.getKey()).append("\":[");
            int[] a = e.getValue();
            for (int i = 0; i < a.length; i++) { if (i > 0) sb.append(","); sb.append(a[i]); }
            sb.append("]");
        }
    }

    private static void appendStrList(StringBuilder sb, List<String> l) {
        for (int i = 0; i < l.size(); i++) { if (i > 0) sb.append(","); sb.append("\"").append(l.get(i)).append("\""); }
    }

    private static String fmt(double v) {
        if (Double.isNaN(v) || Double.isInfinite(v)) return "0";
        return String.format(Locale.ROOT, "%.4f", v);
    }

    private static String esc(String s) {
        return s == null ? "" : s.replace("&", "&amp;").replace("<", "&lt;")
                .replace(">", "&gt;").replace("\"", "\\\"");
    }

    // =========================================================================
    private static final String TEMPLATE = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<title>{{TITLE}}</title>
<script src="https://unpkg.com/cytoscape@3.28.1/dist/cytoscape.min.js"></script>
<style>
  *{box-sizing:border-box}
  body{margin:0;font-family:-apple-system,"Segoe UI",Roboto,sans-serif;background:#f8fafc;color:#1e293b;display:flex;flex-direction:column;height:100vh;overflow:hidden}
  #header{padding:14px 20px;background:#0f172a;color:#fff;border-bottom:3px solid #dc2626;display:flex;justify-content:space-between;align-items:center;gap:16px}
  #header h1{margin:0;font-size:18px;font-weight:600}
  #header .subtitle{font-size:12px;opacity:.7;margin-top:4px}
  .tour-btn{background:#dc2626;color:#fff;border:none;padding:10px 18px;border-radius:6px;cursor:pointer;font-size:13px;font-weight:600;white-space:nowrap}
  .tour-btn:hover{background:#b91c1c}
  #toolbar{padding:10px 20px;background:#fff;border-bottom:1px solid #e2e8f0;display:flex;gap:8px;align-items:center;flex-wrap:wrap}
  .label{font-weight:600;color:#475569;font-size:13px}
  .btn{padding:6px 12px;border:1px solid #cbd5e1;background:#fff;color:#475569;border-radius:6px;cursor:pointer;font-size:13px;font-weight:500;transition:all .15s}
  .btn:hover{background:#f1f5f9}
  .btn.active{background:#0f172a;color:#fff;border-color:#0f172a}
  #main{display:flex;flex:1;min-height:0;position:relative}
  #cy{flex:1;background:#fff}
  #side{width:320px;padding:18px;background:#fff;border-left:1px solid #e2e8f0;overflow-y:auto}
  #side h3{margin:18px 0 8px;font-size:13px;text-transform:uppercase;letter-spacing:.5px;color:#0f172a}
  #side h3:first-child{margin-top:0}
  .strat-btns{display:flex;flex-wrap:wrap;gap:6px}
  .strat-btns .btn{padding:5px 10px;font-size:12px}
  .strat-btns .btn.active{background:#dc2626;border-color:#dc2626}
  #kwrap{display:flex;align-items:center;gap:10px;margin-top:12px}
  #k{flex:1}
  .stat{display:flex;justify-content:space-between;padding:7px 10px;background:#f8fafc;border-radius:6px;margin:5px 0;font-size:13px}
  .stat b{font-variant-numeric:tabular-nums}
  .stat.hl{background:#fef2f2;border-left:3px solid #dc2626}
  .demitidos{font-size:12px;color:#475569;line-height:1.6;margin-top:6px}
  .demitidos .chip{display:inline-block;background:#fee2e2;color:#991b1b;border-radius:4px;padding:1px 6px;margin:2px;font-weight:600}
  #chart{width:100%;height:150px;margin-top:8px}
  .legend{display:flex;flex-wrap:wrap;gap:6px 12px;margin-top:6px}
  .legend .it{display:flex;align-items:center;gap:6px;font-size:11px;color:#475569}
  .dot{width:12px;height:12px;border-radius:50%}
  #sirbar{padding:8px 20px;background:#f1f5f9;border-bottom:1px solid #e2e8f0;display:flex;gap:8px;align-items:center;flex-wrap:wrap}
  #sirbar input[type=range]{flex:1;max-width:240px}
  #tooltip{position:fixed;background:#fff;border:1px solid #cbd5e1;padding:9px 12px;border-radius:6px;box-shadow:0 4px 12px rgba(0,0,0,.12);pointer-events:none;visibility:hidden;opacity:0;z-index:1000;font-size:12px;transition:opacity .15s;max-width:230px}
  #tooltip.on{visibility:visible;opacity:1}
  #tooltip .tt{font-weight:700;margin-bottom:5px;border-bottom:1px solid #e2e8f0;padding-bottom:4px}
  #tooltip .r{display:flex;justify-content:space-between;gap:14px}
  #tooltip .r span:last-child{font-variant-numeric:tabular-nums;font-weight:600}
  #banner{position:absolute;top:16px;left:50%;transform:translateX(-50%);background:#fff;border-left:4px solid #dc2626;border-radius:6px;padding:12px 16px;box-shadow:0 8px 28px rgba(0,0,0,.18);display:none;gap:14px;align-items:center;z-index:800;max-width:760px;width:calc(100% - 80px);font-size:13px;line-height:1.45}
  #banner.on{display:flex}
  #banner b{color:#dc2626}
  #banner .nav{display:flex;gap:6px;align-items:center;flex-shrink:0}
  #banner .nav button{padding:6px 12px;border:1px solid #cbd5e1;background:#fff;border-radius:4px;cursor:pointer;font-size:12px}
  #banner .nav button.p{background:#dc2626;color:#fff;border-color:#dc2626}
  .prog{font-family:monospace;font-size:11px;color:#64748b}
</style>
</head>
<body>
<div id="header">
  <div><h1>{{TITLE}}</h1><div class="subtitle">Quem desligar para impedir um alastramento · ICDC aplicado · rede de funcionários + esquema de fraude</div></div>
  <button id="tourBtn" class="tour-btn">▶ Tour guiado</button>
</div>
<div id="toolbar">
  <span class="label">Tamanho do nó por:</span>
  <button class="btn metric active" data-m="icdc">ICDC</button>
  <button class="btn metric" data-m="betw">Betweenness</button>
  <button class="btn metric" data-m="dc">Grau (DC)</button>
  <button class="btn metric" data-m="isc">ISC</button>
  <button class="btn metric" data-m="degree">grau bruto</button>
  <span class="label" style="margin-left:14px">Cor:</span>
  <button class="btn colormode active" data-c="dept">Departamento</button>
  <button class="btn colormode" data-c="broker">Articulador</button>
</div>
<div id="sirbar">
  <span class="label">Alastramento da fraude:</span>
  <button class="btn" id="sirScenario" data-s="baseline">Cenário: SEM demissão</button>
  <button class="btn" id="sirPlay">▶ Play</button>
  <button class="btn" id="sirReset">⏮ Reset</button>
  <span class="label">t=</span><input type="range" id="sirStep" min="0" value="0">
  <span id="sirT" style="font-family:monospace;font-weight:600">0</span>
  <span id="sirCounts" style="font-family:monospace;font-size:12px;color:#475569;margin-left:6px"></span>
</div>
<div id="main">
  <div id="banner"><div id="btext" style="flex:1"></div>
    <div class="nav"><span class="prog" id="bprog"></span>
      <button id="bprev">← Anterior</button><button id="bnext" class="p">Próximo →</button><button id="bskip">Pular</button></div>
  </div>
  <div id="cy"></div>
  <div id="side">
    <h3>Demitir para conter</h3>
    <div style="font-size:12px;color:#475569;margin-bottom:8px">Escolha por qual métrica priorizar as demissões e quantos desligar:</div>
    <div class="strat-btns" id="stratBtns">
      <button class="btn active" data-s="ICDC">ICDC</button>
      <button class="btn" data-s="Betweenness">Betweenness</button>
      <button class="btn" data-s="DC">DC</button>
      <button class="btn" data-s="ISC">ISC</button>
      <button class="btn" data-s="CLC">CLC</button>
      <button class="btn" data-s="Aleatorio">Aleatório</button>
    </div>
    <div id="kwrap"><span class="label">k =</span><input type="range" id="k" min="0" value="0"><b id="kval" style="min-width:18px">0</b></div>
    <div class="stat hl"><span>Maior componente (LCC)</span><b id="sLcc">–</b></div>
    <div class="stat"><span>Nº de componentes</span><b id="sComp">–</b></div>
    <div class="stat"><span>Alcance SIR da fraude</span><b id="sReach">–</b></div>
    <div class="stat"><span>Redução do alastramento</span><b id="sRed">–</b></div>
    <div class="demitidos" id="demList"></div>
    <h3>LCC × nº de demissões</h3>
    <svg id="chart" viewBox="0 0 300 150" preserveAspectRatio="xMidYMid meet"></svg>
    <div class="legend" id="chartLeg"></div>
    <h3>Departamentos</h3>
    <div class="legend" id="deptLeg"></div>
  </div>
</div>
<div id="tooltip"></div>
<script>
const DATA = {{DATA_JSON}};
const PALETTE = {Diretoria:"#7c3aed",Operacoes:"#2563eb",Financeiro:"#059669",Compras:"#d97706",Comercial:"#db2777",RH:"#0891b2",TI:"#65a30d"};
const adj = {}; DATA.nodes.forEach(n=>adj[n.data.id]=[]);
DATA.edges.forEach(e=>{adj[e.data.source].push(e.data.target);adj[e.data.target].push(e.data.source);});

const cy = cytoscape({
  container:document.getElementById("cy"),
  elements:{nodes:DATA.nodes,edges:DATA.edges},
  style:[
    {selector:"node",style:{"label":"data(label)","color":"#fff","text-valign":"center","text-halign":"center","font-weight":"700","font-size":"11px","border-width":2,"border-color":"#1e293b","width":30,"height":30,"transition-property":"background-color,opacity,width,height,border-width","transition-duration":"0.25s"}},
    {selector:"node.broker",style:{"border-width":4,"border-color":"#0f172a","shape":"round-diamond"}},
    {selector:"node.demitido",style:{"opacity":0.18,"border-style":"dashed","border-color":"#dc2626"}},
    {selector:"node.sir-i",style:{"background-color":"#dc2626 !important","border-color":"#991b1b"}},
    {selector:"node.sir-r",style:{"background-color":"#16a34a !important","border-color":"#15803d"}},
    {selector:"node.sir-x",style:{"opacity":0.12}},
    {selector:"edge",style:{"width":1.5,"line-color":"#cbd5e1","curve-style":"bezier"}},
    {selector:"edge.dim",style:{"opacity":0.12}}
  ],
  layout:{name:"preset",padding:30},wheelSensitivity:0.25,minZoom:0.3,maxZoom:2.5
});

let metric="icdc", colorMode="dept";
function metricVals(m){return cy.nodes().map(n=>n.data(m)).filter(Number.isFinite);}
function sizeByMetric(m){
  metric=m;
  const vals=metricVals(m);const mn=Math.min(...vals),mx=Math.max(...vals),rg=(mx-mn)||1;
  cy.nodes().forEach(n=>{const v=n.data(m);const s=26+((v-mn)/rg)*38;n.style({width:s,height:s});});
  document.querySelectorAll(".metric").forEach(b=>b.classList.toggle("active",b.dataset.m===m));
}
function applyColor(){
  cy.nodes().forEach(n=>{
    if(colorMode==="dept") n.style("background-color",PALETTE[n.data("dept")]||"#94a3b8");
    else n.style("background-color", n.data("broker")?"#dc2626":"#94a3b8");
  });
  document.querySelectorAll(".colormode").forEach(b=>b.classList.toggle("active",b.dataset.c===colorMode));
}
document.querySelectorAll(".metric").forEach(b=>b.onclick=()=>sizeByMetric(b.dataset.m));
document.querySelectorAll(".colormode").forEach(b=>b.onclick=()=>{colorMode=b.dataset.c;applyColor();});

// ===== Demissão / fragmentação ao vivo =====
let strat="ICDC", kSel=0;
document.getElementById("k").max=DATA.maxK;
function topK(strategy,k){return DATA.rankings[strategy].slice(0,k).map(id=>"n"+id);}
function applyDemissao(){
  exitSir();
  const removed=topK(strat,kSel);const rset=new Set(removed);
  cy.nodes().forEach(n=>n.toggleClass("demitido",rset.has(n.id())));
  cy.edges().forEach(e=>e.toggleClass("dim",rset.has(e.data("source"))||rset.has(e.data("target"))));
  // Números vêm das curvas do Java (Aleatório = média de 50 ordens), garantindo
  // consistência com o artigo. O conjunto esmaecido (top-k) é só ilustrativo.
  const largest=DATA.lcc[strat][kSel], comps=DATA.components[strat][kSel], base=DATA.n;
  document.getElementById("sLcc").textContent=largest+" / "+DATA.n+"  (-"+Math.round(100*(base-largest)/base)+"%)";
  document.getElementById("sComp").textContent=comps;
  const reach=DATA.reach[strat][kSel], reach0=DATA.reach["Aleatorio"][0];
  document.getElementById("sReach").textContent=reach.toFixed(1)+" pessoas";
  document.getElementById("sRed").textContent=kSel===0?"–":"-"+Math.round(100*(reach0-reach)/reach0)+"%";
  // lista de demitidos
  const dl=document.getElementById("demList");
  dl.innerHTML = kSel===0?"<i>ninguém demitido</i>":"Demitidos: "+DATA.rankings[strat].slice(0,kSel).map(id=>{
    const nd=DATA.nodes.find(x=>x.data.label==String(id)).data;
    return '<span class="chip">'+id+" "+nd.role+"</span>";}).join(" ");
  document.getElementById("kval").textContent=kSel;
  drawChart();
}
document.querySelectorAll("#stratBtns .btn").forEach(b=>b.onclick=()=>{
  strat=b.dataset.s;document.querySelectorAll("#stratBtns .btn").forEach(x=>x.classList.toggle("active",x===b));applyDemissao();});
document.getElementById("k").oninput=e=>{kSel=+e.target.value;applyDemissao();};

// ===== mini gráfico LCC × k (curvas do Java, embutidas) =====
function lccCurve(strategy){return DATA.lcc[strategy];}
function drawChart(){
  const svg=document.getElementById("chart");const W=300,H=150,pad=24;
  const series=[{name:strat,color:"#dc2626"},{name:"DC",color:"#2563eb"},{name:"Aleatorio",color:"#94a3b8"}];
  const uniq=[...new Map(series.map(s=>[s.name,s])).values()];
  const xs=k=>pad+(W-pad-6)*(k/DATA.maxK), ys=v=>H-pad-(H-pad-6)*(v/DATA.n);
  let g='<line x1="'+pad+'" y1="'+(H-pad)+'" x2="'+(W-6)+'" y2="'+(H-pad)+'" stroke="#cbd5e1"/>'+
        '<line x1="'+pad+'" y1="6" x2="'+pad+'" y2="'+(H-pad)+'" stroke="#cbd5e1"/>'+
        '<text x="2" y="12" font-size="9" fill="#64748b">'+DATA.n+'</text>'+
        '<text x="6" y="'+(H-pad+3)+'" font-size="9" fill="#64748b">0</text>'+
        '<text x="'+(W-12)+'" y="'+(H-6)+'" font-size="9" fill="#64748b">k='+DATA.maxK+'</text>';
  uniq.forEach(s=>{const c=lccCurve(s.name);let d="";c.forEach((v,k)=>d+=(k?"L":"M")+xs(k).toFixed(1)+" "+ys(v).toFixed(1)+" ");
    g+='<path d="'+d+'" fill="none" stroke="'+s.color+'" stroke-width="2"/>';});
  svg.innerHTML=g;
  document.getElementById("chartLeg").innerHTML=uniq.map(s=>'<span class="it"><span class="dot" style="background:'+s.color+'"></span>'+s.name+'</span>').join("");
}

// ===== tooltip =====
const tip=document.getElementById("tooltip");
cy.on("mouseover","node",e=>{const d=e.target.data();
  tip.innerHTML='<div class="tt">'+d.label+' · '+d.role+(d.broker?' ★':'')+'</div>'+
    '<div class="r"><span>'+d.dept+'</span><span></span></div>'+
    '<div class="r"><span>grau</span><span>'+d.degree+'</span></div>'+
    '<div class="r"><span>DC</span><span>'+d.dc.toFixed(3)+'</span></div>'+
    '<div class="r"><span>CLC</span><span>'+d.clc.toFixed(3)+'</span></div>'+
    '<div class="r"><span>ISC</span><span>'+d.isc.toFixed(1)+'</span></div>'+
    '<div class="r"><span>Betweenness</span><span>'+d.betw.toFixed(1)+'</span></div>'+
    '<div class="r"><span>ICDC</span><span>'+d.icdc.toFixed(4)+'</span></div>';
  tip.classList.add("on");});
cy.on("mousemove","node",e=>{const ev=e.originalEvent;if(!ev)return;let x=ev.clientX+14,y=ev.clientY+14;
  if(x+tip.offsetWidth>innerWidth)x=ev.clientX-tip.offsetWidth-14;if(y+tip.offsetHeight>innerHeight)y=ev.clientY-tip.offsetHeight-14;
  tip.style.left=x+"px";tip.style.top=y+"px";});
cy.on("mouseout","node",()=>tip.classList.remove("on"));

// ===== animação SIR =====
let scenario="baseline", sirT=0, sirTimer=null;
function sirFrames(){return DATA.sir[scenario].frames;}
document.getElementById("sirStep").max=sirFrames().length-1;
function exitSir(){if(sirTimer){clearInterval(sirTimer);sirTimer=null;}cy.nodes().removeClass("sir-i sir-r sir-x");}
function sirFrame(t){
  const fr=sirFrames();if(t<0||t>=fr.length)return;sirT=t;
  // limpar demissão visual ao animar
  cy.nodes().removeClass("demitido sir-i sir-r sir-x");cy.edges().removeClass("dim");
  const f=fr[t];let S=0,I=0,R=0,X=0;
  for(let i=0;i<DATA.nodeOrder.length;i++){const node=cy.getElementById("n"+DATA.nodeOrder[i]);if(node.empty())continue;
    const ch=f.charAt(i);if(ch==="I"){node.addClass("sir-i");I++;}else if(ch==="R"){node.addClass("sir-r");R++;}else if(ch==="X"){node.addClass("sir-x");X++;}else S++;}
  document.getElementById("sirStep").value=t;document.getElementById("sirT").textContent=t;
  document.getElementById("sirCounts").textContent="S="+S+" I="+I+" R="+R+(X?(" · demitidos="+X):"")+" · tocados="+(I+R);
}
function sirPlay(){const fr=sirFrames();if(sirTimer)return;if(sirT>=fr.length-1)sirT=-1;
  sirTimer=setInterval(()=>{const fr=sirFrames();if(sirT>=fr.length-1){clearInterval(sirTimer);sirTimer=null;return;}sirFrame(sirT+1);},350);}
document.getElementById("sirPlay").onclick=()=>{document.getElementById("sirStep").max=sirFrames().length-1;sirPlay();};
document.getElementById("sirReset").onclick=()=>{if(sirTimer){clearInterval(sirTimer);sirTimer=null;}sirFrame(0);};
document.getElementById("sirStep").oninput=e=>{if(sirTimer){clearInterval(sirTimer);sirTimer=null;}sirFrame(+e.target.value);};
document.getElementById("sirScenario").onclick=()=>{
  scenario=scenario==="baseline"?"contido":"baseline";
  document.getElementById("sirScenario").textContent=scenario==="baseline"?"Cenário: SEM demissão":"Cenário: COM demissão (ICDC top-3)";
  document.getElementById("sirScenario").classList.toggle("active",scenario==="contido");
  document.getElementById("sirStep").max=sirFrames().length-1;sirFrame(0);};

// ===== legendas =====
document.getElementById("deptLeg").innerHTML=Object.entries(PALETTE).map(([d,c])=>'<span class="it"><span class="dot" style="background:'+c+'"></span>'+d+'</span>').join("")+
  '<span class="it"><span class="dot" style="background:#dc2626;border-radius:3px"></span>♦ articulador (broker)</span>';

// ===== tour =====
const BEATS=[
 {t:"Esta é a rede da empresa: <b>"+DATA.n+" funcionários</b> em 7 departamentos. Cada cor é um departamento; os losangos vermelhos (♦) são os <b>articuladores</b> — os únicos elos entre as panelinhas. Uma fraude começou e se alastra por conluio.",a:()=>{exitSir();strat="ICDC";kSel=0;syncStrat();applyDemissao();sizeByMetric("icdc");}},
 {t:"<b>Sem fazer nada</b>, veja a fraude se alastrar pela rede inteira. Aperte Play na barra de cima — ela cruza de departamento em departamento <b>passando pelos articuladores</b>.",a:()=>{scenarioSet("baseline");sirFrame(0);}},
 {t:"Tentação óbvia: <b>demitir os populares</b>. A métrica DC (grau) aponta os operadores da panelinha densa. Demita os 3 primeiros do DC…",a:()=>{exitSir();strat="DC";kSel=3;syncStrat();applyDemissao();}},
 {t:"…e a rede <b>quase não se quebra</b>: o maior componente mal encolhe. Demitir quem tem muitos contatos <b>internos</b> não corta nenhuma ponte. Grau alto ≠ crítico.",a:()=>{strat="DC";kSel=3;syncStrat();applyDemissao();}},
 {t:"Agora a estratégia do <b>ICDC</b>: ele combina ponte (ISC) + coesão (CLC) + distância e aponta os <b>articuladores</b>. Demita os 3 primeiros do ICDC…",a:()=>{exitSir();strat="ICDC";kSel=3;syncStrat();applyDemissao();}},
 {t:"…e a rede <b>se fragmenta</b>: o maior componente desaba e surgem ilhas isoladas. Com as mesmas 3 demissões, o ICDC corta o conluio que o DC deixou intacto. Veja a curva LCC×k: vermelho (ICDC) despenca, azul (DC) resiste.",a:()=>{strat="ICDC";kSel=3;syncStrat();applyDemissao();}},
 {t:"E o alastramento? <b>Cenário COM demissão (ICDC top-3)</b>: aperte Play. A fraude agora fica <b>presa</b> — os demitidos (apagados) eram as únicas pontes, e ela não alcança os outros departamentos.",a:()=>{scenarioSet("contido");sirFrame(0);}},
 {t:"<b>Conclusão:</b> para impedir um alastramento, não desligue o mais <b>popular</b> — desligue o <b>articulador</b>. O ICDC encontra esses pontos automaticamente, no nível do Betweenness (padrão-ouro de ponte) e muito acima do grau. Explore à vontade os controles à direita.",a:()=>{exitSir();strat="ICDC";kSel=0;syncStrat();applyDemissao();}}
];
function syncStrat(){document.querySelectorAll("#stratBtns .btn").forEach(x=>x.classList.toggle("active",x.dataset.s===strat));document.getElementById("k").value=kSel;}
function scenarioSet(s){scenario=s;document.getElementById("sirScenario").textContent=s==="baseline"?"Cenário: SEM demissão":"Cenário: COM demissão (ICDC top-3)";document.getElementById("sirScenario").classList.toggle("active",s==="contido");document.getElementById("sirStep").max=sirFrames().length-1;}
let beat=-1,tourOn=false;
function tourGo(i){if(i<0||i>=BEATS.length)return;beat=i;const b=BEATS[i];if(b.a)b.a();
  document.getElementById("btext").innerHTML=b.t;document.getElementById("bprog").textContent=(i+1)+"/"+BEATS.length;
  document.getElementById("bprev").disabled=i===0;document.getElementById("bnext").textContent=i===BEATS.length-1?"Encerrar ✓":"Próximo →";}
function tourStart(){tourOn=true;document.getElementById("banner").classList.add("on");cy.fit(undefined,80);tourGo(0);}
function tourEnd(){tourOn=false;document.getElementById("banner").classList.remove("on");cy.fit(undefined,30);document.getElementById("tourBtn").textContent="↻ Refazer tour";}
document.getElementById("tourBtn").onclick=tourStart;
document.getElementById("bnext").onclick=()=>{if(beat===BEATS.length-1)tourEnd();else tourGo(beat+1);};
document.getElementById("bprev").onclick=()=>tourGo(beat-1);
document.getElementById("bskip").onclick=tourEnd;
document.addEventListener("keydown",e=>{if(!tourOn)return;if(e.key==="ArrowRight"||e.key==="Enter"){e.preventDefault();if(beat===BEATS.length-1)tourEnd();else tourGo(beat+1);}else if(e.key==="ArrowLeft"){e.preventDefault();tourGo(beat-1);}else if(e.key==="Escape")tourEnd();});

// init
applyColor();sizeByMetric("icdc");applyDemissao();cy.fit(undefined,30);
</script>
</body>
</html>
""";
}
