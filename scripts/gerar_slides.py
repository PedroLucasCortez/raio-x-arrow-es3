import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

REPO_ROOT = Path(__file__).resolve().parent.parent
REPORTS_DIR = REPO_ROOT / "reports"
SLIDES_DIR = REPO_ROOT / "slides"
CHARTS_DIR = SLIDES_DIR / "graficos"
CHARTS_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_PPTX = SLIDES_DIR / "apresentacao_final_arrow_es3.pptx"

# Paleta visual
NAVY = RGBColor(15, 23, 42)        # #0F172A
BLUE = RGBColor(30, 64, 175)       # #1E40AF
SKY = RGBColor(2, 132, 199)        # #0284C7
GREEN = RGBColor(5, 150, 105)      # #059669
AMBER = RGBColor(217, 119, 6)      # #D97706
RED = RGBColor(220, 38, 38)        # #DC2626
SLATE_DARK = RGBColor(30, 41, 59)  # #1E293B
SLATE_MUTED = RGBColor(100, 116, 139)  # #64748B
BG_LIGHT = RGBColor(248, 250, 252) # #F8FAFC
WHITE = RGBColor(255, 255, 255)
BORDER_LIGHT = RGBColor(226, 232, 240) # #E2E8F0
CODE_BG = RGBColor(15, 23, 42)
CODE_FG = RGBColor(226, 232, 240)
ROW_ALT = RGBColor(241, 245, 249)


def load_data():
    e4 = json.loads((REPORTS_DIR / "etapa4_metricas.json").read_text(encoding="utf-8"))
    e5 = json.loads((REPORTS_DIR / "etapa5_dados.json").read_text(encoding="utf-8"))
    e7 = json.loads((REPORTS_DIR / "etapa7_mutacao.json").read_text(encoding="utf-8"))
    return e4, e5, e7


def generate_charts(e4: dict, e7: dict) -> dict[str, Path]:
    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial"]
    plt.rcParams["axes.edgecolor"] = "#CBD5E1"
    plt.rcParams["axes.linewidth"] = 0.8

    paths = {}

    # 1. Gráfico da Pirâmide de Testes (Etapa 2 refinada)
    fig, ax = plt.subplots(figsize=(5.6, 3.8), dpi=220)
    labels = ["Sistema\n(0,0%)", "Integração\n(8,1%)", "Unidade\n(91,9%)"]
    values = [0, 54, 615]
    colors = ["#94A3B8", "#0284C7", "#1E40AF"]
    bars = ax.barh(labels, values, color=colors, height=0.55)
    ax.set_xlim(0, 720)
    ax.set_xlabel("Quantidade de funções de teste (n = 669)", fontsize=10, color="#334155")
    ax.set_title("Pirâmide de Testes Refinada (Etapa 2 + 5)", fontsize=11.5, fontweight="bold", color="#0F172A", pad=10)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    for bar, val in zip(bars, values):
        ax.text(val + 14, bar.get_y() + bar.get_height() / 2, f"{val}", va="center", fontsize=10.5, fontweight="bold", color="#0F172A")
    fig.tight_layout()
    p_pir = CHARTS_DIR / "piramide_testes.png"
    fig.savefig(p_pir, transparent=False, facecolor="white")
    plt.close(fig)
    paths["piramide"] = p_pir

    # 2. Gráfico de Distribuição de Complexidade Ciclomática (Etapa 4)
    cc_vals = [f["cc_mccabe"] for f in e4["functions_and_methods"]]
    faixas_lbl = ["1–5\n(Simples)", "6–10\n(Moderado)", "11–20\n(Complexo)", "> 20\n(Risco Alto)"]
    faixas_cnt = [
        sum(1 for v in cc_vals if v <= 5),
        sum(1 for v in cc_vals if 6 <= v <= 10),
        sum(1 for v in cc_vals if 11 <= v <= 20),
        sum(1 for v in cc_vals if v > 20),
    ]
    faixas_cor = ["#059669", "#0284C7", "#D97706", "#DC2626"]
    fig, ax = plt.subplots(figsize=(5.8, 3.9), dpi=220)
    bars = ax.bar(faixas_lbl, faixas_cnt, color=faixas_cor, width=0.58)
    ax.set_ylim(0, max(faixas_cnt) + 25)
    ax.set_ylabel("Funções / Métodos (n = 158)", fontsize=10, color="#334155")
    ax.set_title("Distribuição de Complexidade Ciclomática (CC)", fontsize=11.5, fontweight="bold", color="#0F172A", pad=10)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    total_fn = len(cc_vals)
    for bar, cnt in zip(bars, faixas_cnt):
        pct = cnt / total_fn * 100
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            cnt + 3,
            f"{cnt}\n({pct:.1f}%)",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold",
            color="#0F172A",
        )
    fig.tight_layout()
    p_cc = CHARTS_DIR / "distribuicao_cc.png"
    fig.savefig(p_cc, transparent=False, facecolor="white")
    plt.close(fig)
    paths["cc"] = p_cc

    # 3. Gráfico do Teste de Mutação Antes vs. Depois (Etapa 7)
    fig, ax = plt.subplots(figsize=(5.5, 3.9), dpi=220)
    cenarios = ["Antes\n(Suíte Oficial v1.4.0)", "Depois\n(Oficial + 30 Novos Testes)"]
    mortos = [e7["killed_before"], e7["killed_after"]]
    sobrev = [e7["survived_before"], e7["survived_after"]]
    x = [0, 1]
    b1 = ax.bar(x, mortos, width=0.48, label="Mortos", color="#059669")
    b2 = ax.bar(x, sobrev, width=0.48, bottom=mortos, label="Sobreviventes", color="#DC2626")
    ax.set_xticks(x)
    ax.set_xticklabels(cenarios, fontsize=10, color="#0F172A")
    ax.set_ylim(0, e7["total_mutants"] + 4)
    ax.set_ylabel("Mutantes (n = 20)", fontsize=10, color="#334155")
    ax.set_title("Mutation Score: Antes vs. Depois", fontsize=11.5, fontweight="bold", color="#0F172A", pad=10)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(loc="upper left", frameon=False, fontsize=9.5)

    scores = [e7["score_before_pct"], e7["score_after_pct"]]
    for idx, (m, s) in enumerate(zip(mortos, scores)):
        ax.text(idx, m / 2, f"{m}/20\n({s:.0f}%)", ha="center", va="center", color="white", fontsize=11, fontweight="bold")
    if sobrev[0] > 0:
        ax.text(0, mortos[0] + sobrev[0] / 2, f"{sobrev[0]} vivos", ha="center", va="center", color="white", fontsize=9.5, fontweight="bold")

    fig.tight_layout()
    p_mut = CHARTS_DIR / "mutacao_antes_depois.png"
    fig.savefig(p_mut, transparent=False, facecolor="white")
    plt.close(fig)
    paths["mutacao"] = p_mut

    return paths


