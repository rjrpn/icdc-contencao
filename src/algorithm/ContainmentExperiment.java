package algorithm;

import model.Graph;

import java.util.*;

/**
 * Experimento de CONTENÇÃO por remoção de nós — "quem desligar (demitir) para
 * impedir um alastramento".
 *
 * Para cada estratégia de ranqueamento (DC, ISC, CLC, Betweenness, ICDC,
 * Aleatório), removemos os top-k nós e medimos o quanto o alastramento é contido:
 *
 *   1. FRAGMENTAÇÃO (estrutural, determinística):
 *        LCC(k) = tamanho do maior componente conexo após demitir os top-k.
 *      Quanto menor o LCC, mais a rede foi quebrada — menos a fraude alcança.
 *
 *   2. ALASTRAMENTO RESIDUAL (epidemiológico, modelo SIR):
 *        F(k) = alcance médio de uma fraude que irrompe num funcionário
 *        ALEATÓRIO entre os sobreviventes, na rede já sem os top-k.
 *      Origem aleatória + média sobre muitas irrupções → mede a CAPACIDADE de
 *      espalhamento que sobra na rede, independente da sorte de onde começa.
 *
 * A melhor métrica é a que, removendo MENOS gente, derruba mais o LCC e o F.
 * Reusa Graph.withoutNodes / largestComponentSize, CentralityMetrics, ICDC e
 * SIRSimulation — sem reimplementar nada do motor da Parte I/II.
 */
public class ContainmentExperiment {

    /** Resultado por estratégia: ranking + curvas LCC(k) e F(k) para k=0..maxK. */
    public record StrategyResult(
            String name,
            List<Integer> ranking,   // nós em ordem de prioridade de demissão
            int[] lcc,               // lcc[k] = maior componente após remover top-k
            int[] components,        // components[k] = nº de componentes após top-k
            double[] reach           // reach[k] = alcance SIR médio (origem aleatória)
    ) {}

    private final Graph graph;
    private final CentralityMetrics metrics;
    private final int maxK;
    private final double beta, gamma;
    private final int sirIterations;
    private final long seed;

    public ContainmentExperiment(Graph graph, CentralityMetrics metrics,
                                 int maxK, double beta, double gamma,
                                 int sirIterations, long seed) {
        this.graph = graph;
        this.metrics = metrics;
        this.maxK = maxK;
        this.beta = beta;
        this.gamma = gamma;
        this.sirIterations = sirIterations;
        this.seed = seed;
    }

    // =========================================================================
    // Rankings — top-k de cada métrica
    // =========================================================================

    private List<Integer> rankingFrom(Map<Integer, Double> scores) {
        List<Map.Entry<Integer, Double>> list = new ArrayList<>(scores.entrySet());
        // Desempate determinístico por id, para reprodutibilidade.
        list.sort((a, b) -> {
            int c = Double.compare(b.getValue(), a.getValue());
            return c != 0 ? c : Integer.compare(a.getKey(), b.getKey());
        });
        List<Integer> r = new ArrayList<>();
        for (var e : list) r.add(e.getKey());
        return r;
    }

    /** Ordem de remoção aleatória reprodutível (baseline = piso). */
    private List<Integer> randomRanking(long s) {
        List<Integer> r = new ArrayList<>(graph.getNodes());
        Collections.shuffle(r, new Random(s));
        return r;
    }

    // =========================================================================
    // Curvas de contenção para um ranking fixo
    // =========================================================================

    /** LCC e nº de componentes após remover top-0..top-maxK do ranking. */
    private int[][] structuralCurves(List<Integer> ranking) {
        int[] lcc = new int[maxK + 1];
        int[] comp = new int[maxK + 1];
        for (int k = 0; k <= maxK; k++) {
            Set<Integer> removed = new HashSet<>(ranking.subList(0, Math.min(k, ranking.size())));
            Graph residual = graph.withoutNodes(removed);
            lcc[k] = residual.largestComponentSize();
            comp[k] = residual.connectedComponentCount();
        }
        return new int[][]{lcc, comp};
    }

