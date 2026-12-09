import { FormEvent, useCallback, useEffect, useState } from 'react'
import { KeyRound, UserPlus } from 'lucide-react'
import { ApiError, changeUser, createUser, getOrgUnits, listUsers, type Me, type OrgTree, type Role, type User } from '../api'

// W16 Users and devices (R17-BR5). The server decides who may manage whom; this screen shows only the
// actions that the server allows (`me.user_roles`), and the server refuses the others anyway (R17-BR4).
// Agent accounts and devices arrive with the agent profile and the agent app (Open Questions OQ-20, TK-13).
const ROLE_NAME: Record<Role, string> = { AGENT: 'Agent', L2: 'L2 manager', L1: 'L1 manager', EXEC: 'Executive', SETUP: 'Setup' }
const UNIT_KIND: Record<Role, 'branch' | 'region' | null> = { AGENT: 'branch', L2: 'branch', L1: 'region', EXEC: null, SETUP: null }

type Form = { mode: 'add' } | { mode: 'edit'; user: User } | { mode: 'deactivate'; user: User } | { mode: 'password'; user: User }

function message(e: unknown) {
  if (e instanceof ApiError) return e.errors.length ? e.errors.map((x) => x.message).join(' ') : e.message
  return 'Something went wrong.'
}

export default function Users({ me }: { me: Me }) {
  const [users, setUsers] = useState<User[]>([])
  const [tree, setTree] = useState<OrgTree>()
  const [form, setForm] = useState<Form | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const load = useCallback(() => listUsers().then(setUsers).catch((e) => setError(message(e))), [])
  useEffect(() => { load(); getOrgUnits().then(setTree).catch(() => undefined) }, [load])

  const units = (role: Role) => UNIT_KIND[role] === 'region'
    ? tree?.regions.map((r) => ({ id: r.id, name: r.name })) ?? []
    : tree?.regions.flatMap((r) => r.branches) ?? []

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (!form) return
    const f = new FormData(e.currentTarget)
    const text = (k: string) => String(f.get(k) ?? '').trim()
    setBusy(true)
    setError('')
    try {
      if (form.mode === 'add') {
        const role = text('role') as Role
        const made = await createUser({ role, org_unit_id: text('org_unit_id') || null, name: text('name'), email: text('email'), phone: text('phone') || null })
        setForm({ mode: 'password', user: made })
      } else if (form.mode === 'edit') {
        const change: Partial<User> = { name: text('name'), email: text('email'), phone: text('phone') || null }
        if (UNIT_KIND[form.user.role]) change.org_unit_id = text('org_unit_id')
        await changeUser(form.user.id, change)
        setForm(null)
      } else if (form.mode === 'deactivate') {
        await changeUser(form.user.id, { state: 'DEACTIVATED' })
        setForm(null)
      }
      load()
    } catch (err) {
      setError(message(err))
    } finally {
      setBusy(false)
    }
  }

  const canManage = (u: User) => u.state === 'ACTIVE' && u.id !== me.user.id && me.user_roles.manage.includes(u.role)
  const canEdit = (u: User) => u.state === 'ACTIVE' && me.user_roles.edit.includes(u.role)
  const [addRole, setAddRole] = useState<Role | ''>('')
  const webRoles = me.user_roles.manage.filter((r) => r !== 'AGENT')

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Users and devices</h1>
          <p>You can manage only roles ranked below your own: {me.user_roles.manage.map((r) => ROLE_NAME[r]).join(', ') || 'none'}.</p>
        </div>
        {webRoles.length > 0 && (
          <div className="btn-row"><button className="btn primary" onClick={() => { setError(''); setAddRole(webRoles[0]); setForm({ mode: 'add' }) }}><UserPlus size={15} />Add user</button></div>
        )}
      </div>
      {error && !form && <div className="callout bad" role="alert"><div>{error}</div></div>}

      <div className="card">
        <div className="table-wrap">
          <table>
            <thead><tr><th>Name</th><th>Role</th><th>Branch or region</th><th>Device</th><th>Last sign-in</th><th>Status</th><th /></tr></thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id}>
                  <td><div className="cell-main">{u.name}</div><div className="cell-sub">{u.email}</div></td>
                  <td>{ROLE_NAME[u.role]}</td>
                  <td>{u.org_unit_name ?? 'Whole lender'}</td>
                  <td className="muted">{u.role === 'AGENT' ? 'No device' : 'Web only'}</td>
                  <td className="muted">{u.last_sign_in_at ? new Date(u.last_sign_in_at).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short', timeZone: 'Asia/Kolkata' }) : 'Never'}</td>
                  <td><span className={`badge ${u.state === 'ACTIVE' ? 'b-ok' : 'b-neutral'}`}><span className="dot" />{u.state === 'ACTIVE' ? 'Active' : 'Deactivated'}</span></td>
                  <td className="r">
                    <div className="btn-row" style={{ justifyContent: 'flex-end' }}>
                      {canEdit(u) && <button className="btn sm" onClick={() => { setError(''); setForm({ mode: 'edit', user: u }) }}>Edit</button>}
                      {canManage(u) && <button className="btn sm" onClick={() => { setError(''); setForm({ mode: 'deactivate', user: u }) }}>Deactivate…</button>}
                    </div>
                  </td>
                </tr>
              ))}
              {!users.length && <tr><td colSpan={7} className="muted">No users in your scope.</td></tr>}
            </tbody>
          </table>
        </div>
      </div>
      <p className="footnote">Each change is an audit event. Agent accounts and device revoke arrive with the agent app. Demo data is synthetic.</p>

      {form && (
        <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label={form.mode === 'add' ? 'Add user' : form.mode === 'edit' ? 'Edit user' : form.mode === 'deactivate' ? 'Deactivate user' : 'One-time password'}>
          <form className="card card-body modal" onSubmit={submit}>
            {form.mode === 'add' && <>
              <h3>Add user</h3>
              <label>Role
                <select name="role" className="select" value={addRole} onChange={(e) => setAddRole(e.target.value as Role)}>
                  {me.user_roles.manage.map((r) => <option key={r} value={r} disabled={r === 'AGENT'}>{ROLE_NAME[r]}{r === 'AGENT' ? ' (with the agent app)' : ''}</option>)}
                </select>
              </label>
              {addRole && UNIT_KIND[addRole] && (
                <label>{UNIT_KIND[addRole] === 'region' ? 'Region' : 'Branch'}
                  <select name="org_unit_id" className="select" required>{units(addRole).map((o) => <option key={o.id} value={o.id}>{o.name}</option>)}</select>
                </label>
              )}
              <label>Name<input name="name" required maxLength={200} /></label>
              <label>Email<input name="email" type="email" required /></label>
              <label>Phone (optional)<input name="phone" placeholder="+919800000021" /></label>
            </>}
            {form.mode === 'edit' && <>
              <h3>Edit {form.user.name}</h3>
              <p className="muted">The role cannot change. To change a role, deactivate this user and add a new one.</p>
              {UNIT_KIND[form.user.role] && (
                <label>{UNIT_KIND[form.user.role] === 'region' ? 'Region' : 'Branch'}
                  <select name="org_unit_id" className="select" defaultValue={form.user.org_unit_id ?? ''}>{units(form.user.role).map((o) => <option key={o.id} value={o.id}>{o.name}</option>)}</select>
                </label>
              )}
              <label>Name<input name="name" required defaultValue={form.user.name} /></label>
              <label>Email<input name="email" type="email" required defaultValue={form.user.email ?? ''} /></label>
              <label>Phone (optional)<input name="phone" defaultValue={form.user.phone ?? ''} /></label>
            </>}
            {form.mode === 'deactivate' && <>
              <h3>Deactivate {form.user.name}?</h3>
              <p>They are signed out at once and cannot sign in again. This cannot be undone.</p>
            </>}
            {form.mode === 'password' && <>
              <h3><KeyRound size={16} /> One-time password for {form.user.name}</h3>
              <p>This password shows one time only. Give it to {form.user.email} in person.</p>
              <code className="mono password">{form.user.initial_password}</code>
            </>}
            {error && <div role="alert" style={{ color: 'var(--bad)' }}>{error}</div>}
            <div className="btn-row" style={{ justifyContent: 'flex-end' }}>
              {form.mode === 'password'
                ? <button type="button" className="btn primary" onClick={() => setForm(null)}>Done</button>
                : <>
                    <button type="button" className="btn" onClick={() => { setForm(null); setError('') }}>Cancel</button>
                    <button className={`btn primary${form.mode === 'deactivate' ? ' danger' : ''}`} disabled={busy}>
                      {form.mode === 'add' ? 'Add user' : form.mode === 'edit' ? 'Save' : 'Deactivate'}
                    </button>
                  </>}
            </div>
          </form>
        </div>
      )}
    </div>
  )
}
