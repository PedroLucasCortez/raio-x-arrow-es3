import ast
import json
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
ARROW_TESTS = REPO_ROOT.parent / "arrow" / "tests"
REPORTS_DIR = REPO_ROOT / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

LINHA_SECAO = ("-     " * 17).rstrip()
LINHA_TABELA = ("-  " * 34).rstrip()

DOUBLE_KEYWORDS = {
    "mocker", "monkeypatch", "patch", "Mock", "MagicMock",
    "PropertyMock", "AsyncMock", "create_autospec", "stub",
}
EXTERNAL_LIBS = {"pytz", "simplejson", "pickle", "zoneinfo", "dateutil"}


def get_full_attr(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = get_full_attr(node.value)
        return f"{base}.{node.attr}" if base else node.attr
    if isinstance(node, ast.Call):
        return get_full_attr(node.func)
    return ""


def extract_source(node: ast.AST, lines: list[str]) -> str:
    decs = getattr(node, "decorator_list", [])
    start = min([node.lineno] + [d.lineno for d in decs])
    end = getattr(node, "end_lineno", node.lineno) or node.lineno
    return "\n".join(lines[start - 1 : end])


def analyze_test_func(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    lines: list[str],
    fname: str,
    cls_name: str | None,
    cls_decorators: list[str],
) -> dict:
    decs = [get_full_attr(d) for d in node.decorator_list]
    all_decs = cls_decorators + decs
    params = [a.arg for a in node.args.args if a.arg != "self"]

    assert_count = 0
    raises_count = 0
    warns_count = 0
    mock_asserts = []
    double_ops = set()
    double_signals = set()
    time_calls = set()
    ext_libs = set()
    has_skip = any("skip" in d for d in all_decs)
    is_parametrized = any("parametrize" in d for d in all_decs)

    for p in params:
        if p in ("mocker", "monkeypatch"):
            double_ops.add(f"fixture:{p}")

    for sub in ast.walk(node):
        if isinstance(sub, ast.Assert):
            assert_count += 1
        elif isinstance(sub, ast.Call):
            full = get_full_attr(sub.func)
            tail = full.split(".")[-1] if full else ""

            if full.endswith("pytest.raises") or tail == "raises":
                raises_count += 1
            elif full.endswith("pytest.warns") or tail == "warns":
                warns_count += 1
            elif full.endswith("pytest.skip") or tail == "skip":
                has_skip = True

            if tail.startswith("assert_called") or tail in ("assert_not_called", "assert_any_call", "assert_has_calls"):
                mock_asserts.append(full)
                double_signals.add("verificacao_comportamento(Mock/Spy)")

            if any(k in full.split(".") for k in DOUBLE_KEYWORDS):
                double_ops.add(full)
                if "spy" in full.split("."):
                    double_signals.add("spy")

            if tail in ("now", "utcnow", "sleep"):
                time_calls.add(full or tail)

            for kw in sub.keywords:
                if kw.arg in ("return_value", "side_effect"):
                    double_signals.add(kw.arg)

        elif isinstance(sub, ast.Attribute):
            if sub.attr in ("return_value", "side_effect"):
                double_signals.add(sub.attr)
            if sub.attr in ("call_count", "call_args", "call_args_list", "called"):
                double_signals.add(f"inspecao:{sub.attr}")
            if sub.attr in EXTERNAL_LIBS:
                ext_libs.add(sub.attr)
        elif isinstance(sub, ast.Name):
            if sub.id in EXTERNAL_LIBS:
                ext_libs.add(sub.id)
            if sub.id in ("Mock", "MagicMock", "PropertyMock", "patch"):
                double_ops.add(sub.id)

    start_line = min([node.lineno] + [d.lineno for d in node.decorator_list])
    end_line = node.end_lineno or node.lineno
    loc = end_line - start_line + 1

    return {
        "file": fname,
        "class": cls_name,
        "name": node.name,
        "qualname": f"{cls_name}.{node.name}" if cls_name else node.name,
        "lineno": start_line,
        "end_lineno": end_line,
        "loc": loc,
        "decorators": all_decs,
        "params": params,
        "is_parametrized": is_parametrized,
        "has_skip": has_skip,
        "assert_count": assert_count,
        "raises_count": raises_count,
        "warns_count": warns_count,
        "mock_assert_count": len(mock_asserts),
        "total_checks": assert_count + raises_count + warns_count + len(mock_asserts),
        "uses_double": bool(double_ops),
        "double_ops": sorted(double_ops),
        "double_signals": sorted(double_signals),
        "time_calls": sorted(time_calls),
        "ext_libs": sorted(ext_libs),
        "source": extract_source(node, lines),
    }


def pick_sample(tests: list[dict]) -> list[dict]:
    """Seleciona uma amostra estratificada de 18 testes cobrindo todos os 7 arquivos."""
    by_file = defaultdict(list)
    for t in tests:
        by_file[t["file"]].append(t)

    selected = []
    seen = set()

    def add_best(candidates: list[dict], prefer_short: bool = True):
        filtered = [c for c in candidates if (c["file"], c["qualname"], c["lineno"]) not in seen]
        if not filtered:
            return False
        if prefer_short:
            filtered.sort(key=lambda x: (abs(x["loc"] - 14), x["lineno"]))
        else:
            filtered.sort(key=lambda x: (-x["loc"], x["lineno"]))
        chosen = filtered[0]
        seen.add((chosen["file"], chosen["qualname"], chosen["lineno"]))
        selected.append(chosen)
        return True

    # 1. test_api.py (2 testes: com dublê + simples)
    add_best([t for t in by_file["test_api.py"] if t["uses_double"]])
    add_best(by_file["test_api.py"])

    # 2. test_factory.py (3 testes: skip/borda, raises, unidade/integração normal)
    add_best([t for t in by_file["test_factory.py"] if t["has_skip"]])
    add_best([t for t in by_file["test_factory.py"] if t["raises_count"] > 0])
    add_best([t for t in by_file["test_factory.py"] if t["assert_count"] > 0])

    # 3. test_arrow.py (4 testes: com dublê, com pytz/simplejson, com now/utcnow sem dublê, normal)
    add_best([t for t in by_file["test_arrow.py"] if t["uses_double"]])
    add_best([t for t in by_file["test_arrow.py"] if "pytz" in t["ext_libs"] or "simplejson" in t["ext_libs"]])
    add_best([t for t in by_file["test_arrow.py"] if t["time_calls"] and not t["uses_double"]])
    add_best([t for t in by_file["test_arrow.py"] if t["assert_count"] >= 2 and not t["uses_double"]])

    # 4. test_parser.py (3 testes: com dublê, parametrizado, raises)
    add_best([t for t in by_file["test_parser.py"] if t["uses_double"]])
    add_best([t for t in by_file["test_parser.py"] if t["is_parametrized"] and t["loc"] <= 35])
    add_best([t for t in by_file["test_parser.py"] if t["raises_count"] > 0 and not t["is_parametrized"]])

    # 5. test_formatter.py (2 testes: parametrizado + não parametrizado/borda)
    add_best([t for t in by_file["test_formatter.py"] if t["is_parametrized"] and t["loc"] <= 30])
    add_best([t for t in by_file["test_formatter.py"] if not t["is_parametrized"]] or by_file["test_formatter.py"])

    # 6. test_locales.py (2 testes: com dublê + normal)
    add_best([t for t in by_file["test_locales.py"] if t["uses_double"]])
    add_best([t for t in by_file["test_locales.py"] if not t["uses_double"] and t["assert_count"] >= 2])

    # 7. test_util.py (2 testes: parametrizado/raises + normal)
    add_best([t for t in by_file["test_util.py"] if t["raises_count"] > 0 or t["is_parametrized"]])
    add_best(by_file["test_util.py"])

    return selected


def analyze():
    test_files = sorted(ARROW_TESTS.glob("test_*.py"))
    all_tests = []

    for p in test_files:
        src = p.read_text(encoding="utf-8")
        lines = src.splitlines()
        tree = ast.parse(src, filename=str(p))

        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"):
                all_tests.append(analyze_test_func(node, lines, p.name, None, []))
            elif isinstance(node, ast.ClassDef):
                cls_decs = [get_full_attr(d) for d in node.decorator_list]
                for item in node.body:
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name.startswith("test_"):
                        all_tests.append(analyze_test_func(item, lines, p.name, node.name, cls_decs))

    # Arquivos auxiliares (conftest.py, utils.py)
    aux_info = []
    for aux_name in ("conftest.py", "utils.py"):
        aux_path = ARROW_TESTS / aux_name
        if aux_path.exists():
            src = aux_path.read_text(encoding="utf-8")
            tree = ast.parse(src, filename=str(aux_path))
            funcs = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]
            aux_info.append((aux_name, len(src.splitlines()), funcs))

    doubles_tests = [t for t in all_tests if t["uses_double"]]
    arrow_ext_tests = [
        t for t in all_tests
        if t["file"] == "test_arrow.py" and (set(t["ext_libs"]) & {"pytz", "simplejson"})
    ]
    time_unmocked = [t for t in all_tests if t["time_calls"] and not t["uses_double"]]
    zero_checks = [t for t in all_tests if t["total_checks"] == 0]
    skipped_tests = [t for t in all_tests if t["has_skip"]]
    sample_tests = pick_sample(all_tests)

    # Salvar JSON completo
    json_path = REPORTS_DIR / "etapa5_dados.json"
    json_path.write_text(
        json.dumps(
            {
                "total_test_functions": len(all_tests),
                "total_with_doubles": len(doubles_tests),
                "arrow_pytz_simplejson_count": len(arrow_ext_tests),
                "time_calls_without_double": len(time_unmocked),
                "zero_checks_count": len(zero_checks),
                "skipped_count": len(skipped_tests),
                "sample_count": len(sample_tests),
                "doubles_tests": doubles_tests,
                "arrow_pytz_simplejson": arrow_ext_tests,
                "sample_tests": sample_tests,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    # Montar resumo legível
    out = []
    out.append("Etapa 5 — Análise qualitativa dos testes, FIRST e dublês de Meszaros (arrow v1.4.0)")
    out.append("")
    out.append(f"Total de funções/métodos de teste analisados : {len(all_tests)}")
    out.append(f"Testes com uso de dublês                     : {len(doubles_tests)}")
    out.append(f"Testes parametrizados (@parametrize)         : {sum(1 for t in all_tests if t['is_parametrized'])}")
    out.append(f"Testes com pytest.raises / pytest.warns      : {sum(1 for t in all_tests if t['raises_count'] or t['warns_count'])}")
    out.append(f"Testes marcados com skip                     : {len(skipped_tests)}")
    out.append(f"Testes sem asserção explícita (0 checks)     : {len(zero_checks)}")
    if aux_info:
        out.append("Arquivos auxiliares em tests/:")
        for name, nlines, funcs in aux_info:
            out.append(f"  - {name} ({nlines} linhas): {', '.join(funcs) or '(sem funções)'}")
    out.append("")

    out.append(LINHA_SECAO)
    out.append("1. Inventário completo de dublês de teste (para classificação de Meszaros)")
    out.append("")
    out.append(f"{'Arquivo':<18} {'Linha':>5} {'Classe.Método':<42} {'Mecanismos / Sinais'}")
    out.append(LINHA_TABELA)
    for t in doubles_tests:
        ops = ", ".join(t["double_ops"])
        sigs = f" | sinais: {', '.join(t['double_signals'])}" if t["double_signals"] else ""
        out.append(f"{t['file']:<18} {t['lineno']:>5} {t['qualname']:<42} {ops}{sigs}")

    out.append("")
    out.append(LINHA_SECAO)
    out.append("2. Refinamento da Etapa 2 — Casos em test_arrow.py com pytz / simplejson")
    out.append("")
    out.append(f"Total encontrado em test_arrow.py: {len(arrow_ext_tests)} testes")
    for t in arrow_ext_tests:
        out.append(f"  - L{t['lineno']:>4} {t['qualname']:<48} libs={', '.join(t['ext_libs'])}")

    out.append("")
    out.append(LINHA_SECAO)
    out.append("3. Indicadores FIRST (Repeatable, Self-Validating e legibilidade)")
    out.append("")
    out.append(f"Chamadas a now/utcnow/sleep sem dublê no mesmo teste: {len(time_unmocked)} testes")
    by_file_time = defaultdict(int)
    for t in time_unmocked:
        by_file_time[t["file"]] += 1
    for fn, cnt in sorted(by_file_time.items()):
        out.append(f"  - {fn:<18}: {cnt} testes")

    if zero_checks:
        out.append("Testes sem assert/raises/mock_assert direto:")
        for t in zero_checks:
            out.append(f"  - {t['file']} L{t['lineno']}: {t['qualname']}")

    if skipped_tests:
        out.append("Testes com skip:")
        for t in skipped_tests:
            out.append(f"  - {t['file']} L{t['lineno']}: {t['qualname']} ({', '.join(t['decorators'])})")

    top_loc = sorted(all_tests, key=lambda x: -x["loc"])[:5]
    out.append("Top 5 testes mais longos (LOC):")
    for t in top_loc:
        out.append(f"  - {t['file']:<18} L{t['lineno']:>4} {t['qualname']:<44} {t['loc']:>3} LOC | {t['assert_count']} asserts")

    out.append("")
    out.append(LINHA_SECAO)
    out.append(f"4. Amostra selecionada para leitura qualitativa ({len(sample_tests)} testes)")
    out.append("")
    out.append(f"{'#':>2} {'Arquivo':<18} {'Linha':>5} {'Classe.Método':<42} {'LOC':>3} {'Chk':>3} {'Flags'}")
    out.append(LINHA_TABELA)
    for idx, t in enumerate(sample_tests, 1):
        flags = []
        if t["uses_double"]:
            flags.append("dublê")
        if t["is_parametrized"]:
            flags.append("param")
        if t["raises_count"]:
            flags.append("raises")
        if t["has_skip"]:
            flags.append("skip")
        if t["ext_libs"]:
            flags.append("+".join(t["ext_libs"]))
        if t["time_calls"] and not t["uses_double"]:
            flags.append("relógio")
        out.append(
            f"{idx:>2} {t['file']:<18} {t['lineno']:>5} {t['qualname']:<42} "
            f"{t['loc']:>3} {t['total_checks']:>3} {', '.join(flags) or 'unidade padrão'}"
        )

    out.append("")
    out.append(f"Código completo da amostra e dos dublês salvo em: {REPORTS_DIR / 'etapa5_amostra_codigo.txt'}")
    out.append(f"Dados completos em JSON salvos em: {json_path}")

    resumo_txt = "\n".join(out)
    (REPORTS_DIR / "etapa5_resumo.txt").write_text(resumo_txt, encoding="utf-8")

    # Salvar código-fonte real dos testes com dublês + amostra de 18 testes
    code_out = []
    code_out.append("Etapa 5 — Código-fonte real dos testes com dublês e amostra qualitativa")
    code_out.append("")
    code_out.append(LINHA_SECAO)
    code_out.append(f"Parte A — Todos os testes com dublês ({len(doubles_tests)} testes)")
    code_out.append("")
    for idx, t in enumerate(doubles_tests, 1):
        code_out.append(f"[D{idx}] {t['file']}:{t['lineno']} — {t['qualname']} | ops={t['double_ops']} | sinais={t['double_signals']}")
        code_out.append(t["source"])
        code_out.append("")

    code_out.append(LINHA_SECAO)
    code_out.append(f"Parte B — Amostra qualitativa ({len(sample_tests)} testes)")
    code_out.append("")
    for idx, t in enumerate(sample_tests, 1):
        code_out.append(f"[A{idx}] {t['file']}:{t['lineno']} — {t['qualname']}")
        code_out.append(t["source"])
        code_out.append("")

    (REPORTS_DIR / "etapa5_amostra_codigo.txt").write_text("\n".join(code_out), encoding="utf-8")
    print(resumo_txt)


if __name__ == "__main__":
    analyze()