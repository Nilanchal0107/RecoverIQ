import { useCallback, useEffect, useState } from 'react'
import { useOutletContext } from 'react-router-dom'
import {
  confirmAllocations,
  discardAllocations,
  getOrgUnits,
  listAgents,
  listNeedsAttention,
  runAllocation,
  type AgentLoad,
  type Attention,
  type ConfirmResult,
  type Filter,
  type Me,
  type NoticeChannel,
  type OrgTree,
  type Proposal,
} from '../api'
import { formatErrorMessage, formatIstDateTime } from '../lib/format'
import { AgentRow, PostedOn, ReassignModal } from '../components/allocation/AllocationPanels'

// W05 Allocation board (R04): "Run allocation" proposes; nothing is active until the manager confirms (R04-BR8).
// Confirming sends the agent notice and sets "visitable from" (R04-BR9). "Needs attention" only suggests (R04-BR11).
const FILTER_LABEL: Record<Filter, string> = { BRANCH: 'pin', BUCKET_SKILL: 'bucket', CERTIFICATE: 'cert', CAPACITY: 'cap' }

function attentionText(a: Attention): string {
  switch (a.reason) {
    case 'NO_ELIGIBLE_AGENT':
      return `no agent passes: ${FILTER_LABEL[a.failed_filter!] ?? a.failed_filter}`
    case 'NO_ACTIVITY_7_DAYS':
      return `no activity 7 days (${a.agent_name}) → suggest reassign`
    case 'CAPACITY_LOWERED':
      return `above ${a.agent_name}'s lowered capacity → suggest reassign`
    case 'AGENT_ENDED':
      return a.end_reason === 'CERT_ENDED' ? 'agent certificate ended: unassigned' : 'agent deactivated: unassigned'
  }
}

