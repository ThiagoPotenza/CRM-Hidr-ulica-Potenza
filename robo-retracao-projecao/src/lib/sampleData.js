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

  // Tendência de alta até o ombro (~149)
  for (let i = 0; i < 18; i += 1) {
    const open = price
    const close = price + 0.55 + (i % 3 === 0 ? 0.4 : 0)
    const high = Math.max(open, close) + 0.35
    const low = Math.min(open, close) - 0.25
    bars.push(candle(t, open, high, low, close))
    price = close
    t += day
  }

  const shoulder = price // ~149-ish

  // Queda até a cabeça do pivô (~129.8)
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

  // Segue até o 1º alvo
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
  price = price + 0.35

  // Continua em direção ao 2º alvo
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

/** Mini day-trade style (DOL/IND demo). */
export function buildIntradayDemo(seed = 1) {
  const start = Date.UTC(2025, 11, 5, 12, 0)
  const step = 5 * 60 * 1000
  const bars = []
  let t = start
  let price = seed === 1 ? 5720 : 128_400
  const scale = seed === 1 ? 1 : 40

  // Impulso de baixa
  for (let i = 0; i < 20; i += 1) {
    const open = price
    const close = price + (i < 8 ? 2.2 : -3.1) * scale * 0.15
    const high = Math.max(open, close) + 0.6 * scale * 0.1
    const low = Math.min(open, close) - 0.5 * scale * 0.1
    bars.push(candle(t, open, high, low, close))
    price = close
    t += step
  }

  const shoulder = Math.max(...bars.slice(-12).map((b) => b.high))

  for (let i = 0; i < 8; i += 1) {
    const open = price
    const close = price - 2.8 * scale * 0.12
    bars.push(candle(t, open, open + 0.3 * scale * 0.1, close - 0.4 * scale * 0.1, close))
    price = close
    t += step
  }

  const head = price

  for (let i = 0; i < 5; i += 1) {
    const open = price
    const close = price + 1.4 * scale * 0.12
    bars.push(candle(t, open, close + 0.25 * scale * 0.1, open - 0.2 * scale * 0.1, close))
    price = close
    t += step
  }

  for (let i = 0; i < 10; i += 1) {
    const open = price
    const close = price - 2.0 * scale * 0.12
    bars.push(candle(t, open, open + 0.2 * scale * 0.1, close - 0.3 * scale * 0.1, close))
    price = close
    t += step
  }

  // força ombro realista no array (garante swing)
  if (bars.length > 18) {
    bars[10] = {
      ...bars[10],
      high: shoulder,
      close: Math.min(bars[10].close, shoulder - 0.5),
    }
  }

  void head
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
