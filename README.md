# ICDC aplicado — "Quem desligar para impedir um alastramento"

> **Etapa de aplicação** do trabalho sobre o ICDC
> (_Isolating–Clustering–Distance Centrality_, Chiranjeevi et al., IEEE Access 2023).
> O **motor** de grafos (Graph, CentralityMetrics, ICDC, SIRSimulation) vem da
> Parte I/II, adaptado; a **camada de contenção** (rede da empresa, experimento,
> visualização) é nova. Repositório isolado, pronto para publicar no GitHub Pages.

Na Parte I/II o ICDC respondeu **por onde uma propagação começa mais forte**
(escolher sementes que _maximizam_ o alcance). Esta etapa ataca o problema
**dual**:

> **"Quem desligar para impedir um alastramento."**

Cenário: uma **empresa** onde um **esquema de fraude se alastra por conluio**
entre departamentos. **Desligar = demitir = remover o nó** (ele leva os laços
junto). Pergunta: **quem demitir para conter a fraude com o menor número de
desligamentos?** É o problema clássico de **imunização / contenção por remoção
de nós**.

---

## Demo ao vivo (GitHub Pages)

> Publique este diretório como um repositório próprio e ative o **GitHub Pages**
> (Settings → Pages → branch `main`, pasta raiz). Tudo aqui é estático
> (HTML/SVG/PDF), sem servidor. Ajuste o usuário/repo da URL abaixo.

- **Visualização interativa** — `https://rjrpn.github.io/icdc-contencao/contencao.html`
- **Slides** — `https://rjrpn.github.io/icdc-contencao/slides/contencao-icdc-design.html`
- **Artigo (web)** — `https://rjrpn.github.io/icdc-contencao/artigo/artigo.html`
- **Artigo (IEEE · PDF)** — `https://rjrpn.github.io/icdc-contencao/artigo/artigo-ieee.pdf`

O artigo vem em **duas formas**, cada uma para um uso: a versão **web**
(`artigo/artigo.html`) abre inline no navegador — ideal para o link do Pages,
como os slides; a versão **formal IEEE** de duas colunas (`artigo/artigo-ieee.pdf`)
é para entregar/imprimir. Os nomes de arquivo são _web-safe_ (sem espaços ou
acentos) para gerar links limpos.

---

## Resultado em uma frase

Com **3 demissões**, demitir pelos **articuladores** que o ICDC aponta reduz o
maior componente conexo da rede em **54%** (e o alastramento SIR em ~36%),
contra apenas **20%** ao demitir os funcionários mais **populares** (grau/DC).
O ICDC iguala o **Betweenness** (padrão-ouro de detecção de pontes) e supera de
longe as métricas de popularidade.

**Desligue a ponte, não o popular.**

| estratégia (k=3) | maior componente | ↓ fragmentação | quem demite |
|---|---|---|---|
| **ICDC** | 35→16 | **−54%** | 11, 16, 21 (articuladores) |
| Betweenness | 35→14 | −60% | 21, 16, 2 |
| ISC | 35→14 | −60% | 2, 11, 16 |
| DC (grau) | 35→28 | −20% | 4, 5, 6 (operadores populares) |
| CLC | 35→32 | −9% | 6, 7, 8 |
| Aleatório | 35→27 | −23% | — |

> Rede: **35 funcionários, 54 interações, 7 departamentos**. Números reais,
> produzidos por `MainContencao` (Java) e auditados por `verify.py`.

---

## Como rodar

### 1. Experimento + visualização (Java 17)

```bash
javac -d build -encoding UTF-8 src/*.java src/model/*.java src/io/*.java src/algorithm/*.java
java -cp build -Dfile.encoding=UTF-8 MainContencao
```

Imprime as tabelas de centralidade, os rankings, as curvas de contenção
(LCC e SIR por estratégia) e o veredito; e gera **`contencao.html`**
(visualização interativa standalone, Cytoscape.js via CDN).

### 2. Artigo + slides (Python — a partir dos dados reais já rodados)

```bash
python3 artigo/gerar_artigo.py
```

Lê os dados reais embutidos em `contencao.html` e gera:
- **`artigo/artigo.html`** — artigo em HTML, em inglês (abre no navegador);
- **`slides/contencao-icdc-aplicado.html`** — deck (reusa `slides/deck-stage.js`).

### 3. Artigo em formato IEEE (PDF de duas colunas)

```bash
python3 -m pip install --user --break-system-packages reportlab   # 1ª vez
python3 artigo/gerar_pdf_ieee.py
```

Gera **`artigo/artigo-ieee.pdf`** — artigo em **formato IEEE** (duas colunas,
Abstract + Index Terms, seções I–VI, figuras "Fig. N", Tabelas I–III, equação
numerada, referências [1]–[4]). As figuras são desenhadas nativamente no
reportlab a partir dos mesmos dados reais (sem SVG/conversor); a Fig. 1 (grafo)
ocupa a largura toda da página. Edite `AUTHORS`/`ADVISOR` no topo do script.

### 4. Verificação independente

