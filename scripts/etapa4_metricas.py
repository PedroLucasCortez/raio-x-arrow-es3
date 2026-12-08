import ast
import json
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
ARROW_SRC = REPO_ROOT.parent / "arrow" / "arrow"
REPORTS_DIR = REPO_ROOT / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

STD_TYPING_AND_BUILTINS = {
    "int", "str", "float", "bool", "bytes", "dict", "list", "tuple", "set",
    "frozenset", "object", "type", "None", "True", "False", "Exception",
    "ValueError", "TypeError", "KeyError", "AttributeError", "RuntimeError",
    "NotImplementedError", "IndexError", "OverflowError", "OSError",
    "Any", "Optional", "Union", "Tuple", "List", "Dict", "Set", "Sequence",
    "Mapping", "Iterable", "Iterator", "Generator", "Callable", "Type",
    "ClassVar", "Pattern", "Match", "Text", "Final", "Literal", "Self",
    "TYPE_CHECKING", "overload", "cast", "Union", "annotations",
}


def is_overload(node: ast.AST) -> bool:
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return False
    for dec in node.decorator_list:
        if isinstance(dec, ast.Name) and dec.id == "overload":
            return True
        if isinstance(dec, ast.Attribute) and dec.attr == "overload":
            return True
    return False


class CCVisitor(ast.NodeVisitor):
    """Calcula Complexidade Ciclomática (McCabe) sem entrar em funções/classes aninhadas."""

    def __init__(self, root: ast.AST):
        self.root = root
        self.decisions_base = 0
        self.decisions_boolop = 0

    def visit_FunctionDef(self, node):
        if node is self.root:
            self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node):
        if node is self.root:
            self.generic_visit(node)

    def visit_ClassDef(self, node):
        if node is self.root:
            self.generic_visit(node)

    def visit_If(self, node):
        self.decisions_base += 1
        self.generic_visit(node)

    def visit_For(self, node):
        self.decisions_base += 1
        self.generic_visit(node)

    def visit_AsyncFor(self, node):
        self.decisions_base += 1
        self.generic_visit(node)

    def visit_While(self, node):
        self.decisions_base += 1
        self.generic_visit(node)

    def visit_ExceptHandler(self, node):
        self.decisions_base += 1
        self.generic_visit(node)

    def visit_IfExp(self, node):
        self.decisions_base += 1
        self.generic_visit(node)

    def visit_comprehension(self, node):
        self.decisions_base += 1 + len(node.ifs)
        self.generic_visit(node)

    def visit_BoolOp(self, node):
        self.decisions_boolop += max(0, len(node.values) - 1)
        self.generic_visit(node)

    def visit_match_case(self, node):
        if not (isinstance(node.pattern, ast.MatchAs) and node.pattern.name is None and node.guard is None):
            self.decisions_base += 1
        self.generic_visit(node)


def compute_cc(func_node: ast.AST) -> tuple[int, int]:
    v = CCVisitor(func_node)
    v.visit(func_node)
    cc_estrutural = 1 + v.decisions_base
    cc_mccabe = 1 + v.decisions_base + v.decisions_boolop
    return cc_mccabe, cc_estrutural


class MethodAccessVisitor(ast.NodeVisitor):
    """Coleta atributos de self/cls acessados e chamadas a metodos da própria classe."""

    def __init__(self, root: ast.AST, class_methods: set[str]):
        self.root = root
        self.class_methods = class_methods
        self.attrs: set[str] = set()
        self.calls: set[str] = set()

    def visit_FunctionDef(self, node):
        if node is self.root:
            self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node):
        if node is self.root:
            self.generic_visit(node)

    def visit_ClassDef(self, node):
        pass

    def visit_Call(self, node):
        if isinstance(node.func, ast.Attribute):
            if isinstance(node.func.value, ast.Name) and node.func.value.id in ("self", "cls"):
                if node.func.attr in self.class_methods:
                    self.calls.add(node.func.attr)
                else:
                    self.attrs.add(node.func.attr)
        self.generic_visit(node)

    def visit_Attribute(self, node):
        if isinstance(node.value, ast.Name) and node.value.id in ("self", "cls"):
            if node.attr not in self.class_methods:
                self.attrs.add(node.attr)
        self.generic_visit(node)


