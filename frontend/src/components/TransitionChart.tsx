import { useState } from 'react';
import {
  Bar,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Award, ChevronDown, ChevronUp, TrendingUp } from 'lucide-react';
import type { RegimeComparisonSummary, TransitionYearMetrics } from '../types';
import { formatBRL, formatPct, regimeLabel } from '../utils/format';

interface TransitionChartProps {
  curve: TransitionYearMetrics[];
  comparison: RegimeComparisonSummary;
}

interface TooltipPayloadItem {
  payload: TransitionYearMetrics;
}

function CustomTransitionTooltip({
  active,
  payload,
}: {
  active?: boolean;
  payload?: TooltipPayloadItem[];
}) {
  if (!active || !payload || payload.length === 0) return null;
  const row = payload[0].payload;
  const saves = row.delta_vs_legado <= 0;

  return (
    <div className="w-72 rounded-xl border border-slate-700 bg-slate-950/95 p-3.5 text-xs shadow-2xl">
      <div className="mb-2 flex items-center justify-between border-b border-slate-800 pb-2">
        <span className="font-mono text-sm font-bold text-slate-100">Exercício {row.ano}</span>
        <span className="rounded bg-slate-800 px-2 py-0.5 font-mono text-[11px] font-semibold text-emerald-300 tabular-nums">
          Alíq. {formatPct(row.aliquota_efetiva_regime_geral_pct)}
        </span>
      </div>
      <p className="mb-2.5 text-[11px] text-slate-400">{row.fase}</p>

      <div className="space-y-1 tabular-nums">
        <div className="flex justify-between">
          <span className="text-slate-400">Legado Residual (PIS/COFINS/ICMS/ISS)</span>
          <span className="font-medium text-slate-300">{formatBRL(row.carga_legado_residual)}</span>
        </div>
        <div className="flex justify-between">
          <span className="text-emerald-400">CBS (Federal)</span>
          <span className="font-medium text-emerald-300">{formatBRL(row.carga_cbs)}</span>
        </div>
        <div className="flex justify-between">
          <span className="text-sky-400">IBS (UF + Municipal)</span>
          <span className="font-medium text-sky-300">{formatBRL(row.carga_ibs_total)}</span>
        </div>
        <div className="flex justify-between">
          <span className="text-amber-400">Imposto Seletivo (IS)</span>
          <span className="font-medium text-amber-300">{formatBRL(row.carga_is)}</span>
        </div>
        {row.valor_compensado_2026 > 0 && (
          <div className="flex justify-between text-emerald-300">
            <span>Compensação Ano-Teste 2026</span>
            <span>-{formatBRL(row.valor_compensado_2026)}</span>
          </div>
        )}
        <div className="mt-1.5 flex justify-between border-t border-slate-800 pt-1.5 font-bold text-slate-100">
          <span>Total Regime Geral</span>
          <span>{formatBRL(row.carga_total_regime_geral)}</span>
        </div>
        <div className="flex justify-between text-violet-300">
          <span>Simples Nacional (DAS)</span>
          <span>{formatBRL(row.carga_simples_das)}</span>
        </div>
        <div className="flex justify-between">
          <span className="text-slate-400">Delta vs Legado Pleno</span>
          <span className={saves ? 'font-bold text-emerald-400' : 'font-bold text-rose-400'}>
            {formatBRL(row.delta_vs_legado)} ({formatPct(row.delta_vs_legado_pct, true)})
          </span>
        </div>
      </div>
    </div>
  );
}

