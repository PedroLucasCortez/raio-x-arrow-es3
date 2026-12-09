import ast
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
ARROW_SRC = REPO_ROOT.parent / "arrow" / "arrow"
REPORTS_DIR = REPO_ROOT / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

LINHA_SECAO = ("-     " * 17).rstrip()
LINHA_TABELA = ("-  " * 34).rstrip()

CANDIDATOS = [
    ("arrow.py", "Arrow", "humanize"),
    ("factory.py", "ArrowFactory", "get"),
    ("formatter.py", "DateTimeFormatter", "_format_token"),
]


def is_overload(node: ast.AST) -> bool:
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return False
    for dec in node.decorator_list:
        if isinstance(dec, ast.Name) and dec.id == "overload":
            return True
        if isinstance(dec, ast.Attribute) and dec.attr == "overload":
            return True
    return False


def get_full_name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = get_full_name(node.value)
        return f"{base}.{node.attr}" if base else node.attr
    return ""


def find_method(tree: ast.Module, cls_name: str, method_name: str) -> ast.FunctionDef | None:
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == cls_name:
            for item in node.body:
                if (
                    isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and item.name == method_name
                    and not is_overload(item)
                ):
                    return item
    return None


def inspect_method(node: ast.FunctionDef, lines: list[str]) -> dict:
    start = node.lineno
    end = node.end_lineno or node.lineno
    total_loc = end - start + 1

    # Contar linhas da docstring (se existir)
    doc_lines = 0
    if (
        node.body
        and isinstance(node.body[0], ast.Expr)
        and isinstance(node.body[0].value, ast.Constant)
        and isinstance(node.body[0].value.value, str)
    ):
        d = node.body[0]
        doc_lines = (d.end_lineno or d.lineno) - d.lineno + 1

    calls = set()
    clock_deps = set()
    global_deps = set()
    raises = set()
    if_count = 0
    loop_count = 0

    for sub in ast.walk(node):
        if isinstance(sub, ast.If):
            if_count += 1
        elif isinstance(sub, (ast.For, ast.While)):
            loop_count += 1
        elif isinstance(sub, ast.Raise) and sub.exc is not None:
            if isinstance(sub.exc, ast.Call):
                raises.add(get_full_name(sub.exc.func))
            else:
                raises.add(get_full_name(sub.exc))
        elif isinstance(sub, ast.Call):
            name = get_full_name(sub.func)
            if name:
                calls.add(name)
                tail = name.split(".")[-1]
                if tail in ("now", "utcnow", "time", "today"):
                    clock_deps.add(name)
                if tail in ("get_locale", "get_locale_by_class_name", "DateTimeParser", "TzinfoParser"):
                    global_deps.add(name)

    numbered = "\n".join(f"{ln:>4} | {lines[ln - 1]}" for ln in range(start, end + 1))

    return {
        "lineno": start,
        "end_lineno": end,
        "loc": total_loc,
        "code_loc": total_loc - doc_lines,
        "doc_loc": doc_lines,
        "params": [a.arg for a in node.args.args if a.arg != "self"],
        "if_count": if_count,
        "loop_count": loop_count,
        "clock_deps": sorted(clock_deps),
        "global_deps": sorted(global_deps),
        "raises": sorted(r for r in raises if r),
        "numbered_source": numbered,
    }


def main():
    out = []
    out.append("Etapa 6 — Inspeção de testabilidade dos candidatos à refatoração (arrow v1.4.0)")
    out.append("")
    out.append(LINHA_SECAO)
    out.append("1. Comparativo dos 3 candidatos de maior complexidade (Etapa 4)")
    out.append("")
    out.append(f"{'Alvo':<36} {'Linhas':<12} {'LOC':>4} {'Cód':>4} {'Ifs':>4} {'Relógio / Globais'}")
    out.append(LINHA_TABELA)

    humanize_source = ""

    for fname, cls_name, method_name in CANDIDATOS:
        src = (ARROW_SRC / fname).read_text(encoding="utf-8")
        lines = src.splitlines()
        tree = ast.parse(src, filename=fname)
        node = find_method(tree, cls_name, method_name)
        if not node:
            continue

        info = inspect_method(node, lines)
        deps = info["clock_deps"] + info["global_deps"]
        span = f"L{info['lineno']}-{info['end_lineno']}"
        out.append(
            f"{cls_name + '.' + method_name:<36} {span:<12} {info['loc']:>4} "
            f"{info['code_loc']:>4} {info['if_count']:>4} {', '.join(deps) or '(nenhum)'}"
        )
        out.append(f"    Parâmetros : {', '.join(info['params']) or '(nenhum)'}")
        out.append(f"    Exceções   : {', '.join(info['raises']) or '(nenhuma)'}")

        if cls_name == "Arrow" and method_name == "humanize":
            humanize_source = info["numbered_source"]

    out.append("")
    out.append(LINHA_SECAO)
    out.append("2. Código-fonte completo do alvo selecionado: Arrow.humanize (arrow/arrow.py)")
    out.append("")
    out.append(humanize_source)

    txt = "\n".join(out)
    out_path = REPORTS_DIR / "etapa6_inspecao.txt"
    out_path.write_text(txt, encoding="utf-8")
    print(f"Inspeção salva em: {out_path}")
    print("\n".join(out[:25]))


if __name__ == "__main__":
    main()