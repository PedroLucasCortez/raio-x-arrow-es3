# Etapa 2 — Pirâmide de Testes

**Projeto:** `arrow-py/arrow` (Tag `1.4.0`, commit `2c1f5185ad66bf3b1cf8c0812f4b4fe65ac46656`)  
**Referencial Teórico:** VALENTE, Marco Tulio. *Engenharia de Software Moderna*, Cap. 8.1 (Pirâmide de Testes de Mike Cohn).

---

## 1. Metodologia e Reprodutibilidade

Para classificar os testes sem contagens manuais sujeitas a erro, foi desenvolvido o script `scripts/etapa2_piramide.py`, que combina:
1. Análise estática (AST) dos arquivos `tests/test_*.py` para contar funções `def test_*`, mapear os módulos do `arrow` importados e detectar uso de dublês (`mocker`, `monkeypatch`, `unittest.mock`, `patch`).
2. Leitura do relatório `reports/pytest_results.xml` para contabilizar o número real de casos executados (considerando testes parametrizados) e o tempo de execução individual.

**Comando executado:**
```powershell
..\arrow\.venv\Scripts\python.exe scripts\etapa2_piramide.py
```

**Evidência gerada:** `reports/etapa2_resumo.txt`.

---

## 2. Levantamento por Arquivo de Teste

| Arquivo | Funções (`def`) | Aprovados | Ignorados | Tempo (s) | Usa Dublês? | Imports do `arrow` | Classificação |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| `test_api.py` | 4 | 4 | 0 | 0,12 | Sim | `arrow` | Integração |
| `test_arrow.py` | 225 | 225 | 0 | 9,62 | Sim | `arrow` | Unidade |
| `test_factory.py` | 49 | 48 | 1 | 0,85 | Não | `arrow`, `arrow.parser` | Integração |
| `test_formatter.py` | 26 | 623 | 0 | 13,54 | Não | `arrow` | Unidade |
| `test_locales.py` | 235 | 235 | 0 | 4,65 | Sim | `arrow` | Unidade |
| `test_parser.py` | 125 | 721 | 1 | 14,60 | Sim | `arrow`, `arrow.constants`, `arrow.parser` | Unidade |
| `test_util.py` | 5 | 5 | 0 | 0,10 | Não | `arrow` | Unidade |
| **TOTAL** | **669** | **1.861** | **2** | **43,49** | — | — | — |

---

## 3. Classificação na Pirâmide vs. Referência do Livro

| Camada da Pirâmide | Arquivos | Funções (`def`) | % Funções | Casos Executados* | % Execuções | Referência (Cap. 8.1) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Unidade (Base)** | `test_util`, `test_formatter`, `test_parser`, `test_locales`, `test_arrow` | 616 | **92,1%** | 1.810 | **97,2%** | 70% |
| **Integração (Meio)** | `test_api`, `test_factory` | 53 | **7,9%** | 53 | **2,8%** | 20% |
| **Sistema / E2E (Topo)** | *(nenhum)* | 0 | **0,0%** | 0 | **0,0%** | 10% |
| **TOTAL** | **7 arquivos** | **669** | **100%** | **1.863** | **100%** | **100%** |

*\*Casos executados = 1.861 aprovados + 2 ignorados (`skipped`).*

---

## 4. Discussão Crítica

1. **Ausência de Testes de Sistema (0%):** a proporção 70/20/10 do livro é uma referência genérica voltada a aplicações completas com interface de usuário. Como o `arrow` é uma biblioteca programática (sem GUI ou fluxo ponta a ponta de usuário), é tecnicamente adequado concentrar mais de 90% dos testes na camada de unidade e reservar a camada de integração à fachada pública (`test_api.py`) e à fábrica (`test_factory.py`, que integra `arrow` e `arrow.parser` sem dublês).
2. **Efeito da parametrização:** 669 funções resultam em 1.863 execuções principalmente devido à forte parametrização em `test_formatter.py` (26 funções → 623 casos) e `test_parser.py` (125 funções → 722 casos), exercitando múltiplos formatos e fusos horários de maneira concisa.
3. **Desempenho e os 5 testes mais lentos:** a soma efetiva dos testes é de apenas **43,49 s** (média de ~23 ms por caso). O teste mais lento (`test_init_pytz_timezone`) levou **1,04 s**, seguido por `test_format_relative_now` (0,54 s), `test_mixed_granularity_day` (0,45 s), `test_parse_tz_name_zzz[America/Rainy_River]` (0,44 s) e `test_mixed_granularity` (0,43 s).
4. **Refinamento planejado para a entrega final:** inspecionar os casos de `test_arrow.py` que interagem diretamente com bibliotecas externas (`pytz` e `simplejson`) para avaliar sua reclassificação fina como testes de integração.