def set_bg(slide, color: RGBColor):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, title: str, subtitle: str, tag: str, page_num: int, total_pages: int):
    # Barra superior
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(1.12))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()

    # Faixa de destaque fina
    accent = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(1.12), Inches(13.333), Inches(0.05))
    accent.fill.solid()
    accent.fill.fore_color.rgb = SKY
    accent.line.fill.background()

    # Título
    tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.14), Inches(9.8), Inches(0.55))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.text = title
    p.font.name = "Calibri"
    p.font.size = Pt(24)
    p.font.bold = True
    p.font.color.rgb = WHITE

    # Subtítulo
    sb = slide.shapes.add_textbox(Inches(0.55), Inches(0.68), Inches(9.8), Inches(0.35))
    stf = sb.text_frame
    stf.word_wrap = True
    stf.margin_left = stf.margin_top = stf.margin_right = stf.margin_bottom = 0
    sp = stf.paragraphs[0]
    sp.text = subtitle
    sp.font.name = "Calibri"
    sp.font.size = Pt(12.5)
    sp.font.color.rgb = RGBColor(186, 230, 253)

    # Tag de etapa no canto direito
    badge = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(10.55), Inches(0.28), Inches(2.25), Inches(0.48))
    badge.fill.solid()
    badge.fill.fore_color.rgb = BLUE
    badge.line.fill.background()
    btf = badge.text_frame
    btf.vertical_anchor = MSO_ANCHOR.MIDDLE
    bp = btf.paragraphs[0]
    bp.text = tag
    bp.alignment = PP_ALIGN.CENTER
    bp.font.name = "Calibri"
    bp.font.size = Pt(11.5)
    bp.font.bold = True
    bp.font.color.rgb = WHITE

    # Rodapé
    ft = slide.shapes.add_textbox(Inches(0.55), Inches(7.08), Inches(10.5), Inches(0.3))
    ftf = ft.text_frame
    fp = ftf.paragraphs[0]
    fp.text = "Raio-X de Qualidade e Testes: arrow-py/arrow (v1.4.0)  |  Engenharia de Software III  |  Prof. Anthony Luz"
    fp.font.name = "Calibri"
    fp.font.size = Pt(9.5)
    fp.font.color.rgb = SLATE_MUTED

    pg = slide.shapes.add_textbox(Inches(11.8), Inches(7.08), Inches(1.0), Inches(0.3))
    ptf = pg.text_frame
    pp = ptf.paragraphs[0]
    pp.text = f"{page_num} / {total_pages}"
    pp.alignment = PP_ALIGN.RIGHT
    pp.font.name = "Calibri"
    pp.font.size = Pt(9.5)
    pp.font.bold = True
    pp.font.color.rgb = SLATE_MUTED


def add_card(slide, left, top, width, height, title=None, border_color=BORDER_LIGHT, accent_top=None):
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    box.fill.solid()
    box.fill.fore_color.rgb = WHITE
    box.line.color.rgb = border_color
    box.line.width = Pt(1)
    box.adjustments[0] = 0.03

    if accent_top is not None:
        strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left + 0.03), Inches(top), Inches(width - 0.06), Inches(0.07))
        strip.fill.solid()
        strip.fill.fore_color.rgb = accent_top
        strip.line.fill.background()

    if title:
        tb = slide.shapes.add_textbox(Inches(left + 0.2), Inches(top + 0.14), Inches(width - 0.4), Inches(0.36))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.text = title
        p.font.name = "Calibri"
        p.font.size = Pt(14)
        p.font.bold = True
        p.font.color.rgb = NAVY
    return box


def add_kpi(slide, left, top, width, height, value: str, label: str, accent: RGBColor):
    add_card(slide, left, top, width, height, accent_top=accent)
    vb = slide.shapes.add_textbox(Inches(left + 0.15), Inches(top + 0.2), Inches(width - 0.3), Inches(0.65))
    vtf = vb.text_frame
    vtf.word_wrap = True
    vp = vtf.paragraphs[0]
    vp.text = value
    vp.alignment = PP_ALIGN.CENTER
    vp.font.name = "Calibri"
    vp.font.size = Pt(28)
    vp.font.bold = True
    vp.font.color.rgb = accent

    lb = slide.shapes.add_textbox(Inches(left + 0.12), Inches(top + 0.85), Inches(width - 0.24), Inches(0.45))
    ltf = lb.text_frame
    ltf.word_wrap = True
    lp = ltf.paragraphs[0]
    lp.text = label
    lp.alignment = PP_ALIGN.CENTER
    lp.font.name = "Calibri"
    lp.font.size = Pt(11)
    lp.font.color.rgb = SLATE_DARK


def add_bullets(slide, left, top, width, height, items: list[tuple[str, str]], font_size=13, space_after=7):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    for idx, (bold_prefix, text) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        r0 = p.add_run()
        r0.text = "▪  "
        r0.font.name = "Calibri"
        r0.font.size = Pt(font_size)
        r0.font.bold = True
        r0.font.color.rgb = SKY

        if bold_prefix:
            r1 = p.add_run()
            r1.text = bold_prefix + " "
            r1.font.name = "Calibri"
            r1.font.size = Pt(font_size)
            r1.font.bold = True
            r1.font.color.rgb = NAVY

        r2 = p.add_run()
        r2.text = text
        r2.font.name = "Calibri"
        r2.font.size = Pt(font_size)
        r2.font.color.rgb = SLATE_DARK


def add_code_box(slide, left, top, width, height, title: str, code: str, title_color=SKY, font_size=9.5):
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    box.fill.solid()
    box.fill.fore_color.rgb = CODE_BG
    box.line.fill.background()
    box.adjustments[0] = 0.02

    tb_t = slide.shapes.add_textbox(Inches(left + 0.18), Inches(top + 0.1), Inches(width - 0.36), Inches(0.32))
    p_t = tb_t.text_frame.paragraphs[0]
    p_t.text = title
    p_t.font.name = "Calibri"
    p_t.font.size = Pt(11.5)
    p_t.font.bold = True
    p_t.font.color.rgb = title_color

    tb_c = slide.shapes.add_textbox(Inches(left + 0.18), Inches(top + 0.42), Inches(width - 0.36), Inches(height - 0.5))
    tf = tb_c.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    for idx, line in enumerate(code.splitlines()):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.text = line
        p.font.name = "Consolas"
        p.font.size = Pt(font_size)
        p.font.color.rgb = CODE_FG


