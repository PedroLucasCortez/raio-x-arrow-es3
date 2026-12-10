# Raio-X de Projeto Open Source: `arrow`

Trabalho Prático da disciplina **Engenharia de Software III**  
**Instituição:** Instituto Federal do Piauí (IFPI) – Campus Picos  
**Curso:** Tecnologia em Análise e Desenvolvimento de Sistemas (ADS)  
**Professor:** Prof. Anthony  

## Integrantes
* Pedro Lucas Pereira de Sousa Cortez (`@PedroLucasCortez`)
* [Nome Completo do Marcos] (`@[Marcosjjggi]`)

---

## 1. Projeto Analisado (Etapa 0)

| Campo | Informação |
| :--- | :--- |
| **Projeto** | Arrow (`arrow-py/arrow`) |
| **Repositório Oficial** | https://github.com/arrow-py/arrow |
| **Linguagem Principal** | Python |
| **Licença** | Apache License 2.0 (`LICENSE`) |
| **Versão Fixada (Tag)** | `1.4.0` |
| **Commit Fixado (SHA)** | `2c1f5185ad66bf3b1cf8c0812f4b4fe65ac46656` |
| **Ambiente de Referência** | Windows (`win32`), Python `3.14.0` |
| **Referencial Teórico** | VALENTE, Marco Tulio. *Engenharia de Software Moderna* (Caps. 5 e 8) |

### Sobre o projeto
O **Arrow** é uma biblioteca open source em Python, amplamente utilizada em produção por terceiros, que oferece uma interface mais expressiva e completa para criação, manipulação, formatação e conversão de datas, horários e fusos horários em relação à biblioteca padrão `datetime`.

### Definição de "tamanho adequado" e justificativa
O grupo define como **tamanho adequado** um sistema real de pequeno a médio porte (entre 2.000 e 15.000 linhas de código de produção), que combine:
1. **Complexidade analítica suficiente:** múltiplos módulos, classes orientadas a objetos com responsabilidades distintas, desvios condicionais reais e suíte de testes automatizados com dublês — possibilitando análises ricas de cobertura (C0/C1), métricas de projeto (LCOM, CBO e Complexidade Ciclomática) e testabilidade.
2. **Viabilidade para o hardware e o prazo da dupla:** build rápido em Python puro (sem infraestrutura pesada de banco de dados ou contêineres) e base de código legível o suficiente para inspeção qualitativa detalhada e defesa oral segura.

Na versão `1.4.0`, o `arrow` reúne **10 módulos de produção** (**2.290 comandos** e **692 branches**) e **7 módulos de teste** (**669 funções** que geram **1.863 casos executados** via parametrização).

---

## 2. Estrutura do Repositório

```text
raio-x-arrow-es3/
├── README.md                     # Visão geral, versão fixada e progresso
├── docs/
│   ├── etapas_0_1_3.md           # Documentação das Etapas 0, 1 e 3
│   └── etapa2_piramide.md        # Documentação da Etapa 2 (Pirâmide de Testes)
├── scripts/
│   └── etapa2_piramide.py        # Script AST + XML para classificação da pirâmide
├── reports/
│   ├── coverage.json             # Relatório JSON de cobertura C0/C1 (pytest-cov)
│   ├── pytest_results.xml        # Relatório JUnit XML de execução da suíte
│   └── etapa2_resumo.txt         # Saída reproduzível do script da Etapa 2
└── slides/
    └── previa_arrow_es3.pptx     # Apresentação da prévia (04/12/2026)