"""Gerador de Relatório Executivo em PDF via fpdf2 (válido %PDF- com tabelas e diagnósticos)."""

from __future__ import annotations

from fpdf import FPDF
from fpdf.enums import XPos, YPos

from rfb_batch_auditor.models import AuditJobResult


def _pdf_safe(text: str) -> str:
    """Sanitiza caracteres Unicode fora do ISO-8859-1 para renderização limpa nas fontes padrão PDF."""
    replacements = {
        "\u2013": "-",
        "\u2014": "-",
        "\u2022": "*",
        "\u00d7": "x",
        "\u2192": "->",
        "\u201c": '"',
        "\u201d": '"',
        "\u2018": "'",
        "\u2019": "'",
        "\u00a0": " ",
        "\u2265": ">=",
        "\u2264": "<=",
    }
    out = str(text or "")
    for src, dst in replacements.items():
        out = out.replace(src, dst)
    return out.encode("latin-1", errors="replace").decode("latin-1")


def _fmt_brl(val: float) -> str:
    sign = "-" if val < 0 else ""
    formatted = f"{abs(val):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{sign}R$ {formatted}"


def _fmt_pct(val: float, signed: bool = False) -> str:
    prefix = "+" if signed and val > 0 else ""
    return f"{prefix}{val:.2f}%".replace(".", ",")


class ExecutivePDF(FPDF):
    def __init__(self, title_meta: str) -> None:
        super().__init__(orientation="L", unit="mm", format="A4")
        self.title_meta = _pdf_safe(title_meta)
        self.set_auto_page_break(auto=True, margin=14)
        self.alias_nb_pages()

    def footer(self) -> None:
        self.set_y(-10)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(100, 116, 139)
        self.cell(
            0,
            6,
            _pdf_safe(
                f"RFB RTC Batch Auditor | {self.title_meta} | EC 132/2023 & LC 214/2025 | Pagina {self.page_no()}/{{nb}}"
            ),
            align="C",
        )


