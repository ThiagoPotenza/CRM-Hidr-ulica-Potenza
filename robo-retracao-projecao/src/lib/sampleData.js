function candle(time, open, high, low, close) {
  return { time, open, high, low, close, volume: 1000 }
}

/** Série sintética com pivô de baixa acionado + alvos + sombra de pullback. */
export function buildBearishPivotDemo() {
  const start = Date.UTC(2025, 9, 1)
  const day = 86_400_000
  const bars = []
  let t = start
  let price = 140

  // Tendência de alta até o ombro (~149+)
  for (let i = 0; i < 18; i += 1) {
    const open = price
    const close = price + 0.55 + (i % 3 === 0 ? 0.4 : 0)
    const high = Math.max(open, close) + 0.35
    const low = Math.min(open, close) - 0.25
    bars.push(candle(t, open, high, low, close))
    price = close
    t += day
  }

  const shoulder = price

  // Queda até a cabeça do pivô
  for (let i = 0; i < 10; i += 1) {
    const open = price
    const close = price - 1.7
    bars.push(candle(t, open, open + 0.2, close - 0.3, close))
    price = close
    t += day
  }

  const head = price

  // Rally de confirmação (lower high)
  for (let i = 0; i < 6; i += 1) {
    const open = price
    const close = price + 1.1
    bars.push(candle(t, open, close + 0.25, open - 0.2, close))
    price = close
    t += day
  }

  // Rompimento da cabeça (pivô acionado)
  for (let i = 0; i < 3; i += 1) {
    const open = price
    const close = price - 1.4
    bars.push(candle(t, open, open + 0.15, close - 0.2, close))
    price = close
    t += day
  }

  const range = shoulder - head
  const alvo1 = head - 0.618 * range
  const alvo2 = head - 1.0 * range

  while (price > alvo1 + 0.4) {
    const open = price
    const close = price - 1.2
    bars.push(candle(t, open, open + 0.1, close - 0.15, close))
    price = close
    t += day
  }

  // Sombra no 1º alvo (pullback visual)
  bars.push(candle(t, price, price + 0.5, alvo1 - 0.15, price + 0.35))
  t += day
  price += 0.35

  for (let i = 0; i < 4; i += 1) {
    const open = price
    const close = Math.max(alvo2 + 0.8, price - 1.0)
    bars.push(candle(t, open, open + 0.15, close - 0.2, close))
    price = close
    t += day
  }

  return bars
}

/** Série sintética com pivô de alta acionado. */
export function buildBullishPivotDemo() {
  const start = Date.UTC(2025, 9, 1)
  const day = 86_400_000
  const bars = []
  let t = start
  let price = 100

  for (let i = 0; i < 14; i += 1) {
    const open = price
    const close = price - 0.7
    bars.push(candle(t, open, open + 0.2, close - 0.25, close))
    price = close
    t += day
  }

  const shoulder = price

  for (let i = 0; i < 9; i += 1) {
    const open = price
    const close = price + 1.5
    bars.push(candle(t, open, close + 0.3, open - 0.2, close))
    price = close
    t += day
  }

  const head = price

  for (let i = 0; i < 5; i += 1) {
    const open = price
    const close = price - 0.9
    bars.push(candle(t, open, open + 0.15, close - 0.2, close))
    price = close
    t += day
  }

  for (let i = 0; i < 4; i += 1) {
    const open = price
    const close = price + 1.3
    bars.push(candle(t, open, close + 0.2, open - 0.15, close))
    price = close
    t += day
  }

  const range = head - shoulder
  const alvo1 = head + 0.618 * range

  while (price < alvo1 - 0.3) {
    const open = price
    const close = price + 1.1
    bars.push(candle(t, open, close + 0.2, open - 0.1, close))
    price = close
    t += day
  }

  bars.push(candle(t, price, alvo1 + 0.2, price - 0.4, price - 0.2))
  return bars
}

/**
 * Day-trade demo (DOL/IND) com pivô de baixa claro em 5m.
 * seed=1 → DOL (~5720), seed=2 → IND (~128400)
 */
export function buildIntradayDemo(seed = 1) {
  const start = Date.UTC(2025, 11, 5, 12, 0)
  const step = 5 * 60 * 1000
  const base = seed === 1 ? 5720 : 128_400
  const unit = seed === 1 ? 1.2 : 35
  const bars = []
  let t = start
  let price = base

  // Subida até o ombro
  for (let i = 0; i < 12; i += 1) {
    const open = price
    const close = price + unit * (0.7 + (i % 2) * 0.25)
    bars.push(candle(t, open, close + unit * 0.15, open - unit * 0.1, close))
    price = close
    t += step
  }
  // reforça o swing high (ombro)
  bars[bars.length - 2].high = price + unit * 0.4
  bars[bars.length - 2].close = price
  const shoulder = bars[bars.length - 2].high

  // Queda até a cabeça
  for (let i = 0; i < 8; i += 1) {
    const open = price
    const close = price - unit * 1.15
    bars.push(candle(t, open, open + unit * 0.1, close - unit * 0.2, close))
    price = close
    t += step
  }
  bars[bars.length - 2].low = price - unit * 0.35
  const head = bars[bars.length - 2].low
  bars[bars.length - 1].low = Math.min(bars[bars.length - 1].low, head + unit * 0.2)

  // Lower high (confirmação)
  for (let i = 0; i < 5; i += 1) {
    const open = price
    const close = price + unit * 0.55
    bars.push(candle(t, open, close + unit * 0.12, open - unit * 0.08, close))
    price = close
    t += step
  }
  // garante lower high < shoulder
  const confHigh = Math.min(price + unit * 0.1, shoulder - unit * 0.5)
  bars[bars.length - 2].high = confHigh
  bars[bars.length - 2].close = Math.min(bars[bars.length - 2].close, confHigh - unit * 0.05)

  // Rompimento da cabeça
  for (let i = 0; i < 4; i += 1) {
    const open = price
    const close = price - unit * 0.95
    bars.push(candle(t, open, open + unit * 0.08, close - unit * 0.15, close))
    price = close
    t += step
  }

  const range = shoulder - head
  const alvo1 = head - 0.618 * range
  const alvo2 = head - 1.0 * range

  while (price > alvo1 + unit * 0.2) {
    const open = price
    const close = price - unit * 0.85
    bars.push(candle(t, open, open + unit * 0.06, close - unit * 0.1, close))
    price = close
    t += step
  }

  bars.push(candle(t, price, price + unit * 0.3, alvo1 - unit * 0.08, price + unit * 0.2))
  t += step
  price += unit * 0.2

  for (let i = 0; i < 3; i += 1) {
    const open = price
    const close = Math.max(alvo2 + unit * 0.3, price - unit * 0.7)
    bars.push(candle(t, open, open + unit * 0.08, close - unit * 0.1, close))
    price = close
    t += step
  }

  return bars
}

export function buildDemoSeries(key) {
  switch (key) {
    case 'DEMO_BULL':
      return buildBullishPivotDemo()
    case 'DEMO_DOL':
      return buildIntradayDemo(1)
    case 'DEMO_IND':
      return buildIntradayDemo(2)
    case 'DEMO_NVDA':
    case 'DEMO_BEAR':
    default:
      return buildBearishPivotDemo()
  }
}
