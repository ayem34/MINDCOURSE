import { useEffect, useState } from 'react'

import { api, type HealthResponse } from './lib/api'

type State =
  | { kind: 'loading' }
  | { kind: 'ready'; health: HealthResponse }
  | { kind: 'error' }

function StatusLine({ label, ok }: { label: string; ok: boolean }) {
  return (
    <li className="flex items-center justify-between py-2">
      <span className="text-slate-700">{label}</span>
      <span className={ok ? 'font-medium text-emerald-700' : 'font-medium text-red-700'}>
        {ok ? 'Fonctionne' : 'Indisponible'}
      </span>
    </li>
  )
}

export default function App() {
  const [state, setState] = useState<State>({ kind: 'loading' })

  useEffect(() => {
    api
      .health()
      .then((health) => setState({ kind: 'ready', health }))
      .catch(() => setState({ kind: 'error' }))
  }, [])

  return (
    <main className="mx-auto flex min-h-screen max-w-md flex-col justify-center px-6">
      <h1 className="text-3xl font-semibold text-slate-900">MindCourse</h1>
      <p className="mt-2 text-slate-600">Ne perds plus le fil de tes cours.</p>

      <section className="mt-8 rounded-lg border border-slate-200 p-4">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
          État du système
        </h2>
        {state.kind === 'loading' && <p className="mt-3 text-slate-600">Vérification…</p>}
        {state.kind === 'error' && (
          <p className="mt-3 text-red-700">
            L'API ne répond pas. Le backend est-il lancé sur le port 8000 ?
          </p>
        )}
        {state.kind === 'ready' && (
          <ul className="mt-2 divide-y divide-slate-100">
            <StatusLine label="API" ok={state.health.status === 'ok'} />
            <StatusLine label="Base de données" ok={state.health.database === 'ok'} />
          </ul>
        )}
      </section>
    </main>
  )
}
