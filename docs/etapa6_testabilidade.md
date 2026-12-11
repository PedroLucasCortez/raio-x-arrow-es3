# Etapa 6 — Análise de Testabilidade e Proposta de Refatoração

**Projeto:** `arrow-py/arrow` (Tag `1.4.0`, commit `2c1f5185ad66bf3b1cf8c0812f4b4fe65ac46656`)  
**Referencial Teórico:** VALENTE, Marco Tulio. *Engenharia de Software Moderna*, Cap. 8.5 (Testabilidade e *Design for Testability*).

---

## 1. Metodologia e Seleção do Alvo

A partir do ranking de Complexidade Ciclomática da Etapa 4 e dos achados de dependência de relógio/dublês da Etapa 5, foi executado o script `scripts/etapa6_inspecao.py` para inspecionar os três métodos mais complexos da biblioteca quanto à presença de dependências implícitas (relógio do sistema e busca global de serviços).

**Comando executado:**
```powershell
..\arrow\.venv\Scripts\python.exe scripts\etapa6_inspecao.py
```

**Evidência gerada:** `reports/etapa6_inspecao.txt`.

### Comparativo dos 3 candidatos

| Candidato | Localização | LOC (Código) | CC (McCabe) | Comandos `if` | Dependências Implícitas | Avaliação de Testabilidade |
| :--- | :--- | :---: | :---: | :---: | :--- | :--- |
| `DateTimeFormatter._format_token` | `formatter.py:43–140` | 98 (98) | 43 | 35 | *(nenhuma)* | Função pura; problema é legibilidade (cadeia `if/elif`), não isolamento de teste. |
| `ArrowFactory.get` | `factory.py:85–297` | 213 (111) | 28 | 23 | `self.type.now`, `utcnow`, `DateTimeParser` | Baixa testabilidade na sobrecarga dinâmica (`*args`), mas complexidade menor. |
| **`Arrow.humanize`** *(alvo)* | **`arrow.py:1133–1342`** | **210 (190)** | **40** | **35** | **`dt_datetime.now`, `locales.get_locale`** | **Pior combinação:** alta CC + acoplamento a relógio + service locator global + 4 responsabilidades misturadas. |

---

## 2. Diagnóstico de Testabilidade em `Arrow.humanize` (Cap. 8.5)

A leitura das linhas `1133–1342` de `arrow/arrow.py` evidencia quatro barreiras concretas de **controlabilidade** e **observabilidade**:

1. **Dependência direta do relógio do sistema (baixa controlabilidade):** nas linhas `1164–1166`, quando `other is None`, o método chama `dt_datetime.now(timezone.utc)` diretamente. Não é possível testar `arw.humanize()` no comportamento padrão de forma determinística sem recorrer a *monkeypatching* de `datetime` ou margens de tolerância temporais.
2. **Busca global de `Locale` via *Service Locator* (baixo isolamento):** a linha `1162` aceita apenas `locale: str` e resolve a instância via `locales.get_locale(locale)`. Como consequência direta observada na Etapa 5 (`tests/test_arrow.py:2307`, `test_untranslated_granularity`), para cobrir o bloco `except KeyError` (linhas `1338–1342`), o teste oficial precisou usar `mocker.patch.dict` e `del` sobre o dicionário global `EnglishLocale.timeframes` em vez de simplesmente injetar um *Stub* de `Locale`.
3. **Acoplamento entre regra de cálculo e formatação textual (baixa observabilidade):** o método mistura quatro responsabilidades distintas no mesmo corpo: (a) normalizar `other`, (b) selecionar o *timeframe* e calcular o valor numérico em três modos (`"auto"`, `str` e `list`), (c) aplicar singular/plural e (d) traduzir o resultado via `locale.describe` / `describe_multi`. Isso impede testar as regras de cálculo separadamente das strings de idioma e explica o *Eager Test* `test_granularity` (95 LOC e 59 `assert`s, identificado na Etapa 5).
4. **Duplicação de tabela de conversão em `if/elif`:** nas linhas `1271–1284` (modo `granularity: str`), o método repete 7 ramos `elif` dividindo manualmente por `_SECS_PER_MINUTE`, `_SECS_PER_HOUR`, etc., embora a própria classe já possua o mapa `self._SECS_MAP` utilizado logo abaixo no modo lista (linha `1306`).

---

## 3. Proposta de Refatoração (Antes vs. Depois)

