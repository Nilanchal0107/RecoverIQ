import { FormEvent, useCallback, useEffect, useState } from 'react'
import { useOutletContext } from 'react-router-dom'
import {
  createPortfolio,
  getOrgUnits,
  getPortfolioRules,
  getSettings,
  saveChannelSwitches,
  updatePortfolioRule,
  type ChannelSwitches,
  type Me,
  type OrgPortfolio,
  type PortfolioRuleKind,
  type PortfolioRulesBundle,
  type Product,
} from '../api'
import { formatErrorMessage, formatIstDateTime } from '../lib/format'

const PRODUCTS: [Product, string][] = [
  ['PL', 'Personal loan'],
  ['TW', 'Two-wheeler'],
  ['MFI', 'Microfinance'],
  ['CC', 'Credit card'],
  ['OTHER', 'Other'],
]
const CHANNEL_LABEL: [keyof ChannelSwitches, string][] = [
  ['sms', 'SMS'],
  ['whatsapp', 'WhatsApp (opt-in only)'],
  ['email', 'Email'],
]

// W10 Compliance rules (R15-BR5, R08-BR1, R22-AC2): the contact window and caps of each portfolio, the
// lender's channel switches, and adding a portfolio. The server checks every value and permission.
export default function Compliance() {
  const me = useOutletContext<Me | undefined>()
  const can = (op: string) => !!me?.permissions.includes(op)
  const [portfolios, setPortfolios] = useState<OrgPortfolio[]>([])
  const [portfolioId, setPortfolioId] = useState('')
  const [bundle, setBundle] = useState<PortfolioRulesBundle>()
  const [channels, setChannels] = useState<{ version: number; value: ChannelSwitches }>()
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const fail = (err: unknown) => setError(formatErrorMessage(err))

  const loadPortfolios = useCallback(async () => {
    const list = (await getOrgUnits()).portfolios ?? []
    setPortfolios(list)
    setPortfolioId((previous) => previous || list[0]?.id || '')
  }, [])
  const loadChannels = useCallback(async () => setChannels((await getSettings()).channel_switches), [])

  useEffect(() => {
    loadPortfolios().catch(fail)
    loadChannels().catch(fail)
  }, [loadPortfolios, loadChannels])

  const loadRules = useCallback(async (id: string) => setBundle(await getPortfolioRules(id)), [])
  useEffect(() => {
    if (portfolioId) loadRules(portfolioId).catch(fail)
  }, [portfolioId, loadRules])

  async function run(action: () => Promise<string>) {
    setError('')
    setNotice('')
    setBusy(true)
    try {
      setNotice(await action())
    } catch (err) {
      fail(err)
    } finally {
      setBusy(false)
    }
  }

  const rule = (kind: PortfolioRuleKind) =>
    bundle?.portfolio.id === portfolioId ? bundle.rules.find((r) => r.kind === kind) : undefined
  const windowRule = rule('CONTACT_WINDOW')
  const capsRule = rule('CONTACT_CAPS')
  const changedBy = (r: NonNullable<typeof windowRule>) =>
    `${r.created_by_name ? `Last changed by ${r.created_by_name}, ${formatIstDateTime(r.created_at)}` : 'Default'} · v${r.version}`

  function saveRule(e: FormEvent<HTMLFormElement>, kind: 'CONTACT_WINDOW' | 'CONTACT_CAPS') {
    e.preventDefault()
    const data = new FormData(e.currentTarget)
    const current = rule(kind)!
    const params: Record<string, string | number> =
      kind === 'CONTACT_WINDOW'
        ? { start: String(data.get('start')), end: String(data.get('end')) }
        : { daily: Number(data.get('daily')), weekly: Number(data.get('weekly')) }
    const show = (p: Record<string, unknown>) =>
      kind === 'CONTACT_WINDOW' ? `${p.start}–${p.end}` : `${p.daily} a day, ${p.weekly} a week`
    if (!window.confirm(`Change from ${show(current.params)} to ${show(params)}?`)) return
    run(async () => {
      const saved = await updatePortfolioRule(portfolioId, kind, params)
      await loadRules(portfolioId)
      return `Saved version ${saved.version}.`
    })
  }

  function saveChannels(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const data = new FormData(e.currentTarget)
    const value: ChannelSwitches = { sms: data.has('sms'), email: data.has('email'), whatsapp: data.has('whatsapp') }
    const show = (v: ChannelSwitches) => CHANNEL_LABEL.map(([k, label]) => `${label} ${v[k] ? 'on' : 'off'}`).join(', ')
    if (!window.confirm(`Change from: ${show(channels!.value)}\nTo: ${show(value)}?`)) return
    run(async () => {
      const saved = await saveChannelSwitches(value)
      await loadChannels()
      return [`Saved version ${saved.version}.`, ...saved.warnings].join(' ')
    })
  }

  function addPortfolio(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const form = e.currentTarget
    const data = new FormData(form)
    run(async () => {
      const added = await createPortfolio({
        code: String(data.get('code')),
        name: String(data.get('name')),
        product: data.get('product') as Product,
      })
      await loadPortfolios()
      setPortfolioId(added.id)
      form.reset()
      return 'Portfolio added with its default rules.'
    })
  }

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Compliance rules</h1>
          <p>
            The Compliance Guard checks these before each message and refuses a blocked one with its rule ID. It applies
            them now, although the RBI directions take effect on 1 January 2027.
          </p>
        </div>
        <select className="select" aria-label="Portfolio" value={portfolioId} onChange={(e) => setPortfolioId(e.target.value)}>
          {portfolios.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name} ({p.code})
            </option>
          ))}
        </select>
      </div>
      {notice && (
        <div className="callout ok" role="status">
          <div>{notice}</div>
        </div>
      )}
      {error && (
        <div className="callout bad" role="alert">
          <div>{error}</div>
        </div>
      )}

      {windowRule && (
        <section className="card import-card">
          <div className="card-head">
            <h3>Contact window</h3>
            <span className="sub">CR-01 · India time · {changedBy(windowRule)}</span>
          </div>
          <form key={windowRule.id} className="card-body import-controls" onSubmit={(e) => saveRule(e, 'CONTACT_WINDOW')}>
            {(['start', 'end'] as const).map((k) => (
              <label key={k}>
                {k === 'start' ? 'From' : 'To'}
                <input name={k} type="time" required defaultValue={String(windowRule.params[k])} disabled={!can('O17')} />
              </label>
            ))}
            {can('O17') && <button className="btn primary" disabled={busy}>Save window…</button>}
          </form>
        </section>
      )}

      {capsRule && (
        <section className="card import-card">
          <div className="card-head">
            <h3>Frequency caps (per borrower, all loans and channels)</h3>
            <span className="sub">CR-06 · {changedBy(capsRule)}</span>
          </div>
          <form key={capsRule.id} className="card-body import-controls" onSubmit={(e) => saveRule(e, 'CONTACT_CAPS')}>
            <label>
              Per day
              <input name="daily" type="number" min="1" max="3" required defaultValue={Number(capsRule.params.daily)} disabled={!can('O17')} />
            </label>
            <label>
              Per week
              <input name="weekly" type="number" min="1" max="10" required defaultValue={Number(capsRule.params.weekly)} disabled={!can('O17')} />
            </label>
            {can('O17') && <button className="btn primary" disabled={busy}>Save caps…</button>}
          </form>
        </section>
      )}

      {channels && (
        <section className="card import-card">
          <div className="card-head">
            <h3>Channels (whole lender)</h3>
            <span className="sub">CR-11 · CR-12 · v{channels.version}</span>
          </div>
          <form key={channels.version} className="card-body import-controls" onSubmit={saveChannels}>
            {CHANNEL_LABEL.map(([k, label]) => (
              <label key={k}>
                {label}
                <input name={k} type="checkbox" defaultChecked={channels.value[k]} disabled={!can('O18')} />
              </label>
            ))}
            {can('O18') && <button className="btn primary" disabled={busy}>Save channels…</button>}
          </form>
        </section>
      )}

      {can('O104') && (
        <section className="card import-card">
          <div className="card-head">
            <h3>Add a portfolio</h3>
            <span className="sub">the code must match portfolio_code in import files</span>
          </div>
          <form className="card-body import-controls" onSubmit={addPortfolio}>
            <label>
              Code
              <input name="code" required maxLength={20} pattern="[A-Z0-9_\-]+" title="Capital letters, digits, _ and -" />
            </label>
            <label>
              Name
              <input name="name" required maxLength={100} />
            </label>
            <label>
              Product
              <select name="product">
                {PRODUCTS.map(([value, label]) => (
                  <option key={value} value={value}>
                    {label}
                  </option>
                ))}
              </select>
            </label>
            <button className="btn primary" disabled={busy}>Add portfolio</button>
          </form>
        </section>
      )}
    </div>
  )
}
