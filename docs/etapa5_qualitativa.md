# Etapa 5 — Análise Qualitativa dos Testes, Princípios FIRST e Dublês de Meszaros

**Projeto:** `arrow-py/arrow` (Tag `1.4.0`, commit `2c1f5185ad66bf3b1cf8c0812f4b4fe65ac46656`)  
**Referencial Teórico:** VALENTE, Marco Tulio. *Engenharia de Software Moderna*, Cap. 8.2 (Princípios FIRST) e Cap. 8.3 (Dublês de Teste — Taxonomia de Gerard Meszaros).

---

## 1. Metodologia e Reprodutibilidade

Para combinar amplitude (toda a suíte) e profundidade (leitura linha a linha), foi desenvolvido o script `scripts/etapa5_qualitativa.py`, que:
1. Varre todas as **669 funções/métodos de teste** em `tests/test_*.py` para inventariar 100% dos usos de dublês (`mocker`, `Mock`, `patch`, `patch.dict`, `patch.object`), chamadas de relógio sem isolamento, `skipif` e testes mais extensos.
2. Extrai o código-fonte real de todos os **14 testes com dublês** e de uma **amostra estratificada de 17 testes** cobrindo os 7 arquivos de teste da suíte.

**Comando executado:**
```powershell
..\arrow\.venv\Scripts\python.exe scripts\etapa5_qualitativa.py
```

**Evidências geradas:** `reports/etapa5_resumo.txt`, `reports/etapa5_amostra_codigo.txt` e `reports/etapa5_dados.json`.

---

## 2. Inventário e Classificação de Dublês (Taxonomia de Meszaros — Cap. 8.3)

Apenas **14 das 669 funções de teste (2,1%)** recorrem a dublês (`pytest-mock` / `unittest.mock`), todos concentrados em quatro arquivos (`test_api.py`, `test_arrow.py`, `test_locales.py` e `test_parser.py`). O baixo uso é um indicador positivo de arquitetura: a maior parte da biblioteca opera sobre dados em memória, sem dependência de banco de dados, rede ou disco.

### Mapeamento dos 14 testes com dublês

| ID | Arquivo e Linha | Teste | Mecanismo (`pytest-mock`) | Papel na Taxonomia de Meszaros | Objetivo Técnico |
| :-: | :--- | :--- | :--- | :--- | :--- |
| D1 | `test_api.py:5` | `TestModule.test_get` | `mocker.patch(..., return_value="result")` | **Stub** | Retorna valor fixo para testar a delegação da fachada `api.get` |
| D2 | `test_api.py:10` | `TestModule.test_utcnow` | `mocker.patch(..., return_value="utcnow")` | **Stub** | Isola `api.utcnow` da fábrica real `_factory` |
| D3 | `test_api.py:15` | `TestModule.test_now` | `mocker.patch(..., tz="tz", return_value="now")` | **Stub** | Isola `api.now("tz")` com retorno fixo *(obs.: kwarg `tz="tz"` é inócuo)* |
| D4 | `test_arrow.py:2307` | `TestArrowHumanize.test_untranslated_granularity` | `mocker.patch.dict(...)` + `del` | **Stub de estado** | Remove temporariamente `"week"` de `EnglishLocale.timeframes` para forçar `ValueError` |
| D5 | `test_locales.py:52` | `TestModule.test_get_locale` | `mocker.Mock()` + `mocker.patch.dict(_locale_map)` | **Stub + Dummy** | Injeta classe stub no mapa de locales retornando objeto opaco (`mock_locale`) |
| D6 | `test_locales.py:73` | `TestModule.test_get_locale_by_class_name` | `mocker.Mock()` + `mocker.patch.object` + `assert_called_once_with()` | **Mock + Stub** | Verifica interação comportamental (instanciação única da classe resolvida via `globals`) |
| D7 | `test_parser.py:24` | `TestDateTimeParser.test_parse_multiformat` | `mocker.patch` (`side_effect` / `return_value`) + `mocker.Mock()` | **Stub + Dummy** | Simula falha/sucesso em `DateTimeParser.parse` *(apresenta defeito no 2º patch; ver Seção 5)* |
| D8 | `test_parser.py:46` | `TestDateTimeParser.test_parse_multiformat_all_fail` | `mocker.patch(..., side_effect=ParserError)` | **Stub** | Força exceção `ParserError` para validar esgotamento de formatos |
| D9 | `test_parser.py:64` | `TestDateTimeParser.test_parse_multiformat_unself_expected_fail` | `mocker.patch(..., side_effect=UnselfExpectedError)` | **Stub** | Garante que exceções inesperadas não são engolidas pelo loop |
| D10 | `test_parser.py:90` | `TestDateTimeParser.test_parser_no_caching` | `mocker.patch` + `assert call_count == 100` | **Spy** | Registra contagem de chamadas em `_generate_pattern_re` com `cache_size=0` |
| D11 | `test_parser.py:99` | `TestDateTimeParser.test_parser_1_line_caching` | `mocker.patch` + `call_count` + `call_args_list` | **Spy** | Inspeciona chamadas e argumentos após execução para provar política LRU de 1 slot |
| D12 | `test_parser.py:118` | `TestDateTimeParser.test_parser_multiple_line_caching` | `mocker.patch` + `call_count` + `call_args_list` | **Spy** | Prova que `fmt_a` e `fmt_b` permanecem em cache com `cache_size=2` (2 chamadas em 400 execuções) |
| D13 | `test_parser.py:170` | `TestDateTimeParserParse.test_parse_list` | `mocker.patch(..., return_value="result")` | **Stub** | Confirma redirecionamento de `parse()` com lista de formatos para `_parse_multiformat` |
| D14 | `test_parser.py:181` | `TestDateTimeParserParse.test_parse_unrecognized_token` | `mocker.patch.dict(...)` + `del` | **Stub de estado** | Remove `"YYYY"` do mapa de regex temporariamente para forçar `ParserError` |