A refatoração proposta aplica três técnicas do Capítulo 8.5 preservando **100% de compatibilidade retroativa** com a assinatura pública do `arrow` v1.4.0:
* **Injeção de Dependência opcional:** permitir `clock` (padrão `lambda: dt_datetime.now(timezone.utc)`) para tornar o caso `other=None` determinístico, e aceitar `locale: Union[str, locales.Locale]` para permitir injeção direta de *Stubs* sem mutar estado global.
* **Extração de funções puras (separação cálculo vs. apresentação):** quebrar os três modos (`auto`, `str`, `list`) em métodos auxiliares coesos que retornam tuplas numéricas `(unidade, valor)` facilmente observáveis.
* **Substituição de `if/elif` repetitivo por tabela (`self._SECS_MAP`):** eliminar os 7 ramos redundantes no modo *string*.

### Antes (trechos críticos de `arrow/arrow.py`, linhas 1133–1342)

```python
def humanize(
    self,
    other: Union["Arrow", dt_datetime, None] = None,
    locale: str = DEFAULT_LOCALE,
    only_distance: bool = False,
    granularity: Union[_GRANULARITY, List[_GRANULARITY]] = "auto",
) -> str:
    locale_name = locale
    locale = locales.get_locale(locale)  # (1) Busca global obrigatória

    if other is None:
        utc = dt_datetime.now(timezone.utc).replace(tzinfo=timezone.utc)  # (2) Relógio hardcoded
        dt = utc.astimezone(self._datetime.tzinfo)
    elif isinstance(other, Arrow):
        dt = other._datetime
    elif isinstance(other, dt_datetime):
        dt = other.replace(tzinfo=self._datetime.tzinfo) if other.tzinfo is None else other.astimezone(self._datetime.tzinfo)
    else:
        raise TypeError(...)

    # ... 150+ linhas misturando cálculo de auto / str / list com chamadas a locale.describe(...)
    # Exemplo de duplicação no modo str (linhas 1271-1284):
    elif granularity == "minute":
        delta = sign * delta_second / self._SECS_PER_MINUTE
    elif granularity == "hour":
        delta = sign * delta_second / self._SECS_PER_HOUR
    # ... (repetido para day, week, month, quarter, year)
```

### Depois (refatoração orientada à testabilidade)

```python
def _resolve_reference_dt(
    self,
    other: Union["Arrow", dt_datetime, None],
    clock: Callable[[], dt_datetime] = lambda: dt_datetime.now(timezone.utc),
) -> dt_datetime:
    """Resolve a data de referência com relógio injetável para testes determinísticos."""
    if other is None:
        return clock().replace(tzinfo=timezone.utc).astimezone(self._datetime.tzinfo)
    if isinstance(other, Arrow):
        return other._datetime
    if isinstance(other, dt_datetime):
        if other.tzinfo is None:
            return other.replace(tzinfo=self._datetime.tzinfo)
        return other.astimezone(self._datetime.tzinfo)
    raise TypeError(
        f"Invalid 'other' argument of type {type(other).__name__!r}. "
        "Argument must be of type None, Arrow, or datetime."
    )


def _compute_single_timeframe(
    self, granularity: str, delta_second: int, sign: int
) -> Tuple[TimeFrameLiteral, Optional[float]]:
    """Calcula (unidade, valor) para granularidade única usando self._SECS_MAP."""
    if granularity not in self._SECS_MAP:
        raise ValueError(
            "Invalid level of granularity. "
            "Please select between 'second', 'minute', 'hour', 'day', 'week', 'month', 'quarter' or 'year'."
        )
    if granularity == "second" and delta_second < 2:
        return "now", None

    delta = sign * delta_second / self._SECS_MAP[granularity]
    unit = granularity if trunc(abs(delta)) == 1 else f"{granularity}s"
    return cast(TimeFrameLiteral, unit), delta


def _compute_multi_timeframes(
    self, granularity: List[_GRANULARITY], delta_second: int, sign: int
) -> List[Tuple[TimeFrameLiteral, float]]:
    """Decompõe delta_second em múltiplas unidades ordenadas."""
    if not granularity:
        raise ValueError(
            "Empty granularity list provided. "
            "Please select one or more from 'second', 'minute', 'hour', 'day', 'week', 'month', 'quarter', 'year'."
        )
    frames: Tuple[TimeFrameLiteral, ...] = (
        "year", "quarter", "month", "week", "day", "hour", "minute", "second",
    )
    remaining = float(delta_second)
    timeframes: List[Tuple[TimeFrameLiteral, float]] = []
    for frame in frames:
        if frame in granularity:
            value = sign * remaining / self._SECS_MAP[frame]
            remaining %= self._SECS_MAP[frame]
            unit = frame if trunc(abs(value)) == 1 else f"{frame}s"
            timeframes.append((cast(TimeFrameLiteral, unit), value))

    if len(timeframes) < len(granularity):
        raise ValueError(
            "Invalid level of granularity. "
            "Please select between 'second', 'minute', 'hour', 'day', 'week', 'month', 'quarter' or 'year'."
        )
    return timeframes


def humanize(
    self,
    other: Union["Arrow", dt_datetime, None] = None,
    locale: Union[str, locales.Locale] = DEFAULT_LOCALE,
    only_distance: bool = False,
    granularity: Union[_GRANULARITY, List[_GRANULARITY]] = "auto",
    _clock: Callable[[], dt_datetime] = lambda: dt_datetime.now(timezone.utc),
) -> str:
    """Orquestrador fino: resolve dependências, calcula unidades e delega tradução."""
    locale_name = locale if isinstance(locale, str) else type(locale).__name__
    locale_obj = locales.get_locale(locale) if isinstance(locale, str) else locale
    dt = self._resolve_reference_dt(other, clock=_clock)

    if isinstance(granularity, list) and len(granularity) == 1:
        granularity = granularity[0]

    _delta = int(round((self._datetime - dt).total_seconds()))
    sign = -1 if _delta < 0 else 1
    delta_second = abs(_delta)

    try:
        if granularity == "auto":
            unit, value = self._compute_auto_timeframe(dt, delta_second, sign)
            return (
                locale_obj.describe(unit, only_distance=only_distance)
                if value is None
                else locale_obj.describe(unit, value, only_distance=only_distance)
            )
        if isinstance(granularity, str):
            unit, value = self._compute_single_timeframe(granularity, delta_second, sign)
            return (
                locale_obj.describe(unit, only_distance=only_distance)
                if value is None
                else locale_obj.describe(unit, value, only_distance=only_distance)
            )
        timeframes = self._compute_multi_timeframes(granularity, delta_second, sign)
        return locale_obj.describe_multi(timeframes, only_distance=only_distance)
    except KeyError as e:
        raise ValueError(
            f"Humanization of the {e} granularity is not currently translated in the {locale_name!r} locale. "
            "Please consider making a contribution to this locale."
        )
```

