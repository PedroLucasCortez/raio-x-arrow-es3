import ast
import os
import xml.etree.ElementTree as ET
from collections import defaultdict

XML_PATH = os.path.join("reports", "pytest_results.xml")
TESTS_DIR = os.path.join("..", "arrow", "tests")
OUT_PATH = os.path.join("reports", "etapa2_resumo.txt")


def analisar_xml(xml_path):
    tree = ET.parse(xml_path)
    root = tree.getroot()
    stats = defaultdict(lambda: {"passed": 0, "skipped": 0, "failed": 0, "time": 0.0})
    tempos_individuais = []

    for tc in root.iter("testcase"):
        classname = tc.attrib.get("classname", "desconhecido")
        name = tc.attrib.get("name", "")
        tempo = float(tc.attrib.get("time", 0.0))

        partes = classname.split(".")
        modulo = partes[1] if len(partes) > 1 and partes[0] == "tests" else partes[0]
        chave = f"{modulo}.py"

        stats[chave]["time"] += tempo
        if tc.find("skipped") is not None:
            stats[chave]["skipped"] += 1
        elif tc.find("failure") is not None or tc.find("error") is not None:
            stats[chave]["failed"] += 1
        else:
            stats[chave]["passed"] += 1

        tempos_individuais.append((tempo, f"{classname}.{name}"))

    tempos_individuais.sort(reverse=True)
    return stats, tempos_individuais[:5]


def analisar_arquivos_teste(tests_dir):
    info = {}
    for nome in sorted(os.listdir(tests_dir)):
        if not nome.startswith("test_") or not nome.endswith(".py"):
            continue
        caminho = os.path.join(tests_dir, nome)
        with open(caminho, "r", encoding="utf-8") as f:
            conteudo = f.read()

        arvore = ast.parse(conteudo)
        n_defs = sum(
            1
            for node in ast.walk(arvore)
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")
        )
        usa_dubles = any(
            termo in conteudo
            for termo in ("mocker", "monkeypatch", "unittest.mock", "MagicMock", "patch(")
        )
        imports_arrow = set()
        for node in ast.walk(arvore):
            if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("arrow"):
                imports_arrow.add(node.module)
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name.startswith("arrow"):
                        imports_arrow.add(alias.name)

        info[nome] = {
            "defs": n_defs,
            "dubles": "Sim" if usa_dubles else "Nao",
            "imports": ", ".join(sorted(imports_arrow)) or "-",
        }
    return info


def main():
    stats, lentos = analisar_xml(XML_PATH)
    info = analisar_arquivos_teste(TESTS_DIR)

    linhas = []
    linhas.append("Resumo por arquivo de teste (Etapa 2)")
    cabecalho = f"{'Arquivo':<22} {'Defs':>5} {'Pass':>6} {'Skip':>5} {'Tempo(s)':>9} {'Dubles':>7}  Imports do Arrow"
    linhas.append(cabecalho)
    linhas.append("-" * 95)

    total_defs = total_pass = total_skip = 0
    total_tempo = 0.0

    for arquivo in sorted(set(stats.keys()) | set(info.keys())):
        s = stats[arquivo]
        i = info.get(arquivo, {"defs": 0, "dubles": "-", "imports": "-"})
        total_defs += i["defs"]
        total_pass += s["passed"]
        total_skip += s["skipped"]
        total_tempo += s["time"]
        linhas.append(
            f"{arquivo:<22} {i['defs']:>5} {s['passed']:>6} {s['skipped']:>5} "
            f"{s['time']:>9.2f} {i['dubles']:>7}  {i['imports']}"
        )

    linhas.append("-" * 95)
    linhas.append(
        f"{'TOTAL':<22} {total_defs:>5} {total_pass:>6} {total_skip:>5} {total_tempo:>9.2f}"
    )
    linhas.append("\nTop 5 testes mais lentos")
    for tempo, nome in lentos:
        linhas.append(f"{tempo:>7.2f}s  {nome}")

    saida = "\n".join(linhas)
    print(saida)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(saida + "\n")
    print(f"\nRelatorio salvo em: {OUT_PATH}")


if __name__ == "__main__":
    main()