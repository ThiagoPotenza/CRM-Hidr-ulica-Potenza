import { useEffect, useRef } from 'react'
import { formatPrice } from '../lib/fibonacci.js'

const LEVEL_COLORS = {
  retracement: {
    0: '#2f9e74',
    0.382: '#8a94a6',
    0.5: '#c4a35a',
    0.618: '#d4a017',
    1: '#c45c7a',
  },
  projection: {
    0.618: '#e07a5f',
    1: '#c44536',
    1.618: '#8b2f2f',
  },
}

export default function Chart({ candles, analysis, symbol }) {
  const canvasRef = useRef(null)
  const wrapRef = useRef(null)

  useEffect(() => {
    const canvas = canvasRef.current
    const wrap = wrapRef.current
    if (!canvas || !wrap || !candles?.length) return

    const dpr = window.devicePixelRatio || 1
    const width = wrap.clientWidth
    const height = wrap.clientHeight
    canvas.width = width * dpr
    canvas.height = height * dpr
    canvas.style.width = `${width}px`
    canvas.style.height = `${height}px`

    const ctx = canvas.getContext('2d')
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
    drawChart(ctx, width, height, candles, analysis, symbol)

    const onResize = () => {
      const w = wrap.clientWidth
      const h = wrap.clientHeight
      canvas.width = w * dpr
      canvas.height = h * dpr
      canvas.style.width = `${w}px`
      canvas.style.height = `${h}px`
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
      drawChart(ctx, w, h, candles, analysis, symbol)
    }

    window.addEventListener('resize', onResize)
    return () => window.removeEventListener('resize', onResize)
  }, [candles, analysis, symbol])

  return (
    <div className="chart-wrap" ref={wrapRef}>
      <canvas ref={canvasRef} aria-label={`Gráfico ${symbol}`} />
    </div>
  )
}

function drawChart(ctx, width, height, candles, analysis, symbol) {
  const pad = { top: 28, right: 168, bottom: 28, left: 16 }
  const plotW = width - pad.left - pad.right
  const plotH = height - pad.top - pad.bottom

  ctx.clearRect(0, 0, width, height)

  // Atmosphere
  const bg = ctx.createLinearGradient(0, 0, width, height)
  bg.addColorStop(0, '#f3efe6')
  bg.addColorStop(0.55, '#ebe4d6')
  bg.addColorStop(1, '#e2d8c6')
  ctx.fillStyle = bg
  ctx.fillRect(0, 0, width, height)

  // subtle grid texture
  ctx.strokeStyle = 'rgba(70, 55, 35, 0.06)'
  ctx.lineWidth = 1
  for (let x = pad.left; x < width - pad.right; x += 48) {
    ctx.beginPath()
    ctx.moveTo(x, pad.top)
    ctx.lineTo(x, height - pad.bottom)
    ctx.stroke()
  }
  for (let y = pad.top; y < height - pad.bottom; y += 36) {
    ctx.beginPath()
    ctx.moveTo(pad.left, y)
    ctx.lineTo(width - pad.right, y)
    ctx.stroke()
  }

  const levels = [
    ...(analysis?.retracements || []),
    ...(analysis?.projections || []),
  ]
  const prices = candles.flatMap((c) => [c.high, c.low])
  levels.forEach((l) => prices.push(l.price))
  if (analysis?.activePivot) {
    prices.push(analysis.activePivot.head.price, analysis.activePivot.shoulder.price)
  }

  let min = Math.min(...prices)
  let max = Math.max(...prices)
  const span = max - min || 1
  min -= span * 0.06
  max += span * 0.06

  const xAt = (i) => pad.left + (i / Math.max(candles.length - 1, 1)) * plotW
  const yAt = (p) => pad.top + ((max - p) / (max - min)) * plotH
  const candleW = Math.max(2, Math.min(10, (plotW / candles.length) * 0.65))

  // Levels first (behind candles)
  levels.forEach((level) => {
    const y = yAt(level.price)
    const color =
      level.kind === 'projection'
        ? LEVEL_COLORS.projection[level.ratio] || '#c44536'
        : LEVEL_COLORS.retracement[level.ratio] || '#8a94a6'

    ctx.strokeStyle = color
    ctx.lineWidth = level.kind === 'projection' ? 1.6 : 1.2
    ctx.setLineDash(level.kind === 'projection' ? [6, 4] : [])
    ctx.beginPath()
    ctx.moveTo(pad.left, y)
    ctx.lineTo(width - pad.right, y)
    ctx.stroke()
    ctx.setLineDash([])

    ctx.fillStyle = color
    ctx.font = '500 11px "IBM Plex Mono", monospace'
    const tag = `${level.label} (${formatPrice(level.price)})`
    ctx.fillText(tag, width - pad.right + 6, y + 4)
  })

  // Pivot markers
  const pivot = analysis?.activePivot || analysis?.pendingPivot
  if (pivot) {
    drawMarker(ctx, xAt(pivot.shoulder.index), yAt(pivot.shoulder.price), '#6b5b4a', 'O')
    drawMarker(ctx, xAt(pivot.head.index), yAt(pivot.head.price), '#2f9e74', 'C')
    drawMarker(ctx, xAt(pivot.confirmation.index), yAt(pivot.confirmation.price), '#8a7355', 'R')

    if (pivot.triggerIndex != null) {
      const x = xAt(pivot.triggerIndex)
      ctx.strokeStyle = 'rgba(180, 60, 40, 0.55)'
      ctx.lineWidth = 1
      ctx.setLineDash([3, 3])
      ctx.beginPath()
      ctx.moveTo(x, pad.top)
      ctx.lineTo(x, height - pad.bottom)
      ctx.stroke()
      ctx.setLineDash([])
      ctx.fillStyle = '#b43c28'
      ctx.font = '600 10px "IBM Plex Sans", sans-serif'
      ctx.fillText('ACIONADO', x + 4, pad.top + 12)
    }
  }

  // Candles
  candles.forEach((c, i) => {
    const x = xAt(i)
    const bull = c.close >= c.open
    const bodyColor = bull ? '#1f7a55' : '#b33a2b'
    const wickColor = bull ? '#2a6b4f' : '#8f3a32'

    ctx.strokeStyle = wickColor
    ctx.lineWidth = 1
    ctx.beginPath()
    ctx.moveTo(x, yAt(c.high))
    ctx.lineTo(x, yAt(c.low))
    ctx.stroke()

    const y1 = yAt(c.open)
    const y2 = yAt(c.close)
    const top = Math.min(y1, y2)
    const h = Math.max(1, Math.abs(y2 - y1))
    ctx.fillStyle = bodyColor
    ctx.fillRect(x - candleW / 2, top, candleW, h)
  })

  // Title
  ctx.fillStyle = '#3a3126'
  ctx.font = '600 13px "IBM Plex Sans", sans-serif'
  ctx.fillText(symbol, pad.left, 18)

  ctx.fillStyle = '#7a6d5c'
  ctx.font = '400 11px "IBM Plex Mono", monospace'
  const last = candles[candles.length - 1]
  ctx.fillText(formatPrice(last.close), pad.left + ctx.measureText(symbol).width + 12, 18)
}

function drawMarker(ctx, x, y, color, label) {
  ctx.fillStyle = color
  ctx.beginPath()
  ctx.arc(x, y, 5, 0, Math.PI * 2)
  ctx.fill()
  ctx.fillStyle = '#fff'
  ctx.font = '700 8px "IBM Plex Sans", sans-serif'
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  ctx.fillText(label, x, y + 0.5)
  ctx.textAlign = 'left'
  ctx.textBaseline = 'alphabetic'
}
