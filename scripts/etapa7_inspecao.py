from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
ARROW_SRC = REPO_ROOT.parent / "arrow" / "arrow"
REPORTS_DIR = REPO_ROOT / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

LINHA_SECAO = ("-     " * 17).rstrip()


def main():
    out = []
    out.append("Etapa 7 — Inspeção de lacunas de cobertura, # pragma: no cover e alvos de mutação (arrow v1.4.0)")
    out.append("")

    # 1. Linhas 1 a 45 de arrow/parser.py (onde estão as linhas 28-29 descobertas na Etapa 3)
    out.append(LINHA_SECAO)
    out.append("1. Trecho das linhas descobertas em arrow/parser.py (linhas 1 a 45)")
    out.append("")
    parser_lines = (ARROW_SRC / "parser.py").read_text(encoding="utf-8").splitlines()
    for ln in range(1, min(46, len(parser_lines) + 1)):
        marca = " <-- DESCOBERTA (Etapa 3)" if ln in (28, 29) else ""
        out.append(f"{ln:>4} | {parser_lines[ln - 1]}{marca}")

    # 2. Busca por '# pragma: no cover' em todos os módulos de produção
    out.append("")
    out.append(LINHA_SECAO)
    out.append("2. Blocos excluídos da métrica com '# pragma: no cover' em arrow/")
    out.append("")
    pragmas = []
    for py_file in sorted(ARROW_SRC.glob("*.py")):
        lines = py_file.read_text(encoding="utf-8").splitlines()
        for idx, text in enumerate(lines, 1):
            if "pragma: no cover" in text.lower():
                pragmas.append((py_file.name, idx, text.strip()))
    if pragmas:
        out.append(f"Total encontrado: {len(pragmas)} ocorrências")
        for fname, ln, txt in pragmas:
            out.append(f"  - arrow/{fname}:{ln} -> {txt}")
    else:
        out.append("Nenhuma ocorrência de '# pragma: no cover' encontrada.")

    # 3. Código de DateTimeParser._parse_multiformat (alvo do bug achado na Etapa 5)
    out.append("")
    out.append(LINHA_SECAO)
    out.append("3. Alvo de teste e mutação A — DateTimeParser._parse_multiformat (arrow/parser.py)")
    out.append("")
    for ln in range(828, min(866, len(parser_lines) + 1)):
        out.append(f"{ln:>4} | {parser_lines[ln - 1]}")

    # 4. Código completo de arrow/util.py (alvo limpo para mutação Antes vs. Depois)
    out.append("")
    out.append(LINHA_SECAO)
    out.append("4. Alvo de teste e mutação B — arrow/util.py (completo)")
    out.append("")
    util_lines = (ARROW_SRC / "util.py").read_text(encoding="utf-8").splitlines()
    for ln, text in enumerate(util_lines, 1):
        out.append(f"{ln:>4} | {text}")

    txt = "\n".join(out)
    out_path = REPORTS_DIR / "etapa7_inspecao.txt"
    out_path.write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()