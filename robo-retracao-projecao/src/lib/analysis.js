import { projectionTargets, retracementLevels } from './fibonacci.js'
import {
  buildPivotStructures,
  latestPendingPivot,
  latestTriggeredPivot,
} from './pivots.js'

/**
 * Análise completa: retração do impulso + projeção após pivô acionado + pullback.
 */
export function analyzeMarket(candles, options = {}) {
  const left = options.left ?? 3
  const right = options.right ?? 3

  if (!candles?.length) {
    return emptyResult()
  }

  const structures = buildPivotStructures(candles, left, right)
  const active = latestTriggeredPivot(structures)
  const pending = latestPendingPivot(structures)
  const last = candles[candles.length - 1]

  let retracements = []
  let projections = []
  let pullback = null
  let status = 'scanning'
  let message = 'Aguardando formação de pivô válido.'

  const focus = active || pending

  if (focus) {
    // Retração no padrão do gráfico: 0% na cabeça, 100% no ombro
    retracements = retracementLevels(focus.head.price, focus.shoulder.price)

    if (focus.triggered) {
      projections = projectionTargets(
        focus.head.price,
        focus.impulseRange,
        focus.direction,
      )
      status = 'triggered'
      message =
        focus.direction === 'bearish'
          ? 'Pivô de baixa acionado. Alvos de projeção ativos.'
          : 'Pivô de alta acionado. Alvos de projeção ativos.'

      pullback = detectPullback(candles, focus, projections)
      if (pullback) {
        status = 'pullback'
        message = `Possível pullback no ${pullback.label}.`
      }
    } else {
      status = 'pending'
      message =
        focus.direction === 'bearish'
          ? 'Pivô de baixa em formação. Aguardando rompimento da cabeça.'
          : 'Pivô de alta em formação. Aguardando rompimento da cabeça.'
    }
  }

  const hitTargets = projections
    .map((level) => ({
      ...level,
      hit: isTargetHit(candles, focus?.triggerIndex ?? 0, level.price, focus?.direction),
    }))

  return {
    structures,
    activePivot: active,
    pendingPivot: pending,
    retracements,
    projections: hitTargets,
    pullback,
    status,
    message,
    lastPrice: last?.close ?? null,
    lastTime: last?.time ?? null,
  }
}

function isTargetHit(candles, fromIndex, price, direction) {
  for (let i = fromIndex; i < candles.length; i += 1) {
    if (direction === 'bearish' && candles[i].low <= price) return true
    if (direction === 'bullish' && candles[i].high >= price) return true
  }
  return false
}

/**
 * Pullback: depois de atingir o 1º alvo, preço volta a testar o nível.
 */
function detectPullback(candles, pivot, projections) {
  if (!projections.length || pivot.triggerIndex == null) return null
  const first = projections[0]
  let touched = false
  let touchIndex = null

  for (let i = pivot.triggerIndex; i < candles.length; i += 1) {
    const c = candles[i]
    if (pivot.direction === 'bearish' && c.low <= first.price) {
      touched = true
      touchIndex = i
      break
    }
    if (pivot.direction === 'bullish' && c.high >= first.price) {
      touched = true
      touchIndex = i
      break
    }
  }

  if (!touched || touchIndex == null) return null

  // Após tocar o alvo, sombra/close voltando na direção da cabeça
  for (let i = touchIndex + 1; i < candles.length; i += 1) {
    const c = candles[i]
    const near = Math.abs(c.high - first.price) / first.price < 0.004
      || Math.abs(c.low - first.price) / first.price < 0.004
      || Math.abs(c.close - first.price) / first.price < 0.003

    if (near) {
      return {
        ...first,
        barIndex: i,
        time: c.time,
        note: 'Sombra/teste no 1º alvo — possível pullback antes dos próximos.',
      }
    }
  }

  // Se o último candle tem sombra no nível
  const last = candles[candles.length - 1]
  if (pivot.direction === 'bearish') {
    if (last.low <= first.price && last.close > first.price) {
      return {
        ...first,
        barIndex: candles.length - 1,
        time: last.time,
        note: 'Sombra inferior no 1º alvo — possível pullback.',
      }
    }
  } else if (last.high >= first.price && last.close < first.price) {
    return {
      ...first,
      barIndex: candles.length - 1,
      time: last.time,
      note: 'Sombra superior no 1º alvo — possível pullback.',
    }
  }

  return null
}

function emptyResult() {
  return {
    structures: [],
    activePivot: null,
    pendingPivot: null,
    retracements: [],
    projections: [],
    pullback: null,
    status: 'empty',
    message: 'Sem candles para analisar.',
    lastPrice: null,
    lastTime: null,
  }
}
