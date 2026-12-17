import { FormEvent, useCallback, useEffect, useState } from 'react'
import { useOutletContext } from 'react-router-dom'
import { Download } from 'lucide-react'
import {
  DISPUTE_TYPES,
  RETENTION_KEYS,
  SHORTEST_MONTHS,
  UNIT_COST_KEYS,
  downloadDueDiligencePack,
  getSettings,
  putSetting,
  type Me,
  type Settings as LenderSettings,
} from '../api'
import { formatErrorMessage } from '../lib/format'

const COST_LABEL: Record<(typeof UNIT_COST_KEYS)[number], string> = {
  sms: 'SMS (₹ each)',
  email: 'Email (₹ each)',
  whatsapp: 'WhatsApp (₹ each)',
  call_per_minute: 'Call (₹ a minute)',
  visit: 'Field visit (₹ each)',
}
const DISPUTE_LABEL: Record<(typeof DISPUTE_TYPES)[number], string> = {
  PAID_CLAIM: 'Paid claim',
  AMOUNT_WRONG: 'Amount wrong',
  NOT_MY_LOAN: 'Not my loan',
  AGENT_CONDUCT: 'Agent conduct',
  OTHER: 'Other',
}
const RETENTION_LABEL: Record<(typeof RETENTION_KEYS)[number], string> = {
  recording_months: 'Call recordings (months from the call)',
  voice_note_months: 'Voice notes (months from the capture)',
  borrower_months: 'Borrower details (months after paid or closed)',
}
type FormKey = 'unit_costs' | 'dispute_owners' | 'far_visit_km' | 'cash_limit' | 'retention_overrides'
const FORM_LABEL: Record<FormKey, string> = {
  unit_costs: 'unit costs',
  dispute_owners: 'dispute owners',
  far_visit_km: 'far-visit distance',
  cash_limit: 'cash limit',
  retention_overrides: 'retention periods',
}
const numbersOf = (data: FormData, keys: readonly string[]) =>
  Object.fromEntries(keys.map((k) => [k, Number(data.get(k))]))