### Síntese por categoria de Meszaros

| Categoria | Presença no `arrow` | Evidência Direta |
| :--- | :---: | :--- |
| **Stub** | **Dominante** (10 testes) | `D1–D5`, `D7–D9`, `D13–D14` (controle de entradas indiretas, retornos fixos, exceções via `side_effect` e mutação isolada de dicionários via `patch.dict`). |
| **Spy** | **Presente** (3 testes) | `D10–D12` (inspeção pós-execução de `call_count` e `call_args_list` para validar comportamento do cache `@lru_cache`). |
| **Mock** | **Pontual** (1 teste) | `D6` (`mock_locale_cls.assert_called_once_with()`, verificação explícita de protocolo de chamada). |
| **Dummy** | **Auxiliar** | Objetos opacos `mock_locale`, `mock_datetime` (`D5–D7`) e classes vazias locais como `MockCustomArrowClass` (`A2`) e `InvalidTimestamp` (`A17`). |
| **Fake** | **Ausente (0)** | Não há implementações simplificadas em memória (ex.: BD/FS falso), pois o `arrow` não realiza I/O externo. |

> **Observação técnica sobre D10–D12:** embora o mecanismo usado seja `mocker.patch` (que substitui a função real, sem executá-la como faria `mocker.spy`), seu papel conceitual no teste é de **Spy** na taxonomia de Meszaros, pois o método real não importa para testar o cache — o objetivo é exclusivamente gravar as saídas indiretas (`call_count` e `call_args_list`) e validá-las após a execução.

---

## 3. Leitura Qualitativa da Amostra (17 Testes)

Foram inspecionados qualitativamente **17 testes** distribuídos pelos 7 arquivos da suíte, avaliando clareza, foco, força das asserções e aderência aos princípios **FIRST**:

