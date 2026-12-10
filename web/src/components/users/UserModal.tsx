import { FormEvent } from 'react'
import { KeyRound } from 'lucide-react'
import type { Role, User } from '../../api'

export const ROLE_NAME: Record<Role, string> = {
  AGENT: 'Agent',
  L2: 'L2 manager',
  L1: 'L1 manager',
  EXEC: 'Executive',
  SETUP: 'Setup',
}

export const UNIT_KIND: Record<Role, 'branch' | 'region' | null> = {
  AGENT: 'branch',
  L2: 'branch',
  L1: 'region',
  EXEC: null,
  SETUP: null,
}

export type UserFormState =
  | { mode: 'add' }
  | { mode: 'edit'; user: User }
  | { mode: 'deactivate'; user: User }
  | { mode: 'password'; user: User }

type Props = {
  form: UserFormState
  busy: boolean
  error: string
  addRole: Role | ''
  manageableRoles: Role[]
  unitsForRole: (role: Role) => { id: string; name: string }[]
  onAddRoleChange: (role: Role) => void
  onSubmit: (event: FormEvent<HTMLFormElement>) => void
  onClose: () => void
}

const MODAL_LABEL: Record<UserFormState['mode'], string> = {
  add: 'Add user',
  edit: 'Edit user',
  deactivate: 'Deactivate user',
  password: 'One-time password',
}

export default function UserModal({
  form,
  busy,
  error,
  addRole,
  manageableRoles,
  unitsForRole,
  onAddRoleChange,
  onSubmit,
  onClose,
}: Props) {
  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label={MODAL_LABEL[form.mode]}>
      <form className="card card-body modal" onSubmit={onSubmit}>
        {form.mode === 'add' && (
          <>
            <h3>Add user</h3>
            <label>
              Role
              <select
                name="role"
                className="select"
                value={addRole}
                onChange={(e) => onAddRoleChange(e.target.value as Role)}
              >
                {manageableRoles.map((role) => (
                  <option key={role} value={role} disabled={role === 'AGENT'}>
                    {ROLE_NAME[role]}
                    {role === 'AGENT' ? ' (with the agent app)' : ''}
                  </option>
                ))}
              </select>
            </label>
            {addRole && UNIT_KIND[addRole] && (
              <label>
                {UNIT_KIND[addRole] === 'region' ? 'Region' : 'Branch'}
                <select name="org_unit_id" className="select" required>
                  {unitsForRole(addRole).map((unit) => (
                    <option key={unit.id} value={unit.id}>
                      {unit.name}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <label>
              Name
              <input name="name" required maxLength={200} />
            </label>
            <label>
              Email
              <input name="email" type="email" required />
            </label>
            <label>
              Phone (optional)
              <input name="phone" placeholder="+919800000021" />
            </label>
          </>
        )}

        {form.mode === 'edit' && (
          <>
            <h3>Edit {form.user.name}</h3>
            <p className="muted">
              The role cannot change. To change a role, deactivate this user and add a new one.
            </p>
            {UNIT_KIND[form.user.role] && (
              <label>
                {UNIT_KIND[form.user.role] === 'region' ? 'Region' : 'Branch'}
                <select name="org_unit_id" className="select" defaultValue={form.user.org_unit_id ?? ''}>
                  {unitsForRole(form.user.role).map((unit) => (
                    <option key={unit.id} value={unit.id}>
                      {unit.name}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <label>
              Name
              <input name="name" required defaultValue={form.user.name} />
            </label>
            <label>
              Email
              <input name="email" type="email" required defaultValue={form.user.email ?? ''} />
            </label>
            <label>
              Phone (optional)
              <input name="phone" defaultValue={form.user.phone ?? ''} />
            </label>
          </>
        )}

        {form.mode === 'deactivate' && (
          <>
            <h3>Deactivate {form.user.name}?</h3>
            <p>They are signed out at once and cannot sign in again. This cannot be undone.</p>
          </>
        )}

        {form.mode === 'password' && (
          <>
            <h3>
              <KeyRound size={16} /> One-time password for {form.user.name}
            </h3>
            <p>This password shows one time only. Give it to {form.user.email} in person.</p>
            <code className="mono password">{form.user.initial_password}</code>
          </>
        )}

        {error && (
          <div role="alert" style={{ color: 'var(--bad)' }}>
            {error}
          </div>
        )}

        <div className="btn-row" style={{ justifyContent: 'flex-end' }}>
          {form.mode === 'password' ? (
            <button type="button" className="btn primary" onClick={onClose}>
              Done
            </button>
          ) : (
            <>
              <button type="button" className="btn" onClick={onClose}>
                Cancel
              </button>
              <button className={`btn primary${form.mode === 'deactivate' ? ' danger' : ''}`} disabled={busy}>
                {form.mode === 'add' ? 'Add user' : form.mode === 'edit' ? 'Save' : 'Deactivate'}
              </button>
            </>
          )}
        </div>
      </form>
    </div>
  )
}
