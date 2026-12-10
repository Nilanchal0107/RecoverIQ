import { FormEvent, useCallback, useEffect, useState } from 'react'
import { UserPlus } from 'lucide-react'
import { changeUser, createUser, getOrgUnits, listUsers, type Me, type OrgTree, type Role, type User } from '../api'
import UserModal, { ROLE_NAME, UNIT_KIND, type UserFormState } from '../components/users/UserModal'
import { formatErrorMessage, formatIstDateTime } from '../lib/format'

// W16 Users and devices (R17-BR5). The server decides who may manage whom; this screen shows only the
// actions that the server allows (`me.user_roles`), and the server refuses the others anyway (R17-BR4).
// Agent accounts and devices arrive with the agent profile and the agent app (Open Questions OQ-20, TK-13).
export default function Users({ me }: { me: Me }) {
  const [users, setUsers] = useState<User[]>([])
  const [tree, setTree] = useState<OrgTree>()
  const [form, setForm] = useState<UserFormState | null>(null)
  const [addRole, setAddRole] = useState<Role | ''>('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const load = useCallback(
    () => listUsers().then(setUsers).catch((err) => setError(formatErrorMessage(err))),
    [],
  )

  useEffect(() => {
    load()
    getOrgUnits()
      .then(setTree)
      .catch(() => undefined)
  }, [load])

  const unitsForRole = (role: Role) =>
    UNIT_KIND[role] === 'region'
      ? tree?.regions.map((r) => ({ id: r.id, name: r.name })) ?? []
      : tree?.regions.flatMap((r) => r.branches) ?? []

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (!form) return
    const data = new FormData(e.currentTarget)
    const text = (key: string) => String(data.get(key) ?? '').trim()
    setBusy(true)
    setError('')
    try {
      if (form.mode === 'add') {
        const role = text('role') as Role
        const created = await createUser({
          role,
          org_unit_id: text('org_unit_id') || null,
          name: text('name'),
          email: text('email'),
          phone: text('phone') || null,
        })
        setForm({ mode: 'password', user: created })
      } else if (form.mode === 'edit') {
        const change: Partial<User> = {
          name: text('name'),
          email: text('email'),
          phone: text('phone') || null,
        }
        if (UNIT_KIND[form.user.role]) change.org_unit_id = text('org_unit_id')
        await changeUser(form.user.id, change)
        setForm(null)
      } else if (form.mode === 'deactivate') {
        await changeUser(form.user.id, { state: 'DEACTIVATED' })
        setForm(null)
      }
      load()
    } catch (err) {
      setError(formatErrorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  const canManage = (u: User) =>
    u.state === 'ACTIVE' && u.id !== me.user.id && me.user_roles.manage.includes(u.role)
  const canEdit = (u: User) => u.state === 'ACTIVE' && me.user_roles.edit.includes(u.role)
  const webRoles = me.user_roles.manage.filter((r) => r !== 'AGENT')

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Users and devices</h1>
          <p>
            You can manage only roles ranked below your own:{' '}
            {me.user_roles.manage.map((r) => ROLE_NAME[r]).join(', ') || 'none'}.
          </p>
        </div>
        {webRoles.length > 0 && (
          <div className="btn-row">
            <button
              className="btn primary"
              onClick={() => {
                setError('')
                setAddRole(webRoles[0])
                setForm({ mode: 'add' })
              }}
            >
              <UserPlus size={15} />
              Add user
            </button>
          </div>
        )}
      </div>

      {error && !form && (
        <div className="callout bad" role="alert">
          <div>{error}</div>
        </div>
      )}

      <div className="card">
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Name</th>
                <th>Role</th>
                <th>Branch or region</th>
                <th>Device</th>
                <th>Last sign-in</th>
                <th>Status</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id}>
                  <td>
                    <div className="cell-main">{u.name}</div>
                    <div className="cell-sub">{u.email}</div>
                  </td>
                  <td>{ROLE_NAME[u.role]}</td>
                  <td>{u.org_unit_name ?? 'Whole lender'}</td>
                  <td className="muted">{u.role === 'AGENT' ? 'No device' : 'Web only'}</td>
                  <td className="muted">{u.last_sign_in_at ? formatIstDateTime(u.last_sign_in_at) : 'Never'}</td>
                  <td>
                    <span className={`badge ${u.state === 'ACTIVE' ? 'b-ok' : 'b-neutral'}`}>
                      <span className="dot" />
                      {u.state === 'ACTIVE' ? 'Active' : 'Deactivated'}
                    </span>
                  </td>
                  <td className="r">
                    <div className="btn-row" style={{ justifyContent: 'flex-end' }}>
                      {canEdit(u) && (
                        <button
                          className="btn sm"
                          onClick={() => {
                            setError('')
                            setForm({ mode: 'edit', user: u })
                          }}
                        >
                          Edit
                        </button>
                      )}
                      {canManage(u) && (
                        <button
                          className="btn sm"
                          onClick={() => {
                            setError('')
                            setForm({ mode: 'deactivate', user: u })
                          }}
                        >
                          Deactivate…
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
              {!users.length && (
                <tr>
                  <td colSpan={7} className="muted">
                    No users in your scope.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      <p className="footnote">
        Each change is an audit event. Agent accounts and device revoke arrive with the agent app. Demo data is
        synthetic.
      </p>

      {form && (
        <UserModal
          form={form}
          busy={busy}
          error={error}
          addRole={addRole}
          manageableRoles={me.user_roles.manage}
          unitsForRole={unitsForRole}
          onAddRoleChange={setAddRole}
          onSubmit={submit}
          onClose={() => {
            setForm(null)
            setError('')
          }}
        />
      )}
    </div>
  )
}
