# Raio-X de Qualidade e Testes de Software — `arrow-py/arrow` (v1.4.0)

Estudo de caso completo de Engenharia de Software III (IFPI — Campus Picos) aplicando métricas de projeto (Cap. 5.7) e técnicas de verificação, validação e testes automatizados (Cap. 8) de Marco Tulio Valente (*Engenharia de Software Moderna*) sobre a biblioteca Python open-source [`arrow-py/arrow`](https://github.com/arrow-py/arrow).

* **Autores:** Pedro Lucas e Marcos Henrique
* **Professor:** Anthony Luz
* **Versão auditada:** Tag `1.4.0` (commit `2c1f5185ad66bf3b1cf8c0812f4b4fe65ac46656`)
* **Entregáveis finais:**
  * [Relatório Técnico Completo (PDF)](docs/relatorio_tecnico_arrow_es3.pdf)
  * [Apresentação Final — Defesa (PPTX)](slides/apresentacao_final_arrow_es3.pptx)

---

## Checklist das Etapas

- [x] **Etapa 0** — Seleção do projeto open-source e preparação do ambiente reprodutível (`.venv`, Python 3.14, `pytest 9.2`).
- [x] **Etapa 1** — Build local e execução da suíte oficial (`1.863` coletados: `1.861 passed`, `2 skipped` em `43,49 s`).
- [x] **Etapa 2** — Mapeamento e classificação da Pirâmide de Testes (`669` funções: `91,9%` Unidade, `8,1%` Integração, `0%` Sistema — refinada na Etapa 5).
- [x] **Etapa 3** — Medição de cobertura estrutural (`C0 = 99,91%`, `C1 = 100,0%`, apenas 2 linhas descobertas em `arrow/parser.py:28–29`).
- [x] **Etapa 4** — Métricas estáticas via AST (`LCOM1`, `LCOM4`, `CBO`, `WMC` e Complexidade Ciclomática sobre 93 classes e 158 métodos).
- [x] **Etapa 5** — Análise qualitativa dos testes (`FIRST`), inventário dos 14 dublês (Taxonomia de Meszaros) e descoberta de defeito real em mock oficial (`tests/test_parser.py:24`).
- [x] **Etapa 6** — Análise de testabilidade e proposta de refatoração *Antes vs. Depois* para `Arrow.humanize` (`CC 40 → ~8`).
- [x] **Etapa 7 (+ Bônus)** — Auditoria de `# pragma: no cover`, implementação de 30 novos testes unitários (BVA + correção do mock) e Teste de Mutação (**55,0% → 100,0%**, `+45 p.p.`).

---

## Principais Resultados

| Dimensão | Resultado Obtido | Evidência |
| :--- | :--- | :--- |
| **Execução da Suíte Oficial** | `1.861 passed`, `2 skipped` (`43,49 s`) | `reports/pytest_results.xml` |
| **Pirâmide de Testes (Refinada)** | `615` Unidade (91,9%) · `54` Integração (8,1%) · `0` Sistema | `reports/etapa2_resumo.txt` |
| **Cobertura Estrutural** | `C0 = 99,91%` · `C1 = 100,0%` | `reports/coverage.json` / `reports/htmlcov/` |
| **Hotspots de Complexidade (CC > 20)** | `_format_token` (43), `humanize` (40), `get` (28), `_parse_token` (28), `parse_iso` (22) | `reports/etapa4_resumo.txt` |
| **Dublês de Teste (Meszaros)** | `14 / 669` (2,1%): 10 Stubs, 3 Spies, 1 Mock, 0 Fakes + bug real em `test_parse_multiformat` | `docs/etapa5_qualitativa.md` |
| **Refatoração de Testabilidade** | `Arrow.humanize`: injeção de `_clock` e `Locale` + extração de helpers puros | `docs/etapa6_testabilidade.md` |
| **Novos Testes + Mutação (Antes → Depois)** | `30 passed` · Mutation Score: **11/20 (55,0%) → 20/20 (100,0%)** | `docs/etapa7_testes_mutacao.md` |

---

## Estrutura do Repositório

```text
raio-x-arrow-es3/
├── docs/          # Documentação detalhada por etapa e Relatório Técnico em PDF
├── reports/       # Evidências brutas (JSON, XML, TXT e cobertura HTML)
├── scripts/       # Scripts reprodutíveis (AST, qualitativa, testabilidade, mutação e slides)
├── slides/        # Apresentações (prévia, final e gráficos PNG)
└── tests_novos/   # 30 novos casos de teste unitário (Etapa 7)
```

---

## Como Reproduzir as Análises

A partir da raiz deste repositório (com o repositório `arrow` na tag `1.4.0` e seu `.venv` na pasta irmã `..\arrow`):

```powershell
# Etapa 4 — Métricas (LCOM, CBO, WMC/CC)
..\arrow\.venv\Scripts\python.exe scripts\etapa4_metricas.py

# Etapa 5 — Análise qualitativa (FIRST e Meszaros)
..\arrow\.venv\Scripts\python.exe scripts\etapa5_qualitativa.py

# Etapa 6 — Inspeção de testabilidade (Arrow.humanize)
..\arrow\.venv\Scripts\python.exe scripts\etapa6_inspecao.py

# Etapa 7 — Execução dos 30 novos testes e Teste de Mutação (Antes vs. Depois)
..\arrow\.venv\Scripts\python.exe -m pytest tests_novos\test_etapa7_novos.py -v
..\arrow\.venv\Scripts\python.exe scripts\etapa7_mutacao.py
```
