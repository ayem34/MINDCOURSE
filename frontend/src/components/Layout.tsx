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
          {/* Ordinateur et tablette : menu en haut */}
          <nav className="hidden items-center gap-1 text-sm sm:flex">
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
          <button onClick={logout} className="whitespace-nowrap text-sm text-slate-500 hover:text-slate-800" title={user?.email}>
            Déconnexion
          </button>
        </div>
      </header>

      <main className="mx-auto max-w-4xl px-4 pb-24 pt-6 sm:pb-6">
        <Outlet />
      </main>

      {/* Téléphone : barre d'onglets en bas, à portée de pouce */}
      <nav className="no-print fixed inset-x-0 bottom-0 z-10 grid grid-cols-5 border-t border-slate-200 bg-white pb-[env(safe-area-inset-bottom)] sm:hidden">
        {NAV.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === '/'}
            className={({ isActive }) =>
              `flex flex-col items-center gap-1 py-2.5 text-[11px] ${isActive ? 'font-semibold text-indigo-800' : 'text-slate-500'}`
            }
          >
            {({ isActive }) => (
              <>
                <span className={`h-1 w-6 rounded-full ${isActive ? 'bg-indigo-700' : 'bg-transparent'}`} />
                {item.label}
              </>
            )}
          </NavLink>
        ))}
      </nav>
    </div>
  )
}
