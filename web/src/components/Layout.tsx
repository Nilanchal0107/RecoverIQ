import { NavLink, Outlet } from 'react-router-dom'
import { Bell, ClipboardList, LayoutGrid, MapPinned, Search, ShieldCheck, Trophy, Upload, Settings, FileBarChart } from 'lucide-react'
import { CASES } from '../data/mock'

export default function Layout() {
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
          <span><b>Demo NBFC Pvt Ltd</b></span>
          <span>Thane region · 7 branches</span>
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
            <span className="demo-tag">Synthetic demo data</span>
            <button className="icon-btn" aria-label="Notifications"><Bell size={16} /><span className="dot" /></button>
            <div className="avatar" title="Neha Kulkarni · L2 Manager">NK</div>
          </div>
        </header>
        <Outlet />
      </div>
    </div>
  )
}
