/** Níveis padrão de retração (Projeto Os 10% / price action). */
export const RETRACEMENT_RATIOS = [0, 0.382, 0.5, 0.618, 1]

/** Alvos de projeção após pivô acionado. */
export const PROJECTION_RATIOS = [0.618, 1.0, 1.618]

/**
 * Retrações entre A (início) e B (extremo do impulso).
 * Em alta: A=fundo, B=topo. Em baixa: A=topo, B=fundo.
 */
export function retracementLevels(priceA, priceB) {
  const range = priceB - priceA
  return RETRACEMENT_RATIOS.map((ratio) => ({
    ratio,
    label: `${(ratio * 100).toFixed(ratio % 1 === 0 ? 0 : 1)}%`,
    price: priceA + range * ratio,
    kind: 'retracement',
  }))
}

/**
 * Projeção a partir da cabeça do pivô.
 * Bearish: alvos abaixo da cabeça. Bullish: alvos acima.
 */
export function projectionTargets(headPrice, impulseRange, direction) {
  const sign = direction === 'bearish' ? -1 : 1
  return PROJECTION_RATIOS.map((ratio, index) => ({
    ratio,
    label: `Alvo ${index + 1} · ${(ratio * 100).toFixed(ratio % 1 === 0 ? 0 : 1)}%`,
    price: headPrice + sign * impulseRange * ratio,
    kind: 'projection',
    alvo: index + 1,
  }))
}

export function formatPrice(price, digits = 2) {
  if (price == null || Number.isNaN(price)) return '—'
  return price.toLocaleString('pt-BR', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  })
}
