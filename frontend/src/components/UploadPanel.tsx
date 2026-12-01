import { useRef, useState } from 'react';
import {
  FileCode2,
  FileSpreadsheet,
  FolderArchive,
  Loader2,
  Play,
  SlidersHorizontal,
  UploadCloud,
} from 'lucide-react';
import type { EngineMode, RegimeTributario, SampleFileInfo } from '../types';
import { formatBytes } from '../utils/format';

interface UploadPanelProps {
  samples: SampleFileInfo[];
  ano: number;
  regimePadrao: RegimeTributario;
  rfbMode: EngineMode;
  loading: boolean;
  loadingLabel: string | null;
  onAnoChange: (ano: number) => void;
  onRegimeChange: (regime: RegimeTributario) => void;
  onModeChange: (mode: EngineMode) => void;
  onUploadFile: (file: File) => void;
  onRunSample: (sampleName: string) => void;
}

const YEARS = [2026, 2027, 2028, 2029, 2030, 2031, 2032, 2033];

function formatIcon(formato: string) {
  if (formato === 'XML') return <FileCode2 className="h-4 w-4 text-sky-400" />;
  if (formato === 'ZIP') return <FolderArchive className="h-4 w-4 text-amber-400" />;
  return <FileSpreadsheet className="h-4 w-4 text-emerald-400" />;
}

