export function LearningPanel() {
  return (
    <div className="card">
      <div className="card-head">
        <h3>Scorecard learning proposals (M4)</h3>
        <span className="badge b-neutral">R14-BR4</span>
      </div>
      <div className="card-body">
        <p className="muted" style={{ marginTop: 0 }}>
          Monthly learning proposals, two-person approval for hand-drafted weights, and fairness
          validation arrive in M4 (TK-17). Hold-out cases stay uncontacted with separate counts
          (R14-BR6).
        </p>
        <button type="button" className="btn" disabled>
          Run learning job now (coming in TK-17)
        </button>
      </div>
    </div>
  )
}
