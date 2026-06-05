package io;

import model.Graph;

import java.util.*;

/**
 * Rede social corporativa sintética — cenário "quem desligar para impedir um
 * alastramento", aplicado a um ESQUEMA DE FRAUDE/CONLUIO numa empresa.
 *
 * Modelagem:
 *   - Nós  = funcionários.
 *   - Arestas = interação/colaboração recorrente (quem troca com quem).
 *   - "Desligar" = demitir = remover o nó (leva suas arestas junto).
 *
 * Topologia projetada para separar GRAU de ARTICULAÇÃO — é o que distingue
 * uma boa métrica de contenção de uma ingênua:
 *
 *   - WORKERS de departamento formam panelinhas densas (cliques) → grau ALTO
 *     e CLC ALTO, mas o time continua conectado sem qualquer um deles
 *     (conectividade interna redundante). Demiti-los quase não fragmenta.
 *     É a armadilha do DC (Degree): mira os "populares" e desperdiça o corte.
 *
 *   - BROKERS são os ÚNICOS elos entre departamentos (pontes / cut vertices),
 *     de grau MODESTO, cada um com um estagiário (folha, grau 1) pendurado.
 *     A folha liga o ISC; a vizinhança coesa do clique liga o CLC; a posição
 *     de ponte liga a articulação. Logo o ICDC (e o Betweenness) os elege —
 *     e demiti-los QUEBRA a rede, contendo o alastramento.
 *
 *   - INTERNS/terceirizados são folhas (grau 1).
 *
 * Os brokers formam a "espinha do conluio": a fraude passa de mão em mão
 * entre departamentos justamente por eles. A pergunta da etapa: QUEM DEMITIR
 * (top-k por cada métrica) para conter o alastramento com menos desligamentos?
 */
public final class CompanyNetwork {

    private CompanyNetwork() {}

    public static final Map<Integer, String> DEPT = new LinkedHashMap<>();
    public static final Map<Integer, String> ROLE = new LinkedHashMap<>();
    public static final Map<Integer, int[]>  POS  = new LinkedHashMap<>();
    /** true se o funcionário é um broker (ponte entre departamentos). */
    public static final Map<Integer, Boolean> BROKER = new LinkedHashMap<>();

    /** Funcionário: id, depto, cargo, posição absoluta (x,y) no canvas, é broker? */
    private record Emp(int id, String dept, String role, int x, int y, boolean broker) {}

    private static final Emp[] EMPLOYEES = {
        // ── Diretoria (backbone) ─────────────────────────────────────────────
        new Emp(1,  "Diretoria", "CEO",                 640, 250, false),
        new Emp(2,  "Diretoria", "Diretor Fin/Compras", 640, 410, true),
        new Emp(3,  "Diretoria", "Assessor",            640, 560, false),  // folha

        // ── Operações (clique GRANDE e densa = armadilha do DC) ──────────────
        new Emp(4,  "Operacoes", "Operador",            120, 120, false),
        new Emp(5,  "Operacoes", "Operador",            220, 130, false),
        new Emp(6,  "Operacoes", "Operador",            110, 220, false),
        new Emp(7,  "Operacoes", "Operador",            230, 230, false),
        new Emp(8,  "Operacoes", "Operador",            150, 300, false),
        new Emp(9,  "Operacoes", "Operador",            250, 310, false),
        new Emp(10, "Operacoes", "Operador",            180, 200, false),
        new Emp(11, "Operacoes", "Coordenador Ops",     200, 410, true),   // broker
        new Emp(12, "Operacoes", "Terceirizado",         80, 410, false),  // folha

        // ── Financeiro ───────────────────────────────────────────────────────
        new Emp(13, "Financeiro", "Analista Fin.",      320, 140, false),
        new Emp(14, "Financeiro", "Analista Fin.",      400, 150, false),
        new Emp(15, "Financeiro", "Analista Fin.",      360, 230, false),
        new Emp(16, "Financeiro", "Analista-chefe (NF)",360, 410, true),   // broker
        new Emp(17, "Financeiro", "Estagiário",         360, 560, false),  // folha

        // ── Compras ────────────────────────────────────────────────────────
        new Emp(18, "Compras", "Comprador",             470, 140, false),
        new Emp(19, "Compras", "Comprador",             550, 150, false),
        new Emp(20, "Compras", "Comprador",             510, 230, false),
        new Emp(21, "Compras", "Comprador-chave",       510, 410, true),   // broker
        new Emp(22, "Compras", "Assistente",            510, 560, false),  // folha

        // ── Comercial ──────────────────────────────────────────────────────
        new Emp(23, "Comercial", "Vendedor",            770, 140, false),
        new Emp(24, "Comercial", "Vendedor",            850, 150, false),
        new Emp(25, "Comercial", "Vendedor",            810, 230, false),
        new Emp(26, "Comercial", "Key Account",         790, 410, true),   // broker
        new Emp(27, "Comercial", "Estagiário",          790, 560, false),  // folha

        // ── RH ───────────────────────────────────────────────────────────────
        new Emp(28, "RH", "Analista RH",                960, 150, false),
        new Emp(29, "RH", "Analista RH",                1040,180, false),
        new Emp(30, "RH", "Gerente RH",                 980, 410, true),   // broker
        new Emp(31, "RH", "Assistente",                 980, 560, false),  // folha

        // ── TI ─────────────────────────────────────────────────────────────
        new Emp(32, "TI", "Suporte",                    1130,180, false),
        new Emp(33, "TI", "Suporte",                    1190,250, false),
        new Emp(34, "TI", "Coordenador TI",             1160,410, true),   // broker
        new Emp(35, "TI", "Estagiário",                 1160,560, false),  // folha
    };

