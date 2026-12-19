import { FormEvent, useEffect, useRef, useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { getDemoAccounts, getToken, signIn, type DemoAccount } from '../api'
import { formatErrorMessage } from '../lib/format'

// W01 Sign in (R17-BR6).
export default function SignIn() {
  const nav = useNavigate()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [demo, setDemo] = useState<{ accounts: DemoAccount[]; judge_agent_phone: string | null }>()
  const form = useRef<HTMLFormElement>(null)
  useEffect(() => {
    getDemoAccounts().then(setDemo, () => setDemo(undefined))  // no panel if the API cannot say
  }, [])
  if (getToken()) return <Navigate to="/" replace />

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const data = new FormData(e.currentTarget)
    setBusy(true)
    setError('')
    try {
      await signIn(String(data.get('email')), String(data.get('password')))
      nav('/', { replace: true })
    } catch (err) {
      setError(formatErrorMessage(err, 'Could not sign in.'))
      setBusy(false)
    }
  }

  return (
    <div className="page" style={{ maxWidth: 380, margin: '12vh auto 0' }}>
      <div className="logo" style={{ marginBottom: 20 }}>
        <div className="logo-mark">R</div>
        RecoverIQ
      </div>
      <form ref={form} className="card card-body" onSubmit={submit} style={{ display: 'grid', gap: 12 }}>
        <h1 style={{ fontSize: 18, margin: 0 }}>Sign in</h1>
        <label>
          Email
          <input name="email" type="email" required autoComplete="username" style={{ width: '100%', height: 34 }} />
        </label>
        <label>
          Password
          <input
            name="password"
            type="password"
            required
            autoComplete="current-password"
            style={{ width: '100%', height: 34 }}
          />
        </label>
        {error && (
          <div role="alert" style={{ color: 'var(--bad)' }}>
            {error}
          </div>
        )}
        <button className="btn primary" disabled={busy}>
          {busy ? 'Signing in…' : 'Sign in'}
        </button>
        <a href="https://github.com/Nilanchal0107/Quasar-Team/releases/latest" target="_blank" rel="noreferrer">
          Download the agent app (Android)
        </a>
      </form>
      {demo && demo.accounts.length > 0 && (
        <section className="card card-body" style={{ marginTop: 12, display: 'grid', gap: 8 }} aria-label="Synthetic demo data">
          <span className="demo-tag">Synthetic demo data</span>
          {demo.accounts.map((a) => (
            <div key={a.email} style={{ display: 'flex', alignItems: 'center', gap: 8, justifyContent: 'space-between' }}>
              <span>
                {ROLE_LABEL[a.role]} <span className="badge b-neutral">Demo account</span>
                <div className="cell-sub mono">{a.email}</div>
              </span>
              <button
                type="button"
                className="btn"
                onClick={() => {
                  const f = form.current
                  if (!f) return
                  ;(f.elements.namedItem('email') as HTMLInputElement).value = a.email
                  ;(f.elements.namedItem('password') as HTMLInputElement).value = a.password
                }}
              >
                Use
              </button>
            </div>
          ))}
          {demo.judge_agent_phone && (
            <p className="muted" style={{ margin: 0 }}>
              Agent app: register with <span className="mono">{demo.judge_agent_phone}</span>. The code shows in the demo
              inbox of the L1 account.
            </p>
          )}
          <p className="muted" style={{ margin: 0 }}>The demo data resets every night.</p>
        </section>
      )}
    </div>
  )
}

const ROLE_LABEL: Record<DemoAccount['role'], string> = { L2: 'Branch manager (L2)', L1: 'Regional manager (L1)', EXEC: 'Executive' }
