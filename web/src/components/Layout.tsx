import { useEffect, useState } from 'react'
import { Navigate, NavLink, Outlet, useNavigate } from 'react-router-dom'
import {
  Bell,
  ClipboardList,
  Siren,
  FileBarChart,
  Building2,
  IndianRupee,
  Inbox,
  LayoutGrid,
  MapPin,
  MapPinned,
  SlidersHorizontal,
  ScrollText,
  Search,
  Settings,
  ShieldCheck,
  Smile,
  Trophy,
  Upload,
  UserCheck,
  Users as UsersIcon,
} from 'lucide-react'
import { getMe, getOrgUnits, getToken, signOut, type Me, type OrgTree } from '../api'
import { formatIstDateTime } from '../lib/format'
import FirstExec from '../pages/FirstExec'

export default function Layout() {
  const nav = useNavigate()
  const [me, setMe] = useState<Me>()
  const [tree, setTree] = useState<OrgTree>()
  const [simulatedNow, setSimulatedNow] = useState<string | null>(null)
  const authed = !!getToken()

  useEffect(() => {
    if (!authed) return
    // The API returns only what this user's role and scope allow (R17-BR3). The setup account has no
    // org tree (it lacks O42), so it loads only its profile.
    getMe()
      .then(async (profile) => {
        setMe(profile)
        setSimulatedNow(profile.lender?.simulated_now ?? null)
        if (profile.permissions.includes('O42')) setTree(await getOrgUnits())
      })
      .catch(() => {
        if (!getToken()) nav('/welcome', { replace: true })
      }) // a 401 cleared the token; other errors keep the session
  }, [authed, nav])

  useEffect(() => {
    const update = (event: Event) => setSimulatedNow((event as CustomEvent<string | null>).detail)
    window.addEventListener('recoveriq:sim-time', update)
    return () => window.removeEventListener('recoveriq:sim-time', update)
  }, [])

  if (!authed) return <Navigate to="/welcome" replace />
  // The setup account has one task: create the first Executive (O89, R17-BR5).
  if (me?.role === 'SETUP') return <FirstExec lenderName={me.lender?.name} />

  // Each item shows only when the user's rank holds its permission; the server refuses it anyway (R17-BR4).
  const can = (op: string) => !!me?.permissions.includes(op)
  const branches = tree?.regions.flatMap((r) => r.branches).length ?? 0
  const initials =
    me?.user.name
      .split(' ')
      .map((w) => w[0])
      .join('')
      .slice(0, 2)
      .toUpperCase() ?? ''
  const outletMe = me?.lender ? { ...me, lender: { ...me.lender, simulated_now: simulatedNow } } : me

  return (
    <div className="shell">
      <aside className="side">
        <div className="logo">
          <div className="logo-mark">R</div>
          RecoverIQ
        </div>
        <nav className="nav">
          <NavLink to="/" end>
            <LayoutGrid size={16} />
            Overview
          </NavLink>
          <NavLink to="/queue">
            <ClipboardList size={16} />
            Case queue
          </NavLink>
          {can('O13') && (
            <NavLink to="/allocation">
              <UserCheck size={16} />
              Allocation
            </NavLink>
          )}
          {can('O66') && (
            <NavLink to="/payments">
              <IndianRupee size={16} />
              Pending payments
            </NavLink>
          )}
          {can('O69') && (
            <NavLink to="/visits">
              <MapPin size={16} />
              Visit review
            </NavLink>
          )}
          {can('O14') && (
            <NavLink to="/escalations">
              <Siren size={16} />
              Escalations and disputes
            </NavLink>
          )}
          <NavLink to="/field">
            <MapPinned size={16} />
            Field activity
          </NavLink>
          <NavLink to="/compliance">
            <ShieldCheck size={16} />
            Compliance
          </NavLink>
          <NavLink to="/agents">
            <Trophy size={16} />
            Agents
          </NavLink>
          {can('O22') && (
            <NavLink to="/sentiment">
              <Smile size={16} />
              Sentiment
            </NavLink>
          )}
        </nav>
        <div className="side-label">Data</div>
        <nav className="nav">
          {can('O26') && (
            <NavLink to="/imports">
              <Upload size={16} />
              Import cases
            </NavLink>
          )}
          {can('O91') && me?.lender?.demo_mode && (
            <NavLink to="/demo-inbox">
              <Inbox size={16} />
              Demo inbox
            </NavLink>
          )}
          <a href="#" onClick={(e) => e.preventDefault()}>
            <FileBarChart size={16} />
            Reports
          </a>
          {can('O94') && (
            <NavLink to="/rules">
              <Settings size={16} />
              Rules &amp; settings
            </NavLink>
          )}
          {can('O65') && (
            <NavLink to="/pincodes">
              <MapPin size={16} />
              Branch pin codes
            </NavLink>
          )}
          {can('O85') && (
            <NavLink to="/agencies">
              <Building2 size={16} />
              Agencies
            </NavLink>
          )}
          {can('O93') && (
            <NavLink to="/settings">
              <SlidersHorizontal size={16} />
              Lender settings
            </NavLink>
          )}
        </nav>
        {(can('O24') || can('O80')) && <div className="side-label">Governance</div>}
        <nav className="nav">
          {can('O24') && (
            <NavLink to="/audit">
              <ScrollText size={16} />
              Audit log
            </NavLink>
          )}
          {can('O80') && (
            <NavLink to="/users">
              <UsersIcon size={16} />
              Users and devices
            </NavLink>
          )}
        </nav>
        <div className="side-foot">
          <span>
            <b>{me?.lender?.name}</b>
          </span>
          <span>
            {me
              ? `${me.scope.name ?? 'Whole lender'} · ${branches} ${branches === 1 ? 'branch' : 'branches'}`
              : ''}
          </span>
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
            {(me?.lender?.is_synthetic || me?.lender?.demo_mode) && (
              <span className="demo-tag">Synthetic data</span>
            )}
            <button className="icon-btn" aria-label="Notifications">
              <Bell size={16} />
              <span className="dot" />
            </button>
            <button
              className="avatar"
              title={me ? `${me.user.name} · ${me.role} · click to sign out` : ''}
              onClick={async () => {
                await signOut()
                nav('/signin')
              }}
            >
              {initials}
            </button>
          </div>
        </header>
        {me?.lender?.demo_mode && (
          <div className="simulated-banner" role="status">
            Demo mode · Simulated time:{' '}
            {simulatedNow ? formatIstDateTime(simulatedNow) : 'following real time'} IST
          </div>
        )}
        <Outlet context={outletMe} />
      </div>
    </div>
  )
}