def add_table(slide, left, top, width, height, headers: list[str], rows: list[list[str]], col_widths=None, font_size=11):
    shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    table = shape.table
    if col_widths:
        for idx, w in enumerate(col_widths):
            table.columns[idx].width = Inches(w)

    for c_idx, h in enumerate(headers):
        cell = table.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.text = h
        p.alignment = PP_ALIGN.CENTER if c_idx > 0 else PP_ALIGN.LEFT
        p.font.name = "Calibri"
        p.font.size = Pt(font_size)
        p.font.bold = True
        p.font.color.rgb = WHITE

    for r_idx, row in enumerate(rows, 1):
        bg = WHITE if r_idx % 2 == 1 else ROW_ALT
        for c_idx, val in enumerate(row):
            cell = table.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.text = str(val)
            p.alignment = PP_ALIGN.CENTER if c_idx > 0 else PP_ALIGN.LEFT
            p.font.name = "Calibri"
            p.font.size = Pt(font_size)
            p.font.bold = (c_idx == 0)
            p.font.color.rgb = SLATE_DARK
    return table


def set_notes(slide, text: str):
    slide.notes_slide.notes_text_frame.text = text


def build_deck():
    e4, e5, e7 = load_data()
    charts = generate_charts(e4, e7)

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    total_slides = 13

    # =========================================================================
    # SLIDE 1 — CAPA (Marcos Henrique)
    # =========================================================================
    s = prs.slides.add_slide(blank)
    set_bg(s, NAVY)
    stripe = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.28), Inches(7.5))
    stripe.fill.solid()
    stripe.fill.fore_color.rgb = SKY
    stripe.line.fill.background()

    tb = s.shapes.add_textbox(Inches(0.95), Inches(1.45), Inches(11.4), Inches(1.8))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "Raio-X de Qualidade e Testes de Software"
    p.font.name = "Calibri"
    p.font.size = Pt(40)
    p.font.bold = True
    p.font.color.rgb = WHITE

    p2 = tf.add_paragraph()
    p2.space_before = Pt(12)
    p2.text = "Análise Arquitetural, Métricas, Qualidade de Testes e Mutação no Projeto arrow-py/arrow (v1.4.0)"
    p2.font.name = "Calibri"
    p2.font.size = Pt(20)
    p2.font.color.rgb = RGBColor(186, 230, 253)

    # Cartão de metadados
    meta = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.95), Inches(4.05), Inches(11.4), Inches(2.2))
    meta.fill.solid()
    meta.fill.fore_color.rgb = RGBColor(30, 41, 59)
    meta.line.color.rgb = SKY
    meta.line.width = Pt(1.2)
    mtf = meta.text_frame
    mtf.word_wrap = True
    mtf.margin_left = Inches(0.35)
    mtf.margin_top = Inches(0.25)
    linhas_meta = [
        ("Autores:", "Pedro Lucas Cortez  &  Marcos Henrique"),
        ("Disciplina / Professor:", "Engenharia de Software III  |  Prof. Anthony Luz"),
        ("Referencial Teórico:", "Marco Tulio Valente — Engenharia de Software Moderna (Caps. 5.7 e 8)"),
        ("Versão Auditada:", "arrow-py/arrow — Tag 1.4.0 (commit 2c1f5185)"),
    ]
    for idx, (k, v) in enumerate(linhas_meta):
        mp = mtf.paragraphs[0] if idx == 0 else mtf.add_paragraph()
        mp.space_after = Pt(8)
        rk = mp.add_run()
        rk.text = k + "  "
        rk.font.name = "Calibri"
        rk.font.size = Pt(14)
        rk.font.bold = True
        rk.font.color.rgb = RGBColor(125, 211, 252)
        rv = mp.add_run()
        rv.text = v
        rv.font.name = "Calibri"
        rv.font.size = Pt(14)
        rv.font.color.rgb = WHITE

    set_notes(
        s,
        "[APRESENTADOR: MARCOS HENRIQUE — ~45s]\n"
        "Dar boas-vindas, apresentar a dupla (Pedro Lucas e Marcos Henrique), a disciplina e o objetivo geral: "
        "fazer um raio-x completo do projeto open-source arrow-py/arrow v1.4.0 aplicando métricas do Cap. 5.7 e práticas de teste do Cap. 8.",
    )

    # =========================================================================
    # SLIDE 2 — ETAPAS 0 E 1 (Marcos Henrique)
    # =========================================================================
    s = prs.slides.add_slide(blank)
    set_bg(s, BG_LIGHT)
    add_header(s, "Contexto do Projeto e Execução da Suíte Oficial", "Etapas 0 e 1 — Escolha do repositório, build local e validação da linha de base", "Etapas 0 & 1", 2, total_slides)

    add_kpi(s, 0.55, 1.42, 2.85, 1.42, "1.863", "Casos coletados (pytest)", BLUE)
    add_kpi(s, 3.65, 1.42, 2.85, 1.42, "1.861", "Testes aprovados (passed)", GREEN)
    add_kpi(s, 6.75, 1.42, 2.85, 1.42, "2", "Testes ignorados (skipif)", AMBER)
    add_kpi(s, 9.85, 1.42, 2.93, 1.42, "43,49 s", "Tempo total (~23 ms/caso)", SKY)

    add_card(s, 0.55, 3.12, 6.0, 3.72, "Por que o arrow-py/arrow (v1.4.0)?", accent_top=BLUE)
    add_bullets(s, 0.78, 3.68, 5.55, 3.0, [
        ("Domínio rico e real:", "Biblioteca Python consolidada para manipulação, formatação, parsing e humanização de datas/fusos."),
        ("Tamanho ideal para auditoria:", "10 módulos de produção (arrow/) e 7 arquivos de teste (tests/), com 669 funções de teste."),
        ("Reprodutibilidade:", "Tag fixa 1.4.0 executada localmente em ambiente isolado (.venv, Python 3.14, pytest 9.2)."),
        ("Zero falhas no baseline:", "100% dos testes executáveis passaram sem necessidade de rede ou banco de dados."),
    ], font_size=13.5, space_after=10)

    add_card(s, 6.8, 3.12, 5.98, 3.72, "Organização do Código Analisado", accent_top=SKY)
    add_bullets(s, 7.03, 3.68, 5.52, 3.0, [
        ("Núcleo (Core):", "arrow.py (classe principal), factory.py (fábrica), parser.py (ISO/tokens/tz) e formatter.py."),
        ("Internacionalização:", "locales.py com classe base Locale e 84 subclasses de idiomas (maior arquivo em linhas)."),
        ("Utilitários e fachada:", "api.py (atalhos de módulo), util.py (validações/conversões) e constants.py."),
        ("2 skips justificados:", "test_shift_kiritimati e test_parse_negative_timestamp (dependência de SO/tzdata)."),
    ], font_size=13.5, space_after=10)

    set_notes(
        s,
        "[APRESENTADOR: MARCOS HENRIQUE — ~1m30s]\n"
        "Explicar rapidamente por que escolhemos o arrow (biblioteca Python real para datas/horários, bem estruturada). "
        "Destacar os números da Etapa 1: 1.863 casos coletados, 1.861 passaram, 2 skipped por plataforma/tzdata, rodando em 43,49s.",
    )

    # =========================================================================
    # SLIDE 3 — ETAPA 2: PIRÂMIDE DE TESTES (Marcos Henrique)
    # =========================================================================
    s = prs.slides.add_slide(blank)
    set_bg(s, BG_LIGHT)
    add_header(s, "Pirâmide de Testes (Refinada)", "Etapa 2 + Refinamento da Etapa 5 — Classificação das 669 funções de teste", "Etapa 2", 3, total_slides)

    add_card(s, 0.55, 1.42, 6.15, 5.4, accent_top=BLUE)
    s.shapes.add_picture(str(charts["piramide"]), Inches(0.72), Inches(1.75), width=Inches(5.8))

    add_card(s, 6.95, 1.42, 5.83, 5.4, "Diagnóstico da Estrutura de Testes", accent_top=SKY)
    add_bullets(s, 7.18, 2.0, 5.38, 4.6, [
        ("Base fortemente unitária (91,9%):", "615 funções validam isoladamente parsing, formatação, aritmética temporal, locales e utilitários."),
        ("Camada de integração enxuta (8,1%):", "54 funções verificam a coordenação entre ArrowFactory, DateTimeParser, TzinfoParser e fuso horário real."),
        ("Refinamento da Etapa 5:", "Auditoria em test_arrow.py identificou exatamente 1 teste integrado a pytz (test_init_pytz_timezone — o mais lento da suíte, 1,04 s) e 0 com simplejson."),
        ("Ausência de testes de sistema (0%):", "Coerente com a natureza de biblioteca pura (sem UI, servidor HTTP ou persistência em disco)."),
    ], font_size=13.5, space_after=12)

    set_notes(
        s,
        "[APRESENTADOR: MARCOS HENRIQUE — ~1m30s]\n"
        "Mostrar o gráfico da pirâmide: 91,9% unidade (615), 8,1% integração (54) e 0% sistema. "
        "Mencionar o refinamento prometido na prévia: auditamos test_arrow.py e achamos 1 teste integrado ao pytz (1,04s), reclassificado para integração.",
    )

    # =========================================================================
    # SLIDE 4 — ETAPA 3: COBERTURA DE CÓDIGO (Marcos Henrique)
    # =========================================================================
    s = prs.slides.add_slide(blank)
    set_bg(s, BG_LIGHT)
    add_header(s, "Cobertura Estrutural de Código (C0 e C1)", "Etapa 3 — Medição com pytest-cov sobre todos os módulos de produção", "Etapa 3", 4, total_slides)

    add_kpi(s, 0.55, 1.42, 3.85, 1.45, "99,91%", "Cobertura de Comandos / Linhas (C0)", GREEN)
    add_kpi(s, 4.7, 1.42, 3.85, 1.45, "100,0%", "Cobertura de Desvios / Branches (C1)", BLUE)
    add_kpi(s, 8.85, 1.42, 3.93, 1.45, "2 linhas", "Única lacuna (arrow/parser.py:28-29)", AMBER)

    add_card(s, 0.55, 3.15, 6.4, 3.68, "Destaques por Módulo", accent_top=GREEN)
    add_table(
        s, 0.78, 3.68, 5.95, 2.85,
        ["Módulo", "Cobertura C0", "Cobertura C1", "Observação"],
        [
            ["arrow/arrow.py", "100%", "100%", "Maior classe do core"],
            ["arrow/locales.py", "100%", "100%", "84 subclasses de idioma"],
            ["arrow/factory.py", "100%", "100%", "Fachada / sobrecarga"],
            ["arrow/formatter.py", "100%", "100%", "Formatação por tokens"],
            ["arrow/util.py", "100%", "100%", "Validações e limites"],
            ["arrow/parser.py", "99,4%", "100%", "Fallback backports.zoneinfo"],
        ],
        col_widths=[1.75, 1.15, 1.15, 1.9],
        font_size=11,
    )

    add_card(s, 7.2, 3.15, 5.58, 3.68, "Pergunta que Motiva as Próximas Etapas", accent_top=AMBER)
    add_bullets(s, 7.42, 3.72, 5.15, 2.95, [
        ("Cobertura quase perfeita:", "Praticamente todas as linhas e 100% dos branches são executados pela suíte oficial."),
        ("Atenção crítica (Cap. 8):", "Alta cobertura mede o que foi executado — não garante simplicidade arquitetural, bons mocks nem força das asserções."),
        ("Gancho para o Pedro:", "Nas Etapas 4 a 7 investigamos complexidade interna, qualidade real dos testes, testabilidade e mutação."),
    ], font_size=13.5, space_after=11)

    set_notes(
        s,
        "[APRESENTADOR: MARCOS HENRIQUE — ~1m30s]\n"
        "Apresentar os resultados de cobertura: 99,91% em C0 e 100% em C1, com apenas 2 linhas descobertas em parser.py. "
        "Fazer a transição para o Pedro: 'Com quase 100% de cobertura, será que o código e os testes são realmente perfeitos? Agora o Pedro mostra o que descobrimos nas Etapas 4 a 7.'",
    )

    # =========================================================================
    # SLIDE 5 — ETAPA 4: MÉTRICAS DAS CLASSES CORE (Pedro Lucas)
    # =========================================================================
    s = prs.slides.add_slide(blank)
    set_bg(s, BG_LIGHT)
    add_header(s, "Métricas de Projeto — LCOM, CBO e WMC/CC", "Etapa 4 (Cap. 5.7) — Análise estática via AST sobre 93 classes e 158 métodos", "Etapa 4", 5, total_slides)

    core_classes = [c for c in e4["classes"] if not c["is_locale_subclass"]]
    core_sorted = sorted(core_classes, key=lambda x: (-x["wmc_mccabe"], -x["loc"]))[:6]
    rows_e4 = [
        [
            c["class"],
            str(c["loc"]),
            str(c["num_methods"]),
            str(c["lcom1"]),
            str(c["lcom4"]),
            f"{c['cbo_interno']} / {c['cbo_externo']}",
            str(c["wmc_mccabe"]),
            str(c["cc_max"]),
        ]
        for c in core_sorted
    ]
    add_table(
        s, 0.55, 1.42, 12.23, 3.05,
        ["Classe (Core)", "LOC", "Mét.", "LCOM1", "LCOM4", "CBO (Int/Ext)", "WMC", "CC máx"],
        rows_e4,
        col_widths=[2.55, 1.1, 1.0, 1.25, 1.25, 2.08, 1.5, 1.5],
        font_size=12,
    )

    add_card(s, 0.55, 4.72, 6.0, 2.15, "Por que LCOM1 engana sem o LCOM4", accent_top=SKY)
    add_bullets(s, 0.78, 5.22, 5.55, 1.55, [
        ("DateTimeParser:", "LCOM1 = 24 sugere baixa coesão, mas LCOM4 = 1 prova que os 8 métodos formam 1 único componente conexo."),
        ("Arrow (LCOM4=8) e Locale (LCOM4=9):", "Elevados por @classmethod/@staticmethod e dicionários independentes por idioma."),
    ], font_size=12.5, space_after=6)

    add_card(s, 6.78, 4.72, 6.0, 2.15, "Acoplamento (CBO) e Hierarquia de Locale", accent_top=GREEN)
    add_bullets(s, 7.0, 5.22, 5.55, 1.55, [
        ("CBO interno controlado:", "Mesmo Arrow (1.822 LOC) acopla-se a apenas 3 classes internas; maior parte (13) são libs estáveis (datetime/dateutil)."),
        ("84 subclasses de Locale:", "52 são 100% declarativas (0 métodos) e 32 sobrescrevem 1–3 regras gramaticais (WMC máx = 11)."),
    ], font_size=12.5, space_after=6)

    set_notes(
        s,
        "[APRESENTADOR: PEDRO LUCAS — ~1m30s]\n"
        "Destacar que implementamos script AST próprio alinhado ao Cap. 5.7. "
        "Chamar atenção para o contraste LCOM1 vs LCOM4 em DateTimeParser (24 vs 1) e para o baixo acoplamento interno (Arrow só depende de 3 classes internas).",
    )

    # =========================================================================
    # SLIDE 6 — ETAPA 4: DISTRIBUIÇÃO DE CC E TOP HOTSPOTS (Pedro Lucas)
    # =========================================================================
    s = prs.slides.add_slide(blank)
    set_bg(s, BG_LIGHT)
    add_header(s, "Complexidade Ciclomática: Efeito Pareto nos Hotspots", "Etapa 4 — 95% dos métodos têm CC ≤ 10, mas 5 métodos concentram o risco", "Etapa 4", 6, total_slides)

    add_card(s, 0.55, 1.42, 6.0, 5.4, accent_top=BLUE)
    s.shapes.add_picture(str(charts["cc"]), Inches(0.68), Inches(1.72), width=Inches(5.74))

    top5 = e4["functions_and_methods"][:5]
    rows_top5 = [
        [
            f"{f['class']}.{f['name']}" if f["class"] else f["name"],
            str(f["loc"]),
            str(f["cc_mccabe"]),
            str(f["cc_estrutural"]),
        ]
        for f in top5
    ]

    add_card(s, 6.8, 1.42, 5.98, 3.25, "Top 5 Métodos com CC > 20", accent_top=RED)
    add_table(
        s, 7.0, 1.92, 5.58, 2.52,
        ["Classe.Método", "LOC", "CC McCabe", "CC Estrut."],
        rows_top5,
        col_widths=[2.78, 0.8, 1.0, 1.0],
        font_size=11,
    )

    add_card(s, 6.8, 4.9, 5.98, 1.92, "Leitura Técnica dos 2 Perfis de CC Alta", accent_top=AMBER)
    add_bullets(s, 7.0, 5.38, 5.58, 1.35, [
        ("Switch linear (_format_token=43, _parse_token=28):", "Cadeias planas de if/elif por token — fáceis de testar, simplificáveis por dispatch table."),
        ("Lógica entrelaçada (humanize=40, get=28, parse_iso=22):", "Misturam validação, cálculo e dependências — alvos reais da Etapa 6."),
    ], font_size=12, space_after=6)

    set_notes(
        s,
        "[APRESENTADOR: PEDRO LUCAS — ~1m15s]\n"
        "Mostrar o efeito Pareto: mediana 2, média 3,75, 95% simples/moderados, mas 5 métodos acima de CC 20. "
        "Explicar a diferença entre _format_token (switch linear puro) e Arrow.humanize (CC 40 com 210 LOC e lógica entrelaçada).",
    )

    # =========================================================================
    # SLIDE 7 — ETAPA 5: MESZAROS E FIRST (Pedro Lucas)
    # =========================================================================
    s = prs.slides.add_slide(blank)
    set_bg(s, BG_LIGHT)
    add_header(s, "Qualidade dos Testes: Dublês de Meszaros e FIRST", "Etapa 5 (Cap. 8.2 e 8.3) — Inventário de 14 dublês e leitura de 17 testes", "Etapa 5", 7, total_slides)

    add_card(s, 0.55, 1.42, 6.05, 5.4, "Taxonomia de Meszaros (apenas 14 / 669 = 2,1%)", accent_top=BLUE)
    add_table(
        s, 0.78, 1.95, 5.6, 2.75,
        ["Tipo", "Qtd", "Uso real na suíte do arrow"],
        [
            ["Stub", "10", "Retorno fixo (test_api), side_effect e patch.dict"],
            ["Spy", "3", "Inspeção de call_count / call_args_list no cache LRU"],
            ["Mock", "1", "test_get_locale_by_class_name (assert_called_once)"],
            ["Dummy", "Aux.", "Objetos opacos (mock_locale, MockCustomArrowClass)"],
            ["Fake", "0", "Sem I/O externo (BD/disco/rede) para simular"],
        ],
        col_widths=[1.05, 0.75, 3.8],
        font_size=11,
    )
    add_bullets(s, 0.78, 4.92, 5.6, 1.75, [
        ("Sinal arquitetural positivo:", "Baixa necessidade de dublês confirma núcleo puro em memória."),
        ("Resgate do Self-Validating:", "15 testes sem assert direto usam helpers de tests/utils.py (assert_datetime_equality)."),
    ], font_size=12, space_after=6)

    add_card(s, 6.85, 1.42, 5.93, 5.4, "Avaliação nos 5 Princípios FIRST", accent_top=SKY)
    add_bullets(s, 7.08, 1.98, 5.48, 4.65, [
        ("F — Fast (Alto):", "43,49 s total (~23 ms/caso). Smell: test_parse_tz_name_zzz repete 3 pytest.raises constantes em todos os fusos."),
        ("I — Independent (Bom):", "mocker.patch.dict restaura estado global; porém vários testes mutam self.expected / self.parser."),
        ("R — Repeatable (Atenção):", "Fixtures fixas evitam erros de DST, mas 37 testes chamam now/utcnow/time sem congelamento de relógio."),
        ("S — Self-Validating (Pleno):", "100% automatizado (asserts diretos, pytest.raises e helpers de utils.py)."),
        ("T — Timely (Bom c/ Eager Tests):", "Cultura de regressão por issue (#796), mas há métodos longos (test_granularity: 95 LOC e 59 asserts)."),
    ], font_size=12.5, space_after=9)

    set_notes(
        s,
        "[APRESENTADOR: PEDRO LUCAS — ~1m30s]\n"
        "Apresentar os dublês de Meszaros: só 2,1% dos testes usam dublês, predominando Stubs (10), Spies (3 para LRU cache) e 1 único Mock estrito. "
        "Resumir o FIRST destacando os 37 testes com relógio solto, o mistério resolvido dos 15 testes sem assert e os Eager Tests.",
    )

    # =========================================================================
    # SLIDE 8 — ETAPA 5: ACHADO CRÍTICO (BUG NO MOCK OFICIAL) (Pedro Lucas)
    # =========================================================================
    s = prs.slides.add_slide(blank)
    set_bg(s, BG_LIGHT)
    add_header(s, "Achado Crítico: Defeito Real na Suíte Oficial", "Etapa 5 — Falso positivo em tests/test_parser.py:24 mesmo com 100% de cobertura", "Achado Etapa 5", 8, total_slides)

    bug_code = """# tests/test_parser.py (linhas 24-44) — arrow v1.4.0
def test_parse_multiformat(self, mocker):
    mocker.patch(
        "arrow.parser.DateTimeParser.parse",
        string="str", fmt="fmt_a",
        side_effect=parser.ParserError,
    )
    with pytest.raises(parser.ParserError):
        self.parser._parse_multiformat("str", ["fmt_a"])

    mock_datetime = mocker.Mock()
    mocker.patch(  # <-- SOBRESCREVE o patch anterior!
        "arrow.parser.DateTimeParser.parse",
        string="str", fmt="fmt_b",  # <-- kwargs INÓCUOS!
        return_value=mock_datetime,
    )
    result = self.parser._parse_multiformat("str", ["fmt_a", "fmt_b"])
    assert result == mock_datetime"""
    add_code_box(s, 0.55, 1.42, 6.75, 5.4, "Trecho real de tests/test_parser.py (v1.4.0)", bug_code, title_color=RGBColor(252, 165, 165), font_size=10)

    add_card(s, 7.55, 1.42, 5.23, 5.4, "O que deu errado na prática?", accent_top=RED)
    add_bullets(s, 7.78, 2.0, 4.78, 4.6, [
        ("Erro de API no unittest.mock:", "Passar string='str' e fmt='fmt_b' no mocker.patch NÃO filtra argumentos — apenas cria atributos no objeto mock."),
        ("Sobrescrita silenciosa:", "O 2º mocker.patch apaga o 1º patch na mesma função DateTimeParser.parse."),
        ("Fallback nunca exercitado:", "Na 1ª iteração ('fmt_a'), o mock já devolve mock_datetime sem nunca lançar erro nem testar 'fmt_b'."),
        ("Padrão repetido:", "Mesmo uso inócuo de kwargs aparece em 6 dos 14 testes com dublês (D3, D7, D8, D9, D10 e D13)."),
        ("Lição do Cap. 8:", "100% de cobertura de linhas e branches NÃO impediu um teste com falso positivo."),
    ], font_size=13, space_after=10)

    set_notes(
        s,
        "[APRESENTADOR: PEDRO LUCAS — ~1m15s]\n"
        "Este é um dos pontos altos da apresentação! Explicar devagar o bug real que encontramos lendo o código da suíte oficial do arrow: "
        "o autor achou que passar fmt='fmt_a' e fmt='fmt_b' no mocker.patch filtrava chamadas, mas o segundo patch sobrescreve o primeiro. "
        "Na Etapa 7 provamos isso empiricamente com mutação!",
    )

    # =========================================================================
    # SLIDE 9 — ETAPA 6: DIAGNÓSTICO DE TESTABILIDADE (Pedro Lucas)
    # =========================================================================
    s = prs.slides.add_slide(blank)
    set_bg(s, BG_LIGHT)
    add_header(s, "Análise de Testabilidade: Por que Arrow.humanize?", "Etapa 6 (Cap. 8.5) — Seleção do alvo e barreiras de controlabilidade/observabilidade", "Etapa 6", 9, total_slides)

    add_table(
        s, 0.55, 1.42, 12.23, 2.05,
        ["Candidato (Top CC)", "LOC (Cód)", "CC", "Ifs", "Dependências Implícitas", "Decisão"],
        [
            ["DateTimeFormatter._format_token", "98 (98)", "43", "35", "(nenhuma — função pura)", "Descartado (já testável)"],
            ["ArrowFactory.get", "213 (111)", "28", "23", "self.type.now / DateTimeParser", "Secundário"],
            ["Arrow.humanize  [ALVO]", "210 (190)", "40", "35", "dt_datetime.now + locales.get_locale", "Selecionado (pior combinação)"],
        ],
        col_widths=[3.1, 1.15, 0.7, 0.7, 3.68, 2.9],
        font_size=11.5,
    )

    add_card(s, 0.55, 3.72, 6.0, 3.1, "Barreiras de Controlabilidade", accent_top=RED)
    add_bullets(s, 0.78, 4.25, 5.55, 2.45, [
        ("Relógio acoplado (L1165):", "Quando other=None, chama dt_datetime.now(timezone.utc) diretamente — impede teste determinístico sem monkeypatch."),
        ("Service Locator global (L1162):", "Aceita apenas locale: str e resolve via locales.get_locale(). Para testar KeyError, o teste oficial muta EnglishLocale.timeframes com del."),
    ], font_size=13, space_after=10)

    add_card(s, 6.78, 3.72, 6.0, 3.1, "Barreiras de Observabilidade e Estrutura", accent_top=AMBER)
    add_bullets(s, 7.0, 4.25, 5.55, 2.45, [
        ("4 responsabilidades misturadas:", "Normalização de other, cálculo (auto/str/list), pluralização e tradução textual no mesmo bloco de 190 linhas."),
        ("Duplicação interna (L1271-1284):", "Repete 7 elifs manuais de divisão por segundos, embora a classe já tenha self._SECS_MAP usado logo abaixo (L1306)."),
    ], font_size=13, space_after=10)

    set_notes(
        s,
        "[APRESENTADOR: PEDRO LUCAS — ~1m15s]\n"
        "Justificar a escolha de Arrow.humanize sobre _format_token: _format_token tem CC 43 mas é função pura; "
        "já humanize combina CC 40, 190 linhas de código e duas dependências ocultas (relógio do SO e get_locale global).",
    )

    # =========================================================================
    # SLIDE 10 — ETAPA 6: REFATORAÇÃO ANTES VS DEPOIS (Pedro Lucas)
    # =========================================================================
    s = prs.slides.add_slide(blank)
    set_bg(s, BG_LIGHT)
    add_header(s, "Proposta de Refatoração Orientada à Testabilidade", "Etapa 6 — Injeção de dependência, extração de funções puras e 100% compatibilidade", "Etapa 6", 10, total_slides)

    antes_code = """# ANTES (arrow/arrow.py:1133-1342)
def humanize(self, other=None, locale="en-us", ...):
    locale = locales.get_locale(locale)  # global
    if other is None:
        utc = dt_datetime.now(timezone.utc)  # relógio
        dt = utc.astimezone(self._datetime.tzinfo)
    # ... 150+ linhas: auto / str / list + tradução
    elif granularity == "minute":
        delta = sign * delta_second / self._SECS_PER_MINUTE
    # ... +6 elifs duplicando self._SECS_MAP"""

    depois_code = """# DEPOIS (orquestrador fino + helpers puros)
def humanize(
    self, other=None, locale="en-us", ...,
    _clock=lambda: dt_datetime.now(timezone.utc),
):
    locale_obj = (locales.get_locale(locale)
                  if isinstance(locale, str) else locale)
    dt = self._resolve_reference_dt(other, clock=_clock)
    # _compute_single_timeframe usa self._SECS_MAP
    # _compute_multi_timeframes / _compute_auto_timeframe"""

    add_code_box(s, 0.55, 1.4, 5.98, 3.25, "Antes (CC = 40 | 190 LOC executáveis)", antes_code, title_color=RGBColor(252, 165, 165), font_size=9.5)
    add_code_box(s, 6.8, 1.4, 5.98, 3.25, "Depois (Orquestrador CC ≈ 8 | ~28 LOC)", depois_code, title_color=RGBColor(110, 231, 183), font_size=9.5)

    add_card(s, 0.55, 4.88, 12.23, 1.98, "Ganhos Práticos para os Testes (Mantendo 100% da API Pública)", accent_top=GREEN)
    add_bullets(s, 0.78, 5.38, 11.75, 1.4, [
        ("Caminho padrão determinístico:", "arw.humanize(_clock=lambda: datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)) sem tocar no relógio do SO."),
        ("Fim do monkeypatch global:", "Aceitar locale=LocaleIncompletoStub() substitui o mocker.patch.dict + del sobre EnglishLocale.timeframes."),
        ("Observabilidade direta:", "Regras numéricas (ex.: _compute_single_timeframe) testáveis via @parametrize independentemente de strings de idioma."),
    ], font_size=12.5, space_after=5)

    set_notes(
        s,
        "[APRESENTADOR: PEDRO LUCAS — ~1m15s]\n"
        "Mostrar o Antes vs Depois: sem quebrar nenhuma chamada existente, injetamos _clock opcional e aceitamos uma instância de Locale. "
        "Separamos o cálculo da formatação e trocamos os 7 elifs por self._SECS_MAP, derrubando a CC de humanize de 40 para cerca de 8.",
    )

    # =========================================================================
    # SLIDE 11 — ETAPA 7: AUDITORIA E NOVOS TESTES (Pedro Lucas)
    # =========================================================================
    s = prs.slides.add_slide(blank)
    set_bg(s, BG_LIGHT)
    add_header(s, "Auditoria de Lacunas e 30 Novos Testes Unitários", "Etapa 7 — Investigação de # pragma: no cover e estratégia de Valor-Limite (BVA)", "Etapa 7", 11, total_slides)

    add_card(s, 0.55, 1.42, 5.95, 5.4, "Auditoria da Cobertura da Etapa 3", accent_top=BLUE)
    add_bullets(s, 0.78, 2.0, 5.5, 4.6, [
        ("Linhas 28–29 de arrow/parser.py:", "São o bloco except ImportError de fallback para backports.zoneinfo (apenas Python < 3.9). Em Python 3.9+ é código inatingível → cobertura executável real já é 100%."),
        ("17 diretivas # pragma: no cover auditadas:", "14 são assinaturas @overload de tipagem estática, 2 são pass de sobrecarga e 1 é fallback de arquitetura 32/64 bits (constants.py:15)."),
        ("Nenhuma regra de negócio oculta:", "Como a execução estrutural já estava saturada, o foco dos novos testes foi fortalecer oráculos e testar fronteiras exatas."),
    ], font_size=13, space_after=12)

    add_card(s, 6.75, 1.42, 6.03, 5.4, "30 Novos Casos (tests_novos/test_etapa7_novos.py)", accent_top=GREEN)
    add_bullets(s, 6.98, 2.0, 5.58, 4.6, [
        ("TestParseMultiformatReforcado (5 testes):", "Corrige o mock quebrado da Etapa 5 com side_effect sequencial, valida call_args_list, curto-circuito (break) no 1º formato válido, fallback sem mock e lista vazia."),
        ("TestUtilValoresLimite — BVA (25 casos):", "Testa extremos exatos em arrow/util.py:"),
        ("  • normalize_timestamp:", "MAX_TIMESTAMP, MAX_TIMESTAMP_MS e MAX_TIMESTAMP_US."),
        ("  • iso_to_gregorian:", "semanas (1, 53, 0, 54) e dias (1, 7, 0, 8)."),
        ("  • validate_bounds / ordinal / weekday:", "todos os delimitadores ('()', '(]', '[)', '[]'), MIN/MAX_ORDINAL, bools e limites 0/6."),
        ("Validação no pytest:", "30 passed (100% de aprovação na primeira execução)."),
    ], font_size=12.5, space_after=8)

    set_notes(
        s,
        "[APRESENTADOR: PEDRO LUCAS — ~1m15s]\n"
        "Explicar que auditamos as 2 linhas descobertas da Etapa 3 (fallback de Python < 3.9) e os 17 pragma: no cover (nenhuma lógica escondida). "
        "Por isso escrevemos 30 casos novos focados no bug do mock em _parse_multiformat e em Análise de Valor-Limite em arrow/util.py.",
    )

    # =========================================================================
    # SLIDE 12 — ETAPA 7: TESTE DE MUTAÇÃO (Pedro Lucas)
    # =========================================================================
    s = prs.slides.add_slide(blank)
    set_bg(s, BG_LIGHT)
    add_header(s, "Bônus — Teste de Mutação: Antes vs. Depois", "Etapa 7 — 20 mutantes cirúrgicos (scripts/etapa7_mutacao.py | 104,35 s)", "Etapa 7 (Bônus)", 12, total_slides)

    add_card(s, 0.55, 1.42, 5.75, 5.4, accent_top=GREEN)
    s.shapes.add_picture(str(charts["mutacao"]), Inches(0.68), Inches(1.72), width=Inches(5.48))

    add_card(s, 6.55, 1.42, 6.23, 5.4, "Os 9 Mutantes que Sobreviveram à Suíte Oficial (+45 p.p.)", accent_top=RED)
    add_table(
        s, 6.75, 1.92, 5.83, 3.25,
        ["ID", "Local", "Mutação que sobreviveu (Antes -> Depois)"],
        [
            ["M09", "util.py:75", "timestamp > MAX_TIMESTAMP → >=  [MORTO]"],
            ["M10", "util.py:76", "timestamp < MAX_TIMESTAMP_MS → <=  [MORTO]"],
            ["M12", "util.py:78", "timestamp < MAX_TIMESTAMP_US → <=  [MORTO]"],
            ["M14–M17", "util.py:95,98", "Limites <= em iso_week (1,53) e iso_day (1,7)  [4 MORTOS]"],
            ["M18", "util.py:111", "Remove validação de '[]' em validate_bounds  [MORTO]"],
            ["M19", "parser.py:851", "Remove break em _parse_multiformat  [MORTO]"],
        ],
        col_widths=[1.05, 1.25, 3.53],
        font_size=10.5,
    )
    add_bullets(s, 6.75, 5.32, 5.83, 1.4, [
        ("Prova do achado da Etapa 5 (M19):", "Remover o break de _parse_multiformat passou batido pela suíte oficial inteira — e foi morto pelo nosso novo teste!"),
        ("Conclusão empírica:", "100% de cobertura C0/C1 convivia com 55% de mutation score; BVA + mocks corretos levaram a 100% (20/20)."),
    ], font_size=11.5, space_after=5)

    set_notes(
        s,
        "[APRESENTADOR: PEDRO LUCAS — ~1m30s]\n"
        "Fechar o bloco técnico em alta! Destacar o salto de 55% (11/20) para 100% (20/20), ganho de +45 pontos percentuais. "
        "Enfatizar o mutante M19: apagar o break em _parse_multiformat sobreviveu à suíte oficial inteira por causa do bug no mock da Etapa 5, e nossos testes mataram ele e mais 8 mutantes de fronteira.",
    )

    # =========================================================================
    # SLIDE 13 — CONCLUSÕES E CONTRIBUIÇÃO UPSTREAM (Marcos Henrique)
    # =========================================================================
    s = prs.slides.add_slide(blank)
    set_bg(s, BG_LIGHT)
    add_header(s, "Conclusões e Propostas de Contribuição Upstream", "Síntese dos achados do Raio-X no arrow-py/arrow (v1.4.0)", "Conclusão", 13, total_slides)

    add_card(s, 0.55, 1.42, 6.0, 5.4, "Principais Conclusões do Estudo", accent_top=BLUE)
    add_bullets(s, 0.78, 2.0, 5.55, 4.65, [
        ("Arquitetura madura, complexidade localizada:", "95% dos métodos têm CC ≤ 10 e baixo acoplamento interno; apenas 5 hotspots concentram a complexidade."),
        ("Cobertura ≠ Qualidade absoluta:", "Mesmo com 99,91% (C0) e 100% (C1), a leitura qualitativa e a mutação revelaram mock quebrado, 37 testes dependentes de relógio e 9/20 mutantes vivos."),
        ("Valor da Engenharia de Software sistemática:", "Combinar métricas (Cap. 5.7), FIRST/Meszaros, refatoração de testabilidade e mutação (Cap. 8) entrega diagnóstico muito superior a ferramentas isoladas."),
    ], font_size=13.5, space_after=14)

    add_card(s, 6.8, 1.42, 5.98, 5.4, "Contribuições Prontas para PR no arrow-py/arrow", accent_top=GREEN)
    add_bullets(s, 7.03, 2.0, 5.52, 4.65, [
        ("PR 1 — Correção de mocks em tests/test_parser.py:", "Substituir o mocker.patch sobrescrito em test_parse_multiformat por side_effect sequencial e validar o curto-circuito (break)."),
        ("PR 2 — Testes de fronteira em tests/test_util.py:", "Adicionar os casos de Valor-Limite em normalize_timestamp, iso_to_gregorian e validate_bounds (+8 mutantes mortos)."),
        ("Evolução futura (Etapa 6):", "Extração de helpers puros e injeção opcional de relógio/Locale em Arrow.humanize (CC 40 → ~8)."),
        ("Repositório de evidências:", "github.com/PedroLucasCortez/raio-x-arrow-es3 (scripts, JSONs, docs e PDF)."),
    ], font_size=13, space_after=11)

    set_notes(
        s,
        "[APRESENTADOR: MARCOS HENRIQUE — ~1m00s]\n"
        "Fazer o fechamento resumindo a grande lição do trabalho (100% de cobertura não basta sozinha; métricas + leitura qualitativa + mutação acharam bugs reais), "
        "citar os dois PRs prontos para contribuir com o arrow e abrir para perguntas do professor Anthony Luz.",
    )

    prs.save(OUTPUT_PPTX)
    print(f"Apresentação salva com sucesso em: {OUTPUT_PPTX}")
    print(f"Gráficos salvos em: {CHARTS_DIR}")


if __name__ == "__main__":
    build_deck()