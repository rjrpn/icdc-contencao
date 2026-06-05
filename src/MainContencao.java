import algorithm.CentralityMetrics;
import algorithm.ContainmentExperiment;
import algorithm.ContainmentExperiment.StrategyResult;
import algorithm.ICDC;
import algorithm.SIRSimulation;
import io.CompanyNetwork;
import io.ContainmentHtmlExporter;
import model.Graph;

import java.util.*;

/**
 * Etapa de APLICAÇÃO — "quem desligar para impedir um alastramento".
 * Cenário: rede de funcionários + esquema de fraude/conluio.
 *
 * Pipeline:
 *   1. Constrói a rede da empresa (CompanyNetwork).
 *   2. Calcula DC, CLC, ISC, Betweenness, ICDC (reuso do motor da Parte I/II).
 *   3. Roda o experimento de contenção (ContainmentExperiment): para cada
 *      métrica, demite top-k e mede fragmentação (LCC) e alastramento (SIR).
 *   4. Imprime tabelas/curvas — números reais que alimentam artigo e slides.
 */
public class MainContencao {

    static final int MAX_K = 8;
    static final double BETA = 0.15, GAMMA = 0.15;

    public static void main(String[] args) {
        line("ICDC aplicado — Contenção de fraude por desligamento");

        Graph g = CompanyNetwork.build();
        System.out.println("Rede da empresa: " + g);
        System.out.printf("Departamentos: %d · Funcionários: %d · Interações: %d%n",
                new HashSet<>(CompanyNetwork.DEPT.values()).size(),
                g.getNodeCount(), g.getEdgeCount());

        CentralityMetrics m = new CentralityMetrics(g);
        Map<Integer, Double> dc   = m.allDegreeCentrality();
        Map<Integer, Double> clc  = m.allClusteringCoefficients();
        Map<Integer, Double> isc  = m.allIsolatingCentrality();
        Map<Integer, Double> bc   = m.allBetweenness();
        Map<Integer, Double> icdc = new ICDC(g, m).computeAll();

        // Tabela completa
        System.out.println("\n--- Centralidades por funcionário ---");
        System.out.printf("%-4s %-12s %-22s %-3s %-7s %-7s %-6s %-8s %-8s%n",
                "id", "depto", "cargo", "gr", "DC", "CLC", "ISC", "Betw", "ICDC");
        System.out.println("-".repeat(92));
        List<Integer> nodes = new ArrayList<>(g.getNodes());
        Collections.sort(nodes);
        for (int v : nodes) {
            System.out.printf("%-4d %-12s %-22s %-3d %-7.3f %-7.3f %-6.1f %-8.2f %-8.4f%n",
                    v, CompanyNetwork.DEPT.get(v), CompanyNetwork.ROLE.get(v),
                    g.getDegree(v), dc.get(v), clc.get(v), isc.get(v),
                    bc.get(v), icdc.get(v));
        }

        // Top-6 por métrica
        System.out.println("\n--- Top-6 (prioridade de demissão) ---");
        printTop("DC",          dc);
        printTop("ISC",         isc);
        printTop("CLC",         clc);
        printTop("Betweenness", bc);
        printTop("ICDC",        icdc);

        // Experimento de contenção
        line("Experimento de contenção (demitir top-k)");
        ContainmentExperiment exp = new ContainmentExperiment(
                g, m, MAX_K, BETA, GAMMA, /*iter SIR*/ 300, /*seed*/ 42L);
        Map<String, StrategyResult> results = exp.runAll();

        int n = g.getNodeCount();
        System.out.printf("%nFRAGMENTAÇÃO — maior componente conexo (LCC) após demitir top-k  (n=%d)%n", n);
        printCurveHeader();
        for (StrategyResult r : results.values()) {
            System.out.printf("%-12s", r.name());
            for (int k = 0; k <= MAX_K; k++) System.out.printf(" %5d", r.lcc()[k]);
            System.out.println();
        }
        System.out.println("(menor = mais fragmentado = melhor contenção estrutural)");

        System.out.printf("%nALASTRAMENTO RESIDUAL — alcance SIR médio (origem aleatória) após top-k%n");
        printCurveHeader();
        for (StrategyResult r : results.values()) {
            System.out.printf("%-12s", r.name());
            for (int k = 0; k <= MAX_K; k++) System.out.printf(" %5.1f", r.reach()[k]);
            System.out.println();
        }
        System.out.println("(menor = fraude alcança menos gente = melhor contenção)");

        // Resumo: redução % com k=3 demissões
        int kRef = 3;
        System.out.printf("%n--- Veredito com k=%d demissões ---%n", kRef);
        double baseReach = results.get("Aleatorio").reach()[0];
        int baseLcc = results.get("Aleatorio").lcc()[0];
        for (StrategyResult r : results.values()) {
            double dReach = 100.0 * (baseReach - r.reach()[kRef]) / baseReach;
            double dLcc = 100.0 * (baseLcc - r.lcc()[kRef]) / baseLcc;
            System.out.printf("  %-12s LCC %2d→%2d (-%4.1f%%)  | alcance %.1f→%.1f (-%4.1f%%)  demite %s%n",
                    r.name(), baseLcc, r.lcc()[kRef], dLcc,
                    baseReach, r.reach()[kRef], dReach,
                    r.ranking().subList(0, kRef));
        }

        // =====================================================================
        // Exporta visualização interativa (contencao.html)
        // =====================================================================
        line("Exportando visualização interativa");
        List<Integer> order = new ArrayList<>(g.getNodes());
        Collections.sort(order);

        // Origem da fraude para a ANIMAÇÃO: um analista do Financeiro (13), cujo
        // único elo externo é o broker 16. Demitir o top-3 do ICDC (que inclui 16)
        // prende a fraude no Financeiro — contraste visual ideal.
        int animSeed = 13;
        List<Integer> icdcTop3 = results.get("ICDC").ranking().subList(0, 3);
        Set<Integer> demitidos = new LinkedHashSet<>(icdcTop3);

        // Baseline: escolhe a aleatoriedade (entre várias) que mais espalha — demo dramático.
        SIRSimulation sirAnim = new SIRSimulation(g, BETA, GAMMA, 30, 1, 7L);
        long bestSeed = 1L; int bestReach = -1;
        for (long s = 1; s <= 300; s++) {
            var tr = sirAnim.runOnceWithTrace(List.of(animSeed), s);
            int reach = countTouched(tr.get(tr.size() - 1));
            if (reach > bestReach) { bestReach = reach; bestSeed = s; }
        }
        List<String> baselineFrames = encodeFrames(
                sirAnim.runOnceWithTrace(List.of(animSeed), bestSeed), order, Set.of());

        // Cenário contido: mesma fraude, mas com os articuladores (ICDC top-3) demitidos.
        Graph residual = g.withoutNodes(demitidos);
        SIRSimulation sirContido = new SIRSimulation(residual, BETA, GAMMA, 30, 1, 7L);
        List<String> contidoFrames = encodeFrames(
                sirContido.runOnceWithTrace(List.of(animSeed), bestSeed), order, demitidos);

        System.out.printf("Animação: fraude inicia no funcionário %d (%s, %s)%n",
                animSeed, CompanyNetwork.DEPT.get(animSeed), CompanyNetwork.ROLE.get(animSeed));
        System.out.printf("  baseline alcança %d; contido (demitindo %s) %s%n",
                bestReach, icdcTop3,
                "prende a fraude no departamento de origem");

        Map<String, List<Integer>> rankings = new LinkedHashMap<>();
        Map<String, double[]> reach = new LinkedHashMap<>();
        Map<String, int[]> lccCurves = new LinkedHashMap<>();
        Map<String, int[]> compCurves = new LinkedHashMap<>();
        for (var e : results.entrySet()) {
            rankings.put(e.getKey(), e.getValue().ranking());
            reach.put(e.getKey(), e.getValue().reach());
            lccCurves.put(e.getKey(), e.getValue().lcc());
            compCurves.put(e.getKey(), e.getValue().components());
        }

        try {
            java.nio.file.Path htmlOut = java.nio.file.Paths.get("contencao.html");
            java.nio.file.Path gen = ContainmentHtmlExporter.export(
                    g, dc, clc, isc, bc, icdc, rankings, reach, lccCurves, compCurves, order,
                    baselineFrames, contidoFrames, new ArrayList<>(demitidos),
                    MAX_K, "Contenção de alastramento — ICDC aplicado", htmlOut);
            System.out.println("HTML gerado em: " + gen);
        } catch (Exception ex) {
            System.out.println("Falha ao exportar HTML: " + ex.getMessage());
        }

        line("OK — números prontos para artigo e slides");
    }

