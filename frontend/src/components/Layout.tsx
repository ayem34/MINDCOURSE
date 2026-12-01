import { NavLink, Outlet } from 'react-router'

import { useAuth } from '../lib/auth'

const NAV = [
  { to: '/', label: "Aujourd'hui" },
  { to: '/matieres', label: 'Matières' },
  { to: '/taches', label: 'Tâches' },
  { to: '/assistant', label: 'Assistant' },
  { to: '/revision', label: 'Révision' },
]

export default function Layout() {
  const { user, logout } = useAuth()

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="no-print sticky top-0 z-10 border-b border-slate-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-4xl items-center justify-between gap-4 px-4 py-3">
          <NavLink to="/" className="text-lg font-semibold text-indigo-800">
            MindCourse
          </NavLink>
          <nav className="flex items-center gap-1 overflow-x-auto text-sm">
            {NAV.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                className={({ isActive }) =>
                  `whitespace-nowrap rounded-lg px-3 py-1.5 ${isActive ? 'bg-indigo-50 font-medium text-indigo-800' : 'text-slate-600 hover:bg-slate-100'}`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
          <button
            onClick={logout}
            className="whitespace-nowrap text-sm text-slate-500 hover:text-slate-800"
            title={user?.email}
          >
            Déconnexion
          </button>
        </div>
      </header>
      <main className="mx-auto max-w-4xl px-4 py-6">
        <Outlet />
      </main>
    </div>
  )
}