def calc_lcom1(method_attrs: dict[str, set[str]]) -> tuple[int, int, int]:
    """LCOM1 (Chidamber & Kemerer): max(0, |P| - |Q|)."""
    names = list(method_attrs.keys())
    p_count = 0
    q_count = 0
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            if method_attrs[names[i]] & method_attrs[names[j]]:
                q_count += 1
            else:
                p_count += 1
    return max(0, p_count - q_count), p_count, q_count


def calc_lcom4(method_attrs: dict[str, set[str]], method_calls: dict[str, set[str]]) -> int:
    """LCOM4 (Hitz & Montazeri): número de componentes conexos no grafo de métodos."""
    names = list(method_attrs.keys())
    if not names:
        return 0
    adj = {m: set() for m in names}
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            m1, m2 = names[i], names[j]
            base1 = m1.split("#")[0]
            base2 = m2.split("#")[0]
            shared = bool(method_attrs[m1] & method_attrs[m2])
            linked = (base2 in method_calls[m1]) or (base1 in method_calls[m2])
            if shared or linked:
                adj[m1].add(m2)
                adj[m2].add(m1)
    visited = set()
    components = 0
    for m in names:
        if m not in visited:
            components += 1
            stack = [m]
            while stack:
                curr = stack.pop()
                if curr not in visited:
                    visited.add(curr)
                    stack.extend(adj[curr] - visited)
    return components


def calc_lcom_hs(method_attrs: dict[str, set[str]]) -> float:
    """LCOM-HS (Henderson-Sellers): varia entre 0 (alta coesão) e ~1+ (baixa coesão)."""
    m = len(method_attrs)
    all_attrs = set().union(*method_attrs.values()) if method_attrs else set()
    a = len(all_attrs)
    if m <= 1 or a == 0:
        return 0.0
    avg_methods_per_attr = sum(
        sum(1 for attrs in method_attrs.values() if attr in attrs)
        for attr in all_attrs
    ) / a
    return round((m - avg_methods_per_attr) / (m - 1), 3)


def extract_imports(tree: ast.Module, project_modules: set[str]) -> dict[str, tuple[str, str]]:
    """Mapeia nome local importado -> ('internal'|'external', nome_canonico)."""
    imp_map: dict[str, tuple[str, str]] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                local = alias.asname or alias.name.split(".")[0]
                root_pkg = alias.name.split(".")[0]
                if root_pkg == "arrow":
                    imp_map[local] = ("internal_mod", alias.name)
                else:
                    imp_map[local] = ("external", alias.name)
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            is_rel = node.level > 0
            is_internal = is_rel or mod == "arrow" or mod.startswith("arrow.")
            for alias in node.names:
                if alias.name == "*":
                    continue
                local = alias.asname or alias.name
                if is_internal:
                    imp_map[local] = ("internal", alias.name)
                else:
                    full = f"{mod}.{alias.name}" if mod else alias.name
                    imp_map[local] = ("external", full)
    return imp_map


def collect_base_names(cls_node: ast.ClassDef) -> set[str]:
    bases = set()
    for b in cls_node.bases:
        if isinstance(b, ast.Name):
            bases.add(b.id)
        elif isinstance(b, ast.Attribute):
            bases.add(b.attr)
    return bases


