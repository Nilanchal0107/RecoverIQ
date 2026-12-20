import { Link } from 'react-router-dom'

// Public home page: what RecoverIQ is, for people who have not signed in. No data is loaded here.
const STEPS = [
  ['Day 0', 'A friendly nudge', 'The borrower gets a reminder by SMS, email or WhatsApp, in their language, with a link to pay.'],
  ['Day 14', 'The right person visits', 'Still unpaid? The case goes to the field agent who covers that pin code, after the borrower has been told who is coming.'],
  ['On the visit', 'The agent works offline', 'Calls, notes, a promise to pay and GPS check-in are saved on the phone and sync when the network returns.'],
  ['Promise day', 'Pay, confirm, close', 'The borrower pays by link or cash. The receipt, the manager’s view and the audit trail all update together.'],
] as const

const FEATURES = [
  ['Ranked queue', 'Every overdue account gets a risk score with plain reasons, so teams start with the cases most likely to pay.'],
  ['Digital first, field when needed', 'Rules choose SMS, email or a visit for each case. Managers can override and see why.'],
  ['Allocation by pin code', 'Each branch owns its pin codes. Agents get cases within their capacity, skills and certification.'],
  ['Compliance built in', 'Contact hours, pre-visit notices, opt-outs and disputes are checked before any contact goes out.'],
  ['Agent mobile app', 'Worklist, calling, notes, visit check-in and cash receipts that work with no signal.'],
  ['Audit you can prove', 'A tamper-evident log and a one-click evidence pack for every case.'],
  ['Dashboards by role', 'Executive, regional and branch managers each see their own recovery, cost and agent leaderboard.'],
  ['A loop that learns', 'Outcomes feed back into the scorecard, and changes are proposed for a manager to approve.'],
] as const

export default function Landing() {
  return (
    <div className="lp">
      <header className="lp-nav">
        <div className="lp-wrap lp-nav-in">
          <Link to="/welcome" className="lp-logo">
            <span className="logo-mark lp-mark">R</span>RecoverIQ
          </Link>
          <nav aria-label="Page sections">
            <a href="#how">How it works</a>
            <a href="#features">Features</a>
            <a href="#trust">Compliance</a>
            <Link to="/signin" className="btn primary">Sign in</Link>
          </nav>
        </div>
      </header>

      <section className="lp-hero">
        <div className="lp-wrap lp-hero-in">
          <div>
            <span className="lp-eyebrow">Debt collections for banks and NBFCs</span>
            <h1>Recover more, respectfully, with a record you can defend.</h1>
            <p className="lp-lead">
              RecoverIQ ranks overdue accounts, reaches borrowers on the right channel, sends the right agent to the
              right door, and keeps every step compliant and auditable.
            </p>
            <div className="btn-row">
              <Link to="/signin" className="btn primary lp-cta">Try the Mumbai demo</Link>
              <a href="#how" className="btn lp-cta">See how it works</a>
            </div>
            <p className="lp-note">Demo runs on synthetic data. Payments and messaging are simulated.</p>
          </div>
          <aside className="lp-case" aria-label="Example case card">
            <div className="lp-case-top">
              <span className="demo-tag">Synthetic example</span>
              <span className="badge b-neutral">SMA-1</span>
            </div>
            <h2>Priya Nair</h2>
            <p className="cell-sub">Thane West · ₹8,450 overdue · 38 days</p>
            <ul>
              <li><span className="lp-dot ok" />Reminder sent on WhatsApp</li>
              <li><span className="lp-dot warn" />Notice delivered, visit allowed from 10:00 tomorrow</li>
              <li><span className="lp-dot info" />Promise to pay on Friday, logged by the agent</li>
            </ul>
            <div className="lp-score"><span>Risk score</span><b className="num">72</b><i style={{ width: '72%' }} /></div>
          </aside>
        </div>
      </section>

      <section id="how" className="lp-sec">
        <div className="lp-wrap">
          <h2>One case, from first reminder to receipt</h2>
          <ol className="lp-steps">
            {STEPS.map(([when, title, text]) => (
              <li key={when} className="card card-body">
                <span className="lp-when">{when}</span>
                <h3>{title}</h3>
                <p>{text}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <section id="features" className="lp-sec lp-alt">
        <div className="lp-wrap">
          <h2>Everything a collections team runs on</h2>
          <div className="lp-grid">
            {FEATURES.map(([title, text]) => (
              <div key={title} className="card card-body">
                <h3>{title}</h3>
                <p>{text}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section id="trust" className="lp-sec">
        <div className="lp-wrap lp-trust">
          <div>
            <h2>Collections that stay on the right side of the rules</h2>
            <p>
              Borrower dignity and regulatory rules are part of the flow, not a checklist after it. A contact that
              breaks a rule is stopped before it is sent, and the reason is recorded.
            </p>
          </div>
          <ul>
            <li>Contact only inside allowed hours</li>
            <li>Agents act only with a valid certificate and authorisation letter</li>
            <li>Disputes and opt-outs pause contact at once</li>
            <li>Personal data masked by role, with every unmasking logged</li>
          </ul>
        </div>
      </section>

      <section className="lp-sec lp-final">
        <div className="lp-wrap">
          <h2>See it work on a Mumbai portfolio</h2>
          <p>Sign in with a demo account and follow a case from reminder to receipt.</p>
          <Link to="/signin" className="btn lp-cta lp-cta-light">Try the Mumbai demo</Link>
        </div>
      </section>

      <footer className="lp-foot">
        <div className="lp-wrap">
          RecoverIQ · built for the Quasar 5.0 hackathon, fintech track. All data shown is synthetic.
        </div>
      </footer>
    </div>
  )
}
