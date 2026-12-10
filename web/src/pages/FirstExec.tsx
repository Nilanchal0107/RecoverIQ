import { FormEvent, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { clearSession, createFirstExec, type User } from '../api'
import { formatErrorMessage } from '../lib/format'

// The setup account creates the lender's first Executive (O89, W01). Then the server deactivates the setup
// account and ends its session (R17-BR5).
export default function FirstExec({ lenderName }: { lenderName?: string }) {
  const nav = useNavigate()
  const [made, setMade] = useState<User>()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const form = new FormData(e.currentTarget)
    setBusy(true)
    setError('')
    try {
      setMade(await createFirstExec(String(form.get('name')).trim(), String(form.get('email')).trim()))
    } catch (err) {
      setError(formatErrorMessage(err, 'Could not create the Executive.'))
      setBusy(false)
    }
  }

  return (
    <div className="page" style={{ maxWidth: 440, margin: '10vh auto 0' }}>
      <div className="logo" style={{ marginBottom: 20 }}>
        <div className="logo-mark">R</div>
        RecoverIQ
      </div>
      {made ? (
        <div className="card card-body" style={{ display: 'grid', gap: 12 }}>
          <h1 style={{ fontSize: 18, margin: 0 }}>The first Executive is ready</h1>
          <p>Give this one-time password to {made.email} in person. It shows one time only.</p>
          <code className="mono password">{made.initial_password}</code>
          <p className="muted">This setup account is now deactivated. It cannot sign in again.</p>
          <button
            className="btn primary"
            onClick={() => {
              clearSession()
              nav('/signin', { replace: true })
            }}
          >
            Sign out
          </button>
        </div>
      ) : (
        <form className="card card-body" onSubmit={submit} style={{ display: 'grid', gap: 12 }}>
          <h1 style={{ fontSize: 18, margin: 0 }}>
            Create the first Executive{lenderName ? ` for ${lenderName}` : ''}
          </h1>
          <p className="muted">
            This setup account works one time only. After it creates the Executive, it is deactivated.
          </p>
          <label>
            Name
            <input name="name" required maxLength={200} style={{ width: '100%', height: 34 }} />
          </label>
          <label>
            Email
            <input name="email" type="email" required style={{ width: '100%', height: 34 }} />
          </label>
          {error && (
            <div role="alert" style={{ color: 'var(--bad)' }}>
              {error}
            </div>
          )}
          <button className="btn primary" disabled={busy}>
            {busy ? 'Creating…' : 'Create Executive'}
          </button>
        </form>
      )}
    </div>
  )
}
