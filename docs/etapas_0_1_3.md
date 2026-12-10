# Etapas 0, 1 e 3 — Escolha, Build e Cobertura de Testes

**Projeto:** `arrow-py/arrow`  
**Versão / Tag Fixada:** `1.4.0`  
**Commit (SHA):** `2c1f5185ad66bf3b1cf8c0812f4b4fe65ac46656`  
**Ambiente:** Windows (`win32`), Python `3.14.0`, `pytest`, `pytest-cov 7.1.0`, `pytest-mock 3.17.0`

---

## Etapa 0 — Escolha e Justificativa do Projeto

O projeto **Arrow** foi selecionado por cumprir todos os requisitos mínimos exigidos:
* **Código aberto com licença identificada:** Apache License 2.0 (arquivo `LICENSE` na raiz do repositório oficial).
* **Suíte de testes automatizados no repositório:** diretório `tests/` estruturado em `pytest`, sem dependência de serviços externos ou banco de dados.
* **Build e execução locais validados:** instalação editável em Python puro (`pip install -e .`) e execução integral dos testes na máquina do grupo.
* **Sistema real usado por terceiros:** biblioteca consolidada no ecossistema Python para manipulação de datas, horários e fusos horários.
* **Tamanho adequado:** com 10 arquivos de produção (2.290 comandos executáveis e 692 branches) e arquitetura orientada a objetos (`Arrow`, `ArrowFactory`, `DateTimeParser`, `DateTimeFormatter`, `Locale`), o projeto oferece complexidade suficiente para as métricas do Capítulo 5 e análises do Capítulo 8, mantendo-se viável para inspeção profunda no prazo da disciplina.

---

## Etapa 1 — Build e Execução da Suíte de Testes

### Comandos executados
```powershell
git checkout 1.4.0
git rev-parse HEAD
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e . pytest pytest-cov pytest-mock pytz tzdata simplejson
.\.venv\Scripts\python.exe -m pytest --cov=arrow --cov-branch --cov-report=term-missing --cov-report=html:..\raio-x-arrow-es3\reports\htmlcov --cov-report=json:..\raio-x-arrow-es3\reports\coverage.json --junitxml=..\raio-x-arrow-es3\reports\pytest_results.xml