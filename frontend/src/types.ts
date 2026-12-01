export type EngineMode = 'auto' | 'live' | 'sandbox';
export type ResolvedEngineMode = 'live' | 'sandbox';
export type RegimeTributario = 'regime_geral' | 'simples_nacional';
export type EstadoItem = 'CALCULADO' | 'INCONSISTENCIA_ENTRADA' | 'ALERTA';
export type Severidade = 'ERRO' | 'ALERTA' | 'INFO';

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  rfb_mode: EngineMode;
  engine_resolved: ResolvedEngineMode;
  gateway_configured: boolean;
  endpoints: {
    gateway: string | null;
    regime_regular: string;
    simples_nacional: string;
    danfse: string;
  };
  jobs_stored: number;
}

export interface SampleFileInfo {
  name: string;
  titulo: string;
  descricao: string;
  formato: string;
  tamanho_bytes: number;
  destaque: string;
}

export interface BatchItemInput {
  item_id: string;
  documento: string;
  tipo_documento: string;
  arquivo_origem: string;
  numero_item: number;
  descricao: string;
  natureza: 'bem' | 'servico';
  setor: string;
  ncm: string | null;
  nbs: string | null;
  cst: string;
  c_class_trib: string;
  base_calculo: number;
  quantidade: number;
  unidade: string;
  uf: string;
  municipio: string;
  ano_fato_gerador: number;
  imposto_seletivo: boolean;
  aliquota_is: number | null;
  regime: RegimeTributario;
  crt: number;
  c_ativ_sn: string | null;
  fator_r: number | null;
  impedimento_sublimite: boolean;
}

export interface FiscalDiagnostic {
  codigo: string;
  severidade: Severidade;
  mensagem: string;
  campo: string | null;
  remediacao: string;
  fundamentacao: string | null;
}

export interface MemoriaCalculoStep {
  etapa: string;
  formula: string;
  valor: number;
  observacao: string | null;
}

export interface TaxBreakdown {
  base_original: number;
  base_is: number;
  aliquota_is_pct: number;
  valor_is: number;
  base_ibs_cbs: number;
  reducao_beneficio_pct: number;
  beneficio_descricao: string;
  aliquota_cbs_efetiva_pct: number;
  valor_cbs: number;
  aliquota_ibs_uf_efetiva_pct: number;
  valor_ibs_uf: number;
  aliquota_ibs_mun_efetiva_pct: number;
  valor_ibs_mun: number;
  valor_ibs_total: number;
  valor_iva_dual_total: number;
  aliquota_pis_cofins_legado_pct: number;
  aliquota_icms_iss_legado_pct: number;
  valor_legado_pleno: number;
  valor_pis_cofins_residual: number;
  valor_icms_iss_residual: number;
  valor_legado_residual: number;
  valor_compensado_2026: number;
  carga_total_ano_ref: number;
  aliquota_efetiva_ano_ref_pct: number;
  delta_vs_legado_pleno: number;
  delta_vs_legado_pct: number;
  valor_iva_2033: number;
  aliquota_efetiva_2033_pct: number;
  delta_2033_vs_legado: number;
  delta_2033_vs_legado_pct: number;
  anexo_simples: string;
  aliquota_simples_das_pct: number;
  valor_simples_das: number;
  valor_simples_hibrido: number;
}

export interface AuditItemResult {
  item: BatchItemInput;
  estado_item: EstadoItem;
  engine_mode: ResolvedEngineMode;
  tributos: TaxBreakdown;
  erros: FiscalDiagnostic[];
  alertas: FiscalDiagnostic[];
  memoria_calculo: MemoriaCalculoStep[];
}

