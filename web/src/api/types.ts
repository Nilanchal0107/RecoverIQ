export type Role = 'AGENT' | 'L2' | 'L1' | 'EXEC' | 'SETUP'

export type Me = {
  user: { id: string; name: string }
  role: Role
  rank: number | null
  permissions: string[]
  user_roles: { manage: Role[]; edit: Role[] }
  scope: { kind: string; name?: string }
  lender: {
    id: string
    name: string
    demo_mode: boolean
    simulated_now: string | null
    is_synthetic: boolean
  } | null
}

export type OrgTree = {
  regions: { id: string; name: string; branches: { id: string; name: string }[] }[]
}

export type User = {
  id: string
  role: Role
  org_unit_id: string | null
  org_unit_name: string | null
  name: string
  email: string | null
  phone: string | null
  state: 'ACTIVE' | 'DEACTIVATED'
  created_by: string | null
  last_sign_in_at: string | null
  initial_password?: string
}

export type AuditEvent = {
  seq: number
  real_time: string
  simulated_time: string | null
  actor_id: string
  actor_name: string | null
  actor_role: string
  action: string
  entity: string
  entity_id: string
  result: 'OK' | 'BLOCKED' | 'FLAGGED' | 'REJECTED'
  rule_ids: string[] | null
  reason: string | null
  payload: Record<string, unknown>
  hash: string
}

export type Verify = {
  ok: boolean
  checked: number
  first_broken_seq: number | null
}

export type ImportResult = {
  id: string
  state: string
  created_count: number
  updated_count: number
  unchanged_count: number
  closed_count: number
  rejected: { row: number; error: string }[]
}
