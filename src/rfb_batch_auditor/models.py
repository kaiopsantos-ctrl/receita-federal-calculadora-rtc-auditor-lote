"""Modelos de domínio Pydantic v2 para auditoria fiscal em lote (LC 214/2025 & EC 132/2023)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field

EngineMode = Literal["auto", "live", "sandbox"]
ResolvedEngineMode = Literal["live", "sandbox"]
NaturezaOperacao = Literal["bem", "servico"]
RegimeTributario = Literal["regime_geral", "simples_nacional"]
EstadoItem = Literal["CALCULADO", "INCONSISTENCIA_ENTRADA", "ALERTA"]
Severidade = Literal["ERRO", "ALERTA", "INFO"]


class BatchItemInput(BaseModel):
    """Item normalizado pronto para auditoria fiscal (vindo de XML, ZIP, CSV ou XLSX)."""

    item_id: str = Field(default="1", description="Identificador sequencial do item no lote")
    documento: str = Field(default="DOC-0001", description="Número da NF-e, NFC-e, NFS-e ou linha")
    tipo_documento: str = Field(default="55", description="Modelo fiscal: 55 (NF-e), 65 (NFC-e), 91 (NFS-e)")
    arquivo_origem: str = Field(default="manual", description="Nome do arquivo de origem")
    numero_item: int = Field(default=1, ge=1)
    descricao: str = Field(default="Operação Fiscal")
    natureza: NaturezaOperacao = Field(default="bem")
    setor: str = Field(default="Geral")

    ncm: str | None = Field(default=None, description="Código NCM 8 dígitos (bens)")
    nbs: str | None = Field(default=None, description="Código NBS 9 dígitos (serviços)")
    cst: str = Field(default="000", description="CST IBS/CBS (NT 2026.005)")
    c_class_trib: str = Field(default="000001", description="cClassTrib LC 214/2025")

    base_calculo: float = Field(default=0.0, description="Valor base da operação em R$")
    quantidade: float = Field(default=1.0)
    unidade: str = Field(default="UN")
    uf: str = Field(default="SP")
    municipio: str = Field(default="3550308")
    ano_fato_gerador: int = Field(default=2027, ge=2026, le=2035)

    # Imposto Seletivo
    imposto_seletivo: bool = Field(default=False)
    aliquota_is: float | None = Field(default=None, description="Alíquota nominal do IS (%)")

    # Alíquotas nominais customizáveis de referência IVA Dual pleno (2033)
    aliquota_cbs_plena: float = Field(default=8.80, description="Alíquota CBS plena (%)")
    aliquota_ibs_uf_plena: float = Field(default=11.10, description="Alíquota IBS UF plena (%)")
    aliquota_ibs_mun_plena: float = Field(default=6.60, description="Alíquota IBS Municipal plena (%)")

    # Regime e Simples Nacional
    regime: RegimeTributario = Field(default="regime_geral")
    crt: int = Field(default=3, description="1=Simples, 2=Simples Excesso Sublimite, 3=Regime Normal")
    c_ativ_sn: str | None = Field(default=None, description="Código de atividade/Anexo Simples Nacional")
    fator_r: float | None = Field(default=None, description="Fator R (%) para atividades sujeitas ao Anexo III/V")
    impedimento_sublimite: bool = Field(default=False)

    # Tributos Legados (PIS/COFINS/ICMS/ISS) para comparação real de transição
    aliquota_pis_cofins_legado: float | None = Field(default=None, description="Alíquota efetiva PIS+COFINS legado (%)")
    aliquota_icms_iss_legado: float | None = Field(default=None, description="Alíquota efetiva ICMS ou ISS legado (%)")
    valor_pis_cofins_legado: float | None = Field(default=None)
    valor_icms_iss_legado: float | None = Field(default=None)


class FiscalDiagnostic(BaseModel):
    """Diagnóstico/erro de validação fiscal conforme tabelas RFB (REG-* / VSN-*)."""

    codigo: str = Field(description="Código RFB (ex: REG-011, VSN-001)")
    severidade: Severidade = Field(default="ERRO")
    mensagem: str
    campo: str | None = None
    remediacao: str = Field(description="Orientação prática de correção fiscal")
    fundamentacao: str | None = Field(default=None, description="Dispositivo legal LC 214/2025 ou NT 2026.005")


class MemoriaCalculoStep(BaseModel):
    """Passo individual da memória de cálculo auditável."""

    etapa: str
    formula: str
    valor: float
    observacao: str | None = None


class TaxBreakdown(BaseModel):
    """Detalhamento dos tributos calculados no ano de referência."""

    base_original: float = 0.0
    base_is: float = 0.0
    aliquota_is_pct: float = 0.0
    valor_is: float = 0.0

    base_ibs_cbs: float = 0.0
    reducao_beneficio_pct: float = 0.0
    beneficio_descricao: str = "Tributação Regular"

    aliquota_cbs_efetiva_pct: float = 0.0
    valor_cbs: float = 0.0

    aliquota_ibs_uf_efetiva_pct: float = 0.0
    valor_ibs_uf: float = 0.0

    aliquota_ibs_mun_efetiva_pct: float = 0.0
    valor_ibs_mun: float = 0.0

    valor_ibs_total: float = 0.0
    valor_iva_dual_total: float = 0.0  # CBS + IBS + IS

    # Tributos Legados (pleno e residual no ano de referência)
    aliquota_pis_cofins_legado_pct: float = 0.0
    aliquota_icms_iss_legado_pct: float = 0.0
    valor_legado_pleno: float = 0.0
    valor_pis_cofins_residual: float = 0.0
    valor_icms_iss_residual: float = 0.0
    valor_legado_residual: float = 0.0

    # Carga total líquida no ano de referência (considera compensação 2026)
    valor_compensado_2026: float = 0.0
    carga_total_ano_ref: float = 0.0
    aliquota_efetiva_ano_ref_pct: float = 0.0
    delta_vs_legado_pleno: float = 0.0
    delta_vs_legado_pct: float = 0.0

    # Projeção 2033 (IVA Dual Pleno)
    valor_iva_2033: float = 0.0
    aliquota_efetiva_2033_pct: float = 0.0
    delta_2033_vs_legado: float = 0.0
    delta_2033_vs_legado_pct: float = 0.0

    # Comparativo Simples Nacional
    anexo_simples: str = "ANEXO_I"
    aliquota_simples_das_pct: float = 0.0
    valor_simples_das: float = 0.0
    valor_simples_hibrido: float = 0.0


class AuditItemResult(BaseModel):
    """Resultado completo da auditoria de um item do lote."""

    item: BatchItemInput
    estado_item: EstadoItem
    engine_mode: ResolvedEngineMode
    tributos: TaxBreakdown
    erros: list[FiscalDiagnostic] = Field(default_factory=list)
    alertas: list[FiscalDiagnostic] = Field(default_factory=list)
    memoria_calculo: list[MemoriaCalculoStep] = Field(default_factory=list)


class TransitionYearMetrics(BaseModel):
    """Métricas financeiras consolidadas para um ano da curva constitucional 2026–2033."""

    ano: int
    fase: str
    fator_cbs_pct: float
    fator_ibs_pct: float
    fator_is_pct: float
    fator_pis_cofins_pct: float
    fator_icms_iss_pct: float

    base_calculo_total: float
    carga_legado_pleno: float
    carga_pis_cofins_residual: float
    carga_icms_iss_residual: float
    carga_legado_residual: float

    carga_cbs: float
    carga_ibs_uf: float
    carga_ibs_mun: float
    carga_ibs_total: float
    carga_is: float
    carga_iva_bruta: float
    valor_compensado_2026: float

    carga_total_regime_geral: float
    aliquota_efetiva_regime_geral_pct: float
    delta_vs_legado: float
    delta_vs_legado_pct: float

    carga_simples_das: float
    aliquota_efetiva_simples_das_pct: float
    carga_simples_hibrido: float
    aliquota_efetiva_simples_hibrido_pct: float
    melhor_regime: Literal["regime_geral", "simples_nacional", "simples_hibrido"]


class TopImpactedGroup(BaseModel):
    """Agrupamento de NCM/NBS mais impactados financeiramente na transição até 2033."""

    codigo: str
    tipo_codigo: Literal["NCM", "NBS"]
    descricao: str
    setor: str
    beneficio: str
    quantidade_itens: int
    base_calculo_total: float
    carga_legado_pleno: float
    carga_ano_ref: float
    carga_2033: float
    delta_2033: float
    delta_2033_pct: float


class AggregatedError(BaseModel):
    """Erro ou alerta agregado por código RFB (REG-* / VSN-*) com remediação."""

    codigo: str
    severidade: Severidade
    ocorrencias: int
    mensagem_padrao: str
    remediacao: str
    fundamentacao: str | None = None
    documentos_afetados: list[str] = Field(default_factory=list)
    itens_afetados: list[str] = Field(default_factory=list)


class RegimeComparisonSummary(BaseModel):
    """Resumo comparativo consolidado Regime Geral vs Simples Nacional (2026–2033)."""

    ano_referencia: int
    carga_ano_ref_regime_geral: float
    carga_ano_ref_simples_das: float
    carga_ano_ref_simples_hibrido: float
    carga_acumulada_2026_2033_regime_geral: float
    carga_acumulada_2026_2033_simples_das: float
    carga_acumulada_2026_2033_simples_hibrido: float
    regime_recomendado_ano_ref: Literal["regime_geral", "simples_nacional", "simples_hibrido"]
    economia_anual_estimada: float
    economia_acumulada_2026_2033: float
    justificativa: str


class AuditKPIs(BaseModel):
    """Indicadores executivos consolidados do lote auditado."""

    total_itens: int
    itens_calculados: int
    itens_inconsistentes: int
    itens_com_alerta: int
    taxa_conformidade_pct: float

    base_calculo_total: float
    carga_legado_pleno_total: float
    aliquota_efetiva_legado_pct: float

    carga_ano_ref_total: float
    aliquota_efetiva_ano_ref_pct: float
    carga_cbs_ano_ref: float
    carga_ibs_ano_ref: float
    carga_is_ano_ref: float
    carga_legado_residual_ano_ref: float
    delta_ano_ref_vs_legado: float
    delta_ano_ref_vs_legado_pct: float

    carga_2033_total: float
    aliquota_efetiva_2033_pct: float
    delta_2033_vs_legado: float
    delta_2033_vs_legado_pct: float


class AuditJobSummary(BaseModel):
    """Resumo leve de um job para listagem em /api/audit/jobs."""

    job_id: str
    nome_lote: str
    arquivo_origem: str
    criado_em: datetime
    ano_referencia: int
    engine_mode: ResolvedEngineMode
    total_itens: int
    itens_calculados: int
    itens_inconsistentes: int
    base_calculo_total: float
    delta_2033_vs_legado: float
    delta_2033_vs_legado_pct: float


class AuditJobResult(BaseModel):
    """Payload completo de uma auditoria fiscal em lote."""

    job_id: str
    nome_lote: str
    arquivo_origem: str
    criado_em: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    ano_referencia: int = 2027
    rfb_mode_solicitado: EngineMode = "auto"
    engine_mode: ResolvedEngineMode = "sandbox"
    duracao_ms: float = 0.0

    kpis: AuditKPIs
    curva_transicao: list[TransitionYearMetrics]
    comparativo_regimes: RegimeComparisonSummary
    top_impactados: list[TopImpactedGroup]
    erros_agregados: list[AggregatedError]
    itens: list[AuditItemResult]


class SampleFileInfo(BaseModel):
    """Metadados de um arquivo de amostra disponível em samples/."""

    name: str
    titulo: str
    descricao: str
    formato: str
    tamanho_bytes: int
    destaque: str
