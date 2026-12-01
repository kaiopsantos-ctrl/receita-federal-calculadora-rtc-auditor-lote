import { Fragment, useMemo, useState } from 'react';
import {
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Search,
  Wrench,
} from 'lucide-react';
import type { AuditItemResult } from '../types';
import { formatBRL, formatPct } from '../utils/format';

interface AuditTableProps {
  items: AuditItemResult[];
  anoReferencia: number;
}

type FilterMode = 'todos' | 'calculados' | 'inconsistencias';

export function AuditTable({ items, anoReferencia }: AuditTableProps) {
  const [filter, setFilter] = useState<FilterMode>('todos');
  const [query, setQuery] = useState('');
  const [expandedKey, setExpandedKey] = useState<string | null>(null);

  const counts = useMemo(() => {
    const inconsistencias = items.filter((i) => i.estado_item === 'INCONSISTENCIA_ENTRADA').length;
    return {
      todos: items.length,
      calculados: items.length - inconsistencias,
      inconsistencias,
    };
  }, [items]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return items.filter((res) => {
      if (filter === 'calculados' && res.estado_item === 'INCONSISTENCIA_ENTRADA') return false;
      if (filter === 'inconsistencias' && res.estado_item !== 'INCONSISTENCIA_ENTRADA') return false;
      if (!q) return true;
      const it = res.item;
      const haystack = [
        it.documento,
        it.descricao,
        it.setor,
        it.ncm ?? '',
        it.nbs ?? '',
        it.cst,
        it.c_class_trib,
        it.c_ativ_sn ?? '',
        ...res.erros.map((e) => `${e.codigo} ${e.mensagem}`),
        ...res.alertas.map((a) => `${a.codigo} ${a.mensagem}`),
      ]
        .join(' ')
        .toLowerCase();
      return haystack.includes(q);
    });
  }, [items, filter, query]);

  return (
    <section className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 shadow-xl shadow-black/20">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-base font-bold text-slate-100">
            Auditoria Itemizada &amp; Memória de Cálculo RFB
          </h3>
          <p className="mt-0.5 text-xs text-slate-400">
            Clique em qualquer linha para inspecionar a memória de cálculo LC 214/2025 e dicas de remediação REG-*/VSN-*.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <div className="inline-flex rounded-xl border border-slate-800 bg-slate-950 p-1">
            {(
              [
                { id: 'todos' as const, label: `Todos (${counts.todos})` },
                { id: 'calculados' as const, label: `Calculados (${counts.calculados})` },
                { id: 'inconsistencias' as const, label: `Inconsistências (${counts.inconsistencias})` },
              ] as const
            ).map((tab) => (
              <button
                key={tab.id}
                type="button"
                onClick={() => setFilter(tab.id)}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  filter === tab.id
                    ? 'bg-emerald-500 text-slate-950 shadow'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>

          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-500" />
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Filtrar doc, NCM/NBS, REG-011..."
              className="w-60 rounded-xl border border-slate-800 bg-slate-950 py-1.5 pl-8 pr-3 text-xs text-slate-100 placeholder:text-slate-500 focus:border-emerald-500/60 focus:outline-none"
            />
          </div>
        </div>
      </div>

      <div className="overflow-x-auto rounded-xl border border-slate-800">
        <table className="w-full text-left text-xs tabular-nums">
          <thead className="bg-slate-950 text-[11px] uppercase tracking-wider text-slate-400">
            <tr>
              <th className="w-8 px-2 py-3" />
              <th className="px-3 py-3">Documento</th>
              <th className="px-3 py-3">Item / Setor / Benefício</th>
              <th className="px-3 py-3">NCM/NBS &amp; Class.</th>
              <th className="px-3 py-3">Status</th>
              <th className="px-3 py-3 text-right">Base</th>
              <th className="px-3 py-3 text-right">Legado</th>
              <th className="px-3 py-3 text-right">Ano {anoReferencia}</th>
              <th className="px-3 py-3 text-right">IVA 2033</th>
              <th className="px-3 py-3 text-right">Delta 2033</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/75">
            {filtered.length === 0 ? (
              <tr>
                <td colSpan={10} className="px-4 py-8 text-center text-slate-400">
                  Nenhum registro corresponde aos filtros selecionados.
                </td>
              </tr>
            ) : (
              filtered.map((res, idx) => {
                const it = res.item;
                const t = res.tributos;
                const rowKey = `${it.documento}-${it.numero_item}-${idx}`;
                const isOpen = expandedKey === rowKey;
                const isErr = res.estado_item === 'INCONSISTENCIA_ENTRADA';
                const isAlert = res.estado_item === 'ALERTA';
                const saves2033 = t.delta_2033_vs_legado <= 0;

                return (
                  <Fragment key={rowKey}>
                    <tr
                      onClick={() => setExpandedKey(isOpen ? null : rowKey)}
                      className={`cursor-pointer transition-colors ${
                        isErr
                          ? 'bg-rose-950/15 hover:bg-rose-950/30'
                          : 'hover:bg-slate-800/45'
                      }`}
                    >
                      <td className="px-2 py-3 text-center text-slate-500">
                        {isOpen ? (
                          <ChevronDown className="mx-auto h-4 w-4 text-emerald-400" />
                        ) : (
                          <ChevronRight className="mx-auto h-4 w-4" />
                        )}
                      </td>
                      <td className="px-3 py-3">
                        <div className="font-mono font-semibold text-slate-100">{it.documento}</div>
                        <div className="font-mono text-[10px] text-slate-500">
                          Item #{it.numero_item} • Mod {it.tipo_documento} • {it.uf}
                        </div>
                      </td>
                      <td className="px-3 py-3">
                        <div className="font-semibold text-slate-100">{it.descricao}</div>
                        <div className="mt-0.5 flex flex-wrap items-center gap-1.5 text-[11px] text-slate-400">
                          <span>{it.setor}</span>
                          <span>•</span>
                          <span>{t.beneficio_descricao}</span>
                          {it.imposto_seletivo && (
                            <span className="rounded bg-amber-500/15 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-amber-300">
                              IS {formatPct(t.aliquota_is_pct)}
                            </span>
                          )}
                        </div>
                        {[...res.erros, ...res.alertas].length > 0 && (
                          <div className="mt-1 flex flex-wrap gap-1">
                            {[...res.erros, ...res.alertas].map((d) => (
                              <span
                                key={`${rowKey}-${d.codigo}`}
                                className={`rounded px-1.5 py-0.5 font-mono text-[10px] font-bold ${
                                  d.severidade === 'ERRO'
                                    ? 'bg-rose-500/20 text-rose-300'
                                    : 'bg-amber-500/20 text-amber-300'
                                }`}
                              >
                                {d.codigo}
                              </span>
                            ))}
                          </div>
                        )}
                      </td>
                      <td className="px-3 py-3 font-mono">
                        <div className="text-slate-200">{it.ncm ?? it.nbs ?? '—'}</div>
                        <div className="text-[10px] text-slate-500">
                          CST {it.cst} / {it.c_class_trib}
                        </div>
                      </td>
                      <td className="px-3 py-3">
                        {isErr ? (
                          <span className="inline-flex items-center gap-1 rounded-full border border-rose-500/40 bg-rose-500/15 px-2.5 py-0.5 text-[10px] font-bold text-rose-300">
                            <AlertCircle className="h-3 w-3" /> Inconsistência
                          </span>
                        ) : isAlert ? (
                          <span className="inline-flex items-center gap-1 rounded-full border border-amber-500/40 bg-amber-500/15 px-2.5 py-0.5 text-[10px] font-bold text-amber-300">
                            <AlertTriangle className="h-3 w-3" /> Alerta
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 rounded-full border border-emerald-500/35 bg-emerald-500/15 px-2.5 py-0.5 text-[10px] font-bold text-emerald-300">
                            <CheckCircle2 className="h-3 w-3" /> Calculado
                          </span>
                        )}
                      </td>
                      <td className="px-3 py-3 text-right font-medium text-slate-200">
                        {formatBRL(t.base_original)}
                      </td>
                      <td className="px-3 py-3 text-right text-slate-300">
                        {isErr ? '—' : formatBRL(t.valor_legado_pleno)}
                      </td>
                      <td className="px-3 py-3 text-right">
                        {isErr ? (
                          <span className="text-slate-500">—</span>
                        ) : (
                          <>
                            <div className="font-semibold text-slate-100">
                              {formatBRL(t.carga_total_ano_ref)}
                            </div>
                            <div className="text-[10px] text-slate-400">
                              {formatPct(t.aliquota_efetiva_ano_ref_pct)}
                            </div>
                          </>
                        )}
                      </td>
                      <td className="px-3 py-3 text-right">
                        {isErr ? (
                          <span className="text-slate-500">—</span>
                        ) : (
                          <>
                            <div className="font-semibold text-slate-100">
                              {formatBRL(t.valor_iva_2033)}
                            </div>
                            <div className="text-[10px] text-slate-400">
                              {formatPct(t.aliquota_efetiva_2033_pct)}
                            </div>
                          </>
                        )}
                      </td>
                      <td className="px-3 py-3 text-right">
                        {isErr ? (
                          <span className="font-mono text-[11px] text-rose-400">Bloqueado</span>
                        ) : (
                          <div
                            className={`font-bold ${
                              saves2033 ? 'text-emerald-400' : 'text-rose-400'
                            }`}
                          >
                            <div>{formatBRL(t.delta_2033_vs_legado)}</div>
                            <div className="text-[10px]">
                              {formatPct(t.delta_2033_vs_legado_pct, true)}
                            </div>
                          </div>
                        )}
                      </td>
                    </tr>

                    {isOpen && (
                      <tr className="bg-slate-950/90">
                        <td colSpan={10} className="px-5 py-4">
                          <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
                            {/* Memória de cálculo */}
                            <div className="lg:col-span-7">
                              <h4 className="mb-2 text-[11px] font-bold uppercase tracking-wider text-emerald-400">
                                Memória de Cálculo Auditável (memoriaCalculo)
                              </h4>
                              <div className="space-y-1.5">
                                {res.memoria_calculo.map((step, sIdx) => (
                                  <div
                                    key={sIdx}
                                    className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-800 bg-slate-900/90 px-3 py-2"
                                  >
                                    <div>
                                      <p className="font-semibold text-slate-200">{step.etapa}</p>
                                      <p className="font-mono text-[11px] text-slate-400">
                                        {step.formula}
                                      </p>
                                      {step.observacao && (
                                        <p className="mt-0.5 text-[10px] text-emerald-300/80">
                                          {step.observacao}
                                        </p>
                                      )}
                                    </div>
                                    <span className="font-mono text-xs font-bold text-slate-100">
                                      {formatBRL(step.valor)}
                                    </span>
                                  </div>
                                ))}
                              </div>
                            </div>

                            {/* Diagnósticos + Comparativo Tributário */}
                            <div className="space-y-3 lg:col-span-5">
                              {[...res.erros, ...res.alertas].length > 0 && (
                                <div>
                                  <h4 className="mb-2 text-[11px] font-bold uppercase tracking-wider text-rose-400">
                                    Diagnósticos &amp; Remediação
                                  </h4>
                                  <div className="space-y-2">
                                    {[...res.erros, ...res.alertas].map((d, dIdx) => (
                                      <div
                                        key={dIdx}
                                        className={`rounded-lg border p-3 ${
                                          d.severidade === 'ERRO'
                                            ? 'border-rose-500/40 bg-rose-950/30'
                                            : 'border-amber-500/40 bg-amber-950/25'
                                        }`}
                                      >
                                        <p className="font-mono text-xs font-bold text-slate-100">
                                          {d.codigo} ({d.severidade})
                                        </p>
                                        <p className="mt-1 text-xs text-slate-300">{d.mensagem}</p>
                                        <p className="mt-1.5 flex items-start gap-1.5 text-[11px] text-emerald-300">
                                          <Wrench className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                                          <span>{d.remediacao}</span>
                                        </p>
                                      </div>
                                    ))}
                                  </div>
                                </div>
                              )}

                              {!isErr && (
                                <div className="rounded-xl border border-slate-800 bg-slate-900/90 p-3.5">
                                  <h4 className="mb-2 text-[11px] font-bold uppercase tracking-wider text-slate-400">
                                    Decomposição Tributária ({anoReferencia})
                                  </h4>
                                  <div className="grid grid-cols-2 gap-2 text-xs">
                                    <div className="rounded-lg bg-slate-950/80 p-2">
                                      <span className="text-[10px] text-slate-400">CBS Federal</span>
                                      <p className="font-mono font-bold text-emerald-300">
                                        {formatBRL(t.valor_cbs)} ({formatPct(t.aliquota_cbs_efetiva_pct)})
                                      </p>
                                    </div>
                                    <div className="rounded-lg bg-slate-950/80 p-2">
                                      <span className="text-[10px] text-slate-400">IBS (UF + Mun)</span>
                                      <p className="font-mono font-bold text-sky-300">
                                        {formatBRL(t.valor_ibs_total)} (
                                        {formatPct(
                                          t.aliquota_ibs_uf_efetiva_pct +
                                            t.aliquota_ibs_mun_efetiva_pct
                                        )}
                                        )
                                      </p>
                                    </div>
                                    <div className="rounded-lg bg-slate-950/80 p-2">
                                      <span className="text-[10px] text-slate-400">
                                        Simples ({t.anexo_simples})
                                      </span>
                                      <p className="font-mono font-bold text-violet-300">
                                        {formatBRL(t.valor_simples_das)} (
                                        {formatPct(t.aliquota_simples_das_pct)})
                                      </p>
                                    </div>
                                    <div className="rounded-lg bg-slate-950/80 p-2">
                                      <span className="text-[10px] text-slate-400">
                                        Simples Híbrido
                                      </span>
                                      <p className="font-mono font-bold text-slate-200">
                                        {formatBRL(t.valor_simples_hibrido)}
                                      </p>
                                    </div>
                                  </div>
                                </div>
                              )}
                            </div>
                          </div>
                        </td>
                      </tr>
                    )}
                  </Fragment>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
