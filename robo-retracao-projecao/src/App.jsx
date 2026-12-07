import { useEffect, useMemo, useState, startTransition } from 'react'
import Chart from './components/Chart.jsx'
import SignalPanel from './components/SignalPanel.jsx'
import { analyzeMarket } from './lib/analysis.js'
import { loadCandles, SYMBOL_OPTIONS } from './lib/marketData.js'

export default function App() {
  const [symbolKey, setSymbolKey] = useState('DEMO_BEAR')
  const [left, setLeft] = useState(3)
  const [right, setRight] = useState(3)
  const [candles, setCandles] = useState([])
  const [meta, setMeta] = useState({ source: 'sample', warning: null, symbol: 'DEMO' })
  const [loading, setLoading] = useState(true)

  const option = SYMBOL_OPTIONS.find((o) => o.value === symbolKey) || SYMBOL_OPTIONS[0]

  useEffect(() => {
    let cancelled = false
    setLoading(true)

    loadCandles(symbolKey, option.interval).then((result) => {
      if (cancelled) return
      startTransition(() => {
        setCandles(result.candles)
        setMeta({
          source: result.source,
          warning: result.warning,
          symbol: result.symbol,
        })
        setLoading(false)
      })
    })

    return () => {
      cancelled = true
    }
  }, [symbolKey, option.interval])

  const analysis = useMemo(
    () => analyzeMarket(candles, { left, right }),
    [candles, left, right],
  )

  return (
    <div className="app">
      <header className="hero">
        <div className="brand-block">
          <p className="eyebrow">Análise técnica automatizada</p>
          <h1>Robô Retração &amp; Projeção</h1>
          <p className="lede">
            Detecta pivôs, traça retrações e projeta alvos 61,8% · 100% · 161,8% —
            no mesmo fluxo do print (pivô acionado → 1º alvo → pullback).
          </p>
        </div>

        <div className="controls">
          <label>
            Ativo
            <select
              value={symbolKey}
              onChange={(e) => setSymbolKey(e.target.value)}
            >
              {SYMBOL_OPTIONS.map((o) => (
                <option key={o.value} value={o.value}>
                  {o.label}
                </option>
              ))}
            </select>
          </label>
          <label>
            Barras esq.
            <input
              type="number"
              min={1}
              max={10}
              value={left}
              onChange={(e) => setLeft(Number(e.target.value) || 1)}
            />
          </label>
          <label>
            Barras dir.
            <input
              type="number"
              min={1}
              max={10}
              value={right}
              onChange={(e) => setRight(Number(e.target.value) || 1)}
            />
          </label>
        </div>
      </header>

      {meta.warning && <div className="banner">{meta.warning}</div>}

      <main className="workspace">
        <div className="chart-card">
          {loading ? (
            <div className="loading">Carregando candles…</div>
          ) : (
            <Chart
              candles={candles}
              analysis={analysis}
              symbol={`${meta.symbol}${option.interval ? ` · ${option.interval}` : ''}`}
            />
          )}
          <div className="chart-footer">
            <span>
              Fonte: {meta.source === 'yahoo' ? 'Yahoo Finance' : 'dados de demonstração'}
            </span>
            <span>
              O = ombro · C = cabeça · R = retração
            </span>
          </div>
        </div>

        <SignalPanel analysis={analysis} />
      </main>

      <footer className="foot">
        <p>
          Educacional — não é recomendação de investimento. Pine Script para TradingView em
          {' '}<code>pine/robo_retracao_projecao.pine</code>.
        </p>
      </footer>
    </div>
  )
}
