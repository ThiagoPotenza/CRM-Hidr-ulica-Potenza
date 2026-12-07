import { buildDemoSeries } from './sampleData.js'

const YAHOO_SYMBOLS = {
  NVDA: 'NVDA',
  'BTC-USD': 'BTC-USD',
  AAPL: 'AAPL',
  SPY: 'SPY',
}

/**
 * Busca OHLC via Yahoo Finance (público). Fallback para série demo.
 */
export async function loadCandles(symbolKey, interval = '1d') {
  if (symbolKey.startsWith('DEMO_')) {
    return {
      source: 'sample',
      symbol: symbolKey,
      candles: buildDemoSeries(symbolKey),
      warning: null,
    }
  }

  const yahoo = YAHOO_SYMBOLS[symbolKey]
  if (!yahoo) {
    return {
      source: 'sample',
      symbol: symbolKey,
      candles: buildDemoSeries(symbolKey),
      warning: 'Ativo sem feed público — usando série de demonstração.',
    }
  }

  const range = interval === '5m' || interval === '15m' || interval === '1h' ? '5d' : '6mo'
  const url = `https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(yahoo)}?interval=${interval}&range=${range}`

  try {
    const res = await fetch(url)
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    const json = await res.json()
    const result = json?.chart?.result?.[0]
    if (!result) throw new Error('Resposta vazia')

    const quotes = result.indicators?.quote?.[0]
    const times = result.timestamp || []
    const candles = []

    for (let i = 0; i < times.length; i += 1) {
      const open = quotes.open?.[i]
      const high = quotes.high?.[i]
      const low = quotes.low?.[i]
      const close = quotes.close?.[i]
      if ([open, high, low, close].some((v) => v == null || Number.isNaN(v))) continue
      candles.push({
        time: times[i] * 1000,
        open,
        high,
        low,
        close,
        volume: quotes.volume?.[i] ?? 0,
      })
    }

    if (candles.length < 30) throw new Error('Poucos candles')

    return {
      source: 'yahoo',
      symbol: yahoo,
      candles,
      warning: null,
    }
  } catch (err) {
    return {
      source: 'sample',
      symbol: symbolKey,
      candles: buildDemoSeries(symbolKey === 'NVDA' ? 'DEMO_NVDA' : 'DEMO_BEAR'),
      warning: `Feed indisponível (${err.message}). Exibindo dados de demonstração.`,
    }
  }
}

export const SYMBOL_OPTIONS = [
  { value: 'NVDA', label: 'NVDA · Diário', interval: '1d' },
  { value: 'DEMO_DOL', label: 'DOL (demo) · 5m', interval: '5m' },
  { value: 'DEMO_IND', label: 'IND (demo) · 5m', interval: '5m' },
  { value: 'BTC-USD', label: 'BTC-USD · Diário', interval: '1d' },
  { value: 'DEMO_BEAR', label: 'Cenário pivô de baixa', interval: '1d' },
  { value: 'DEMO_BULL', label: 'Cenário pivô de alta', interval: '1d' },
]