def generate_pdf_report(job: AuditJobResult) -> bytes:
    """Gera o relatório executivo completo em formato PDF (bytes válidos iniciando com %PDF-)."""
    pdf = ExecutivePDF(title_meta=f"Lote: {job.nome_lote} ({job.job_id})")
    pdf.add_page()

    # Banner Executivo Superior
    pdf.set_fill_color(15, 23, 42)
    pdf.rect(10, 10, 277, 26, style="F")
    pdf.set_fill_color(16, 185, 129)
    pdf.rect(10, 35, 277, 1.5, style="F")

    pdf.set_xy(15, 13)
    pdf.set_font("Helvetica", "B", 15)
    pdf.set_text_color(248, 250, 252)
    pdf.cell(
        0,
        7,
        _pdf_safe("RFB RTC BATCH AUDITOR - RELATORIO EXECUTIVO FISCAL (2026-2033)"),
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )

    pdf.set_x(15)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_text_color(203, 213, 225)
    engine_lbl = "Live RFB" if job.engine_mode == "live" else "Sandbox LC 214/2025"
    pdf.cell(
        0,
        5.5,
        _pdf_safe(
            f"Lote: {job.nome_lote} ({job.arquivo_origem}) | Ano Ref: {job.ano_referencia} | "
            f"Motor: {engine_lbl} | Job: {job.job_id}"
        ),
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )

    pdf.set_x(15)
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(167, 243, 208)
    pdf.cell(
        0,
        5,
        _pdf_safe(
            f"Conformidade: {_fmt_pct(job.kpis.taxa_conformidade_pct)} ({job.kpis.itens_calculados}/{job.kpis.total_itens} validos, "
            f"{job.kpis.itens_inconsistentes} inconsistencia(s)) | Processado em {job.duracao_ms:.1f} ms"
        ),
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )

    # 4 Cartões de KPI
    k = job.kpis
    comp = job.comparativo_regimes
    kpis = [
        ("BASE AUDITADA", _fmt_brl(k.base_calculo_total), f"Legado Pleno: {_fmt_brl(k.carga_legado_pleno_total)} ({_fmt_pct(k.aliquota_efetiva_legado_pct)})"),
        (f"CARGA ANO {job.ano_referencia}", _fmt_brl(k.carga_ano_ref_total), f"Delta: {_fmt_brl(k.delta_ano_ref_vs_legado)} ({_fmt_pct(k.delta_ano_ref_vs_legado_pct, signed=True)})"),
        ("PROJECAO IVA 2033", _fmt_brl(k.carga_2033_total), f"Delta 2033: {_fmt_brl(k.delta_2033_vs_legado)} ({_fmt_pct(k.delta_2033_vs_legado_pct, signed=True)})"),
        ("MELHOR REGIME", comp.regime_recomendado_ano_ref.replace("_", " ").upper(), f"Economia 2026-2033: {_fmt_brl(comp.economia_acumulada_2026_2033)}"),
    ]

    card_y = 41
    card_w = 66.5
    gap = 3.6
    for idx, (label, val, sub) in enumerate(kpis):
        x = 10 + idx * (card_w + gap)
        pdf.set_fill_color(241, 245, 249)
        pdf.set_draw_color(203, 213, 225)
        pdf.rect(x, card_y, card_w, 22, style="DF")

        pdf.set_xy(x + 3, card_y + 2.5)
        pdf.set_font("Helvetica", "B", 7.5)
        pdf.set_text_color(71, 85, 105)
        pdf.cell(card_w - 6, 4, _pdf_safe(label), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

        pdf.set_x(x + 3)
        pdf.set_font("Helvetica", "B", 11.5)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(card_w - 6, 6.5, _pdf_safe(val), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

        pdf.set_x(x + 3)
        pdf.set_font("Helvetica", "", 7.5)
        pdf.set_text_color(51, 65, 85)
        pdf.cell(card_w - 6, 4.5, _pdf_safe(sub[:44]), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    # Seção 1: Curva Constitucional 2026-2033
    pdf.set_y(68)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(
        0,
        7,
        _pdf_safe("1. Curva Constitucional de Transicao (2026-2033) — EC 132/2023 & LC 214/2025"),
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )

    col_w = [14, 67, 26, 24, 24, 21, 27, 17, 30, 27]
    headers = ["Ano", "Fase Constitucional", "Legado Res.", "CBS", "IBS Total", "IS", "Total RG", "Aliq %", "Delta vs Leg.", "Simples DAS"]

    pdf.set_fill_color(15, 23, 42)
    pdf.set_text_color(248, 250, 252)
    pdf.set_font("Helvetica", "B", 7.8)
    for w, h in zip(col_w, headers):
        pdf.cell(w, 6.5, _pdf_safe(h), border=1, fill=True, align="C")
    pdf.ln()

    pdf.set_font("Helvetica", "", 7.6)
    for row_idx, y in enumerate(job.curva_transicao):
        fill = row_idx % 2 == 1
        pdf.set_fill_color(248, 250, 252) if fill else pdf.set_fill_color(255, 255, 255)
        pdf.set_text_color(15, 23, 42)

        vals = [
            str(y.ano),
            y.fase[:42],
            _fmt_brl(y.carga_legado_residual),
            _fmt_brl(y.carga_cbs),
            _fmt_brl(y.carga_ibs_total),
            _fmt_brl(y.carga_is),
            _fmt_brl(y.carga_total_regime_geral),
            _fmt_pct(y.aliquota_efetiva_regime_geral_pct),
            f"{_fmt_brl(y.delta_vs_legado)} ({_fmt_pct(y.delta_vs_legado_pct, True)})",
            _fmt_brl(y.carga_simples_das),
        ]
        aligns = ["C", "L", "R", "R", "R", "R", "R", "R", "R", "R"]
        for i, (w, val, al) in enumerate(zip(col_w, vals, aligns)):
            if i == 8:
                if y.delta_vs_legado <= 0:
                    pdf.set_text_color(5, 150, 105)
                else:
                    pdf.set_text_color(225, 29, 72)
            else:
                pdf.set_text_color(15, 23, 42)
            pdf.cell(w, 6, _pdf_safe(val), border=1, fill=fill, align=al)
        pdf.ln()

    # Recomendação de Regime
    pdf.ln(3)
    pdf.set_fill_color(236, 253, 245)
    pdf.set_draw_color(16, 185, 129)
    pdf.set_font("Helvetica", "B", 8.5)
    pdf.set_text_color(6, 78, 59)
    pdf.multi_cell(
        277,
        5.5,
        _pdf_safe(
            f"Comparativo de Regimes (Acumulado 2026-2033): Regime Geral {_fmt_brl(comp.carga_acumulada_2026_2033_regime_geral)} | "
            f"Simples DAS {_fmt_brl(comp.carga_acumulada_2026_2033_simples_das)} | "
            f"Simples Hibrido {_fmt_brl(comp.carga_acumulada_2026_2033_simples_hibrido)}. {comp.justificativa}"
        ),
        border=1,
        fill=True,
    )

    # Página 2: Top NCM/NBS + Inconsistências + Itens
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 7, _pdf_safe("2. Top NCM/NBS Mais Impactados ate 2033"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    ncm_w = [26, 68, 35, 36, 28, 28, 28, 28]
    ncm_h = ["Codigo", "Descricao", "Setor", "Beneficio", "Base Total", "Legado", "IVA 2033", "Delta 2033"]
    pdf.set_fill_color(15, 23, 42)
    pdf.set_text_color(248, 250, 252)
    pdf.set_font("Helvetica", "B", 7.8)
    for w, h in zip(ncm_w, ncm_h):
        pdf.cell(w, 6.2, _pdf_safe(h), border=1, fill=True, align="C")
    pdf.ln()

    pdf.set_font("Helvetica", "", 7.5)
    for idx, g in enumerate(job.top_impactados[:8]):
        fill = idx % 2 == 1
        pdf.set_fill_color(248, 250, 252) if fill else pdf.set_fill_color(255, 255, 255)
        row_vals = [
            f"{g.tipo_codigo} {g.codigo}",
            g.descricao[:42],
            g.setor[:22],
            g.beneficio[:24],
            _fmt_brl(g.base_calculo_total),
            _fmt_brl(g.carga_legado_pleno),
            _fmt_brl(g.carga_2033),
            f"{_fmt_brl(g.delta_2033)} ({_fmt_pct(g.delta_2033_pct, True)})",
        ]
        aligns = ["L", "L", "L", "L", "R", "R", "R", "R"]
        for i, (w, val, al) in enumerate(zip(ncm_w, row_vals, aligns)):
            if i == 7:
                pdf.set_text_color(5, 150, 105) if g.delta_2033 <= 0 else pdf.set_text_color(225, 29, 72)
            else:
                pdf.set_text_color(15, 23, 42)
            pdf.cell(w, 5.8, _pdf_safe(val), border=1, fill=fill, align=al)
        pdf.ln()

    # Seção 3: Diagnóstico de Inconsistências
    pdf.ln(5)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(
        0,
        7,
        _pdf_safe("3. Diagnostico de Inconsistencias RFB (REG-* / VSN-*) e Plano de Remediacao"),
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )

    if job.erros_agregados:
        for err in job.erros_agregados:
            pdf.set_fill_color(255, 241, 242) if err.severidade == "ERRO" else pdf.set_fill_color(255, 251, 235)
            pdf.set_draw_color(244, 63, 94) if err.severidade == "ERRO" else pdf.set_draw_color(245, 158, 11)
            pdf.set_font("Helvetica", "B", 8.2)
            pdf.set_text_color(159, 18, 57) if err.severidade == "ERRO" else pdf.set_text_color(146, 64, 14)
            pdf.multi_cell(
                277,
                5,
                _pdf_safe(
                    f"[{err.codigo} - {err.severidade}] ({err.ocorrencias} ocorrencia(s) | Itens: {', '.join(err.itens_afetados[:5])})\n"
                    f"Diagnostico: {err.mensagem_padrao}\n"
                    f"Remediacao: {err.remediacao}"
                ),
                border=1,
                fill=True,
            )
            pdf.ln(1.5)
    else:
        pdf.set_font("Helvetica", "", 8.5)
        pdf.set_text_color(5, 150, 105)
        pdf.cell(0, 6, _pdf_safe("Nenhuma inconsistencia fiscal detectada no lote."), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    # Seção 4: Amostra dos Itens Auditados
    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 7, _pdf_safe(f"4. Resumo dos Itens Auditados ({len(job.itens)} registros)"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    it_w = [30, 65, 24, 24, 28, 26, 26, 26, 28]
    it_h = ["Documento", "Descricao", "NCM/NBS", "Status", "Base", "Legado", f"Ano {job.ano_referencia}", "IVA 2033", "Delta 2033"]
    pdf.set_fill_color(15, 23, 42)
    pdf.set_text_color(248, 250, 252)
    pdf.set_font("Helvetica", "B", 7.4)
    for w, h in zip(it_w, it_h):
        pdf.cell(w, 6, _pdf_safe(h), border=1, fill=True, align="C")
    pdf.ln()

    pdf.set_font("Helvetica", "", 7.2)
    for idx, res in enumerate(job.itens[:40]):
        it = res.item
        t = res.tributos
        fill = idx % 2 == 1
        pdf.set_fill_color(248, 250, 252) if fill else pdf.set_fill_color(255, 255, 255)
        status_txt = "ERRO" if res.estado_item == "INCONSISTENCIA_ENTRADA" else res.estado_item
        vals = [
            f"{it.documento}#{it.numero_item}"[:18],
            it.descricao[:40],
            (it.ncm or it.nbs or "-")[:12],
            status_txt,
            _fmt_brl(t.base_original),
            _fmt_brl(t.valor_legado_pleno),
            _fmt_brl(t.carga_total_ano_ref),
            _fmt_brl(t.valor_iva_2033),
            _fmt_brl(t.delta_2033_vs_legado),
        ]
        aligns = ["L", "L", "C", "C", "R", "R", "R", "R", "R"]
        for i, (w, val, al) in enumerate(zip(it_w, vals, aligns)):
            if i == 3 and status_txt == "ERRO":
                pdf.set_text_color(225, 29, 72)
            elif i == 8 and status_txt != "ERRO":
                pdf.set_text_color(5, 150, 105) if t.delta_2033_vs_legado <= 0 else pdf.set_text_color(225, 29, 72)
            else:
                pdf.set_text_color(15, 23, 42)
            pdf.cell(w, 5.5, _pdf_safe(val), border=1, fill=fill, align=al)
        pdf.ln()

    output = pdf.output()
    return bytes(output)