export default function Allocation() {
  const me = useOutletContext<Me | undefined>()
  const can = (op: string) => !!me?.permissions.includes(op)
  const [tree, setTree] = useState<OrgTree>()
  const [branch, setBranch] = useState('')
  const [proposed, setProposed] = useState<Proposal[]>([])
  const [channels, setChannels] = useState<Record<string, NoticeChannel>>({})
  const [attention, setAttention] = useState<Attention[]>([])
  const [agents, setAgents] = useState<AgentLoad[]>([])
  const [result, setResult] = useState<ConfirmResult | null>(null)
  const [asking, setAsking] = useState(false)
  const [moving, setMoving] = useState<Attention | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const reload = useCallback(async (id: string) => {
    if (!id) return
    try {
      const [n, a] = await Promise.all([listNeedsAttention(id), listAgents(id)])
      setAttention(n)
      setAgents(a)
    } catch (err) {
      setError(formatErrorMessage(err))
    }
  }, [])

  useEffect(() => {
    getOrgUnits()
      .then((t) => {
        setTree(t)
        setBranch(t.regions.flatMap((r) => r.branches)[0]?.id ?? '')
      })
      .catch((err) => setError(formatErrorMessage(err)))
  }, [])

  useEffect(() => {
    setProposed([])
    setResult(null)
    reload(branch)
  }, [branch, reload])

  async function act(work: () => Promise<void>) {
    setBusy(true)
    setError('')
    try {
      await work()
      await reload(branch)
    } catch (err) {
      setError(formatErrorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  const run = () =>
    act(async () => {
      const r = await runAllocation(branch)
      setProposed(r.proposed)
      setChannels({})
      setResult(null)
    })

  const confirm = () =>
    act(async () => {
      setAsking(false)
      const r = await confirmAllocations(
        proposed.map((p) => ({
          allocation_id: p.allocation_id,
          case_version: p.case_version,
          notice_channel: channels[p.allocation_id] ?? 'SMS',
        })),
      )
      setResult(r)
      const failed = new Set(r.failed.map((f) => f.allocation_id))
      setProposed((list) => list.filter((p) => failed.has(p.allocation_id)))
    })

  const discard = () =>
    act(async () => {
      await discardAllocations(proposed.map((p) => p.allocation_id))
      setProposed([])
    })

  const failure = (id: string) => result?.failed.find((f) => f.allocation_id === id)

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Allocation</h1>
          <p>Field cases go to agents who pass every hard filter, riskiest first, within capacity.</p>
        </div>
        <div className="btn-row">
          <select className="select" value={branch} onChange={(e) => setBranch(e.target.value)} aria-label="Branch">
            {tree?.regions.map((r) => (
              <optgroup key={r.id} label={r.name}>
                {r.branches.map((b) => (
                  <option key={b.id} value={b.id}>
                    {b.name}
                  </option>
                ))}
              </optgroup>
            ))}
          </select>
          {can('O11') && (
            <button className="btn primary" disabled={!branch || busy} onClick={run}>
              Run allocation
            </button>
          )}
        </div>
      </div>

      {error && (
        <div className="callout bad" role="alert" style={{ marginBottom: 16 }}>
          <div>{error}</div>
        </div>
      )}

      <div className="grid" style={{ gridTemplateColumns: '1fr 320px' }}>
        <div className="stack">
          <section className="card">
            <div className="card-head">
              <h3>Proposed</h3>
              <span className="sub">not active until confirmed</span>
            </div>
            {proposed.length === 0 ? (
              <p className="card-body muted">Run allocation to propose agents for the unassigned field cases.</p>
            ) : (
              <>
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Case</th>
                        <th>Agent</th>
                        <th>Filters</th>
                        <th className="r">Rank</th>
                        <th>Notice</th>
                      </tr>
                    </thead>
                    <tbody>
                      {proposed.map((p) => (
                        <tr key={p.allocation_id}>
                          <td>
                            <div className="cell-main">{p.borrower_name ?? '—'}</div>
                            <div className="cell-sub">
                              ••••{p.loan_account_last4} · {p.asset_tag}
                            </div>
                          </td>
                          <td>{p.agent_name}</td>
                          <td className="cell-sub">
                            {(Object.keys(FILTER_LABEL) as Filter[])
                              .map((f) => `${FILTER_LABEL[f]} ${p.eligibility[f] ? '✓' : '✗'}`)
                              .join(' ')}
                            {failure(p.allocation_id) && (
                              <div style={{ color: 'var(--bad)' }}>
                                {failure(p.allocation_id)!.code}: {failure(p.allocation_id)!.message}
                              </div>
                            )}
                          </td>
                          <td className="r num">{p.rank_score.toFixed(2)}</td>
                          <td>
                            <select
                              className="select"
                              aria-label="Notice channel"
                              value={channels[p.allocation_id] ?? 'SMS'}
                              onChange={(e) =>
                                setChannels({ ...channels, [p.allocation_id]: e.target.value as NoticeChannel })
                              }
                            >
                              <option value="SMS">SMS</option>
                              <option value="EMAIL">Email</option>
                              <option value="POST">Letter</option>
                            </select>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <div className="card-body btn-row" style={{ justifyContent: 'flex-end' }}>
                  {can('O61') && (
                    <button className="btn" disabled={busy} onClick={discard}>
                      Discard
                    </button>
                  )}
                  {can('O60') && (
                    <button className="btn primary" disabled={busy} onClick={() => setAsking(true)}>
                      Confirm {proposed.length} cases
                    </button>
                  )}
                </div>
              </>
            )}
            {result && result.confirmed.length > 0 && (
              <div className="card-body" aria-live="polite">
                <p>
                  Confirmed <b>{result.confirmed.length}</b>. The borrower is sent the agent&apos;s details; no
                  contact before &quot;visitable from&quot;.
                </p>
                <ul>
                  {result.confirmed.map((c) => (
                    <li key={c.id}>
                      {c.visitable_from ? (
                        <>Visitable from {formatIstDateTime(c.visitable_from)}</>
                      ) : (
                        <PostedOn allocationId={c.id} allowed={can('O62')} onSaved={() => reload(branch)} />
                      )}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </section>

          <section className="card">
            <div className="card-head">
              <h3>Needs attention ({attention.length})</h3>
              <span className="sub">suggestions only: nothing moves by itself</span>
            </div>
            {attention.length === 0 ? (
              <p className="card-body muted">No unassigned field cases need attention.</p>
            ) : (
              <div className="table-wrap">
                <table>
                  <tbody>
                    {attention.map((a) => (
                      <tr key={`${a.case_id}-${a.reason}`}>
                        <td>
                          <div className="cell-main">{a.borrower_name ?? '—'}</div>
                          <div className="cell-sub">••••{a.loan_account_last4}</div>
                        </td>
                        <td>{attentionText(a)}</td>
                        <td className="r">
                          {can('O12') && (
                            <button className="btn" onClick={() => setMoving(a)}>
                              Reassign…
                            </button>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </div>

        <section className="card">
          <div className="card-head">
            <h3>Agents</h3>
          </div>
          {agents.length === 0 ? (
            <p className="card-body muted">No active agents in this branch.</p>
          ) : (
            <div className="table-wrap">
              <table>
                <tbody>
                  {agents.map((a) => (
                    <AgentRow key={a.id} agent={a} editable={can('O63')} onSaved={() => reload(branch)} />
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>

      {asking && (
        <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="Confirm allocation">
          <div className="card card-body modal">
            <h3>Confirm {proposed.length} cases?</h3>
            <p className="muted">
              Each borrower is sent the agent&apos;s and agency&apos;s details now. The agent may visit 24 hours after
              an SMS or email, or 3 days after a letter is posted (CR-03).
            </p>
            <div className="btn-row" style={{ justifyContent: 'flex-end' }}>
              <button className="btn" onClick={() => setAsking(false)}>
                Cancel
              </button>
              <button className="btn primary" disabled={busy} onClick={confirm}>
                Confirm and send notices
              </button>
            </div>
          </div>
        </div>
      )}

      {moving && (
        <ReassignModal
          item={moving}
          agents={agents}
          onClose={() => setMoving(null)}
          onDone={() => {
            setMoving(null)
            reload(branch)
          }}
        />
      )}
      <p className="footnote">Demo data is synthetic.</p>
    </div>
  )
}