export function UploadPanel({
  samples,
  ano,
  regimePadrao,
  rfbMode,
  loading,
  loadingLabel,
  onAnoChange,
  onRegimeChange,
  onModeChange,
  onUploadFile,
  onRunSample,
}: UploadPanelProps) {
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef<HTMLInputElement | null>(null);

  const handleFiles = (files: FileList | null) => {
    if (!files || files.length === 0 || loading) return;
    onUploadFile(files[0]);
  };

  return (
    <section className="rounded-2xl border border-slate-800 bg-slate-900/75 p-5 shadow-xl shadow-black/20">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-sm font-bold uppercase tracking-wider text-emerald-400">
            Ingestão de Lote Fiscal &amp; Parâmetros de Simulação
          </h2>
          <p className="mt-0.5 text-xs text-slate-400">
            Envie XMLs (NF-e 55, NFC-e 65, NFS-e 91), pacotes .zip ou planilhas .csv/.xlsx — ou rode uma amostra oficial em 1 clique.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <div className="flex items-center gap-1.5 rounded-xl border border-slate-800 bg-slate-950/90 px-2.5 py-1.5">
            <SlidersHorizontal className="h-3.5 w-3.5 text-slate-400" />
            <label htmlFor="ano-select" className="text-[11px] font-medium text-slate-400">
              Ano Base
            </label>
            <select
              id="ano-select"
              value={ano}
              onChange={(e) => onAnoChange(Number(e.target.value))}
              className="bg-transparent font-mono text-xs font-bold text-emerald-300 focus:outline-none"
            >
              {YEARS.map((y) => (
                <option key={y} value={y} className="bg-slate-900 text-slate-100">
                  {y}
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-center gap-1.5 rounded-xl border border-slate-800 bg-slate-950/90 px-2.5 py-1.5">
            <label htmlFor="regime-select" className="text-[11px] font-medium text-slate-400">
              Regime
            </label>
            <select
              id="regime-select"
              value={regimePadrao}
              onChange={(e) => onRegimeChange(e.target.value as RegimeTributario)}
              className="bg-transparent text-xs font-semibold text-slate-200 focus:outline-none"
            >
              <option value="regime_geral" className="bg-slate-900">
                Regime Geral
              </option>
              <option value="simples_nacional" className="bg-slate-900">
                Simples Nacional
              </option>
            </select>
          </div>

          <div className="flex items-center gap-1.5 rounded-xl border border-slate-800 bg-slate-950/90 px-2.5 py-1.5">
            <label htmlFor="mode-select" className="text-[11px] font-medium text-slate-400">
              Motor
            </label>
            <select
              id="mode-select"
              value={rfbMode}
              onChange={(e) => onModeChange(e.target.value as EngineMode)}
              className="bg-transparent font-mono text-xs font-semibold text-slate-200 focus:outline-none"
            >
              <option value="auto" className="bg-slate-900">
                Automático (auto)
              </option>
              <option value="sandbox" className="bg-slate-900">
                Sandbox (local)
              </option>
              <option value="live" className="bg-slate-900">
                RFB Ao Vivo (live)
              </option>
            </select>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        {/* Dropzone */}
        <div
          role="button"
          tabIndex={0}
          onClick={() => !loading && inputRef.current?.click()}
          onKeyDown={(e) => {
            if ((e.key === 'Enter' || e.key === ' ') && !loading) {
              inputRef.current?.click();
            }
          }}
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragging(false);
            handleFiles(e.dataTransfer.files);
          }}
          className={`flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-5 py-6 text-center transition-all lg:col-span-5 ${
            dragging
              ? 'border-emerald-400 bg-emerald-500/10 shadow-inner shadow-emerald-500/20'
              : 'border-slate-700 bg-slate-950/60 hover:border-emerald-500/60 hover:bg-slate-950'
          } ${loading ? 'pointer-events-none opacity-60' : ''}`}
        >
          <input
            ref={inputRef}
            type="file"
            accept=".xml,.zip,.csv,.xlsx"
            className="hidden"
            onChange={(e) => {
              handleFiles(e.target.files);
              e.target.value = '';
            }}
          />
          {loading ? (
            <>
              <Loader2 className="mb-2.5 h-8 w-8 animate-spin text-emerald-400" />
              <p className="text-sm font-semibold text-slate-100">
                {loadingLabel || 'Auditando lote fiscal...'}
              </p>
              <p className="mt-1 text-xs text-slate-400">
                Calculando CBS, IBS, IS e curva constitucional 2026–2033
              </p>
            </>
          ) : (
            <>
              <div className="mb-2.5 flex h-11 w-11 items-center justify-center rounded-xl bg-emerald-500/10 text-emerald-400 ring-1 ring-emerald-500/25">
                <UploadCloud className="h-5 w-5" />
              </div>
              <p className="text-sm font-semibold text-slate-100">
                Arraste um arquivo ou clique para selecionar
              </p>
              <p className="mt-1 text-xs text-slate-400">
                Suporta <span className="font-mono text-slate-300">.xml</span> (NF-e/NFC-e/NFS-e),{' '}
                <span className="font-mono text-slate-300">.zip</span>,{' '}
                <span className="font-mono text-slate-300">.csv</span> e{' '}
                <span className="font-mono text-slate-300">.xlsx</span>
              </p>
            </>
          )}
        </div>

        {/* 1-Click Sample Buttons */}
        <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:col-span-7">
          {samples.map((sample) => (
            <button
              key={sample.name}
              type="button"
              disabled={loading}
              onClick={() => onRunSample(sample.name)}
              className="group flex flex-col justify-between rounded-xl border border-slate-800 bg-slate-950/75 p-3.5 text-left transition-all hover:border-emerald-500/50 hover:bg-slate-900 disabled:cursor-not-allowed disabled:opacity-60"
            >
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-2">
                  {formatIcon(sample.formato)}
                  <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] font-bold text-slate-300">
                    {sample.formato}
                  </span>
                  <span className="font-mono text-[10px] text-slate-500">
                    {formatBytes(sample.tamanho_bytes)}
                  </span>
                </div>
                <span className="inline-flex items-center gap-1 rounded-lg bg-emerald-500/10 px-2 py-0.5 text-[11px] font-semibold text-emerald-300 transition-colors group-hover:bg-emerald-500 group-hover:text-slate-950">
                  <Play className="h-3 w-3 fill-current" />
                  Auditar
                </span>
              </div>
              <div className="mt-2">
                <p className="text-xs font-bold text-slate-100 line-clamp-1">{sample.titulo}</p>
                <p className="mt-0.5 text-[11px] text-slate-400 line-clamp-2">{sample.destaque}</p>
              </div>
            </button>
          ))}
        </div>
      </div>
    </section>
  );
}
