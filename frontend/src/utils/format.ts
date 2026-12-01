export function formatBRL(value: number, compact = false): string {
  if (compact && Math.abs(value) >= 1_000_000) {
    return new Intl.NumberFormat('pt-BR', {
      style: 'currency',
      currency: 'BRL',
      notation: 'compact',
      maximumFractionDigits: 2,
    }).format(value);
  }
  return new Intl.NumberFormat('pt-BR', {
    style: 'currency',
    currency: 'BRL',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(value);
}

export function formatPct(value: number, signed = false): string {
  const prefix = signed && value > 0 ? '+' : '';
  return `${prefix}${value.toFixed(2).replace('.', ',')}%`;
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function regimeLabel(regime: 'regime_geral' | 'simples_nacional' | 'simples_hibrido'): string {
  switch (regime) {
    case 'regime_geral':
      return 'Regime Geral (IVA Dual)';
    case 'simples_nacional':
      return 'Simples Nacional (DAS)';
    case 'simples_hibrido':
      return 'Simples Híbrido (Art. 41)';
  }
}