```bash
python3 -m pip install --user --break-system-packages pypdf       # 1ª vez (checagem [L] do PDF)
python3 verify.py
```

Recomputa **todas** as métricas e curvas por métodos independentes e compara
contra a fonte (`CompanyNetwork.java`), o grafo Java, o JSON embutido em
`contencao.html`, o log do passo 1 (`/tmp/run1.log`), o artigo, os slides e o
PDF. Seções **A–K** — devem ficar **todas verdes**.

---

## Estrutura

```
icdc-contencao/
├── src/
│   ├── model/Graph.java               grafo + withoutNodes / largestComponentSize / connectedComponentCount
│   ├── algorithm/
│   │   ├── CentralityMetrics.java     DC, CLC, ISC + allBetweenness (Brandes)
│   │   ├── ICDC.java                  ICDC (eq. 7)
│   │   ├── SIRSimulation.java         modelo SIR (+ trace p/ a animação)
│   │   └── ContainmentExperiment.java remove top-k e mede LCC + SIR residual
│   ├── io/
│   │   ├── CompanyNetwork.java        ★ rede de 35 funcionários — FONTE DE VERDADE dos dados
│   │   └── ContainmentHtmlExporter.java  viz interativa da contenção
│   └── MainContencao.java             entry point — roda tudo e gera contencao.html
├── contencao.html                     viz interativa (GERADA pelo MainContencao)
├── artigo/
│   ├── gerar_artigo.py                gera artigo.html (EN) + slides aplicado (PT)
│   ├── gerar_pdf_ieee.py              gera artigo-ieee.pdf (IEEE 2 colunas)
│   ├── artigo.html                    artigo web, EN (GERADO)
│   └── artigo-ieee.pdf                artigo formal IEEE, PDF (GERADO · ENTREGÁVEL)
├── slides/
│   ├── contencao-icdc-aplicado.html   deck fonte, reusa deck-stage.js (GERADO)
│   ├── contencao-icdc-design.html     deck polido (Claude Design, standalone)
│   └── deck-stage.js                  web component dos slides
├── verify.py                          verificação independente (seções A–K)
└── README.md · CLAUDE.md · LICENSE · .gitignore · .gitattributes
```

> Config do IntelliJ (`ICDC_Project.iml`, `.idea/`) fica fora do versionamento
> (`.gitignore`) — é regenerada ao abrir o projeto na IDE.

**Fonte única de verdade dos dados:** `src/io/CompanyNetwork.java` (nós, arestas,
brokers, posições). O Java calcula tudo e embute os números em `contencao.html`;
os geradores Python e o `verify.py` leem **desse** JSON — nada é digitado à mão.

---

## Metodologia

**Centralidades** (motor da Parte I/II), por funcionário `v`:

```
DC(v)   = deg(v)/(n−1)
CLC(v)  = 2·e(v)/(k(v)(k(v)−1))
ISC(v)  = |N(v) ∩ Dδ| · deg(v)              Dδ = nós de grau mínimo (folhas)
ICDC(v) = (ISC(v)/n) · Σ_{u≠v} √CLC(u)/d(v,u)        (eq. 7)
```

**Baseline forte:** Betweenness (Brandes, O(n·m)) — a métrica clássica de ponte.
**Piso:** remoção aleatória (média de 50 ordens).

**Contenção:** para cada métrica, demite os top-k (k=0…8) e mede:
- **Fragmentação:** maior componente conexo (LCC) da rede residual — determinístico.
- **Alastramento residual:** alcance médio (SIR, β=γ=0,15) de uma fraude com
  origem aleatória entre os sobreviventes.

**A rede da empresa** (`CompanyNetwork`) é desenhada para **separar grau de
articulação**: workers em panelinhas densas (grau alto, criticidade baixa) e
brokers de grau modesto que são as únicas pontes entre departamentos (cada um
com um estagiário-folha que ativa o ISC). Por isso DC mira os populares e
"erra", enquanto ISC/Betweenness/ICDC miram os articuladores e "acertam".

**Limitação honesta:** o ICDC só pontua nós adjacentes a folhas (o ISC exige
vizinho de grau mínimo). Um articulador **sem folha por perto** teria ISC=0 e
cairia num ponto cego que o Betweenness ainda cobre. Nesta rede o caso **não se
realiza** — todo articulador tem um estagiário pendurado, então o ICDC ranqueia
os sete no topo (incluindo o Diretor, nó 2, em 4º). É uma fronteira conhecida da
métrica para grafos onde um articulador não tem vizinho de grau mínimo.

---

## Referência

M. Chiranjeevi, V. S. Dhuli, M. K. Enduri, and L. R. Cenkeramaddi, "ICDC:
Ranking Influential Nodes in Complex Networks Based on Isolating and Clustering
Coefficient Centrality Measures," _IEEE Access_, vol. 11, pp. 126195–126208,
2023, doi: 10.1109/ACCESS.2023.3328345.

---

## Autores

Riron de Mesquita Gondim Pereira · David Alencar Alexandria Dantas
Orientador: Pedro Gabriel Caliope Dantas Pinheiro

## Licença

MIT — veja [`LICENSE`](LICENSE).
