# Etapa 7 — Novos Testes Unitários, Auditoria de Cobertura e Teste de Mutação

**Projeto:** `arrow-py/arrow` (Tag `1.4.0`, commit `2c1f5185ad66bf3b1cf8c0812f4b4fe65ac46656`)  
**Referencial Teórico:** VALENTE, Marco Tulio. *Engenharia de Software Moderna*, Cap. 8 (Testes de Unidade, Análise de Valor-Limite, Cobertura Estrutural e Teste de Mutação).

---

## 1. Auditoria das Lacunas da Etapa 3 (Linhas Descobertas e `# pragma: no cover`)

Antes de escrever novos testes, executou-se `scripts/etapa7_inspecao.py` (`reports/etapa7_inspecao.txt`) para investigar as únicas 2 linhas sem cobertura C0 registradas na Etapa 3 e verificar se diretivas `# pragma: no cover` ocultavam código de negócio sem testes:

* **Linhas 28–29 de `arrow/parser.py` (única lacuna C0 — 99,91%):**
  ```python
  try:
      from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
  except ImportError:                                                 # linha 28
      from backports.zoneinfo import ZoneInfo, ZoneInfoNotFoundError  # linha 29
  ```
  Trata-se exclusivamente de um *fallback* de compatibilidade para Python `< 3.9`. Como o projeto é executado em Python 3.9+ (aqui, Python 3.14), `zoneinfo` faz parte da biblioteca padrão e o bloco `except` é inatingível em condições normais. Assim, **a cobertura executável real já é de 100%**.
* **Auditoria de `# pragma: no cover` (17 ocorrências no pacote `arrow/`):**
  * **14 ocorrências** em assinaturas `@overload` de tipagem estática (`arrow/api.py`, `arrow/factory.py` e `arrow/parser.py`, com corpo `...`), que não existem em tempo de execução.
  * **2 ocorrências** em `pass` de sobrecargas em `arrow/arrow.py` (linhas 1758 e 1762).
  * **1 ocorrência** em `arrow/constants.py:15` (`except (OverflowError, ValueError, OSError)`), usada como proteção dependente de arquitetura (32/64 bits) ao calcular `MAX_TIMESTAMP`.
  * **Conclusão:** não há regras de negócio ocultadas por exclusões artificiais de cobertura.

---

## 2. Estratégia dos Novos Testes (`tests_novos/test_etapa7_novos.py`)

Como a cobertura estrutural executável já estava em 100%, o foco deixou de ser "executar linhas novas" e passou a ser **aumentar a força das asserções e cobrir valores-limite e fluxos mal verificados** descobertos nas Etapas 5 e 7.

Foram implementados **30 novos casos de teste** (todos aprovados no `pytest`) organizados em duas classes:

1. **`TestParseMultiformatReforcado` (5 testes):**
   * Corrige o defeito de mock identificado na Etapa 5 (`tests/test_parser.py:24`), usando `mocker.patch.object(..., side_effect=[ParserMatchError(...), esperado])` e verificando `call_count` e `call_args_list`.
   * Valida explicitamente o curto-circuito (`break`) ao casar o primeiro formato válido.
   * Exercita o *fallback* real sem dublês, lista de formatos vazia (`ParserError`) e propagação de exceções inesperadas.
2. **`TestUtilValoresLimite` (25 casos parametrizados — Análise de Valor-Limite / BVA):**
   * Fronteiras exatas de `next_weekday` (`0`, `6`, `-1`, `7`).
   * Fronteiras exatas e guarda de tipo booleano em `validate_ordinal` (`MIN_ORDINAL`, `MAX_ORDINAL`, `MIN_ORDINAL - 1`, `MAX_ORDINAL + 1`, `True`, `False`).
   * Fronteiras exatas de mudança de escala em `normalize_timestamp` (`MAX_TIMESTAMP`, `MAX_TIMESTAMP_MS`, `MAX_TIMESTAMP_US`).
   * Fronteiras exatas de `iso_to_gregorian` (`semana` em `1`/`53`/`0`/`54`; `dia` em `1`/`7`/`0`/`8`).
   * Cobertura individual de todos os quatro delimitadores válidos (`"()"`, `"(]"`, `"[)"`, `"[]"`) e entradas inválidas em `validate_bounds`.

**Comando de validação:**
```powershell
..\arrow\.venv\Scripts\python.exe -m pytest tests_novos\test_etapa7_novos.py -v
```
**Resultado:** `30 passed` (100% de aprovação).

---

## 3. Bônus — Teste de Mutação (Antes vs. Depois)

Para medir objetivamente a força da suíte oficial frente aos novos testes (contornando a incompatibilidade de `os.fork()` do `mutmut` no Windows), foi desenvolvido `scripts/etapa7_mutacao.py`. O script injeta **20 mutantes cirúrgicos** (operadores relacionais `ROR`, lógicos `LCR`, aritméticos `AOR`, remoção de comando `SDL`, condição booleana `BCR/CBR` e tratamento de exceção `EXR`) em `arrow/util.py` (18) e `arrow/parser.py` (2), executa o `pytest` e restaura automaticamente o código original em bloco `try/finally`.

**Comando executado:**
```powershell
..\arrow\.venv\Scripts\python.exe scripts\etapa7_mutacao.py
```

**Evidências geradas:** `reports/etapa7_mutacao_resumo.txt` e `reports/etapa7_mutacao.json` (execução total em **104,35 s**).

### Resumo comparativo

| Cenário | Mutantes Avaliados | Mutantes Mortos | Sobreviventes | *Mutation Score* |
| :--- | :---: | :---: | :---: | :---: |
| **Antes** (apenas suíte oficial `v1.4.0`) | 20 | 11 | 9 | **55,0%** |
| **Depois** (suíte oficial + 30 novos testes) | 20 | **20** | **0** | **100,0%** |
| **Ganho líquido da Etapa 7** | — | **+9 mortos** | **-9 sobreviventes** | **+45,0 p.p.** |

