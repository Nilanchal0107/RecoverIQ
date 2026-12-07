import { useEffect, useState } from 'react'
import { Navigate, NavLink, Outlet, useNavigate } from 'react-router-dom'
import { Bell, ClipboardList, LayoutGrid, MapPinned, Search, ShieldCheck, Trophy, Upload, Settings, FileBarChart } from 'lucide-react'
import { CASES } from '../data/mock'
import { getMe, getOrgUnits, getToken, signOut, type Me, type OrgTree } from '../api'

export default function Layout() {
  const nav = useNavigate()
  const [me, setMe] = useState<Me>()
  const [tree, setTree] = useState<OrgTree>()
  const authed = !!getToken()
  useEffect(() => {
    if (!authed) return
    // The API returns only what this user's role and scope allow (R17-BR3).
    Promise.all([getMe(), getOrgUnits()]).then(([m, t]) => { setMe(m); setTree(t) }).catch(() => { if (!getToken()) nav('/signin', { replace: true }) }) // a 401 cleared the token; other errors keep the session
  }, [authed, nav])
  if (!authed) return <Navigate to="/signin" replace />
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
        <div className="side-foot">
          <span><b>{me?.lender.name}</b></span>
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
            {me?.lender.is_synthetic && <span className="demo-tag">Synthetic demo data</span>}
            <button className="icon-btn" aria-label="Notifications"><Bell size={16} /><span className="dot" /></button>
            <button className="avatar" title={me ? `${me.user.name} · ${me.role} · click to sign out` : ''} onClick={() => { signOut(); nav('/signin') }}>{initials}</button>
          </div>
        </header>
        <Outlet />
      </div>
    </div>
  )
}