| ID | Arquivo:Linha | Teste | LOC | Verificações | Avaliação Qualitativa e Aderência ao FIRST |
| :-: | :--- | :--- | :-: | :-: | :--- |
| A1 | `test_api.py:5` | `test_get` | 4 | 1 `assert` | Muito limpo e rápido (**F, I, S**); usa Stub simples. Poderia usar Mock/Spy para confirmar repasse de `*args/**kwargs`. |
| A2 | `test_api.py:20` | `test_factory` | 8 | 2 `assert` | Usa classe *Dummy* (`MockCustomArrowClass`) para validar fábrica customizada. Chama `utcnow()` real, mas sem depender do valor do horário (**R** preservado). |
| A3 | `test_factory.py:140` | `test_kwarg_tzinfo_string` | 11 | 1 helper + 1 `raises` | Usa `assert_datetime_equality` (`utils.py`) e valida caminho feliz + erro. Depende de `datetime.now()` em tempo real (pequeno risco ao **R** sob lentidão extrema/DST). |
| A4 | `test_factory.py:69` | `test_one_arg_expanded_timestamp` | 11 | 2 `assert` | Excelente exemplo de **T (*Timely*)**: comentário explícito `# Regression test for issue #796`, entradas fixas e determinísticas (**F, I, R, S**). |
| A5 | `test_arrow.py:2307` | `test_untranslated_granularity` | 9 | 1 `raises` | Bom isolamento (**I**): `mocker.patch.dict` restaura `EnglishLocale.timeframes` automaticamente após o `del`. Chama `utcnow()`, mas usa deslocamento relativo (`shift(weeks=1)`). |
| A6 | `test_arrow.py:65` | `test_init_pytz_timezone` | 9 | 1 `assert` + 1 helper | Integra `pytz` com `ZoneInfo`. Acessa atributo interno `result._datetime` (acoplamento à implementação) e muta `self.expected`. Foi o teste mais lento da suíte (1,04 s). |
| A7 | `test_arrow.py:195` | `test_fromordinal` | 16 | 1 `assert` + 3 `raises` | Boa cobertura de erros de tipo e faixa (`TypeError`/`ValueError`), mas usa `Arrow.utcnow().toordinal()` em vez de uma data fixa (**R** evitável). |
| A8 | `test_arrow.py:2245` | `test_years` | 14 | 5 `assert` | Conciso, legível e determinístico graças às fixtures fixas (`self.now` e `self.datetime` vindas de `conftest.py`). Testa passado, futuro e `only_distance=True`. |
| A9 | `test_parser.py:64` | `test_parse_multiformat_unself_expected_fail` | 13 | 1 `raises` | Testa propagação correta de exceções inesperadas; porém herda o smell de kwargs inócuos (`string="str", fmt="fmt_a"`) no `mocker.patch`. |
| A10 | `test_parser.py:325` | `test_parse_tz_name_zzz` | 17 | 1 `assert` + 3 `raises` | Parametrizado sobre todos os fusos (`make_full_tz_list()`). **Smell de desempenho/estrutura:** os 3 `pytest.raises` com strings fixas rodam repetidamente em cada fuso do loop. |
| A11 | `test_parser.py:1161` | `test_parse_iso_normalize_whitespace` | 14 | 2 `assert` + 2 `raises` | Excelente legibilidade: contrasta diretamente o mesmo texto com `normalize_whitespace=True` (aceito) e padrão `False` (exceção). **F, I, R, S** exemplares. |
| A12 | `test_formatter.py:129` | `test_timezone_formatter` | 10 | 1 `assert` | Destaque positivo em **R (*Repeatable*)**: fixa `datetime(1986, 2, 14)` com comentário explicando que usar `"now"` quebraria em transições de horário de verão (DST). |
| A13 | `test_formatter.py:93` | `test_sub_second` | 16 | 12 `assert` | Determinístico e claro, mas concentra 12 asserções repetitivas em um único método; ficaria mais granular e legível com `@pytest.mark.parametrize`. |
| A14 | `test_locales.py:73` | `test_get_locale_by_class_name` | 15 | 2 `assert/mock` + 1 `raises` | Único **Mock** estrito da suíte (`assert_called_once_with()`). Testa tanto erro de classe inexistente quanto instanciação única após patch de `globals`. |
| A15 | `test_locales.py:247` | `test_singles_timeframe` | 14 | 4 `assert` | Teste unitário puro de regra gramatical (russo singular +1/-1). Rápido, isolado e autossuficiente (**F, I, R, S**). |
| A16 | `test_util.py:116` | `test_normalize_timestamp` | 11 | 3 `assert` + 1 `raises` | Cobre segundos, milissegundos, microssegundos e estouro de faixa (`3e17` → `ValueError`). Entradas fixas, claro e coeso. |
| A17 | `test_util.py:39` | `test_is_timestamp` | 19 | 8 `assert` | Cobre positivos (`int`, `float`, `str`) e negativos (`bool`, objeto *Dummy* `InvalidTimestamp`, string ISO). Usa `time.time()` sem necessidade real (uma constante fixa seria mais determinística). |

---

## 4. Avaliação Consolidada nos Princípios FIRST (Cap. 8.2)

