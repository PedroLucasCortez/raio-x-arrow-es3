import json
import subprocess
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
ARROW_REPO = REPO_ROOT.parent / "arrow"
ARROW_SRC = ARROW_REPO / "arrow"
NEW_TESTS = REPO_ROOT / "tests_novos" / "test_etapa7_novos.py"
REPORTS_DIR = REPO_ROOT / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

LINHA_SECAO = ("-     " * 17).rstrip()
LINHA_TABELA = ("-  " * 34).rstrip()

# 20 mutantes cirúrgicos (fronteira, relacional, lógico, aritmético e fluxo de controle)
MUTANTES = [
    # arrow/util.py
    ("M01", "util.py", 40, "weekday < 0", "weekday <= 0", "ROR: limite inferior weekday=0"),
    ("M02", "util.py", 40, "weekday > 6", "weekday >= 6", "ROR: limite superior weekday=6"),
    ("M03", "util.py", 40, " or ", " and ", "LCR: or -> and em next_weekday"),
    ("M04", "util.py", 50, "isinstance(value, bool)", "False", "BCR: remove guarda bool em is_timestamp"),
    ("M05", "util.py", 53, "return False", "return True", "CBR: aceita tipo inválido em is_timestamp"),
    ("M06", "util.py", 67, "isinstance(value, bool) or ", "", "BCR: remove guarda bool em validate_ordinal"),
    ("M07", "util.py", 69, "MIN_ORDINAL <= value", "MIN_ORDINAL < value", "ROR: limite inferior MIN_ORDINAL"),
    ("M08", "util.py", 69, "value <= MAX_ORDINAL", "value < MAX_ORDINAL", "ROR: limite superior MAX_ORDINAL"),
    ("M09", "util.py", 75, "timestamp > MAX_TIMESTAMP", "timestamp >= MAX_TIMESTAMP", "ROR: fronteira MAX_TIMESTAMP"),
    ("M10", "util.py", 76, "timestamp < MAX_TIMESTAMP_MS", "timestamp <= MAX_TIMESTAMP_MS", "ROR: fronteira MAX_TIMESTAMP_MS"),
    ("M11", "util.py", 77, "/= 1000", "/= 100", "AOR: divisor ms 1000 -> 100"),
    ("M12", "util.py", 78, "timestamp < MAX_TIMESTAMP_US", "timestamp <= MAX_TIMESTAMP_US", "ROR: fronteira MAX_TIMESTAMP_US"),
    ("M13", "util.py", 79, "/= 1_000_000", "/= 100_000", "AOR: divisor us 1_000_000 -> 100_000"),
    ("M14", "util.py", 95, "1 <= iso_week", "1 < iso_week", "ROR: limite inferior iso_week=1"),
    ("M15", "util.py", 95, "iso_week <= 53", "iso_week < 53", "ROR: limite superior iso_week=53"),
    ("M16", "util.py", 98, "1 <= iso_day", "1 < iso_day", "ROR: limite inferior iso_day=1"),
    ("M17", "util.py", 98, "iso_day <= 7", "iso_day < 7", "ROR: limite superior iso_day=7"),
    ("M18", "util.py", 111, 'and bounds != "[]"', "", "LCR: remove validacao de '[]'"),
    # arrow/parser.py (_parse_multiformat)
    ("M19", "parser.py", 851, "break", "pass", "SDL: remove break no 1º formato válido"),
    ("M20", "parser.py", 852, "except ParserMatchError:", "except Exception:", "EXR: captura genérica em _parse_multiformat"),
]


def run_pytest(args: list[str]) -> tuple[bool, float]:
    """Executa pytest; retorna (passou, duracao_segundos)."""
    cmd = [sys.executable, "-m", "pytest", "-o", "addopts=", "-q", "-x", "--tb=no"] + args
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, cwd=ARROW_REPO, capture_output=True, text=True)
    dt = time.perf_counter() - t0
    return proc.returncode == 0, dt


def baseline_args_for(mod_name: str) -> list[str]:
    if mod_name == "util.py":
        return ["tests/test_util.py"]
    return ["tests/test_parser.py", "-k", "not test_parse_tz_name_zzz"]