    private static final int[][] EDGES = {
        // ── Diretoria ────────────────────────────────────────────────────────
        {1,2},{2,3},{1,34},                  // CEO–Diretor, Diretor–Assessor(folha), CEO–TI

        // ── Operações: clique densa {4..10} (grau ~6, alto CLC) ──────────────
        {4,5},{4,6},{4,7},{4,8},{4,9},{4,10},
        {5,6},{5,7},{5,8},{5,9},{5,10},
        {6,7},{6,8},{6,9},{6,10},
        {7,8},{7,9},{7,10},
        {8,9},{8,10},{9,10},
        // broker 11 é o ÚNICO elo da Operações com o resto: liga a 2 workers + folha
        {11,4},{11,5},{11,12},

        // ── Financeiro: triângulo {13,14,15}; broker 16 liga a 1 worker + folha
        {13,14},{13,15},{14,15},
        {16,13},{16,17},

        // ── Compras: triângulo {18,19,20}; broker 21 liga a 1 worker + folha
        {18,19},{18,20},{19,20},
        {21,18},{21,22},

        // ── Comercial: triângulo {23,24,25}; broker 26 liga a 1 worker + folha
        {23,24},{23,25},{24,25},
        {26,23},{26,27},

        // ── RH: dupla {28,29}; broker 30 liga a 1 worker + folha ──────────────
        {28,29},{30,28},{30,31},

        // ── TI: dupla {32,33}; broker 34 liga a 1 worker + folha ──────────────
        {32,33},{34,32},{34,35},

        // ── Espinha do conluio: cadeia de brokers (pontes entre departamentos)
        //    Ops — Fin — Compras — Diretor — Comercial — RH — TI
        {11,16},{16,21},{21,2},{2,26},{26,30},{30,34},
    };

    /** Semente da fraude: onde o esquema começa (Analista-chefe que emite a NF fria). */
    public static final int FRAUD_SEED = 16;

    public static Graph build() {
        Graph g = new Graph();
        DEPT.clear(); ROLE.clear(); POS.clear(); BROKER.clear();
        for (Emp e : EMPLOYEES) {
            g.addNode(e.id());
            DEPT.put(e.id(), e.dept());
            ROLE.put(e.id(), e.role());
            POS.put(e.id(), new int[]{ e.x(), e.y() });
            BROKER.put(e.id(), e.broker());
        }
        for (int[] ed : EDGES) g.addEdge(ed[0], ed[1]);
        return g;
    }

    public static Map<Integer, int[]> positions() { return POS; }
}
