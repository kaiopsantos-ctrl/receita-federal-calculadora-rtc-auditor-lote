import { Activity, Clock, History, ShieldCheck } from 'lucide-react';
import type { AuditJobSummary, HealthResponse, ResolvedEngineMode } from '../types';
import { formatBRL } from '../utils/format';

interface HeaderProps {
  health: HealthResponse | null;
  activeEngineMode: ResolvedEngineMode | null;
  jobs: AuditJobSummary[];
  activeJobId: string | null;
  onSelectJob: (jobId: string) => void;
}

export function Header({
  health,
  activeEngineMode,
  jobs,
  activeJobId,
  onSelectJob,
}: HeaderProps) {
  const mode = activeEngineMode ?? health?.engine_resolved ?? 'sandbox';
  const isLive = mode === 'live';

  return (
    <header className="sticky top-0 z-30 border-b border-slate-800/90 bg-slate-950/90 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-3.5 sm:px-6 lg:px-8">
        <div className="flex items-center gap-3.5">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-emerald-500 to-teal-600 text-slate-950 shadow-lg shadow-emerald-500/20">
            <ShieldCheck className="h-5 w-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-base font-bold tracking-tight text-slate-50 sm:text-lg">
                Auditor Fiscal em Lote — RFB RTC
              </h1>
              <span className="hidden rounded-md border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 font-mono text-[11px] font-semibold text-emerald-300 sm:inline-block">
                LC 214/2025
              </span>
            </div>
            <p className="text-xs text-slate-400">
              Auditoria Fiscal em Lote &amp; Simulador da Reforma Tributária (2026–2033)
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {jobs.length > 0 && (
            <div className="flex items-center gap-2 rounded-xl border border-slate-800 bg-slate-900 px-3 py-1.5">
              <History className="h-3.5 w-3.5 text-slate-400" />
              <select
                aria-label="Histórico de lotes auditados"
                value={activeJobId ?? ''}
                onChange={(e) => e.target.value && onSelectJob(e.target.value)}
                className="bg-transparent text-xs font-medium text-slate-200 focus:outline-none"
              >
                {jobs.map((j) => (
                  <option key={j.job_id} value={j.job_id} className="bg-slate-900 text-slate-100">
                    {j.nome_lote} ({j.ano_referencia}) • {j.total_itens} itens • {formatBRL(j.base_calculo_total, true)}
                  </option>
                ))}
              </select>
            </div>
          )}

          <div
            className={`inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-semibold ${
              isLive
                ? 'border-emerald-500/40 bg-emerald-500/15 text-emerald-300'
                : 'border-sky-500/35 bg-sky-500/10 text-sky-300'
            }`}
          >
            <span
              className={`h-2 w-2 rounded-full ${
                isLive ? 'animate-pulse bg-emerald-400' : 'bg-sky-400'
              }`}
            />
            <Activity className="h-3.5 w-3.5" />
            <span>{isLive ? 'Motor: RFB Ao Vivo (RTC)' : 'Motor: Sandbox LC 214/2025'}</span>
          </div>

          {health && (
            <span className="hidden items-center gap-1 text-[11px] font-mono text-slate-500 md:inline-flex">
              <Clock className="h-3 w-3" />v{health.version}
            </span>
          )}
        </div>
      </div>
    </header>
  );
}
