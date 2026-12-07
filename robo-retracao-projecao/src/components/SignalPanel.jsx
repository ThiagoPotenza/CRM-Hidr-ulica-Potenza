import { formatPrice } from '../lib/fibonacci.js'

const STATUS_LABEL = {
  scanning: 'Escaneando',
  pending: 'Pivô em formação',
  triggered: 'Pivô acionado',
  pullback: 'Pullback detectado',
  empty: 'Sem dados',
}

export default function SignalPanel({ analysis }) {
  if (!analysis) return null

  const pivot = analysis.activePivot || analysis.pendingPivot
  const digits = guessDigits(analysis.lastPrice)

  return (
    <aside className="panel">
      <div className={`status status-${analysis.status}`}>
        <span className="status-dot" />
        <div>
          <strong>{STATUS_LABEL[analysis.status] || analysis.status}</strong>
          <p>{analysis.message}</p>
        </div>
      </div>

      {pivot && (
        <section>
          <h3>Estrutura do pivô</h3>
          <dl className="kv">
            <div>
              <dt>Direção</dt>
              <dd className={pivot.direction}>
                {pivot.direction === 'bearish' ? 'Baixa' : 'Alta'}
              </dd>
            </div>
            <div>
              <dt>Ombro</dt>
              <dd>{formatPrice(pivot.shoulder.price, digits)}</dd>
            </div>
            <div>
              <dt>Cabeça</dt>
              <dd>{formatPrice(pivot.head.price, digits)}</dd>
            </div>
            <div>
              <dt>Range</dt>
              <dd>{formatPrice(pivot.impulseRange, digits)}</dd>
            </div>
          </dl>
        </section>
      )}

      {!!analysis.retracements?.length && (
        <section>
          <h3>Retração</h3>
          <ul className="levels">
            {analysis.retracements.map((l) => (
              <li key={`r-${l.ratio}`}>
                <span>{l.label}</span>
                <strong>{formatPrice(l.price, digits)}</strong>
              </li>
            ))}
          </ul>
        </section>
      )}

      {!!analysis.projections?.length && (
        <section>
          <h3>Projeção · alvos</h3>
          <ul className="levels">
            {analysis.projections.map((l) => (
              <li key={`p-${l.ratio}`} className={l.hit ? 'hit' : ''}>
                <span>
                  {l.label}
                  {l.hit ? ' ✓' : ''}
                </span>
                <strong>{formatPrice(l.price, digits)}</strong>
              </li>
            ))}
          </ul>
        </section>
      )}

      {analysis.pullback && (
        <section className="pullback-note">
          <h3>Pullback</h3>
          <p>{analysis.pullback.note}</p>
        </section>
      )}

      <section className="legend">
        <h3>Como o robô opera</h3>
        <ol>
          <li>Detecta ombro → cabeça → retração do pivô.</li>
          <li>Quando a cabeça é rompida, aciona a projeção.</li>
          <li>Marca alvos 61,8% · 100% · 161,8%.</li>
          <li>Sinaliza pullback no 1º alvo (como no print da NVDA).</li>
        </ol>
      </section>
    </aside>
  )
}

function guessDigits(price) {
  if (price == null) return 2
  if (price >= 1000) return 0
  if (price >= 100) return 2
  return 2
}