* **F — *Fast* (Rápidos):** **Alto atendimento.** A execução efetiva dos 1.863 casos soma **43,49 s** (~23 ms por caso), sem chamadas de rede ou disco. Ponto de melhoria concreto: em `test_parse_tz_name_zzz` (`A10`), extrair os 3 `pytest.raises` constantes para fora do `@pytest.mark.parametrize` eliminaria centenas de validações duplicadas.
* **I — *Independent / Isolated* (Independentes):** **Bom atendimento, com smells leves.** O uso de `mocker.patch.dict` (`D4`, `D14`) garante rollback automático de dicionários globais. Entretanto, vários testes gravam estado em atributos da instância da classe de teste (`self.expected` em `A3`, `A6`, `A10`, ou reatribuição de `self.parser` em `D10–D12`) em vez de variáveis locais, criando acoplamento desnecessário entre métodos caso a fixture de classe fosse reutilizada.
* **R — *Repeatable* (Repetíveis):** **Bom atendimento, com 37 pontos de atenção.** A suíte demonstra consciência sobre determinismo — como o uso de fixtures fixas (`time_2013_01_01`, `time_1975_12_25` em `conftest.py`) e o comentário sobre DST em `test_timezone_formatter` (`A12`). Ainda assim, **37 testes** invocam `now()`, `utcnow()` ou `time.time()` sem congelamento de relógio (`A3`, `A7`, `A17`). Nos testes de `test_factory.py` (como `A3`), o projeto mitiga isso comparando timestamps com margem de tolerância (`assert_datetime_equality`), o que funciona quase sempre, mas é menos robusto que injeção de relógio. Adicionalmente, dois testes possuem `pytest.mark.skipif` dependentes de plataforma/base `tzdata` (`test_shift_kiritimati` e `test_parse_negative_timestamp`).
* **S — *Self-Validating* (Autoverificáveis):** **Pleno atendimento.** Embora a análise estática inicial tenha apontado **15 testes sem `assert` ou `pytest.raises` diretos**, a inspeção de `tests/utils.py` e de `A3`/`A6` confirmou que todos eles realizam verificações automáticas por meio dos helpers `assert_datetime_equality` e `assert_timezone_equivalence`. Nenhum teste exige conferência manual.
* **T — *Timely* (Oportunos e Legíveis):** **Bom atendimento, com casos pontuais de *Eager Test*.** A suíte tem forte cultura de testes de regressão vinculados a *issues* (ex.: `#796` em `A4`) e boa organização por classe/funcionalidade. Como ponto fraco de manutenção, há testes excessivamente longos que acumulam dezenas de cenários no mesmo método (*Eager Test* / *Assertion Roulette*), como `TestArrowHumanize.test_granularity` (**95 LOC e 59 `assert`s**) e `TestCzechLocale.test_format_timeframe` (**66 LOC e 50 `assert`s**).

---

## 5. Achado Crítico de Qualidade: Defeito Latente no Uso de `mocker.patch`

A inspeção linha a linha dos 14 testes com dublês revelou um **defeito real na própria suíte oficial do `arrow` v1.4.0**, presente em `tests/test_parser.py:24` (`TestDateTimeParser.test_parse_multiformat`, `[D7]`):

```python
# Trecho real de tests/test_parser.py (linhas 24-44)
def test_parse_multiformat(self, mocker):
    mocker.patch(
        "arrow.parser.DateTimeParser.parse",
        string="str",
        fmt="fmt_a",
        side_effect=parser.ParserError,
    )
    with pytest.raises(parser.ParserError):
        self.parser._parse_multiformat("str", ["fmt_a"])

    mock_datetime = mocker.Mock()
    mocker.patch(
        "arrow.parser.DateTimeParser.parse",
        string="str",
        fmt="fmt_b",
        return_value=mock_datetime,
    )
    result = self.parser._parse_multiformat("str", ["fmt_a", "fmt_b"])
    assert result == mock_datetime
```

**Diagnóstico:** em `unittest.mock.patch` (usado por `pytest-mock`), parâmetros nomeados arbitrários como `string="str"` e `fmt="fmt_b"` **não filtram argumentos de chamada** — apenas criam atributos `.string` e `.fmt` no objeto mock. Consequentemente:
1. O segundo `mocker.patch` **sobrescreve completamente** o primeiro na mesma função `DateTimeParser.parse`.
2. Quando `_parse_multiformat("str", ["fmt_a", "fmt_b"])` executa, já na **primeira iteração (`fmt_a`)** o mock devolve `mock_datetime` sem nunca lançar `ParserError`.
3. O teste passa, mas **nunca verifica o fallback real** de um formato inválido para o segundo formato da lista (o mesmo padrão de kwargs inócuos aparece também em `D3`, `D8`, `D9`, `D10` e `D13`).

Esse achado ilustra na prática uma lição central do Capítulo 8: **100% de cobertura de linhas e branches não impede testes com mocks mal configurados de gerar falsos positivos** — e fornece um candidato direto para correção na **Etapa 7** (e eventual Pull Request no repositório oficial).

---

## 6. Refinamento Fino da Etapa 2 (`test_arrow.py` + bibliotecas externas)

Conforme planejado na prévia, foi realizada a inspeção específica de `test_arrow.py` para identificar testes integrados a `pytz` e `simplejson`:
* **`pytz`:** encontrado exatamente **1 teste** (`TestTestArrowInit.test_init_pytz_timezone`, linha 65, `[A6]`), que constrói um `Arrow` com fuso `pytz.timezone("Europe/Paris")` e valida equivalência com `ZoneInfo` — sendo também o teste mais lento da suíte (1,04 s).
* **`simplejson`:** não foram encontradas referências diretas em `test_arrow.py` (o método `for_json()` é testado de forma unitária sem invocar o serializador externo diretamente).

Reclassificando esse caso de Unidade para Integração, a pirâmide refinada fica em **615 funções de Unidade (91,9%)**, **54 de Integração (8,1%)** e **0 de Sistema (0,0%)**, preservando integralmente a conclusão estrutural apresentada na Etapa 2.