### Detalhamento completo por mutante

| ID | Local | Mutação Aplicada | Operador | Antes | Novos Testes | Depois |
| :-: | :--- | :--- | :-: | :-: | :-: | :-: |
| M01 | `util.py:40` | `weekday < 0` → `weekday <= 0` | ROR | MORTO | MORTO | MORTO |
| M02 | `util.py:40` | `weekday > 6` → `weekday >= 6` | ROR | MORTO | MORTO | MORTO |
| M03 | `util.py:40` | `or` → `and` em `next_weekday` | LCR | MORTO | MORTO | MORTO |
| M04 | `util.py:50` | Remove guarda `isinstance(value, bool)` em `is_timestamp` | BCR | MORTO | SOBREVIVEU | MORTO |
| M05 | `util.py:53` | `return False` → `return True` em `is_timestamp` | CBR | MORTO | SOBREVIVEU | MORTO |
| M06 | `util.py:67` | Remove guarda `bool` em `validate_ordinal` | BCR | MORTO | MORTO | MORTO |
| M07 | `util.py:69` | `MIN_ORDINAL <= value` → `MIN_ORDINAL < value` | ROR | MORTO | MORTO | MORTO |
| M08 | `util.py:69` | `value <= MAX_ORDINAL` → `value < MAX_ORDINAL` | ROR | MORTO | MORTO | MORTO |
| **M09** | **`util.py:75`** | **`timestamp > MAX_TIMESTAMP` → `>=`** | **ROR** | **SOBREVIVEU** | **MORTO** | **MORTO (+)** |
| **M10** | **`util.py:76`** | **`timestamp < MAX_TIMESTAMP_MS` → `<=`** | **ROR** | **SOBREVIVEU** | **MORTO** | **MORTO (+)** |
| M11 | `util.py:77` | `/= 1000` → `/= 100` | AOR | MORTO | SOBREVIVEU | MORTO |
| **M12** | **`util.py:78`** | **`timestamp < MAX_TIMESTAMP_US` → `<=`** | **ROR** | **SOBREVIVEU** | **MORTO** | **MORTO (+)** |
| M13 | `util.py:79` | `/= 1_000_000` → `/= 100_000` | AOR | MORTO | MORTO | MORTO |
| **M14** | **`util.py:95`** | **`1 <= iso_week` → `1 < iso_week`** | **ROR** | **SOBREVIVEU** | **MORTO** | **MORTO (+)** |
| **M15** | **`util.py:95`** | **`iso_week <= 53` → `iso_week < 53`** | **ROR** | **SOBREVIVEU** | **MORTO** | **MORTO (+)** |
| **M16** | **`util.py:98`** | **`1 <= iso_day` → `1 < iso_day`** | **ROR** | **SOBREVIVEU** | **MORTO** | **MORTO (+)** |
| **M17** | **`util.py:98`** | **`iso_day <= 7` → `iso_day < 7`** | **ROR** | **SOBREVIVEU** | **MORTO** | **MORTO (+)** |
| **M18** | **`util.py:111`** | **Remove `and bounds != "[]"` em `validate_bounds`** | **LCR** | **SOBREVIVEU** | **MORTO** | **MORTO (+)** |
| **M19** | **`parser.py:851`** | **Remove `break` no 1º formato válido (`pass`)** | **SDL** | **SOBREVIVEU** | **MORTO** | **MORTO (+)** |
| M20 | `parser.py:852` | `except ParserMatchError:` → `except Exception:` | EXR | MORTO | MORTO | MORTO |

### Principais lições do experimento

1. **Cobertura de 100% não equivale à detecção de defeitos:** tanto `arrow/util.py` quanto `arrow/parser.py::_parse_multiformat` apresentavam **100% de cobertura de linhas e branches** na Etapa 3, mas ainda assim **45% dos mutantes (9/20) sobreviveram** à suíte oficial.
2. **Prova empírica do defeito achado na Etapa 5 (`M19`):** apagar o `break` em `_parse_multiformat` não fez nenhum teste da suíte oficial falhar — confirmando que o mock sobrescrito em `tests/test_parser.py:24` mascarava o comportamento real do laço de múltiplos formatos.
3. **Eficácia da Análise de Valor-Limite (`M09–M10`, `M12`, `M14–M18`):** os outros 8 mutantes sobreviventes eram alterações de fronteira (`<` vs `<=`, `>` vs `>=`) e omissão de um dos delimitadores em `validate_bounds` (`"[]"`). Todos foram eliminados com testes curtos e determinísticos sobre os extremos exatos das faixas.

---

## 4. Avaliação de Contribuição Upstream (Pull Request para `arrow-py/arrow`)

Os achados da Etapa 5 e da Etapa 7 configuram **duas contribuições legítimas e de baixo risco** para abertura de Pull Request no repositório oficial `arrow-py/arrow`:

1. **Correção dos mocks em `tests/test_parser.py` (`test_parse_multiformat` e demais usos com kwargs inócuos em `mocker.patch`)** + teste explícito de curto-circuito (`break`) no primeiro formato casado.
2. **Reforço de testes de fronteira em `tests/test_util.py`** para `normalize_timestamp` (`MAX_TIMESTAMP`, `MAX_TIMESTAMP_MS`, `MAX_TIMESTAMP_US`), `iso_to_gregorian` (`(1, 1)` e `(53, 7)`) e `validate_bounds` (`"[]"`).

Ambas as propostas alteram apenas arquivos de teste (zero impacto em compatibilidade da API pública) e trazem ganho mensurável de qualidade comprovado pelo teste de mutação.