---

## 4. Testes Unitários Viabilizados pela Refatoração

Com o desacoplamento do relógio e da instância de `Locale`, cenários que antes exigiam *monkeypatch* global ou testes monolíticos passam a ser unitários, curtos e 100% determinísticos:

```python
# 1. Teste determinístico do caminho padrão (other=None) sem tocar no relógio do SO
def test_humanize_default_other_usa_relogio_injetado():
    alvo = arrow.Arrow(2026, 12, 8, 10, 0, 0)
    relogio_fixo = lambda: datetime(2026, 12, 8, 12, 0, 0, tzinfo=timezone.utc)

    assert alvo.humanize(_clock=relogio_fixo) == "2 hours ago"


# 2. Substitui mocker.patch.dict + del global de test_untranslated_granularity por Stub puro
def test_humanize_granularidade_nao_traduzida_sem_patch_global():
    class LocaleIncompletoStub(arrow.locales.Locale):
        timeframes = {}  # propositalmente sem a chave "week"

    inicio = arrow.Arrow(2026, 12, 1, 0, 0, 0)
    fim = inicio.shift(weeks=1)

    with pytest.raises(ValueError, match="week"):
        inicio.humanize(fim, locale=LocaleIncompletoStub(), granularity="week")


# 3. Teste unitário puro da regra de cálculo, independente de tradução/idioma
@pytest.mark.parametrize(
    "granularity, delta_sec, sign, esperado",
    [
        ("second", 1, 1, ("now", None)),
        ("minute", 60, -1, ("minute", -1.0)),
        ("hour", 7200, 1, ("hours", 2.0)),
    ],
)
def test_compute_single_timeframe_puro(granularity, delta_sec, sign, esperado):
    arw = arrow.Arrow(2026, 12, 8, 0, 0, 0)
    assert arw._compute_single_timeframe(granularity, delta_sec, sign) == esperado
```

---

## 5. Impacto Esperado nas Métricas

| Dimensão | Antes (`v1.4.0`) | Depois (Refatoração Proposta) |
| :--- | :---: | :---: |
| **LOC executáveis de `Arrow.humanize`** | 190 | ~28 (orquestrador) + 4 helpers curtos |
| **CC de `Arrow.humanize`** | **40** | **~8** (máximo nos helpers cai de 40 para ~14 em `_compute_auto_timeframe`, e ~5 em `_compute_single_timeframe`) |
| **Controlabilidade (`other=None`)** | Acoplada a `dt_datetime.now` | Determinística via injeção de `_clock` |
| **Isolamento de `Locale` em teste de erro** | Exige `mocker.patch.dict` + `del` global | Aceita *Stub* direto por parâmetro |
| **Compatibilidade de API pública** | — | **100% preservada** (nenhum código cliente quebra) |
