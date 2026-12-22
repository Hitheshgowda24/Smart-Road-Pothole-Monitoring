import { useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import { Activity, Box, ChevronLeft, Menu, Route, UserRound, Wrench, X } from 'lucide-react'
import { API_BASE_URL } from '../api/client'

const links = [
  { to: '/live', label: 'Live Dashboard', icon: Activity },
  { to: '/3d-demo', label: '3D Road Model', icon: Box },
]
export function Layout() {
  const [open, setOpen] = useState(false); const [collapsed, setCollapsed] = useState(false); const location = useLocation()
  return <div className={`app-shell ${collapsed ? 'sidebar-collapsed' : ''}`}>
    {open && <button className="scrim" aria-label="Close navigation" onClick={() => setOpen(false)} />}
    <aside className={`sidebar ${open ? 'sidebar-open' : ''}`}>
      <div className="brand"><div className="brand-mark"><Route /></div><div className="brand-copy"><strong>RoadSense</strong><span>Smart City Operations</span></div><button className="mobile-close" onClick={() => setOpen(false)}><X /></button></div>
      <nav className="nav-list" aria-label="Primary navigation">{links.map(({ to, label, icon: Icon, end }) => <NavLink key={to} to={to} end={end} onClick={() => setOpen(false)} className={({ isActive }) => isActive ? 'nav-link active' : 'nav-link'} title={collapsed ? label : undefined}><Icon size={19} /><span>{label}</span></NavLink>)}</nav>
      <div className="sidebar-footer"><div className="api-indicator" title={API_BASE_URL}><span /><div><strong>Django API</strong><small>{API_BASE_URL.replace(/^https?:\/\//, '')}</small></div></div><button className="collapse-button" onClick={() => setCollapsed((v) => !v)}><ChevronLeft /><span>Collapse sidebar</span></button></div>
    </aside>
    <main className="main-column">
      <div className="topbar"><button className="menu-button" onClick={() => setOpen(true)}><Menu /></button><div className="topbar-context"><Wrench size={15} /><span>Wokwi live road monitoring</span></div><div className="user-menu"><div className="avatar"><UserRound /></div><div className="user-copy"><strong>Demo Operator</strong><span>Wokwi Simulation</span></div></div></div>
      <div className="page" key={location.pathname}><Outlet /></div>
    </main>
  </div>
}