def analyze():
    py_files = sorted(ARROW_SRC.glob("*.py"))
    trees = {}
    project_classes: dict[str, str] = {}
    project_modules = {p.stem for p in py_files}

    # Passo 1: mapear todas as classes do pacote arrow/
    for p in py_files:
        src = p.read_text(encoding="utf-8")
        tree = ast.parse(src, filename=str(p))
        trees[p.name] = (tree, src)
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                project_classes[node.name] = p.name

    classes_report = []
    functions_report = []

    # Passo 2: analisar classes e funções de cada módulo
    for fname, (tree, src) in trees.items():
        imports = extract_imports(tree, project_modules)

        # Funções de nível de módulo
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not is_overload(node):
                cc_m, cc_e = compute_cc(node)
                loc = (node.end_lineno or node.lineno) - node.lineno + 1
                functions_report.append({
                    "module": f"arrow/{fname}",
                    "class": None,
                    "name": node.name,
                    "lineno": node.lineno,
                    "loc": loc,
                    "cc_mccabe": cc_m,
                    "cc_estrutural": cc_e,
                })

        # Classes
        for node in tree.body:
            if not isinstance(node, ast.ClassDef):
                continue

            cls_name = node.name
            cls_loc = (node.end_lineno or node.lineno) - node.lineno + 1
            base_names = collect_base_names(node)

            # Métodos diretos (sem @overload)
            method_nodes = [
                n for n in node.body
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and not is_overload(n)
            ]
            raw_method_names = {m.name for m in method_nodes}

            method_attrs: dict[str, set[str]] = {}
            method_calls: dict[str, set[str]] = {}
            ccs_mccabe = []
            ccs_estrut = []

            seen_keys = defaultdict(int)
            for m in method_nodes:
                seen_keys[m.name] += 1
                key = m.name if seen_keys[m.name] == 1 else f"{m.name}#{m.lineno}"
                mv = MethodAccessVisitor(m, raw_method_names)
                mv.visit(m)
                method_attrs[key] = mv.attrs
                method_calls[key] = mv.calls

                cc_m, cc_e = compute_cc(m)
                ccs_mccabe.append(cc_m)
                ccs_estrut.append(cc_e)
                m_loc = (m.end_lineno or m.lineno) - m.lineno + 1
                functions_report.append({
                    "module": f"arrow/{fname}",
                    "class": cls_name,
                    "name": m.name,
                    "lineno": m.lineno,
                    "loc": m_loc,
                    "cc_mccabe": cc_m,
                    "cc_estrutural": cc_e,
                })

            lcom1, p_pairs, q_pairs = calc_lcom1(method_attrs)
            lcom4 = calc_lcom4(method_attrs, method_calls)
            lcom_hs = calc_lcom_hs(method_attrs)
            distinct_attrs = sorted(set().union(*method_attrs.values())) if method_attrs else []

            # CBO: varrer nomes, atributos e anotações string dentro da classe
            coupled_int_all = set()
            coupled_ext = set()

            for sub in ast.walk(node):
                if isinstance(sub, ast.Name):
                    ident = sub.id
                    if ident == cls_name or ident in STD_TYPING_AND_BUILTINS:
                        continue
                    if ident in project_classes:
                        coupled_int_all.add(ident)
                    elif ident in imports:
                        kind, target = imports[ident]
                        if kind == "internal" and target in project_classes and target != cls_name:
                            coupled_int_all.add(target)
                        elif kind == "external":
                            root_ext = target.split(".")[0]
                            if root_ext not in ("typing", "__future__"):
                                coupled_ext.add(target)
                elif isinstance(sub, ast.Attribute):
                    if sub.attr in project_classes and sub.attr != cls_name:
                        coupled_int_all.add(sub.attr)
                elif isinstance(sub, ast.Constant) and isinstance(sub.value, str):
                    # Referencias antecipadas em type hints, ex: "Arrow"
                    val = sub.value.strip()
                    if val in project_classes and val != cls_name:
                        coupled_int_all.add(val)

            int_bases = {b for b in base_names if b in project_classes and b != cls_name}
            coupled_int_no_inh = coupled_int_all - int_bases

            is_locale_sub = (fname == "locales.py" and cls_name != "Locale")

            classes_report.append({
                "module": f"arrow/{fname}",
                "class": cls_name,
                "is_locale_subclass": is_locale_sub,
                "bases": sorted(base_names),
                "loc": cls_loc,
                "num_methods": len(method_nodes),
                "num_attrs": len(distinct_attrs),
                "lcom1": lcom1,
                "lcom1_P": p_pairs,
                "lcom1_Q": q_pairs,
                "lcom4": lcom4,
                "lcom_hs": lcom_hs,
                "cbo_interno": len(coupled_int_all),
                "cbo_interno_sem_heranca": len(coupled_int_no_inh),
                "cbo_externo": len(coupled_ext),
                "cbo_total": len(coupled_int_all) + len(coupled_ext),
                "coupled_internal": sorted(coupled_int_all),
                "coupled_external": sorted(coupled_ext),
                "wmc_mccabe": sum(ccs_mccabe),
                "cc_max": max(ccs_mccabe) if ccs_mccabe else 0,
                "cc_avg": round(sum(ccs_mccabe) / len(ccs_mccabe), 2) if ccs_mccabe else 0.0,
            })

    # Ordenações
    core_classes = [c for c in classes_report if not c["is_locale_subclass"]]
    locale_subclasses = [c for c in classes_report if c["is_locale_subclass"]]
    top_cc = sorted(functions_report, key=lambda x: (-x["cc_mccabe"], -x["loc"]))

    # Salvar JSON completo
    payload = {
        "total_classes": len(classes_report),
        "core_classes_count": len(core_classes),
        "locale_subclasses_count": len(locale_subclasses),
        "total_functions_and_methods": len(functions_report),
        "classes": classes_report,
        "functions_and_methods": top_cc,
    }
    json_path = REPORTS_DIR / "etapa4_metricas.json"
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # Montar resumo legível
    linha_secao = ("-     " * 17).rstrip()
    linha_tabela = ("-  " * 34).rstrip()

    lines = []
    lines.append("Etapa 4 — Métricas de projeto (arrow v1.4.0 | Cap. 5.7 - Marco Tulio Valente)")
    lines.append("")
    lines.append(
        f"Total de classes: {len(classes_report)} "
        f"({len(core_classes)} classes principais + {len(locale_subclasses)} subclasses de Locale)"
    )
    lines.append(f"Total de funções/métodos analisados (sem @overload): {len(functions_report)}")
    lines.append("")

    lines.append(linha_secao)
    lines.append("1. Classes principais (CORE) — LCOM, CBO e WMC/CC")
    lines.append("")
    header = (
        f"{'Classe':<22} {'Mod':<13} {'LOC':>4} {'Met':>3} {'Atr':>3} | "
        f"{'LCOM1':>5} {'LCOM4':>5} {'L-HS':>5} | "
        f"{'CBOi':>4} {'CBOi*':>5} {'CBOe':>4} {'CBOt':>4} | "
        f"{'WMC':>4} {'CCmax':>5} {'CCmed':>5}"
    )
    lines.append(header)
    lines.append(linha_tabela)
    for c in sorted(core_classes, key=lambda x: (-x["wmc_mccabe"], -x["loc"])):
        mod_short = c["module"].replace("arrow/", "")
        lines.append(
            f"{c['class']:<22} {mod_short:<13} {c['loc']:>4} {c['num_methods']:>3} {c['num_attrs']:>3} | "
            f"{c['lcom1']:>5} {c['lcom4']:>5} {c['lcom_hs']:>5.2f} | "
            f"{c['cbo_interno']:>4} {c['cbo_interno_sem_heranca']:>5} {c['cbo_externo']:>4} {c['cbo_total']:>4} | "
            f"{c['wmc_mccabe']:>4} {c['cc_max']:>5} {c['cc_avg']:>5.2f}"
        )

    lines.append("")
    lines.append("Legenda: CBOi = classes internas (c/ herança) | CBOi* = internas (s/ herança) | CBOe = externas | CBOt = total")
    lines.append("")

    lines.append(linha_secao)
    lines.append("2. Detalhe de acoplamento (CBO) das classes principais")
    lines.append("")
    for c in sorted(core_classes, key=lambda x: -x["cbo_total"]):
        lines.append(f"* {c['class']} ({c['module']}):")
        lines.append(f"    Interno ({c['cbo_interno']}): {', '.join(c['coupled_internal']) or '(nenhum)'}")
        lines.append(f"    Externo ({c['cbo_externo']}): {', '.join(c['coupled_external']) or '(nenhum)'}")

    lines.append("")
    lines.append(linha_secao)
    lines.append("3. Resumo das subclasses de Locale (arrow/locales.py)")
    lines.append("")
    loc_with_methods = [c for c in locale_subclasses if c["num_methods"] > 0]
    lines.append(f"Total de subclasses de Locale: {len(locale_subclasses)}")
    lines.append(f"Subclasses apenas declarativas (0 métodos, só tabelas/atributos): {len(locale_subclasses) - len(loc_with_methods)}")
    lines.append(f"Subclasses com métodos próprios (>=1 método): {len(loc_with_methods)}")
    if loc_with_methods:
        top_loc = sorted(loc_with_methods, key=lambda x: (-x["wmc_mccabe"], -x["num_methods"]))[:10]
        lines.append("Top subclasses de Locale com maior WMC:")
        for c in top_loc:
            lines.append(
                f"  - {c['class']:<26} LOC={c['loc']:>3} | Met={c['num_methods']:>2} | "
                f"LCOM1={c['lcom1']:>2} | LCOM4={c['lcom4']} | CBOi={c['cbo_interno']} | "
                f"WMC={c['wmc_mccabe']:>2} | CCmax={c['cc_max']:>2}"
            )

    lines.append("")
    lines.append(linha_secao)
    lines.append("4. Top 20 métodos e funções por complexidade ciclomática (CC)")
    lines.append("")
    lines.append(f"{'#':>2} {'Módulo':<18} {'Classe.Método':<40} {'L':>4} {'LOC':>4} {'CC(McCabe)':>10} {'CC(Estr.)':>9}")
    lines.append(linha_tabela)
    for idx, f in enumerate(top_cc[:20], 1):
        mod_short = f["module"].replace("arrow/", "")
        qual = f"{f['class']}.{f['name']}" if f["class"] else f["name"]
        lines.append(
            f"{idx:>2} {mod_short:<18} {qual:<40} {f['lineno']:>4} {f['loc']:>4} "
            f"{f['cc_mccabe']:>10} {f['cc_estrutural']:>9}"
        )

    # Distribuição de CC
    cc_vals = [f["cc_mccabe"] for f in functions_report]
    faixas = {
        "1-5 (simples)": sum(1 for v in cc_vals if v <= 5),
        "6-10 (moderado)": sum(1 for v in cc_vals if 6 <= v <= 10),
        "11-20 (complexo)": sum(1 for v in cc_vals if 11 <= v <= 20),
        ">20 (muito complexo / risco alto)": sum(1 for v in cc_vals if v > 20),
    }
    lines.append("")
    lines.append(linha_secao)
    lines.append("5. Distribuição geral de complexidade ciclomática (Todas as funções/métodos)")
    lines.append("")
    for faixa, qtd in faixas.items():
        pct = (qtd / len(cc_vals) * 100) if cc_vals else 0
        lines.append(f"  {faixa:<36}: {qtd:>4} ({pct:>5.1f}%)")
    lines.append(f"  Média geral de CC (McCabe)          : {sum(cc_vals)/len(cc_vals):.2f}")
    lines.append(f"  Mediana / Máximo                    : {sorted(cc_vals)[len(cc_vals)//2]} / {max(cc_vals)}")
    lines.append("")
    lines.append(f"Relatório JSON salvo em: {json_path}")

    resumo_txt = "\n".join(lines)
    txt_path = REPORTS_DIR / "etapa4_resumo.txt"
    txt_path.write_text(resumo_txt, encoding="utf-8")
    print(resumo_txt)


if __name__ == "__main__":
    analyze()