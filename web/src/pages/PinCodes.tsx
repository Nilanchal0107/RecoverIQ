import { useCallback, useEffect, useState } from 'react'
import { getOrgUnits, listCases, putPincodes, type CaseSummary, type OrgTree, type PincodeResult } from '../api'
import { formatErrorMessage } from '../lib/format'

// W06 Branch pin codes (R04-BR2): one CSV with a `pincode` column replaces a branch's list, and the cases
// whose pin code no branch owns stay on the "Unmapped pin code" list. L1 only; the server checks the scope.
// shortcut: no [Assign to branch] button, because API Contracts has no operation for one pin code; use the CSV.
export default function PinCodes() {
  const [tree, setTree] = useState<OrgTree>()
  const [branch, setBranch] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [result, setResult] = useState<PincodeResult | null>(null)
  const [unmapped, setUnmapped] = useState<CaseSummary[]>([])
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const loadUnmapped = useCallback(
    () =>
      listCases({ unmapped: 'true', limit: '200' })
        .then((page) => setUnmapped(page.items))
        .catch((err) => setError(formatErrorMessage(err))),
    [],
  )

  useEffect(() => {
    getOrgUnits().then((t) => {
      setTree(t)
      setBranch(t.regions.flatMap((r) => r.branches)[0]?.id ?? '')
    }).catch((err) => setError(formatErrorMessage(err)))
    loadUnmapped()
  }, [loadUnmapped])

  async function upload() {
    if (!file || !branch) return
    setBusy(true)
    setError('')
    try {
      setResult(await putPincodes(branch, file))
      await loadUnmapped()
    } catch (err) {
      setResult(null)
      setError(formatErrorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Branch pin codes</h1>
          <p>Each branch owns a list of pin codes. A case follows its borrower&apos;s pin code to the branch.</p>
        </div>
        <span className="demo-tag">Synthetic data</span>
      </div>

      <section className="card import-card">
        <div className="card-head">
          <h3>Load a branch&apos;s pin codes</h3>
          <span className="sub">CSV with one column, pincode · replaces the branch&apos;s whole list</span>
        </div>
        <div className="card-body import-controls">
          <label>
            Branch
            <select value={branch} onChange={(e) => setBranch(e.target.value)}>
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
          </label>
          <label>
            File
            <input type="file" accept=".csv,text/csv" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
          </label>
          <button className="btn primary" disabled={!file || !branch || busy} onClick={upload}>
            {busy ? 'Loading…' : 'Load pin codes'}
          </button>
        </div>
        {error && (
          <div className="callout bad" role="alert">
            <div>{error}</div>
          </div>
        )}
        {result && (
          <div className="card-body" aria-live="polite">
            <p>
              Added <b>{result.added}</b> · removed <b>{result.removed}</b> · rejected{' '}
              <b>{result.rejected.length}</b>
            </p>
            {result.rejected.length > 0 && (
              <ul>
                {result.rejected.map((r) => (
                  <li key={`${r.row}-${r.error}`}>
                    Row {r.row}: {r.error}
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}
      </section>

      <section className="card">
        <div className="card-head">
          <h3>Unmapped pin code</h3>
          <span className="sub">{unmapped.length} open cases whose pin code no branch owns</span>
        </div>
        {unmapped.length === 0 ? (
          <p className="card-body muted">Every pin code is mapped.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Pin code</th>
                  <th>Borrower</th>
                  <th>Loan</th>
                  <th>State</th>
                  <th>Portfolio</th>
                </tr>
              </thead>
              <tbody>
                {unmapped.map((c) => (
                  <tr key={c.id}>
                    <td>{c.borrower.pincode}</td>
                    <td>{c.borrower.name ?? '—'}</td>
                    <td>••••{c.loan_account_last4}</td>
                    <td>{c.borrower.state}</td>
                    <td>{c.portfolio_code}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  )
}
