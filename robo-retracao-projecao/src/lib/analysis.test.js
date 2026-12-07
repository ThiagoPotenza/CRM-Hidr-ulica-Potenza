import { analyzeMarket } from './analysis.js'
import { buildBearishPivotDemo, buildBullishPivotDemo } from './sampleData.js'
import { projectionTargets, retracementLevels } from './fibonacci.js'

function assert(cond, msg) {
  if (!cond) throw new Error(msg)
}

function nearly(a, b, eps = 0.05) {
  return Math.abs(a - b) <= eps
}

// Fibonacci math
{
  const levels = retracementLevels(100, 200)
  assert(nearly(levels[0].price, 100), 'retr 0')
  assert(nearly(levels[2].price, 150), 'retr 50')
  assert(nearly(levels[3].price, 161.8), 'retr 618')
  assert(nearly(levels[4].price, 200), 'retr 100')

  const bear = projectionTargets(130, 20, 'bearish')
  assert(nearly(bear[0].price, 130 - 12.36), 'bear alvo1')
  assert(nearly(bear[1].price, 110), 'bear alvo2')
  assert(nearly(bear[2].price, 130 - 32.36), 'bear alvo3')

  const bull = projectionTargets(130, 20, 'bullish')
  assert(nearly(bull[0].price, 130 + 12.36), 'bull alvo1')
}

// Bearish demo should trigger and expose projections
{
  const candles = buildBearishPivotDemo()
  const result = analyzeMarket(candles, { left: 2, right: 2 })
  assert(result.activePivot, 'expected triggered bearish pivot')
  assert(result.activePivot.direction === 'bearish', 'direction bearish')
  assert(result.projections.length === 3, '3 projection targets')
  assert(result.projections[0].hit === true, 'first target should be hit in demo')
  assert(['triggered', 'pullback'].includes(result.status), `status=${result.status}`)
}

// Bullish demo
{
  const candles = buildBullishPivotDemo()
  const result = analyzeMarket(candles, { left: 2, right: 2 })
  assert(result.activePivot, 'expected triggered bullish pivot')
  assert(result.activePivot.direction === 'bullish', 'direction bullish')
  assert(result.projections.length === 3, '3 bullish targets')
}

console.log('analysis.test.js: OK')
