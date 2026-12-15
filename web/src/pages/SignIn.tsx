import { FormEvent, useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { getToken, signIn } from '../api'
import { formatErrorMessage } from '../lib/format'

// W01 Sign in (R17-BR6).
export default function SignIn() {
  const nav = useNavigate()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  if (getToken()) return <Navigate to="/" replace />

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const form = new FormData(e.currentTarget)
    setBusy(true)
    setError('')
    try {
      await signIn(String(form.get('email')), String(form.get('password')))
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
      <form className="card card-body" onSubmit={submit} style={{ display: 'grid', gap: 12 }}>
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
        <span className="demo-tag">Synthetic demo data</span>
        <a href="https://github.com/Nilanchal0107/Quasar-Team/releases/latest" target="_blank" rel="noreferrer">
          Download the agent app (Android)
        </a>
      </form>
    </div>
  )
}