export interface TransitionYearMetrics {
  ano: number;
  fase: string;
  fator_cbs_pct: number;
  fator_ibs_pct: number;
  fator_is_pct: number;
  fator_pis_cofins_pct: number;
  fator_icms_iss_pct: number;
  base_calculo_total: number;
  carga_legado_pleno: number;
  carga_pis_cofins_residual: number;
  carga_icms_iss_residual: number;
  carga_legado_residual: number;
  carga_cbs: number;
  carga_ibs_uf: number;
  carga_ibs_mun: number;
  carga_ibs_total: number;
  carga_is: number;
  carga_iva_bruta: number;
  valor_compensado_2026: number;
  carga_total_regime_geral: number;
  aliquota_efetiva_regime_geral_pct: number;
  delta_vs_legado: number;
  delta_vs_legado_pct: number;
  carga_simples_das: number;
  aliquota_efetiva_simples_das_pct: number;
  carga_simples_hibrido: number;
  aliquota_efetiva_simples_hibrido_pct: number;
  melhor_regime: 'regime_geral' | 'simples_nacional' | 'simples_hibrido';
}

export interface TopImpactedGroup {
  codigo: string;
  tipo_codigo: 'NCM' | 'NBS';
  descricao: string;
  setor: string;
  beneficio: string;
  quantidade_itens: number;
  base_calculo_total: number;
  carga_legado_pleno: number;
  carga_ano_ref: number;
  carga_2033: number;
  delta_2033: number;
  delta_2033_pct: number;
}

export interface AggregatedError {
  codigo: string;
  severidade: Severidade;
  ocorrencias: number;
  mensagem_padrao: string;
  remediacao: string;
  fundamentacao: string | null;
  documentos_afetados: string[];
  itens_afetados: string[];
}

export interface RegimeComparisonSummary {
  ano_referencia: number;
  carga_ano_ref_regime_geral: number;
  carga_ano_ref_simples_das: number;
  carga_ano_ref_simples_hibrido: number;
  carga_acumulada_2026_2033_regime_geral: number;
  carga_acumulada_2026_2033_simples_das: number;
  carga_acumulada_2026_2033_simples_hibrido: number;
  regime_recomendado_ano_ref: 'regime_geral' | 'simples_nacional' | 'simples_hibrido';
  economia_anual_estimada: number;
  economia_acumulada_2026_2033: number;
  justificativa: string;
}

export interface AuditKPIs {
  total_itens: number;
  itens_calculados: number;
  itens_inconsistentes: number;
  itens_com_alerta: number;
  taxa_conformidade_pct: number;
  base_calculo_total: number;
  carga_legado_pleno_total: number;
  aliquota_efetiva_legado_pct: number;
  carga_ano_ref_total: number;
  aliquota_efetiva_ano_ref_pct: number;
  carga_cbs_ano_ref: number;
  carga_ibs_ano_ref: number;
  carga_is_ano_ref: number;
  carga_legado_residual_ano_ref: number;
  delta_ano_ref_vs_legado: number;
  delta_ano_ref_vs_legado_pct: number;
  carga_2033_total: number;
  aliquota_efetiva_2033_pct: number;
  delta_2033_vs_legado: number;
  delta_2033_vs_legado_pct: number;
}

export interface AuditJobSummary {
  job_id: string;
  nome_lote: string;
  arquivo_origem: string;
  criado_em: string;
  ano_referencia: number;
  engine_mode: ResolvedEngineMode;
  total_itens: number;
  itens_calculados: number;
  itens_inconsistentes: number;
  base_calculo_total: number;
  delta_2033_vs_legado: number;
  delta_2033_vs_legado_pct: number;
}

export interface AuditJobResult {
  job_id: string;
  nome_lote: string;
  arquivo_origem: string;
  criado_em: string;
  ano_referencia: number;
  rfb_mode_solicitado: EngineMode;
  engine_mode: ResolvedEngineMode;
  duracao_ms: number;
  kpis: AuditKPIs;
  curva_transicao: TransitionYearMetrics[];
  comparativo_regimes: RegimeComparisonSummary;
  top_impactados: TopImpactedGroup[];
  erros_agregados: AggregatedError[];
  itens: AuditItemResult[];
}
