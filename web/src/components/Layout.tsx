import { useEffect, useState } from 'react'
import { Navigate, NavLink, Outlet, useNavigate } from 'react-router-dom'
import { Bell, ClipboardList, LayoutGrid, MapPinned, Search, ShieldCheck, Trophy, Upload, Settings, FileBarChart, ScrollText, Users as UsersIcon } from 'lucide-react'
import { CASES } from '../data/mock'
import { getMe, getOrgUnits, getToken, signOut, type Me, type OrgTree } from '../api'
import FirstExec from '../pages/FirstExec'

export default function Layout() {
  const nav = useNavigate()
  const [me, setMe] = useState<Me>()
  const [tree, setTree] = useState<OrgTree>()
  const authed = !!getToken()
  useEffect(() => {
    if (!authed) return
    // The API returns only what this user's role and scope allow (R17-BR3). The setup account has no
    // org tree (it lacks O42), so it loads only its profile.
    getMe().then(async (m) => {
      setMe(m)
      if (m.permissions.includes('O42')) setTree(await getOrgUnits())
    }).catch(() => { if (!getToken()) nav('/signin', { replace: true }) }) // a 401 cleared the token; other errors keep the session
  }, [authed, nav])
  if (!authed) return <Navigate to="/signin" replace />
  // The setup account has one task: create the first Executive (O89, R17-BR5).
  if (me?.role === 'SETUP') return <FirstExec lenderName={me.lender?.name} />
  // Each item shows only when the user's rank holds its permission; the server refuses it anyway (R17-BR4).
  const can = (op: string) => !!me?.permissions.includes(op)
  const branches = tree?.regions.flatMap((r) => r.branches).length ?? 0
  const initials = me?.user.name.split(' ').map((w) => w[0]).join('').slice(0, 2).toUpperCase() ?? ''
  return (
    <div className="shell">
      <aside className="side">
        <div className="logo">
          <div className="logo-mark">R</div>
          RecoverIQ
        </div>
        <nav className="nav">
          <NavLink to="/" end><LayoutGrid size={16} />Overview</NavLink>
          <NavLink to="/queue"><ClipboardList size={16} />Case queue<span className="count num">{CASES.length}</span></NavLink>
          <NavLink to="/field"><MapPinned size={16} />Field activity</NavLink>
          <NavLink to="/compliance"><ShieldCheck size={16} />Compliance</NavLink>
          <NavLink to="/agents"><Trophy size={16} />Agents</NavLink>
        </nav>
        <div className="side-label">Data</div>
        <nav className="nav">
          <a href="#" onClick={(e) => e.preventDefault()}><Upload size={16} />Import cases</a>
          <a href="#" onClick={(e) => e.preventDefault()}><FileBarChart size={16} />Reports</a>
          <a href="#" onClick={(e) => e.preventDefault()}><Settings size={16} />Rules & settings</a>
        </nav>
        {(can('O24') || can('O80')) && <div className="side-label">Governance</div>}
        <nav className="nav">
          {can('O24') && <NavLink to="/audit"><ScrollText size={16} />Audit log</NavLink>}
          {can('O80') && <NavLink to="/users"><UsersIcon size={16} />Users and devices</NavLink>}
        </nav>
        <div className="side-foot">
          <span><b>{me?.lender?.name}</b></span>
          <span>{me ? `${me.scope.name ?? 'Whole lender'} · ${branches} ${branches === 1 ? 'branch' : 'branches'}` : ''}</span>
        </div>
      </aside>
      <div className="main">
        <header className="top">
          <label className="search">
            <Search size={15} />
            <input placeholder="Search loan no., borrower or case ID" />
            <span className="kbd">/</span>
          </label>
          <div className="top-right">
            {me?.lender?.is_synthetic && <span className="demo-tag">Synthetic demo data</span>}
            <button className="icon-btn" aria-label="Notifications"><Bell size={16} /><span className="dot" /></button>
            <button className="avatar" title={me ? `${me.user.name} · ${me.role} · click to sign out` : ''} onClick={async () => { await signOut(); nav('/signin') }}>{initials}</button>
          </div>
        </header>
        <Outlet context={me} />
      </div>
    </div>
  )
}