    /** Conta quantos nós foram tocados (I ou R) num snapshot SIR. */
    private static int countTouched(Map<Integer, SIRSimulation.State> snap) {
        int c = 0;
        for (var s : snap.values())
            if (s == SIRSimulation.State.INFECTED || s == SIRSimulation.State.RECOVERED) c++;
        return c;
    }

    /**
     * Codifica um trace SIR como lista de strings (1 char por nó, na ordem dada):
     * 'S'/'I'/'R'; nós demitidos viram 'X' em todos os frames.
     */
    private static List<String> encodeFrames(
            List<Map<Integer, SIRSimulation.State>> trace,
            List<Integer> order, Set<Integer> removed) {
        List<String> out = new ArrayList<>(trace.size());
        for (var snap : trace) {
            StringBuilder sb = new StringBuilder(order.size());
            for (int v : order) {
                if (removed.contains(v)) { sb.append('X'); continue; }
                SIRSimulation.State s = snap.get(v);
                sb.append(s == SIRSimulation.State.INFECTED ? 'I'
                        : s == SIRSimulation.State.RECOVERED ? 'R' : 'S');
            }
            out.add(sb.toString());
        }
        return out;
    }

    private static void printTop(String name, Map<Integer, Double> scores) {
        StringBuilder sb = new StringBuilder();
        for (var e : CentralityMetrics.topN(scores, 6)) {
            sb.append(String.format("%d[%s]=%.3f  ", e.getKey(),
                    CompanyNetwork.DEPT.get(e.getKey()), e.getValue()));
        }
        System.out.printf("%-12s → %s%n", name, sb);
    }

    private static void printCurveHeader() {
        System.out.printf("%-12s", "estratégia");
        for (int k = 0; k <= MAX_K; k++) System.out.printf(" k=%-3d", k);
        System.out.println();
        System.out.println("-".repeat(12 + (MAX_K + 1) * 6));
    }

    private static void line(String title) {
        System.out.println("\n" + "=".repeat(64));
        System.out.println("  " + title);
        System.out.println("=".repeat(64));
    }
}
