import type {
  AuditJobResult,
  AuditJobSummary,
  EngineMode,
  HealthResponse,
  RegimeTributario,
  SampleFileInfo,
} from './types';

async function handleJson<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = `Erro HTTP ${res.status}`;
    try {
      const body = await res.json();
      if (body?.detail) {
        detail = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail);
      }
    } catch {
      // ignore non-json error bodies
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export async function fetchHealth(): Promise<HealthResponse> {
  const res = await fetch('/api/health');
  return handleJson<HealthResponse>(res);
}

export async function fetchSamples(): Promise<SampleFileInfo[]> {
  const res = await fetch('/api/samples');
  return handleJson<SampleFileInfo[]>(res);
}

export async function fetchJobs(): Promise<AuditJobSummary[]> {
  const res = await fetch('/api/audit/jobs');
  return handleJson<AuditJobSummary[]>(res);
}

export async function fetchJobById(jobId: string): Promise<AuditJobResult> {
  const res = await fetch(`/api/audit/jobs/${encodeURIComponent(jobId)}`);
  return handleJson<AuditJobResult>(res);
}

export async function runSampleAudit(
  sampleName: string,
  options: { ano: number; regimePadrao: RegimeTributario; rfbMode: EngineMode }
): Promise<AuditJobResult> {
  const params = new URLSearchParams({
    ano: String(options.ano),
    regime_padrao: options.regimePadrao,
    rfb_mode: options.rfbMode,
  });
  const res = await fetch(`/api/audit/sample/${encodeURIComponent(sampleName)}?${params}`, {
    method: 'POST',
  });
  return handleJson<AuditJobResult>(res);
}

export async function uploadAuditFile(
  file: File,
  options: { ano: number; regimePadrao: RegimeTributario; rfbMode: EngineMode }
): Promise<AuditJobResult> {
  const form = new FormData();
  form.append('file', file);
  form.append('ano', String(options.ano));
  form.append('regime_padrao', options.regimePadrao);
  form.append('rfb_mode', options.rfbMode);

  const res = await fetch('/api/audit/upload', {
    method: 'POST',
    body: form,
  });
  return handleJson<AuditJobResult>(res);
}

export function getReportUrl(jobId: string, kind: 'html' | 'pdf' | 'csv' | 'json', download = true): string {
  const id = encodeURIComponent(jobId);
  if (kind === 'html') {
    return `/api/audit/jobs/${id}/report.html${download ? '?download=true' : ''}`;
  }
  if (kind === 'pdf') {
    return `/api/audit/jobs/${id}/report.pdf`;
  }
  if (kind === 'csv') {
    return `/api/audit/jobs/${id}/export.csv`;
  }
  return `/api/audit/jobs/${id}/export.json`;
}
