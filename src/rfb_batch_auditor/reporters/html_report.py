"""Gerador de Relatório Executivo HTML autossuficiente com Chart.js e tabela pesquisável."""

from __future__ import annotations

import html
import json

from rfb_batch_auditor.models import AuditJobResult


def _fmt_brl(val: float) -> str:
    sign = "-" if val < 0 else ""
    abs_val = abs(val)
    formatted = f"{abs_val:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{sign}R$ {formatted}"


def _fmt_pct(val: float, signed: bool = False) -> str:
    prefix = "+" if signed and val > 0 else ""
    return f"{prefix}{val:.2f}%".replace(".", ",")


def _safe_json(obj: object) -> str:
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def generate_html_report(job: AuditJobResult) -> str:
    """Compila um arquivo HTML executivo único, estilizado e interativo."""
    k = job.kpis
    comp = job.comparativo_regimes
    e = html.escape

    engine_label = (
        "Motor Live RFB (RTC Oficial)"
        if job.engine_mode == "live"
        else "Motor Sandbox Determinístico LC 214/2025"
    )
    delta_2033_class = "text-emerald" if k.delta_2033_vs_legado <= 0 else "text-rose"
    delta_ref_class = "text-emerald" if k.delta_ano_ref_vs_legado <= 0 else "text-rose"

    # Dados para gráficos Chart.js
    transition_chart_data = {
        "labels": [str(y.ano) for y in job.curva_transicao],
        "legadoResidual": [y.carga_legado_residual for y in job.curva_transicao],
        "cbs": [y.carga_cbs for y in job.curva_transicao],
        "ibs": [y.carga_ibs_total for y in job.curva_transicao],
        "is": [y.carga_is for y in job.curva_transicao],
        "totalRG": [y.carga_total_regime_geral for y in job.curva_transicao],
        "simplesDAS": [y.carga_simples_das for y in job.curva_transicao],
    }

    top_chart_data = {
        "labels": [f"{g.tipo_codigo} {g.codigo} — {g.descricao[:28]}" for g in job.top_impactados[:8]],
        "deltas": [g.delta_2033 for g in job.top_impactados[:8]],
        "colors": ["#10b981" if g.delta_2033 <= 0 else "#f43f5e" for g in job.top_impactados[:8]],
    }

    # Linhas da tabela de curva 2026–2033
    transition_rows_html = []
    for y in job.curva_transicao:
        d_cls = "text-emerald" if y.delta_vs_legado <= 0 else "text-rose"
        transition_rows_html.append(
            f"""
            <tr>
              <td class="mono strong">{y.ano}</td>
              <td>{e(y.fase)}</td>
              <td class="num">{_fmt_brl(y.carga_legado_residual)}</td>
              <td class="num">{_fmt_brl(y.carga_cbs)}</td>
              <td class="num">{_fmt_brl(y.carga_ibs_total)}</td>
              <td class="num">{_fmt_brl(y.carga_is)}</td>
              <td class="num strong">{_fmt_brl(y.carga_total_regime_geral)}</td>
              <td class="num">{_fmt_pct(y.aliquota_efetiva_regime_geral_pct)}</td>
              <td class="num {d_cls}">{_fmt_brl(y.delta_vs_legado)} ({_fmt_pct(y.delta_vs_legado_pct, signed=True)})</td>
              <td class="num">{_fmt_brl(y.carga_simples_das)}</td>
            </tr>
            """
        )

    # Erros agregados com remediação
    if job.erros_agregados:
        errors_cards = []
        for err in job.erros_agregados:
            sev_badge = "badge-rose" if err.severidade == "ERRO" else "badge-amber"
            errors_cards.append(
                f"""
                <div class="diag-card">
                  <div class="diag-head">
                    <span class="badge {sev_badge}">{e(err.codigo)} • {e(err.severidade)}</span>
                    <span class="muted">{err.ocorrencias} ocorrência(s) — Itens: {e(", ".join(err.itens_afetados[:6]))}</span>
                  </div>
                  <p class="diag-msg">{e(err.mensagem_padrao)}</p>
                  <p class="diag-rem"><strong>Remediação:</strong> {e(err.remediacao)}</p>
                  {f'<p class="diag-law">Base legal: {e(err.fundamentacao)}</p>' if err.fundamentacao else ''}
                </div>
                """
            )
        errors_section = "\n".join(errors_cards)
    else:
        errors_section = '<div class="ok-banner">Nenhuma inconsistência fiscal (REG-*/VSN-*) detectada neste lote.</div>'

    # Linhas da tabela de auditoria de itens
    item_rows_html = []
    for res in job.itens:
        it = res.item
        t = res.tributos
        status_key = "inconsistente" if res.estado_item == "INCONSISTENCIA_ENTRADA" else "calculado"
        if res.estado_item == "INCONSISTENCIA_ENTRADA":
            badge = '<span class="badge badge-rose">INCONSISTÊNCIA</span>'
        elif res.estado_item == "ALERTA":
            badge = '<span class="badge badge-amber">ALERTA</span>'
        else:
            badge = '<span class="badge badge-emerald">CALCULADO</span>'

        diags_html = ""
        for d in [*res.erros, *res.alertas]:
            diags_html += (
                f'<div class="inline-diag"><strong>{e(d.codigo)}:</strong> {e(d.mensagem)}'
                f'<br/><span class="muted">Dica: {e(d.remediacao)}</span></div>'
            )

        d2033_cls = "text-emerald" if t.delta_2033_vs_legado <= 0 else "text-rose"
        cod_fiscal = it.ncm or it.nbs or "-"
        search_blob = e(
            f"{it.documento} {it.descricao} {it.setor} {cod_fiscal} {it.c_class_trib} "
            f"{' '.join(d.codigo for d in [*res.erros, *res.alertas])}"
        ).lower()

        item_rows_html.append(
            f"""
            <tr data-status="{status_key}" data-search="{search_blob}">
              <td class="mono">{e(it.documento)}<br/><span class="muted">Item #{it.numero_item} • Mod {e(it.tipo_documento)}</span></td>
              <td>
                <div class="strong">{e(it.descricao)}</div>
                <div class="muted">{e(it.setor)} • {e(t.beneficio_descricao)}</div>
                {diags_html}
              </td>
              <td class="mono">{e(cod_fiscal)}<br/><span class="muted">CST {e(it.cst)} / {e(it.c_class_trib)}</span></td>
              <td>{badge}</td>
              <td class="num">{_fmt_brl(t.base_original)}</td>
              <td class="num">{_fmt_brl(t.valor_legado_pleno)}</td>
              <td class="num">{_fmt_brl(t.carga_total_ano_ref)}<br/><span class="muted">{_fmt_pct(t.aliquota_efetiva_ano_ref_pct)}</span></td>
              <td class="num">{_fmt_brl(t.valor_iva_2033)}<br/><span class="muted">{_fmt_pct(t.aliquota_efetiva_2033_pct)}</span></td>
              <td class="num {d2033_cls}">{_fmt_brl(t.delta_2033_vs_legado)}<br/><span>{_fmt_pct(t.delta_2033_vs_legado_pct, signed=True)}</span></td>
            </tr>
            """
        )

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Relatório Executivo Fiscal — {e(job.nome_lote)} ({job.ano_referencia})</title>
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.4/dist/chart.umd.min.js"></script>
  <style>
    :root {{
      --bg: #020617;
      --surface: #0f172a;
      --surface-2: #1e293b;
      --border: #334155;
      --text: #f8fafc;
      --muted: #94a3b8;
      --emerald: #10b981;
      --emerald-soft: rgba(16, 185, 129, 0.14);
      --rose: #f43f5e;
      --rose-soft: rgba(244, 63, 94, 0.14);
      --amber: #f59e0b;
      --amber-soft: rgba(245, 158, 11, 0.14);
      --sky: #38bdf8;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
      font-variant-numeric: tabular-nums;
    }}
    .container {{ max-width: 1320px; margin: 0 auto; padding: 32px 24px 64px; }}
    .header {{
      display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-start; gap: 16px;
      padding: 24px 28px; border-radius: 16px;
      background: linear-gradient(135deg, #0f172a 0%, #064e3b 100%);
      border: 1px solid rgba(16, 185, 129, 0.35);
      margin-bottom: 24px;
    }}
    .header h1 {{ margin: 0 0 6px; font-size: 1.65rem; letter-spacing: -0.02em; }}
    .header p {{ margin: 0; color: #cbd5e1; font-size: 0.92rem; }}
    .meta-pills {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }}
    .pill {{
      display: inline-flex; align-items: center; gap: 6px;
      padding: 4px 12px; border-radius: 999px; font-size: 0.78rem; font-weight: 600;
      background: rgba(15, 23, 42, 0.72); border: 1px solid rgba(148, 163, 184, 0.3); color: #e2e8f0;
    }}
    .kpi-grid {{
      display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 16px;
      margin-bottom: 24px;
    }}
    .card {{
      background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 20px;
    }}
    .kpi-label {{ font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); }}
    .kpi-value {{ font-size: 1.65rem; font-weight: 700; margin: 8px 0 4px; }}
    .kpi-sub {{ font-size: 0.82rem; color: var(--muted); }}
    .charts-grid {{
      display: grid; grid-template-columns: 1.35fr 1fr; gap: 16px; margin-bottom: 24px;
    }}
    @media (max-width: 980px) {{ .charts-grid {{ grid-template-columns: 1fr; }} }}
    .section-title {{ font-size: 1.05rem; font-weight: 700; margin: 0 0 14px; color: #f1f5f9; }}
    .chart-wrap {{ position: relative; height: 310px; }}
    .regime-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 14px; margin-bottom: 12px; }}
    .regime-box {{
      background: #0b1224; border: 1px solid var(--border); border-radius: 12px; padding: 14px 16px;
    }}
    .regime-box.recommended {{ border-color: var(--emerald); background: rgba(16, 185, 129, 0.08); }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.85rem; }}
    th {{
      text-align: left; padding: 11px 12px; background: #0b1224; color: var(--muted);
      font-size: 0.74rem; text-transform: uppercase; letter-spacing: 0.05em;
      border-bottom: 1px solid var(--border);
    }}
    td {{ padding: 11px 12px; border-bottom: 1px solid rgba(51, 65, 85, 0.55); vertical-align: top; }}
    tr:hover td {{ background: rgba(30, 41, 59, 0.45); }}
    .table-wrap {{ overflow-x: auto; }}
    .num {{ text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; }}
    .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 0.82rem; }}
    .strong {{ font-weight: 600; color: #f8fafc; }}
    .muted {{ color: var(--muted); font-size: 0.78rem; }}
    .text-emerald {{ color: #34d399; font-weight: 600; }}
    .text-rose {{ color: #fb7185; font-weight: 600; }}
    .badge {{
      display: inline-block; padding: 2px 9px; border-radius: 999px; font-size: 0.72rem; font-weight: 700;
    }}
    .badge-emerald {{ background: var(--emerald-soft); color: #34d399; border: 1px solid rgba(16,185,129,0.35); }}
    .badge-rose {{ background: var(--rose-soft); color: #fda4af; border: 1px solid rgba(244,63,94,0.35); }}
    .badge-amber {{ background: var(--amber-soft); color: #fcd34d; border: 1px solid rgba(245,158,11,0.35); }}
    .diag-card {{
      background: #0b1224; border-left: 3px solid var(--rose); border-radius: 10px;
      padding: 14px 16px; margin-bottom: 12px; border-top: 1px solid var(--border);
      border-right: 1px solid var(--border); border-bottom: 1px solid var(--border);
    }}
    .diag-head {{ display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px; margin-bottom: 6px; }}
    .diag-msg {{ margin: 4px 0; font-size: 0.9rem; }}
    .diag-rem {{ margin: 4px 0; font-size: 0.85rem; color: #a7f3d0; }}
    .diag-law {{ margin: 4px 0 0; font-size: 0.76rem; color: var(--muted); }}
    .inline-diag {{
      margin-top: 6px; padding: 6px 8px; border-radius: 6px;
      background: rgba(244, 63, 94, 0.1); border: 1px solid rgba(244, 63, 94, 0.25); font-size: 0.78rem;
    }}
    .ok-banner {{
      padding: 14px 18px; border-radius: 10px; background: var(--emerald-soft);
      border: 1px solid rgba(16, 185, 129, 0.4); color: #a7f3d0; font-weight: 600;
    }}
    .toolbar {{
      display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px;
      margin-bottom: 14px;
    }}
    .filter-group {{ display: flex; gap: 8px; flex-wrap: wrap; }}
    .btn {{
      cursor: pointer; border: 1px solid var(--border); background: #0b1224; color: #e2e8f0;
      padding: 7px 14px; border-radius: 8px; font-size: 0.82rem; font-weight: 600;
    }}
    .btn.active {{ background: var(--emerald); color: #022c22; border-color: var(--emerald); }}
    .search-input {{
      background: #0b1224; border: 1px solid var(--border); color: var(--text);
      padding: 8px 14px; border-radius: 8px; min-width: 260px; font-size: 0.85rem;
    }}
    .spacer {{ margin-bottom: 24px; }}
    footer {{ text-align: center; color: var(--muted); font-size: 0.78rem; margin-top: 32px; }}
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <div>
        <h1>RFB RTC Batch Auditor — Relatório Executivo da Reforma Tributária</h1>
        <p>Lote: <strong>{e(job.nome_lote)}</strong> ({e(job.arquivo_origem)}) • Simulação Constitucional EC 132/2023 &amp; LC 214/2025</p>
        <div class="meta-pills">
          <span class="pill">{e(engine_label)}</span>
          <span class="pill">Exercício Base: {job.ano_referencia}</span>
          <span class="pill">Job ID: {e(job.job_id)}</span>
          <span class="pill">Tempo: {job.duracao_ms:.1f} ms</span>
        </div>
      </div>
      <div style="text-align:right">
        <div class="kpi-label">Conformidade Fiscal</div>
        <div class="kpi-value" style="margin:4px 0;color:#34d399;">{_fmt_pct(k.taxa_conformidade_pct)}</div>
        <div class="muted">{k.itens_calculados}/{k.total_itens} itens válidos • {k.itens_inconsistentes} inconsistência(s)</div>
      </div>
    </div>

    <div class="kpi-grid">
      <div class="card">
        <div class="kpi-label">Base Auditada (Válida)</div>
        <div class="kpi-value">{_fmt_brl(k.base_calculo_total)}</div>
        <div class="kpi-sub">Carga Legada Plena: {_fmt_brl(k.carga_legado_pleno_total)} ({_fmt_pct(k.aliquota_efetiva_legado_pct)})</div>
      </div>
      <div class="card">
        <div class="kpi-label">Carga no Ano {job.ano_referencia}</div>
        <div class="kpi-value">{_fmt_brl(k.carga_ano_ref_total)}</div>
        <div class="kpi-sub">Alíq. Efetiva: {_fmt_pct(k.aliquota_efetiva_ano_ref_pct)} • <span class="{delta_ref_class}">{_fmt_brl(k.delta_ano_ref_vs_legado)} ({_fmt_pct(k.delta_ano_ref_vs_legado_pct, signed=True)})</span></div>
      </div>
      <div class="card">
        <div class="kpi-label">Projeção IVA Dual Pleno (2033)</div>
        <div class="kpi-value">{_fmt_brl(k.carga_2033_total)}</div>
        <div class="kpi-sub">Alíq. Efetiva 2033: {_fmt_pct(k.aliquota_efetiva_2033_pct)} • <span class="{delta_2033_class}">{_fmt_brl(k.delta_2033_vs_legado)} ({_fmt_pct(k.delta_2033_vs_legado_pct, signed=True)})</span></div>
      </div>
      <div class="card">
        <div class="kpi-label">Regime Recomendado ({comp.ano_referencia})</div>
        <div class="kpi-value" style="font-size:1.3rem;color:#34d399;">{e(comp.regime_recomendado_ano_ref.replace('_', ' ').title())}</div>
        <div class="kpi-sub">Economia acumulada 2026–2033: {_fmt_brl(comp.economia_acumulada_2026_2033)}</div>
      </div>
    </div>

    <div class="charts-grid">
      <div class="card">
        <h2 class="section-title">Curva Constitucional de Transição (2026–2033)</h2>
        <div class="chart-wrap"><canvas id="transitionChart"></canvas></div>
      </div>
      <div class="card">
        <h2 class="section-title">Top NCM/NBS Impactados até 2033 (Delta R$)</h2>
        <div class="chart-wrap"><canvas id="topNcmChart"></canvas></div>
      </div>
    </div>

    <div class="card spacer">
      <h2 class="section-title">Comparativo Regime Geral vs Simples Nacional (2026–2033)</h2>
      <div class="regime-grid">
        <div class="regime-box {'recommended' if comp.regime_recomendado_ano_ref == 'regime_geral' else ''}">
          <div class="kpi-label">Regime Geral (IVA Dual)</div>
          <div class="kpi-value" style="font-size:1.3rem;">{_fmt_brl(comp.carga_ano_ref_regime_geral)}</div>
          <div class="muted">Acumulado 2026–2033: {_fmt_brl(comp.carga_acumulada_2026_2033_regime_geral)}</div>
        </div>
        <div class="regime-box {'recommended' if comp.regime_recomendado_ano_ref == 'simples_nacional' else ''}">
          <div class="kpi-label">Simples Nacional (DAS Integral)</div>
          <div class="kpi-value" style="font-size:1.3rem;">{_fmt_brl(comp.carga_ano_ref_simples_das)}</div>
          <div class="muted">Acumulado 2026–2033: {_fmt_brl(comp.carga_acumulada_2026_2033_simples_das)}</div>
        </div>
        <div class="regime-box {'recommended' if comp.regime_recomendado_ano_ref == 'simples_hibrido' else ''}">
          <div class="kpi-label">Simples Híbrido (IBS/CBS por fora)</div>
          <div class="kpi-value" style="font-size:1.3rem;">{_fmt_brl(comp.carga_ano_ref_simples_hibrido)}</div>
          <div class="muted">Acumulado 2026–2033: {_fmt_brl(comp.carga_acumulada_2026_2033_simples_hibrido)}</div>
        </div>
      </div>
      <p class="muted" style="margin:0;">{e(comp.justificativa)}</p>
    </div>

    <div class="card spacer">
      <h2 class="section-title">Cronograma Financeiro Anual — EC 132/2023 &amp; LC 214/2025</h2>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Ano</th>
              <th>Fase da Transição</th>
              <th class="num">Legado Res.</th>
              <th class="num">CBS</th>
              <th class="num">IBS Total</th>
              <th class="num">IS</th>
              <th class="num">Total RG</th>
              <th class="num">Alíq. %</th>
              <th class="num">Delta vs Legado</th>
              <th class="num">Simples DAS</th>
            </tr>
          </thead>
          <tbody>
            {''.join(transition_rows_html)}
          </tbody>
        </table>
      </div>
    </div>

    <div class="card spacer">
      <h2 class="section-title">Diagnóstico de Inconsistências (REG-* / VSN-*) e Remediação</h2>
      {errors_section}
    </div>

    <div class="card">
      <div class="toolbar">
        <h2 class="section-title" style="margin:0;">Auditoria Detalhada por Item ({k.total_itens} itens)</h2>
        <div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center;">
          <div class="filter-group">
            <button class="btn active" data-filter="todos">Todos ({k.total_itens})</button>
            <button class="btn" data-filter="calculado">Calculados ({k.itens_calculados})</button>
            <button class="btn" data-filter="inconsistente">Inconsistências ({k.itens_inconsistentes})</button>
          </div>
          <input type="search" id="tableSearch" class="search-input" placeholder="Buscar documento, NCM/NBS, REG-011..." />
        </div>
      </div>
      <div class="table-wrap">
        <table id="auditTable">
          <thead>
            <tr>
              <th>Documento</th>
              <th>Item / Setor / Diagnóstico</th>
              <th>NCM/NBS &amp; Class.</th>
              <th>Status</th>
              <th class="num">Base</th>
              <th class="num">Legado</th>
              <th class="num">Ano {job.ano_referencia}</th>
              <th class="num">Pleno 2033</th>
              <th class="num">Delta 2033</th>
            </tr>
          </thead>
          <tbody>
            {''.join(item_rows_html)}
          </tbody>
        </table>
      </div>
    </div>

    <footer>
      Gerado automaticamente por RFB RTC Batch Auditor v1.0.0 • Base normativa: EC 132/2023, LC 214/2025 e NT 2026.005.
    </footer>
  </div>

  <script>
    const transitionData = {_safe_json(transition_chart_data)};
    const topNcmData = {_safe_json(top_chart_data)};

    if (typeof Chart !== 'undefined') {{
      Chart.defaults.color = '#cbd5e1';
      Chart.defaults.borderColor = 'rgba(51, 65, 85, 0.45)';

      new Chart(document.getElementById('transitionChart'), {{
        type: 'bar',
        data: {{
          labels: transitionData.labels,
          datasets: [
            {{ label: 'Legado Residual', data: transitionData.legadoResidual, backgroundColor: '#64748b', stack: 'tax' }},
            {{ label: 'CBS (Federal)', data: transitionData.cbs, backgroundColor: '#10b981', stack: 'tax' }},
            {{ label: 'IBS (UF + Mun)', data: transitionData.ibs, backgroundColor: '#38bdf8', stack: 'tax' }},
            {{ label: 'Imposto Seletivo', data: transitionData.is, backgroundColor: '#f59e0b', stack: 'tax' }},
            {{ label: 'Simples DAS', data: transitionData.simplesDAS, type: 'line', borderColor: '#a78bfa', backgroundColor: '#a78bfa', borderWidth: 2, tension: 0.25 }}
          ]
        }},
        options: {{
          responsive: true,
          maintainAspectRatio: false,
          plugins: {{ legend: {{ position: 'bottom' }} }},
          scales: {{
            x: {{ stacked: true }},
            y: {{ stacked: true, beginAtZero: true }}
          }}
        }}
      }});

      new Chart(document.getElementById('topNcmChart'), {{
        type: 'bar',
        data: {{
          labels: topNcmData.labels,
          datasets: [{{
            label: 'Delta 2033 vs Legado (R$)',
            data: topNcmData.deltas,
            backgroundColor: topNcmData.colors,
            borderRadius: 6
          }}]
        }},
        options: {{
          indexAxis: 'y',
          responsive: true,
          maintainAspectRatio: false,
          plugins: {{ legend: {{ display: false }} }},
          scales: {{ x: {{ beginAtZero: true }} }}
        }}
      }});
    }}

    // Filtro e busca na tabela de auditoria
    let activeFilter = 'todos';
    const searchInput = document.getElementById('tableSearch');
    const rows = Array.from(document.querySelectorAll('#auditTable tbody tr'));
    const buttons = Array.from(document.querySelectorAll('.btn[data-filter]'));

    function applyFilters() {{
      const q = (searchInput.value || '').trim().toLowerCase();
      rows.forEach((tr) => {{
        const st = tr.getAttribute('data-status');
        const blob = tr.getAttribute('data-search') || '';
        const matchStatus = activeFilter === 'todos' || st === activeFilter;
        const matchQuery = !q || blob.includes(q);
        tr.style.display = (matchStatus && matchQuery) ? '' : 'none';
      }});
    }}

    buttons.forEach((btn) => {{
      btn.addEventListener('click', () => {{
        buttons.forEach((b) => b.classList.remove('active'));
        btn.classList.add('active');
        activeFilter = btn.getAttribute('data-filter');
        applyFilters();
      }});
    }});
    searchInput.addEventListener('input', applyFilters);
  </script>
</body>
</html>
"""
