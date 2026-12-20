import { FormEvent, useEffect, useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { getDemoAccounts, getToken, signIn, type DemoAccount } from '../api'
import { formatErrorMessage } from '../lib/format'

// W01 Sign in (R17-BR6).
export default function SignIn() {
  const nav = useNavigate()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [show, setShow] = useState(false)
  const [demo, setDemo] = useState<{ accounts: DemoAccount[]; judge_agent_phone: string | null }>()
  useEffect(() => {
    getDemoAccounts().then(setDemo, () => setDemo(undefined))  // no panel if the API cannot say
  }, [])
  if (getToken()) return <Navigate to="/" replace />

  async function login(email: string, password: string) {
    setBusy(true)
    setError('')
    try {
      await signIn(email, password)
      nav('/', { replace: true })
    } catch (err) {
      setError(formatErrorMessage(err, 'Could not sign in.'))
      setBusy(false)
    }
  }

  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const data = new FormData(e.currentTarget)
    void login(String(data.get('email')), String(data.get('password')))
  }

  return (
    <div className="auth">
      <aside className="auth-side">
        <Link to="/welcome" className="lp-logo">
          <span className="logo-mark lp-mark">R</span>RecoverIQ
        </Link>
        <div>
          <h2>Collections that are firm on the debt and fair to the borrower.</h2>
          <ul>
            <li>Ranked queue and the right channel for every case</li>
            <li>Agents on the ground, working even offline</li>
            <li>Every step checked for compliance and written to the audit log</li>
          </ul>
        </div>
        <p className="auth-fine">Demo environment. All data is synthetic.</p>
      </aside>
      <main className="auth-main">
        <div className="auth-box">
          {demo && demo.accounts.length > 0 && (
            <section className="card card-body" style={{ marginBottom: 12, display: 'grid', gap: 8 }} aria-label="Synthetic demo data">
              <span className="demo-tag" style={{ justifySelf: 'start' }}>Mumbai demo · synthetic data</span>
              <strong>Sign in as</strong>
              <div style={{ display: 'grid', gap: 8 }}>
                {demo.accounts.map((a) => (
                  <button key={a.email} type="button" className="btn" disabled={busy} style={{ height: 40, justifyContent: 'space-between' }}
                    onClick={() => void login(a.email, a.password)}>
                    <span>{ROLE_LABEL[a.role]}</span>
                    <span className="cell-sub mono">{a.email}</span>
                  </button>
                ))}
              </div>
              {demo.judge_agent_phone && (
                <p className="muted" style={{ margin: 0 }}>
                  Field agent: use the mobile app and register with <span className="mono">{demo.judge_agent_phone}</span>.
                  The code shows in the demo inbox of the L1 account.
                </p>
              )}
              <p className="muted" style={{ margin: 0 }}>The demo data resets every night.</p>
            </section>
          )}
          <form className="card card-body" onSubmit={submit} style={{ display: 'grid', gap: 12 }}>
            <h1 style={{ fontSize: 20, margin: 0 }}>Sign in</h1>
            <p className="muted" style={{ margin: 0 }}>Or use your own RecoverIQ account.</p>
            <label>
              Email
              <input name="email" type="email" required autoComplete="username" style={{ width: '100%', height: 36 }} />
            </label>
            <label>
              Password
              <input
                name="password"
                type={show ? 'text' : 'password'}
                required
                autoComplete="current-password"
                style={{ width: '100%', height: 36 }}
              />
            </label>
            <label style={{ display: 'flex', gap: 6, alignItems: 'center' }}>
              <input type="checkbox" checked={show} onChange={(e) => setShow(e.target.checked)} /> Show password
            </label>
            {error && (
              <div role="alert" style={{ color: 'var(--bad)' }}>
                {error}
              </div>
            )}
            <button className="btn primary" disabled={busy} style={{ height: 38, justifyContent: 'center' }}>
              {busy ? 'Signing in…' : 'Sign in'}
            </button>
            <a href="https://github.com/Nilanchal0107/Quasar-Team/releases/latest" target="_blank" rel="noreferrer">
              Download the agent app (Android)
            </a>
          </form>
          <Link to="/welcome" className="muted" style={{ display: 'block', marginTop: 14, textAlign: 'center' }}>
            ← Back to the RecoverIQ home page
          </Link>
        </div>
      </main>
    </div>
  )
}

const ROLE_LABEL: Record<DemoAccount['role'], string> = { EXEC: 'Executive', L1: 'Regional manager (L1)', L2: 'Branch manager (L2)' }
