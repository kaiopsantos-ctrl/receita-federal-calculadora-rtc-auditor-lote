import { Download, ExternalLink, FileCode, FileSpreadsheet, FileText, Timer } from 'lucide-react';
import { getReportUrl } from '../api';
import type { AuditJobResult } from '../types';

interface ExportBarProps {
  job: AuditJobResult;
}

export function ExportBar({ job }: ExportBarProps) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-800 bg-slate-900/80 px-5 py-3.5">
      <div className="flex flex-wrap items-center gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-sm font-bold text-slate-100">{job.nome_lote}</h2>
            <span className="rounded bg-slate-800 px-2 py-0.5 font-mono text-[11px] text-slate-300">
              {job.arquivo_origem}
            </span>
          </div>
          <div className="mt-0.5 flex flex-wrap items-center gap-3 text-[11px] text-slate-400 font-mono">
            <span>Lote ID: {job.job_id}</span>
            <span className="inline-flex items-center gap-1">
              <Timer className="h-3 w-3" />
              {job.duracao_ms.toFixed(1)} ms
            </span>
            <span>CBS + IBS + IS ({job.ano_referencia})</span>
          </div>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <a
          href={getReportUrl(job.job_id, 'html', false)}
          target="_blank"
          rel="noreferrer"
          className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-800/80 px-3 py-2 text-xs font-semibold text-slate-100 transition hover:border-emerald-500/60 hover:bg-slate-800"
        >
          <ExternalLink className="h-3.5 w-3.5 text-emerald-400" />
          Relatório HTML
        </a>
        <a
          href={getReportUrl(job.job_id, 'pdf', true)}
          download
          className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-500 px-3.5 py-2 text-xs font-bold text-slate-950 shadow-md shadow-emerald-500/20 transition hover:bg-emerald-400"
        >
          <FileText className="h-3.5 w-3.5" />
          Baixar PDF
        </a>
        <a
          href={getReportUrl(job.job_id, 'csv', true)}
          download
          className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs font-semibold text-slate-200 transition hover:border-emerald-500/50 hover:text-emerald-300"
        >
          <FileSpreadsheet className="h-3.5 w-3.5 text-emerald-400" />
          CSV
        </a>
        <a
          href={getReportUrl(job.job_id, 'json', true)}
          download
          className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs font-semibold text-slate-200 transition hover:border-sky-500/50 hover:text-sky-300"
        >
          <FileCode className="h-3.5 w-3.5 text-sky-400" />
          JSON
        </a>
        <a
          href={getReportUrl(job.job_id, 'html', true)}
          download
          title="Baixar arquivo HTML offline"
          className="inline-flex items-center gap-1 rounded-xl border border-slate-800 bg-slate-950 px-2.5 py-2 text-xs text-slate-400 transition hover:border-slate-700 hover:text-slate-200"
        >
          <Download className="h-3.5 w-3.5" />
        </a>
      </div>
    </div>
  );
}