export function TransitionChart({ curve, comparison }: TransitionChartProps) {
  const [showScheduleTable, setShowScheduleTable] = useState(false);

  return (
    <section className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 shadow-xl shadow-black/20">
      <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <TrendingUp className="h-4 w-4 text-emerald-400" />
            <h3 className="text-base font-bold text-slate-100">
              Curva Constitucional de Transição Tributária (2026–2033)
            </h3>
          </div>
          <p className="mt-0.5 text-xs text-slate-400">
            Composição anual (EC 132/2023 &amp; LC 214/2025): transição de PIS/COFINS/ICMS/ISS para CBS, IBS e Imposto Seletivo vs Simples Nacional.
          </p>
        </div>

        <button
          type="button"
          onClick={() => setShowScheduleTable((v) => !v)}
          className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs font-semibold text-slate-300 transition hover:border-emerald-500/50 hover:text-emerald-300"
        >
          {showScheduleTable ? (
            <>
              <ChevronUp className="h-3.5 w-3.5" /> Ocultar Tabela Anual
            </>
          ) : (
            <>
              <ChevronDown className="h-3.5 w-3.5" /> Ver Cronograma 2026–2033
            </>
          )}
        </button>
      </div>

      <div className="h-80 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={curve} margin={{ top: 10, right: 16, left: 6, bottom: 4 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
            <XAxis
              dataKey="ano"
              stroke="#94a3b8"
              tick={{ fill: '#cbd5e1', fontSize: 12, fontWeight: 600 }}
              axisLine={{ stroke: '#334155' }}
            />
            <YAxis
              stroke="#94a3b8"
              tick={{ fill: '#94a3b8', fontSize: 11 }}
              tickFormatter={(v: number) =>
                v >= 1000 ? `R$${(v / 1000).toFixed(0)}k` : `R$${v}`
              }
              axisLine={false}
              tickLine={false}
            />
            <Tooltip content={<CustomTransitionTooltip />} />
            <Legend
              wrapperStyle={{ fontSize: '12px', paddingTop: '10px' }}
              iconType="circle"
            />
            <Bar
              dataKey="carga_legado_residual"
              name="Legado Residual"
              stackId="iva"
              fill="#64748b"
              radius={[0, 0, 0, 0]}
            />
            <Bar
              dataKey="carga_cbs"
              name="CBS (Federal)"
              stackId="iva"
              fill="#10b981"
            />
            <Bar
              dataKey="carga_ibs_total"
              name="IBS (UF + Mun)"
              stackId="iva"
              fill="#38bdf8"
            />
            <Bar
              dataKey="carga_is"
              name="Imposto Seletivo"
              stackId="iva"
              fill="#f59e0b"
              radius={[4, 4, 0, 0]}
            />
            <Line
              type="monotone"
              dataKey="carga_total_regime_geral"
              name="Carga Líquida Regime Geral"
              stroke="#f8fafc"
              strokeWidth={2.5}
              dot={{ r: 3.5, fill: '#f8fafc' }}
            />
            <Line
              type="monotone"
              dataKey="carga_simples_das"
              name="Simples Nacional (DAS)"
              stroke="#a78bfa"
              strokeWidth={2}
              strokeDasharray="5 4"
              dot={{ r: 3, fill: '#a78bfa' }}
            />
          </ComposedChart>
        </ResponsiveContainer>
      </div>

      {/* Comparativo Regime Geral vs Simples Nacional */}
      <div className="mt-5 grid grid-cols-1 gap-3 md:grid-cols-3">
        {(
          [
            {
              key: 'regime_geral' as const,
              title: 'Regime Geral (IVA Dual)',
              anoVal: comparison.carga_ano_ref_regime_geral,
              acumVal: comparison.carga_acumulada_2026_2033_regime_geral,
            },
            {
              key: 'simples_nacional' as const,
              title: 'Simples Nacional (DAS Integral)',
              anoVal: comparison.carga_ano_ref_simples_das,
              acumVal: comparison.carga_acumulada_2026_2033_simples_das,
            },
            {
              key: 'simples_hibrido' as const,
              title: 'Simples Híbrido (IBS/CBS por fora)',
              anoVal: comparison.carga_ano_ref_simples_hibrido,
              acumVal: comparison.carga_acumulada_2026_2033_simples_hibrido,
            },
          ] as const
        ).map((opt) => {
          const isRec = comparison.regime_recomendado_ano_ref === opt.key;
          return (
            <div
              key={opt.key}
              className={`rounded-xl border p-3.5 ${
                isRec
                  ? 'border-emerald-500/50 bg-emerald-500/10'
                  : 'border-slate-800 bg-slate-950/70'
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-semibold text-slate-300">{opt.title}</span>
                {isRec && (
                  <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/20 px-2 py-0.5 text-[10px] font-bold text-emerald-300">
                    <Award className="h-3 w-3" /> Recomendado
                  </span>
                )}
              </div>
              <p className="mt-1.5 text-lg font-bold text-slate-50 tabular-nums">
                {formatBRL(opt.anoVal)}
                <span className="ml-1.5 text-[11px] font-normal text-slate-400">
                  em {comparison.ano_referencia}
                </span>
              </p>
              <p className="mt-0.5 text-[11px] text-slate-400 tabular-nums">
                Acumulado 2026–2033:{' '}
                <span className="font-semibold text-slate-200">{formatBRL(opt.acumVal)}</span>
              </p>
            </div>
          );
        })}
      </div>

      <p className="mt-3 rounded-xl border border-slate-800 bg-slate-950/60 px-3.5 py-2.5 text-xs text-slate-300">
        <strong className="text-emerald-400">
          Insight Estratégico ({regimeLabel(comparison.regime_recomendado_ano_ref)}):
        </strong>{' '}
        {comparison.justificativa} Economia acumulada estimada no ciclo 2026–2033:{' '}
        <strong className="text-emerald-300 tabular-nums">
          {formatBRL(comparison.economia_acumulada_2026_2033)}
        </strong>
        .
      </p>

      {showScheduleTable && (
        <div className="mt-4 overflow-x-auto rounded-xl border border-slate-800">
          <table className="w-full text-left text-xs tabular-nums">
            <thead className="bg-slate-950 text-[11px] uppercase tracking-wider text-slate-400">
              <tr>
                <th className="px-3 py-2.5">Ano</th>
                <th className="px-3 py-2.5">Fase</th>
                <th className="px-3 py-2.5 text-right">Legado Res.</th>
                <th className="px-3 py-2.5 text-right">CBS</th>
                <th className="px-3 py-2.5 text-right">IBS</th>
                <th className="px-3 py-2.5 text-right">IS</th>
                <th className="px-3 py-2.5 text-right">Total RG</th>
                <th className="px-3 py-2.5 text-right">Alíq. %</th>
                <th className="px-3 py-2.5 text-right">Delta vs Legado</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {curve.map((row) => (
                <tr key={row.ano} className="hover:bg-slate-800/40">
                  <td className="px-3 py-2 font-mono font-bold text-slate-100">{row.ano}</td>
                  <td className="px-3 py-2 text-slate-300">{row.fase}</td>
                  <td className="px-3 py-2 text-right text-slate-300">
                    {formatBRL(row.carga_legado_residual)}
                  </td>
                  <td className="px-3 py-2 text-right text-emerald-300">
                    {formatBRL(row.carga_cbs)}
                  </td>
                  <td className="px-3 py-2 text-right text-sky-300">
                    {formatBRL(row.carga_ibs_total)}
                  </td>
                  <td className="px-3 py-2 text-right text-amber-300">
                    {formatBRL(row.carga_is)}
                  </td>
                  <td className="px-3 py-2 text-right font-bold text-slate-100">
                    {formatBRL(row.carga_total_regime_geral)}
                  </td>
                  <td className="px-3 py-2 text-right text-slate-300">
                    {formatPct(row.aliquota_efetiva_regime_geral_pct)}
                  </td>
                  <td
                    className={`px-3 py-2 text-right font-semibold ${
                      row.delta_vs_legado <= 0 ? 'text-emerald-400' : 'text-rose-400'
                    }`}
                  >
                    {formatBRL(row.delta_vs_legado)} ({formatPct(row.delta_vs_legado_pct, true)})
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
