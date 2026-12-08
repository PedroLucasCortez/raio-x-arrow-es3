# Etapa 4 — Métricas de Projeto (LCOM, CBO e Complexidade Ciclomática)

**Projeto:** `arrow-py/arrow` (Tag `1.4.0`, commit `2c1f5185ad66bf3b1cf8c0812f4b4fe65ac46656`)  
**Referencial Teórico:** VALENTE, Marco Tulio. *Engenharia de Software Moderna*, Cap. 5.7 (Métricas de Código-Fonte).

---

## 1. Metodologia e Reprodutibilidade

Para garantir medições auditáveis e alinhadas às definições do livro, foi desenvolvido o script `scripts/etapa4_metricas.py` usando análise estática via módulo `ast` nativo do Python sobre todos os 10 módulos de produção em `arrow/`.

**Comando executado:**
```powershell
..\arrow\.venv\Scripts\python.exe scripts\etapa4_metricas.py
```

**Evidências geradas:** `reports/etapa4_resumo.txt` e `reports/etapa4_metricas.json`.

**Escopo analisado:**
* **Total de classes:** 93 (**9 classes principais** + **84 subclasses de `Locale`**).
* **Total de funções e métodos analisados:** 158 (excluindo assinaturas `@overload` de tipagem estática, que não possuem corpo executável e inflariam artificialmente as métricas).

---

## 2. Comparação das Definições do Livro (Cap. 5.7) vs. Implementação do Script

Antes de interpretar os valores, é essencial explicitar como o script operacionaliza cada métrica do Capítulo 5.7 em uma linguagem dinamicamente tipada como Python:

| Métrica | Definição no Livro (Cap. 5.7) | Implementação no `etapa4_metricas.py` | Nuances / Limitações em Python |
| :--- | :--- | :--- | :--- |
| **LCOM** (*Lack of Cohesion of Methods*) | Mede falta de coesão observando o compartilhamento de atributos entre métodos. O livro apresenta **LCOM1** (Chidamber & Kemerer): $\max(0, \|P\| - \|Q\|)$, em que $P$ são pares de métodos sem atributos comuns e $Q$ são pares que compartilham ao menos um atributo. | Calcula **LCOM1** (fiel ao livro), complementado por **LCOM4** (componentes conexos considerando chamadas entre métodos da própria classe) e **LCOM-HS** (versão normalizada de Henderson-Sellers entre 0 e ~1). | Atributos em Python não são declarados em bloco fixo, mas acessados via `self.<attr>`/`cls.<attr>`. Métodos de fábrica (`@classmethod`) e utilitários (`@staticmethod`) não acessam `self._datetime`, elevando LCOM1/LCOM4 mesmo quando pertencem ao mesmo domínio. |
| **CBO** (*Coupling Between Objects*) | Número de outras classes às quais uma classe está acoplada (chamada de métodos, acesso a atributos, instanciação, parâmetros/retornos ou herança). | Separa explicitamente **CBOi** (classes internas do `arrow`, com herança), **CBOi\*** (internas sem herança) e **CBOe** (tipos/módulos externos, como `datetime` e `dateutil`), via nomes, atributos e *type hints* (incluindo referências em string como `"Arrow"`). | Como Python tem tipagem dinâmica, acoplamentos implícitos sem anotação de tipo (*duck typing*) não aparecem na AST. A separação entre `CBOi` e `CBOe` segue a recomendação do livro de distinguir acoplamento a bibliotecas estáveis vs. classes internas do sistema. |
| **CC** (*Complexidade Ciclomática*) | Número de caminhos linearmente independentes no grafo de fluxo de controle (McCabe): $CC = 1 + \text{decisões}$ (`if`, `for`, `while`, `except`, `case`). Também serve como limite inferior de testes para cobertura de branches. | Calcula duas variantes: **CC (Estrutural)** (apenas comandos de decisão, ternários e *comprehensions*) e **CC (McCabe completo)** (somando operadores booleanos de curto-circuito `and`/`or`, como em Radon/SonarQube). Também agrega **WMC** (soma das CCs da classe). | Contar `and`/`or` revela decisões ocultas em expressões compostas (ex.: `Arrow.is_between` passa de `3` estrutural para `7` completo; `parse_iso`, de `16` para `22`). |

---

## 3. Métricas das Classes Principais (Core)

