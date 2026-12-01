import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AlertOctagon, BarChart3, CheckCircle2, Wrench } from 'lucide-react';
import type { AggregatedError, TopImpactedGroup } from '../types';
import { formatBRL, formatPct } from '../utils/format';

interface TopImpactedChartProps {
  topImpacted: TopImpactedGroup[];
  errors: AggregatedError[];
}

interface BarTooltipPayload {
  payload: TopImpactedGroup & { shortLabel: string };
}

function CustomNcmTooltip({
  active,
  payload,
}: {
  active?: boolean;
  payload?: BarTooltipPayload[];
}) {
  if (!active || !payload || payload.length === 0) return null;
  const g = payload[0].payload;
  const saves = g.delta_2033 <= 0;

  return (
    <div className="w-72 rounded-xl border border-slate-700 bg-slate-950/95 p-3.5 text-xs shadow-2xl">
      <div className="flex items-center justify-between gap-2">
        <span className="font-mono font-bold text-emerald-300">
          {g.tipo_codigo} {g.codigo}
        </span>
        <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-slate-300">
          {g.setor}
        </span>
      </div>
      <p className="mt-1 font-semibold text-slate-100">{g.descricao}</p>
      <p className="mt-0.5 text-[11px] text-slate-400">{g.beneficio}</p>

      <div className="mt-2.5 space-y-1 border-t border-slate-800 pt-2 tabular-nums">
        <div className="flex justify-between">
          <span className="text-slate-400">Base Auditada</span>
          <span className="text-slate-200">{formatBRL(g.base_calculo_total)}</span>
        </div>
        <div className="flex justify-between">
          <span className="text-slate-400">Carga Legada Plena</span>
          <span className="text-slate-200">{formatBRL(g.carga_legado_pleno)}</span>
        </div>
        <div className="flex justify-between">
          <span className="text-slate-400">Projeção IVA 2033</span>
          <span className="font-semibold text-slate-100">{formatBRL(g.carga_2033)}</span>
        </div>
        <div className="flex justify-between border-t border-slate-800 pt-1">
          <span className="text-slate-400">Delta 2033</span>
          <span className={saves ? 'font-bold text-emerald-400' : 'font-bold text-rose-400'}>
            {formatBRL(g.delta_2033)} ({formatPct(g.delta_2033_pct, true)})
          </span>
        </div>
      </div>
    </div>
  );
}

export function TopImpactedChart({ topImpacted, errors }: TopImpactedChartProps) {
  const chartData = topImpacted.slice(0, 8).map((g) => ({
    ...g,
    shortLabel: `${g.codigo} (${g.setor.slice(0, 12)})`,
  }));

  return (
    <section className="grid grid-cols-1 gap-4 lg:grid-cols-12">
      {/* Top Impacted NCM/NBS BarChart */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 shadow-xl shadow-black/20 lg:col-span-7">
        <div className="mb-4 flex items-center justify-between gap-2">
          <div>
            <div className="flex items-center gap-2">
              <BarChart3 className="h-4 w-4 text-emerald-400" />
              <h3 className="text-base font-bold text-slate-100">
                Top NCM / NBS Mais Impactados em 2033
              </h3>
            </div>
            <p className="mt-0.5 text-xs text-slate-400">
              Variação financeira (R$) no IVA Dual pleno vs carga legada — verde = economia, vermelho = aumento.
            </p>
          </div>
        </div>

        {chartData.length === 0 ? (
          <div className="flex h-64 items-center justify-center rounded-xl border border-slate-800 bg-slate-950/60 text-xs text-slate-400">
            Nenhum item válido disponível para o ranking de impacto.
          </div>
        ) : (
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={chartData}
                layout="vertical"
                margin={{ top: 4, right: 20, left: 10, bottom: 4 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" horizontal={false} />
                <XAxis
                  type="number"
                  stroke="#94a3b8"
                  tick={{ fill: '#94a3b8', fontSize: 11 }}
                  tickFormatter={(v: number) =>
                    Math.abs(v) >= 1000 ? `${(v / 1000).toFixed(0)}k` : `${v}`
                  }
                />
                <YAxis
                  type="category"
                  dataKey="shortLabel"
                  width={132}
                  stroke="#94a3b8"
                  tick={{ fill: '#cbd5e1', fontSize: 11, fontFamily: 'monospace' }}
                />
                <ReferenceLine x={0} stroke="#475569" strokeWidth={1.5} />
                <Tooltip content={<CustomNcmTooltip />} />
                <Bar dataKey="delta_2033" name="Delta 2033 (R$)" radius={[4, 4, 4, 4]}>
                  {chartData.map((entry) => (
                    <Cell
                      key={`${entry.tipo_codigo}-${entry.codigo}`}
                      fill={entry.delta_2033 <= 0 ? '#10b981' : '#f43f5e'}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      {/* Diagnósticos RFB (REG-* / VSN-*) */}
      <div className="flex flex-col rounded-2xl border border-slate-800 bg-slate-900/85 p-5 shadow-xl shadow-black/20 lg:col-span-5">
        <div className="mb-3.5 flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <AlertOctagon className="h-4 w-4 text-rose-400" />
            <h3 className="text-base font-bold text-slate-100">
              Inconsistências RFB &amp; Remediação
            </h3>
          </div>
          <span className="rounded-full bg-slate-800 px-2.5 py-0.5 font-mono text-[11px] font-semibold text-slate-300">
            {errors.length} regra(s)
          </span>
        </div>

        {errors.length === 0 ? (
          <div className="flex flex-1 flex-col items-center justify-center rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-6 text-center">
            <CheckCircle2 className="mb-2 h-8 w-8 text-emerald-400" />
            <p className="text-sm font-bold text-emerald-300">100% em Conformidade Fiscal</p>
            <p className="mt-1 text-xs text-slate-300">
              Nenhuma divergência REG-* ou VSN-* encontrada nos documentos auditados.
            </p>
          </div>
        ) : (
          <div className="flex-1 space-y-3 overflow-y-auto pr-1 max-h-72">
            {errors.map((err) => {
              const isErr = err.severidade === 'ERRO';
              return (
                <div
                  key={err.codigo}
                  className={`rounded-xl border p-3.5 ${
                    isErr
                      ? 'border-rose-500/35 bg-rose-950/25'
                      : 'border-amber-500/35 bg-amber-950/20'
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span
                      className={`inline-flex items-center rounded-md px-2 py-0.5 font-mono text-[11px] font-bold ${
                        isErr
                          ? 'bg-rose-500/20 text-rose-300'
                          : 'bg-amber-500/20 text-amber-300'
                      }`}
                    >
                      {err.codigo} • {err.severidade}
                    </span>
                    <span className="font-mono text-[11px] text-slate-400">
                      {err.ocorrencias}x • {err.itens_afetados.slice(0, 2).join(', ')}
                    </span>
                  </div>
                  <p className="mt-2 text-xs text-slate-200">{err.mensagem_padrao}</p>
                  <div className="mt-2 flex items-start gap-1.5 rounded-lg bg-slate-950/75 p-2 text-[11px] text-emerald-300">
                    <Wrench className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-400" />
                    <span>{err.remediacao}</span>
                  </div>
                  {err.fundamentacao && (
                    <p className="mt-1.5 text-[10px] text-slate-500">{err.fundamentacao}</p>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </section>
  );
}
