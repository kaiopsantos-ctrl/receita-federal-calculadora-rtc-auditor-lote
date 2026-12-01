import { useCallback, useEffect, useState } from 'react';
import { AlertCircle, Sparkles } from 'lucide-react';
import {
  fetchHealth,
  fetchJobById,
  fetchJobs,
  fetchSamples,
  runSampleAudit,
  uploadAuditFile,
} from './api';
import { AuditTable } from './components/AuditTable';
import { ExportBar } from './components/ExportBar';
import { Header } from './components/Header';
import { KpiCards } from './components/KpiCards';
import { TopImpactedChart } from './components/TopImpactedChart';
import { TransitionChart } from './components/TransitionChart';
import { UploadPanel } from './components/UploadPanel';
import type {
  AuditJobResult,
  AuditJobSummary,
  EngineMode,
  HealthResponse,
  RegimeTributario,
  SampleFileInfo,
} from './types';

export default function App() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [samples, setSamples] = useState<SampleFileInfo[]>([]);
  const [jobs, setJobs] = useState<AuditJobSummary[]>([]);
  const [activeJob, setActiveJob] = useState<AuditJobResult | null>(null);

  const [ano, setAno] = useState<number>(2027);
  const [regimePadrao, setRegimePadrao] = useState<RegimeTributario>('regime_geral');
  const [rfbMode, setRfbMode] = useState<EngineMode>('auto');

  const [loading, setLoading] = useState<boolean>(false);
  const [loadingLabel, setLoadingLabel] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const refreshJobs = useCallback(async () => {
    try {
      const list = await fetchJobs();
      setJobs(list);
    } catch {
      // handled silently on background refresh
    }
  }, []);

  const handleRunSample = useCallback(
    async (
      sampleName: string,
      opts?: { ano?: number; regimePadrao?: RegimeTributario; rfbMode?: EngineMode }
    ) => {
      setErrorMsg(null);
      setLoading(true);
      setLoadingLabel(`Auditando amostra ${sampleName}...`);
      try {
        const result = await runSampleAudit(sampleName, {
          ano: opts?.ano ?? ano,
          regimePadrao: opts?.regimePadrao ?? regimePadrao,
          rfbMode: opts?.rfbMode ?? rfbMode,
        });
        setActiveJob(result);
        await refreshJobs();
      } catch (err) {
        setErrorMsg(err instanceof Error ? err.message : 'Falha ao auditar amostra.');
      } finally {
        setLoading(false);
        setLoadingLabel(null);
      }
    },
    [ano, regimePadrao, rfbMode, refreshJobs]
  );

  const handleUploadFile = useCallback(
    async (file: File) => {
      setErrorMsg(null);
      setLoading(true);
      setLoadingLabel(`Processando ${file.name}...`);
      try {
        const result = await uploadAuditFile(file, { ano, regimePadrao, rfbMode });
        setActiveJob(result);
        await refreshJobs();
      } catch (err) {
        setErrorMsg(err instanceof Error ? err.message : 'Falha no upload e auditoria do arquivo.');
      } finally {
        setLoading(false);
        setLoadingLabel(null);
      }
    },
    [ano, regimePadrao, rfbMode, refreshJobs]
  );

  const handleSelectJob = useCallback(async (jobId: string) => {
    setErrorMsg(null);
    setLoading(true);
    setLoadingLabel('Carregando auditoria selecionada...');
    try {
      const job = await fetchJobById(jobId);
      setActiveJob(job);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Falha ao carregar job.');
    } finally {
      setLoading(false);
      setLoadingLabel(null);
    }
  }, []);

  // Bootstrap inicial: carrega health, amostras e executa o lote padrão se nenhum job existir
  useEffect(() => {
    let cancelled = false;

    async function bootstrap() {
      try {
        const [h, s, existingJobs] = await Promise.all([
          fetchHealth(),
          fetchSamples(),
          fetchJobs(),
        ]);
        if (cancelled) return;
        setHealth(h);
        setSamples(s);
        setJobs(existingJobs);

        if (existingJobs.length > 0) {
          const latest = await fetchJobById(existingJobs[0].job_id);
          if (!cancelled) setActiveJob(latest);
        } else if (s.some((x) => x.name === 'lote_operacoes_2027.csv')) {
          setLoading(true);
          setLoadingLabel('Executando simulação inicial (lote_operacoes_2027.csv)...');
          const initial = await runSampleAudit('lote_operacoes_2027.csv', {
            ano: 2027,
            regimePadrao: 'regime_geral',
            rfbMode: 'auto',
          });
          if (!cancelled) {
            setActiveJob(initial);
            const updated = await fetchJobs();
            if (!cancelled) setJobs(updated);
          }
        }
      } catch (err) {
        if (!cancelled) {
          setErrorMsg(
            err instanceof Error
              ? `API indisponível: ${err.message}. Inicie o backend em http://localhost:8010.`
              : 'Não foi possível conectar à API FastAPI.'
          );
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
          setLoadingLabel(null);
        }
      }
    }

    void bootstrap();
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Header
        health={health}
        activeEngineMode={activeJob?.engine_mode ?? null}
        jobs={jobs}
        activeJobId={activeJob?.job_id ?? null}
        onSelectJob={handleSelectJob}
      />

      <main className="mx-auto max-w-7xl space-y-6 px-4 py-6 sm:px-6 lg:px-8">
        <UploadPanel
          samples={samples}
          ano={ano}
          regimePadrao={regimePadrao}
          rfbMode={rfbMode}
          loading={loading}
          loadingLabel={loadingLabel}
          onAnoChange={setAno}
          onRegimeChange={setRegimePadrao}
          onModeChange={setRfbMode}
          onUploadFile={handleUploadFile}
          onRunSample={(name) => void handleRunSample(name)}
        />

        {errorMsg && (
          <div className="flex items-start gap-3 rounded-2xl border border-rose-500/40 bg-rose-950/30 p-4 text-sm text-rose-200">
            <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-rose-400" />
            <div>
              <p className="font-semibold">Atenção na execução da auditoria</p>
              <p className="mt-0.5 text-xs text-rose-300/90">{errorMsg}</p>
            </div>
          </div>
        )}

        {activeJob ? (
          <>
            <ExportBar job={activeJob} />
            <KpiCards job={activeJob} />
            <TransitionChart
              curve={activeJob.curva_transicao}
              comparison={activeJob.comparativo_regimes}
            />
            <TopImpactedChart
              topImpacted={activeJob.top_impactados}
              errors={activeJob.erros_agregados}
            />
            <AuditTable items={activeJob.itens} anoReferencia={activeJob.ano_referencia} />
          </>
        ) : (
          !loading && (
            <div className="flex flex-col items-center justify-center rounded-2xl border border-slate-800 bg-slate-900/50 px-6 py-16 text-center">
              <Sparkles className="mb-3 h-10 w-10 text-emerald-400" />
              <h2 className="text-lg font-bold text-slate-100">
                Pronto para auditar sua transição tributária 2026–2033
              </h2>
              <p className="mt-1 max-w-lg text-xs text-slate-400">
                Envie um arquivo XML (NF-e/NFC-e/NFS-e), ZIP, CSV ou XLSX acima — ou clique em uma das amostras oficiais para visualizar KPIs, curva constitucional e diagnósticos REG-*/VSN-*.
              </p>
            </div>
          )
        )}
      </main>

      <footer className="mt-10 border-t border-slate-900 py-6 text-center text-xs text-slate-500">
        Auditor Fiscal em Lote RFB RTC • EC 132/2023, LC 214/2025 &amp; NT 2026.005 • Motor Híbrido (RFB Ao Vivo / Sandbox Determinístico)
      </footer>
    </div>
  );
}