| Classe | Módulo | LOC | Métodos | Atrib. | LCOM1 | LCOM4 | LCOM-HS | CBOi | CBOi\* | CBOe | CBOt | WMC | CC máx | CC méd |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `Arrow` | `arrow.py` | 1.822 | 68 | 15 | 618 | 8 | 0,95 | 3 | 3 | 13 | 16 | 218 | 40 | 3,21 |
| `DateTimeParser` | `parser.py` | 741 | 8 | 6 | 24 | 1 | 0,95 | 5 | 5 | 5 | 10 | 91 | 28 | 11,38 |
| `DateTimeFormatter` | `formatter.py` | 118 | 3 | 2 | 1 | 1 | 0,75 | 1 | 1 | 4 | 5 | 45 | 43 | 15,00 |
| `ArrowFactory` | `factory.py` | 318 | 4 | 1 | 0 | 1 | 0,00 | 3 | 3 | 7 | 10 | 33 | 28 | 8,25 |
| `Locale` | `locales.py` | 210 | 17 | 11 | 130 | 9 | 0,98 | 0 | 0 | 1 | 1 | 33 | 6 | 1,94 |
| `TzinfoParser` | `parser.py` | 53 | 1 | 1 | 0 | 1 | 0,00 | 1 | 1 | 7 | 8 | 8 | 8 | 8,00 |
| `_Parts` | `parser.py` | 38 | 0 | 0 | 0 | 0 | 0,00 | 0 | 0 | 1 | 1 | 0 | 0 | 0,00 |
| `ParserError` | `parser.py` | 10 | 0 | 0 | 0 | 0 | 0,00 | 0 | 0 | 0 | 0 | 0 | 0 | 0,00 |
| `ParserMatchError` | `parser.py` | 10 | 0 | 0 | 0 | 0 | 0,00 | 1 | 0 | 0 | 1 | 0 | 0 | 0,00 |

*\*Legenda: `CBOi` = classes internas do projeto (com herança); `CBOi*` = internas sem herança; `CBOe` = dependências externas; `CBOt` = total; `WMC` = soma de CC (McCabe) dos métodos da classe.*

### Detalhamento do Acoplamento (CBO)
* **`Arrow` (`CBOi = 3`, `CBOe = 13`):** acoplamento interno baixo — depende apenas de `DateTimeFormatter`, `ParserError` e `TzinfoParser`. Os 13 acoplamentos externos são bibliotecas estáveis (`datetime`, `calendar`, `time`, `math`, `re`, `sys` e `dateutil`).
* **`DateTimeParser` (`CBOi = 5`, `CBOe = 5`):** maior acoplamento interno do projeto (`Locale`, `ParserError`, `ParserMatchError`, `TzinfoParser`, `_Parts`), coerente com seu papel de coordenar o *parsing* textual de datas, idiomas e fusos horários.
* **`ArrowFactory` (`CBOi = 3`, `CBOe = 7`):** atua como *Facade/Factory* conectando `Arrow`, `DateTimeParser` e `TzinfoParser` aos tipos primitivos e de data da biblioteca padrão (`datetime`, `calendar`, `decimal.Decimal`, `time.struct_time`).
* **`Locale` (`CBOi = 0`, `CBOe = 1`):** classe base altamente desacoplada (usa apenas `math.trunc`), servindo de fundação limpa para toda a camada de internacionalização.
* **`ParserMatchError` (`CBOi = 1`, `CBOi* = 0`):** evidencia na prática a diferença entre contar ou não herança no CBO — sua única dependência é herdar de `ParserError`.

---

## 4. Hierarquia de `Locale` (`arrow/locales.py`)

Das **84 subclasses de `Locale`** presentes em `arrow/locales.py`:
* **52 subclasses (61,9%)** são puramente declarativas (`0` métodos): definem apenas tabelas de meses, dias da semana e expressões temporais herdando todo o comportamento da classe base `Locale`.
* **32 subclasses (38,1%)** sobrescrevem de 1 a 3 métodos para tratar regras gramaticais específicas de pluralização e ordinais. Os maiores valores de WMC são contidos: `HebrewLocale` (`WMC = 11`, `CC máx = 6`), `EnglishLocale` (`WMC = 8`, `CC máx = 5`), `CzechLocale` (`WMC = 8`, `CC máx = 8`) e `SlovakLocale` (`WMC = 8`, `CC máx = 8`).

Essa organização explica o alto volume de linhas em `locales.py` observado na Etapa 3 (1.172 comandos) sem que isso represente alta complexidade algorítmica.

---

## 5. Complexidade Ciclomática (Top Métodos e Distribuição)

