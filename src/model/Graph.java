package model;

import java.util.*;

/**
 * Grafo não-direcionado representado por lista de adjacência.
 *
 * Fornece:
 *  - addEdge / getNeighbors / getDegree
 *  - getMinDegree()          → usado em ISC (Dδ)
 *  - shortestPath(v, u)      → BFS, O(n+m)
 *  - allShortestPaths(v)     → BFS a partir de v para todos os nós, retorna map
 *
 * Notação do artigo: G = (V, E), n = |V|, m = |E|, k = grau máximo
 */
public class Graph {

    // Mapa: id do nó → lista de ids dos vizinhos
    private final Map<Integer, List<Integer>> adjacency;
    private int edgeCount;

    public Graph() {
        this.adjacency = new HashMap<>();
        this.edgeCount = 0;
    }

    // -------------------------------------------------------------------------
    // Construção do grafo
    // -------------------------------------------------------------------------

    /** Garante que o nó existe mesmo sem arestas */
    public void addNode(int id) {
        adjacency.putIfAbsent(id, new ArrayList<>());
    }

    /** Adiciona aresta não-direcionada (u, v) */
    public void addEdge(int u, int v) {
        addNode(u);
        addNode(v);
        // Evita arestas duplicadas e self-loops
        if (u == v) return;
        if (!adjacency.get(u).contains(v)) {
            adjacency.get(u).add(v);
            adjacency.get(v).add(u);
            edgeCount++;
        }
    }

    // -------------------------------------------------------------------------
    // Consultas básicas
    // -------------------------------------------------------------------------

    public Set<Integer> getNodes() {
        return Collections.unmodifiableSet(adjacency.keySet());
    }

    public List<Integer> getNeighbors(int v) {
        return adjacency.getOrDefault(v, Collections.emptyList());
    }

    /** d(v) — grau do nó v */
    public int getDegree(int v) {
        return adjacency.getOrDefault(v, Collections.emptyList()).size();
    }

    /** n — número total de nós */
    public int getNodeCount() {
        return adjacency.size();
    }

    /** m — número total de arestas */
    public int getEdgeCount() {
        return edgeCount;
    }

    /**
     * Dδ — grau mínimo do grafo.
     * Usado em ISC: |N(v) ∩ Dδ|  conta vizinhos com grau == grau_mínimo
     */
    public int getMinDegree() {
        return adjacency.keySet().stream()
                .mapToInt(this::getDegree)
                .min()
                .orElse(0);
    }

    /** Grau máximo k — usado na análise de complexidade */
    public int getMaxDegree() {
        return adjacency.keySet().stream()
                .mapToInt(this::getDegree)
                .max()
                .orElse(0);
    }

    // -------------------------------------------------------------------------
    // BFS — menor caminho
    // -------------------------------------------------------------------------

    /**
     * Calcula a distância do menor caminho entre v e u.
     * Retorna Integer.MAX_VALUE se não existe caminho.
     * Complexidade: O(n + m)
     */
    public int shortestPath(int source, int target) {
        if (source == target) return 0;
        Map<Integer, Integer> dist = bfsDistances(source);
        return dist.getOrDefault(target, Integer.MAX_VALUE);
    }

    /**
     * BFS a partir de 'source', retorna mapa id → distância para todos os nós.
     * Nós inalcançáveis não aparecem no mapa.
     * Complexidade: O(n + m)
     */
    public Map<Integer, Integer> bfsDistances(int source) {
        Map<Integer, Integer> dist = new HashMap<>();
        Queue<Integer> queue = new LinkedList<>();
        dist.put(source, 0);
        queue.add(source);

        while (!queue.isEmpty()) {
            int current = queue.poll();
            int currentDist = dist.get(current);
            for (int neighbor : getNeighbors(current)) {
                if (!dist.containsKey(neighbor)) {
                    dist.put(neighbor, currentDist + 1);
                    queue.add(neighbor);
                }
            }
        }
        return dist;
    }

    // -------------------------------------------------------------------------
    // Componentes conexos e remoção de nós — base do experimento de contenção
    // -------------------------------------------------------------------------

    /**
     * Cópia do grafo SEM um conjunto de nós (e suas arestas).
     * É a operação de "desligar/demitir": o nó some da rede levando seus laços.
     * Não muta o grafo original.
     *
     * @param removed ids dos nós a remover (desligados)
     * @return novo Graph apenas com os nós restantes e arestas entre eles
     */
    public Graph withoutNodes(Set<Integer> removed) {
        Graph g = new Graph();
        for (int v : adjacency.keySet()) {
            if (!removed.contains(v)) g.addNode(v);
        }
        for (int u : adjacency.keySet()) {
            if (removed.contains(u)) continue;
            for (int v : adjacency.get(u)) {
                if (u < v && !removed.contains(v)) g.addEdge(u, v);
            }
        }
        return g;
    }

    /**
     * Tamanho do MAIOR componente conexo (LCC).
     * Métrica de fragmentação: quanto menor o LCC após remover nós,
     * mais a rede foi quebrada e menos um alastramento consegue alcançar.
     * Complexidade: O(n + m) via BFS sobre componentes.
     */
    public int largestComponentSize() {
        Set<Integer> visited = new HashSet<>();
        int largest = 0;
        for (int start : adjacency.keySet()) {
            if (visited.contains(start)) continue;
            int size = 0;
            Queue<Integer> queue = new LinkedList<>();
            queue.add(start);
            visited.add(start);
            while (!queue.isEmpty()) {
                int cur = queue.poll();
                size++;
                for (int nb : getNeighbors(cur)) {
                    if (!visited.contains(nb)) {
                        visited.add(nb);
                        queue.add(nb);
                    }
                }
            }
            if (size > largest) largest = size;
        }
        return largest;
    }

    /** Número de componentes conexos do grafo. */
    public int connectedComponentCount() {
        Set<Integer> visited = new HashSet<>();
        int components = 0;
        for (int start : adjacency.keySet()) {
            if (visited.contains(start)) continue;
            components++;
            Queue<Integer> queue = new LinkedList<>();
            queue.add(start);
            visited.add(start);
            while (!queue.isEmpty()) {
                int cur = queue.poll();
                for (int nb : getNeighbors(cur)) {
                    if (!visited.contains(nb)) {
                        visited.add(nb);
                        queue.add(nb);
                    }
                }
            }
        }
        return components;
    }

    // -------------------------------------------------------------------------
    // Utilitários
    // -------------------------------------------------------------------------

    /** Verifica se dois nós são vizinhos diretos */
    public boolean areNeighbors(int u, int v) {
        return adjacency.getOrDefault(u, Collections.emptyList()).contains(v);
    }

    @Override
    public String toString() {
        return String.format("Graph[nodes=%d, edges=%d, maxDegree=%d, minDegree=%d]",
                getNodeCount(), getEdgeCount(), getMaxDegree(), getMinDegree());
    }
}