// W19 Lender settings (R12-BR1, R11-BR8, R16-BR2) and the due-diligence pack (R16-BR6). Lender-wide, so any L1
// manager may change them and each change is an audit event; the other roles only read. The exit export is OQ-30.
export default function Settings() {
  const me = useOutletContext<Me | undefined>()
  const canEdit = !!me?.permissions.includes('O18')
  const [settings, setSettings] = useState<LenderSettings>()
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [exporting, setExporting] = useState(false)

  const load = useCallback(
    () => getSettings().then(setSettings).catch((err) => setError(formatErrorMessage(err))),
    [],
  )
  useEffect(() => {
    load()
  }, [load])

  async function exportPack() {
    setError('')
    setMessage('')
    setExporting(true)
    try {
      await downloadDueDiligencePack()
      setMessage('The due-diligence pack is downloaded. The audit log has this export.')
    } catch (err) {
      setError(formatErrorMessage(err))
    } finally {
      setExporting(false)
    }
  }

  async function save(e: FormEvent<HTMLFormElement>, key: FormKey) {
    e.preventDefault()
    const data = new FormData(e.currentTarget)
    const value =
      key === 'far_visit_km'
        ? { km: Number(data.get('km')) }
        : key === 'cash_limit'
        ? { inr: Number(data.get('inr')) }
        : key === 'dispute_owners'
        ? Object.fromEntries(DISPUTE_TYPES.map((k) => [k, String(data.get(k))]))
        : numbersOf(data, key === 'unit_costs' ? UNIT_COST_KEYS : RETENTION_KEYS)
    setError('')
    setMessage('')
    try {
      const saved = await putSetting(key, value)
      setMessage(`Saved ${FORM_LABEL[key]} (version ${saved.version}).`)
      await load()
    } catch (err) {
      setError(formatErrorMessage(err))
    }
  }

  if (!settings) return <div className="page">{error && <p className="b-bad">{error}</p>}</div>
  const costs = settings.unit_costs
  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Lender settings</h1>
          <p>These settings apply to the whole lender. Each change is a new version and an audit event.</p>
        </div>
        {me?.permissions.includes('O92') && (
          <button className="btn" disabled={exporting} onClick={() => void exportPack()}>
            <Download size={15} />
            {exporting ? 'Making the pack…' : 'Export due-diligence pack'}
          </button>
        )}
      </div>
      {message && (
        <div className="callout ok" role="status">
          <div>{message}</div>
        </div>
      )}
      {error && (
        <div className="callout bad" role="alert">
          <div>{error}</div>
        </div>
      )}

      <section className="card import-card">
        <div className="card-head">
          <h3>Unit costs</h3>
          <span className="sub">demo value until OQ-09 closes · used for cost per recovery</span>
        </div>
        {!costs && <p className="card-body muted">Not set: cost per recovery shows &ldquo;Set unit costs&rdquo;.</p>}
        <form key={costs?.version ?? 0} className="card-body import-controls" onSubmit={(e) => save(e, 'unit_costs')}>
          {UNIT_COST_KEYS.map((k) => (
            <label key={k}>
              {COST_LABEL[k]}
              <input name={k} type="number" min="0" step="any" required defaultValue={costs?.value[k]} disabled={!canEdit} />
            </label>
          ))}
          {canEdit && <button className="btn primary">Save unit costs</button>}
        </form>
      </section>

      <section className="card import-card">
        <div className="card-head">
          <h3>Dispute owners</h3>
          <span className="sub">who resolves each type of dispute{settings.dispute_owners.version === 0 && ' · defaults'}</span>
        </div>
        <form
          key={settings.dispute_owners.version}
          className="card-body import-controls"
          onSubmit={(e) => save(e, 'dispute_owners')}
        >
          {DISPUTE_TYPES.map((k) => (
            <label key={k}>
              {DISPUTE_LABEL[k]}
              <select name={k} defaultValue={settings.dispute_owners.value[k]} disabled={!canEdit}>
                <option value="L2">Branch manager (L2)</option>
                <option value="L1">Regional manager (L1)</option>
              </select>
            </label>
          ))}
          {canEdit && <button className="btn primary">Save dispute owners</button>}
        </form>
      </section>

      <section className="card import-card">
        <div className="card-head">
          <h3>Far-visit flag distance</h3>
          <span className="sub">
            flags FAR on W09 when check-in distance minus accuracy exceeds this threshold (1–50 km)
            {settings.far_visit_km.version === 0 && ' · default 5 km'}
          </span>
        </div>
        <form
          key={settings.far_visit_km.version}
          className="card-body import-controls"
          onSubmit={(e) => save(e, 'far_visit_km')}
        >
          <label>
            Threshold (km)
            <input
              name="km"
              type="number"
              min="1"
              max="50"
              step="any"
              required
              defaultValue={settings.far_visit_km.value.km}
              disabled={!canEdit}
            />
          </label>
          {canEdit && <button className="btn primary">Save distance</button>}
        </form>
      </section>

      <section className="card import-card">
        <div className="card-head">
          <h3>Cash limit</h3>
          <span className="sub">
            cash at or above this amount is refused, for one borrower in one day, all agents together (CR-19). The law
            permits no more than ₹2,00,000.
          </span>
        </div>
        <form
          key={settings.cash_limit.version}
          className="card-body import-controls"
          onSubmit={(e) => save(e, 'cash_limit')}
        >
          <label>
            Limit (₹)
            <input
              name="inr"
              type="number"
              min="1"
              max="200000"
              step="1"
              required
              defaultValue={settings.cash_limit.value.inr}
              disabled={!canEdit}
            />
          </label>
          {canEdit && <button className="btn primary">Save cash limit</button>}
        </form>
      </section>

      <section className="card import-card">
        <div className="card-head">
          <h3>Retention periods</h3>
          <span className="sub">
            how long personal data is kept before it is deleted for good (R16-BR2). You can only make a period longer than
            the shortest one: 6, 6 and 12 months.
          </span>
        </div>
        <form
          key={settings.retention_overrides.version}
          className="card-body import-controls"
          onSubmit={(e) => save(e, 'retention_overrides')}
        >
          {RETENTION_KEYS.map((k) => (
            <label key={k}>
              {RETENTION_LABEL[k]}
              <input
                name={k}
                type="number"
                min={SHORTEST_MONTHS[k]}
                max="1200"
                step="1"
                required
                defaultValue={settings.retention_overrides.value[k]}
                disabled={!canEdit}
              />
            </label>
          ))}
          {canEdit && <button className="btn primary">Save retention periods</button>}
        </form>
      </section>
    </div>
  )
}