### Distribuição geral (158 funções e métodos)

| Faixa de CC (McCabe) | Quantidade | Proporção | Interpretação |
| :--- | :---: | :---: | :--- |
| **1 – 5** (Simples) | 133 | **84,2%** | Baixo risco, fácil leitura e manutenção |
| **6 – 10** (Moderado) | 17 | **10,8%** | Complexidade controlada |
| **11 – 20** (Complexo) | 3 | **1,9%** | Exige atenção e bons testes de borda |
| **> 20** (Muito complexo) | 5 | **3,2%** | Alto risco de manutenção; candidato a refatoração |
| **Resumo estatístico** | **Média: 3,75** | **Mediana: 2** | **Máximo: 43** |

### Top 10 métodos mais complexos

| # | Módulo | Classe.Método | Linha | LOC | CC (McCabe) | CC (Estrutural) |
| :-: | :--- | :--- | :-: | :-: | :-: | :-: |
| 1 | `formatter.py` | `DateTimeFormatter._format_token` | 43 | 98 | **43** | 41 |
| 2 | `arrow.py` | `Arrow.humanize` | 1133 | 210 | **40** | 38 |
| 3 | `factory.py` | `ArrowFactory.get` | 85 | 213 | **28** | 24 |
| 4 | `parser.py` | `DateTimeParser._parse_token` | 591 | 103 | **28** | 27 |
| 5 | `parser.py` | `DateTimeParser.parse_iso` | 252 | 120 | **22** | 16 |
| 6 | `parser.py` | `DateTimeParser._build_datetime` | 696 | 133 | **20** | 17 |
| 7 | `arrow.py` | `Arrow.dehumanize` | 1344 | 138 | **17** | 17 |
| 8 | `arrow.py` | `Arrow.span` | 504 | 93 | **12** | 12 |
| 9 | `arrow.py` | `Arrow.range` | 418 | 85 | **9** | 6 |
| 10 | `arrow.py` | `Arrow.span_range` | 643 | 80 | **9** | 9 |

---

## 6. Análise Crítica e Conexão com as Próximas Etapas

1. **Coexistência de API limpa e poucos "pontos quentes":** 95,0% dos métodos do projeto têm `CC <= 10` (mediana 2), o que explica por que o código é majoritariamente legível e atinge 100% de cobertura de branches. Toda a complexidade crítica está concentrada em **5 métodos com CC > 20** (efeito Pareto).
2. **Nem toda CC alta tem a mesma natureza estrutural:** `DateTimeFormatter._format_token` (`CC = 43`) e `DateTimeParser._parse_token` (`CC = 28`) são grandes cadeias lineares de `if/elif` despachando tokens de formato (`YYYY`, `MM`, `DD`, `ZZ`, etc.) — análogos a um `switch`. Embora estruturalmente planos, poderiam ser simplificados com um dicionário de funções despachantes (*dispatch table*). Já `Arrow.humanize` (`CC = 40`, 210 LOC), `ArrowFactory.get` (`CC = 28`, 213 LOC) e `DateTimeParser.parse_iso` (`CC = 22`, 120 LOC) combinam múltiplos níveis de decisão, validações de entrada e regras de negócio no mesmo método.
3. **Por que LCOM1 engana sem o LCOM4:** em `DateTimeParser`, `LCOM1 = 24` sugeriria baixa coesão, mas `LCOM4 = 1` mostra que seus 8 métodos formam um **único componente conexo** porque delegam uns aos outros. Em `Arrow` (`LCOM1 = 618`, `LCOM4 = 8`), parte dos componentes isolados vem de métodos utilitários e construtores alternativos (`@classmethod`/`@staticmethod`) típicos de uma classe-fachada rica (`WMC = 218`, mas `CC média = 3,21`), ainda que a classe acumule responsabilidades distintas (aritmética temporal, *humanize/dehumanize*, serialização e formatação). Em `Locale` (`LCOM1 = 130`, `LCOM4 = 9`), cada método consulta um dicionário de tradução específico (`month_names`, `day_names`, `meridians`), gerando componentes disjuntos por natureza do domínio.
4. **Insumo direto para a Etapa 6 (Testabilidade):** os resultados apontam candidatos concretos para análise de testabilidade e refatoração — em especial **`Arrow.humanize`** (CC = 40, 210 LOC e dependência implícita do relógio do sistema quando `other=None`) e **`ArrowFactory.get`** (CC = 28, 213 LOC, múltiplos caminhos de sobrecarga em tempo de execução).