def main():
    print("Validando baseline (sem mutações)...")
    ok_new, dt_new = run_pytest([str(NEW_TESTS)])
    if not ok_new:
        print("ERRO: Os novos testes falharam sem mutação! Rode pytest manualmente para verificar.")
        sys.exit(1)
    print(f"Novos testes passaram limpos em {dt_new:.2f}s.\n")

    results = []
    t_total = time.perf_counter()

    for mid, mod_name, lineno, old, new, desc in MUTANTES:
        target = ARROW_SRC / mod_name
        original_text = target.read_text(encoding="utf-8")
        lines = original_text.splitlines(keepends=True)

        idx = lineno - 1
        if old not in lines[idx]:
            raise RuntimeError(f"[{mid}] Trecho {old!r} não encontrado em {mod_name}:{lineno} -> {lines[idx]!r}")

        mutated_lines = list(lines)
        mutated_lines[idx] = lines[idx].replace(old, new, 1)

        try:
            target.write_text("".join(mutated_lines), encoding="utf-8")

            # 1. Antes (apenas suíte oficial)
            passed_before, dt_b = run_pytest(baseline_args_for(mod_name))
            killed_before = not passed_before

            # 2. Novos testes isolados
            passed_new, dt_n = run_pytest([str(NEW_TESTS)])
            killed_by_new = not passed_new

            killed_after = killed_before or killed_by_new
        finally:
            # Sempre restaura o arquivo original do arrow
            target.write_text(original_text, encoding="utf-8")

        status_before = "MORTO" if killed_before else "SOBREVIVEU"
        status_after = "MORTO" if killed_after else "SOBREVIVEU"
        ganho = "NOVO KILL" if (not killed_before and killed_after) else "-"

        print(f"  {mid} ({mod_name}:{lineno:<3}) | Antes: {status_before:<10} | Depois: {status_after:<10} | {ganho}")
        results.append({
            "id": mid,
            "module": f"arrow/{mod_name}",
            "lineno": lineno,
            "old": old,
            "new": new,
            "description": desc,
            "killed_before": killed_before,
            "killed_by_new_tests": killed_by_new,
            "killed_after": killed_after,
            "new_kill": (not killed_before and killed_after),
        })

    elapsed = time.perf_counter() - t_total
    total = len(results)
    kills_before = sum(1 for r in results if r["killed_before"])
    kills_after = sum(1 for r in results if r["killed_after"])
    new_kills = sum(1 for r in results if r["new_kill"])
    score_before = (kills_before / total) * 100
    score_after = (kills_after / total) * 100

    # Salvar JSON
    payload = {
        "total_mutants": total,
        "killed_before": kills_before,
        "survived_before": total - kills_before,
        "score_before_pct": round(score_before, 2),
        "killed_after": kills_after,
        "survived_after": total - kills_after,
        "score_after_pct": round(score_after, 2),
        "new_kills_by_etapa7": new_kills,
        "elapsed_seconds": round(elapsed, 2),
        "mutants": results,
    }
    json_path = REPORTS_DIR / "etapa7_mutacao.json"
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # Salvar resumo legível
    out = []
    out.append("Etapa 7 — Teste de Mutação (Antes vs. Depois dos Novos Testes | arrow v1.4.0)")
    out.append("")
    out.append(f"Total de mutantes avaliados            : {total}")
    out.append(f"Mortos ANTES (suíte oficial v1.4.0)    : {kills_before}/{total} ({score_before:.1f}%)")
    out.append(f"Mortos DEPOIS (oficial + novos testes) : {kills_after}/{total} ({score_after:.1f}%)")
    out.append(f"Ganho líquido dos novos testes         : +{new_kills} mutantes mortos (+{score_after - score_before:.1f} p.p.)")
    out.append(f"Tempo total de execução                : {elapsed:.2f}s")
    out.append("")
    out.append(LINHA_SECAO)
    out.append("Detalhamento por mutante")
    out.append("")
    out.append(f"{'ID':<4} {'Local':<14} {'Antes':<11} {'Novos':<11} {'Depois':<11} {'Mutação'}")
    out.append(LINHA_TABELA)
    for r in results:
        loc = f"{r['module'].replace('arrow/', '')}:{r['lineno']}"
        s_ant = "MORTO" if r["killed_before"] else "SOBREVIVEU"
        s_nov = "MORTO" if r["killed_by_new_tests"] else "SOBREVIVEU"
        s_dep = "MORTO" if r["killed_after"] else "SOBREVIVEU"
        marca = " [GANHO]" if r["new_kill"] else ""
        out.append(f"{r['id']:<4} {loc:<14} {s_ant:<11} {s_nov:<11} {s_dep:<11} {r['description']}{marca}")

    out.append("")
    out.append(f"Relatório JSON salvo em: {json_path}")

    resumo = "\n".join(out)
    txt_path = REPORTS_DIR / "etapa7_mutacao_resumo.txt"
    txt_path.write_text(resumo, encoding="utf-8")
    print("\n" + resumo)


if __name__ == "__main__":
    main()