# CLAUDE.md — icdc-contencao

Memória de projeto para sessões futuras. Conciso e factual.

## O que é

Etapa de **aplicação** do trabalho sobre a centralidade **ICDC** (Chiranjeevi
et al., _IEEE Access_ 2023). Problema **dual** do ICDC: em vez de "quem infectar
para espalhar", responde **"quem desligar para impedir um alastramento"** —
imunização/contenção por **remoção de nós**. Cenário: uma fraude se alastra por
conluio numa empresa; **desligar = demitir = remover o nó**. Compara DC, CLC,
ISC, Betweenness (Brandes) e ICDC para decidir **quem demitir (top-k)**, medindo
**fragmentação** (maior componente conexo, LCC) e **alastramento** (SIR).

Repositório **isolado** (clonado/enxugado da Parte I/II `icdc-centrality`),
destinado a virar repo próprio publicado via **GitHub Pages**. Tudo estático.

## Pipeline (compilar / rodar / verificar)

```bash
# 1. compila o motor + a camada de contenção (Java 17)
javac -d build -encoding UTF-8 src/*.java src/model/*.java src/io/*.java src/algorithm/*.java
# 2. roda o experimento e gera contencao.html (guardar o log p/ o verify [E])
java -cp build -Dfile.encoding=UTF-8 MainContencao > /tmp/run1.log 2>&1
# 3. gera artigo/artigo.html (EN) + slides/contencao-icdc-aplicado.html (PT)
python3 artigo/gerar_artigo.py
# 4. gera artigo/artigo-ieee.pdf (IEEE 2 colunas) — precisa de reportlab
python3 artigo/gerar_pdf_ieee.py
# 5. verificação independente, seções A–K (precisa do /tmp/run1.log do passo 2)
python3 verify.py
```

`verify.py` deve ficar **100% verde** (A–K). Se falhar, conserte a **causa-raiz**
— não maquie o teste.

### Ambiente Python (Ubuntu 24.04 gerenciado, sem sudo)

Instalação em user-space (puro-python, sem libs de sistema):

```bash
python3 -m pip install --user --break-system-packages reportlab pypdf
```

- **reportlab** — gerar o PDF IEEE (passo 4).
- **pypdf** — checagem **[L]** do `verify.py` (extrai texto do PDF).
- **PyMuPDF** (opcional) — só para _renderizar_ o PDF em PNG e conferir o layout
  visual (`fitz`); não faz parte do pipeline.

**Não há** LaTeX/pandoc/chromium/weasyprint/poppler no ambiente — não tentar usá-los.

## Mapa de arquivos

**Motor (vindo da Parte I/II, adaptado):**
- `src/model/Graph.java` — grafo; estendido com `withoutNodes`,
  `largestComponentSize`, `connectedComponentCount`.
- `src/algorithm/CentralityMetrics.java` — DC, CLC, ISC; estendido com
  `allBetweenness` (Brandes).
- `src/algorithm/ICDC.java` — ICDC (eq. 7). `src/algorithm/SIRSimulation.java` —
  SIR (+ `runOnceWithTrace` p/ a animação).

**Camada de contenção (novo):**
- `src/io/CompanyNetwork.java` — **FONTE DE VERDADE** dos dados (35 nós, 54
  arestas, 7 brokers, posições, cargos). Tudo deriva daqui.
- `src/algorithm/ContainmentExperiment.java` — demite top-k, mede LCC + SIR.
- `src/io/ContainmentHtmlExporter.java` — gera `contencao.html`.
- `src/MainContencao.java` — entry point; imprime tabelas e gera `contencao.html`
  com o JSON de dados embutido.

**Gerados (não editar à mão — são sobrescritos):**
- `contencao.html` (Java) · `artigo/artigo.html` + `slides/contencao-icdc-aplicado.html`
  (gerar_artigo.py) · `artigo/artigo-ieee.pdf` (gerar_pdf_ieee.py).

**Estáticos versionados:** `slides/contencao-icdc-design.html` (deck polido,
Claude Design) · `slides/deck-stage.js`.

## Convenções

- **UTF-8 sempre** (acentos): `-encoding UTF-8` no javac, `-Dfile.encoding=UTF-8`
  no java, `# -*- coding: utf-8 -*-` nos .py.
- **Determinismo:** LCC é determinístico; o Aleatório usa **média de 50 ordens**
  (não uma amostra). SIR usa seeds fixas. Mesma entrada → mesma saída.
- **Fonte única de verdade:** dados só em `CompanyNetwork.java`. O Java embute o
  JSON em `contencao.html`; Python (`gerar_*.py`, `verify.py`) lê **desse** JSON.
  Nunca digitar números à mão nos artefatos.
- **Para mudar o artigo/PDF:** editar o **gerador** (`gerar_artigo.py` /
  `gerar_pdf_ieee.py`) e regerar — nunca o `.html`/`.pdf`.
- **Nomes de arquivo web-safe** (sem espaços/acentos) — links limpos no Pages.
- Após qualquer mudança: rodar o pipeline + `verify.py` e confirmar tudo verde.

## Números-chave (devem bater em todo lugar)

- Rede: **35** funcionários, **54** interações, **7** departamentos
  (Diretoria 3, Operações 9, Financeiro 5, Compras 5, Comercial 5, RH 4, TI 4).
- **7 brokers** (articuladores/pontes): 2, 11, 16, 21, 26, 30, 34. Espinha:
  `11—16—21—2—26—30—34` (cadeia, não anel); CEO (1) liga 2 e 34.
- **Top-3 a demitir (ICDC):** 11, 16, 21.
- Veredito **k=3 (LCC):** ICDC 35→16 (−54%), Betweenness 35→14 (−60%),
  ISC 35→14 (−60%), DC 35→28 (−20%), CLC 35→32 (−9%), Aleatório 35→27 (−23%).
- **SIR** β=γ=0,15; baseline atinge **28/35**; demitindo os 3 do ICDC a fraude
  fica contida ao departamento de origem (~3). ↓alastramento k=3: ICDC −36%.
- Top-3 por métrica: DC [4,5,6] · CLC [6,7,8] · ISC [2,11,16] ·
  Betweenness [21,16,2] · ICDC [11,16,21].
- Fórmula: `ICDC(v) = (ISC(v)/n) · Σ_{u≠v} √CLC(u)/d(v,u)` (eq. 7).
- Autores: **Riron de Mesquita Gondim Pereira** e **David Alencar Alexandria
  Dantas**. Orientador: **Pedro Gabriel Caliope Dantas Pinheiro**.
- Ref. [1] (NÃO alterar os dados): M. Chiranjeevi, V. S. Dhuli, M. K. Enduri,
  L. R. Cenkeramaddi, "ICDC: …", _IEEE Access_, vol. 11, pp. 126195–126208, 2023,
  doi: 10.1109/ACCESS.2023.3328345.

## Restrições

- **Não** rodar `git init`/`commit` neste repo (o usuário fará). Pode editar
  `.gitignore`. O `.gitignore` versiona `artigo/artigo-ieee.pdf` (entregável) mas
  ignora outros `*.pdf` (paper IEEE tem copyright), `*:Zone.Identifier`, `build/`,
  `out/`, `.claude/` e a config de IDE (`.idea/`, `*.iml`). Sobem 22 arquivos:
  `src/`, geradores, deliverables do Pages, `verify.py` e os docs.
- Antes de apagar arquivo: confirmar que é inútil e reportar o porquê.
