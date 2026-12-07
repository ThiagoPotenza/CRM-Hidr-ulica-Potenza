/**
 * Detecta swing highs/lows confirmados (fractais).
 * left/right = barras de cada lado necessárias para confirmar o pivô.
 */
export function findSwingPoints(candles, left = 3, right = 3) {
  const highs = []
  const lows = []

  for (let i = left; i < candles.length - right; i += 1) {
    const high = candles[i].high
    const low = candles[i].low
    let isHigh = true
    let isLow = true

    for (let j = i - left; j <= i + right; j += 1) {
      if (j === i) continue
      if (candles[j].high >= high) isHigh = false
      if (candles[j].low <= low) isLow = false
    }

    if (isHigh) highs.push({ index: i, price: high, type: 'high', time: candles[i].time })
    if (isLow) lows.push({ index: i, price: low, type: 'low', time: candles[i].time })
  }

  return { highs, lows }
}

/**
 * Monta estruturas de pivô clássicas:
 * - Baixa: High → Low (cabeça) → Lower High; acionado quando fecha abaixo da cabeça
 * - Alta: Low → High (cabeça) → Higher Low; acionado quando fecha acima da cabeça
 */
export function buildPivotStructures(candles, left = 3, right = 3) {
  const { highs, lows } = findSwingPoints(candles, left, right)
  const swings = [...highs, ...lows].sort((a, b) => a.index - b.index)
  const structures = []

  for (let i = 0; i < swings.length - 2; i += 1) {
    const a = swings[i]
    const b = swings[i + 1]
    const c = swings[i + 2]

    // Pivô de baixa: H - L - H (ombro - cabeça - ombro), 2º high <= 1º high
    if (a.type === 'high' && b.type === 'low' && c.type === 'high' && c.price <= a.price) {
      const triggerIndex = findBreakIndex(candles, c.index + 1, b.price, 'below')
      structures.push({
        id: `bear-${b.index}`,
        direction: 'bearish',
        shoulder: a,
        head: b,
        confirmation: c,
        impulseRange: a.price - b.price,
        triggered: triggerIndex != null,
        triggerIndex,
        triggerTime: triggerIndex != null ? candles[triggerIndex].time : null,
      })
    }

    // Pivô de alta: L - H - L, 2º low >= 1º low
    if (a.type === 'low' && b.type === 'high' && c.type === 'low' && c.price >= a.price) {
      const triggerIndex = findBreakIndex(candles, c.index + 1, b.price, 'above')
      structures.push({
        id: `bull-${b.index}`,
        direction: 'bullish',
        shoulder: a,
        head: b,
        confirmation: c,
        impulseRange: b.price - a.price,
        triggered: triggerIndex != null,
        triggerIndex,
        triggerTime: triggerIndex != null ? candles[triggerIndex].time : null,
      })
    }
  }

  return structures
}

function findBreakIndex(candles, fromIndex, level, side) {
  for (let i = fromIndex; i < candles.length; i += 1) {
    if (side === 'below' && candles[i].close < level) return i
    if (side === 'above' && candles[i].close > level) return i
  }
  return null
}

/** Último pivô acionado (mais recente pelo trigger). */
export function latestTriggeredPivot(structures) {
  const triggered = structures.filter((s) => s.triggered)
  if (!triggered.length) return null
  return triggered.reduce((best, cur) =>
    cur.triggerIndex >= best.triggerIndex ? cur : best,
  )
}

/** Pivô em formação (estrutura completa, ainda sem rompimento). */
export function latestPendingPivot(structures) {
  const pending = structures.filter((s) => !s.triggered)
  if (!pending.length) return null
  return pending[pending.length - 1]
}
