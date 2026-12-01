"""CLI Typer do RFB RTC Batch Auditor (`rfb-auditor run`, `rfb-auditor serve`)."""

from __future__ import annotations

import asyncio
from pathlib import Path

import typer
import uvicorn
from rich.console import Console
from rich.table import Table

from rfb_batch_auditor.auditor_service import BatchAuditorService
from rfb_batch_auditor.config import get_settings
from rfb_batch_auditor.reporters import (
    export_job_to_csv,
    export_job_to_json,
    generate_html_report,
    generate_pdf_report,
)

app = typer.Typer(
    name="rfb-auditor",
    help="RFB RTC Batch Auditor — Auditor Fiscal em Lote e Simulador 2026–2033 (EC 132/2023 & LC 214/2025).",
    no_args_is_help=True,
)
console = Console()


def _fmt_brl(val: float) -> str:
    sign = "-" if val < 0 else ""
    formatted = f"{abs(val):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{sign}R$ {formatted}"


@app.command("run")
def run_batch(
    input_path: Path = typer.Argument(
        ...,
        exists=True,
        readable=True,
        help="Caminho do arquivo (.xml, .zip, .csv, .xlsx) ou diretório contendo documentos fiscais.",
    ),
    ano: int = typer.Option(2027, "--ano", "-a", min=2026, max=2033, help="Exercício de referência (2026–2033)."),
    mode: str | None = typer.Option(None, "--mode", "-m", help="Modo RFB: auto, live ou sandbox."),
    regime: str = typer.Option("regime_geral", "--regime", "-r", help="Regime padrão (regime_geral|simples_nacional)."),
    out_dir: Path = typer.Option(Path("reports"), "--out-dir", "-o", help="Diretório de saída dos relatórios."),
    fmt: str = typer.Option("all", "--format", "-f", help="Formatos de saída: all, html, pdf, csv, json."),
) -> None:
    """Executa auditoria fiscal em lote via linha de comando e exporta relatórios executivos."""
    if mode is not None and mode not in {"auto", "live", "sandbox"}:
        console.print(f"[red]Modo inválido '{mode}'. Use auto, live ou sandbox.[/red]")
        raise typer.Exit(code=2)
    if regime not in {"regime_geral", "simples_nacional"}:
        console.print(f"[red]Regime inválido '{regime}'. Use regime_geral ou simples_nacional.[/red]")
        raise typer.Exit(code=2)
    if fmt not in {"all", "html", "pdf", "csv", "json"}:
        console.print(f"[red]Formato inválido '{fmt}'. Use all, html, pdf, csv ou json.[/red]")
        raise typer.Exit(code=2)

    service = BatchAuditorService(settings=get_settings())
    job = asyncio.run(
        service.audit_path(
            path=input_path,
            ano_referencia=ano,
            regime_padrao=regime,
            rfb_mode=mode,  # type: ignore[arg-type]
        )
    )

    k = job.kpis
    console.print(
        f"\n[bold green]Auditoria concluida[/bold green] | Lote: [bold]{job.nome_lote}[/bold] | "
        f"Motor: [cyan]{job.engine_mode}[/cyan] | Job: {job.job_id} ({job.duracao_ms:.1f} ms)"
    )

    summary = Table(title=f"Resumo Executivo — Ano {job.ano_referencia} vs IVA Pleno 2033")
    summary.add_column("Indicador", style="bold")
    summary.add_column("Valor", justify="right")
    summary.add_row("Itens Auditados / Conformidade", f"{k.itens_calculados}/{k.total_itens} ({k.taxa_conformidade_pct:.2f}%)")
    summary.add_row("Inconsistências (REG-*/VSN-*)", str(k.itens_inconsistentes))
    summary.add_row("Base de Cálculo Válida", _fmt_brl(k.base_calculo_total))
    summary.add_row("Carga Legada Plena", f"{_fmt_brl(k.carga_legado_pleno_total)} ({k.aliquota_efetiva_legado_pct:.2f}%)")
    summary.add_row(f"Carga Ano {job.ano_referencia}", f"{_fmt_brl(k.carga_ano_ref_total)} ({k.aliquota_efetiva_ano_ref_pct:.2f}%)")
    summary.add_row("Projeção IVA Dual 2033", f"{_fmt_brl(k.carga_2033_total)} ({k.aliquota_efetiva_2033_pct:.2f}%)")
    summary.add_row("Delta 2033 vs Legado", f"{_fmt_brl(k.delta_2033_vs_legado)} ({k.delta_2033_vs_legado_pct:+.2f}%)")
    summary.add_row("Melhor Regime Recomendado", job.comparativo_regimes.regime_recomendado_ano_ref)
    console.print(summary)

    if job.erros_agregados:
        err_table = Table(title="Diagnósticos RFB (REG-* / VSN-*)")
        err_table.add_column("Código", style="bold red")
        err_table.add_column("Ocorrências", justify="right")
        err_table.add_column("Remediação")
        for err in job.erros_agregados:
            err_table.add_row(err.codigo, str(err.ocorrencias), err.remediacao)
        console.print(err_table)

    out_dir.mkdir(parents=True, exist_ok=True)
    stem = f"{input_path.stem}_{job.job_id}"
    written: list[Path] = []

    if fmt in {"all", "html"}:
        p = out_dir / f"{stem}.html"
        p.write_text(generate_html_report(job), encoding="utf-8")
        written.append(p)
    if fmt in {"all", "pdf"}:
        p = out_dir / f"{stem}.pdf"
        p.write_bytes(generate_pdf_report(job))
        written.append(p)
    if fmt in {"all", "csv"}:
        p = out_dir / f"{stem}.csv"
        p.write_bytes(export_job_to_csv(job))
        written.append(p)
    if fmt in {"all", "json"}:
        p = out_dir / f"{stem}.json"
        p.write_bytes(export_job_to_json(job))
        written.append(p)

    console.print("\n[bold]Arquivos gerados:[/bold]")
    for p in written:
        console.print(f"  - {p.resolve()}")


@app.command("serve")
def serve_api(
    host: str = typer.Option("0.0.0.0", "--host", help="Endereço de bind HTTP."),
    port: int = typer.Option(8010, "--port", "-p", help="Porta HTTP da API FastAPI."),
    reload: bool = typer.Option(False, "--reload", help="Ativa auto-reload para desenvolvimento."),
) -> None:
    """Inicia o servidor FastAPI do RFB RTC Batch Auditor (porta padrão 8010)."""
    console.print(f"[bold green]Iniciando RFB RTC Batch Auditor API em http://{host}:{port}[/bold green]")
    uvicorn.run(
        "rfb_batch_auditor.api:app",
        host=host,
        port=port,
        reload=reload,
    )


@app.command("samples")
def list_samples_cmd() -> None:
    """Lista os arquivos fiscais de amostra disponíveis em samples/."""
    service = BatchAuditorService(settings=get_settings())
    samples = service.list_samples()
    if not samples:
        console.print("[yellow]Nenhuma amostra encontrada em samples/.[/yellow]")
        return
    table = Table(title="Amostras Fiscais Disponíveis")
    table.add_column("Arquivo", style="bold cyan")
    table.add_column("Formato")
    table.add_column("Descrição")
    for s in samples:
        table.add_row(s.name, s.formato, s.descricao)
    console.print(table)


if __name__ == "__main__":
    app()