    /**
     * Alcance SIR médio com origem ALEATÓRIA entre os sobreviventes, na rede
     * sem os top-k. Cada iteração sorteia uma origem diferente; a média mede a
     * capacidade de espalhamento que resta. F NÃO inclui a própria origem além
     * do que ela contagia (F = |I∪R| no fim, conforme Parte I/II).
     */
    private double[] reachCurve(List<Integer> ranking) {
        double[] reach = new double[maxK + 1];
        Random rng = new Random(seed ^ ranking.hashCode());
        for (int k = 0; k <= maxK; k++) {
            Set<Integer> removed = new HashSet<>(ranking.subList(0, Math.min(k, ranking.size())));
            Graph residual = graph.withoutNodes(removed);
            List<Integer> survivors = new ArrayList<>(residual.getNodes());
            if (survivors.isEmpty()) { reach[k] = 0.0; continue; }

            SIRSimulation sir = new SIRSimulation(residual, beta, gamma,
                    40, sirIterations, seed + k);
            double sum = 0.0;
            for (int it = 0; it < sirIterations; it++) {
                int origin = survivors.get(rng.nextInt(survivors.size()));
                int[] curve = sir.runOnce(List.of(origin));
                sum += curve[curve.length - 1];
            }
            reach[k] = sum / sirIterations;
        }
        return reach;
    }

    private StrategyResult build(String name, List<Integer> ranking) {
        int[][] s = structuralCurves(ranking);
        return new StrategyResult(name, ranking, s[0], s[1], reachCurve(ranking));
    }

    // =========================================================================
    // Roda todas as estratégias
    // =========================================================================

    public Map<String, StrategyResult> runAll() {
        Map<Integer, Double> dc   = metrics.allDegreeCentrality();
        Map<Integer, Double> isc  = metrics.allIsolatingCentrality();
        Map<Integer, Double> clc  = metrics.allClusteringCoefficients();
        Map<Integer, Double> bc   = metrics.allBetweenness();
        Map<Integer, Double> icdc = new ICDC(graph, metrics).computeAll();

        Map<String, StrategyResult> out = new LinkedHashMap<>();
        out.put("ICDC",        build("ICDC",        rankingFrom(icdc)));
        out.put("Betweenness", build("Betweenness", rankingFrom(bc)));
        out.put("DC",          build("DC",          rankingFrom(dc)));
        out.put("ISC",         build("ISC",         rankingFrom(isc)));
        out.put("CLC",         build("CLC",         rankingFrom(clc)));
        out.put("Aleatorio",   buildRandomAveraged());
        return out;
    }

    /** Baseline aleatório = média de várias ordens de remoção (curva suave). */
    private StrategyResult buildRandomAveraged() {
        int trials = 50;
        double[] lccAcc = new double[maxK + 1];
        double[] compAcc = new double[maxK + 1];
        double[] reachAcc = new double[maxK + 1];
        List<Integer> sampleRanking = null;
        for (int t = 0; t < trials; t++) {
            List<Integer> r = randomRanking(seed + 1000L * t);
            if (t == 0) sampleRanking = r;
            int[][] s = structuralCurves(r);
            double[] re = reachCurve(r);
            for (int k = 0; k <= maxK; k++) {
                lccAcc[k] += s[0][k];
                compAcc[k] += s[1][k];
                reachAcc[k] += re[k];
            }
        }
        int[] lcc = new int[maxK + 1];
        int[] comp = new int[maxK + 1];
        double[] reach = new double[maxK + 1];
        for (int k = 0; k <= maxK; k++) {
            lcc[k] = (int) Math.round(lccAcc[k] / trials);
            comp[k] = (int) Math.round(compAcc[k] / trials);
            reach[k] = reachAcc[k] / trials;
        }
        return new StrategyResult("Aleatorio", sampleRanking, lcc, comp, reach);
    }
}
