import {
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  CheckCircle2,
  Landmark,
  Layers,
  Scale,
} from 'lucide-react';
import type { AuditJobResult } from '../types';
import { formatBRL, formatPct, regimeLabel } from '../utils/format';

interface KpiCardsProps {
  job: AuditJobResult;
}

export function KpiCards({ job }: KpiCardsProps) {
  const { kpis, comparativo_regimes: comp, ano_referencia: ano } = job;
  const refSaves = kpis.delta_ano_ref_vs_legado <= 0;
  const y2033Saves = kpis.delta_2033_vs_legado <= 0;

  return (
    <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {/* Card 1: Base Auditada */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/90 p-5 shadow-lg shadow-black/20">
        <div className="flex items-center justify-between">
          <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Base Auditada (Válida)
          </span>
          <div className="rounded-lg bg-slate-800 p-2 text-slate-300">
            <Layers className="h-4 w-4" />
          </div>
        </div>
        <p className="mt-3 text-2xl font-bold tracking-tight text-slate-50 tabular-nums">
          {formatBRL(kpis.base_calculo_total)}
        </p>
        <div className="mt-2.5 flex items-center justify-between border-t border-slate-800/80 pt-2.5 text-xs">
          <span className="text-slate-400">Carga Legada Plena</span>
          <span className="font-semibold text-slate-200 tabular-nums">
            {formatBRL(kpis.carga_legado_pleno_total)}{' '}
            <span className="text-slate-400">({formatPct(kpis.aliquota_efetiva_legado_pct)})</span>
          </span>
        </div>
      </div>

      {/* Card 2: Carga Ano de Referência */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/90 p-5 shadow-lg shadow-black/20">
        <div className="flex items-center justify-between">
          <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Carga Estimada ({ano})
          </span>
          <div className="rounded-lg bg-emerald-500/10 p-2 text-emerald-400">
            <Landmark className="h-4 w-4" />
          </div>
        </div>
        <div className="mt-3 flex items-baseline justify-between gap-2">
          <p className="text-2xl font-bold tracking-tight text-slate-50 tabular-nums">
            {formatBRL(kpis.carga_ano_ref_total)}
          </p>
          <span className="rounded-md bg-slate-800 px-2 py-0.5 font-mono text-xs font-semibold text-slate-300 tabular-nums">
            {formatPct(kpis.aliquota_efetiva_ano_ref_pct)}
          </span>
        </div>
        <div className="mt-2.5 flex items-center justify-between border-t border-slate-800/80 pt-2.5 text-xs">
          <span className="text-slate-400">Delta vs Legado</span>
          <span
            className={`inline-flex items-center gap-0.5 font-semibold tabular-nums ${
              refSaves ? 'text-emerald-400' : 'text-rose-400'
            }`}
          >
            {refSaves ? (
              <ArrowDownRight className="h-3.5 w-3.5" />
            ) : (
              <ArrowUpRight className="h-3.5 w-3.5" />
            )}
            {formatBRL(kpis.delta_ano_ref_vs_legado)} ({formatPct(kpis.delta_ano_ref_vs_legado_pct, true)})
          </span>
        </div>
      </div>

      {/* Card 3: Projeção 2033 */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/90 p-5 shadow-lg shadow-black/20">
        <div className="flex items-center justify-between">
          <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            IVA Dual Pleno (2033)
          </span>
          <div
            className={`rounded-lg p-2 ${
              y2033Saves ? 'bg-emerald-500/10 text-emerald-400' : 'bg-rose-500/10 text-rose-400'
            }`}
          >
            <Scale className="h-4 w-4" />
          </div>
        </div>
        <div className="mt-3 flex items-baseline justify-between gap-2">
          <p className="text-2xl font-bold tracking-tight text-slate-50 tabular-nums">
            {formatBRL(kpis.carga_2033_total)}
          </p>
          <span className="rounded-md bg-slate-800 px-2 py-0.5 font-mono text-xs font-semibold text-slate-300 tabular-nums">
            {formatPct(kpis.aliquota_efetiva_2033_pct)}
          </span>
        </div>
        <div className="mt-2.5 flex items-center justify-between border-t border-slate-800/80 pt-2.5 text-xs">
          <span className="text-slate-400">Impacto Final 2033</span>
          <span
            className={`inline-flex items-center gap-0.5 font-semibold tabular-nums ${
              y2033Saves ? 'text-emerald-400' : 'text-rose-400'
            }`}
          >
            {y2033Saves ? (
              <ArrowDownRight className="h-3.5 w-3.5" />
            ) : (
              <ArrowUpRight className="h-3.5 w-3.5" />
            )}
            {formatBRL(kpis.delta_2033_vs_legado)} ({formatPct(kpis.delta_2033_vs_legado_pct, true)})
          </span>
        </div>
      </div>

      {/* Card 4: Conformidade & Regime Recomendado */}
      <div className="rounded-2xl border border-emerald-500/30 bg-gradient-to-br from-slate-900 to-emerald-950/40 p-5 shadow-lg shadow-black/20">
        <div className="flex items-center justify-between">
          <span className="text-xs font-semibold uppercase tracking-wider text-emerald-300/90">
            Conformidade &amp; Regime
          </span>
          {kpis.itens_inconsistentes > 0 ? (
            <div className="rounded-lg bg-rose-500/15 p-2 text-rose-400">
              <AlertTriangle className="h-4 w-4" />
            </div>
          ) : (
            <div className="rounded-lg bg-emerald-500/15 p-2 text-emerald-400">
              <CheckCircle2 className="h-4 w-4" />
            </div>
          )}
        </div>
        <div className="mt-3 flex items-baseline justify-between gap-2">
          <p className="text-2xl font-bold tracking-tight text-emerald-300 tabular-nums">
            {formatPct(kpis.taxa_conformidade_pct)}
          </p>
          <span className="text-xs font-medium text-slate-300 tabular-nums">
            {kpis.itens_calculados}/{kpis.total_itens} válidos •{' '}
            <span className={kpis.itens_inconsistentes > 0 ? 'font-bold text-rose-400' : 'text-emerald-400'}>
              {kpis.itens_inconsistentes} erro(s)
            </span>
          </span>
        </div>
        <div className="mt-2.5 flex items-center justify-between border-t border-emerald-500/20 pt-2.5 text-xs">
          <span className="text-slate-400">Ideal ({comp.ano_referencia})</span>
          <span className="font-semibold text-emerald-300">
            {regimeLabel(comp.regime_recomendado_ano_ref)}
          </span>
        </div>
      </div>
    </section>
  );
}
